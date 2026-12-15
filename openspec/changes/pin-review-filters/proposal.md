## Why

The benchmark exists to show how well each review lens works. lgtmaybe MattJColes/lgtmaybe#955 adds two filters that act after the lenses: it drops findings reflection marks `broad` outside intent, spec and feature completeness, and it raises the `min_confidence` default from 0 to 5. The runner passes neither setting, so once a release ships them, canonical runs would silently measure lens output with the filters on. A lens they thin out, such as architecture, whose findings often need a contract change and so are marked broad, would look weaker than it is. Its scores would also stop being comparable with every published run, all of which ran unfiltered.

## What Changes

- Profiles carry `min_confidence` and `drop_broad_findings`. Canonical and existing diagnostic profiles pin them to the published behaviour: `min_confidence` 0 and broad findings kept.
- `bench run` accepts `--min-confidence N` and `--drop-broad-findings` / `--keep-broad-findings`. A value that differs from the profile makes the run `diagnostic-custom-v1`, so a paired `bench compare` can measure the filters' cost per lens.
- The runner passes each setting only to a release that lists its option. A release without it already behaves as pinned and records `unsupported`. A run that asks for a non-default value on such a release fails before any model call.
- Settings summaries name a filter only when a run changes it.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-execution`: profiles pin lgtmaybe's review filters, with diagnostic overrides.

## Impact

`profiles.py`, `runner.py`, `cli.py`, the settings summary in `reporting.py`, tests and the README. Published raw results, reports and rankings are unchanged. No paid model run or runtime dependency is added.
