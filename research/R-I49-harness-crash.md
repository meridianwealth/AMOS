# R-I49 (crash half) — why the weekly planted harness judged nothing, and whose fix it was

*Research, break tests and build, 2026-10-05/06, on Hussain's instruction
"okay lets do I49". Companion to `research/R-I49-power-line.md` (the power
half, addendum 592).*

## 1. Route — the claim, with its file and quote (R4)

Register row I49: *"The weekly plant harness crashed on 192/192 cells (seed
20261004, a dials file the scratch root lacks)"*, blocked on *"the dials
dependency — the creation track's (`scripts/loop_background.py` reads a dials
file the harness scratch root lacks)"*. R4 step 5, the store that records what
happened (`data/plants/verdicts_20261004.jsonl`): every row reads *"RAISED
FileNotFoundError: … scratch_20261004\\loop_state\\bg_regime_dials.json"*.
Step 2, the failing thing's own code: the loop's reader is
`json.loads(DIALS.read_text(...)) if DIALS.exists() else {}` — **a missing
file is tolerated on read**; the raise is the WRITE,
`DIALS.write_text(...)`, into a `loop_state/` folder the scratch never had.
Step 6, the ledger: `redirect_loop_paths` (I06, `adaptive_apex/research/loop_sandbox.py`,
2026-10-03) moved every path under the data folder into the scratch and made
none of their folders; the last sound run (seed 20260930) predates it.

