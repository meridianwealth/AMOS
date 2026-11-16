# R-CL551-612: the loop no-op gate's world, re-isolated (CL-551 built; CL-612 narrowed to one finding)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-16. Both rows: eng, no ruling. CL-612's cell: "the
same repair as CL-551: isolate the aux producers inside the world, and exclude the loop's minted run fields".*

## Route

The claim: `scripts/mc_loop_stage_noop.py` reads RED on I2, I3 and I5 with HEAD and the working tree identical.
R4 step 5 (the gate's own output, kept whole) answered, and each RED line named its cause. Re-run on this tree, the
gate had rotted further since the row was measured on 2026-11-04: four separate leaks, each a newer loop change the
harness did not follow.

## Differential

(a) The loop's behaviour differs between two identical sources: refuted. Once the leaks below are closed, 246 calls
and 36 ledgers are identical, and I1 to I5 hold.
(b) The harness lets each version reach outside its world, or renders process-specific values: supported, four
times, each measured:
1. The sweep-start producers `aux_feeds.refresh_due` and `kraken_reference.refresh_due` (F14, CL-10, CL-214, CL-552)
   reach the vendor and the estate. They are now pinned as RECORDED calls, identical in both arms.
2. `RESERVATIONS` (the holdout ledger, a module path constant added after the harness's hand list) wrote to
   `<world>/../data`. Now EVERY upper-case module `Path` under the module's REPO is re-pointed into the world.
   The hand list stays, and the general rule covers the next constant.
3. `pit_replay`'s `TemporaryDirectory` was made in the system temp. `tempfile` now points inside the world, with a
   name sequence seeded identically for both arms.
4. Logged calls now carry the world root (a store-absent message names its path), and `_repr` rendered a function
   argument with its memory address and harness module name. Calls now take the outputs' root-only normalisation,
   and callables are named by qualified name. Nothing else is normalised.

The I2 report now shows the region around the first differing character. The difference in (4) sat 1,304,926
characters into a call, past the 220 the report printed.

## Gap

The harness had no general rule for keeping a version inside its world. Each new module constant, temp folder or
sweep-start stage leaked until someone noticed. The gate that proves a loop refactor changed nothing read RED on
no change, so the next extraction had no proof behind it.

## Classification

Eng, no ruling. No invariant, threshold or plant changes. Every change is harness isolation, applied identically to
both arms.

## Pre-mortem

1. A future leak of a kind none of these rules covers, for example a lower-case module path or a subprocess. I5
   (HERMETIC) still names any write outside the world, and that is how all four were found.
2. Pinning the producers hides a refactor that changes their arguments. The calls are recorded with their day
   argument. Only the orchestration clock is not recorded.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov (2014), FSE | Test-order and shared-resource dependence (temp files, globals) are leading flaky-test causes | Leaks 2 and 3 |
| B | Feathers (2004), *Working Effectively with Legacy Code* (author sells consulting and training) | Characterisation tests pin behaviour only when their seams are complete | The harness's seams were incomplete |
| A (the other way) | Kim et al. (2021), FSE | Every exclusion from a comparison is a place a real difference can hide | Each normalisation is scoped to scaffolding only, and stated |

## Reconciliation

The code (four leaks), the register (one leak named on 11-04) and the research agree on the repair form. The
register was stale on the size: three more leaks had arrived since.

## Measured

Measured on this tree. Before: RED on I2, I3 and I5 (aux producers, `<world>/../data`, `pit_replay_*`, root in calls,
function addresses). After: **GREEN, the extraction is a no-op on 246 recorded calls and 36 ledgers**, with I5
HOLDS. The plants (`--all-plants`) were re-run after the change. Their result is in "Simulation" below.

## CL-612 (`scripts/mc_f06_trial_slots.py`, which reuses this `drive`)

With the harness fixed, the E twin's diff read exactly the two keys. HEAD writes `cluster_id` and
`clustering_method` too now that F06 has landed, and the judged-rows branch stripped them from the AFTER side only.
Both sides are now stripped, as the pool branch already does, and E's unintended differences are none. **One check
stays RED, and it is a finding, not a harness defect:** `judged_consistent` requires every judged row to carry
F06's keys, and the loop now also writes a hold-route judged row (`HOLD-FLAT3-USD.CC-1d`, effective_trials 14) with
neither key. `adaptive_apex/research/hold_route.py` never mentions clustering. R4 clause (a): two owners disagree
on whether F06's rule covers hold judgements. That is a scope question for F06's owner, and CL-612 stays OPEN
on it.

## Simulation

`scripts/mc_loop_stage_noop.py` is GREEN on the fixed seed. The plants' run is recorded in the ledger addendum
that closes this part. `scripts/mc_f06_trial_slots.py`: 15 of 16 checks ok, with the remaining one above.

**Agreement:** the gate's own output, the register and the research agree that the RED was harness leakage. They
disagree on the count (one leak named, four found). On mc_f06, the measurement disagrees with the row's premise
that the shared harness was the whole cause: one real scope question remains.

## CL-612 option (b), built (2026-11-16, after the ruling)

RULED by Hussain, "yes", option (b) now and option (a) as the follow-up CL-738 (ledger note e0f96f52 under addendum
1256). `judged_verdict` reads F06's `cluster_id` and `clustering_method` on the held-out creation search's judged
rows only. Hold-route rows (batch ids starting `judgement_record.HOLD_PREFIX`) are excluded BY NAME, listed and
counted in the gate's line. Any other judged row without the keys stays RED and is named
(`tests/test_cl612_f06_hold_rows.py`: a plant row reads RED and named; the twin reads GREEN with the hold row listed;
hold rows alone are not a pass).

Measured after the build, seeds 7 and 11: "2 judged row(s) consistent True; 2 hold-route judged row(s) NOT checked
for F06's cluster keys, by ruling CL-612, until CL-738 gives them the keys". **The same E check still reads RED on a
second instance of the same scope question, which the ruling did not cover:** `regime_label`, F06's other slot, is
blank on 18 of 70 registered trials, and all 18 are hold-route (16 `HOLD-SCREEN-`, 2 `HOLD-FLAT3-USD.CC-1d`,
route hold-premium). They are not excluded here, because the ruling names the judged rows' cluster keys only (S10).
The question goes to amos-assistant. CL-612 stays OPEN, and mc_f06 stays carried under it.

## CL-612 follow-on, option (a), built: CL-612 FIXED (2026-11-16)

RULED by Hussain, "yes" (via amos-assistant, ledger note under the newest addendum). `label_verdict` excludes hold-route
registrations from F06's regime-label count by name, and lists and counts them the same way as the cluster keys. A
non-hold registration without a label stays RED. Measured: `scripts/mc_f06_trial_slots.py` reads **GREEN: 16 checks,
8 plant checks ran, seeds [7, 11]**. Labels are on 52 of 52 non-hold registrations, and 18 hold-route registrations
are listed as not checked until CL-738. `tests/test_cl612_f06_hold_rows.py`: 3 collected before, 5 collected after,
5 passed. CL-738 gives hold rows both slots and removes both exclusions.
