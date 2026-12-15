## ADDED Requirements

### Requirement: Long-horizon cases contain only planted defects
The planted long-horizon cases in `long-horizon-validated-v2` SHALL describe their change accurately in the commit message and SHALL NOT contain unplanted defects that the change introduces. Edits that remove such defects SHALL keep every target line unchanged.

#### Scenario: A reviewer checks the change against its stated intent
- **WHEN** a review compares the diff with the commit message
- **THEN** the message names the replaced helpers and new functions, so a correct intent review raises no out-of-scope finding
