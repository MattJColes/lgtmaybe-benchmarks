## MODIFIED Requirements

### Requirement: Repeat aggregation
Configuration summaries SHALL aggregate balanced recall, precision, balanced F1, clean-pass rate, total wall time, and wall time excluding truncated calls as median with minimum and maximum. They SHALL include true-positive, false-positive, duplicate, unadjudicated, truncation, and lens counts plus input, output, and reasoning token totals when reported. A single repeat SHALL still render through the same aggregate format and SHALL remain diagnostic unless its profile defines one repeat as canonical. Generated Markdown and dashboard tables SHALL render each aggregated metric as its median only; the minimum and maximum SHALL remain in raw results and dashboard data.

#### Scenario: Three noisy repeats
- **WHEN** three repeats produce different recall, precision, false-positive, or timing values
- **THEN** the report shows one median per metric, with no minimum-to-maximum range, plus the underlying counts
