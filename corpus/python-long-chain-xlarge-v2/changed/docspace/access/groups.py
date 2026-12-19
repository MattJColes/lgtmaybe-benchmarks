"""Named groups of people that folders and documents can be shared with."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from docspace.access.changes import AccessChanges
from docspace.errors import Invalid, NotAllowed, NotFound
from docspace.ids import new_id
from docspace.storage.database import Database, marks


@dataclass(frozen=True, slots=True)
class Group:
    id: str
    name: str
    owner_id: str


class GroupStore:
    """Groups of people that items can be shared with. Only its owner manages a group."""

    def __init__(self, db: Database, changes: AccessChanges) -> None:
        self._db = db
        self._changes = changes

    def create(self, name: str, owner_id: str) -> Group:
        """Start a group with its owner as the first member."""
        group = Group(new_id(), name, owner_id)
        with self._db.transaction():
            self._db.run(
                "INSERT INTO groups (id, name, owner_id) VALUES (?, ?, ?)",
                group.id,
                group.name,
                group.owner_id,
            )
            self.update_members(group.id, add=[owner_id], remove=[])
        return group

    def get(self, group_id: str) -> Group:
        found = self.many([group_id])
        if group_id not in found:
            raise NotFound("no such group")
        return found[group_id]

    def many(self, group_ids: Iterable[str]) -> dict[str, Group]:
        """The groups that exist among these ids."""
        wanted = list(set(group_ids))
        rows = self._db.all(
            f"SELECT id, name, owner_id FROM groups WHERE id IN ({marks(wanted)})", *wanted
        )
        return {row["id"]: Group(row["id"], row["name"], row["owner_id"]) for row in rows}

    def owned(self, user_id: str, group_id: str) -> Group:
        """The group, for its owner only; to other members it exists but is not theirs."""
        group = self.get(group_id)
        if group.owner_id != user_id:
            if user_id in self.members(group_id):
                raise NotAllowed("only the owner of a group can change it")
            raise NotFound("no such group")
        return group

    def rename(self, group_id: str, name: str) -> None:
        self._db.run("UPDATE groups SET name = ? WHERE id = ?", name, group_id)

    def hand_over(self, group_id: str, new_owner_id: str) -> None:
        self._db.run("UPDATE groups SET owner_id = ? WHERE id = ?", new_owner_id, group_id)

    def joined_by(self, user_id: str) -> list[Group]:
        rows = self._db.all(
            "SELECT groups.* FROM groups JOIN group_members ON group_members.group_id = groups.id "
            "WHERE group_members.user_id = ? ORDER BY groups.name, groups.id",
            user_id,
        )
        return [Group(row["id"], row["name"], row["owner_id"]) for row in rows]

    def members(self, group_id: str) -> list[str]:
        rows = self._db.all(
            "SELECT user_id FROM group_members WHERE group_id = ? ORDER BY user_id", group_id
        )
        return [row["user_id"] for row in rows]

    def update_members(
        self, group_id: str, *, add: Collection[str], remove: Collection[str]
    ) -> None:
        """Add and remove members in one step. People already in or out stay as they are."""
        if set(add) & set(remove):
            raise Invalid("the same person cannot be both added and removed")
        with self._db.transaction():
            self._db.run_many(
                "INSERT OR IGNORE INTO group_members (group_id, user_id) VALUES (?, ?)",
                [(group_id, user_id) for user_id in add],
            )
            self._db.run_many(
                "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
                [(group_id, user_id) for user_id in remove],
            )
        self._changes.announce(group_id)

    def delete(self, group_id: str) -> None:
        """Delete a group together with everything that was shared with it."""
        with self._db.transaction():
            self._db.run("DELETE FROM grants WHERE holder_id = ?", group_id)
            self._db.run("DELETE FROM groups WHERE id = ?", group_id)
        self._changes.announce(group_id)
