# F118 — four gate repairs: the §46.3 predictions, recorded before each repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04, written on repo HEAD 65a99400 before any of these gates is edited.
**This file is the prediction**; it lands strictly before each builder change, and each repair is its own commit (R3).
The reading of §46.3 is R-F118-1 (RATIFIED, ledger addendum 939). Each row's own cell reads `Needs a ruling: no`.

The shared shape, and why each repair below pins or filters rather than changes a criterion. A gate's oracle judges one
text. Barr et al. (IEEE TSE 41(5), 2015, section 5.3, grade A) put it: regression testing *"rests on the implicit
assumption that the previous version can serve as an oracle"*, so an oracle belongs to the inputs it judged. Luo et al.
(FSE 2014, grade A, 201 fixing commits across 51 Apache projects; Gruber et al., ICST 2021, replicate the method on
Python) count dependence on time and on shared state among the root causes of tests that flip with no code change.

## CL-461 — `mc_cl265_cl270_rung.py` G6 and `mc_cl240_floor_lock.py` I6

**Defect.** Each discrimination invariant reads its before-arm from `git show HEAD:<module>`, so once the build landed HEAD
IS the build. G6 has been False on every release that could run it; the second gate's own output says *"NOTE: the
candidate IS HEAD's blob"* and fails `I6_discriminates`.

**Repair.** The before-arm is read at a constant, the commit before each build, as `mc_cl351_cache_pair_journal.py` pins
`PRE_FOLD`: 2e634ccf (the parent of 724987ff, CL-265/270) and 5ae97db1 (the parent of e1a98b3b, CL-240). No invariant text
changes.

**Clauses.** 1, GREEN before the first RED: both measured before their build's landing commit. 2, the landing commit itself
removed the stressor, the old code, from what the gate calls old. 3 and 4, the oracles and plants are byte-identical.
**Limit:** clause 1 cannot be replayed at a parent, because the gate did not exist there; the row records the reading.

**Prediction.** `mc_cl265_cl270_rung`: GREEN, G1 to G6 true. `mc_cl240_floor_lock`: GREEN, 6 of 6, I6 true.

## CL-468 — `mc_bar_latency_edge.py`

**Defect.** `part_real` takes every `final_pass` cell and `_daily_job` reads `rs.GRIDS[fam]`, so the first hold-premium passes
(family `buy_and_hold`, which GRIDS rightly lacks) raise `KeyError` before the Monte Carlo leg runs. Measured today: RED, rc 1,
77 s, `KeyError: 'buy_and_hold'`.

**Repair.** The real leg reads the families GRIDS carries and names every other cell under `skipped_not_timing`. The real leg is
REPORTED; `main` fails only on an MC plant. A hold has no timing to delay, so it is outside the question this leg asks.

**Prediction.** Exit 0 with both plants as before, every `buy_and_hold` cell named under `skipped_not_timing`.

## CL-471 — `mc_f50_forward_judge.py` I6

**Defect.** `replay_leg` replays the judge as of 2026-10-08 over the LIVE registry, so every strategy registered since joins the
not-askable count its fixed 6 is checked against.

**Repair.** For that one call `forward_registry.read` returns rows verified on or before 2026-10-08, as CL-443 did for
`mc_f10_cost_input` (768bef10). The count of 6 and the expression are byte-identical; `forward_judge.py` is not touched.

**Prediction.** GREEN. The replay's not-askable set is exactly BH-ISUS-001, S-BG-0238, S-BG-0239, S-BG-7669, S-BG-7685 and S-BG-8878,
every plant RED. Its runtime is outside this repair: the gate also read TIMEOUT at the 900 s default today, under load.

## CL-478 — `mc_cl351_cache_pair_journal.py` and `mc_f98_store_writes.py`

**Defect.** Each adds a worktree of the repository for a census of old code, then removes it with the plain git command, the form
ARCH-06 section 28.F(iv) forbids. The worktree tool cannot serve here, because its removal writes to the assignment board, and a gate
must not.

**Repair.** No worktree at all: a new helper `git_env.archive_tree` extracts the old commit's tree into a temporary folder, which
`shutil` then removes. It writes nothing to any repository, so there is nothing to remove from one. It is a repair of how a gate
reads old code, never of what it checks.

**Prediction.** The census legs read the same `prefold_findings` as before. `mc_f98_store_writes` keeps its verdict. `mc_cl351`
stays RED on J5 alone, which is CL-469, Hussain's.
