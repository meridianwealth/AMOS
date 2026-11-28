# R-CL246-CL247 — F76, the breadth ruling's words (session A6, worktree wt-A6, 2026-11-13)

Cluster F76-BREADTH-RULING-WORDS, dispatched 2026-11-13 from batch B-1b (Hussain: "yes").
Both rows were RULED on 2026-10-30: CL-247 in ledger addendum 1005 (option A) and CL-246 in
ledger addendum 1006 (measure first, with both bars set by Hussain after he reads the table).
This note carries the drill's legs for both rows. The two rows share one owner and one ruled
sitting, but each has its own gap.

## Route (R4, read in order)

**CL-247.** The claim: the coverage map asks for a vocabulary act that addendum 1005 has
already taken. File `adaptive_apex/research/theme_coverage.py`, quote (`summary_lines`):
*"— a VOCABULARY ACT IS OWED: route(s) ... within today's permissions"*. The code says when
it raises the flag (`coverage`: `vocabulary_act_owed=(not in_vocab and bool(reach))`). No
step of the route records a ruling. **Step 6, the ledger, answered:** addendum 1005 says
*"the 'vocabulary act is owed' flag is retired by this act"*. The code and the ledger
disagree, so by R4 clause (a) the contradiction is the finding.

**CL-246.** The claim: the measurement addendum 1006 rules does not exist, so the leg cannot be
decided. File `adaptive_apex/research/breadth_admission.py`, quote (`SCREEN_LEG_FINDING`):
*"'passed on at least one cell' at 5% per cell admits a null family 65% of the time at 20 cells
and 95% at 60 (scripts/mc_f13_breadth.py I1, 4,000 reps)"*. That measurement draws INDEPENDENT
p-vectors at fixed k. It has no marking point, no estate scale and no SPA leg, and those are
the parts 1006's gaps 2-7 ask for. **Step 6, the ledger, answered:** addendum 1006 states the
scope. Steps 1-5 found no estate-scale measurement (`tools/capability_inventory.py` with
`--check` on "planted family", "sweep budget" and "spa power"; the newest `scripts/mc_*` by
mtime: none reads the screen leg).

Two findings came out of the route, with their file and quote, and the worlds run both
as built:
* The family fade **reduces no budget.** `adaptive_apex/research/family_convention.py`
  `choose_due`: *"A family reading a whole-family fade goes first, once a year"*. A fade queues
  a convention re-read and nothing else. A pause comes only from `rule_library.PAUSED`
  (`rule_programme.hunt_holds`: *"a dated pause (`rule_library.pause_reason`...)"*). An
  admitted fake therefore keeps its share of the hunt to the end of the horizon. This is
  stronger than 1006's gap 2 assumed ("fakes are partly self-limiting").
* **Every admitted rule enters KC4's pool on each instrument it runs on.**
  `adaptive_apex/research/cross_rule_door.py`: `CROSS_RULE_POLICY = POLICY_GATE`, and its
  docstring says the pool is *"every rule the plan admits there"*. So a fake costs SPA
  power, and the shipped `hansen_spa.spa_candidate_test` can measure that cost.

## Check what exists (S3)

`tools/capability_inventory.py` with `--check` on "family fade", "hansen_spa", "screen_core",
"planted family", "sweep budget", "spa power" and "arrival". The pieces that exist are reused,
never copied: the BHY control (`look_ledger.phase_end_control`, held equal to by gate I2), the
SPA door (`hansen_spa.spa_candidate_test`, run as shipped), and the admission register
(`config/family_admissions.yaml`). No estate-scale screen-leg measurement exists. Theme
coverage had no record of a ruled exclusion: `VocabularyDecision` is new, and nothing in
`adaptive_apex/` carries a ruling's premise as a readable predicate.

## Differential

**CL-247.** (1) The map lacks a place for a ruled exclusion, so it re-asks forever. (2) The
ruling ought to have changed the vocabulary, so the map would be right and the record wrong.
Addendum 1005 separates the two: *"R1's vocabulary is unchanged"*. So (2) is wrong, and (1)
is the gap. (3) Only the wording is wrong ("may print the corrected reason ... a wording change").
A wording-only fix would make the flag go quiet for good, including on the day the premise
fails. The ruling names a route back in (option C), and a wording fix cannot see it. So the
gap is (1), with the premise carried as a predicate.

