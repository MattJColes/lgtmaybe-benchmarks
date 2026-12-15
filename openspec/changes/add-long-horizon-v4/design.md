## Context

The canonical long-horizon profile fixes what a model can see, which limits what a fair bug can be. In lgtmaybe 4.1.0:

- Review lenses receive the changed hunks with up to 20 lines of context. Mid-review retrieval is off.
- Diffs are split into batches that fit 100,000 input tokens. The v3 extra-large case was sized to stay inside one batch.
- At most 50 changed files are reviewed.

A bug whose parts fall in different batches, or in unchanged code more than 20 lines away, cannot be found by any model.

## Goals / Non-Goals

**Goals:** show which models cope with a large, multi-file pull request that includes its own tests, and stay representative of AI-written ones.

**Non-Goals:** ranking the strongest models finely. Testing lgtmaybe's batching or retrieval. Matching the typical pull request, which is far smaller; `breadth` covers small diffs.

## Decisions

**Three or more parts per bug.** Each bug needs a chain, such as a value's unit set in one module, passed through a second, and misused in a third. No single function shows the defect, and a pair should leave it open. Two chains in the smallest case are weaker, because their middle link is a one-line wrapper. Adding more two-part bugs was rejected, because v3 shows strong models find those at every size.

**Different bugs in each case.** v3 repeats eight bugs to hold difficulty constant across sizes. v4 gives that up for 32 separate bugs. To keep size and difficulty apart, each case gets the same mix of bug kinds and chain lengths.

**Authored cases, not a template generator.** Each case is one plausible feature written with a coding agent, then edited by hand to plant bugs and decoys. Template filler is easy to dismiss, and it created the v3 import cycles. The cost is that cases are no longer reproducible from a script; the committed files are the source.

**Every bug fits in one batch.** lgtmaybe reports batch numbers but not which files share one, so `scripts/check_review_batches.py` runs the real CLI against a local stand-in endpoint and checks that one prompt holds every place of each bug. It needs no key. All five cases fit in a single batch, including the 5,000-line one. It is mostly new files, while v3 edits existing ones and carries far more unchanged context. Every case stays at or below 50 changed files.

**Line numbers come from names.** Each case's bugs are described in `src/lgtmaybe_bench/long_horizon_v4/` by the functions they depend on, with a demo that must misbehave. A script resolves those to line spans in `case.json`, and a test fails if the two disagree.

**Blind audits before the trial.** A reviewer who did not write a case reads its diff without the bug list and reports every defect. Accidental defects are fixed and giveaway wording is removed.

**Credit locations are separate from the chain.** A correct finding may land on a function the chain does not need, such as a caller. Each bug lists those places apart, so they earn credit without counting as links. No decoy sits where a bug earns credit, and a set of right and wrong example findings is scored in the tests.

**Checks before publication.** Trial results are stored outside `results/raw/` with `bench run --output`, so cases can still be fixed after the trial. Two checks run on them: findings that point to a real unplanted defect lead to a change in the case, and correct findings the matcher rejected, or wrong ones it credited, lead to keyword changes.

**A pass mark, not a difficulty target.** An earlier draft published the suite only if the best score stayed below 85%. That rule was dropped. F0.5 favours precision, so finding 17 of 32 bugs with no false positives already reaches 85%. Strong models coping with large diffs is also a result worth reporting, not a fault to design away. Instead, a model passes when it finds at least 6 of the 8 bugs at every size. One rule per size stops a strong result on small diffs from hiding a weak one on large diffs. The 75% level is a judgement: it allows two misses per case.

## Cost

Estimates scale each model's v3 cost per 1,000 changed lines to about 11,000 changed lines per repeat. Longer diffs may not scale exactly in line.

| Model | Full run, three repeats |
|---|---|
| Gemini 4 Neon | $97 |
| Claude Sonnet 5.5 | $49 |
| Muse Ember | $3 |
| Claude Haiku 5.5 | $3 |
| DeepSeek V4.1 Flash | $3 |

Claude Fable 5.2, the dearest finished v3 run, would cost about $230 for a full run.

## Risks / Trade-offs

- **Many strong models may pass.** Blind reviewers that could run code found 7 or 8 of the 8 bugs in every defect case. That is acceptable for a pass mark; cost and false positives then decide between them.
- **Authored code may contain accidental bugs.** The audit and the trial check both look for them, and the planted code is run by tests.
- **Tuning on the trial model may favour it.** Changes must apply to any correct wording, and that model is run again once the cases are final.
- **Recall may stay flat with size.** If so, report that diff length up to 5,000 lines does not limit these models, rather than adding lines until it does.

## Open Questions

- Should the 5,000-line case count towards the score, or be reported beside it? This draft counts it.
