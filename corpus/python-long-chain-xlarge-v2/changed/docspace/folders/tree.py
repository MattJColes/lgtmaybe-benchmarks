"""Questions about where a folder sits among the others."""

from __future__ import annotations

from collections.abc import Iterator

from docspace.access.changes import EVERYONE, AccessChanges
from docspace.errors import Invalid
from docspace.folders.store import Folder, FolderStore
from docspace.storage.database import Database

MAX_DEPTH = 40


class FolderTree:
    def __init__(self, db: Database, folders: FolderStore, changes: AccessChanges) -> None:
        self._db = db
        self._folders = folders
        self._changes = changes

    def lineage(self, folder_id: str) -> list[Folder]:
        """The folder and everything above it, nearest first; empty if it does not exist."""
        rows = self._db.all(
            "WITH RECURSIVE above (id, parent_id, owner_id, name, steps) AS ("
            "  SELECT id, parent_id, owner_id, name, 0 FROM folders WHERE id = ?"
            "  UNION ALL"
            "  SELECT folders.id, folders.parent_id, folders.owner_id, folders.name, steps + 1"
            "  FROM folders JOIN above ON folders.id = above.parent_id"
            ") SELECT * FROM above ORDER BY steps",
            folder_id,
        )
        return [Folder(row["id"], row["parent_id"], row["owner_id"], row["name"]) for row in rows]

    def climb(self, folder_id: str) -> Iterator[Folder]:
        """The folder, then each one above it up to the top."""
        folder = self._folders.get(folder_id)
        yield folder
        while folder.parent_id is not None:
            folder = self._folders.get(folder.parent_id)
            yield folder

    def below(self, folder_id: str) -> frozenset[str]:
        """The ids of the folder and everything under it."""
        return frozenset(self._depths_below(folder_id))

    def check_depth(self, parent_id: str, levels: int = 1) -> None:
        """Raise if adding this many levels under a folder would nest too deeply."""
        if len(self.lineage(parent_id)) + levels > MAX_DEPTH:
            raise Invalid(f"folders can be nested at most {MAX_DEPTH} deep")

    def move(self, folder_id: str, parent_id: str | None) -> None:
        """Put a folder somewhere else, with everything in it.

        Shares on the folders above apply to all of it, so anyone's access can change.
        """
        if parent_id is not None:
            if any(folder.id == folder_id for folder in self.climb(parent_id)):
                raise Invalid("a folder cannot go inside itself")
            self.check_depth(parent_id, max(self._depths_below(folder_id).values()) + 1)
        self._db.run("UPDATE folders SET parent_id = ? WHERE id = ?", parent_id, folder_id)
        self._changes.announce(EVERYONE)

    def delete(self, folder_id: str) -> None:
        """Delete an empty folder; the database refuses one that still holds anything."""
        self._db.run("DELETE FROM folders WHERE id = ?", folder_id)
        self._changes.announce(EVERYONE)

    def _depths_below(self, folder_id: str) -> dict[str, int]:
        rows = self._db.all(
            "WITH RECURSIVE under (id, steps) AS ("
            "  SELECT id, 0 FROM folders WHERE id = ?"
            "  UNION ALL"
            "  SELECT folders.id, steps + 1 FROM folders JOIN under ON folders.parent_id = under.id"
            ") SELECT id, steps FROM under",
            folder_id,
        )
        return {row["id"]: row["steps"] for row in rows}
