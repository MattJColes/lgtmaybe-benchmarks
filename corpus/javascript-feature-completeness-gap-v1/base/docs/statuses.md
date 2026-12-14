# Campaign Statuses

A campaign moves through these statuses. The API rejects any other move.

| Status | Meaning | Can move to |
|---|---|---|
| `draft` | Being written, nothing sent | `active` |
| `active` | Sending on schedule | `paused`, `closed` |
| `paused` | Sending stopped, can resume | `active`, `closed` |
| `closed` | Finished and read-only | nothing |
