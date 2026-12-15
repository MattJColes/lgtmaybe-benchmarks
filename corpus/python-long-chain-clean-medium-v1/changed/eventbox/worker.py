"""Sends queued deliveries.

A worker handles one delivery at a time, in the order they fell due. Webhooks share the
queue without a quota, so a slow receiver can occupy a worker for the sender's time limit on
each attempt; run more worker processes, or pause that webhook, if the queue falls behind.
Deliveries can arrive out of order and more than once, and the message id identifies repeats.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable

from eventbox.clock import iso, now_ms
from eventbox.deliveries import Claim, Deliveries
from eventbox.events import Event
from eventbox.retry import next_wait
from eventbox.signing import Signer, signing_versions
from eventbox.transport import Outcome, Sender

log = logging.getLogger(__name__)

IDLE_SECONDS = 1.0
PRUNE_EVERY_MS = 60 * 60 * 1000


class Worker:
    def __init__(
        self,
        deliveries: Deliveries,
        sender: Sender,
        signer: Signer,
        clock: Callable[[], int] = now_ms,
    ) -> None:
        self._deliveries = deliveries
        self._sender = sender
        self._signer = signer
        self._clock = clock
        self._prune_due_ms = 0

    def run(self, stop: threading.Event) -> None:
        """Work until asked to stop. An attempt that has started is finished first."""
        while not stop.is_set():
            try:
                self._prune_if_due()
                busy = self.run_once()
            except Exception:
                # A failed claim or result is picked up again when its lease ends.
                log.exception("the delivery worker failed; continuing")
                busy = False
            if not busy:
                stop.wait(IDLE_SECONDS)

    def run_once(self) -> bool:
        """Attempt one due delivery. False if nothing was due."""
        claim = self._deliveries.claim()
        if claim is None:
            return False
        outcome = self._attempt(claim)
        if not self._settle(claim, outcome):
            log.warning("delivery %s was taken over or removed during its attempt", claim.id)
        return True

    def _attempt(self, claim: Claim) -> Outcome:
        now = self._clock()
        body = render_body(claim.event)
        versions = signing_versions(claim.secret_version, claim.rotated_ms, now)
        headers = self._signer.headers(claim.id, body, claim.subscription_id, versions, now)
        return self._sender.post(claim.url, body, headers)

    def _settle(self, claim: Claim, outcome: Outcome) -> bool:
        # The URL stays out of the log because receivers often put a token in it.
        result = outcome.error or f"the receiver answered {outcome.status}"
        log.info("delivery %s, attempt %d: %s", claim.id, claim.attempts, result)
        if outcome.accepted:
            return self._deliveries.succeed(claim)
        wait = next_wait(claim.attempts, outcome)
        if wait is None:
            return self._deliveries.bury(claim, result)
        return self._deliveries.reschedule(claim, wait, result)

    def _prune_if_due(self) -> None:
        now = self._clock()
        if now >= self._prune_due_ms:
            self._prune_due_ms = now + PRUNE_EVERY_MS
            self._deliveries.prune()


def render_body(event: Event) -> bytes:
    """The request body, which is the same for every attempt."""
    content = {
        "id": event.id,
        "type": event.type,
        "created_at": iso(event.created_ms),
        "data": event.data,
    }
    return json.dumps(content, separators=(",", ":")).encode()
