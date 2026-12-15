## ADDED Requirements

### Requirement: Cross-file long-horizon suite
The corpus SHALL provide `long-horizon-validated-v3`: four defect-bearing Python cases of growing diff size and one clean case. Each defect-bearing case SHALL plant eight bugs whose detection requires reading a producer and a consumer in different modules of the same diff, with the distance between them growing with case size. Every case SHALL include decoys that look defective but are correct, and an accurate commit message.

#### Scenario: Bugs need two places read together
- **WHEN** a reviewer reads only the consumer function of a planted bug
- **THEN** the defect is not evident without the producer in another module of the diff

#### Scenario: Decoys are correct
- **WHEN** a decoy function runs
- **THEN** it behaves as its docstring says, so a finding on it is a false positive
