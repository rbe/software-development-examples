-- The instruments of a small music school, and who has them at home.
PRAGMA foreign_keys = ON;

CREATE TABLE families (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    phone TEXT NOT NULL
);

CREATE TABLE instruments (
    id   INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    size TEXT NOT NULL
);

CREATE TABLE loans (
    id            INTEGER PRIMARY KEY,
    instrument_id INTEGER NOT NULL REFERENCES instruments (id),
    family_id     INTEGER NOT NULL REFERENCES families (id),
    since         TEXT NOT NULL,
    returned      TEXT -- NULL: still at home with the family
);

-- An instrument can be in one place only.
CREATE UNIQUE INDEX one_place ON loans (instrument_id) WHERE returned IS NULL;

INSERT INTO families (id, name, phone) VALUES
    (1, 'Brandt', '555 0142'),
    (2, 'Okafor', '555 0117'),
    (3, 'Lindqvist', '555 0163');

INSERT INTO instruments (id, kind, size) VALUES
    (1, 'violin', '1/4'),
    (2, 'violin', '1/2'),
    (3, 'cello', '1/2'),
    (4, 'clarinet', 'full');

INSERT INTO loans (instrument_id, family_id, since, returned) VALUES
    (1, 1, '2025-09-08', '2026-09-07'),
    (3, 1, '2026-02-02', NULL),
    (1, 2, '2026-09-14', NULL),
    (4, 2, '2026-03-16', '2026-07-20');
