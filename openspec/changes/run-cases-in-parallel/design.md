## Context

`execute_benchmark` loops over repeats and cases, building a temporary git repository and running lgtmaybe for each observation, then rewrites the raw file. lgtmaybe's own `--max-concurrency` already runs a case's lenses in parallel, so wall time per observation is set by its slowest lens.

## Decisions

- **Threads, not processes.** Each observation is dominated by a child lgtmaybe process, so a `concurrent.futures.ThreadPoolExecutor` gives real parallelism with no new dependency.
- **One writer.** Workers return an observation; the main thread stores its audit trace, adds it to the record and checkpoints. No file is written from two threads.
- **Schedule order in the record.** Observations are kept by schedule index and written sorted, so readers and tests see the same order as a sequential run. Checkpoints may contain gaps while later cases finish first; that is acceptable for an `in_progress` record.
- **Fail fast without killing.** On a canonical full-corpus failure, pending futures are cancelled and the `ineligible` record is written straight away. Running observations are left to finish because killing another thread's child process is not portable, and their results are discarded because the run is already unscorable.
- **Not a diagnostic override.** `case_jobs` changes scheduling only. Provider rate limits could in principle raise retries, but lgtmaybe records retries and truncations per call, so any effect stays visible in the evidence.

## Risks

- Provider rate limits rise with `case_jobs × lgtmaybe concurrency` simultaneous calls. The default of 1 keeps existing behaviour; choose higher values per provider.
