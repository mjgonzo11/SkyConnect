CREATE TABLE airports (
    code TEXT PRIMARY KEY NOT NULL CHECK (length(code) = 3),
    name TEXT NOT NULL,
    timezone TEXT NOT NULL
);

CREATE TABLE gates (
    id TEXT PRIMARY KEY NOT NULL,
    airport_code TEXT NOT NULL REFERENCES airports(code),
    code TEXT NOT NULL,
    UNIQUE (airport_code, code)
);

CREATE TABLE flights (
    id TEXT PRIMARY KEY NOT NULL,
    flight_number TEXT NOT NULL,
    origin_code TEXT NOT NULL REFERENCES airports(code),
    destination_code TEXT NOT NULL REFERENCES airports(code),
    scheduled_departure_utc TEXT NOT NULL,
    scheduled_arrival_utc TEXT NOT NULL,
    estimated_departure_utc TEXT,
    estimated_arrival_utc TEXT,
    status TEXT NOT NULL CHECK (status IN ('scheduled', 'delayed', 'cancelled', 'departed', 'arrived')),
    published_reason TEXT,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    CHECK (origin_code <> destination_code),
    CHECK (scheduled_departure_utc < scheduled_arrival_utc),
    UNIQUE (flight_number, origin_code, scheduled_departure_utc)
);

CREATE INDEX flights_origin_departure ON flights(origin_code, scheduled_departure_utc);
CREATE INDEX flights_destination_arrival ON flights(destination_code, scheduled_arrival_utc);

CREATE TABLE gate_assignments (
    id TEXT PRIMARY KEY NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    gate_id TEXT NOT NULL REFERENCES gates(id),
    starts_at_utc TEXT NOT NULL,
    ends_at_utc TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    CHECK (starts_at_utc < ends_at_utc)
);

CREATE UNIQUE INDEX flight_active_gate ON gate_assignments(flight_id) WHERE active = 1;
CREATE INDEX gate_assignment_span ON gate_assignments(gate_id, starts_at_utc, ends_at_utc)
    WHERE active = 1;

CREATE TABLE crew_members (
    id TEXT PRIMARY KEY NOT NULL,
    display_name TEXT NOT NULL,
    home_airport_code TEXT NOT NULL REFERENCES airports(code),
    crew_role TEXT NOT NULL CHECK (crew_role IN ('captain', 'first_officer', 'cabin_crew'))
);

CREATE TABLE crew_qualifications (
    crew_id TEXT NOT NULL REFERENCES crew_members(id),
    qualification_code TEXT NOT NULL,
    PRIMARY KEY (crew_id, qualification_code)
);

CREATE TABLE crew_availability (
    crew_id TEXT NOT NULL REFERENCES crew_members(id),
    starts_at_utc TEXT NOT NULL,
    ends_at_utc TEXT NOT NULL,
    CHECK (starts_at_utc < ends_at_utc),
    PRIMARY KEY (crew_id, starts_at_utc)
);

CREATE TABLE crew_duty_blocks (
    id TEXT PRIMARY KEY NOT NULL,
    crew_id TEXT NOT NULL REFERENCES crew_members(id),
    starts_at_utc TEXT NOT NULL,
    ends_at_utc TEXT NOT NULL,
    CHECK (starts_at_utc < ends_at_utc)
);

CREATE TABLE crew_slots (
    id TEXT PRIMARY KEY NOT NULL,
    flight_id TEXT NOT NULL REFERENCES flights(id),
    crew_role TEXT NOT NULL CHECK (crew_role IN ('captain', 'first_officer', 'cabin_crew')),
    slot_number INTEGER NOT NULL CHECK (slot_number > 0),
    UNIQUE (flight_id, crew_role, slot_number)
);

CREATE TABLE crew_assignments (
    id TEXT PRIMARY KEY NOT NULL,
    slot_id TEXT NOT NULL REFERENCES crew_slots(id),
    crew_id TEXT NOT NULL REFERENCES crew_members(id),
    starts_at_utc TEXT NOT NULL,
    ends_at_utc TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    CHECK (starts_at_utc < ends_at_utc)
);

CREATE UNIQUE INDEX crew_active_slot ON crew_assignments(slot_id) WHERE active = 1;
CREATE INDEX crew_assignment_span ON crew_assignments(crew_id, starts_at_utc, ends_at_utc)
    WHERE active = 1;
