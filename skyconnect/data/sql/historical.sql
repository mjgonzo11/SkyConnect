CREATE TABLE historical_events (
    event_id TEXT PRIMARY KEY NOT NULL,
    source_sequence INTEGER NOT NULL UNIQUE CHECK (source_sequence > 0),
    event_type TEXT NOT NULL,
    hub_code TEXT NOT NULL CHECK (length(hub_code) = 3),
    occurred_at_utc TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL
);

CREATE TABLE daily_metrics (
    hub_code TEXT NOT NULL CHECK (length(hub_code) = 3),
    service_date TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value INTEGER NOT NULL CHECK (metric_value >= 0),
    PRIMARY KEY (hub_code, service_date, metric_name)
);

CREATE TABLE export_runs (
    id TEXT PRIMARY KEY NOT NULL,
    started_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    high_watermark INTEGER NOT NULL CHECK (high_watermark >= 0),
    status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
    CHECK ((status = 'running' AND completed_at_utc IS NULL)
        OR (status <> 'running' AND completed_at_utc IS NOT NULL))
);
