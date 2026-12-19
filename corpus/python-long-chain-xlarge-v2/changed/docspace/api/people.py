"""Handlers for managing the people in the workspace."""

from __future__ import annotations

from docspace.errors import Invalid, NotAllowed
from docspace.users import UserStore


class PeopleApi:
    def __init__(self, users: UserStore) -> None:
        self._users = users

    def add(self, user_id: str, name: str, email: str) -> dict[str, str]:
        if not self._users.get(user_id).admin:
            raise NotAllowed("only an administrator can add people")
        if not name.strip() or "@" not in email:
            raise Invalid("a person needs a name and an email address")
        user = self._users.add(name.strip(), email.strip())
        return {"id": user.id, "name": user.name}
