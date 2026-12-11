# CL-1328: the weekly sealed-plant NULL leg cannot see a Judge admitting nulls at twice the nominal rate

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-11.

**Four-step: step 4 of 4**

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1328: *"HC.plants.power reads only the newest seed's 24
NULL cells against a band of 0.05 + 2*sqrt(0.0475/n) = 0.139, so it flags at 4 of 24 or more, and a Judge
admitting nulls at 10% is flagged in about 22% of weeks; the seven sound seeds already on record are never
pooled"*.

Step 1, our own data: the seven sound seeds are on disk (`data/plants`, measured below). Step 2, the failing
thing's own code, `adaptive_apex/health/plant_weekly.py` `power_receipt`: *"band = 0.05 + 2 * math.sqrt(0.05 *
0.95 / null[1])"* and `plant_weekly_receipts` reads *"complete = newest_complete_seed(plants, sound=True)"*, one
seed. Step 3, provenance and its scope: the band is a two-sigma Wald band, a normal approximation stated for no
particular n; at n = 24 and p = 0.05 the expected count is 1.2, where the normal approximation does not hold
(Sources). Step 4, the consumer: the receipt is the only blinded known-truth reading of the Judge's false
acceptance (row's own impact column; R-F21-1). The routing did not explain the claim away: it survives.

## Differential

- **D1, too few cells per reading** (the band is right, n is too small): predicts that the same rule on pooled
  seeds detects a doubled rate. The row's simulation: pooled n = 168 detects 0.10 in 70.9% of weeks against
  21.7% for n = 24. Consistent.
- **D2, the band is wrong** (Wald at an expected count of 1.2): predicts a false-amber rate away from the
  nominal 2.5% even in control. The row measured 3.0% in control at 0.05; the band's error is small next to
  D1's power loss. Contributory, not the cause.
- **D3, the cells are not independent** (6 symbols x 4 families): predicts that any rule assuming 24 or 168
  independent cells overstates its power and understates its false ambers. Our own record shows it: of the
  four NULL cells that passed G1 on any sound seed, three are the `stretch_reversion` family (measured below).
  This is a property every option must survive, so the gate simulates it.

D1 is the gap; D2 and D3 are what the fix must not get wrong.

## Gap

What is missing: a reading of the Judge's NULL false acceptance over more than one week's cells. What the
system does today: each Sunday it compares one seed's 24 clustered cells with a Wald band, so a Judge that
admits nulls at 10% reads GREEN in about four weeks of five, and 168 cells of evidence on disk are unread.

## Classification

Health check only. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only rewrite
or external send. A threshold of a HEALTH reading moves (a window length and a test level), not a number in a
trading decision path; health-checker upgrades need no ruling (F20 cluster note, Hussain 2026-10-05). The
threshold is chosen by the gate below, not a priori.

## Pre-mortem

Assume this failed in a month. (1) The pooled window spans a Judge change, so a regression in this week's
Judge is diluted by six weeks of the old Judge and reads GREEN for a month: answered by keeping the newest-seed
reading beside the pooled one (an abrupt shift still flags in one week), and by the gate's shift scenarios,
which measure the delay. (2) Clustering makes the pooled test cry wolf: a single family that admits one null a
week trips it: answered by the gate's family-concentrated and clustered in-control scenarios. (3) Seeds stop
again (CL-1028/CL-1175) and the pooled window reads stale seeds as current: the dark-seed receipt already ages
the reading (`dark_seeds`); the pooled reading must name its seeds and their dates.

## Own measurement (derived from data, live tree, 2026-12-11)

`data/plants`, the seven seeds `complete_seeds(sound=True)` accepts (20260930, 20261006, 20261011, 20261018,
20261025, 20261101, 20261108), `tally` NULL leg: 0/24 on six seeds, 2/24 on 20261108; pooled 2/168 (1.2%).
NULL cells that passed G1 on any seed: 20261108 PLANT-AVJD.US `stretch_reversion` (final), 20261108
PLANT-PTKW.US `breakout` (final), 20261108 PLANT-UTWF.US `stretch_reversion` (not final), 20261018 PLANT-PBZY.US
`stretch_reversion` (not final). Three of four are one family: the clustering is by FAMILY as much as by symbol.

## Pre-registration (committed BEFORE the gate `scripts/mc_cl1328_null_pooled.py` exists)

**Model.** A week is one sealed seed: 6 NULL symbols x 4 families = 24 cells. A cell is admitted with
probability p_cell = logistic(logit(p) + u_symbol + v_family), u ~ N(0, s_u^2), v ~ N(0, s_v^2), redrawn for
the symbols each week and held FIXED for the families across weeks (a family's bias is a property of its
code). Correlation scenarios: independent (s_u = s_v = 0) and clustered (s_u = 0.5, s_v = 1.0).

**Arms.** Every arm keeps the shipped newest-seed reading (A0, through the SHIPPED `power_receipt`), so an
abrupt shift still reads in one week; an arm adds one pooled reading, and ambers when either reads.
- A0: as built, alone.
- A1: + the last K = 4 sound seeds pooled, exact one-sided binomial P(X >= k | n, 0.05) < 0.01.
- A2: + the last K = 8 sound seeds pooled, the same test.
- A3: + a binomial CUSUM over weekly counts, p0 = 0.05, p1 = 0.10, decision interval h set by the gate from
  the independent in-control scenario so that the in-control run length to a false amber is at least 52 weeks,
  then held fixed for every other scenario.

**Scenarios.** 16 in-control weeks, then a step at week 17 that holds for 8 weeks. In control p = 0.05.
Shifts: S10 p = 0.10; S20 p = 0.20; SFAM one family's cells at 0.40, the others at 0.05.

**Bars, all must hold for an arm to be ADOPTABLE.**
- GREEN-1: in control, independent: false amber on at most 5% of weeks 9-16 (after a full window).
- GREEN-2: in control, clustered: false amber on at most 10% of weeks 9-16.
- RED-1: S10, independent: amber by the 4th look after the step (weeks 17-20) in at least 80% of timelines.
- RED-2: S20, independent: amber by the 2nd look in at least 90% of timelines.
- RED-3: SFAM, clustered: amber by the 4th look in at least 80% of timelines.

**Choice.** Of the arms that hold every bar, the one with the fewest in-control false ambers (GREEN-2); a tie
goes to the simpler (A1 before A2 before A3). If none holds, nothing is adopted and the finding is recorded.
Seeds: fixed 1328 and 20261211, and one fresh seed passed on the command line; 2,000 timelines per scenario.
Every bar must hold on all three seeds.

**Counted trials.** This is run 1 of the NULL leg's redesign; arms A0-A3 are its four counted trials.

## Results, run 1, against the pre-registration at a3716893 (gate committed alone at b9906125)

Run 2026-12-11 by `py -3.14 scripts/mc_cl1328_null_pooled.py --seed 61328 --n 2000 --out
artifacts/mc_cl1328_null_pooled/run1.json` (sha256 45eba058003801522ca8359c86036858686e0fe6e971eca208f45ec2d9c4724e). Disclosed: before the gate was
committed, a 40-timeline smoke run (seeds 1328, 20261211 and 7, nothing written) checked that it ran; it showed the
same pattern, and nothing in the gate was changed after it. CUSUM h = 2.1 on every seed (in-control run length
53.6 to 55.3 weeks).

| Bar | A0 as built | A1 +K4 pooled | A2 +K8 pooled | A3 +CUSUM |
|---|---|---|---|---|
| GREEN-1 in control, independent, <= 0.05 | 0.030-0.031 | 0.036-0.037 | 0.036-0.037 | **0.068-0.073** |
| GREEN-2 in control, clustered, <= 0.10 | **0.142-0.152** | **0.248-0.274** | **0.331-0.367** | **0.456-0.498** |
| RED-1 S10 by look 4, >= 0.80 | **0.607-0.626** | **0.631-0.655** | **0.624-0.643** | **0.694-0.730** |
| RED-2 S20 by look 2, >= 0.90 | 0.932-0.936 | 0.935-0.939 | 0.934-0.938 | 0.946-0.947 |
| RED-3 SFAM by look 4, >= 0.80 | 0.837-0.853 | 0.851-0.868 | 0.867-0.870 | 0.889-0.905 |

(ranges over the three seeds; bold = fails.) **VERDICT by the rule fixed at a3716893: NO ARM ADOPTED.** Nothing is
built for CL-1328 on this run.

### What the run says (R3: a build that cannot move the verdict is the finding)

- **RED-1 is out of reach of any reading of 24 cells a week.** Pooling four or eight weeks under an exact test at
  0.01 adds 2 to 3 points over the newest seed alone; the CUSUM adds 9 and pays for it in false ambers. Measured
  here, not argued: the shortfall is the plant's SAMPLE (6 NULL symbols a seed), not the reading. The row's own
  "pooled n = 168 detects 0.10 in 70.9%" assumed independent cells and a pool already full of shifted weeks.
- **GREEN-2 failed for A0 too, and that is a flaw in my scenario, stated:** with a family effect s_v = 1.0 held for
  a timeline, the clustered "in control" world is not at a marginal 0.05 (a family drawn one sigma up admits
  nulls at about 0.125 every week), so part of what GREEN-2 counted as false ambers is a real biased family. The
  bar cannot separate the two. That is a defect of this pre-registration, not of any arm.
- **What would close the gap** (for a run 2, pre-registered fresh and counted as the second trial): more NULL
  cells per seed (the plan's 6 NULL symbols, `scripts/plant_strategies.py` PLAN), with the clustered in-control
  world centred on a marginal 0.05. The harness cost per seed is about 83 minutes for 96 honest cells (seed
  20261108, truth 03:40, verdicts 05:03); 6 more NULL symbols add 24 cells.

**Simulation leg:** scripts/mc_cl1328_null_pooled.py (run 1, record artifacts/mc_cl1328_null_pooled/run1.json); NOT ADOPTED.

## Pre-registration, run 2 (committed BEFORE its gate `scripts/mc_cl1328_null_pooled_run2.py` exists)

Counted as the second trial of the NULL leg's redesign (run 1: four arms, none adopted). Run 2 tests the gap run 1
named: the plant's sample, not the reading.

**What changes from run 1, and only this.**

- **The plant:** 12 NULL symbols a seed, not 6, so 48 NULL cells a week (12 x 4 families).
- **The clustered in-control world is centred.** The family effects v are drawn as before (s_v = 1.0), then
  the intercept is solved so that the marginal admission rate, averaged over symbols, families and the effect
  distribution, is exactly 0.05. This repairs run 1's stated flaw, which read a biased family as "in control".
  The same centring is applied to every clustered scenario's pre-step weeks.
- **Arms:**
  - B0, the shipped `power_receipt` on the newest seed's 48 cells;
  - B1, B0 plus the last K = 4 seeds pooled (192 cells), exact one-sided binomial at 0.01;
  - B3, B0 plus a binomial CUSUM, p0 = 0.05, p1 = 0.10, h calibrated as in run 1 on 48-cell weeks (in-control
    run length at least 52 weeks).
  - K = 8 is dropped: run 1 showed it adds nothing over K = 4.
- **Unchanged from run 1:** the scenarios (S10, S20 and SFAM from week 17), the bars (GREEN-1 0.05, GREEN-2
  0.10, RED-1 0.80 by look 4, RED-2 0.90 by look 2, RED-3 0.80 by look 4), 2,000 timelines, every bar on all
  three seeds, and the choice rule (fewest GREEN-2 false ambers, then B1 before B3 before B0).
- **Seeds:** fixed 1328 and 20261211; fresh 71328.

**What adoption would build:** `scripts/plant_strategies.py` PLAN at 12 NULL symbols, and the chosen reading in
`plant_weekly.power_receipt`.

**Cost:** about 25% more harness time a week (24 more cells on 96; seed 20261108 took about 83 minutes).

**If nothing is adopted:** no third run on this mechanism. The finding goes to the hand-off: the weekly harness
cannot hold the Judge's NULL rate to a doubling within a month at this cost.

## Results, run 2, against the pre-registration at e0ec289a (gate committed alone at 4f96a98a)

Run 2026-12-11 by `py -3.14 scripts/mc_cl1328_null_pooled_run2.py --seed 71328 --n 2000 --out
artifacts/mc_cl1328_null_pooled/run2.json` (sha256 719edcce0e5d10cbec4243cb693df9cc267c1fe2d2fe6704c5841fa80b07625a).

Disclosed: before the gate was committed, a 10-timeline smoke run (fresh seed 5, nothing written) checked that it
ran. Nothing in the gate changed after it, except the centring's integration, which was made deterministic on 41
normal quantiles for speed. That change was made BEFORE the smoke run's output was read, and it is in the
committed gate. CUSUM h = 2.3 on every seed.

| Bar | B0 shipped, 48 cells | B1 +4 pooled | B3 +CUSUM |
|---|---|---|---|
| GREEN-1 <= 0.05 | 0.031-0.033 | 0.038-0.039 | **0.059-0.062** |
| GREEN-2 <= 0.10 | 0.031-0.034 | 0.036-0.039 | 0.057-0.062 |
| RED-1 S10 by look 4 >= 0.80 | 0.808-0.839 | 0.831-0.861 | 0.866-0.890 |
| RED-2 S20 by look 2 >= 0.90 | 0.995-0.999 | 0.996-0.999 | 0.996-1.000 |
| RED-3 SFAM by look 4 >= 0.80 | 0.986-0.989 | 0.990-0.994 | 0.993-0.998 |

**VERDICT by the rule fixed at e0ec289a: B0 and B1 adoptable on every seed; B0 ADOPTED** (fewest GREEN-2 false
ambers). The reading does not change. The PLANT does: 12 NULL symbols a seed.

- **RED-1 margin is thin:** 0.808 on seed 1328 against 0.80. Stated: it rests on the model's independence of
  cells under the shift.
- **What this means:** run 1's finding holds. The plant's sample was the gap, and doubling it is enough without
  pooling.
- **Cost:** about 25% more harness time a week. 24 more cells on 96; seed 20261108 took about 83 minutes for 96.

**Built:** `scripts/plant_strategies.py`, `NULL_EXTRA` = 6 NULL symbols, appended after PLAN in `generate` only.
Every existing class keeps its place in a seed's random stream, and `plant_buckets.py`, which reuses PLAN, is
unchanged. `power_receipt` is unchanged (B0).

**What it does that the check does not require:** the gate asked for a doubled rate to be caught. The build also
leaves every other class's planted series bit-identical for a given seed, so the DRIFT, DECAY and TREND power
readings stay comparable across the change.

**Plants:** `tests/test_cl1328_null_pooled.py`, 4 tests.
- HEAD export: 1 failed (the plan carries 6 NULL symbols), 3 passed.
- Build: 4 passed.
- Stated: two of the three that pass on HEAD pin the shipped receipt on 48 cells, which B0 leaves unchanged.
  They do not discriminate HEAD from build and are not counted as plants. The discriminating plant is the plan's
  NULL count.

## Reconciliation

- **Code:** one seed's 24 clustered cells against a Wald band.
- **Vault:** the row, R-F21-1 (planted faults as the independent reviewer), and dossier R03's calibration
  across blind sets.
- **Research:**
  - Brown, Cai & DasGupta (2001, A): Wald's erratic coverage at small n.
  - Reynolds & Stoumbos (1999, A): Bernoulli CUSUM is faster.
  - Woodall & Mahmoud (2005, A, the other way): pooled and CUSUM charts carry inertia.
  - Mousavi & Reynolds (B): CUSUM is not robust to dependence.

**Agreement:**
- **The research and the gate disagree on the reading, and the gate decides on our data.** The literature
  favours a CUSUM or pooled chart. Run 2 found pooling adds 2 to 3 points of power, while the CUSUM pays for
  its gain in false ambers (GREEN-1 fails). This matches the inertia and dependence cautions.
- **All three legs agree the sample size was the gap.**
- **The Wald band's known small-n error is not repaired here.** At 48 cells its measured false amber is 3.1 to
  3.4% a week, inside the bar, so it is left as shipped. This is stated as a limit.

**Simulation leg:** scripts/mc_cl1328_null_pooled_run2.py (run 2, record artifacts/mc_cl1328_null_pooled/run2.json; run 1 scripts/mc_cl1328_null_pooled.py, artifacts/mc_cl1328_null_pooled/run1.json, NOT ADOPTED); run 2 ADOPTED B0.

## Sources, summary (graded)

| Grade | Source | Bears on |
|---|---|---|
| A | Reynolds & Stoumbos (1999), J. Quality Technology 31(1), Bernoulli CUSUM (abstract depth) | for a CUSUM arm (A3/B3) |
| A | Brown, Cai & DasGupta (2001), Statistical Science 16(2) (abstract depth) | the Wald band's coverage at small n |
| A | Woodall & Mahmoud (2005), Technometrics 47(4), inertia (argues the other way) | against charts that combine periods |
| B | Mousavi & Reynolds, VT Tech Report 08-3 (self-published, nothing sold) | CUSUM not robust to dependence |
| B | Minitab, Laney P' documentation (Minitab sells the chart) | overdispersion correction is for LARGE subgroups, not n = 24 |