**The register row's diagnosis was wrong, and so was its owner.** Nothing is
missing from the creation track's file; the sandbox, which is the harness's
own (build-order ruling R-15: "fixed on the harness side; no loop file is
edited"), redirected into folders that did not exist. The row was blocked on
another track for a fault that was this track's.

## 2. Gap

**Missing:** a sandbox that mirrors the data folder's LAYOUT. **What runs
today:** every weekly planted run raises on its first loop write and judges
nothing; `HC.plants.harness` names it ERROR (addendum 567) and the readings
fall back to the 2026-09-30 seed, which ages a week every week.

## 3. Differential

(a) The loop needs a live file the scratch lacks (the row's reading); (b) the
scratch lacks the FOLDER, and any write under it fails; (c) something else
under the loop raises first and the dials error masks it. (a) refuted by the
reader's own `exists()` guard; (b) shown by the traceback's path and by the
write at `scripts/loop_background.py` line 895; (c) is tested by running the
fixed harness end to end (§9).

## 4. Pre-mortem

The fix failed in a month — why? (1) It copied live state into the scratch
and a planted verdict began to depend on the live estate's learned dials —
I06's leak, back by the other door, and a weekly control no longer
reproducible. (2) It fixed the one path the crash named and the next write
under another redirected folder raised. (3) It edited the loop to
accommodate the sandbox, re-opening R-15. Each is a break test (§8).

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 | shared state between runs (test-order dependence, resource leakage) is among the leading measured causes of results that depend on something other than the code under test — the reason I06 isolated the judge |
| A | Bell & Kaiser, *Unit Test Virtualization with VMVM*, ICSE 2014 | isolation must cover every piece of state the code under test touches, and can be done cheaply by redirecting it rather than rebuilding the world — the redirect's design, which needs the redirected locations to EXIST |
| A | Gambi, Bell & Zeller, *Practical Test Dependency Detection*, ICST 2018 | dependencies travel through files; a run that reads or writes a shared file is not independent of the run that wrote it |
| B | Winters, Manshreck & Wright, *Software Engineering at Google*, O'Reilly 2020 (practitioners describing their employer's practice) | hermetic tests: everything a test needs is provided by its own environment, nothing inherited from a shared one |
| A (contrary) | Meszaros, *xUnit Test Patterns*, Addison-Wesley 2007 (the Shared Fixture pattern) — with the experimental-design principle that a positive control must undergo the same procedure as the treated units | a fresh fixture can fail to exercise what a live system actually does: a planted control run on an EMPTY learned state may judge differently from the live loop. Applied: the dials are not a configuration the loop is given — the loop MEASURES each class's dial on that class's first instrument and counts it as a trial (R-CL-19); a hermetic scratch runs exactly that procedure on the planted series, so the control and the live loop share the procedure, not the live result |
| D | the stores: `data/plants/verdicts_20261004.jsonl` (192/192 RAISED) and `verdicts_20260930.jsonl` (the last sound run, before I06) | the before arm |
| D | the fixed harness on a fresh seed, 20261006 (§9) | the after arm |

## 6. Reconciliation

Code: the sandbox moves paths and makes no folders; the loop tolerates a
missing dials file and creates nothing either. Vault: I06 asked for every
path moved; R-15 that the fix stay on the harness side; the register row
blamed the loop. Research: isolation must be complete AND the isolated
environment must be self-sufficient. The vault's I06 was right and
incomplete; the register row was a misdiagnosis; the reconciled fix is the
sandbox making the folders it redirects into, copying nothing.

## 7. Classification

Inside the delegation interval: the harness's own sandbox; no loop file, no
money, no number in a decision path.

## 8. Break tests

1. **Copy the live dials instead?** Refused: the live file is a learned store
   (all fifteen classes 0.0 today); copying it makes a planted verdict depend
   on the live estate's day — I06's leak reopened and the weekly control no
   longer reproducible — and skips the R-CL-19 measurement the loop performs
   on a fresh estate. Pinned two-way: `tests/test_loop_sandbox.py`
   `test_no_live_file_is_copied_into_the_scratch`.
2. **Fix only the named file?** Refused: every redirected path's folder is
   made, so the next write under another redirected folder cannot raise the
   same way (`test_the_loops_first_write_into_a_redirected_folder_succeeds`
   also asserts the state and cache folders exist).
3. **Edit the loop to `mkdir` before writing?** Refused by R-15 and needless:
   the sandbox owns the scratch it creates.
4. **Does the fix cover all three consumers?** Yes — `plant_strategies`,
   `plant_buckets` and the weekly counterfactual all call the one function.
   The counterfactual's newest rows (2026-10-03 03:12) carry no
   FileNotFoundError; whether that run predated I06 is not established, and
   the fix removes the question.
5. **Does something else raise once the dials write succeeds?** The live run
   in §9 answers it.

**Checked before adopting:** no holdout touched (the planted holdout is
sealed by the harness itself); no hindsight label; N = 192 cells a run; no
uncounted trial (the scratch pool counts the estimator configs as the live
loop does); no cost change; settled rulings — R-15 kept, I06 served; no
duplicate module — the fix is in the one sandbox function.

## 9. Simulation — the planted harness itself, before and after

The planted harness IS the Monte Carlo: synthetic series of known truth
(NULL, DRIFT at three strengths, DECAY, TREND), judged by the real loop.
**Before** (seed 20261004, pre-fix): 192 of 192 cells RAISED. **After**
(seed 20261006, fixed, all three phases): **192 of 192 cells judged, 0 raised**. The
scratch measured its own dial (`session` 0.0 from the read-only forward dial;
no live dials file inherited). Test 5 answered: nothing else raised.

## 10. Result

`HC.plants.harness` GREEN — "every one of 192 cells was judged; none
raised" — and the weekly readings come from a fresh seed for the first time
since 2026-09-30. **They replicate on an unseen seed:** `regime_lag` a dead
door, PASSED on all 96 honest cells (CL-03); TREND 0/24 against the first
door's ceiling of 0.57 (I49's power half, I50); the leak lifts the level on
56 of 96 pairs with a pass-rate shift of +0 (CL-58). The I50 door rulings now
rest on two seeds, not one.

**Agreement:** the three legs agree. The literature (A) says an isolated
environment must cover every piece of state the code touches and be
self-sufficient, and — contrary — that a fresh fixture may not exercise what
the live system does; the record shows the redirect complete but not
self-sufficient (192/192 raised on a missing folder, the reader tolerant of a
missing file); the planted harness, the estate's own Monte Carlo, judges all
192 cells once the folders exist. **Where they disagree, the finding:** the
contrary source's worry does not bite here because the dial is a measurement
the loop performs, not a setting it inherits — and the register row had
blamed the loop for a fault in this track's own sandbox.
