"""How long old versions are kept, and the sweep that removes the rest."""

from __future__ import annotations

import logging
from itertools import groupby

from docspace.clock import Clock
from docspace.documents.holds import HoldStore
from docspace.documents.versions import VersionStore
from docspace.errors import Invalid, NotFound
from docspace.folders.tree import FolderTree
from docspace.storage.database import Database

DAY = 86_400_000
FEWEST_DAYS = 30
MOST_DAYS = 36_500

logger = logging.getLogger(__name__)


class RuleBook:
    """The rules as they were when loaded, for the length of one sweep."""

    def __init__(self, rules: dict[str, int], usual: int, tree: FolderTree) -> None:
        self._rules = rules
        self._usual = usual
        self._tree = tree
        self._known: dict[str, int] = {}

    @property
    def shortest(self) -> int:
        return min([self._usual, *self._rules.values()])

    def days_for(self, folder_id: str) -> int:
        """The rule of the nearest folder that has one, starting with the folder itself."""
        if folder_id not in self._known:
            self._known[folder_id] = next(
                (
                    self._rules[folder.id]
                    for folder in self._tree.lineage(folder_id)
                    if folder.id in self._rules
                ),
                self._usual,
            )
        return self._known[folder_id]


class RetentionRules:
    """Days count from when a text was written, not from when it was replaced.

    A text that stood for longer than its folder's rule can go on the day somebody replaces it.
    """

    def __init__(self, db: Database, tree: FolderTree, usual_days: int) -> None:
        self._db = db
        self._tree = tree
        self._usual_days = usual_days

    def set(self, folder_id: str, keep_days: int) -> None:
        if not FEWEST_DAYS <= keep_days <= MOST_DAYS:
            raise Invalid(f"versions can be kept for {FEWEST_DAYS} to {MOST_DAYS} days")
        self._db.run(
            "INSERT INTO retention_rules (folder_id, keep_days) VALUES (?, ?) "
            "ON CONFLICT (folder_id) DO UPDATE SET keep_days = excluded.keep_days",
            folder_id,
            keep_days,
        )

    def clear(self, folder_id: str) -> None:
        if not self._db.run("DELETE FROM retention_rules WHERE folder_id = ?", folder_id):
            raise NotFound("the folder has no rule of its own")

    def all(self) -> dict[str, int]:
        """The days each folder with a rule of its own keeps versions."""
        rows = self._db.all("SELECT folder_id, keep_days FROM retention_rules")
        return {row["folder_id"]: row["keep_days"] for row in rows}

    def load(self) -> RuleBook:
        return RuleBook(self.all(), self._usual_days, self._tree)


class Sweeper:
    def __init__(
        self, clock: Clock, versions: VersionStore, holds: HoldStore, rules: RetentionRules
    ) -> None:
        self._clock = clock
        self._versions = versions
        self._holds = holds
        self._rules = rules

    def run(self) -> int:
        """Delete what is due and return how many versions that was.

        Each document is done on its own, so a sweep that stops halfway loses no work and
        the next one finishes it.
        """
        now = self._clock.now()
        rules = self._rules.load()
        held = {hold.document_id for hold in self._holds.all()}
        newest = self._versions.newest_of_each()
        due = [
            old
            for old in self._versions.written_before(now - rules.shortest * DAY)
            if old.version.document_id not in held
            and (old.version.document_id, old.version.number) not in newest
            and old.version.authored_at < now - rules.days_for(old.folder_id) * DAY
        ]
        for document_id, group in groupby(due, key=lambda old: old.version.document_id):
            versions = list(group)
            self._versions.delete(versions[0].owner_id, [old.version for old in versions])
            logger.info("removed %d versions of document %s", len(versions), document_id)
        return len(due)
