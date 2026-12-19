from datetime import date

import pytest

from billing.accounts import Account, AccountStore, NotAllowed
from billing.alerts import AlertSettings, DeliveryFailed
from billing.api import BillingApi
from billing.collector import Reading, collect
from billing.events import EventStore, StoreBusy
from billing.invoices import InvoiceStore
from billing.periods import days_in, month_period
from billing.rating import overage
from billing.rollups import UsageBook

ACME = Account("acme", "Acme", "team", frozenset({"ana"}))
DAY = date(2026, 3, 10)


class FakeMailer:
    def __init__(self, failures: int = 0) -> None:
        self.sent: dict[str, str] = {}
        self._failures = failures

    def send(self, to: str, text: str, *, key: str) -> None:
        self.sent.setdefault(key, text)
        if self._failures:
            self._failures -= 1
            raise DeliveryFailed(to)


def make_api(events: EventStore, mailer: FakeMailer | None = None) -> BillingApi:
    return BillingApi(
        AccountStore([ACME]),
        InvoiceStore(),
        UsageBook(events),
        AlertSettings(),
        mailer or FakeMailer(),
    )


def api_calls(raw: int, project: str = "web") -> Reading:
    return Reading("acme", project, "api_calls", DAY, raw)


def test_an_account_without_usage_pays_the_flat_fee() -> None:
    api = make_api(EventStore())
    assert api.close_month("2026-03") == 1
    assert api.list_invoices("ana", "acme") == [
        {"month": "2026-03", "lines": [("Team plan", 9_900)], "total_cents": 9_900}
    ]


def test_usage_past_the_allowance_is_charged() -> None:
    events = EventStore()
    collect([api_calls(1_005_000)], events)
    api = make_api(events)
    api.close_month("2026-03")
    assert api.list_invoices("ana", "acme")[0]["total_cents"] == 9_900 + 5 * 40


def test_invoices_are_for_members_only() -> None:
    api = make_api(EventStore())
    with pytest.raises(NotAllowed):
        api.list_invoices("zed", "acme")
    with pytest.raises(NotAllowed):
        api.statement("zed", "acme")


def test_usage_page_shows_the_account_then_its_projects() -> None:
    events = EventStore()
    collect([api_calls(4_000, "web"), api_calls(2_000, "jobs")], events)
    api = make_api(events)
    api.refresh_usage("2026-03")
    page = api.usage("ana", "acme", "2026-03")
    assert page["days"] == 31
    assert page["rows"] == [
        {"meter": "api_calls", "project": None, "units": 6},
        {"meter": "api_calls", "project": "jobs", "units": 2},
        {"meter": "api_calls", "project": "web", "units": 4},
    ]


def test_egress_is_billed_by_the_started_gigabyte() -> None:
    events = EventStore()
    collect([Reading("acme", "web", "egress", DAY, 1_200_000_000)], events)
    assert events.between("acme", DAY, date(2026, 3, 11))[0].units == 2


def test_collect_gives_up_when_the_store_stays_busy() -> None:
    events = EventStore()
    events.start_compaction(DAY)
    waits: list[float] = []
    with pytest.raises(StoreBusy):
        collect([api_calls(1_000)], events, sleep=waits.append)
    assert waits == [1.0, 2.0, 4.0]


def test_an_alert_is_sent_once_although_delivery_is_retried() -> None:
    events = EventStore()
    collect([api_calls(990_000)], events)
    mailer = FakeMailer(failures=1)
    make_api(events, mailer).refresh_usage("2026-03")
    assert list(mailer.sent) == ["acme/2026-03/api_calls/ana"]


def test_forecast_carries_on_at_the_average_rate() -> None:
    events = EventStore()
    collect([api_calls(400_000)], events)
    api = make_api(events)
    api.refresh_usage("2026-03")
    forecast = api.forecast("ana", "acme", DAY)
    assert forecast == {"units": {"api_calls": 1_240}, "total_cents": 9_900 + 240 * 40}


def test_forecast_works_on_the_first_day_of_the_month() -> None:
    api = make_api(EventStore())
    assert api.forecast("ana", "acme", date(2026, 3, 1)) == {"units": {}, "total_cents": 9_900}


def test_only_members_change_the_alert_level() -> None:
    api = make_api(EventStore())
    with pytest.raises(NotAllowed):
        api.change_alert_level("zed", "acme", 50)
    with pytest.raises(ValueError, match="between 1 and 100"):
        api.change_alert_level("ana", "acme", 0)


def test_statement_numbers_invoices_in_month_order() -> None:
    api = make_api(EventStore())
    api.close_month("2026-02")
    api.close_month("2026-03")
    statement = api.statement("ana", "acme")
    assert "\n1. 2026-02\n" in statement
    assert "\n2. 2026-03\n" in statement


def test_overage_ignores_meters_within_their_allowance() -> None:
    assert overage({"egress": 12, "storage": 5}, {"egress": 10, "storage": 9}) == {"egress": 2}


def test_a_month_includes_both_of_its_end_days() -> None:
    assert days_in(month_period("2026-02")) == 28
