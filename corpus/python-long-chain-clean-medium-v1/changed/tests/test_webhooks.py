from __future__ import annotations

import json
import threading

import pytest

from eventbox.deliveries import LEASE_MS, RETENTION_MS
from eventbox.errors import Conflict, Invalid, NotAllowed, NotFound
from eventbox.receiver import verify
from eventbox.retry import MAX_ATTEMPTS, next_wait
from eventbox.transport import Outcome

DAY_MS = 24 * 60 * 60 * 1000
URL = "https://hooks.example.com/in?token=t"


def add_webhook(box, types=("*",)):
    return box.webhooks.create_webhook("ana", "acme", URL, list(types))


def publish(box, key="k", type="order.created"):
    return box.events.publish("ana", "acme", key, type, {"number": 1})


def drain(box):
    while box.worker.run_once():
        pass


def fail_for_good(box, key="k"):
    publish(box, key)
    box.sender.planned = [Outcome(status=410)]
    drain(box)


def dead_letters(box):
    return box.webhooks.list_dead_letters("ana", "acme")["dead_letters"]


def test_a_signed_event_reaches_only_matching_webhooks(box):
    webhook = add_webhook(box, ["order.created"])
    add_webhook(box, ["order.paid"])
    event = publish(box)
    publish(box)
    drain(box)
    (request,) = box.sender.requests
    assert json.loads(request.body)["id"] == event["id"]
    assert verify(webhook["secret"], request.headers, request.body, box.now / 1000)


