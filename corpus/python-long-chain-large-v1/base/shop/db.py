"""The catalogue's SQLite database.

The shop runs as one process with one connection. Stores write without committing; the
handler or job that starts a change wraps it in ``with db:`` so it is saved whole or not at all.
"""

from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS products_by_category ON products (category, name);
CREATE TABLE IF NOT EXISTS revisions (
    id INTEGER PRIMARY KEY,
    author TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prices (
    sku TEXT PRIMARY KEY REFERENCES products,
    pence INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS price_changes (
    id INTEGER PRIMARY KEY,
    revision INTEGER NOT NULL REFERENCES revisions,
    sku TEXT NOT NULL REFERENCES products,
    pence INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS price_changes_by_sku ON price_changes (sku);
CREATE TABLE IF NOT EXISTS stock (
    sku TEXT PRIMARY KEY REFERENCES products,
    quantity INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_changes (
    id INTEGER PRIMARY KEY,
    revision INTEGER NOT NULL REFERENCES revisions,
    sku TEXT NOT NULL REFERENCES products,
    quantity INTEGER NOT NULL
);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


def start_revision(db: sqlite3.Connection, author: str) -> int:
    """Open a revision, which records who made a change."""
    row = db.execute("INSERT INTO revisions (author) VALUES (?) RETURNING id", (author,)).fetchone()
    return int(row["id"])
