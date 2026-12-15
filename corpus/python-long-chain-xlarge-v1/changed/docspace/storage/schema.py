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

_FOLDER_SHARING = """
ALTER TABLE documents ADD COLUMN restricted INTEGER NOT NULL DEFAULT 0;
ALTER TABLE grants RENAME COLUMN user_id TO holder_id;
ALTER TABLE grants ADD COLUMN kind TEXT NOT NULL DEFAULT 'user';
CREATE TABLE groups (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    owner_id TEXT NOT NULL REFERENCES users (id)
);
CREATE TABLE group_members (
    group_id TEXT NOT NULL REFERENCES groups (id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users (id),
    PRIMARY KEY (group_id, user_id)
);
CREATE INDEX group_members_by_user ON group_members (user_id);
CREATE TABLE links (
    token_digest TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    created_by TEXT NOT NULL REFERENCES users (id),
    expires_at INTEGER NOT NULL,
    opened INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX links_by_document ON links (document_id);
CREATE INDEX links_by_expiry ON links (expires_at)
"""

_HISTORY_AND_STORAGE = """
ALTER TABLE versions ADD COLUMN authored_at INTEGER NOT NULL DEFAULT 0;
UPDATE versions SET authored_at = created_at;
ALTER TABLE versions ADD COLUMN label TEXT;
CREATE INDEX versions_by_age ON versions (authored_at);
ALTER TABLE blobs ADD COLUMN size INTEGER NOT NULL DEFAULT 0;
ALTER TABLE blobs ADD COLUMN refs INTEGER NOT NULL DEFAULT 0;
UPDATE blobs SET
    size = LENGTH(CAST(body AS BLOB)),
    refs = (SELECT COUNT(*) FROM versions WHERE versions.digest = blobs.digest);
DELETE FROM blobs WHERE refs = 0;
CREATE TABLE usage (
    owner_id TEXT PRIMARY KEY REFERENCES users (id),
    bytes INTEGER NOT NULL DEFAULT 0,
    limit_bytes INTEGER
);
INSERT INTO usage (owner_id, bytes)
    SELECT documents.owner_id, SUM(blobs.size)
    FROM versions
    JOIN documents ON documents.id = versions.document_id
    JOIN blobs ON blobs.digest = versions.digest
    GROUP BY documents.owner_id;
CREATE TABLE holds (
    document_id TEXT PRIMARY KEY REFERENCES documents (id),
    placed_by TEXT NOT NULL REFERENCES users (id),
    reason TEXT NOT NULL,
    placed_at INTEGER NOT NULL
);
CREATE TABLE retention_rules (
    folder_id TEXT PRIMARY KEY REFERENCES folders (id) ON DELETE CASCADE,
    keep_days INTEGER NOT NULL
);
CREATE TABLE drafts (
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    author_id TEXT NOT NULL REFERENCES users (id),
    body TEXT NOT NULL,
    saved_at INTEGER NOT NULL,
    PRIMARY KEY (document_id, author_id)
);
CREATE INDEX drafts_by_author ON drafts (author_id);
CREATE TABLE comments (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    parent_id TEXT REFERENCES comments (id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    author_id TEXT NOT NULL REFERENCES users (id),
    body TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    resolved_at INTEGER
);
CREATE INDEX comments_by_document ON comments (document_id, created_at);
CREATE INDEX comments_by_parent ON comments (parent_id)
"""

_ACTIVITY = """
CREATE TABLE events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES users (id),
    scope TEXT NOT NULL,
    document_id TEXT,
    title TEXT NOT NULL,
    version INTEGER NOT NULL,
    at INTEGER NOT NULL
);
CREATE INDEX events_by_document ON events (document_id, seq);
CREATE INDEX events_by_document_time ON events (document_id, at);
CREATE INDEX events_by_time ON events (at);
CREATE TABLE watchers (
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users (id),
    PRIMARY KEY (document_id, user_id)
);
CREATE INDEX watchers_by_user ON watchers (user_id);
INSERT INTO watchers (document_id, user_id) SELECT id, owner_id FROM documents;
CREATE TABLE digests (
    user_id TEXT PRIMARY KEY REFERENCES users (id),
    sent_through INTEGER NOT NULL,
    wanted INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE muted_notices (
    user_id TEXT NOT NULL REFERENCES users (id),
    kind TEXT NOT NULL,
    PRIMARY KEY (user_id, kind)
);
INSERT INTO digests (user_id, sent_through)
    SELECT owner_id, MAX(updated_at) FROM documents GROUP BY owner_id;
CREATE TABLE notices (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users (id),
    kind TEXT NOT NULL,
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    actor_id TEXT NOT NULL REFERENCES users (id),
    created_at INTEGER NOT NULL,
    read_at INTEGER
);
CREATE INDEX notices_by_user ON notices (user_id, created_at);
CREATE INDEX notices_by_document ON notices (document_id);
CREATE UNIQUE INDEX one_unread_notice ON notices (user_id, document_id, kind)
    WHERE read_at IS NULL;
CREATE TABLE jobs (
    name TEXT PRIMARY KEY,
    started_at INTEGER NOT NULL
)
"""

_FULL_TEXT_SEARCH = """
CREATE TABLE postings (
    term TEXT NOT NULL,
    document_id TEXT NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    weight INTEGER NOT NULL,
    PRIMARY KEY (term, document_id)
) WITHOUT ROWID;
CREATE INDEX postings_by_document ON postings (document_id);
CREATE TABLE index_queue (
    document_id TEXT PRIMARY KEY REFERENCES documents (id) ON DELETE CASCADE
);
INSERT INTO index_queue (document_id) SELECT id FROM documents
"""

MIGRATIONS = (
    _FIRST_RELEASE,
    _FOLDER_SHARING,
    _HISTORY_AND_STORAGE,
    _ACTIVITY,
    _FULL_TEXT_SEARCH,
)
