## ADDED Requirements

### Requirement: Feature-completeness review switch
Profiles SHALL carry a `feature_completeness` switch, recorded with the other review-feature switches. Canonical profiles SHALL use lgtmaybe's default (on). An explicit override SHALL make the run diagnostic. The runner SHALL pass the switch only to an lgtmaybe release that lists the option.

#### Scenario: Canonical run on a release with the lens
- **WHEN** a canonical run uses an lgtmaybe release that lists `--feature-completeness`
- **THEN** the run passes `--feature-completeness`, records `feature_completeness` as on and stays canonical

#### Scenario: Turning the lens off
- **WHEN** a user passes `--no-feature-completeness`
- **THEN** the run is stored as `diagnostic-custom-v1` with `feature_completeness` among its overrides

#### Scenario: An older release on a suite without the lens
- **WHEN** a `breadth-validated` run uses a release without the option
- **THEN** the runner omits the flag and records `feature_completeness` as unsupported

### Requirement: Feature-completeness cases need the lens
A run whose selected cases hold any `feature-completeness` entry SHALL fail before any model call when the installed lgtmaybe release does not list the feature-completeness option, naming the release and the missing option.

#### Scenario: Running v2 on an old release
- **WHEN** a user runs `breadth-validated-v2` with an lgtmaybe release that predates the lens
- **THEN** the run fails loudly, no raw result is written and no provider is called

### Requirement: Default breadth suite
`bench run` SHALL default to `breadth-validated-v2`, and SHALL validate the matrix of every breadth suite before any model call.

#### Scenario: Run with no suite named
- **WHEN** a user runs `bench run` with only a provider and model
- **THEN** the `breadth-validated-v2` suite is selected

#### Scenario: An older release with the default suite
- **WHEN** the default suite runs on a release without the feature-completeness option
- **THEN** the failure names `--suite breadth-validated` as the way to run the previous suite
