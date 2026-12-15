import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

MAX_ATTEMPTS = 3


class Transport(Protocol):
    def request(self, method: str, path: str) -> tuple[int, dict[str, str]]: ...


class TransportError(Exception):
    pass


class ProfileNotFound(Exception):
    pass


def _profile_from(body: dict[str, str] | None) -> dict[str, str]:
    if body is None:
        return {}
    return {"id": body["id"], "name": body["name"]}


class ProfileClient:
    def __init__(self, transport: Transport, sleep: Callable[[float], None] = time.sleep) -> None:
        self._transport = transport
        self._sleep = sleep
        self.last_success_at: datetime | None = None

    def _get(self, path: str) -> dict[str, str] | None:
        """Return the decoded body, or None when the server answers 404."""
        for attempt in range(MAX_ATTEMPTS):
            if attempt:
                self._sleep(2 ** (attempt - 1))
            status, body = self._transport.request("GET", path)
            if status == 404:
                return None
            if status < 500:
                self.last_success_at = datetime.now(UTC)
                return body
        raise TransportError(path)

    def fetch_profile(self, user_id: str) -> dict[str, str]:
        return _profile_from(self._get(f"/users/{user_id}"))

    def delete_profile(self, user_id: str) -> None:
        status, _ = self._transport.request("DELETE", f"/users/{user_id}")
        if status == 404:
            raise ProfileNotFound(user_id)
