"""Database migrations, applied in order and never edited once released."""

from __future__ import annotations

_FIRST_RELEASE = """
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    admin INTEGER NOT NULL
);
CREATE TABLE folders (
    id TEXT PRIMARY KEY,
    parent_id TEXT REFERENCES folders (id),
    owner_id TEXT NOT NULL REFERENCES users (id),
    name TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX folders_by_parent ON folders (parent_id);
CREATE TABLE documents (
    id TEXT PRIMARY KEY,
    folder_id TEXT NOT NULL REFERENCES folders (id),
    owner_id TEXT NOT NULL REFERENCES users (id),
    title TEXT NOT NULL,
    version INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX documents_by_folder ON documents (folder_id);
CREATE TABLE blobs (
    digest TEXT PRIMARY KEY,
    body TEXT NOT NULL
);
CREATE TABLE versions (
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    digest TEXT NOT NULL REFERENCES blobs (digest),
    author_id TEXT NOT NULL REFERENCES users (id),
    created_at INTEGER NOT NULL,
    PRIMARY KEY (document_id, number)
);
CREATE INDEX versions_by_digest ON versions (digest);
CREATE TABLE grants (
    item_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    role INTEGER NOT NULL,
    PRIMARY KEY (item_id, user_id)
);
CREATE INDEX grants_by_user ON grants (user_id)
"""

MIGRATIONS = (_FIRST_RELEASE,)
