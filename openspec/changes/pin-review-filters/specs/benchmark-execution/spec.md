## ADDED Requirements

### Requirement: Pinned review filters
Profiles SHALL carry `min_confidence` and `drop_broad_findings`, recorded with the other review-feature switches. Canonical profiles SHALL pin `min_confidence` to 0 and keep broad findings, so every lens's output is measured unfiltered. An explicit override SHALL make the run diagnostic. The runner SHALL pass each setting only to an lgtmaybe release that lists its option.

#### Scenario: Canonical run on a release with the filters
- **WHEN** a canonical run uses a release that lists `--min-confidence` and `--drop-broad-findings`
- **THEN** it passes `--min-confidence 0` and `--keep-broad-findings`, records both, and stays canonical

#### Scenario: Measuring the filters
- **WHEN** a user passes `--min-confidence 5 --drop-broad-findings`
- **THEN** the run is stored as `diagnostic-custom-v1` with both settings among its overrides

#### Scenario: An older release
- **WHEN** a canonical run uses a release without one of the options
- **THEN** the runner omits that flag and records the setting as unsupported

#### Scenario: A filter the release cannot apply
- **WHEN** a run asks for a non-default filter value on a release without its option
- **THEN** it fails before any model call, names the release and the missing option, and writes no raw result
