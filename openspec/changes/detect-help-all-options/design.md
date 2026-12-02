## Context

`_review_option_supported` decides whether the runner passes `--profile-json` and `--audit-jsonl`. lgtmaybe 3.1 lists 34 advanced options only under `review --help-all`.

## Decisions

Check `review --help-all` first and `review --help` second, and treat the option as supported if either output lists it. Older releases reject the unknown `--help-all` flag with a non-zero exit, which falls through to the existing check. Parsing version numbers was rejected: help output is the capability source the runner already trusts.

## Risks / Trade-offs

- [One extra help subprocess per option probe] → Probes run once per benchmark run, not per observation.
