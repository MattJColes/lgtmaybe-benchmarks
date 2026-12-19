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
CREATE INDEX IF NOT EXISTS price_changes_by_revision ON price_changes (revision);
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

SUPPLIER_SCHEMA = """
CREATE TABLE IF NOT EXISTS suppliers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    columns TEXT NOT NULL,
    category_map TEXT NOT NULL,
    image_url TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS supplier_links (
    supplier_id TEXT NOT NULL REFERENCES suppliers,
    code TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES products,
    PRIMARY KEY (supplier_id, code, sku)
);
CREATE TABLE IF NOT EXISTS offers (
    supplier_id TEXT NOT NULL REFERENCES suppliers,
    code TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES products,
    cost INTEGER NOT NULL,
    currency TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    image TEXT NOT NULL,
    PRIMARY KEY (supplier_id, code, sku)
);
CREATE INDEX IF NOT EXISTS offers_by_sku ON offers (sku);
CREATE TABLE IF NOT EXISTS drafts (
    supplier_id TEXT NOT NULL REFERENCES suppliers,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    PRIMARY KEY (supplier_id, code)
);
CREATE TABLE IF NOT EXISTS order_lines (
    id INTEGER PRIMARY KEY,
    supplier_id TEXT NOT NULL REFERENCES suppliers,
    code TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_cost INTEGER NOT NULL,
    due TEXT NOT NULL,
    received INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS order_lines_by_supplier ON order_lines (supplier_id, received);
CREATE TABLE IF NOT EXISTS images (
    supplier_id TEXT NOT NULL REFERENCES suppliers,
    name TEXT NOT NULL,
    file TEXT NOT NULL,
    PRIMARY KEY (supplier_id, name)
);
CREATE TABLE IF NOT EXISTS rates (
    currency TEXT PRIMARY KEY,
    rate TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS markups (
    sku TEXT PRIMARY KEY REFERENCES products,
    percent INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (
    name TEXT PRIMARY KEY,
    position INTEGER NOT NULL
);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA + SUPPLIER_SCHEMA)
    return db


def start_revision(db: sqlite3.Connection, author: str) -> int:
    """Open a revision, which records who made a change."""
    row = db.execute("INSERT INTO revisions (author) VALUES (?) RETURNING id", (author,)).fetchone()
    return int(row["id"])
