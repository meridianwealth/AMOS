# R-F12 — Building the ensemble station as ruled (CL-326, CL-45, CL-51)

*Session adaptive-apex-oneclick-prod-2f, 2026-10-20. Build handed by Hussain
through amos-assistant (assignments ledger F12-ENSEMBLE-STATION; prod-c5
released it after the research in `research/R-F12-ensemble-rule.md`, addendum
803). The rulings are addendum 814, verbatim "yes, recommendation taken": CL-326
— the station trades ONE averaged position and pays fees only on its changes,
c/2 times the change in the averaged position; R-F12-4 — the object is (A) the
ensemble; CL-51 — the merge reads correlation on the DEVELOPMENT span at 0.95,
and a merged member counts as the clusters its members occupy under the ruled
method (R-CL-23).*

## 0. Pre-registration — written and committed BEFORE any measurement

*§0 is not edited after its commit except by dated strike. Sections 1 onward
are written after the runs.*

### 0.1 What the rulings fix, and what they leave to the build

Fixed by ruling, not re-opened here: the station's object (the equal-weight
average of the family's pre-registered grid, every member, no selection — the
object the 803 table measured as A\*); its cost (c/2 · |Δp̄|); the merge line
0.95 read on the development span; the merged member's trial count (the
clusters its members occupy under `trial_clustering.cluster_trials`).

Left to the build, each named here BEFORE measuring, each a self-resolved
reading routed to Hussain through amos-assistant:

