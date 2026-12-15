## ADDED Requirements

### Requirement: Broadened targets may widen line and severity
A broadened replacement case SHALL keep its predecessor's files, keep every earlier keyword in order, and change no target field except appending keywords, adding `alternate_lines`, or lowering `severity_at_least`. Every keyword, placed at its target's line or alternate lines, SHALL match only that target.

#### Scenario: A correct finding rated below the old floor
- **WHEN** a finding at the weakened-test line says "Assert the returned rows" with `low` severity
- **THEN** it catches the weakened-test target in `breadth-validated-v2`
