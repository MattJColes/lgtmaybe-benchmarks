"""The SQLite database behind the service."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

BUSY_SECONDS = 5.0

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    workspace_id TEXT NOT NULL,
    user TEXT NOT NULL,
    role INTEGER NOT NULL,
    PRIMARY KEY (workspace_id, user)
);
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    workspace_id TEXT NOT NULL,
    key TEXT NOT NULL,
    type TEXT NOT NULL,
    data TEXT NOT NULL,
    created_ms INTEGER NOT NULL,
    UNIQUE (workspace_id, key)
);
CREATE INDEX IF NOT EXISTS events_by_workspace ON events (workspace_id, seq);

CREATE TABLE IF NOT EXISTS subscriptions (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    url TEXT NOT NULL,
    event_types TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    secret_version INTEGER NOT NULL DEFAULT 1,
    rotated_ms INTEGER,
    created_ms INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS subscriptions_by_workspace
    ON subscriptions (workspace_id, created_ms);

CREATE TABLE IF NOT EXISTS route_revisions (
    workspace_id TEXT PRIMARY KEY,
    revision INTEGER NOT NULL
);
CREATE TRIGGER IF NOT EXISTS subscription_added AFTER INSERT ON subscriptions BEGIN
    INSERT INTO route_revisions VALUES (NEW.workspace_id, 1)
        ON CONFLICT (workspace_id) DO UPDATE SET revision = revision + 1;
END;
CREATE TRIGGER IF NOT EXISTS subscription_changed AFTER UPDATE ON subscriptions BEGIN
    UPDATE route_revisions SET revision = revision + 1 WHERE workspace_id = NEW.workspace_id;
END;
CREATE TRIGGER IF NOT EXISTS subscription_removed AFTER DELETE ON subscriptions BEGIN
    UPDATE route_revisions SET revision = revision + 1 WHERE workspace_id = OLD.workspace_id;
END;

CREATE TABLE IF NOT EXISTS deliveries (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    workspace_id TEXT NOT NULL,
    subscription_id TEXT NOT NULL REFERENCES subscriptions (id) ON DELETE CASCADE,
    event_seq INTEGER NOT NULL REFERENCES events (seq),
    state TEXT NOT NULL DEFAULT 'pending'
        CHECK (state IN ('pending', 'held', 'delivered', 'dead')),
    attempts INTEGER NOT NULL DEFAULT 0,
    due_ms INTEGER NOT NULL,
    claim_token TEXT,
    last_error TEXT,
    created_ms INTEGER NOT NULL,
    finished_ms INTEGER,
    UNIQUE (event_seq, subscription_id)
);
CREATE INDEX IF NOT EXISTS deliveries_due ON deliveries (state, due_ms, seq);
CREATE INDEX IF NOT EXISTS deliveries_by_subscription ON deliveries (subscription_id, state);
CREATE INDEX IF NOT EXISTS deliveries_by_state ON deliveries (workspace_id, state, seq);
CREATE INDEX IF NOT EXISTS deliveries_by_time ON deliveries (workspace_id, created_ms);
CREATE INDEX IF NOT EXISTS deliveries_finished ON deliveries (finished_ms);
"""


class Database:
    """Opens one connection per transaction, so any thread or process may use it."""

    def __init__(self, path: Path) -> None:
        self._path = path
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
        finally:
            conn.close()

    @contextmanager
    def write(self) -> Iterator[sqlite3.Connection]:
        """Run a transaction that holds the write lock from its first statement."""
        with self._transaction("BEGIN IMMEDIATE") as conn:
            yield conn

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        with self._transaction("BEGIN") as conn:
            yield conn

    @contextmanager
    def _transaction(self, begin: str) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            conn.execute(begin)
            yield conn
            conn.execute("COMMIT")
        finally:
            # Closing before COMMIT discards the transaction.
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path, timeout=BUSY_SECONDS, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
