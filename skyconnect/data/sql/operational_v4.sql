CREATE TABLE flight_event_crew (
    outbox_id INTEGER NOT NULL REFERENCES outbox_events(id),
    crew_id TEXT NOT NULL REFERENCES crew_members(id),
    PRIMARY KEY (outbox_id, crew_id)
);

CREATE TRIGGER flight_event_crew_snapshot AFTER INSERT ON outbox_events
BEGIN
    INSERT INTO flight_event_crew (outbox_id, crew_id)
    SELECT DISTINCT NEW.id, a.crew_id FROM crew_assignments a
    JOIN crew_slots s ON s.id = a.slot_id
    WHERE s.flight_id = NEW.flight_id AND a.active = 1;
END;

CREATE TABLE bus_events (
    id TEXT PRIMARY KEY NOT NULL,
    producer TEXT NOT NULL CHECK (producer IN ('flight', 'crew')),
    producer_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    stream_position INTEGER NOT NULL,
    occurred_at_utc TEXT NOT NULL,
    published_at_utc TEXT NOT NULL,
    payload_json TEXT NOT NULL CHECK (json_valid(payload_json)),
    validation_error TEXT,
    UNIQUE (producer, producer_id),
    UNIQUE (producer, flight_id, stream_position)
);

CREATE TABLE event_deliveries (
    event_id TEXT NOT NULL REFERENCES bus_events(id),
    consumer TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'retry', 'completed', 'dead')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    cycle_attempts INTEGER NOT NULL DEFAULT 0 CHECK (cycle_attempts >= 0),
    replay_count INTEGER NOT NULL DEFAULT 0 CHECK (replay_count >= 0),
    eligible_at REAL NOT NULL,
    completed_at_utc TEXT,
    failure_kind TEXT CHECK (failure_kind IN ('transient', 'permanent')),
    failure_detail TEXT,
    failed_at_utc TEXT,
    PRIMARY KEY (event_id, consumer)
);

CREATE INDEX event_deliveries_due ON event_deliveries(consumer, state, eligible_at);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES bus_events(id),
    audience TEXT NOT NULL CHECK (audience IN ('public', 'crew', 'gate', 'operations')),
    recipient TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    flight_number TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    occurred_at_utc TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    CHECK ((audience = 'crew' AND recipient <> '') OR (audience <> 'crew' AND recipient = '')),
    UNIQUE (event_id, audience, recipient)
);

CREATE INDEX notifications_feed ON notifications(audience, recipient, occurred_at_utc DESC, id DESC);

CREATE TABLE notification_reads (
    notification_id INTEGER NOT NULL REFERENCES notifications(id),
    username TEXT NOT NULL,
    read_at_utc TEXT NOT NULL,
    PRIMARY KEY (notification_id, username)
);
