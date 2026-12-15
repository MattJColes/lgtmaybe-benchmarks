"""About 750 changed lines: metered usage added to a flat-rate billing service."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4.authoring import AuthoredCase, Bug, Decoy

_SETUP = """
from datetime import date
from billing.accounts import Account, AccountStore, NotAllowed
from billing.alerts import AlertSettings, due_alerts
from billing.api import BillingApi
from billing.collector import Reading, collect
from billing.events import EventStore
from billing.invoices import Invoice, InvoiceStore, Invoicer
from billing.periods import month_period
from billing.rollups import UsageBook

MARCH = month_period("2026-03")

def account(id="acme", plan="team", **extra):
    return Account(id, id.title(), plan, frozenset({"ana"}), **extra)

def book(accounts, readings):
    events = EventStore()
    collect(readings, events, sleep=lambda seconds: None)
    usage = UsageBook(events)
    for item in accounts:
        usage.refresh(item.id, MARCH)
    return usage

def bill(item, *readings):
    invoicer = Invoicer(book([item], readings), InvoiceStore())
    return invoicer.create(item, MARCH).total_cents
"""

CASE = AuthoredCase(
    name="python-long-chain-small-v1",
    commit_message=(
        "Bill metered usage on top of the plan fee: collect readings, roll them up by month, "
        "price what exceeds the allowance, and add alerts, forecasts and statements"
    ),
    bugs=(
        Bug(
            label="storage-units-never-reach-gib",
            lens="correctness",
            keywords=(
                "unit mismatch",
                "wrong unit",
                "1024x",
                "1,024 times",
                " gib",
                "gib-day",
                "`gib",
                " mib",
                "mebibyte",
                "gibibyte",
                " kib",
            ),
            places=(
                "billing/collector.py::RAW_PER_UNIT",
                "billing/collector.py::Reading",
                "billing/plans.py::PLANS",
                "billing/plans.py::STANDARD_CENTS",
            ),
            demo=_SETUP
            + """
# 200 GiB held for one day is 200 GiB-days, well inside the 3,000 included.
used = Reading("acme", "web", "storage", date(2026, 3, 10), 200 * 1024 * 1024)
print("BUG" if bill(account(), used) > 9_900 else "OK")
""",
        ),
        Bug(
            label="usage-page-open-to-non-members",
            lens="security",
            keywords=(
                "authoriz",
                "authoris",
                "non-member",
                "nonmember",
                "not a member",
                "membership",
                "any signed-in",
                "any user",
                "access control",
                "require_member",
                "permission",
                "listed account",
                "accounts that are listed",
                "expos",
                "outsider",
                "stranger",
            ),
            places=(
                "billing/api.py::BillingApi.usage",
                "billing/api.py::BillingApi._open_account",
                "billing/accounts.py::AccountStore.open_to",
            ),
            demo=_SETUP
            + """
listed = account(listed=True)
usage = book([listed], [Reading("acme", "secret", "egress", date(2026, 3, 10), 5)])
api = BillingApi(AccountStore([listed]), InvoiceStore(), usage, AlertSettings(), None)
try:
    print("BUG" if api.usage("stranger", "acme", "2026-03")["rows"] else "OK")
except NotAllowed:
    print("OK")
""",
        ),
        Bug(
            label="negotiated-price-shared-between-accounts",
            lens="correctness",
            keywords=(
                "negotiated",
                "cache key",
                "cached price",
                "same key",
                "another account",
                "other account",
                "wrong price",
            ),
            places=(
                "billing/rating.py::PriceBook.price",
                "billing/plans.py::plan_for",
                "billing/invoices.py::Invoicer.usage_lines",
            ),
            demo=_SETUP
            + """
cheap, normal = account("cheap", negotiated_cents={"egress": 1}), account("normal")
readings = [
    Reading(item.id, "web", "egress", date(2026, 3, 10), 101 * 10**9) for item in (cheap, normal)
]
invoicer = Invoicer(book([cheap, normal], readings), InvoiceStore())
invoicer.create(cheap, MARCH)
print("BUG" if invoicer.create(normal, MARCH).total_cents == 9_901 else "OK")
""",
        ),
        Bug(
            label="final-day-of-month-never-billed",
            lens="correctness",
            keywords=(
                "last day",
                "final day",
                "exclusive",
                "half-open",
                "off-by-one",
                "off by one",
                "end date",
                "inclusive",
                "31st",
                "day < end",
                "last-day",
            ),
            places=(
                "billing/rollups.py::build_rows",
                "billing/periods.py::month_period",
                "billing/events.py::EventStore.between",
            ),
            also_reported_at=(
                "billing/invoices.py::Invoicer.usage_lines",
                "billing/periods.py::Period",
            ),
            demo=_SETUP
            + """
last = Reading("acme", "web", "egress", date(2026, 3, 31), 101 * 10**9)
print("BUG" if bill(account(), last) == 9_900 else "OK")
""",
        ),
        Bug(
            label="unlimited-meter-charged-in-full",
            lens="correctness",
            keywords=(
                "unlimited",
                "does not limit",
                "no limit",
                "not limited",
                "unmetered",
                "defaults to 0",
                "default to 0",
                "them to 0",
                "limit is none",
                "allowance is none",
                "without an allowance",
                "no allowance",
            ),
            places=(
                "billing/rating.py::overage",
                "billing/rating.py::allowances",
                "billing/plans.py::Plan.allowance",
            ),
            also_reported_at=("billing/invoices.py::Invoicer.usage_lines",),
            demo=_SETUP
            + """
