from billing.accounts import Account, AccountStore, NotAllowed
from billing.api import BillingApi
from billing.invoices import InvoiceStore

import pytest

ACME = Account("acme", "Acme", "team", frozenset({"ana"}))


def make_api() -> BillingApi:
    return BillingApi(AccountStore([ACME]), InvoiceStore())


def test_close_month_invoices_the_plan_price() -> None:
    api = make_api()
    assert api.close_month("2026-03") == 1
    assert api.list_invoices("ana", "acme") == [
        {"month": "2026-03", "description": "Team plan", "total_cents": 9_900}
    ]


def test_invoices_are_for_members_only() -> None:
    with pytest.raises(NotAllowed):
        make_api().list_invoices("zed", "acme")
