## ADDED Requirements

### Requirement: Transient unknown versions are re-probed
When a version check during a run returns `unknown` and the run started with a known version, the runner SHALL re-probe with bounded backoff before comparing. It MUST still stop the run when the version differs or stays unknown after the last retry.

#### Scenario: Probe recovers
- **WHEN** one version check during a run returns `unknown` and the next returns the recorded version
- **THEN** the run continues and completes

#### Scenario: Probe stays unknown
- **WHEN** every retry returns `unknown`
- **THEN** the run stops with the version-change error naming the expected version and `unknown`

#### Scenario: Version unknown from the start
- **WHEN** the run started with an `unknown` version
- **THEN** checks during the run are not retried
