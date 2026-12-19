"""Who belongs to a workspace, and in which role."""

from __future__ import annotations

from enum import IntEnum

from eventbox.db import Database
from eventbox.errors import NotAllowed


class Role(IntEnum):
    MEMBER = 1
    ADMIN = 2


class Workspaces:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add_member(self, workspace_id: str, user: str, role: Role) -> None:
        """Add a user, or change the role of one who already belongs."""
        with self._db.write() as conn:
            conn.execute(
                "INSERT INTO members (workspace_id, user, role) VALUES (?, ?, ?)"
                " ON CONFLICT (workspace_id, user) DO UPDATE SET role = excluded.role",
                (workspace_id, user, role),
            )

    def require(self, user: str, workspace_id: str, role: Role = Role.MEMBER) -> None:
        """Raise NotAllowed unless the user has at least this role.

        An unknown workspace gives the same error, so outsiders cannot probe for names.
        """
        with self._db.read() as conn:
            row = conn.execute(
                "SELECT role FROM members WHERE workspace_id = ? AND user = ?",
                (workspace_id, user),
            ).fetchone()
        if row is None or row["role"] < role:
            raise NotAllowed(f"{role.name.lower()} access is required")