**CL-246.** (1) The literal leg is too loose and should be swapped for a control. That is not
this session's to decide: 1006 sets both bars for Hussain. (2) A measurement at estate scale
is missing. 1006 rules (2). Building (1) would re-open a settled ruling, which is break-test
item six.

## Gap (R3)

**CL-247.** Missing: a record of a vocabulary exclusion ruled on a stated premise, and a
reading of that premise. Without it the map shows "a VOCABULARY ACT IS OWED" on the nine
accounting and size themes every run. That re-asks a ruling made on 2026-10-30, which R2
forbids.
What the mechanism does that the check does not require: it reads the premise from the
fundamentals files (`General.IsDelisted`) and raises the question again, naming addendum
1005, on the day a panel carrying delisted names arrives or the count cannot be read.

**CL-246.** Missing: the measurement 1006 rules. Without it the leg stays UNMEASURED and
admission rests on breadth alone (1006 says so openly). The ruling's owner has no table to
set his two bars from.
What the mechanism does that the check does not require: the gate reads every input from
the estate and names it, so a re-run on a later `--as-of` re-measures at the new scale. It
also carries the shipped control and the shipped SPA door as the things it measures, held by
invariants, rather than a re-implementation that could drift.

## Classification

**CL-247:** a wording change and a read of held data. No money, no venue, no universe change.
The vocabulary itself is unchanged, so the compliance boundary does not move. No new number
enters a decision path: the decision gates nothing, and the "owed" flag is a report.
**CL-246:** a measurement only. It writes `artifacts/cl246_screen_leg_2026-11-13/`.
`SCREEN_LEVEL` and `screen_leg` are unchanged, and twin
`test_twin_the_ruled_screen_leg_is_unchanged_by_the_measurement` holds that. The new numbers
are inputs the measurement states, never settings. **The bars stay Hussain's (1006).**

## Pre-mortem

Assume each fix has failed a month from now. Why?
* CL-247: someone fetches a delisted-name panel into `data/cache/fundamentals/` for another
  reason, and the nine themes start re-asking. That is correct: it is the route back in, and
  the flag names 1005. The other risk: a vendor drops the `IsDelisted` field. The count then
  reads UNREAD, and the flag comes back rather than going quiet. Both outcomes are safe.
* CL-246: Hussain sets a bar from a cell of the table that rests on an a priori input,
  such as the edge share. The table therefore prints each world's difficulty beside its
  figures, and the edge share is an axis, never a single point. A second risk is that the
  correlation proxy (daily-return correlation across instruments) understates the
  correlation between interval twins of one instrument. That is stated in §Limits.

## Research (graded, addendum 411)