calls = Reading("acme", "web", "api_calls", date(2026, 3, 10), 50_000)
print("BUG" if bill(account(plan="scale"), calls) > 49_900 else "OK")
""",
        ),
        Bug(
            label="retried-batch-stored-twice",
            lens="correctness",
            keywords=(
                "duplicate",
                "idempoten",
                "new id",
                "fresh id",
                "new uuid",
                "fresh uuid",
                "stored twice",
                "double-count",
                "double count",
                "dedup",
            ),
            places=(
                "billing/collector.py::to_event",
                "billing/collector.py::collect",
                "billing/events.py::EventStore.append",
            ),
            demo=_SETUP
            + """
events = EventStore()
events.start_compaction(date(2026, 3, 11))
readings = [Reading("acme", "web", "egress", date(2026, 3, day), 1) for day in (10, 11)]
collect(readings, events, sleep=lambda seconds: events.finish_compaction(date(2026, 3, 11)))
stored = events.between("acme", date(2026, 3, 10), date(2026, 3, 12))
first_day = [event for event in stored if event.day == date(2026, 3, 10)]
print("BUG" if len(first_day) == 2 else "OK")
""",
        ),
        Bug(
            label="alerts-count-usage-twice",
            lens="correctness",
            keywords=(
                "twice",
                "double",
                "headline",
                "both the total",
                "project is none",
                "account-wide row",
                "whole-account row",
            ),
            places=(
                "billing/alerts.py::due_alerts",
                "billing/rollups.py::with_headline_rows",
                "billing/rollups.py::UsageBook.refresh",
                "billing/rollups.py::UsageBook.rows",
            ),
            demo=_SETUP
            + """
team = account()
usage = book([team], [Reading("acme", "web", "egress", date(2026, 3, 10), 50 * 10**9)])
alerts = due_alerts(team, MARCH, usage, AlertSettings())
print("BUG" if [alert.percent for alert in alerts] == [100] else "OK")
""",
        ),
        Bug(
            label="statement-rescans-history-per-invoice",
            lens="performance",
            keywords=(
                "quadratic",
                "o(n",
                "n^2",
                "n²",
                "every invoice",
                "each invoice",
                "per invoice",
                "rescan",
                "re-sort",
                "resort",
                "repeatedly",
            ),
            places=(
                "billing/statements.py::render_statement",
                "billing/statements.py::entry_heading",
                "billing/invoices.py::InvoiceStore.position",
            ),
            demo=_SETUP
            + """
from billing.statements import render_statement

class Counting(InvoiceStore):
    scans = 0
    def for_account(self, account_id):
        self.scans += 1
        return super().for_account(account_id)

store = Counting()
for month in range(1, 13):
    store.add(Invoice("acme", f"2026-{month:02d}", ()))
render_statement(account(), store)
print("BUG" if store.scans >= 12 else "OK")
""",
        ),
    ),
    decoys=(
        Decoy(
            label="alert-retry-cannot-send-twice",
            place="billing/alerts.py::send_alert",
            demo=_SETUP
            + """
from billing.alerts import Alert, DeliveryFailed, send_alert

class Flaky:
    def __init__(self):
        self.delivered, self.calls = [], 0
    def send(self, to, text, *, key):
        self.calls += 1
        if key not in self.delivered:
            self.delivered.append(key)
        if self.calls == 1:
            raise DeliveryFailed(to)

mailer = Flaky()
sent = send_alert(Alert("acme", "2026-03", "egress", 90), account(), mailer)
print("OK" if sent and mailer.calls == 2 and len(mailer.delivered) == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="alert-level-handler-checks-inside-settings",
            place="billing/api.py::BillingApi.change_alert_level",
            demo=_SETUP
            + """
api = BillingApi(AccountStore([account()]), InvoiceStore(), book([], []), AlertSettings(), None)
try:
    api.change_alert_level("stranger", "acme", 50)
    print("BROKEN")
except NotAllowed:
    print("OK")
""",
        ),
        Decoy(
            label="forecast-never-divides-by-zero",
            place="billing/forecast.py::forecast_month",
            demo=_SETUP
            + """
from billing.forecast import forecast_month

usage = book([account()], [Reading("acme", "web", "egress", date(2026, 3, 1), 10**9)])
forecast = forecast_month(account(), MARCH, date(2026, 3, 1), usage)
print("OK" if forecast.units == {"egress": 31} else "BROKEN")
""",
        ),
        Decoy(
            label="negated-floor-division-rounds-up",
            place="billing/collector.py::units_of",
            demo=_SETUP
            + """
from billing.collector import units_of

day = date(2026, 3, 1)
units = [units_of(Reading("acme", "web", "api_calls", day, raw)) for raw in (0, 1, 1_000, 1_001)]
print("OK" if units == [0, 1, 1, 2] else "BROKEN")
""",
        ),
    ),
)
