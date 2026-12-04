ALTER TABLE flights ADD COLUMN scheduling_revision INTEGER NOT NULL DEFAULT 1 CHECK (scheduling_revision > 0);
ALTER TABLE crew_members ADD COLUMN active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1));
ALTER TABLE crew_slots ADD COLUMN qualification_code TEXT NOT NULL DEFAULT 'DEMO-JET';

CREATE TRIGGER flight_scheduling_revision AFTER UPDATE OF version ON flights
WHEN NEW.version <> OLD.version
BEGIN
    UPDATE flights SET scheduling_revision = scheduling_revision + 1 WHERE id = NEW.id;
END;

CREATE TABLE crew_scheduling_issues (
    id TEXT PRIMARY KEY NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    slot_id TEXT NOT NULL REFERENCES crew_slots(id),
    crew_id TEXT REFERENCES crew_members(id),
    dedupe_key TEXT,
    kind TEXT NOT NULL,
    detail TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'acknowledged', 'resolved')),
    opened_at_utc TEXT NOT NULL,
    reviewed_at_utc TEXT,
    reviewed_by TEXT,
    review_note TEXT
);

CREATE UNIQUE INDEX crew_issue_unresolved_key ON crew_scheduling_issues(dedupe_key) WHERE state <> 'resolved';
CREATE INDEX crew_issues_flight ON crew_scheduling_issues(flight_id, opened_at_utc);

CREATE TABLE crew_scheduling_receipts (
    actor TEXT NOT NULL,
    request_id TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    response_code INTEGER NOT NULL,
    response_json TEXT NOT NULL,
    PRIMARY KEY (actor, request_id)
);

CREATE TABLE crew_scheduling_audit (
    id INTEGER PRIMARY KEY,
    actor TEXT NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    action TEXT NOT NULL,
    reason TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL,
    before_json TEXT NOT NULL,
    after_json TEXT NOT NULL
);

CREATE TABLE crew_outbox_events (
    id INTEGER PRIMARY KEY,
    audit_id INTEGER NOT NULL UNIQUE REFERENCES crew_scheduling_audit(id),
    flight_id TEXT NOT NULL REFERENCES flights(id),
    event_type TEXT NOT NULL,
    occurred_at_utc TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status = 'pending')
);
