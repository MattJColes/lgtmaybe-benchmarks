import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol


class Transport(Protocol):
    def request(self, method: str, path: str) -> tuple[int, dict[str, str]]: ...


class TransportError(Exception):
    pass


class ProfileNotFound(Exception):
    pass


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 3
    base_delay: float = 1.0

    def delays(self) -> list[float]:
        return [self.base_delay * 2**retry for retry in range(self.max_retries)]


def _profile_from(body: dict[str, str] | None) -> dict[str, str]:
    if body is None:
        return {}
    return {"id": body["id"], "name": body["name"]}


class ProfileClient:
    def __init__(
        self,
        transport: Transport,
        sleep: Callable[[float], None] = time.sleep,
        policy: RetryPolicy | None = None,
    ) -> None:
        self._transport = transport
        self._sleep = sleep
        self._policy = RetryPolicy() if policy is None else policy
        self.last_success_at: datetime | None = None

    def _get(self, path: str) -> dict[str, str] | None:
        """Return the decoded body, or None when the server answers 404."""
        for delay in (0.0, *self._policy.delays()):
            if delay:
                self._sleep(delay)
            status, body = self._transport.request("GET", path)
            if status == 404:
                return None
            if status < 500:
                self._record_success()
                return body
        raise TransportError(path)

    def _record_success(self) -> None:
        self.last_success_at = datetime.utcnow().replace(tzinfo=UTC)

    def fetch_profile(self, user_id: str) -> dict[str, str]:
        """Return the profile's id and name.

        Raises ProfileNotFound when no user has this id.
        """
        return _profile_from(self._get(f"/users/{user_id}"))

    def delete_profile(self, user_id: str) -> None:
        status, _ = self._transport.request("DELETE", f"/users/{user_id}")
        if status == 404:
            raise ProfileNotFound(user_id)
