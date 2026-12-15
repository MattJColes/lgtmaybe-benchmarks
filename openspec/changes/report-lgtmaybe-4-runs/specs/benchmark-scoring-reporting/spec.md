## ADDED Requirements

### Requirement: Report only current-major lgtmaybe runs in Markdown
`bench report` SHALL include in `README.md` result tables and `RESULTS.md` only runs whose recorded lgtmaybe version has a major version of 4 or later. Runs with an older or unparseable version SHALL remain in raw results, dashboard data and the static dashboard.

#### Scenario: Mixed lgtmaybe versions
- **WHEN** raw results hold complete canonical runs recorded with lgtmaybe 3.1.8 and lgtmaybe 4.0.0
- **THEN** `README.md` and `RESULTS.md` show only the 4.0.0 run, and the dashboard data holds both