| # | Source | Grade | What it says here |
|---|---|---|---|
| 1 | Benjamini & Yekutieli (2001), *Ann. Statist.* 29(4), Thm 1.3 | A | BH at q/c(m) controls FDR under arbitrary dependence: the shipped control the gate measures |
| 2 | Same paper, Thm 1.2 (**argues the other way**) | A | Plain BH already controls FDR under PRDS, and c(m) ≈ ln m + 0.58 costs power. With one positive factor (this gate's worlds) BH is valid, so the gate reports BH beside BHY |
| 3 | Armitage, McPherson & Rowe (1969), *JRSS A* 132 | A | Repeated significance tests on accumulating data inflate the type-I rate without bound as looks grow. This is why 1006 fixes the marking point first, and why `weekly` is measured |
| 4 | Hansen (2005), *JBES* 23(4), "A test for superior predictive ability" | A | SPA's recentring discards POOR models, not zero-mean ones. A fake rule is zero-mean, so it stays in the max and costs power (I4) |
| 5 | Andrews, Kitagawa & McCloskey (2024), *QJE* 139(1), "Inference on winners" | A | The selected winner's estimate is biased upward. The estate's passes are winners, so the gate runs a HALF-edge arm beside the as-passed one |
| 6 | Jensen, Kelly & Pedersen (2023), *J. Finance* 78(5), "Is there a replication crisis in finance?" (**argues the other way**) | A | Multiple-testing haircuts can be too conservative: under their Bayesian hierarchical reading most factors replicate. This cuts against a strict bar, and it is why the table reports MISSED real families beside fakes |
| 7 | Harvey & Liu (2015), *J. Portfolio Mgmt*, "Backtesting" | B | Practitioner-journal haircut method. The interest: Harvey advises an asset manager (Man Group) whose products use such research. Shapes nothing here beyond its citation of BHY |

Decided on A: the literal any-cell reading's fake rate rises with looks (3). A family-level
control (1) holds it under dependence. Its power cost against real families (2, 6), and the
SPA power cost of admitted fakes (4), are the trade the bars are set on. None of these
sources sets the bars, and 1006 gives them to Hussain.

## Reconciliation

* **Code** (what runs): `screen_leg` reads the literal any-cell pass as ruled. The fade
  starves nothing. Admitted rules are in every KC4 pool they touch. The map re-asked a
  settled vocabulary question.
* **Vault** (what was ruled): 533 R1/R2 (2026-10-03); 1005 keeps the nine out on a corrected
  premise; 1006 says measure first, with the bars to Hussain.
* **Research**: (3) says the ruled reading's error grows with the looks, and the estate takes
  about 260 looks a family a week, so the ruled reading cannot refuse a null at this scale.
  The disagreement is the ruled words against the literature. That is why 1006 exists, and
  it is the ruling owner's to resolve. Nothing is reconciled by changing the reading.
* CL-247's disagreement was code against vault. The cause is an **unbuilt intent**: the
  ruling retired the flag, and no mechanism carried a ruling.

## Own measurement (measured on this tree's live stores, as of 2026-11-13)

Every figure below is **derived from data**, with its store named, by
`scripts/mc_cl246_screen_leg.py` `estate_inputs`:
* arrival: 11 families admitted since R2 (2026-10-03) over 5.86 weeks = **1.878 a week**
  (`config/family_admissions.yaml`)
* looks: a hunted family takes a median **260 looks a week** (20 families with at least 50
  looks); its 28-day universe is a median **519 cells** (`data/loop_state/bg_progress.jsonl`)
* budget: **1,641 cells a day** (`bg_hunt_allocation.jsonl`, the newest plan, R-CL475-1)
* KC4 base pool: a median **5 families** run per instrument in a week (same progress store)
* cell correlation: median pairwise daily-log-return correlation over an even spread of the
  window's instruments, 500 newest days and pairs with at least 250 common days (`data/cache/*_daily.csv`)
* planted edge: **14 distinct timing passes** (`bg_passes.jsonl`, not buy_and_hold), z from 1.67 to 3.72
* CL-247's premise: **60** point-in-time fundamentals files, **all `IsDelisted: False`**
  (`data/cache/fundamentals/`, read by `theme_coverage.accounting_delisted`)

*Dated correction, 2026-11-13, same session, before any commit:* the looks and universe
figures above (260 and 519) were read on a window that included the day being written, so two
runs read different stores. The gate now reads WHOLE days before `--as-of`. The figures it
ran on are **198 looks a week, a 460-cell universe, 22 families hunted, cell correlation
0.1012** over 7,140 pairs, base pool 5, instrument share 0.7589. Arrival, budget and edge are
unchanged. The table below is on these figures.

## Simulation (drill step 13)

`scripts/mc_cl246_screen_leg.py`, pre-registered at
`artifacts/cl246_screen_leg_2026-11-13/preregistration.md` (written by the script before its
first run and refused if it differs). GREEN on fixed seeds 20261113 and 20261114 and fresh
seed 7: I1 marginal null rate 0.0501 / 0.0505 / 0.0502. I2 agrees with `phase_end_control` on
300 of 300. I3: correlated 0.5675 against independent 0.6415. I4 paired: 29 / 27 / 29 lost,
0 gained. I5 size 0.033 / 0.007 / 0.000. **Plants, each RED on exactly its own invariant at
seed 20261113:** `--plant-variance` I1 (marginal 0.0345); `--plant-bh-for-bhy` I2 (297 of
300); `--plant-independent` I3 (0.6387 against 0.6415); `--plant-pool-ignored` I4 (0 lost).
The first draft's two plants were defective, and running them is how that was found. A
two-sided p is also uniform, so it could not break I1. Pool workers on Windows do not inherit
a module global, so the pool plant never took effect. Both were replaced before any result
was kept.

### The table (seed 20261113; seed 20261114 within materiality on every row read here)

"fakes/q" is the fakes admitted a quarter if every arrival were null; multiply by the null
share, which nobody knows. "displaced" is the hunt cells an admitted fake holds over the rest
of the quarter, per null arrival. "missed" is the share of real families never admitted, at
edge share f, as-passed (ap) or half (h). "SPA" is the shipped KC4 candidate test's power on
a real candidate at the fakes one instrument's pool is expected to carry, at null share one half.

| reading, marking | fake rate | fakes/q | displaced | missed f.10 ap | missed f.10 h | missed f.25 h | SPA ap | SPA h |
|---|---|---|---|---|---|---|---|---|
| **literal@0.05 (RULED), weekly** | **1.000** | 24.41 | 6,250 | 0.000 | 0.000 | 0.000 | **0.378** | **0.095** |
| literal@0.05, single@4 | 1.000 | 24.41 | 4,699 | 0.000 | 0.000 | 0.000 | 0.378 | 0.095 |
| literal@0.0001, weekly | 0.060 | 1.47 | 300 | 0.000 | 0.583 | 0.348 | 0.504 | 0.183 |
| bh@0.05, weekly | 0.070 | 1.71 | 426 | 0.000 | 0.525 | 0.252 | 0.501 | 0.182 |
| bhy@0.2, weekly | 0.052 | 1.26 | 317 | 0.000 | 0.620 | 0.327 | 0.508 | 0.183 |
| bhy@0.05, weekly | 0.012 | 0.28 | 70 | 0.013 | 0.802 | 0.630 | 0.522 | 0.186 |
| bhy@0.05, single@4 | 0.003 | 0.08 | 16 | 0.028 | 0.863 | 0.730 | 0.525 | 0.186 |
| no fakes in the pool | — | — | — | — | — | — | 0.527 | 0.187 |

All 36 settings (literal at four levels, BHY and BH at four, under three marking schemes),
the edge share at 0.05, and both rule correlations are in `result_seed*.json`.

**What it shows, at materiality.** (1) The ruled reading refuses nothing at this scale.
Every null family passes in its first week, so the leg is not load-bearing; the F13 finding
now holds on the estate's own scale. (2) What the ruled reading costs: about 4,700-6,250
hunt cells a quarter per fake, and KC4 power on a real candidate falls from 0.527 to 0.378
(as-passed edge) and from 0.187 to 0.095 (half edge). (3) Every strict reading that holds
fakes near 1% misses most real families whose edge is half the as-passed size (0.80-0.86 at
f 0.10). The bars trade that loss against fakes, and that trade is Hussain's. (4) Weekly
reading inflates the fake rate over a single read (BHY@0.05: 0.003 to 0.012, at the edge of
materiality on seed 20261113, 0.005 to 0.007 on 20261114). So the marking point is part of
whatever bar he sets.

## Break-test before adopting (step 14)

Nothing is adopted, but the measurement itself is tested on the seven items.
* **Reused holdout:** none is read. The worlds are planted, and the edge sizes come from
  passes already judged.
* **Hindsight labels:** the passes' z values are winners, and the half arm brackets that
  (source 5). Which arm is nearer the truth is unknown, and the table carries both.
* **Small N per cell:** 600 families a world; SPA at 150 replications a point (se ≈ 0.04).
  The pre-registration's materiality says what is read.
* **Uncounted trials:** the gate counts every look a family takes in the horizon, re-asks
  included, which is the point of it.
* **Cost differences:** none enter. The screen is cost-free, and costs gate later doors.
* **A settled ruling it re-opens:** none. 533 R2's words stand, and the bars stay with
  Hussain (1006). The twin pins that `screen_leg` is unchanged.
* **An existing module it duplicates:** `scripts/mc_f13_breadth.py` I1 measures the
  independent fixed-k case. This gate adds what 1006 asked for and calls the shipped BHY
  and SPA, not copies of them.

## Agreement (step 15)

**Agreement:** code, vault and research agree that the ruled any-look reading cannot refuse a
null family at the estate's look count. Its measured fake rate is 1.000 at about 198 looks a
week, against the 1 − 0.95^k the research predicts. They disagree on what to put in its place.
The literature splits on strictness (sources 1-2 against 6), and the measurement shows the
split is real here: no reading holds fakes near 1% and also catches a half-edge family. That
disagreement is the ruling owner's by 1006, and it is carried to him, not resolved here.

## Limits (carried as LEFTOVERS)

* The cell correlation is a proxy: cross-instrument daily-return correlation (0.101). It
  does not carry the higher correlation between two intervals of one instrument. A rule's
  z across its cells is unmeasured, because the live screen records no p-value (register
  row L09).
* The per-look p is the normal stand-in for `screen_core.calibrated_p`'s null.
* The budget is shared EQUALLY across the 22 families hunted, which is a stated reading:
  the allocator splits by arm, not by family.
* The real share of arriving families is unknown, so the table is per arrival.
* The KC4 pool leaves out the candidate's own grid, which raises both arms' power alike;
  the reported quantity is the move.

## CL-246, second leg: one setting by expected loss (Hussain's direction, relayed 2026-11-13)

*Dated addition, 2026-11-13, same session.* Hussain will not choose between two figures. The direction:
derive one setting whose residual risk the later stages are measured to mitigate.
`scripts/mc_cl246_loss.py`, pre-registered at `artifacts/cl246_screen_leg_2026-11-13/loss_preregistration.md`
before any loss value was computed. The admission table had been read, and the prereg says so.

**Route first (R4).** The direction rests on four later stages. Reading them found that two do not
mitigate as assumed:
* the T2 gate tests no returns (`adaptive_apex/testing/promotion_judge.py`: *"No returns anywhere (T-R11)."*);
* G6-2 is not on the money path (`adaptive_apex/testing/scheduler.allocate` has one caller,
  `adaptive_apex/health/stage_plants.py`, and R-CL666:381 says *"allocate still has no production caller"*).
So the loss runs in two arms. A is the pipeline as built: the judge, then T1's stop-out (catches 0.398
of losing dead edges in five years and retires 3.4-4.4% of real ones, R-CL199:87), then a T2 gate with no
returns test. B is A followed by G6-2 (false confirm 0.0245 and power 0.40, R-CL666 §6 and lines 406-408).
Every rate and weight, with its basis, is in the script's docstring.

