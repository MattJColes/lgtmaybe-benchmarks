## Requirement: Cache recommendations for sharing clients

These public queries supply policy values to external clients.

`listing_lifetime` SHALL return exactly 300 seconds for a folder listing.
`decision_lifetime` SHALL return 15 seconds for a guest and 120 seconds for a member.
