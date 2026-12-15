## ADDED Requirements

### Requirement: Estimated review cost
Generated reports SHALL show an estimated review cost beside each score in the current leaderboards: US dollars per 1,000 changed lines for long-horizon suites, and US dollars per small PR for breadth suites. A case's cost SHALL be the median across repeats of its input and output tokens multiplied by the model's list prices. Cost per 1,000 changed lines SHALL be the sum of case costs divided by the sum of added and deleted lines across those cases, times 1,000. Cost per small PR SHALL be the median case cost. Reports SHALL label the figures as estimates. Cost SHALL NOT change any score, rank, or leaderboard eligibility.

#### Scenario: Long-horizon run
- **WHEN** a complete long-horizon run has a recorded price
- **THEN** its leaderboard row shows the estimated cost per 1,000 changed lines and its score and rank are unchanged

#### Scenario: Breadth run
- **WHEN** a complete breadth run has a recorded price
- **THEN** its leaderboard row shows the median estimated cost of reviewing one case

#### Scenario: No recorded price
- **WHEN** a run's model has no recorded price
- **THEN** the cost shows `—` and the run keeps its score and rank

### Requirement: Recorded OpenRouter prices
Every cost SHALL use OpenRouter list prices recorded in a dated file in the repository, including for self-hosted models and runs made through other providers. A model without its own OpenRouter listing SHALL name the listing it is priced as, and reports SHALL show that name. A run SHALL use the newest entry dated on or before the run, or the earliest entry when none is. Recorded entries SHALL NOT be edited. `bench report` SHALL NOT use the network.

#### Scenario: Self-hosted model
- **WHEN** a run used the self-hosted `ukisai/Swift-Qwen4-35B-A3B`
- **THEN** its cost uses the recorded `qwen/qwen4-35b-a3b` price and the report names that listing

#### Scenario: Price changes after a run
- **WHEN** a newer price is recorded for a model with a published run
- **THEN** the published run keeps the cost from its original price entry

#### Scenario: Regenerate offline
- **WHEN** `bench report` runs twice without network access and without input changes
- **THEN** both runs succeed and the generated files are byte-identical

### Requirement: Best value marker
Each current leaderboard SHALL mark a run as best value when no other run in the same table has an equal or higher score at a lower cost, or a higher score at an equal cost. The comparison SHALL use unrounded values, SHALL exclude runs without a cost, and SHALL NOT span suites.

#### Scenario: Cheaper and better alternative exists
- **WHEN** one run scores higher than another in the same table and costs less
- **THEN** the lower-scoring run is not marked best value

#### Scenario: Highest score at a higher price
- **WHEN** the highest-scoring run costs more than every other run
- **THEN** it is still marked best value because nothing cheaper matches its score
