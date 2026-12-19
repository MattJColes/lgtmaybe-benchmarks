"""Handlers for groups of people."""

from __future__ import annotations

from collections.abc import Collection

from docspace.access.groups import GroupStore
from docspace.api.fields import clean_line
from docspace.errors import Invalid, NotFound
from docspace.users import UserStore

LONGEST_NAME = 100
MOST_AT_ONCE = 200


class GroupApi:
    """Anyone can start a group. Its owner decides who is in it."""

    def __init__(self, users: UserStore, groups: GroupStore) -> None:
        self._users = users
        self._groups = groups

    def create(self, user_id: str, name: str) -> dict[str, str]:
        group = self._groups.create(clean_line(name, "a group name", LONGEST_NAME), user_id)
        return {"id": group.id, "name": group.name}

    def mine(self, user_id: str) -> list[dict[str, object]]:
        """The groups the person is in."""
        return [
            {"id": group.id, "name": group.name, "owner": group.owner_id == user_id}
            for group in self._groups.joined_by(user_id)
        ]

    def members(self, user_id: str, group_id: str) -> list[dict[str, str]]:
        """Who is in a group, for its members and its owner."""
        members = self._groups.members(group_id)
        if user_id not in members:
            self._groups.owned(user_id, group_id)
        people = self._users.many(members)
        return [
            {"id": person.id, "name": person.name}
            for person in sorted(people.values(), key=lambda person: (person.name, person.id))
        ]

    def rename(self, user_id: str, group_id: str, name: str) -> None:
        group = self._groups.owned(user_id, group_id)
        self._groups.rename(group.id, clean_line(name, "a group name", LONGEST_NAME))

    def change_members(
        self,
        user_id: str,
        group_id: str,
        add: Collection[str] = (),
        remove: Collection[str] = (),
    ) -> None:
        """Add and remove people. The owner can leave and still look after the group."""
        group = self._groups.owned(user_id, group_id)
        if len(add) + len(remove) > MOST_AT_ONCE:
            raise Invalid(f"change at most {MOST_AT_ONCE} people at once")
        if set(add) - self._users.many(add).keys():
            raise NotFound("no such user")
        self._groups.update_members(group.id, add=add, remove=remove)

    def hand_over(self, user_id: str, group_id: str, member_id: str) -> None:
        """Make another member the owner. The old owner stays in the group until they leave."""
        group = self._groups.owned(user_id, group_id)
        if member_id not in self._groups.members(group.id):
            raise Invalid("the new owner has to be in the group")
        self._groups.hand_over(group.id, member_id)

    def leave(self, user_id: str, group_id: str) -> None:
        if user_id not in self._groups.members(group_id):
            raise NotFound("no such group")
        self._groups.update_members(group_id, add=[], remove=[user_id])

    def delete(self, user_id: str, group_id: str) -> None:
        self._groups.delete(self._groups.owned(user_id, group_id).id)
