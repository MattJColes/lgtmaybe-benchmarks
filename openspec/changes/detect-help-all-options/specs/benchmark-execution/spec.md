## ADDED Requirements

### Requirement: Detect options in full help output
The runner SHALL treat an optional lgtmaybe review option as supported when it appears in the output of `review --help-all` or, for releases without that flag, `review --help`.

#### Scenario: Option listed only under full help
- **WHEN** lgtmaybe lists `--profile-json` and `--audit-jsonl` only in `review --help-all`
- **THEN** the runner requests structured profile and audit output and stores the reported calls

#### Scenario: Release without full help
- **WHEN** lgtmaybe rejects `review --help-all` and lists an option in `review --help`
- **THEN** the runner treats the option as supported
