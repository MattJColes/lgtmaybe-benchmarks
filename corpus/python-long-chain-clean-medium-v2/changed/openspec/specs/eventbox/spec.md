## Requirement: Deadlines for webhook clients

These public queries supply policy values to external clients.

`acknowledgement_deadline` SHALL return exactly 10 seconds.
`connection_timeout` SHALL return 2 seconds for priority events and 5 seconds otherwise.
