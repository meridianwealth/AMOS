# R-CL830 — the git_env census read at landing, and never naming a correct site (F22: CL-830, CL-848, CL-849; session A5, 2026-11-18)

Three rows in one cluster, one mechanism. CL-848 and CL-830's six sites are the census red at HEAD;
CL-830's gap is that nothing on the landing route reads the census, so the red recurs; CL-849 is
the census naming a correct site, which a blocking check must never do.

## Route (R4)

**The claim (CL-830), with its file and quote.** `tests/test_git_env_census.py::test_no_unscrubbed_git_site_and_no_git_dir_setter_in_the_tree`
read red at HEAD: *"tests/test_cl754_submit_cost.py:23 SCRATCH_UNSCRUBBED — a git call in a scratch-repo
builder whose env is not from git_env"*, and the same for `tests/test_cl755_eol_guards.py:85` and `:128`
(measured 2026-11-18 at a67661e7 in wt-A5, 1 failed, 8 passed). `scripts/mc_cl737.py` and
`tests/test_cl750_sitting_root.py`, named in the row, had already been repaired by their owners.

1. Our cached data: the census itself, run at HEAD, is the reading above.
2. The failing thing's own docstring: `git_env.py` says the census is *"the tree-wide reading
   `tests/test_git_env_census.py` holds at zero"*; nothing in it says WHEN it is read.
3. The provenance and its scope: `adaptive_apex/governance/test_scanners.py` states the scope of the
   selection that should have run it: *"A census reads a folder BY GLOB and names no file, so a NEW
   `scripts/mc_*.py` met no closure, and the close that added it never ran the census it broke."* The
   ruled focused set keeps `--scanners` OFF (ledger 24e394f9, `research/R-CL706-scanners-or-loop-census.md`).
