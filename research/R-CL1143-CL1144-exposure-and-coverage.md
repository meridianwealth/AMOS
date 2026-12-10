# R-CL1143-CL1144 — one exposure held twice, and a rho-bar from 15 pairs of 1,176

Session A10, worktree wt-A10, F13-BREADTH-AND-THEME (rows CL-1143 and CL-1144, joined to F13 and
handed by amos-assistant on 2026-12-10). Both rows are `eng`, ruling `no`. Measured at 4590d84f on the
live stores (`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/tester/`), 2026-12-10 ~21:00Z.
Script and log: `research/R-CL1143-CL1144-gate/step1_measure.py`, `step1_measure.log`.

## 1. Route (R4)

**CL-1143, the defect claim with its file and quote.** `scripts/loop_tester.py`, `intake_sweep`:
*"key = (strategy.family, strategy.instrument)"* / *"if key in keys:"*, and the docstring: *"Near-duplicates
(same family+instrument already admitted) are ADMITTED but SURFACED in the progress log"*.

- Step 1 (our data): `data/tester/loop_progress.jsonl`, 2,502 rows carry `duplicates_surfaced`, 0 entries in all
  of them (the row read 2,471 on 2026-12-09). The registry holds 49 strategies on 46 instruments; 3 instruments
  carry two families.
