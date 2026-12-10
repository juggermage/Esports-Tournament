from pathlib import Path
import sqlite3


SCHEMA = """
CREATE TABLE IF NOT EXISTS organizers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY,
    nickname TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tournaments (
    id INTEGER PRIMARY KEY,
    organizer_id INTEGER NOT NULL REFERENCES organizers(id),
    name TEXT NOT NULL,
    starts_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id),
    tournament_id INTEGER NOT NULL REFERENCES tournaments(id),
    registered_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY,
    tournament_id INTEGER NOT NULL REFERENCES tournaments(id),
    first_player_id INTEGER NOT NULL REFERENCES players(id),
    second_player_id INTEGER NOT NULL REFERENCES players(id),
    winner_id INTEGER REFERENCES players(id),
    scheduled_at TIMESTAMP NOT NULL,
    first_score INTEGER,
    second_score INTEGER,
    status TEXT NOT NULL CHECK (status IN ('Scheduled', 'In Progress', 'Completed', 'Cancelled')),
    CHECK (first_player_id <> second_player_id)
);
CREATE TABLE IF NOT EXISTS discord_outbox (
    id INTEGER PRIMARY KEY,
    match_id INTEGER NOT NULL UNIQUE REFERENCES matches(id),
    created_at TIMESTAMP NOT NULL,
    sent_at TIMESTAMP
);
"""

DEMO_ORGANIZER_ID = 1


def connect(database_path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(database_path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)
    with db:
        db.execute("INSERT OR IGNORE INTO organizers (id, name) VALUES (1, 'Organizer Demo')")
        db.executemany(
            "INSERT OR IGNORE INTO players (id, nickname) VALUES (?, ?)",
            [(1, "Nova"), (2, "Pixel")],
        )
        db.execute(
            """
            INSERT OR IGNORE INTO tournaments (id, organizer_id, name, starts_at)
            VALUES (1, 1, 'Demo Cup', '2026-12-10T17:00:00+00:00')
            """
        )
        db.executemany(
            """
            INSERT OR IGNORE INTO registrations (id, player_id, tournament_id, registered_at)
            VALUES (?, ?, 1, '2026-12-10T15:00:00+00:00')
            """,
            [(1, 1), (2, 2)],
        )
        db.executemany(
            """
            INSERT OR IGNORE INTO matches
                (id, tournament_id, first_player_id, second_player_id, scheduled_at, status)
            VALUES (?, 1, 1, 2, '2026-12-10T18:00:00+00:00', ?)
            """,
            [(1, "In Progress"), (2, "In Progress"), (3, "Scheduled")],
        )
