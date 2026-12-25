# R-CL1595 — the benchmark plants a committed artifact record's lost word, for `HC.arch.artifact_records`

Session A13, worktree wt-A13, F345-SETTLED-RESIDUAL-BACKLOG hand #2, 2026-12-25. Carrier row CL-1595 (settled
CL-931's leftover).

## 1. Route (R4)

**The claim, with its file and quote.** `MILESTONE_LEDGER.md` addendum 1414 LEFTOVERS: "`HC.arch.artifact_records`
has no planter in `adaptive_apex/health/benchmark.py`'s PLANTERS — `LIMIT — the question can now be benchmarked in a
copy, and a planter is a separate build`". The question's own registration, `adaptive_apex/health/detector_changes.py`
(the F66 entry): `prospective_by_hand=(False, "every loss it has read is in the census or the working tree it was
shaped on - shadow until a loss after the cut is named")`.

**Step that answered: 2, the failing thing's own docstring.** `benchmark.py`'s module docstring says a planter
"writes a NEW instance of the fault into a temporary copy of the estate — a different store, field or module from
every logged instance". No planter of any class writes into a committed record under `artifacts/`: the four K05
candidates before this build (frozen_family, two scalars, fixed_fee_parity) all write `data/`. Step 3 (the
provenance and its scope): CL-931 made the copy's own repository honour what the copier took, so a committed record
in `artifacts/counterfactual` and `artifacts/health_benchmark` (the two folders `EXTRA_DIRS` copies) is a real
commitment inside the copy; that is what makes the plant possible now.

## 2. Check what exists

`tools/capability_inventory.py --check "artifact record planter"`: no module. Read: `benchmark.py` `PLANTERS`,
`_pick`, `plant_k05`, `judge`, `_alarms_naming` (the SHADOW grade); `artifact_records.py` (`working_changes`,
`receipt_from`, `grouped`); `git_env.py` (`private_clone`, `scratch_env`, `run_scratch`);
`scripts/run_health_benchmark.py` (the clone is made BEFORE `bm.plant`, line 92 then 97). The fault log already
classes this fault: `FAULT_CLASS["CL-204"] = "K05"` ("a gate rewrites its committed artifact on every run, so the
record a ledger addendum cites and the file on disk stop agreeing"). So no new class is needed; the plant is a fifth
K05 candidate.

## 3. Measure on our stores

Derived from data, this tree at c0d3a0b36 (`research/cl1595/candidates_on_tree.txt`): 174 tracked
`artifacts/counterfactual/**/rows.jsonl`; 23 in the shaped-on sets; 147 hold one `g1_state` value on every row;
**4 eligible** (2026-09-21, 2026-09-22, 2026-09-26, rt33_full). The live tree's working copy of both copied folders
differs from HEAD in **0** records today (`artifact_records.working_changes` on the live tree, read-only), so a
copy's control carries no working-tree loss there to mask a plant. The newest live receipt of the question reads
SHADOW "would read AMBER" with 9 committed losses after the census and 8 working-tree losses, none in either copied
folder.

## 4. Differential

- **G1 (taken): no planter exists for the question.** Evidence: no planter writes under `artifacts/`; addendum 1414
  says so; nothing in `benchmark.py` names `artifact_records` but a FAULT_CLASS comment.
- **G2: a planter exists in another class's candidates but cannot reach the question in a copy** (the CL-931 copy
  defect). Ruled out: CL-931 is fixed (`write_copy_scope` / `_declare_uncopied`), and no candidate writes the
  folder at all.
- **G3: the question cannot be benchmarked (K00-like).** Ruled out by CL-931's own limit line ("the question can now
  be benchmarked in a copy") and by the plants of section 12, which run the real question on a real repository.

## 5. Gap (R3)

**Missing:** a plant that puts a committed record's lost word in front of `HC.arch.artifact_records`. **Today:**
the benchmark plants 18 classes and none of them writes a committed record under `artifacts/`, so the benchmark
cannot say whether the question catches the next instance, and the question's shadow exit has only a live instance
to wait for.

**What the mechanism does that the check does not require:** it takes only records the copy's own repository
tracks and holds unchanged on disk (an untracked record has no commitment; a dirty one is in the control), never a
set the question was shaped on (`K05_RECORD_SHAPED_ON`), and stamps the file at the run's `now` so an equal-size
rewrite is not hidden by git's stat cache; its twin is the S6 correction (the same changed row appended), so an
alarm that fires on any touched record is graded INDISCRIMINATE, not caught.

## 6. Classification

None of the stop kinds: no money, venue order, universe or compliance act; no §51 or §46.3 amendment; no append-only
rewrite (the plant writes only inside a temporary estate copy); no external send; no new number in a decision path
(`K05_RECORD_SHAPED_ON` is two run days derived from `research/R-F66-artifact-records.md` §1, and the benchmark is a
measurement, not a decision path). The detector gate's registration of the question is NOT changed: it claims no
benchmark class (`()`), and claiming K05 would judge the question on every K05 instance, which it does not cover.

## 7. Pre-mortem

Assume this failed in a month. Why?

1. **NOT PLANTED every night**: the 4 eligible records are rewritten by a re-run, or a copy carries them dirty.
   The planter then returns None and `_pick` tries the other K05 candidates; a seed whose order puts this candidate
   last plants elsewhere. Reported as a different target, never a miss.
2. **INDISCRIMINATE**: another nightly question names the record path on the twin too (a freshness or store
   question reading the file's new time). The twin carries the same time stamp, so `judge` grades it
   INDISCRIMINATE, which is the truth about that question, not a planter defect.
3. **A seed's K05 target moved**: `_pick` shuffles five candidates where it shuffled four, so a seed that drew
   frozen_family may now draw another. K05's grades by seed are not comparable across the change (section 11).
4. **The grade is SHADOW, not CAUGHT**: the question is in shadow. That is the honest grade; it is evidence for the
   gate, not a catch.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | this tree, `research/cl1595/candidates_on_tree.txt` | 4 of 174 tracked rows files eligible; 0 working-tree losses live in the copied folders. |
| D | S2 | `research/R-F66-artifact-records.md` §1 | the shaped-on sets: the census commit 346b10c's three 2026-09-19 files and the 91 working-tree losses of 2026-10-08. |
| D | S3 (argues the other way) | `benchmark.py` FOOTPRINTS: "A real fault arrives through the loops' own writes, never as an edit to history" | read against this plant: here the edit to history IS the fault (S6), and the tamper baseline holds no artifacts record, so the plant takes no credit from the tamper check. |
| A | S4 | DeMillo, Lipton & Sayward (1978), "Hints on test data selection", IEEE Computer 11(4) — fault seeding | NOT USED: not read in full here; nothing rests on it. |

**Graded leg: none read in full**

The build adds a fault instance to an existing, ruled benchmark design; no
external source bears on the choice.

## 9. Reconciliation

Code: no planter writes `artifacts/`; the question runs in every copy and the copy's repository honours its scope.
Vault/ledger: CL-931's leftover names the planter as owed; CL-204 classes the fault K05. Research: our own F66 note
names the shaped-on sets. They agree; the one disagreement read (S3, FOOTPRINTS) is resolved by scope: FOOTPRINTS
guards plants of OTHER faults from being caught by the tamper check, and this fault is the rewrite itself.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1595_k05_artifact_record_planter.py

No figure, threshold or policy moves. The real question (`working_changes` + `receipt_from`, shadow) is run on real
throwaway git repositories shaped like a copy (index at HEAD, an untracked and a dirty record, the stat cache
refreshed), five plant seeds and three twin seeds. A full benchmark run of K05 on the live stores is the
benchmark's own (`HC.benchmark.age`, CL-1214), not run here (host memory: runs go one at a time).

## 11. Break-test before adopting (addendum 411's seven items)

1. Reused holdout: none; nothing is fitted. The plant avoids the sets the question was shaped on.
2. Hindsight labels: none; the fault and its twin are fixed before any run, from CL-204's class and S6's rule.
3. Small N per cell: 4 eligible records on this tree; one instance per seed, as every class (benchmark LIMITS).
   Stated as a limit, not a rate.
4. Uncounted trials: the plant tests above are the only runs; no benchmark run was made and discarded.
5. Cost differences: none; no cost figure is read or moved.
6. A settled ruling it re-opens: none. The detector gate's F66 registration, the shadow, and H68 stand unchanged;
   R-24 (a) (every class twinned) is met by the twin.
7. An existing module it duplicates: none; `_pick`, `_rows`, `_dump_like`, `git_env.run_scratch` and the question
   itself are reused. **Broke, and fixed:** the first build wrote with the old file time kept (as other planters
   do); an equal-size rewrite (FAILED to PASSED) under a refreshed index could then read unchanged to git, which
   would blame the checker for the planter. Both writes now stamp `now`, pinned by the stat-cache test.
   **Broke a second time, and fixed:** the focused set's F98 census
   (`tests/test_f98_store_writes.py::test_no_standing_loop_rewrites_a_store_in_place`) read the build's raw
   `path.write_bytes(out)` as an IN_PLACE store write in a module the loops reach. The write now goes through the
   planters' one declared site, `_write_keeping_time`, and the time is then set to `now`; F98 file and the new
   tests 49 collected, 49 passed (`research/cl1595/after_f98_fix.txt`).

## 12. Plants

On HEAD c0d3a0b36 (`research/cl1595/plants_on_head_c0d3a0b36.txt`): 14 collected, 13 failed (the plants and twins:
no candidate writes the folder, and the constant does not exist), 1 passed (unavailable when only excluded records
exist). Built: 14 passed; with `tests/test_f101_sizer_fixed_fee.py`, `tests/test_health_benchmark.py` and
`tests/test_artifact_records.py`, 186 collected, 186 passed (`research/cl1595/built.txt`).

## 13. Agreement

**Agreement:** CL-931's leftover, CL-204's class and the question's own receipt agree on what the next instance
looks like: a committed record whose file on disk no longer keeps its words. Disagreement, stated: FOOTPRINTS reads
against any plant that edits history; scoped in section 9.
