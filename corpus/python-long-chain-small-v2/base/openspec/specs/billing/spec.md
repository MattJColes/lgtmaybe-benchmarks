## Requirement: Invoice terms for billing clients

These public queries supply policy values to external clients.

`dispute_window_days` SHALL return exactly 30 calendar days for metered charges.
`payment_days` SHALL return 60 days for enterprise accounts and 14 days otherwise.
