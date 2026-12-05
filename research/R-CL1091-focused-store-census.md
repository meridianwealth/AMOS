# R-CL1091 — the builder's focused set selects no estate-wide store-write census (F140, session A12, 2026-12-05)

Row: CL-1091 (vault `05-build/open-items.md`, logged by A9 under F257, measured 2026-12-05). Base 667fad23
(wt-A12 synced 2026-12-05 ~12:45Z).

**Four-step: step 1 of 4**

**Why this note has four steps.** The row is engineering. But the fix adds a test to the builder's focused set,
and Hussain RULED that set's shape (FIX_DRILL.md dated addition 2026-11-16, ledger 24e394f9: the one-liner plus
the loop census, with scanners off). The precedent of F234 / CL-837 (FIX_DRILL.md dated addition 2026-11-20)
reads "The ruled set of 2026-11-13 is unchanged: no test is added to it", which treats adding a test as ruled
ground. So the reading is self-resolved as **R-CL1091-1** and built PROVISIONAL (ledger 0766b79b's route), not
taken as settled. **Disclosed:** the selector change and its plant were drafted on this tree, and the plant was
run, BEFORE that was recognised (a focused run turned up `tests/test_cl706_focused_verb.py`, which pins the ruled
shape). Nothing of the build is committed before the pre-registration and the results below. The gate (step 4)
does not reuse the plant: it tests every file the census walks, not one path.

## 1. Route (R4)

**The claim, with its file and quote.** `tools/suite_time.py` `focused` builds the builder's set from three
sources only: `TS.direct(...)` (import edges), the changed test files, and `LOOP_CENSUS` "when a changed path is
in a standing loop's reach" (its docstring). The append census `tests/test_f200_append_census.py` reads every
`.py` under `append_census.ROOTS = ("adaptive_apex", "scripts", "tools")` in
`test_the_estate_has_no_bare_store_append`. None of the three sources selects it for a file it scans but does not
import.

1. *Our own cached data.* Reproduced on 667fad23: `py -3.14 tools/suite_time.py focused --paths
   scripts/run_health_checker.py` lists 39 test files and none of test_f200, test_f98, test_cl544 or test_cl731,
   which matches A9's measurement.
2. *The failing thing's own docstring.* `focused` says "the loop census (`LOOP_CENSUS`) when a changed path is in
   a standing loop's reach". It promises nothing for an estate-wide census.
3. *Provenance and its scope.* The 2026-11-16 ruling's scope is loop reach. It is silent on estate-wide censuses.
   That silence is the gap, not an explanation of it (clause (b)).
4. *Who consumes the value.* The builder, before landing. The full suite runs only at the nightly promotion and
   in queued closes, so the red lands on a PEER's close: F06 came back NOT_CLOSED on 867cf91e's red, per the row.
5. *The store of what happened.* Git records two slips of exactly this shape:
   - 867cf91e (A9): `scripts/run_health_checker.py` gained `_bfh = open(_blog, "a", ...)`. Repaired at 69502641.
   - 245af6d6 (A1): `adaptive_apex/health/ruled_behaviour.py` gained a detached log. Repaired at 55858062, whose
     message says "a test my focused set did not select".

   Both build commits report a green focused set.
6. *The ledger.* No disposition of CL-1091 exists (the row is OPEN, Status `—`).

The claim survives the routing: step 5 answers it with two recorded slips.

## 2. Step 1: each option broken alone on our stores

Measured on 667fad23, 2026-12-05. The store is this repository's git history, and the selector is run as shipped.

- **O0, keep it as it is: the post-submit gate catches it.** Broken on the record. In both slips it did catch the
  red, but on a PEER's queued close (F06 NOT_CLOSED) and with an S1 repair commit each (69502641, 55858062).
  Detection was not lost, only delayed, and someone else paid for the delay.
- **O1, a census trigger: add each estate-wide census whose OWN file walk reads a changed path.** For
  test_f200 the walk is `append_census.files`: 1,239 files, all `.py` under the three ROOTS except
  `scripts/mc_*.py` and `__pycache__`. Attack: does it catch both slips? Measured, it selects test_f200 for both.
  For 867cf91e it was selected by 3 of the 4 changed paths, and for 245af6d6 by 6 of the 9. Attack on its cost:
  test_f200 alone takes ~51 s (`pytest tests/test_f200_append_census.py`, 11 tests). It would join nearly every
  code build's set, because nearly every code path is walked. Attack on its blind spot: a deleted path is not
  walked, but a deletion cannot add a bare append. A NEW file is walked as soon as it is on disk, and the builder
  runs `focused` on its working tree.
- **O2, put the nightly health checker into "a standing loop's reach".** Broken: the loop censuses read the same
  list (`store_write_census.loop_scripts`, from `scripts/daemon_manager.py` LOOPS: 15 loops, without
  `run_health_checker.py`; `tests/test_f98_store_writes.py:37`, `tests/test_cl731_loop_reach.py:52`). Selecting
  them for the nightly would run three tests that cannot see it. On the record they passed alongside the repair
  (69502641's message: test_f200, test_f98, test_cl544, test_cl731, 65 collected, 65 passed). And test_f200, the
  red that actually landed, is not among them, so O2 catches 0 of the 2 slips. Making the nightly a loop under
  the F98 census widens a check, which R3 bars in the same act as a build.
- **O3, turn `--scanners` on by default.** It catches test_f200 for `scripts/run_health_checker.py` (measured: 79
  test files with scanners, against 39 without). Broken: it reverses "Folder scanners (`--scanners`) stay OFF by
  default, as ruled" (24e394f9), a settled ruling. It also roughly doubles the set for this one path.

## 3. Gap (R3)

**Missing:** a rule that selects a census by what the census READS. `focused` selects by import edge or by loop
reach, and an estate-wide census reaches files by neither. **What the system does today in its absence:** a bare
store append outside the loops lands with a green focused set, and HEAD goes red. The next peer close or the
nightly promotion pays for it.

## 4. Classification

Nothing in the delegation interval: no money, venue order, universe, compliance, §51 or §46.3 amendment,
append-only rewrite, external send, or new number in a decision path. It is developer tooling. It does touch a
RULED procedure (the focused set), hence R-CL1091-1 PROVISIONAL.

## 5. Pre-mortem: this fix failed in a month, why?

- A NEW estate-wide census was added and nobody registered it, so the same slip happened through a different
  census.
- A walker became slow or heavy, so `focused` slowed down for every code change.
- The added ~51 s pushed builders back to the bare one-liner, so the set ran less, not more.
