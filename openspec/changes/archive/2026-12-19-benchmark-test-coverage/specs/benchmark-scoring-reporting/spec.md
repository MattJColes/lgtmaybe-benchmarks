## ADDED Requirements
### Requirement: Independent test gap scoring
Breadth v3.1 SHALL average recall within each language and lens. Long-horizon v4.1 SHALL require six of eight implementation bugs at every size and rank passes by test gaps caught, then fewer false positives and lower cost.

#### Scenario: Test gaps cannot compensate
- **WHEN** a model catches five implementation bugs and both test gaps at a size
- **THEN** the model fails
