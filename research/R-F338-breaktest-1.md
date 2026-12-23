# F338 break test #1 — CL-1427's build (addendum 1781, A2), registered at its re-hand (session A10, 2026-12-23)

F338-COLD-START-SEED-UNRECORDED came back to A10 for its close (batch B-2026-12-22c) with no break test in the lens record (`tools/handoff_check.py` advisory, R-CL881-1). The build is A2's, c3b9fec8: `cold_start.seeded_and_declared` merges P-R28's pseudo-evidence exactly as `seeded` did and appends a `("cold_start", clause)` entry to every patch's `factor_basis`, which `attention_index` writes into each INDEX_VALUE and FOCUS_DECISION row. A2's research is `research/R-CL1427-cold-start-seed-recorded.md` and is not repeated here. Nothing in this note was built in this hand; the two scripts under `research/data/R-F338/` are measurement only.

The claim attacked: "the P-R28 cold-start seed is declared in every patch's factor_basis on every allocating tick, and the allocator's numeric input is unchanged".

### Break test F338-COLD-START-SEED-UNRECORDED#1
- attack the check's own claim :: `py -3.14 research/data/R-F338/breaktest_numeric_unchanged.py` (output `research/data/R-F338/breaktest_d3a1613a.out`): allocate_attention run twice per world, once on `seeded(raw)` and once on `seeded_and_declared(raw)`; index_values, focus, shadow and promoted identical in 20 of 20 worlds, every INDEX_VALUE and FOCUS_DECISION row marked, the outside-vocabulary trace on exactly the bond patches
- include files I did not write :: `py -3.14 -m pytest tests/test_cl1427_cold_start_seed_recorded.py tests/test_cl1404_cold_start_class_key.py tests/test_cl1407_attention_ladder.py tests/test_cl1408_learner_report.py tests/test_cl1436_crowding_wired.py tests/test_cl1440_edge_life.py tests/test_cl1465_crowding_switched_on.py tests/test_prospecting_allocation.py tests/test_prospecting_sentinel_and_emission.py` at d3a1613a1 in wt-A10: 85 collected, 85 passed; all nine were written by other sessions (A2, A11, A14, A1, A5 and earlier)
- vary the world size :: `research/data/R-F338/breaktest_numeric_unchanged.py:16` SIZES = (1, 4, 12, 60) patches per world, five classes (four in ASSET_CLASSES and bond outside it), seeds 0..4
- try the obvious fix and show it is wrong :: `research/data/R-F338/breaktest_d3a1613a.out` last three lines: the obvious fix, one `seed_note()` line per tick (the helper that had no caller), names no class and no per-patch addition, so it cannot tell a reader which figures in a row were seeded nor separate a deliberate non-seed from a new class; A2's note section on the C-graded source carries the same refutation
- run it where I did not write the tests :: the 85-test run above, in wt-A10 at d3a1613a1, a tree and a HEAD other than A2's wt-A2 at c3b9fec8
- reproduce on the unchanged code first :: `research/data/R-CL1427/plants_on_head_57b25495.out`: A2's six plants RED and two twins GREEN on 57b25495 before the build (addendum 1781)
- walk it on the AST, not on a string :: `py -3.14 research/data/R-F338/ast_walk.py` (output `research/data/R-F338/ast_walk_d3a1613a.out`): across scripts/ and adaptive_apex/ the only calls are `scripts/run_prospecting.py:499 seeded_and_declared` and `adaptive_apex/prospecting/cold_start.py:187 seeded` (inside seeded_and_declared), so no caller reaches the allocator through the unrecorded merge

## Legs (carried from the build's own record; the measurement above is new)

**Simulation leg (planted run):** tests/test_cl1427_cold_start_seed_recorded.py

No figure, threshold or policy moves in this build, so no `scripts/mc_` gate is owed; the 20-world measurement in `research/data/R-F338/breaktest_numeric_unchanged.py` is a break-test run, not a gate.

Graded leg: the build's sources are `research/R-CL1427-cold-start-seed-recorded.md`, cited and not re-read here. The one row this break test leans on:

| Grade | Source | Locator | Depth | Quoted (verbatim, as carried in A2's note) | Scope, as the source states it |
|---|---|---|---|---|---|
| A | Gelman et al., *Bayesian Data Analysis*, 3rd ed., 2013, ch. 2 | research/R-CL1427-cold-start-seed-recorded.md:82 | AS GRADED in A2's note | "A conjugate prior is equivalent to pseudo-counts; posterior summaries should state the prior so data and prior can be separated." | conjugate priors; says the prior must be stated, not what value it should take, so it bears on the recording and not on P-R28's figures |

Own measurement: measured on this tree (d3a1613a1): the 20-world run, the AST walk and the 85-test run above. Not measured: the live ledger. c3b9fec8 is not an ancestor of the running release r20261207-0ba5bb7 (`git merge-base --is-ancestor c3b9fec8 0ba5bb7e` false, `tools/release.py status` current r20261207-0ba5bb7), so no live row can carry the clause yet and none is claimed (R4 clause (c)).

**Agreement:** the code (one declaring caller, by AST), the simulation (numbers identical, every row marked, 20 of 20 worlds) and the research (state the prior so data and prior separate) agree that the build records the seed and moves nothing. They disagree on nothing this break test attacks. The open reading, C-D13's "seed the first phase" against the module's every-tick decay design, is A2's stated LIMIT and not this note's.

What it did not attack: whether P-R28's figures are right (a priori, grade E, unchanged by the build), and whether the seed should stop after the first phase.
