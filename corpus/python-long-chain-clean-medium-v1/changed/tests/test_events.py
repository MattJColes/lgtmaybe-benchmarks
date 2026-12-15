from __future__ import annotations

import pytest

from eventbox.errors import Conflict, Invalid, NotAllowed


@pytest.fixture
def api(box):
    return box.events


def test_published_events_are_listed_in_order(api):
    for number in range(3):
        api.publish("ana", "acme", f"k{number}", "order.created", {"number": number})
    first = api.list_events("ana", "acme", limit=2)
    assert [event["data"]["number"] for event in first["events"]] == [0, 1]
    rest = api.list_events("ana", "acme", after=first["next_after"], limit=1)
    assert [event["data"]["number"] for event in rest["events"]] == [2]
    assert rest["events"][0]["created_at"] == "2026-03-01T00:00:00.000+00:00"
    assert rest["next_after"] is None


def test_repeating_a_key_returns_the_first_event(api):
    first = api.publish("ana", "acme", "k", "order.created", {"a": 1, "b": 2})
    assert api.publish("ana", "acme", "k", "order.created", {"b": 2, "a": 1}) == first
    with pytest.raises(Conflict):
        api.publish("ana", "acme", "k", "order.created", {"a": 2})


def test_outsiders_cannot_publish_or_list(api):
    with pytest.raises(NotAllowed):
        api.publish("eve", "acme", "k", "order.created", {})
    with pytest.raises(NotAllowed):
        api.list_events("eve", "acme")


@pytest.mark.parametrize(
    ("type", "data"),
    [("Order Created", {}), ("order.created", [1]), ("order.created", {"n": float("nan")})],
)
def test_malformed_events_are_refused(api, type, data):
    with pytest.raises(Invalid):
        api.publish("ana", "acme", "k", type, data)
