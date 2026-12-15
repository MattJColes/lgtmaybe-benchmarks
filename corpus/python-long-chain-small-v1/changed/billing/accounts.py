"""Customer accounts, their members and the partner directory."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field


class NotAllowed(Exception):
    """The user may not act on this account."""


@dataclass(frozen=True, slots=True)
class Account:
    id: str
    name: str
    plan_id: str
    members: frozenset[str]
    listed: bool = False
    negotiated_cents: Mapping[str, int] = field(default_factory=dict)


class AccountStore:
    def __init__(self, accounts: Iterable[Account]) -> None:
        self._accounts = {account.id: account for account in accounts}

    def get(self, account_id: str) -> Account:
        return self._accounts[account_id]

    def all(self) -> list[Account]:
        return sorted(self._accounts.values(), key=lambda account: account.id)

    def open_to(self, user: str, account_id: str) -> Account:
        """Return an account the user can open.

        Members can open their account. Listed accounts appear in the partner directory,
        so every signed-in user can open those.
        """
        account = self._accounts[account_id]
        if not account.listed:
            require_member(account, user)
        return account


def require_member(account: Account, user: str) -> None:
    if user not in account.members:
        raise NotAllowed(f"{user} is not a member of {account.id}")
