"""For Python services that receive our webhooks: checks that a request is genuine."""

from __future__ import annotations

import hmac
import re
import time
from collections.abc import Mapping

from eventbox.signing import signature

TOLERANCE_SECONDS = 300
TIMESTAMP = re.compile(r"[0-9]{1,12}")


class NotGenuine(Exception):
    """The request was not signed with this secret, or is too old to trust."""


def verify(secret: str, headers: Mapping[str, str], body: bytes, now: float | None = None) -> str:
    """Return the message id of a genuine request, or raise NotGenuine.

    Pass the body exactly as it was received. A message can arrive more than once with the
    same id, so store the id with the work it caused and skip ids already seen.
    """
    values = {name.lower(): value for name, value in headers.items()}
    message_id = values.get("webhook-id", "")
    timestamp = values.get("webhook-timestamp", "")
    if not message_id or not message_id.isascii() or not TIMESTAMP.fullmatch(timestamp):
        raise NotGenuine("the signature headers are missing or malformed")
    current = time.time() if now is None else now
    if abs(current - int(timestamp)) > TOLERANCE_SECONDS:
        raise NotGenuine("the request is too old or too new")
    expected = signature(secret, message_id, timestamp, body).encode()
    offered = values.get("webhook-signature", "").split()
    if not any(hmac.compare_digest(expected, item.encode(errors="replace")) for item in offered):
        raise NotGenuine("no signature matches")
    return message_id
