## ADDED Requirements

### Requirement: Hung version probes do not crash the runner
The runner SHALL treat an lgtmaybe version probe that exceeds its timeout or cannot start as a failed probe and report the version as `unknown`, rather than raising an unhandled exception.

#### Scenario: Version probe times out
- **WHEN** `lgtmaybe --version` and `uv tool list` both exceed the probe timeout
- **THEN** the probe reports `unknown` and the runner applies its normal version-check rules