- Step 2 (the failing thing's own docstring): it rules that near-duplicates are admitted and only SURFACED.
  Admission is not in question.
- Step 3 (provenance and scope): `adaptive_apex/testing/intake.py` `_spec_key`: *"What makes two passes the SAME
  strategy (addendum 141): the recipe and the thing it trades"*, `(family, universe or instrument)`, and
  `ledger_status_and_row` returns `"parked"` for a later row on a key already seen. **The sweep's key is the key
  verify already parks on, so the surfacing is unreachable for a pass-ledger row.** That explains the zero, and
  it is a second defect beside the row's: the check was narrow AND dead.
- Step 4 (consumers): `duplicates_surfaced` is read only as a COUNT by `reporting/crew_activity.py:237` and
  `reporting/crew_projection.py:291`. Nothing decides on it.
- Step 5 (the store of what happened): `t1_state.jsonl` paper equity. HOLD-DPLM.LSE-1d (buy_and_hold) and
  S-BG-12567 (ma_crossover): r 0.9946 on 29 shared daily returns, 2026-11-02 to 2026-12-10.
- **Answered at step 3** (clause (a) does not apply; clause (b): the steps did not return an explanation of the
  value, they returned the mechanism of the zero). The claim SURVIVES.

**CL-1144, the defect claim with its file and quote.** `adaptive_apex/compliance/shortlist.py`
`mean_pairwise_correlation`: *"vals = [rho for _, _, rho in _aligned_pairs(series)]"* … *"return sum(vals) /
len(vals)"*; its refusal fires only *"if not vals"*. `adaptive_apex/runtime/universe_state.py` `assess`:
*"eff = effective_count(len(measurable), rho)"*.

- Step 1: on today's stores, 49 strategies with a paper series (26 to 75 returns), 1,176 pairs, **15** clear
  `MIN_OVERLAP` 60 (the row read 3 on 2026-12-09; the book aged), all among the **6 oldest** members.
  `mean_pairwise_correlation` 0.2342; `assess(members=49)` returns effective breadth **4.003** over nominal 49,
  `unmeasurable_reason` None.
- Step 2: the module's own refusal text: *"This is 'not measured', which must not be reported as a
  correlation."* It is applied to zero pairs only. `universe_state`'s docstring: *"Where rho-bar cannot be
  measured, effective breadth is None and the reason is stated — never 0.0, never the nominal count."*
- Step 3: `MIN_OVERLAP` *"chosen a priori"*; scope: a per-PAIR floor, it says nothing of a set.
- Step 4: consumers of `mean_pairwise_correlation`: `shortlist.evaluate` (§46 gate), `universe_state.assess`,
  `research/cross_asset_validation.py:200`, `research/deflated_sharpe.py:481` (*"It has no production caller
  today"*), `scripts/phase1_measurements.py:128`. `universe_state.py`: *"Not wired by default."*
- **Answered at step 2**: the module's own rule (not measured is not a correlation) is applied to the all-or-
  nothing case only. Contradiction between the rule and the code path (clause (a)): it IS the finding.

## 2. What exists (S3)

`tools/capability_inventory.py --check`: `pair_coverage`, `near_duplicate`, `return_correlation`: no module.
`duplicate` 83 modules, `correlation` 104, `breadth` 64, `effective_breadth` 2 (`research/detectability.py`,
`runtime/universe_state.py`). Read: `research/breadth_admission.py` (eigen clusters of BACKTEST streams for
admission, needs equal-length aligned streams), `research/family_collinearity.py` (CL-18's participation ratio),
`compliance/shortlist.clusters` (union-find at `CLUSTER_LINKAGE` on `_aligned_pairs`, so it inherits the
MIN_OVERLAP 60 floor and is silent on a 29-day paper pair), `testing/multi_slots.paper_exclusivity_check`
(T-R21 basket vs single-name exclusivity: a refusal, by label), `testing/g3_resolution.paper_daily_returns`
(the one reader of a paper equity path, reused). Nothing reads paper returns pairwise. Nothing reports the
pair count of a rho-bar.

## 3. Differential

**CL-1143.** (a) the key is too narrow (labels, not behaviour); (b) the key is unreachable (it duplicates the
park key). Separating evidence: (b) predicts zero fires even for an exact re-ask; the 2,502 empty rows and
`_spec_key` confirm (b). (a) is confirmed by the DPLM pair, which (b) alone would not produce. Both hold; a
fix of (b) alone (re-key on instrument) would surface DPLM and AMD and MXNZAR, but would still miss a copy on
another instrument (a hold and its proxy, ISUS vs ASML at r 0.918). (c) considered and rejected: the
duplicate should be REFUSED at intake. The docstring rules admission; a refusal is slot allocation, T-R15..18.

**CL-1144.** (a) the estimator reports a subset mean as the set's; (b) the callers multiply a figure over
members it was not measured on. Separating evidence: `cross_asset_validation` and `deflated_sharpe` carry
(a) without (b)'s nominal mismatch. The root is (a) plus no coverage carried. (c) considered: MIN_OVERLAP is
too high for paper (60 vs 26 to 75 days). Lowering it is a new number in a §46 decision path and would
not cure a partial set; rejected for this build.

## 4. Gap (R3)

**CL-1143:** missing, a reading of whether two admitted strategies are ONE exposure, from what they DO. Today:
a dead label check; two paper records of one bet are two pieces of forward evidence, silently.

**CL-1144:** missing, the pair coverage of a reported rho-bar, and a refusal when it is partial. Today: a mean
over 1.3% of the pairs is multiplied across 49 members and reported as measured.

## 5. Classification

Neither touches money, a venue order, compliance verdicts or the universe. `universe_state` is unwired.
`shortlist.evaluate` is a §46 compliance gate: **its verdict is NOT changed** by this build, only its measured
text gains the pair count. Whether partial coverage should FAIL §46's requirement is a compliance decision and
goes to the sitting (LEFTOVERS, RULING CL-1144). No new number: `CLUSTER_LINKAGE` (0.70) and `Z_95` are reused,
and the same-exposure reading is surfaced only, read by nothing that decides.

## 6. Pre-mortem

Assume it failed in a month. (i) The reading cried wolf: sector neighbours in one market move read as one
exposure, and the field was ignored. Guard: the lower bound, not the point; the simulation measures the false
rate under fat tails (Bishara & Hittner, section 7). (ii) `assess` now returns None for every real universe
with one young member, and a consumer that read breadth stops seeing it. Guard: the reason names the members;
`UniverseObserver` emits no breadth event on None (`EFFECTIVE_BREADTH_CHANGED` needs both sides measured), and
scenario re-score B2/C2/G4-4 is run before the stage. (iii) The hourly cycle slows (t1_state is 6.5 MB, read
again). Guard: timed as its own station (`timing["same_exposure"]`).

## 7. Research, graded

A research-leg agent read the sources; depth stated honestly. Only Fisher was read in full.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Fisher, *Statistical Methods for Research Workers*, ch. 6 s. 35 | FULL TEXT | *"The distribution of z is not strictly normal, but it tends to normality rapidly as the sample is increased"*; SE of z is 1/sqrt(n-3). He notes *"economic variates seldom themselves give normal distributions"* | the bound's form; its normality caveat |
| A | Bishara & Hittner 2017, Behav Res Methods 49:294-309 | ABSTRACT | *"Nonnormality often distorted the Fisher z' confidence interval-for example, leading to a 95 % confidence interval that had actual coverage as low as 68 %."* | ARGUES THE OTHER WAY for fat tails: measured in the simulation |
| A | Longin & Solnik 2001, JF 56(2) | ABSTRACT | *"Correlation increases in bear markets, but not in bull markets."* | ARGUES THE OTHER WAY: a high short-window r can be the regime, not a copy |
| A | Forbes & Rigobon 2002, JF 57(5) | ABSTRACT | *"correlation coefficients are conditional on market volatility."* | as above; a common-shock world is simulated |
| A | Shi, Lee, Fairchild & Maydeu-Olivares 2020, EPM 80(1) | ABSTRACT | *"When the data are missing at random (MAR), PD parameter estimates are shown to be severely biased"*; under MCAR PD is close to complete-data | CL-1144: missingness by age is not MCAR |
| A | Marsh 1998, SEM 5(1) | ABSTRACT | *"Parameter estimates were unbiased"* (MCAR only) | ARGUES THE OTHER WAY: pairwise use is fine under MCAR; our missingness is not MCAR |
| A | Peterson & Grier 2006, FAJ 62(4) | ABSTRACT | *"Series of returns to broad asset classes often possess histories of unequal length"* … *"serious problems that can generate suboptimal and misleading allocations"* | CL-1144 |
| A | Stambaugh 1997, JFE 45(3) | ABSTRACT | longer histories *"provide greater information about moments of returns"* | the honest alternative is joint modelling on the overlap, not a subset mean |

No source tests a 15-of-1,176 subset mean standing for the whole set (searched; none found). Decide on A:
pairwise-available estimates are biased when missingness is not MCAR; ours is by inception date.

## 8. Reconciliation — code, vault, research

Code: a per-pair floor and an all-or-nothing refusal; a label key that duplicates the park key. Vault: CL-1143
and CL-1144 as written (2026-12-09), the docstring's ruling that duplicates are admitted and surfaced, §46's
*"rho-bar reported"*. Research: subset means under age-driven missingness are biased (Shi, Peterson & Grier);
Fisher's bound is approximate under fat tails (Bishara & Hittner). **Disagreement and why:** the code's
refusal text agrees with the research (not measured is not a correlation) and the code path does not follow
its own text: an UNBUILT INTENT, not a stale document. The duplicate check: the vault's intent (surface) was
built, then shadowed by addendum 141's park: an intent built and made dead by a later build.

## 9. Measurement on our stores

`research/R-CL1143-CL1144-gate/step1_measure.log` (measured on this tree, stores named above): 15 of 1,176
pairs, 6 of 49 members, rho-bar 0.2342, effective 4.003 over 49 with no reason. 39 pairs with r >= 0.70 on
25-29 shared days; 6 with Fisher lower 95% bound above 0.70: BH-ISUS-001 / HOLD-ASML.AS-1d (r 0.918, lo
0.823), HOLD-CAT.US / HOLD-LRCX.US (0.862, 0.717), HOLD-CAT.US / HOLD-TT.US (0.869, 0.729), HOLD-DPLM.LSE /
S-BG-12567 (0.9946, 0.988), HOLD-LRCX.US / HOLD-TT.US (0.862, 0.717), HOLD-RSG.US / HOLD-WM.US (0.913,
0.815). `loop_progress.jsonl` 2,502 rows, 0 surfaced. The library reading at the build reproduces the 6
(`research/R-CL1143-CL1144-gate/live_same_exposure.log`).

**Simulation leg:** scripts/mc_cl1143_same_exposure.py (a gate with an R24 literal; CL-1143's rule). CL-1144 moves no
figure (a refusal on partial coverage, no new number); its leg is the planted run in
`tests/test_cl1143_cl1144_exposure_and_coverage.py`.

## 10. Simulation leg — pre-registration (committed WITH its gate `scripts/mc_cl1143_same_exposure.py`, before any run; the commit route admits a note's simulation leg only once its gate is in the tree)

**Question.** Does the surfacing rule (Fisher-z lower 95% bound of the paper-return r above CLUSTER_LINKAGE
0.70) surface a copy and stay quiet on correlated-but-distinct pairs at the paper book's window lengths, under
normal and fat-tailed returns and a common volatility shock?

**Worlds.** Pairs x = sqrt(rho) f + sqrt(1-rho) e1, y = sqrt(rho) f + sqrt(1-rho) e2, true correlation rho,
with f, e1, e2 drawn per tail model: N (normal), T3 (Student t, 3 df, scaled to unit variance), SHOCK (normal,
plus on 2 of the n days one common move of 6 sd added to f). n in {26, 29, 60}; rho in {0.0, 0.5, 0.6, 0.7,
0.95, 0.99}. D = 4,000 draws per cell. Contrast rule reported beside it: the point estimate r >= 0.70.

**RED plant P-COPY:** rho 0.99, T3, n 26 (a cross-family copy on the shortest window): the rule must surface
it in at least 95% of draws, else the run is VOID.
**GREEN twin T-SECTOR:** same path, same tail model and n, rho 0.6: surfaced in at most 5% of draws.

**Decision, ADOPT the rule iff on every seed:** (1) in every world with rho <= 0.70 and every tail model and
n, the surfacing rate is at most 0.10 (twice the nominal two-sided 5%, allowing Bishara & Hittner's
distortion); and (2) in every world with rho >= 0.95, at least 0.95. If (1) fails, the failing worlds are
named and the rule is NOT adopted as stated; the build is reported as surfacing with a known false rate, or
withdrawn. Seeds: 1143, 20261210, and one fresh seed passed as --seed (refused if equal to either).

## 11. Break-test (step 14)

- Reused holdout: none; the reading uses forward paper returns only and decides nothing.
- Hindsight labels: none; the pairs are not labelled, the rule reads returns as they stand each cycle.
- Small N per cell: the point of the lower bound. At n 27 a bound above 0.70 needs r >= ~0.853.
- Uncounted trials: one rule, one linkage, reused; no search over thresholds.
- Cost differences: none (paper returns are net of the same registry costs for both legs of a pair).
- A settled ruling it re-opens: addendum 141's park (untouched), the loop's admit-and-surface ruling (kept),
  §46's verdict (untouched; the coverage question is surfaced, not decided).
- An existing module it duplicates: `shortlist.clusters` (needs 60 shared days, silent on paper);
  `breadth_admission` (backtest streams); `paper_exclusivity_check` (a label refusal). The coefficient is
  `stats.alignment.pearson`, reused (its MIN_OVERLAP lives in `aligned_observations`, not in it).

## 12. Triangulation

**Agreement:** (written at the pre-registration, to be restated with the results) research and our own
measurement agree on CL-1144: a pairwise-available mean under age-driven missingness is a selected sample
(Shi 2020, Peterson & Grier 2006), and on our stores it is the 6 oldest of 49 members. On CL-1143 they
DISAGREE in part: Fisher's bound is exact only under normality and Bishara & Hittner put its coverage as low as
68% under fat tails, while the store reading surfaces 6 pairs, 4 of them sector neighbours. The simulation
decides whether the rule's false rate is honest at our window lengths.

## 13. Simulation results, run 1, against the pre-registration at bfbbbc3c

Gate `scripts/mc_cl1143_same_exposure.py` at bfbbbc3c, seeds 1143, 20261210 and fresh 2026121021, D 4,000 per
cell. Output: `artifacts/gate/mc_cl1143_same_exposure_run1_bfbbbc3c.json` (copy at
`research/R-CL1143-CL1144-gate/run_bfbbbc3c.json`).

**Verdict by the pre-registered rule: NOT ADOPTED.** Not void: P-COPY surfaced 0.9975 / 0.99925 / 0.99775;
T-SECTOR 0.0498 / 0.0500 / 0.0540 (the fresh seed's twin is 0.054, above 0.05). Identical failing worlds on all
three seeds:

| World (seed 1143) | Pearson-bound rule | point r >= 0.70 |
|---|---|---|
| N, n 26/29/60, rho 0.7 | 0.026 / 0.032 / 0.024 | 0.53 / 0.52 / 0.51 |
| T3, n 26/29/60, rho 0.7 | **0.114 / 0.118 / 0.148** | 0.50 / 0.49 / 0.48 |
| T3, n 26/29, rho 0.95 | **0.934 / 0.948** | 0.99 / 0.99 |
| SHOCK, n 26/29/60, rho 0.6 | **0.476 / 0.436 / 0.192** | 0.99 / 0.98 / 0.90 |
| SHOCK, n 26/29/60, rho 0.7 | **0.869 / 0.860 / 0.754** | 1.00 / 1.00 / 1.00 |

**What it means.** Under normal returns the rule is honest (2-3% at the boundary, as Fisher predicts). Bishara &
Hittner's distortion is real at our n under t3 (11-15% at the boundary). And Forbes & Rigobon's point decides it:
two days of one common move make Pearson read two 0.6 strategies as one exposure half the time. The paper book's
Nov-Dec window carries exactly such moves, which is why 4 of the 6 live pairs are sector neighbours. **The
Pearson rule is dropped** (method: drop the fix if it cannot be made honest). The point-estimate contrast is
far worse (98-100% in SHOCK), so re-keying on a point r would have been worse than the label check.

Counted trials: this is trial 1 of the surfacing rule. The successor (section 14) is trial 2, pre-registered
before it runs, on the SAME worlds and the SAME decision criteria; nothing about the check is changed.

## 14. Simulation leg, trial 2 — pre-registration (committed WITH its gate `scripts/mc_cl1143_same_exposure_rank.py`, before any run)

**Why a rank rule, from the sources already graded (not from peeking):** Bishara & Hittner 2017 (A, abstract):
of the intervals they tested, rank-based ones held coverage under non-normality where Fisher-on-Pearson fell to
68%; Forbes & Rigobon 2002 (A, abstract): Pearson is conditional on volatility, and a rank coefficient bounds the
weight of the two shock days. A copy keeps r_s near 1, so the rank rule should keep the plant.

**Rule (trial 2).** Spearman r_s on the shared dates (average ranks for ties), Fisher z with variance
1.06/(n-3) (Fieller, Hartley & Pearson 1957, Biometrika 44; cited as commonly cited, not read in this run),
two-sided 95% (`Z_95`); surfaced iff the lower bound exceeds `CLUSTER_LINKAGE` 0.70. Library functions
`exposure_overlap.spearman` and `rank_lower`, landed with this gate (`same_exposure_pairs` still runs trial 1's
rule until a verdict).

**Unchanged from section 10:** the worlds (N, T3, SHOCK; n 26, 29, 60; rho 0.0 to 0.99, the world parameter
being the Pearson rho of the latent construction), D 4,000, P-COPY (rho 0.99, T3, n 26, >= 95% else VOID),
T-SECTOR (rho 0.6, T3, n 26, <= 5%), and the decision: ADOPT iff on every seed the rate is <= 0.10 in every world
with rho <= 0.70 and >= 0.95 in every world with rho >= 0.95. Seeds 1143 and 20261210, plus one fresh seed that
must differ from both and from trial 1's 2026121021.

**Known limit, stated before the run:** paper returns carry many exact zeros (days out of the market); two
strategies flat on the same days share tie blocks that raise r_s. The worlds carry no zero days. Reported with
the live reading, not a criterion.

## 15. Simulation results, trial 2, against the pre-registration at 02f9ee9e

Gate `scripts/mc_cl1143_same_exposure_rank.py` at 02f9ee9e, seeds 1143, 20261210 and fresh 2026121022, D 4,000.
Output `artifacts/gate/mc_cl1143_same_exposure_rank_run1_02f9ee9e.json` (copy
`research/R-CL1143-CL1144-gate/run_rank_02f9ee9e.json`).

**Verdict by the pre-registered rule: NOT ADOPTED**, on one clause. Not void: P-COPY 0.997 / 0.9955 / 0.99575;
T-SECTOR 0.005 / 0.005 / 0.003. The low side holds in EVERY world on every seed (no `low_fail`): the highest
false rate is SHOCK n 26 rho 0.7, 0.075 (seed 1143), against trial 1's 0.869 there. The high side fails in the
same two cells on all three seeds: **T3, rho 0.95, n 26 and 29: 0.79 and 0.82** (n 60: 0.98). Trial 1 failed
the same two cells (0.93, 0.95).

**What it means.** At 26-29 shared days with t3 tails, no rule with an honest false rate catches 95% of
rho-0.95 copies: both trials miss there, and a rule that waits for more days would miss them entirely at n 26.
The criterion is likely infeasible at that n, which is a question about the CHECK, and R3 forbids changing the
check in the act of a build: it goes to §46.3's route as its own act, if at all. **So no behavioural reading is
wired.** Exact copies (rho 0.99) are caught by both rules at >= 99.5% on every window.

**Live reading of the trial-2 rule (reported, not wired):** 6 pairs
(`research/R-CL1143-CL1144-gate/live_rank_reading.log`): HOLD-DPLM.LSE-1d / S-BG-12567 (r_s 0.995, lower
0.989), HOLD-RSG.US / HOLD-WM.US (0.944, 0.876), BH-ISUS-001 / HOLD-ASML.AS (0.914, 0.811), HOLD-ADI.US /
HOLD-CAT.US (0.883, 0.752), BH-ISUS-001 / HOLD-DPLM.LSE (0.881, 0.744), HOLD-AZO.US / HOLD-ORLY.US (0.857, 0.701).

Counted trials: 2. No third is run in this build.

## 16. What is built, and what stays open

- **CL-1144, built (no figure moves):** `shortlist.pair_coverage` / `coverage_phrase`; `universe_state.assess`
  reports breadth only on complete pair coverage, else None with the coverage and the members short of it, and
  carries `pairs_measured` / `pairs_total`; `shortlist.evaluate`'s measured text carries the pair count, its
  VERDICT unchanged. On today's paper book: None, "15 of 1,176 pairs", 49 members named short.
- **CL-1143, built in part:** the dead (family, instrument) check is replaced by an INSTRUMENT overlap at intake,
  any family (no figure): AMD.US, DPLM.LSE and MXNZAR.FOREX's pairs are of this kind. **Open:** a behavioural
  reading across instruments (a hold and its proxy, ISUS / ASML at r_s 0.91). Two trials NOT ADOPTED; the seam
  is `adaptive_apex/testing/exposure_overlap.py` with both rules and their verdicts.
- **To the sitting (not decided here):** (i) whether a partial pair coverage should FAIL §46's
  effective-instrument requirement in `shortlist.evaluate` (a compliance verdict); (ii) whether CL-1143's
  check (>= 95% of rho-0.95 copies at n 26 under t3) should be repaired by §46.3's route, given both trials
  show it is likely infeasible at that n.

**Agreement (restated with the results):** CL-1144: research (Shi 2020, Peterson & Grier 2006), our measurement
(15 of 1,176 pairs, the 6 oldest of 49) and the planted run agree, and the build follows them. CL-1143: the legs
DISAGREE and the disagreement decided it: the store reading surfaces the DPLM copy plainly under either rule,
but the simulation shows Pearson cries wolf under a common shock (Forbes & Rigobon, confirmed) and the rank rule,
honest on the low side (Bishara & Hittner, confirmed), lacks power for a 0.95 copy at our window lengths. The
simulation outranks the single store reading, so no behavioural rule is adopted.
