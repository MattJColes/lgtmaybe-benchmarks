## ADDED Requirements

### Requirement: Completeness review switch
Profiles SHALL carry a `completeness` switch, recorded with the other review-feature switches. Canonical profiles SHALL use lgtmaybe's default (on). An explicit override SHALL make the run diagnostic. The runner SHALL pass the switch only to an lgtmaybe release that lists the option.

#### Scenario: Canonical breadth run on a release with the lens
- **WHEN** a canonical run uses an lgtmaybe release that lists `--completeness`
- **THEN** the run records `completeness` as on and stays canonical

#### Scenario: Turning the lens off
- **WHEN** a user passes `--no-completeness`
- **THEN** the run is stored as `diagnostic-custom-v1` with `completeness` among its overrides

#### Scenario: An older release on an existing suite
- **WHEN** a `breadth-validated` run uses a release without the option
- **THEN** the runner omits the flag and records `completeness` as unsupported

### Requirement: Completeness suite needs the lens
A run of a suite with any `completeness` target SHALL fail before any model call when the installed lgtmaybe release does not list the completeness option, naming the release and the missing option.

#### Scenario: Running the new suite on an old release
- **WHEN** a user runs `breadth-completeness` with an lgtmaybe release that predates the lens
- **THEN** the run fails loudly, no raw result is written, and no provider is called
