"""Generate one set of fictional local sign-in credentials."""

from skyconnect.config import Settings
from skyconnect.private_api.auth import create_demo_credentials


def main() -> None:
    path = Settings.from_environment().credentials_file
    try:
        passwords = create_demo_credentials(path)
    except FileExistsError:
        raise SystemExit("Demo accounts already exist. Use the passwords printed during setup.") from None
    for username, password in passwords.items():
        print(f"{username}: {password}")


if __name__ == "__main__":
    main()