**Result (fixed seeds 20261113 and 20261114, 99 settings: 7 literal levels, 11 BHY, 11 BH, 3 marking schemes).**
The pre-registered rule picks **BH at q 0.15, read weekly, in BOTH arms**. Flat band, within 10% of the
least loss:
* A: BH weekly at q 0.075 to 0.20;
* B: BH weekly at q 0.10 to 0.30.

The arg-mins at the 12 weight pairs:
* A: BH weekly at 0.075, 0.10 and 0.15, and BHY weekly at 0.30, the stricter ones at w = 4 (drawdown-averse);
* B: BH weekly at 0.15 at all 12.

Fresh seed 7, reported and not used to choose: A picks BH 0.075 weekly and B picks BH 0.30 weekly. Both
sit inside their fixed-seed flat band. Gate GREEN (I1-I3). Plant `--plant-no-downstream` turns I2 RED
(A = B = 0.434), and `--plant-loose-first` turns I1 RED.

At the chosen setting (both seeds):
* null families admitted: 0.167-0.190;
* fake confirmations reaching money per null arrival: **0.045 (A), 0.0011 (B)**;
* hunt cells a fake holds: about 1,080 per null arrival (2.08 weeks after admission x 522 cells a week,
  the day's 1,641 over 22 families);
* real families missed at the HALF edge: 0.39-0.43 (f 0.05), 0.28-0.32 (f 0.10), 0.09-0.10 (f 0.25);
* real families missed at the as-passed edge: 0.000-0.005.

Against the ruled reading (literal@0.05, weekly): F is 0.261 (A) and 0.0064 (B), and the loss is 0.566
(A) and 0.153 (B) against 0.280 and 0.099. Against strict BHY@0.05 weekly: loss 0.530 (A) and 0.212 (B),
because it starves real families.

At the arrival rate (1.878 a week, about 24 a quarter, 0.75 of them null by the central weight) that is
about **0.8 fake confirmations a quarter reaching money as built (A)**, against 4.7 under the ruled
reading. With G6-2 on the T2 path (B) it is **about 0.02 a quarter**, one in about twelve years.

**Break-test (the seven items).**
* **Reused holdout:** none is read.
* **Hindsight labels:** the edge comes from winners, so the half edge is primary and the as-passed edge
  is reported.
* **Small N:** 600 families a world, two seeds plus a fresh one, and the answer is a band, not a point.
* **Uncounted trials:** every look counts. P0 is an UPPER bound (it counts every live pass as a fake),
  so F is overstated.
* **Cost differences:** w = 1 rests on two measured magnitudes (the judge's cost ceiling of about 0.33
  SR/yr against a half-edge slot's 0.28-0.45). At w = 4, arm A moves to BH 0.075 to 0.10. That is the
  sensitivity Hussain should see.
* **A settled ruling it re-opens:** the recommended control is BH, not BHY. CL-77's BHY ruling governs
  the PHASE-END control over every look, a different use from the admission leg, and 1006 left the
  admission leg to him. But BH's validity needs positively dependent statistics (BY 2001 Thm 1.2). Within
  one family the looks are one rule on instruments correlated 0.10, which is plausible but not
  established. `look_ledger`'s docstring finds PRDS broken ACROSS families (trend against stretch), not
  within one. The nearest BHY setting in the flat band of arm A is BHY@0.30 weekly. The cost of staying
  BHY is a loss 20% (A) and 30% (B) above the band's floor. This is stated, not hidden.
* **An existing module it duplicates:** it reuses the screen-leg gate's worlds and the shipped
  `look_ledger` (BH is already computed there as `bh_discoveries`).

**Agreement:** code, ledger and measurement agree that a family-level control read weekly beats the
ruled any-look reading on the loss in both arms. They disagree on whether the residual is mitigated.
As built (A), the residual of about 0.8 fake confirmations a quarter is met only by T1's stop-out of
LOSING strategies, and a break-even fake is never stopped. It is mitigated (B) only once G6-2 sits on
the T2 path.

**The recommendation rests on arm B.** The precondition is a separate row: wire G6-2's single look into
the T2 promotion gate.

*Dated correction, 2026-11-13, same session:* ~~The recommendation rests on arm B. The precondition is a separate row: wire G6-2's single look into the T2 promotion gate.~~ Withdrawn on A3's finding (F181 / CL-716), checked against §43 lines 46-47: G6-2 gates SCALE (G6), and first money is G5's. The setting stands, since the loss picks it in both arms. Arm B's figures are the rate of reaching scaled capital. Arm A's reach money only at the T2 pilot envelope (GBP 25 per strategy, a GBP 1,000 ceiling, `data/tester/t2_envelope_v1.json`). The precondition is CL-716's "held at the micro bound until G6-2", not a T2 leg. Ledger: the dated note under addendum 1209.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Benjamini & Yekutieli (2001), *Ann. Statist.* 29(4), Thm 1.3 (line 112) |
| A | Same paper, Thm 1.2 (**argues the other way**) (line 113) |
| A | Armitage, McPherson & Rowe (1969), *JRSS A* 132 (line 114) |
| A | Hansen (2005), *JBES* 23(4), "A test for superior predictive ability" (line 115) |
| A | Andrews, Kitagawa & McCloskey (2024), *QJE* 139(1), "Inference on winners" (line 116) |
| A | Jensen, Kelly & Pedersen (2023), *J. Finance* 78(5), "Is there a replication crisis in finance?" (**argues the other way**) (line 117) |
| B | Harvey & Liu (2015), *J. Portfolio Mgmt*, "Backtesting" (line 118) |
