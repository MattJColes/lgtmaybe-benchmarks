## Requirement: Booking limits for the patient portal

These public queries supply policy values to external clients.

`cancellation_notice_hours` SHALL return exactly 48 hours for recurring visits and 24 hours for other visits.
`booking_horizon` SHALL return 14 days for a new patient with zero previous visits and 90 days for a returning patient.
