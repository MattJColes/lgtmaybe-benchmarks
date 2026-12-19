## ADDED Requirements

### Requirement: Long-horizon v4.1 incidental findings
For long-horizon v4.1, a second weak assertion report on the corresponding implementation SHALL be a duplicate only when the same review catches the test assertion, in either order. Verified incidental concerns SHALL be neutral only within their catalogued source spans and with matching evidence. Neither exception SHALL increase recall.

#### Scenario: Implementation location alone
- **WHEN** a weak assertion report on the implementation has no correctly located catch
- **THEN** the report remains unexpected

#### Scenario: An incidental issue
- **WHEN** a reviewer flags the unknown meter lookup raising KeyError in the collector
- **THEN** the finding contributes to neither precision term
