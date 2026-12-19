## ADDED Requirements

### Requirement: Long-horizon v4.1 implementation evidence
The scorer SHALL require evidence of the specific failure for negotiated pricing, unlimited allowances, yen conversion, waitlist duration, queue loss and availability reuse. It SHALL credit cross-file Clinic diagnoses on relevant supporting lines with evidence of the same failure.

#### Scenario: Related words alone
- **WHEN** a comment describes currency validation without explaining the yen scaling error
- **THEN** the scorer counts a false positive

#### Scenario: Lost queue position
- **WHEN** a report on offer acceptance describes removing the entry before booking can fail
- **THEN** the scorer credits the queue loss once
