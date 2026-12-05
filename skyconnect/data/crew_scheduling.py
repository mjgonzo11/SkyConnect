"""Authoritative Miami crew eligibility, staffing and issue workflow."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from skyconnect.config import Settings
from skyconnect.data.crew_rules import instant, interval, merged, overlaps, policy_problems, workload
from skyconnect.data.database import connect, transaction
from skyconnect.data.flight_status import UpdateError, utc_text

ELIGIBLE_STATUSES = {"scheduled", "delayed"}
DETAILS = {
    "inactive": "Crew member is inactive.",
    "qualification": "Required qualification is missing.",
    "availability": "Availability does not cover the entire duty interval.",
    "overlap": "Duty overlaps an existing assignment or duty block.",
    "insufficient_rest": "Rest between separate duty periods is below the prototype minimum.",
    "excessive_duty": "Continuous duty exceeds the prototype maximum.",
}


class CrewScheduling:
    def __init__(self, settings: Settings):
        self.path = settings.operational_db
        self.rest = timedelta(hours=settings.minimum_rest_hours)
        self.duty = timedelta(hours=settings.maximum_duty_hours)

    def flight(self, db, flight_id):
        flight = db.execute(
            """SELECT * FROM flights WHERE id = ?
               AND (origin_code = 'MIA' OR destination_code = 'MIA')""", (flight_id,),
        ).fetchone()
        if flight is None:
            raise UpdateError(404, "Miami flight not found.")
        return flight

    def slots(self, db, flight_id):
        return db.execute(
            """SELECT s.*, a.id AS assignment_id, a.crew_id, c.display_name,
                      a.starts_at_utc, a.ends_at_utc
               FROM crew_slots s
               LEFT JOIN crew_assignments a ON a.slot_id = s.id AND a.active = 1
               LEFT JOIN crew_members c ON c.id = a.crew_id
               WHERE s.flight_id = ?
               ORDER BY CASE s.crew_role WHEN 'captain' THEN 1 WHEN 'first_officer' THEN 2 ELSE 3 END,
                        s.slot_number, s.id""", (flight_id,),
        ).fetchall()

    @staticmethod
    def proposed_interval(flight):
        scheduled = instant(flight["scheduled_departure_utc"])
        departure = instant(flight["estimated_departure_utc"] or flight["scheduled_departure_utc"])
        duration = instant(flight["scheduled_arrival_utc"]) - scheduled
        return departure - timedelta(hours=1), departure + duration + timedelta(minutes=20)

    @staticmethod
    def availability(db, crew_id):
        return [dict(row) for row in db.execute(
            "SELECT starts_at_utc, ends_at_utc FROM crew_availability WHERE crew_id = ? ORDER BY starts_at_utc",
            (crew_id,),
        )]

    @staticmethod
    def history(db, crew_id, exclude_slot=None):
        return [interval(row) for row in db.execute(
            """SELECT starts_at_utc, ends_at_utc FROM crew_duty_blocks WHERE crew_id = ?
               UNION ALL
               SELECT starts_at_utc, ends_at_utc FROM crew_assignments
               WHERE crew_id = ? AND active = 1 AND slot_id IS NOT ?""",
            (crew_id, crew_id, exclude_slot),
        )]

    def candidates(self, db, slot, proposal, *, only_crew_id=None):
        people = db.execute(
            """SELECT c.id, c.display_name, c.active, EXISTS (
                   SELECT 1 FROM crew_qualifications q WHERE q.crew_id = c.id AND q.qualification_code = ?
               ) AS qualified FROM crew_members c
               WHERE c.home_airport_code = 'MIA' AND c.crew_role = ? AND (? IS NULL OR c.id = ?)
               ORDER BY c.id""",
            (slot["qualification_code"], slot["crew_role"], only_crew_id, only_crew_id),
        )
        candidates = []
        for person in people:
            crew_id = person["id"]
            windows = self.availability(db, crew_id)
            history = self.history(db, crew_id, slot["id"])
            flags = []
            if not person["active"]:
                flags.append("inactive")
            if not person["qualified"]:
                flags.append("qualification")
            if not any(start <= proposal[0] and end >= proposal[1] for start, end in merged(
                [interval(window) for window in windows]
            )):
                flags.append("availability")
            if any(overlaps(proposal, old) for old in history):
                flags.append("overlap")
            flags.extend(policy_problems(proposal, history, self.rest, self.duty))
            candidates.append({
                "id": crew_id, "display_name": person["display_name"], "eligible": not flags,
                "reasons": [DETAILS[flag] for flag in flags], "codes": flags,
                "availability": windows, "workload_seconds": workload(history, proposal[0]),
            })
        return sorted(candidates, key=lambda row: (row["workload_seconds"], row["id"]))

    def warnings(self, db, slot):
        if not slot["assignment_id"]:
            return []
        history = self.history(db, slot["crew_id"], slot["id"])
        return policy_problems(interval(slot), history, self.rest, self.duty)

    @staticmethod
    def revised_conflicts(slot, proposal, candidates):
        if not slot["assignment_id"] or interval(slot) == proposal:
            return []
        return next(
            (candidate["reasons"] for candidate in candidates if candidate["id"] == slot["crew_id"]),
            ["Crew member is outside the eligible scheduling pool."],
        )

    def board(self, db, flight_id):
        flight = self.flight(db, flight_id)
        proposal = self.proposed_interval(flight)
        slots = []
        for slot in self.slots(db, flight_id):
            candidates = self.candidates(db, slot, proposal)
            slots.append({
                **dict(slot),
                "candidates": candidates,
                "warnings": [DETAILS[flag] for flag in self.warnings(db, slot)],
                "revised_conflicts": self.revised_conflicts(slot, proposal, candidates),
            })
        count = sum(slot["assignment_id"] is not None for slot in slots)
        return {
            "flight_id": flight_id, "flight_number": flight["flight_number"], "status": flight["status"],
            "revision": flight["scheduling_revision"], "eligible": flight["status"] in ELIGIBLE_STATUSES,
            "duty": [utc_text(moment) for moment in proposal], "slots": slots, "filled": count,
            "staffing": "fully staffed" if slots and count == len(slots) else
                        "partially staffed" if count else "unstaffed",
            "issues": [dict(row) for row in db.execute(
                "SELECT * FROM crew_scheduling_issues WHERE flight_id = ? ORDER BY opened_at_utc, id",
                (flight_id,),
            )],
        }

    def crew_view(self, db, crew_id):
        assigned_slots = db.execute(
            """SELECT s.*, a.id AS assignment_id, a.crew_id, a.starts_at_utc, a.ends_at_utc,
                      (f.origin_code = 'MIA' OR f.destination_code = 'MIA') AS miami
               FROM crew_assignments a JOIN crew_slots s ON s.id = a.slot_id
               JOIN flights f ON f.id = s.flight_id
               WHERE a.active = 1 AND a.crew_id = ?""", (crew_id,),
        ).fetchall()
        warnings = [{
            "slot_id": slot["id"], "detail": DETAILS[flag],
        } for slot in assigned_slots for flag in self.warnings(db, slot)]
        revised_warnings = []
        for slot in assigned_slots:
            if not slot["miami"]:
                continue
            proposal = self.proposed_interval(self.flight(db, slot["flight_id"]))
            if interval(slot) == proposal:
                continue
            candidates = self.candidates(db, slot, proposal, only_crew_id=crew_id)
            reasons = self.revised_conflicts(slot, proposal, candidates)
            if reasons:
                revised_warnings.append({
                    "slot_id": slot["id"], "duty": [utc_text(moment) for moment in proposal],
                    "reasons": reasons,
                })
        return {
            "availability": self.availability(db, crew_id), "warnings": warnings,
            "revised_warnings": revised_warnings,
            "issues": [dict(row) for row in db.execute(
                """SELECT id, slot_id, kind, detail, state, review_note
                   FROM crew_scheduling_issues WHERE crew_id = ? ORDER BY opened_at_utc, id""",
                (crew_id,),
            )],
        }

    @staticmethod
    def record(db, actor, flight_id, event, reason, before, after):
        now = utc_text(datetime.now(UTC))
        audit = db.execute(
            """INSERT INTO crew_scheduling_audit
               (actor, flight_id, action, reason, recorded_at_utc, before_json, after_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (actor, flight_id, event, reason, now, json.dumps(before), json.dumps(after)),
        )
        db.execute(
            """INSERT INTO crew_outbox_events (audit_id, flight_id, event_type, occurred_at_utc, payload_json)
               VALUES (?, ?, ?, ?, ?)""",
            (audit.lastrowid, flight_id, event, now, json.dumps(after)),
        )

    def issue(self, db, actor, slot, kind, detail, *, crew_id=None, key=None):
        if key and db.execute(
            "SELECT 1 FROM crew_scheduling_issues WHERE dedupe_key = ? AND state <> 'resolved'", (key,),
        ).fetchone():
            return False
        item = {
            "id": str(uuid4()), "flight_id": slot["flight_id"], "slot_id": slot["id"],
            "crew_id": crew_id, "kind": kind, "detail": detail, "state": "open",
        }
        db.execute(
            """INSERT INTO crew_scheduling_issues
               (id, flight_id, slot_id, crew_id, dedupe_key, kind, detail, opened_at_utc)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (item["id"], item["flight_id"], item["slot_id"], crew_id, key, kind, detail, utc_text(datetime.now(UTC))),
        )
        event = "crew.rest_violation_detected" if kind == "insufficient_rest" else "crew.scheduling_issue_reported"
        self.record(db, actor, slot["flight_id"], event, detail, None, item)
        return True

    def review(self, db, actor, issue, new_state, note):
        permitted = {"open": {"acknowledged", "resolved"}, "acknowledged": {"resolved"}, "resolved": set()}
        if new_state not in permitted[issue["state"]]:
            raise UpdateError(409, "Issue state has changed or the requested transition is not permitted.")
        db.execute(
            """UPDATE crew_scheduling_issues SET state = ?, reviewed_at_utc = ?, reviewed_by = ?, review_note = ?
               WHERE id = ?""", (new_state, utc_text(datetime.now(UTC)), actor, note, issue["id"]),
        )
        after = dict(db.execute("SELECT * FROM crew_scheduling_issues WHERE id = ?", (issue["id"],)).fetchone())
        self.record(db, actor, issue["flight_id"], f"crew.scheduling_issue_{new_state}", note, dict(issue), after)

    def assign(self, db, actor, slot, crew_id, proposal, reason):
        fields = ("assignment_id", "crew_id", "starts_at_utc", "ends_at_utc")
        before = {key: slot[key] for key in fields} if slot["assignment_id"] else None
        assignment_id = str(uuid4())
        start, end = map(utc_text, proposal)
        if before:
            db.execute("UPDATE crew_assignments SET active = 0 WHERE id = ?", (before["assignment_id"],))
        db.execute(
            """INSERT INTO crew_assignments (id, slot_id, crew_id, starts_at_utc, ends_at_utc)
               VALUES (?, ?, ?, ?, ?)""", (assignment_id, slot["id"], crew_id, start, end),
        )
        after = {"assignment_id": assignment_id, "slot_id": slot["id"], "crew_id": crew_id,
                 "starts_at_utc": start, "ends_at_utc": end}
        event = "crew.assignment_changed" if before else "crew.assignment_created"
        self.record(db, actor, slot["flight_id"], event, reason, before, after)
        shortage = db.execute(
            "SELECT * FROM crew_scheduling_issues WHERE dedupe_key = ? AND state <> 'resolved'",
            (f"shortage:{slot['id']}",),
        ).fetchone()
        if shortage:
            self.review(db, actor, shortage, "resolved", "Slot filled by a confirmed assignment.")

    def auto(self, db, actor, flight, slots):
        changed = False
        rejected = {}
        proposal = self.proposed_interval(flight)
        for slot in slots:
            if slot["assignment_id"]:
                for flag in self.warnings(db, slot):
                    changed |= self.issue(db, actor, slot, flag, DETAILS[flag], crew_id=slot["crew_id"],
                                          key=f"policy:{slot['assignment_id']}:{flag}")
                continue
            candidates = self.candidates(db, slot, proposal)
            eligible = next((person for person in candidates if person["eligible"]), None)
            rejected[slot["id"]] = [person for person in candidates if not person["eligible"]]
            if eligible:
                self.assign(db, actor, slot, eligible["id"], proposal, "Automatic scheduling")
                changed = True
            else:
                reasons = sorted({reason for person in candidates for reason in person["reasons"]})
                detail = "No eligible crew member. " + (" ".join(reasons) if reasons else "No Miami candidate has the required role.")
                changed |= self.issue(db, actor, slot, "no_eligible_crew", detail, key=f"shortage:{slot['id']}")
        return changed, {"rejections": rejected}

    def mutate(self, operation, flight_id, actor, command, *, crew_id=None):
        request_hash = hashlib.sha256(json.dumps([operation, flight_id, command], sort_keys=True).encode()).hexdigest()
        with connect(self.path) as db, transaction(db):
            receipt = db.execute(
                """SELECT * FROM crew_scheduling_receipts WHERE actor = ? AND request_id = ?""",
                (actor, command["request_id"]),
            ).fetchone()
            if receipt:
                if receipt["request_hash"] != request_hash:
                    raise UpdateError(409, "Request ID is already associated with a different operation.")
                return receipt["response_code"], {**json.loads(receipt["response_json"]), "duplicate": True}
            flight = self.flight(db, flight_id)
            if crew_id is None and command["expected_revision"] != flight["scheduling_revision"]:
                raise UpdateError(409, "Scheduling revision is stale. Refresh before submitting again.")
            slots = self.slots(db, flight_id)
            if operation in {"auto", "manual"} and flight["status"] not in ELIGIBLE_STATUSES:
                raise UpdateError(409, "Only scheduled or delayed flights can receive assignments.")
            code, changed, result = 200, True, {}
            if operation == "auto":
                changed, result = self.auto(db, actor, flight, slots)
            elif operation in {"manual", "report"}:
                slot = next((item for item in slots if item["id"] == command["slot_id"]), None)
                if slot is None or (crew_id is not None and slot["crew_id"] != crew_id):
                    raise UpdateError(404, "Flight slot or active assignment not found.")
                if operation == "report":
                    changed = self.issue(db, actor, slot, "crew_concern", command["reason"], crew_id=crew_id)
                    result = {"message": "Scheduling concern recorded."}
                else:
                    proposal = self.proposed_interval(flight)
                    candidate = next((item for item in self.candidates(db, slot, proposal)
                                      if item["id"] == command["crew_id"]), None)
                    if candidate is None or not candidate["eligible"] or slot["crew_id"] == command["crew_id"]:
                        code, changed = 409, False
                        result = {"detail": "Assignment rejected. " + (
                            " ".join(candidate["reasons"]) if candidate and candidate["reasons"] else
                            "Choose an eligible candidate other than the current assignee."
                        )}
                    else:
                        self.assign(db, actor, slot, command["crew_id"], proposal, command["reason"])
            elif operation == "review":
                issue = db.execute(
                    "SELECT * FROM crew_scheduling_issues WHERE flight_id = ? AND id = ?",
                    (flight_id, command["issue_id"]),
                ).fetchone()
                if issue is None:
                    raise UpdateError(404, "Scheduling issue not found.")
                self.review(db, actor, issue, command["state"], command["reason"])
            if changed:
                db.execute("UPDATE flights SET scheduling_revision = scheduling_revision + 1 WHERE id = ?", (flight_id,))
            if crew_id is None and code == 200:
                result["board"] = self.board(db, flight_id)
            db.execute(
                "INSERT INTO crew_scheduling_receipts VALUES (?, ?, ?, ?, ?)",
                (actor, command["request_id"], request_hash, code, json.dumps(result)),
            )
        return code, {**result, "duplicate": False}
