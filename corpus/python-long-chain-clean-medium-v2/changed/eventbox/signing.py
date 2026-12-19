"""Signs webhook requests, so that a receiver can tell they come from us.

The signature follows the Standard Webhooks layout: an HMAC-SHA256 over the message id,
the time of the attempt and the exact body.
"""

from __future__ import annotations

import base64
import hmac

SECRET_PREFIX = "whsec_"
MIN_KEY_BYTES = 32
ROTATION_OVERLAP_MS = 24 * 60 * 60 * 1000


class Signer:
    """Derives each webhook's secret from one service key, so no secret is stored."""

    def __init__(self, service_key: bytes) -> None:
        if len(service_key) < MIN_KEY_BYTES:
            raise ValueError(f"the service key needs at least {MIN_KEY_BYTES} bytes")
        self._service_key = service_key

    def secret(self, subscription_id: str, version: int) -> str:
        """The secret to show to the webhook's owner."""
        name = f"{subscription_id}:{version}".encode()
        derived = hmac.digest(self._service_key, name, "sha256")
        return SECRET_PREFIX + base64.b64encode(derived).decode()

    def headers(
        self,
        message_id: str,
        body: bytes,
        subscription_id: str,
        versions: list[int],
        now_ms: int,
    ) -> dict[str, str]:
        """Sign a request once with each secret version the receiver may be using."""
        timestamp = str(now_ms // 1000)
        signatures = [
            signature(self.secret(subscription_id, version), message_id, timestamp, body)
            for version in versions
        ]
        return {
            "webhook-id": message_id,
            "webhook-timestamp": timestamp,
            "webhook-signature": " ".join(signatures),
        }


def signing_versions(current: int, rotated_ms: int | None, now_ms: int) -> list[int]:
    """The current version, and the one before it for a day after a rotation.

    The overlap gives the receiver time to switch. It covers one earlier version only, so
    a second rotation within the day drops the oldest secret at once.
    """
    if rotated_ms is not None and now_ms < rotated_ms + ROTATION_OVERLAP_MS:
        return [current, current - 1]
    return [current]


def signature(secret: str, message_id: str, timestamp: str, body: bytes) -> str:
    key = base64.b64decode(secret.removeprefix(SECRET_PREFIX))
    content = f"{message_id}.{timestamp}.".encode() + body
    return "v1," + base64.b64encode(hmac.digest(key, content, "sha256")).decode()
