CREATE TABLE passengers (
    id TEXT PRIMARY KEY NOT NULL,
    display_name TEXT NOT NULL
);

CREATE TABLE bookings (
    reference TEXT PRIMARY KEY NOT NULL,
    passenger_id TEXT NOT NULL REFERENCES passengers(id)
);

CREATE TABLE flight_inventory (
    id TEXT PRIMARY KEY NOT NULL,
    operational_id TEXT UNIQUE,
    flight_number TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    departure_zone TEXT NOT NULL,
    arrival_zone TEXT NOT NULL,
    scheduled_departure TEXT,
    scheduled_arrival TEXT
);

CREATE TABLE cabin_inventory (
    flight_id TEXT NOT NULL REFERENCES flight_inventory(id),
    cabin TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    reserved INTEGER NOT NULL CHECK (reserved BETWEEN 0 AND capacity),
    PRIMARY KEY (flight_id, cabin)
);

CREATE TABLE itinerary_segments (
    reference TEXT NOT NULL REFERENCES bookings(reference),
    sequence INTEGER NOT NULL CHECK (sequence >= 1),
    flight_id TEXT NOT NULL REFERENCES flight_inventory(id),
    PRIMARY KEY (reference, sequence)
);
