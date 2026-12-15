## 1. Feasibility

- [ ] 1.1 Find which lgtmaybe output shows batch membership, and confirm it on the v3 extra-large case
- [ ] 1.2 Write the 750-line case with eight bugs, and run one cheap and one strong model on it once before writing the rest

## 2. Corpus

- [ ] 2.1 Write failing tests: case sizes, eight bugs per case, no bug repeated, at least three places per bug, no import cycles, at most 50 changed files, each bug misbehaves when run and each decoy does not
- [ ] 2.2 Write the 1,500, 2,300 and 5,000-line cases and the clean case, then the suite manifest; verify 2.1 passes
- [ ] 2.3 Confirm that all places of each bug fall in one batch
- [ ] 2.4 Have a reviewer who did not write the cases audit them for unplanted defects

## 3. Pilot (paid; needs approval before it starts)

- [ ] 3.1 Run five models once each, with results stored outside `results/raw/`
- [ ] 3.2 Review findings without model names; fix unplanted defects and missing keywords
- [ ] 3.3 Apply the stop rule, and repeat the pilot if the bugs change

## 4. Reporting and docs

- [ ] 4.1 Test and add the v4 leaderboard section, separate from v3, with its cost column
- [ ] 4.2 Document the suite in the README and point the long-horizon run command at it
- [ ] 4.3 Run pytest, ruff, ruff format and mypy, and confirm `bench report` changes no existing result
