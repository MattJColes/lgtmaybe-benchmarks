## Context

The canonical long-horizon profile fixes what a model can see, which limits what a fair bug can be. In lgtmaybe 4.1.0:

- Review lenses receive the changed hunks with up to 20 lines of context. Mid-review retrieval is off.
- Diffs are split into batches that fit 100,000 input tokens. The v3 extra-large case was sized to stay inside one batch.
- At most 50 changed files are reviewed.

A bug whose parts fall in different batches, or in unchanged code more than 20 lines away, cannot be found by any model.

## Goals / Non-Goals

**Goals:** separate the strongest models, make recall depend on diff size, and stay representative of large AI-written pull requests.

**Non-Goals:** testing lgtmaybe's batching or retrieval. Matching the typical pull request, which is far smaller; `breadth` covers small diffs.

## Decisions

**Three or more parts per bug.** Each bug needs a chain, such as a value's unit set in one module, passed through a second, and misused in a third. No single function shows the defect, and a pair should leave it open. Two chains in the smallest case are weaker, because their middle link is a one-line wrapper. Adding more two-part bugs was rejected, because v3 shows strong models find those at every size.

**Different bugs in each case.** v3 repeats eight bugs to hold difficulty constant across sizes. v4 gives that up for 32 separate bugs. To keep size and difficulty apart, each case gets the same mix of bug kinds and chain lengths.

**Authored cases, not a template generator.** Each case is one plausible feature written with a coding agent, then edited by hand to plant bugs and decoys. Template filler is easy to dismiss, and it created the v3 import cycles. The cost is that cases are no longer reproducible from a script; the committed files are the source.

**Every bug fits in one batch.** lgtmaybe reports batch numbers but not which files share one, so `scripts/check_review_batches.py` runs the real CLI against a local stand-in endpoint and checks that one prompt holds every place of each bug. It needs no key. All five cases fit in a single batch, including the 5,000-line one. It is mostly new files, while v3 edits existing ones and carries far more unchanged context. Every case stays at or below 50 changed files.

**Line numbers come from names.** Each case's bugs are described in `src/lgtmaybe_bench/long_horizon_v4/` by the functions they depend on, with a demo that must misbehave. A script resolves those to line spans in `case.json`, and a test fails if the two disagree.

**Blind audits before the pilot.** A reviewer who did not write a case reads its diff without the bug list and reports every defect. Accidental defects are fixed and giveaway wording is removed.

**Credit locations are separate from the chain.** A correct finding may land on a function the chain does not need, such as a caller. Each bug lists those places apart, so they earn credit without counting as links. No decoy sits where a bug earns credit, and a set of right and wrong example findings is scored in the tests.

**Checks before publication.** Pilot results are stored outside `results/raw/` with `bench run --output`, so cases can still be fixed after the pilot. Two checks run on them without model names: findings that point to a real unplanted defect lead to a change in the case, and correct findings the matcher rejected lead to new keywords.

**A stop rule.** If the best pilot score is 85% or higher, the bugs are made harder and the pilot is repeated. If every pilot model scores below 20%, the bugs are too obscure.

## Cost

Estimates scale each model's v3 cost per 1,000 changed lines to about 11,000 changed lines per repeat. Longer diffs may not scale exactly in line.

| Model | Pilot, one repeat | Full run, three repeats |
|---|---|---|
| Gemini 4 Neon | $32 | $97 |
| Claude Sonnet 5.5 | $16 | $49 |
| Muse Ember | $1 | $3 |
| Claude Haiku 5.5 | $1 | $3 |
| DeepSeek V4.1 Flash | $1 | $3 |
| **Total** | **about $51** | **about $155** |

Claude Fable 5.2, the dearest finished v3 run, would cost about $230 for a full run.

## Risks / Trade-offs

- **The suite may still be too easy.** Blind reviewers that could run code found 7 or 8 of the 8 bugs in every defect case. The pilot starts with one cheap, strong model to test this before the rest is paid for.
- **Authored code may contain accidental bugs.** The audit and the pilot check both look for them, and the planted code is run by tests.
- **A pilot of one repeat is noisy.** It decides only whether the suite is hard enough, not how models rank.
- **Tuning on pilot models may favour or penalise them.** Keyword changes are made without model names, and pilot models are run again after the cases are final.
- **Recall may stay flat with size.** If so, report that diff length up to 5,000 lines does not limit these models, rather than adding lines until it does.

## Open Questions

- Should the 5,000-line case count towards the score, or be reported beside it? This draft counts it.