4. Who consumes the value: every focused set and close that selects the census test, which carries a red
   no build in it caused (F122, F114 and A2's F183 set, per the row).
5. **The store that records what happened answered**: git's own record. The four landings are
   d998a297, 4d7969bf, 800bc5ee (and earlier dff0f91e); each added its site, and each went through
   `tools/safe_commit.py`, which reads `commit_guard.census_regressions` (gate_report's censuses only,
   and `_OUT_OF_SCOPE = ("tests/", ...)`) and no git_env census at all.

**CL-849's claim, routed the same way.** `git_env._helper_names`: *"if isinstance(n, ast.ImportFrom) and
n.module and n.module.endswith("git_env")"* — an ImportFrom whose MODULE is `adaptive_apex.governance`
and whose NAME is `git_env as GE` adds nothing, and `_refs_helper` accepts only the literal `git_env`.
Answered at step 2 (the code read against its own docstring: *"Names imported from git_env"*).
Clause (a) applies: the census and the code it reads disagree on what "from git_env" means, and that
contradiction is the finding.

## Check what exists

- `tools/capability_inventory.py --check census`: 76 modules; the two that matter are
  `governance/commit_guard.py` (CL-275 `census_regressions`, the commit route's census-before-landing
  for gate_report's censuses) and `governance/test_scanners.py` (CL-677, folder-scan selection for a
  close). Neither reads the git_env census at landing.
- `git_env.census_source(rel, src)` already reads one file; `PLANTED_SETTERS` already declares
  deliberate setters (`git_env_planted_setters.json`). Built on both; nothing duplicated.

## Differential

- **G1 (taken): the commit route does not read the git_env census.** Evidence for: all four
  offending commits carry `Commit-Route: safe_commit`; the route's only census leg is gate_report's, and
  it skips `tests/` outright. Evidence that separates it from G2: the replay below names exactly the
  four commits that broke the census, at the commit, from the commit's own bytes.
- **G2: the focused set does not select the census.** True (test_scanners would, but `--scanners` is
  ruled off), but making the focused set run it re-opens a settled ruling (24e394f9) and still leaves a
  session that skips the set free to land the site. A focused set is advice; the route is the gate.
- **G3: authors copy an old unscrubbed shape.** True of 4d7969bf (mine) and d998a297, but a habit
  is not a mechanism; G1 is what lets the habit land.
- **CL-849, D1 (taken): the alias is unread.** D2 (the census is right and GE sites are wrong) is
  refuted by `git_env.scratch_env` being the same object under either name; A2's rename with no other
  change cleared both lines (the row's measurement).

## Gap (R3)

**Missing:** a reading of the git_env census on the paths a commit changes, before it lands, that
refuses only what the commit ADDS. **Today, in its absence:** the census is read only when a test run
happens to select it, so a new scratch-repo git call lands and every later close that selects the census
carries the red. **And (CL-849):** the reader names a correct, aliased site, so a blocking reading would
stop correct code.

**What the mechanism does that the check does not require:** the census test only needs the tree green
today; the mechanism refuses the NEXT unscrubbed site at the moment of landing, reads a setter declared
in the same commit as declared (as CL-275 reads the commit's own gate_report), and never refuses an
inherited finding however its line moved, so a pre-existing red elsewhere never blocks an unrelated
commit.

## Classification

Engineering tooling: a new refusal in the commit route for a class of code defect, the census rule
unchanged. No money, venue order, universe, compliance, §51 / §46.3 amendment, append-only rewrite,
external send or new number in a decision path. Not parked.

## Pre-mortem

Assume it failed in a month. Why?
1. **It refused correct code** (an effective false positive), sessions learned to route around it. —
   CL-849 fixed first; replay below measures the rate on 1,032 real commits.
2. **A site arrived by a path the route does not see**: an argv built elsewhere (the census's own
   stated limit), or a declaration removed from the JSON in a commit that touches no .py. — Stated as
   limits; the tree census in the suite still holds the population at zero.
3. **A commit made by a plain `git commit`.** — `HC.governance.commit_route` already names those.
4. **The line-text matching let a moved-and-edited unscrubbed line through as inherited.** — Only when
   the stripped text is identical, i.e. the same finding; an edited line is new.

## Research (graded)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Sadowski, van Gogh, Jaspan, Söderberg, Winter, "Lessons from Building Static Analysis Tools at Google", CACM 61(4), 2018, doi:10.1145/3188720 | *"the dashboard saw little use because a bug dashboard was outside the developers' usual workflow, and distinguishing between new and existing static-analysis issues was distracting."* A blocking check *"should ... produce no effective false positives (the analysis should never stop the build for correct code)"*. The Clang team enabled a diagnostic *"as a compiler error (not a warning, which the Clang team found Google developers ignored) to break the build"*, once *"the codebase was cleansed of an issue"*. | Google-scale monorepo, compile-time checks; the shape (block at the point of change, only new issues, zero false positives, clean the backlog first) transfers; their scale does not matter here |
| A (argues the other way) | Same paper: *"Enabling these checks as compiler errors would require manual cleanup of existing instances that is infeasible"*; checks that cannot meet the bar are shown at review (*"up to 10% effective false positives"*) or left to batch | A blocking gate is right only for a check that is understood, actionable and has no false positives; otherwise advisory placement is better. | Here the existing population is ZERO after this commit and the false-positive rate is measured below, so the blocking placement qualifies; if either fails, this argues for demoting it |
| B | none taken | — | — |

Decision rests on A. The opposing reading sets the two preconditions this note measures: backlog at zero,
and no effective false positive.

## Reconciliation

- **Code** (what runs): the census exists and is correct apart from aliases; the route reads only
  gate_report's censuses, and skips `tests/`.
- **Vault** (what was ruled): CL-358 built the census to be held at zero; CL-275 ruled that the commit
  route refuses what a commit makes worse than HEAD; the focused set's scanners stay off (24e394f9).
- **Research**: block at the point of change, only on new findings, only with no false positives.

They agree once the reason for the disagreement is named: the census was built before CL-275's landing
idea existed (unbuilt intent: CL-275 covered the censuses of its day), and the ruled focused set
deliberately does not carry folder scanners, so the route is the only place left to read it.

## Own measurement (D)

Measured on this tree (git's own history, read-only; `research/data/R-CL830/replay_landing.py`,
output `named.jsonl` and `summary.json` beside it): `landing_regressions` replayed over every non-merge
commit since the census was created (6fea98bb, 2026-10-23) to b2036e1b (the tree's HEAD when it ran), and separately b2036e1b..81b9739c (4 commits, 3 read, 0 named), each changed census file read
at the parent and at the commit, each side with its own tree's setter declarations.

2,107 non-merge commits in range; **1,032 change a census file and were read; 5 are named**:

| Commit | Date | Named | Was it a real census break? |
|---|---|---|---|
| dff0f91e | 2026-11-12 | scripts/mc_cl616_robust_szz.py:73 SCRATCH_UNSCRUBBED | yes: repaired by 7177c91a (CL-616 census fix) |
| c86d3ad1 | 2026-11-11 | scripts/mc_f22_sixth_fold.py:226, :242 SETS_GIT_DIR | yes: declared as planted setters only later, by 40717a76 |
| 4d7969bf | 2026-11-17 | tests/test_cl755_eol_guards.py:85, :128 | yes: this row (mine, CL-755) |
| d998a297 | 2026-11-17 | tests/test_cl754_submit_cost.py:23 | yes: CL-848 |
| 800bc5ee | 2026-11-17 | scripts/mc_cl737.py:96 | yes: repaired by its owner since |

**Effective false positives: 0 of 1,032** (each of the five broke the census the suite holds at zero),
and cb7dae30, the aliased landing CL-849 describes, is not named (pinned by
`test_the_aliased_landing_replays_as_clean`). **False negatives: none known**: every red the census
has carried since its creation that the row and the two earlier repairs record is in the table. The
first replay, which read every commit with TODAY's declarations, missed c86d3ad1 because 40717a76's
later declaration masked it; the reading of each side's own declarations was built for that, and the
replay re-run (the result above).

## Simulation leg

None, by design: no figure, threshold or policy number moves. The measurement above is a replay of the
real population, not a simulation; the plants are `tests/test_cl830_git_site_landing.py`.

## Plant and twin

`tests/test_cl830_git_site_landing.py`: aliased sites clean (RED on HEAD, both alias forms), with twins
that an alias of another module, or of a module merely ending `git_env`, is still named; a new
unscrubbed site, a new file, and an undeclared setter named (RED on HEAD: no reader existed); twins for
a scrubbed site, an inherited finding whose line moved, a declaration in the same commit, deletions and
non-census paths; the route itself refuses a new site in a scratch repository (RED on HEAD's
`tools/safe_commit.py`, measured by running the test against HEAD's bytes) and lands the scrubbed and
inherited twins; and the four landings replayed from git's record.

## Break-test before adopting

- Reused holdout: none; the replay is the whole population, not a tuned sample.
- Hindsight labels: the "true positive" label is the census's own verdict at that commit, which is the
  rule being enforced; nothing labelled after the fact.
- Small N per cell: four positives in about a thousand commits is small, which is why each is listed
  by commit and read, not summarised as a rate.
- Uncounted trials: one design; the planted-declarations reading was added after the first replay
  showed c86d3ad1 masked by TODAY's JSON, and the replay was re-run, both recorded here.
- Cost differences: about 4 minutes for the full-history replay; at landing it reads only the commit's
  changed files, two AST parses each.
- A settled ruling it re-opens: none; the focused set is untouched (scanners stay off).
- An existing module it duplicates: none; it reuses `census_source` and sits beside CL-275's leg.

**Agreement:** code, ruling and research agree that the route is where the census belongs and that it
must refuse only new findings; the measurement agrees (every commit it names broke the census, and the
aliased landing cb7dae30 is not named). They DISAGREE on one point the build does not settle: the
research's precondition of zero false positives is measured on history only; a site the census
cannot read (argv built elsewhere) is a false negative, which the route inherits from the census.

## Limits, stated

- An argv not written as a list literal starting "git" is not read (the census's own limit).
- A commit that only removes a setter declaration from the JSON, touching no .py, is not re-read
  against the files that declaration covered; the suite's tree census still catches it.
- The route reads its own tree's `git_env`, so a change to the census rule takes effect from the commit
  after it lands.
