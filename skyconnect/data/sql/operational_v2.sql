ALTER TABLE flights ADD COLUMN confirmed_at_utc TEXT;
ALTER TABLE flights ADD COLUMN status_observed_at_utc TEXT;

CREATE TABLE flight_status_audit (
    id INTEGER PRIMARY KEY,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    source TEXT NOT NULL CHECK (source IN ('operations', 'simulated_feed')),
    actor TEXT NOT NULL,
    request_id TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    reason TEXT NOT NULL,
    confirmed_at_utc TEXT NOT NULL,
    before_json TEXT NOT NULL,
    after_json TEXT NOT NULL,
    UNIQUE (source, actor, request_id)
);

CREATE TABLE outbox_events (
    id INTEGER PRIMARY KEY,
    audit_id INTEGER NOT NULL UNIQUE REFERENCES flight_status_audit(id),
    event_type TEXT NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    aggregate_version INTEGER NOT NULL CHECK (aggregate_version > 0),
    occurred_at_utc TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status = 'pending'),
    UNIQUE (flight_id, aggregate_version)
);
