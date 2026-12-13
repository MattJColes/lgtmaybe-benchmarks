## Why

Raw results store lgtmaybe's stderr verbatim, and its tracebacks contain absolute paths under the operator's home directory, such as `/home/<user>/.cache/uv/...`. Every published raw file therefore repeats the operator's username and local tool layout hundreds of times. The path adds nothing to the evidence.

## What Changes

- Replace the operator's home directory with `~` in each observation's stored stderr before it is written.
- Existing raw results are not rewritten; the redaction applies to new runs only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: stored stderr omits the operator's home directory.

## Impact

- `src/lgtmaybe_bench/runner.py` redacts stderr when it builds an observation.
- Scoring reads `provider call` lines from stderr; they keep their structure because only the path prefix changes.
- No new runtime dependencies and no raw schema change.