* **B1 — the merge's linkage.** Pairwise ρ ≥ 0.95 is the ruled test. A group of
  more than two needs a linkage. Pre-registered: COMPLETE linkage (every pair
  inside a merged group is at or above the line), agglomerative, ties broken by
  sorted key — the reading under which no merged member ever contains a pair
  the line would not merge. Reported beside it: the number of real cells where
  single linkage (803's union-find) would chain a pair below the line.
* **B2 — what the merge changes in the average.** Default, pre-registered: the
  ruled, MEASURED object — equal weight per MEMBER. The merge is then the
  station's record of which members are one bet and the unit the trial count is
  taken on. Challenger W: equal weight per merged member (BET), so a
  duplicated grid point does not carry double weight (Carver's 95% rule and
  his handcrafting groups, grade B). **Decision rule, fixed now:** on the 110
  real cells of the 803 run (22 `EFFECTS` families × CL-18's five instruments),
  at each instrument's registered cost, with the nested FIT / VALIDATE split
  inside the development span exactly as 803 §0.1 fixed it, `d` = paired mean
  over cells of (W's VALIDATE Sharpe − the member-weighted station's VALIDATE
  Sharpe). **W is adopted only if d ≥ +1 paired se.** Otherwise the ruled
  member weighting stands. The HOLDOUT is not read for this choice.
* **B3 — what each point-shaped door reads for an averaged rule** (gate 1 and
  the cost door were written for one parameter point and a 0/1 position):
  * *Returns-shaped doors* (MinTRL, SPA / KC4, the cross-rule door, the
    drawdown record, g2, g3, g4, the shadow selection-overfit block): the
    station's own net dated returns. Nothing to choose.
  * *Parameter plateau* (R-CL-15 door 2: "fail if score turns negative one step
    away"): the station's neighbours are the averages that leave out ONE merged
    member — the only "one step" an average over a registered set has, and one
    that evaluates no unregistered parameter point. The door fails if any such
    neighbour's development mean return is negative, using the door's own
    ≥ 60-bar rule; with fewer than two merged members it is CANNOT_EVALUATE
    with that reason.
  * *KC1–KC3*: the same ratified comparisons (`kc1_comparison`,
    `kc2_comparison`, `kc3_comparison`) over an EXPOSURE curve built in
    `kill_criteria` from the averaged position, its cost on each change,
    marked in the same multiplicative form the ledger uses; KC3's
    drawdown-avoidance episode is the largest stretch with zero exposure, held
    at full exposure.
  * *Cost speed limit*: turnover = Σ|Δp̄| / 2 round trips per development bar;
    the ceiling from the station's own gross development Sharpe.
  * *Regime lag*: the holding period is the member-weighted median of the
    members' holding episodes on the development window.
  * *Masters' timing test* (shadow): positions p̄.
* **B4 — which object GATES while the forward stage cannot trade an averaged
  position.** Measured before this note: `scripts/t0_parity_run.py` hands every
  strategy `rs.GRIDS[family][1]`, and `t0_parity._rule_signals` reduces the
  position to `int(bool(pos))`. Options: (a) the station gates as ruled and a
  pass carrying it is HELD at intake by name until the forward stage trades
  the averaged position; (b) the cited point keeps gating and the station is
  recorded beside it; (c) the station gates and the forward stage trades the
  cited point — refused here, because it judges one object and trades another.
  **Pre-registered recommendation: (a)**, the ruling's own object with the
  conservative consequence; the measurement below sizes its cost.

### 0.2 Invariants of the gate `scripts/mc_f12_station.py`

* **S0** a one-member station's net stream equals
  `run_specifications.single_returns` on every real cell's candidate, to 1e-12.
* **S1** gross, the station equals `average_streams` of the members' gross
  streams exactly (the identity 803 relied on).
* **S2** net, the station is never charged more than `average_streams` of the
  members' net streams on any bar (the triangle inequality, CL-326).
* **S3** the merge is read on the development span only: perturbing every
  holdout bar of every member leaves the merged groups unchanged.
* **S4** complete linkage: every pair inside every merged group is at or above
  the line, on every real cell.
* **S5** a merged member's trial count equals the number of distinct
  `cluster_trials` clusters its members occupy, and is between 1 and its member
  count.
* **D0** the exposure curve on a 0/1 position path built from a rule equals
  the ledger curve `build_strategy_curve` builds from that rule's
  `trades_for` ledger, to ~~1e-12~~ a RELATIVE 1e-12, and KC1–KC3 agree, on
  every real cell's candidate. *(Dated strike 2026-10-20, after the first real
  run and before any reading was used: the absolute form read RED on nine BTC
  cells whose equity curves reach the hundreds, where 1e-12 absolute is below
  double rounding; the largest relative gap was 9.3e-15. The identity is the
  same; the tolerance was mis-stated. The first run's record is kept in the
  session scratchpad.)*
* **D1** a one-member station's door inputs equal the candidate path's: trips,
  median hold, timing tuples, KC verdicts.
* **G1** with the station gating, a pass row names its object and the forward
  intake holds it with the named reason; a candidate pass is not held.

### 0.3 Plants (each rebinds one function, restores it, and runs on the
identical inputs and seed as its green twin)

* `--plant-overcharged` — the station charged as the average of net streams.
  S2 cannot catch it (equality satisfies "never more"), so it is read by
  **S2b**: on the real cells the station is STRICTLY cheaper than the average
  of net streams on at least one cell, as it must be wherever two members
  change position in opposite directions on one bar. **S2b RED.**
* `--plant-merge-on-holdout` — the merge reads the whole span: **S3 RED**.
* `--plant-single-linkage` — the merge chains: **S4 RED** wherever a chain
  exists (if none exists on real data the plant runs on a planted chain).
* `--plant-ledger-drops-exit-cost` — the exposure curve omits the cost of a
  decrease: **D0 RED**.
* `--plant-intake-blind` — the hold ignores the object: **G1 RED**.

Seeds: fixed 20261020; `--seed` fresh on the day; `--twice` diffs two runs.

### 0.4 Before / after, fixed now

* The five-arm table (`scripts/mc_fit_arms.py`) at registered costs on CL-18's
  five instruments, with the ensemble arm charged as shipped (the average of
  net streams) and as built (the station). Holdout figures are REPORTED; the
  holdout already carries the reservation of 2026-10-19 and no choice in this
  note is read from it.
* The live judge, replayed on a scratch copy of the stores over a fixed sample
  of real cells (every judged (instrument, family) of the newest sweep day that
  the loop's own discipline would still judge), once with each object: verdicts
  by door, passes, and how many passes the intake would hold.

### 0.5 Sources for the build's own readings, graded both ways (read before
the measurement; 803 §4 carries the sources for the ruled object itself)

| grade | source | what it says | bears on |
|---|---|---|---|
| A | Smith & Wallis, *Oxford Bulletin of Economics and Statistics* 71(3) 2009 (abstract as read on RePEc for 803; paraphrased) | the simple average beats estimated-weight combinations because the combining weights carry finite-sample error | AGAINST challenger W: bet weights rest on an estimated correlation partition, and 803 §6 measured that partition a quarter stable out of sample (Jaccard 0.24) |
| A | DeMiguel, Garlappi & Uppal, *RFS* 22(5) 2009 (abstract, quoted in 803) | none of 14 optimising rules is *"consistently better than the 1-N rule"* | AGAINST W, and for the ruled member weighting |
| A | Aiolfi & Timmermann, *J. Econometrics* 135 2006, "Persistence in forecasting performance and conditional combination strategies" — CITED AND NOT QUOTED (no abstract on RePEc; the secondary descriptions read say it clusters forecasts by PAST PERFORMANCE with k-means, averages within clusters and shrinks toward equal weights) | clustering before combining | shapes nothing: it clusters on performance, which is a selection, not on correlation |
| B | Carver, *Systematic Trading* (Harriman House 2015; the author sells the book and ran a managed-futures book), as excerpted by CXO Advisory: avoid *"any two variations with more than a 95% correlation"*; handcrafting groups similar rules before weighting | FOR a merge at 0.95 and for weighting per group (W) |
| B | Carver, same book: forecasts are COMBINED, then a position is taken — the combined forecast is what trades (the order is an inference from the book's chapter order, not a quoted sentence) | FOR CL-326's ruled form: one averaged position carried forward, fees on its changes |
| A | Efron, *The Jackknife, the Bootstrap and Other Resampling Plans* (SIAM 1982) — CITED AND NOT QUOTED | leave-one-out as the sensitivity of an estimate to one unit of its sample | the shape of B3's plateau reading: an average's "one step" is one member out |

### 0.6 What this cannot do

It cannot make the station tradable forward: that is the forward stage's own
mechanism (t0 signals, the paper engine, sizing) and is logged as its own fault.
It reads the holdout only as 803 already reserved it. 110 cells on one split.

*(Sections 1 onward were written after the runs of 2026-10-20; §0 above is as
committed in cf839b3 except the one dated strike on D0.)*

## 1. Route (R4) and what exists

Not a defect claim: the build of a ruled mechanism. `tools/capability_inventory.py`
and a read of the code: `spec_ensemble.ensemble` existed with no caller in the
loop (CL-51); `fit_arms` and `scripts/mc_f12_ensemble_rule.py` were its only
callers; the judge (`scripts/loop_background.py` `judge_survivor`) took one
parameter point; `kill_criteria` scored a whole-trade ledger only; the forward
stage replays `rs.GRIDS[family][1]` as a 0/1 signal (`scripts/t0_parity_run.py`,
`t0_parity._rule_signals`). No second station, merge, or KC path was built: the
merge and the station live in `spec_ensemble`, the door readings in
`research/station_doors.py`, the exposure curve inside `kill_criteria` behind the
SAME comparison function as the ledger path (extracted, unchanged in behaviour).

## 2. Measured on this tree — `scripts/mc_f12_station.py --run-on 2026-10-20`

110 real cells (22 `EFFECTS` families × CL-18's five instruments, every grid
member, each instrument at its registered round trip), records under `artifacts/`
named `mc_f12_station_2026-10-20*`:

| invariant | result |
|---|---|
| S0 one-member station = `single_returns` | 0 of 110 cells differ (1e-12) |
| S1 gross station = average of gross streams | 0 differ |
| S2 net station never dearer than the average of net streams | 0 bars violate |
| S2b strictly cheaper somewhere | 56 of 110 cells (every one where members turn against each other) |
| S3 holdout perturbation moves no bet | 0 of 110 |
| S4 every merged pair at or above 0.95 (complete linkage) | 0 violations, planted chain included |
| S5 a merged member's trial count in [1, size] | 0 violations; 37 merged members, 31 in ONE cluster (84%) |
| D0 exposure curve = ledger curve, KC1–KC3 agree | 0 of 110 (relative 1e-12 — see the dated strike in §0.2) |
| G1 a station pass is held at intake | yes |
| `--twice` | identical |

**B1 (linkage):** single linkage would chain on 3 of 110 cells — complete
linkage is not a cosmetic choice there, and nowhere else does it move a bet.

**B2 (weighting), by the rule fixed in §0.1:** bets − members on VALIDATE, paired
over 110 cells, at registered costs: **−0.0029 Sharpe (se 0.0024, t −1.2)**.
The rule adopts bet weighting only at ≥ +1 se; it reads the other way.
**Member weighting stands** — the ruled, measured object — and `WEIGHTING` stays
`"members"`. The A-grade leg predicted this (estimated weights carry error; the
merge partition is a quarter stable out of sample), the B-grade leg (Carver's
grouping) did not shape the outcome.

## 3. Before / after

**The five-arm table at registered costs** (`scripts/mc_fit_arms.py --real`,
records `artifacts/mc_fit_arms_2026-10-20_registered_before.json` and
`..._station.json`; both GREEN J1–J5; the five looks reserved again on the
record):

| ensemble arm | mean | median | P(>0.5) |
|---|---|---|---|
| before — the average of net streams | +0.177 | +0.257 | 28.2% |
| after — the station (averaged position) | **+0.205** | +0.260 | 28.2% |
| pooled, for reference (unchanged) | +0.215 | +0.259 | 32.7% |

Gross the arm is identical before and after (+0.361), as S1 requires. The after
figure is 803's A\* to three decimals, measured now by the shipped station rather
than the research gate's re-implementation. Worst case 160 bps: −0.781 → −0.678.

**The live judge, replayed** (`--replay`, the trial pool and loop-state folder in
a scratch directory, holdout discipline and the cross-rule pool NOT consulted so
only the object differs; record `artifacts/mc_f12_station_2026-10-20_replay.json`):
110 cells judged with both objects, none raised. Final passes: **2 with the
cited point, 4 with the station** — two flip to pass (AMD `ma_crossover`, AMD
`dead_cat`), none flip to fail; the judgement changes on 3 cells. Doors that
read differently: cost speed limit 51 cells, KC1 13, KC2 14, KC3 12, sample
sufficiency 14, plateau 7, regime lag 1. Mean holdout Sharpe over the 97 cells
both objects scored: point +0.161, station +0.229. In the live loop the holdout
discipline clamps any cell whose verdict of record is a FAIL, so the station can
only add passes on cells never judged before or on a legitimate retry.

## 4. Plants (`--all-plants`)

| plant | invariant RED |
|---|---|
| `--plant-overcharged` | S2b (0 of 110 strictly cheaper) |
| `--plant-merge-on-holdout` | S3 |
| `--plant-single-linkage` | S4 |
| `--plant-ledger-drops-exit-cost` | D0 (101 of 110) |
| `--plant-intake-blind` | G1 |

The clean twin on the same cells and seed is GREEN. One defect in the gate's own
first form was found by running it: D0's absolute tolerance (§0.2's strike).

## 5. Rulings the build self-resolved — PROVISIONAL, routed to amos-assistant

* **R-F12-B1** complete linkage for the merge — break test: it differs from
  single linkage on 3 of 110 cells, and only complete linkage keeps every merged
  pair at the ruled line (S4).
* **R-F12-B3** the door readings for an averaged rule (plateau as
  leave-one-merged-member-out, KC1–KC3 on the exposure curve, turnover and the
  member-weighted median hold) — break test: each reduces to the point's own
  reading on a one-member station (D0 on 110 real cells, D1 in the unit tests);
  the replay shows the doors that move and by how much.
* **R-F12-B4 (a)** the station gates and its passes WAIT ON AVERAGED TRADING at
  intake until the forward stage can trade an averaged position (fault CL-348,
  cluster F102) — break test: the replay adds two passes and removes none; at
  the observed rate of about one creation pass a week, the hold withholds about
  that many forward strategies until CL-348 lands. The alternative, (b), keeps
  the cited point gating — the object the 803 table ranked last.
* B2 needs no ruling: the pre-registered rule returned the ruled object.

## 6. Agreement

**Agreement:** the three legs agree. The literature (A) says average with equal
weights and do not estimate weights; the measurement on our own cells says the
same — bet weighting loses inside noise (t −1.2) and the station recovers 803's
A\* exactly; the simulation leg (the planted gate) shows each invariant catches
the fault it is named for. Where they differ is only the B-grade leg (Carver's
grouping), which shaped the challenger and lost to the rule.

## 7. Leftovers (every line tagged)

- the forward stage trades one grid point as a 0/1 signal and cannot carry the
  station forward — logged CL-348 (cluster F102-FORWARD-AVERAGED-TRADING). `LIMIT — new fault, own cluster`
- the nightly station monitor Q28.C1 reads GREEN on two file existences and
  read GREEN for the whole period CL-51 stood open — logged CL-349 (F20). `LIMIT — new fault, a check repair`
- the replay does not consult the holdout discipline or the cross-rule pool, so
  its pass counts are an upper bound on what the live loop would record. `LIMIT — replay scope`
- R-F12-1..3 (the registered-cost figures for SPY, EURUSD, XAUUSD) remain
  AWAITING PRESENTATION, unchanged by this build. `RULING R-F12-1..3`
