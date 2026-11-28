# R-CL511 — the first CONDITION_FAULTS key, and the F86 gates' live predictions

Session A6, worktree wt-A6, 2026-11-19. Cluster F74-STANDING-REDS-UNOWNED, row CL-511. Also covers
CL-868, which was logged while doing this work. Research carried, not redone: research/R-F86-work-order-retirement.md,
research/R-F86-build-order-retirement.md.

## Route (R4)

**The claim.** CL-511's row says the two gates are red *"because their pre-registered LIVE predictions
assume declared condition keys and ... `CONDITION_FAULTS` is EMPTY"*.

1. **Our own cached data.** The two committed first-run records were read:
   - `artifacts/mc_f86_order_retirement/run_2026-10-16.json`: verdict GREEN, predictions `{'all_unkeyed': True, 'cl293_in_15_19': True}`, `cl293_would_close` 17.
   - `run_build_2026-10-19.json`: GREEN, predictions `{'cl293_in_15_19': True, 'cl296_in_0_2': True, 'no_false_done_without_keys': True}`, with `register_source` *"no keys declared (CONDITION_FAULTS is empty)"*.

   So the empty map was the state the predictions were written for, and they held on it.
2. **The gates' own docstrings and pre-registrations.**
   - preregistration.md: *"The CL-293 close is between 15 and 19 (17 measured today, allowing for one nightly's movement)."*
   - preregistration_build.md: *"Prediction on the live stores (2026-10-19): 17 orders close"*.

   Both predictions are DATED.

**This step answered the claim.** The red is `cl293_in_15_19`, a count on the live stores. CL-293's own change closed those 17 orders, so the count reads 0 from then on. The empty map is not the cause: with no key, `all_unkeyed` and `no_false_done_without_keys` hold. This matches R4 clause (c): the row's declared state ("empty, sparse is not empty") explains the absence of retirements, not the value of the prediction.

A second cause was found on the way. The gates hash the pre-registration over the bytes of the checkout. A CRLF checkout (core.autocrlf, every worktree here) hashes 9d747094 and d7fe509b, where the records hold 9b33a7f9 and 6861ff80. Read as LF, the hashes are equal. This is the CL-508 trap in mc_cl199.

## Differential

- **G1. No key exists, so retirement has done nothing.** True, and it is the row's mechanism gap. But it does not move the red, because the predictions were written for an empty map.
- **G2. Dated live predictions are being scored on today's stores.** Separated from G1 by the records: GREEN on their own day, under the same pre-registration (equal once read as LF). This explains the red.
- **G3. The retirement mechanism itself regressed.** Ruled out: every plant and every mutant reads as pre-registered at HEAD (the row's own measurement, and re-run at the build).

## Gap (R3)

**Missing:**
- (i) Any declared key. The F86 route is built but has no input, so no order can ever retire with proof.
- (ii) A live prediction that stays true of the mechanism after its registration day.

**Today:** the gates read RED forever on a spent count, and every order follows I54's quiet close.

**What the build does that the check does not require:** it declares the first key. That gives the retirement route a real input, and it makes CL-106's eventual DONE answerable to its own detector.

## Classification

Engineering:
- No money, no venue order, no universe or compliance act.
- No NEW NUMBER in a decision path. The key is a join, not a figure. The gates' plants, mutants and worlds are unchanged.
- The re-pre-registration of the live predictions is granted by the row: *"whether the two gates' live predictions are then re-pre-registered against the declared set is the builder's, recorded in the gate"*.

## Pre-mortem

**"The key failed in a month":**
- (a) CL-106 is fixed and the receipt still fires on CL-868's false positives. The key reads FALSE DONE, which is the design working, and that is why CL-868 is in the key.
- (b) A future constant adds a new UNBACKED that neither row covers. The order reads FALSE DONE after both are DONE. That is right, and it names the new instance.
- (c) Someone keys a module-name candidate. Refused below, and the order gate's live prediction now pins it: every UNDECLARED order must read UNKEYED.

## Candidates read (measured)

`tools/order_keys.py --health <live>/data/health --json` was run on 2026-11-19 in wt-A6 at d1a92fb1:
- **Orders:** 263 in total. Tonight: FIRING 144, NO_RECEIPT 113, UNMEASURED 4, GREEN 2.
- **Name-match candidates:** CL-108 and CL-291 at 40 each are prose that names question classes, refused per R-F86.
- **Every candidate that is DONE sits on a FIRING order.** Keying any of them would read FALSE DONE at once: the fault was fixed and its detector still fires, because the match is a module NAME, not the fix. All were refused.
- **OPEN candidates:**
  - CL-824 and CL-106 on the closure_chain and governance_interval orphan orders. These are module-name matches: fixing them adds no requirement trace, so they were refused.
  - CL-106 and CL-92 on `F-MECH-ARCHITECTURE-HC.arch.cited_values`. CL-106's own row says *"measured 2026-10-05 by `HC.arch.cited_values`"*: it IS that detector's finding. CL-92 is the lens's design gap, folded onto I51, and its fix does not quiet this receipt, so it was refused.

**cited_values at d1a92fb1:** `scan` gives 10 UNBACKED, and `scan_misnamed` gives 2. CL-106 covers 6 of the UNBACKED and R-EST-9. mc_cl199 SIZE_MAX (*"criterion S: R-CL-16's ruled 95% confidence"*) is a third instance of CL-106's own class. The other four, plus the forward_judge title, are false positives. That is CL-868, logged through the door. **The key is `HC.arch.cited_values -> (CL-106, CL-868)`.**

## Graded sources (carried from research/R-F86-build-order-retirement.md's table; cited, not re-read this session)

| Grade | Source | What it says here |
|---|---|---|
| A | Reiter (1978), "On closed world data bases" | a join on DECLARED facts; what is not declared is not inferred — supports declared, exact keys |
| A | Bird et al. (2009), "Fair and Balanced? Bias in Bug-Fix Datasets", ESEC/FSE | **argues the other way**: linked fix data is sparse and biased toward what was linked, so one key says little about coverage |

## Reconciliation

- **Code** (what runs): the map is empty, and the gates score dated counts.
- **Vault** (what was ruled): the row grants the re-pre-registration, and R-F86-1 rules keys declared, never inferred.
- **Research:** Reiter supports exact keys. Bird warns that one key is not coverage. So this note claims one honest key, not a coverage figure.
- **The disagreement, and why:** the row's cause is an assumption the records overturn (G2, not G1).

## Simulation leg

No figure, threshold or policy moves. The gates' own simulations, `scripts/mc_f86_order_retirement.py` and `scripts/mc_f86_build_retirement.py` (plants, mutants, worlds over the fixed seeds), are unchanged and are re-run at the build. Plants: `tests/test_cl511_f86_live_predictions.py`, where 5 of 6 are RED on the base gate bytes, and the key test is RED on the base's empty map.

**Agreement:**
- **Where they agree:** the records, the pre-registrations and the code agree that the red is a spent dated count, not the empty map.
- **Where they disagree:** the row against the records. The research (Bird) limits what one key may be claimed to show.
