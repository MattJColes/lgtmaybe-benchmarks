"""Request handlers for the billing pages."""

from __future__ import annotations

from datetime import date

from billing.accounts import Account, AccountStore, require_member
from billing.alerts import AlertSettings, Mailer, due_alerts, send_alert
from billing.forecast import forecast_month
from billing.invoices import Invoicer, InvoiceStore
from billing.periods import days_in, month_period
from billing.rollups import UsageBook
from billing.statements import render_statement


class BillingApi:
    def __init__(
        self,
        accounts: AccountStore,
        invoices: InvoiceStore,
        usage: UsageBook,
        settings: AlertSettings,
        mailer: Mailer,
    ) -> None:
        self._accounts = accounts
        self._invoices = invoices
        self._usage = usage
        self._settings = settings
        self._mailer = mailer
        self._invoicer = Invoicer(usage, invoices)

    def _open_account(self, user: str, account_id: str) -> Account:
        return self._accounts.open_to(user, account_id)

    def directory_card(self, user: str, account_id: str) -> dict[str, str]:
        """What the partner directory shows about an account."""
        account = self._open_account(user, account_id)
        return {"id": account.id, "name": account.name}

    def list_invoices(self, user: str, account_id: str) -> list[dict[str, object]]:
        account = self._accounts.get(account_id)
        require_member(account, user)
        return [
            {
                "month": invoice.month,
                "lines": [(line.description, line.cents) for line in invoice.lines],
                "total_cents": invoice.total_cents,
            }
            for invoice in self._invoices.for_account(account_id)
        ]

    def statement(self, user: str, account_id: str) -> str:
        account = self._accounts.get(account_id)
        require_member(account, user)
        return render_statement(account, self._invoices)

    def usage(self, user: str, account_id: str, month: str) -> dict[str, object]:
        """The usage page: the month's units by meter and project."""
        account = self._open_account(user, account_id)
        period = month_period(month)
        return {
            "days": days_in(period),
            "rows": [
                {"meter": row.meter, "project": row.project, "units": row.units}
                for row in self._usage.rows(account.id, period)
            ],
        }

    def forecast(self, user: str, account_id: str, today: date) -> dict[str, object]:
        """What the current month is heading for, shown above the usage page."""
        account = self._accounts.get(account_id)
        require_member(account, user)
        forecast = forecast_month(account, month_period(f"{today:%Y-%m}"), today, self._usage)
        return {"units": forecast.units, "total_cents": forecast.total_cents}

    def change_alert_level(self, user: str, account_id: str, percent: int) -> None:
        self._settings.change(self._accounts.get(account_id), user, percent)

    def refresh_usage(self, month: str) -> None:
        """Save each account's usage and send due alerts; the scheduler calls this hourly.

        An alert that did not reach a member is sent to them again by the next run.
        """
        period = month_period(month)
        for account in self._accounts.all():
            self._usage.refresh(account.id, period)
            for alert in due_alerts(account, period, self._usage, self._settings):
                send_alert(alert, account, self._mailer)

    def close_month(self, month: str) -> int:
        """Invoice every account; the scheduler calls this once its readings are in."""
        period = month_period(month)
        accounts = self._accounts.all()
        for account in accounts:
            self._usage.refresh(account.id, period)
            self._invoicer.create(account, period)
        return len(accounts)
