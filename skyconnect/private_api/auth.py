"""Local demonstration identities and expiring server-side sessions."""

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from skyconnect.private_api.protection import logger

COOKIE = "skyconnect_session"
SESSION_SECONDS = 3600
DEMO_USERS = {
    "crew.demo": ("crew", "demo-c01"),
    "gate.demo": ("gate", None),
    "ops.demo": ("operations", None),
}


@dataclass(frozen=True)
class Identity:
    username: str
    role: str
    crew_id: str | None


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


def password_hash(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def create_demo_credentials(path: Path, passwords: dict[str, str] | None = None) -> dict[str, str]:
    if passwords is None:
        passwords = {user: secrets.token_urlsafe(12) for user in DEMO_USERS}
    if set(passwords) != set(DEMO_USERS) or any(not 1 <= len(value) <= 128 for value in passwords.values()):
        raise ValueError("Provide a password of 1–128 characters for each demo account.")
    records = {}
    for user, password in passwords.items():
        salt = secrets.token_hex(16)
        records[user] = {"salt": salt, "hash": password_hash(password, salt)}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        json.dump(records, output)
    return passwords


class Sessions:
    def __init__(self, credentials_path: Path):
        self.credentials_path = credentials_path
        self.sessions: dict[str, tuple[Identity, float]] = {}
        self.lock = Lock()

    def authenticate(self, credentials: Credentials) -> Identity:
        default = {"salt": "00" * 16, "hash": "00" * 64}
        try:
            records = json.loads(self.credentials_path.read_text(encoding="utf-8"))
            record = records.get(credentials.username, default)
            supplied_hash = password_hash(credentials.password, record["salt"])
            valid_hash = hmac.compare_digest(supplied_hash, record["hash"])
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            raise HTTPException(503, "Demo sign-in is unavailable") from None
        if not valid_hash or credentials.username not in DEMO_USERS:
            raise HTTPException(401, "Invalid username or password")
        role, crew_id = DEMO_USERS[credentials.username]
        return Identity(credentials.username, role, crew_id)

    def start(self, identity: Identity) -> str:
        token = secrets.token_urlsafe(32)
        now = time.monotonic()
        with self.lock:
            self.sessions = {key: value for key, value in self.sessions.items() if value[1] > now}
            self.sessions[token] = (identity, now + SESSION_SECONDS)
        return token

    def require(self, request: Request, role: str | None = None) -> Identity:
        with self.lock:
            session = self.sessions.get(request.cookies.get(COOKIE, ""))
        if session is None or session[1] <= time.monotonic():
            raise HTTPException(401, "Sign in to continue")
        identity = session[0]
        if role is not None and identity.role != role:
            raise HTTPException(403, "This account does not have access to this workspace")
        return identity

    def end(self, request: Request) -> bool:
        with self.lock:
            return self.sessions.pop(request.cookies.get(COOKIE, ""), None) is not None


def auth_router(sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

    @router.post("/login")
    def login(credentials: Credentials, request: Request, response: Response) -> dict[str, str]:
        try:
            identity = sessions.authenticate(credentials)
        except HTTPException as error:
            logger.info("Staff authentication unsuccessful (%d)", error.status_code)
            raise
        logger.info("Staff authentication succeeded")
        sessions.end(request)
        response.set_cookie(
            COOKIE, sessions.start(identity), max_age=SESSION_SECONDS,
            httponly=True, samesite="strict", path="/api/v1",
        )
        response.headers["Cache-Control"] = "no-store"
        return {"username": identity.username, "role": identity.role}

    @router.get("/me")
    def me(request: Request, response: Response) -> dict[str, str]:
        identity = sessions.require(request)
        response.headers["Cache-Control"] = "no-store"
        return {"username": identity.username, "role": identity.role}

    @router.post("/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        if sessions.end(request):
            logger.info("Staff session invalidated")
        response.delete_cookie(COOKIE, path="/api/v1", httponly=True, samesite="strict")

    return router
