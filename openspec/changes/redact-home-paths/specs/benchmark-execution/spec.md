## ADDED Requirements

### Requirement: Operator path redaction
The runner SHALL replace the operator's home directory with `~` in each observation's stored stderr before writing a raw result. It MUST NOT rewrite raw results that already exist.

#### Scenario: Traceback under the home directory
- **WHEN** lgtmaybe writes a traceback naming a file under the operator's home directory to stderr
- **THEN** the stored stderr names that file relative to `~` and does not contain the home directory path
