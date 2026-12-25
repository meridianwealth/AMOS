
## Addendum 2085 — F345 / CL-1619 BUILT: the weekly sealed-plant read prints the paired timing reading beside the g2 level (R-CL774-1 (a), Ra-1 as ratified), from one copy of the function, and it decides nothing (session A13, worktree wt-A13, 2026-12-25)

Session A13, worktree wt-A13, F345-SETTLED-RESIDUAL-BACKLOG hand #2. CL-1619 carried settled CL-774's leftover
(addendum 1559 LEFTOVERS: "the weekly paired timing print in plant_weekly still waits on A8's release of that file
(CL-1028, F20), as 1509 recorded — `LIMIT — weekly timing print unbuilt`"). CL-1028 reads FIXED 2026-12-02, so the
wait is over. `fix_loop.py take` refuses a door row that is not in the queue; the note carries the drill's sections.

**The gap (R3).** Ra-1 (RATIFIED, addendum 1542 item 10) says the timing permutation is recorded on the plant pairs
weekly, beside the g2 level, and `HC.plants.leak`'s state stays the g2 level's. The reading existed only as
`scripts/plant_strategies.py` `paired_timing`, called by one test; the weekly read (`plant_weekly.tally`,
`receipts_from_tally`) never called it, so the sign R-CL774-1 rests on (66 of 82 on seed 20261108) was asserted from
one seed and re-read by nothing.

**The build.** `paired_timing` MOVES into `adaptive_apex/health/plant_weekly.py` (the script re-exports it, so the
two share one function, pinned by identity); `tally` carries it as `leak_timing` over the non-raised rows; new
`timing_line` appends it to `HC.plants.leak`'s detail after the pass-rate shift. What it does that the check does not
require: a seed with no measured pair prints UNMEASURED, never 0 of 0; pairs whose timing was not MEASURED are
counted; a week the sign turns is named in words against seed 20261108 (new `TIMING_MEASURED_ON`, the seed of
record, not a threshold). The state is still decided by the g2 level alone (twin test).

**Measured on the live store** (`data/plants/`, read-only, `research/cl1619/live_print.txt`): the eight seeds
2026-09-30 to 2026-11-08 carry no `timing_dev`; 2026-12-13 reads 90 of 102 leaked p lower, -0.705 sd, 6 against 25
below 0.05; 2026-12-20 reads 83 of 101, -0.644 sd, 4 against 24. The sign holds on both. The built receipt on seed
20261220: AMBER from the g2 level (80/120 pairs lifted, +0.034), the timing line beside it.

**Proof.** `tests/test_cl1619_weekly_paired_timing_print.py`: on 74cc143ad 10 collected, 9 failed (the plants and
twins), 1 passed (`research/cl1619/plants_on_head.txt`); built 10 passed; the eleven test files naming
`plant_weekly` or `plant_strategies`, 95 collected, 95 passed (`research/cl1619/neighbours.txt`). Focused (`tools/suite_time.py focused`, the three changed paths, 12 test files with the F200 store-write census added): 106 collected, 106 passed (`research/cl1619/focused_build.txt`).
`scripts/fix_blast.py` OWED: held for amos-assistant's turn (host memory; runs go one at a time).

Note `research/R-CL1619-weekly-paired-timing-print.md` (carries addendum 411's seven-item break-test list).

LEFTOVERS:
- fix_blast --base 74cc143ad for this build — `OWED — held for amos-assistant's turn (host memory), with 2061's, 2074's and 2081's`
- `paired_timing`'s role string still reads "(R-CL774-1 (a), provisional)" as 1509 wrote it; the ratification is addendum 1542 — `LIMIT — wording only, left unchanged so no pinned string moves`
- `selection_overfit.py`'s pointer names `scripts/plant_strategies.py` `paired_timing`, which now re-exports `plant_weekly`'s — `LIMIT — the pointer still resolves`

RULINGS: none yet. Nothing is asked: no number, threshold or ruled text moves, and no state changes in the live tree.

Tests: tests/test_cl1619_weekly_paired_timing_print.py 10 collected, 10 passed; with neighbours 95 collected, 95 passed; focused: 106 collected, 106 passed.

FILES. `adaptive_apex/health/plant_weekly.py` (`paired_timing` moved in, new `timing_line`, new `TIMING_MEASURED_ON`, `tally`'s `leak_timing`, `receipts_from_tally`'s leak detail); `scripts/plant_strategies.py` (`paired_timing` re-exported); `tests/test_cl1619_weekly_paired_timing_print.py` (new); `research/R-CL1619-weekly-paired-timing-print.md` (new); `research/cl1619/`; `research/cl1595/` (CL-1595's landing records); `MILESTONE_LEDGER.md` (this addendum); vault `05-build/open-items.md` (CL-1619's Status cell).
