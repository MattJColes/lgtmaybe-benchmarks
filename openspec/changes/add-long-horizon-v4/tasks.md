## 1. Feasibility

- [x] 1.1 Find which lgtmaybe output shows batch membership, and confirm it on the v3 extra-large case
- [x] 1.2 Write the 750-line case with eight bugs, and try it on a local model and a blind reviewer before writing the rest

## 2. Corpus

- [x] 2.1 Write failing tests: case sizes, eight bugs per case, no bug repeated, at least three places per bug, no import cycles, at most 50 changed files, each bug misbehaves when run and each decoy does not
- [x] 2.2 Write the 1,600, 2,500 and 4,800-line cases and the clean case, then the suite manifest; verify 2.1 passes
- [x] 2.3 Confirm that all places of each bug fall in one batch
- [x] 2.4 Have a reviewer who did not write the cases audit them for unplanted defects

## 3. Pilot (paid; needs approval before it starts)

- [ ] 3.1 Run Muse Ember first (about $1) and stop if it reaches 85%; otherwise run all five models once each, with `bench run --output <directory outside the repository> --repeats 1`
- [ ] 3.2 Review findings without model names; fix unplanted defects, missing keywords and findings credited to the wrong bug
- [ ] 3.3 Apply the stop rule, and repeat the pilot if the bugs change

## 4. Reporting and docs

- [x] 4.1 Test and add the v4 leaderboard section, separate from v3, with its cost column
- [x] 4.2 Document the suite in the README as not yet in use
- [x] 4.3 Run pytest, ruff, ruff format and mypy, and confirm `bench report` changes no existing result
- [ ] 4.4 After the pilot passes, point the README run commands at v4
