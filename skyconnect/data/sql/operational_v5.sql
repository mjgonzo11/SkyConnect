CREATE TABLE event_export_sequence (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE REFERENCES bus_events(id)
);

INSERT INTO event_export_sequence (event_id)
SELECT id FROM bus_events ORDER BY published_at_utc, producer, producer_id, id;

CREATE TRIGGER assign_event_export_sequence AFTER INSERT ON bus_events
BEGIN
    INSERT INTO event_export_sequence (event_id) VALUES (NEW.id);
END;