def test_failed_attempts_back_off_until_the_delivery_is_dead(box):
    add_webhook(box)
    publish(box)
    box.sender.planned = [Outcome(error="the connection failed")] * MAX_ATTEMPTS
    waits = []
    while not dead_letters(box):
        started = box.now
        while not box.worker.run_once():
            box.now += 1_000
        waits.append((box.now - started) // 1000)
    assert len(box.sender.requests) == MAX_ATTEMPTS
    for waited, planned in zip(waits[1:], (30, 120, 600, 3_600, 21_600), strict=True):
        assert planned <= waited <= planned * 1.2 + 1
    assert dead_letters(box)[0]["error"] == "the connection failed"


def test_a_receiver_can_ask_for_a_longer_wait_but_not_a_shorter_one():
    for attempts, asked, waited in ((1, 300, 300), (2, 5, 120), (1, 10**8, 3_600)):
        busy = Outcome(status=503, retry_after=asked)
        assert next_wait(attempts, busy, lambda: 0.0) == waited


def test_a_lapsed_claim_cannot_change_the_delivery(box):
    add_webhook(box)
    publish(box)
    slow = box.queue.claim()
    assert box.queue.claim() is None
    box.now += LEASE_MS
    current = box.queue.claim()
    assert (current.id, current.attempts) == (slow.id, 2)
    assert not box.queue.bury(slow, "too late")
    assert box.queue.succeed(current)


def test_workers_that_keep_stopping_use_up_the_attempts(box):
    add_webhook(box)
    publish(box)
    for _ in range(MAX_ATTEMPTS):
        assert box.queue.claim() is not None
        box.now += LEASE_MS
    assert box.queue.claim() is None
    assert dead_letters(box)[0]["error"] == "the last attempt ended without a result"


def test_replay_starts_again_under_the_same_message_id(box):
    add_webhook(box)
    fail_for_good(box)
    (letter,) = dead_letters(box)
    with pytest.raises(NotFound):
        box.webhooks.replay_dead_letter("olu", "other", letter["id"])
    box.webhooks.replay_dead_letter("ana", "acme", letter["id"])
    with pytest.raises(NotFound):
        box.webhooks.replay_dead_letter("ana", "acme", letter["id"])
    drain(box)
    first, second = box.sender.requests
    assert first.headers["webhook-id"] == second.headers["webhook-id"] == letter["id"]


def test_a_paused_webhook_holds_its_queue_and_skips_new_events(box):
    webhook = add_webhook(box)
    fail_for_good(box, "dead")
    publish(box, "waiting")
    box.webhooks.pause_webhook("ana", "acme", webhook["id"])
    publish(box, "skipped")
    box.webhooks.replay_dead_letter("ana", "acme", dead_letters(box)[0]["id"])
    assert not box.worker.run_once()
    box.webhooks.resume_webhook("ana", "acme", webhook["id"])
    drain(box)
    assert len(box.sender.requests) == 3


def test_an_attempt_that_fails_during_a_pause_stays_held(box):
    webhook = add_webhook(box)
    publish(box)
    claim = box.queue.claim()
    box.webhooks.pause_webhook("ana", "acme", webhook["id"])
    assert box.queue.reschedule(claim, 1.5, "the connection failed")
    box.now += 1_500
    assert not box.worker.run_once()
    box.webhooks.resume_webhook("ana", "acme", webhook["id"])
    assert box.worker.run_once()


def test_the_worker_finishes_its_attempt_when_asked_to_stop(box):
    add_webhook(box)
    publish(box, "k1")
    publish(box, "k2")
    stop = threading.Event()
    box.sender.post = lambda *_: stop.set() or Outcome(status=200)
    box.worker.run(stop)
    report = box.webhooks.webhook_report("max", "acme", "2026-03-01", "2026-03-01")
    assert (report["total"]["delivered"], report["total"]["waiting"]) == (1, 1)


def test_both_secrets_sign_for_a_day_after_rotation(box):
    old = add_webhook(box)
    new = box.webhooks.rotate_secret("ana", "acme", old["id"])
    for key, secrets in (("k1", 2), ("k2", 1)):
        publish(box, key)
        drain(box)
        request = box.sender.requests[-1]
        assert verify(new["secret"], request.headers, request.body, box.now / 1000)
        assert len(request.headers["webhook-signature"].split()) == secrets
        box.now += DAY_MS
    assert new["secret"] != old["secret"]


def test_deleting_a_webhook_removes_its_deliveries(box):
    webhook = add_webhook(box)
    fail_for_good(box)
    publish(box, "waiting")
    box.webhooks.delete_webhook("ana", "acme", webhook["id"])
    publish(box, "later")
    assert not box.worker.run_once()
    assert dead_letters(box) == box.webhooks.list_webhooks("ana", "acme")["webhooks"] == []


def test_the_report_covers_both_end_days(box):
    good, bad = add_webhook(box, ["order.paid"]), add_webhook(box, ["order.created"])
    publish(box, "k1", "order.paid")
    drain(box)
    box.now += 2 * DAY_MS - 1
    fail_for_good(box, "k2")
    box.now += 1
    publish(box, "k3")
    report = box.webhooks.webhook_report("max", "acme", "2026-03-01", "2026-03-02")
    rows = {row["id"]: row for row in report["webhooks"]}
    assert rows[good["id"]]["success_rate"] == rows[bad["id"]]["failure_share"] == 1.0
    assert report["total"]["success_rate"] == 0.5
    assert report["total"]["waiting"] == 0
    for first, last in (("2026-03-02", "2026-03-01"), ("2026-01-01", "2026-03-01"), ("x", "x")):
        with pytest.raises(Invalid):
            box.webhooks.webhook_report("max", "acme", first, last)


def test_old_finished_deliveries_are_pruned(box):
    add_webhook(box)
    fail_for_good(box)
    box.now += RETENTION_MS
    assert box.queue.prune() == 0
    box.now += 1
    assert box.queue.prune() == 1


def test_only_admins_manage_webhooks(box):
    webhook = add_webhook(box)
    api = box.webhooks
    for call, argument in (
        (api.rotate_secret, webhook["id"]),
        (api.pause_webhook, webhook["id"]),
        (api.delete_webhook, webhook["id"]),
        (api.replay_dead_letter, "any"),
        (api.list_dead_letters, 0),
    ):
        with pytest.raises(NotAllowed):
            call("max", "acme", argument)
    with pytest.raises(NotFound):
        api.rotate_secret("olu", "other", webhook["id"])


def test_webhook_settings_are_checked(box):
    for types in ([], ["*", "order.paid"], ["Order Paid"], "order.paid"):
        with pytest.raises(Invalid):
            box.webhooks.create_webhook("ana", "acme", URL, types)
    for _ in range(20):
        add_webhook(box)
    with pytest.raises(Conflict):
        add_webhook(box)
