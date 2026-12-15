"""Handlers for the webhook endpoints. The HTTP layer has already authenticated the user.

Admins manage webhooks. Every member can see the report, which leaves out full URLs.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from eventbox.dead_letters import DeadLetters
from eventbox.reports import Reports
from eventbox.signing import Signer
from eventbox.subscriptions import Subscription, Subscriptions
from eventbox.workspaces import Role, Workspaces


class WebhookApi:
    def __init__(
        self,
        workspaces: Workspaces,
        subscriptions: Subscriptions,
        dead_letters: DeadLetters,
        reports: Reports,
        signer: Signer,
    ) -> None:
        self._workspaces = workspaces
        self._subscriptions = subscriptions
        self._dead_letters = dead_letters
        self._reports = reports
        self._signer = signer

    def create_webhook(
        self, user: str, workspace_id: str, url: str, event_types: list[str]
    ) -> dict[str, Any]:
        """Add a webhook. Only this response and a rotation show the signing secret."""
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        return self._with_secret(self._subscriptions.create(workspace_id, url, event_types))

    def list_webhooks(self, user: str, workspace_id: str) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        webhooks = self._subscriptions.all(workspace_id)
        return {"webhooks": [_webhook_body(webhook) for webhook in webhooks]}

    def rotate_secret(self, user: str, workspace_id: str, webhook_id: str) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        return self._with_secret(self._subscriptions.rotate_secret(workspace_id, webhook_id))

    def pause_webhook(self, user: str, workspace_id: str, webhook_id: str) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        return _webhook_body(self._subscriptions.set_active(workspace_id, webhook_id, False))

    def resume_webhook(self, user: str, workspace_id: str, webhook_id: str) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        return _webhook_body(self._subscriptions.set_active(workspace_id, webhook_id, True))

    def delete_webhook(self, user: str, workspace_id: str, webhook_id: str) -> None:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        self._subscriptions.delete(workspace_id, webhook_id)

    def list_dead_letters(
        self, user: str, workspace_id: str, after: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        page = self._dead_letters.page(user, workspace_id, after, limit)
        return {
            "dead_letters": [asdict(letter) for letter in page.items],
            "next_after": page.next_after,
        }

    def replay_dead_letter(self, user: str, workspace_id: str, delivery_id: str) -> None:
        self._dead_letters.replay(user, workspace_id, delivery_id)

    def webhook_report(self, user: str, workspace_id: str, first: str, last: str) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id)
        return self._reports.build(workspace_id, first, last)

    def _with_secret(self, subscription: Subscription) -> dict[str, Any]:
        secret = self._signer.secret(subscription.id, subscription.secret_version)
        return {**_webhook_body(subscription), "secret": secret}


def _webhook_body(subscription: Subscription) -> dict[str, Any]:
    return {
        "id": subscription.id,
        "url": subscription.url,
        "event_types": list(subscription.event_types),
        "active": subscription.active,
    }
