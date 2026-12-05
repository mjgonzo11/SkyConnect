ALTER TABLE historical_events ADD COLUMN producer TEXT CHECK (producer IN ('flight', 'crew'));
ALTER TABLE historical_events ADD COLUMN flight_id TEXT;
ALTER TABLE historical_events ADD COLUMN event_local_date TEXT;
ALTER TABLE historical_events ADD COLUMN flight_status TEXT
    CHECK (flight_status IN ('scheduled', 'delayed', 'cancelled', 'departed', 'arrived'));
ALTER TABLE historical_events ADD COLUMN issue_kind TEXT
    CHECK (issue_kind IN ('crew_concern', 'no_eligible_crew', 'insufficient_rest', 'excessive_duty'));

CREATE INDEX historical_events_reporting_date ON historical_events(hub_code, event_local_date)
    WHERE producer IS NOT NULL;

-- Existing aggregates stay visible in their original column but do not enter v2 reports.
ALTER TABLE daily_metrics ADD COLUMN sequenced_value INTEGER CHECK (sequenced_value >= 0);
ALTER TABLE daily_metrics ADD COLUMN legacy_value_frozen INTEGER NOT NULL DEFAULT 1
    CHECK (legacy_value_frozen IN (0, 1));

ALTER TABLE export_runs ADD COLUMN mode TEXT CHECK (mode IN ('manual', 'nightly'));
ALTER TABLE export_runs ADD COLUMN scheduled_period TEXT;
ALTER TABLE export_runs ADD COLUMN starting_watermark INTEGER CHECK (starting_watermark >= 0);
ALTER TABLE export_runs ADD COLUMN accepted_count INTEGER CHECK (accepted_count >= 0);
ALTER TABLE export_runs ADD COLUMN rejected_count INTEGER CHECK (rejected_count >= 0);
ALTER TABLE export_runs ADD COLUMN failure_code TEXT;

CREATE UNIQUE INDEX successful_nightly_period ON export_runs(scheduled_period)
    WHERE mode = 'nightly' AND status = 'succeeded';
CREATE INDEX export_run_watermark ON export_runs(status, mode, high_watermark);

CREATE TABLE historical_rejections (
    event_id TEXT PRIMARY KEY NOT NULL,
    source_sequence INTEGER NOT NULL UNIQUE CHECK (source_sequence > 0),
    rejection_code TEXT NOT NULL CHECK (rejection_code IN (
        'bus_validation_failed', 'unsupported_type', 'invalid_timestamp', 'invalid_payload', 'outside_hub'
    )),
    recorded_at_utc TEXT NOT NULL
);
