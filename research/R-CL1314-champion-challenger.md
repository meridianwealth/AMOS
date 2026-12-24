# R-CL1314 — no champion-challenger comparison: nothing reads an incumbent and a challenger over the same days

F305-LIVE-CHAMPION-CHALLENGER, row CL-1314; session A10, worktree wt-A10, 2026-12-24. Dispatched from
batch B-2026-12-24a (Hussain, 2026-12-24: "so lets tell the dispatcher group B is done and have a batch
of 33 approved?"). Built on d02565f24.

**Fix-loop verbs.** `scripts/fix_loop.py take CL-1314` refused: *"CL-1314 is not a live row in the queue
(state absent); only the checker opens rows"*. It is a door row (as CL-1234 and CL-1288 were), so this
note carries every section the `diagnose`, `contract` and `prove` verbs would read; the plants and the
twins were run directly.

## 1. Route (R4, the defect claim with its file and its quote)

The claim (vault `05-build/open-items.md`, row CL-1314): *"No champion-challenger (A/B) live comparison
exists: nothing runs a candidate beside an incumbent on split capital to compare them under the same live
conditions"*, locus `adaptive_apex/testing/scheduler.py` and `scripts/t2_live_run.py`.

1. **Our own cached data.** `data/tester/` in the live tree, read 2026-12-24 ~22:20Z: there is **no
   `live_orders.jsonl`** (no live order has ever been written); `stage_events.jsonl` has one row (a
   demote); `registry.jsonl` 49 strategies; `t1_state.jsonl` 31,745 rows carrying each strategy's paper
   `bar_equity`. So no live comparison could have produced a record: the claim survives step 1.
2. **The failing thing's own docstring.** `testing/scheduler.py`: *"HYSTERESIS IS INACTIVE (P5 fix 2):
   until T2 measures the cost of churn, incumbents are ABSOLUTELY protected — no replacement contest
   occurs at all; a challenger meets a full class and is recorded "no vacancy" in the table."* And
   `allocate`'s own docstring: *"This function has **no production caller today**"*. The scheduler
   compares candidates by each one's OWN slot score (E x W x D / F), never two strategies' returns on the
   same days. The docstring confirms the absence; it does not explain it away.
3. **Provenance and its scope.** The protection is a RULING (P5 fix 2, ratified 2026-08-30) about
   REPLACEMENT, not about measurement: it says no contest occurs, and says nothing against recording what
   a contest would read. A comparison that replaces nothing re-opens nothing (section 5).
4. **Who consumes.** No consumer exists for a comparison; the would-be consumer is the replacement
   contest, inactive by ruling.
5. **The store of what happened.** As step 1: zero live orders, so zero live pilots, so zero incumbents
   in the live sense today.
6. **The ledger.** No addendum rules a champion-challenger design; `grep champion|challenger` over the
   vault finds the architecture's intent only (section 8).

The claim SURVIVES (clause (b): the steps return the absence, not an explanation). Answered at step 2.

## 2. Check what exists (drill step 3)

`tools/capability_inventory.py --check`: *champion* no module; *challenger* 7 modules
(`health/adversarial_judge.py` — review, not strategies; `prospecting/focus_allocator.py` — prospecting
budget; `research/regime_weight_test.py`), none a strategy comparison; *incumbent* 15 modules, the
prospecting cutover comparison among them (a targeting table, not strategies); *live comparison* none;
*a/b* 25 filename hits (`alpha/` modules — strategy ids, not tests). Read directly:
`testing/allocator_counterfactual.py` (F18: derives the scheduler's counterfactual table and reports the
incumbent contest **UNDERIVABLE** because incumbents carry no score), `testing/twin_shortfall.py`
(F01 / CL-1294: a live fill against its OWN paper twin — one strategy, two stages, never two strategies),
`testing/forward_judge.py` / `promotion_judge.py` (one strategy's promote/demote), `testing/multi_slots.py`.
No existing module pairs two strategies' returns. `grep -rln "live_return|live_pnl|realised_net|live_daily"`
over `adaptive_apex/` and `scripts/` finds only three mc scripts: **no per-strategy live return series
exists** — T2 sends entry buys only (`scripts/t2_live_run.py` writes `"side": "buy"` at :581 and :957),
held by open rows CL-174 (*"The live bot submits no exit of any kind"*) and CL-809.

## 3. Differential (drill step 4)

* **G1 — the comparison is missing.** No module reads two strategies over the same days with an interval
  on the difference. Evidence for: section 2. Separates from G3 by: whether anything pairs returns.
* **G2 — the capital split is missing.** No runner allocates live capital between an incumbent and a
  challenger. Evidence for: the T2 station pilots each strategy alone. But each T2 pilot already HAS its
  own capital (GBP 25 each), so two pilots on one instrument are already a split; and an allocation
  between strategies is the owner's (T-R18; the row itself: *"a ruling only if it allocates live
  capital"*). G2 is not buildable by a session and, given the per-strategy pilots, not what is missing.
* **G3 — the row is misread: challengers already run beside incumbents.** T-R15 (*"nobody stops
  running"*) keeps every passed strategy stepping at T1 under the same market days as a live pilot. True,
  and it is why the comparison is formable today on paper; but nothing READS the two side by side, so G3
  reduces to G1.
* **G4 — the live leg is missing.** Even with a comparator, an incumbent's live returns do not exist (no
  exit, no mark: CL-174, CL-809). This is a separate, already-held gap; the comparator must state it,
  not paper over it.

Decided: **G1**, with G4 stated on every record and left to its own rows.

## 4. Gap (R3, named before the build)

**Missing:** a comparison of an incumbent and a challenger over the SAME days — paired, with an interval
on the difference, on a fixed horizon, refusing to compare a live leg with a paper leg — recorded where
the station runs. **What the system does today in its absence:** a replacement, whenever one is made,
would rest on each strategy's own evidence pile over its own window (the scheduler's per-candidate slot
score, the T1 -> T2 gate per strategy); the contest that would compare them is inactive by ruling and has
nothing to read.

## 5. Classification (drill step 6)

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an
append-only rewrite, not an external send. **A new number?** `HORIZON_DAYS = 120` and the 95% are new
numbers, but in **no decision path**: the record gates, allocates and moves nothing; the replacement
contest stays inactive (P5 fix 2) and splitting live capital stays the owner's (T-R18). The day the owner
turns the contest on, the horizon becomes a decision number and is owed its own ruling — stated in the
module and here. **Settled ruling re-opened?** No: P5 fix 2 forbids a contest, not a measurement.
Proceed.

## 6. Pre-mortem (drill step 7)

Assume this failed in a month. Why?
1. **The interval lies.** HAC is liberal in small samples with fat tails, so "AHEAD" fires more than 5%
   of the time on equal strategies. Measured in section 12: 6–8% at 120 days on t(4) innovations. Stated
   as a LIMIT; nothing reads the verdict as a gate.
2. **Someone reads interim reads as verdicts.** Every cycle re-reads the pair. Answered by the fixed
   horizon: before 120 paired days the verdict is INTERIM; after, the window is the FIRST 120 days, so a
   later read repeats the same verdict (plant `--plant-peek`: 38–41% false verdicts when every read
   decides).
3. **Paper is read as live.** The incumbent's live leg does not exist, so both legs are paper. Answered:
   each leg carries its stage; the record carries `live_leg` saying why; a live-versus-paper pair is
   MIXED_STAGE with no verdict (plant `--plant-mixed`: 29–32% false leads from paper optimism).
4. **No pair ever forms.** Measured: 3 instruments carry 2+ strategies today; 0 incumbents. The record
   says "no incumbent" rather than an empty silence.
5. **The record breaks the station.** Fail-open: a failure is written on the record and the run goes on.

## 7. Research, graded (drill step 8)

Read in full text by a research leg on 2026-12-24 (addendum 1833: full text or NOT USED). Each quote is
the leg's, checked against the PDF or HTML text it fetched.

| Grade | Source | Passage | What it says |
|---|---|---|---|
| A | S1 Bailey & López de Prado, "The Sharpe Ratio Efficient Frontier", davidhbailey.com/dhbpapers/sharpe-frontier.pdf [peer-reviewed, J. of Risk 15(2); replication not checked] | eq. 13 p.11; p.4; Fig. 8 | MinTRL = 1 + [1 - g3 SR + ((g4 - 1)/4) SR^2] (Z / (SR - SR*))^2, g4 raw kurtosis; *"MinTRL is expressed in terms of number of observations"*; *"We do not explicitly address the case of serially-conditioned processes"*; daily iid, 95%: annual SR 1 against 0.5 needs 10.85 years |
| A | S2 Bailey, Borwein, López de Prado, Zhu, "The probability of backtest overfitting", escholarship qt4w1110bb [peer-reviewed, J. Comp. Finance 20(4); replication not checked] | p.4, p.7, p.11 | *"a 5% false positive probability only holds when we apply the test exactly once"*; strategies compared only where *"observations are synchronous for every row"* |
| A | S3 Johari, Pekelis, Walsh, "Always Valid Inference", arXiv 1512.04922 [graded A in research/R-ADOPT-UNDER-COOLDOWN.md:253; arXiv text read] | abstract, s1 | fixed-sample inferences *"are wholly unreliable if users endogenously choose samples sizes by continuously monitoring their tests"*; *"Type I error can easily increase fivefold"* |
| B | S4 Wiecki, Campbell, Lent, Stauth 2016, SSRN 2745220 [Quantopian: sold a backtest-and-deploy platform and made allocation decisions, p.2, p.13] | p.5, p.13 | IS Sharpe against OOS Sharpe *"Pearson R²=0.02"*; *"a requirement of least 6 months of OOS data"* (a chosen rule); OOS is simulated, not live fills |
| B | S5 Deng, Lu, Chen, "Continuous Monitoring of A/B Tests without Pain", arXiv 1602.05549 [Microsoft ExP, its own platform] | s1, s7, Table 1 | *"NHST is valid for fixed horizon test. But it is known to underestimate Type-I error when continuous monitoring is used"*; fixed horizon 0.018 against 0.060 with stopping; a Bayesian posterior stays valid under a proper stopping rule and a known prior |
| B | S6 Kohavi, "When Not to Trust a Published A/B Test", 2023 [Kohavi: promotes his book and course] | text | an under-powered test's significant result is *"likely to be highly exaggerated"* (4.6x in his example) |
| C | S7 PeerPerformance `sharpeTesting`, rdrr.io [package documentation] | man page | implements the Ledoit-Wolf difference test, `hac = FALSE` by default, bootstrap optional |
| NOT USED | Ledoit & Wolf 2008, JEF 15(5) / IEW WP 320 | — | every UZH host refused the connection; ScienceDirect paywalled. **Asked for through amos-assistant.** |
| NOT USED | Jobson & Korkie 1981; Memmel 2003 | — | no full text found |
| NOT USED | Kohavi et al. 2009, DMKD 18 | — | Springer 503; other copies empty or behind a login |
| E | the HAC delta method on paired moments as used here | section 12 | **our own derivation**, not sourced: f = SR2 - SR1 over (m1, m2, g1, g2), gradient (-g1/v1^1.5, g2/v2^1.5, m1/(2 v1^1.5), -m2/(2 v2^1.5)), Newey-West Bartlett weights. Checked by `test_the_delta_method_matches_the_iid_variance_of_one_sharpe_ratio` (within 10% of Lo's iid variance at n = 4000) and by the gate's size on equal strategies |

### 7a. The opposing sources and what they changed

* **Against re-reading a fixed-sample test every cycle (S2, S3, S5).** They agree the station's daily
  re-read would inflate the false-verdict rate. That is why the verdict is fixed on the first 120 paired
  days and every earlier read is INTERIM. The gate measured the cost of not doing so: 38–41% against
  6–8% (`--plant-peek`).
* **For continuous monitoring (S5's counter-position).** A Bayesian posterior under a proper stopping
  rule stays valid, but only with a known prior, and it controls the false discovery rate rather than
  Type I error. We have no prior on strategy differences, so it was not taken. It stays a candidate for
  the owner's contest (an E-grade experiment).
* **Against short-window replacement (S1, S2, S4).** At daily data a real Sharpe difference takes years
  to separate. That is why `days_needed` is on every record: UNDECIDED at 120 days with a need of 291
  says "more data", and a need of thousands says "the comparison cannot decide this pair". The 120-day
  horizon decides only large differences, and section 12 says how large.

## 8. Reconciliation (drill step 9) — code, vault, research

* **Vault (what was intended).** ARCH-06 §19: *"The portfolio contains exploitation, challenger,
  exploratory and evidence-acquisition allocations."* §24: *"Regime change ... activates challengers"*;
  §40 places *"challenger replacement"* in stage 4 (*Long-Term Evolutionary Operation*); §48 *"Add Regime
  Change Sentinel, challenger activation"*. The intent is challenger ALLOCATION and REPLACEMENT, at a
  later stage.
* **Code (what runs).** Each passed strategy runs at T1; T2 pilots each alone; the replacement contest is
  inactive by ruling and the scheduler unwired. Nothing compares.
* **Why they disagree.** An **unbuilt intent** (one of addendum 411's three causes): the architecture
  names challengers and the code never built the reading that a challenger allocation or replacement
  would need. The allocation and the replacement are stage-4 and the owner's; the READING is the
  precondition both need and is buildable now.
* **Research.** Two parts. Fixed-horizon reading and synchronous pairing are sourced (S2, S3, S5). The
  paired interval's formula is not sourced yet: Ledoit-Wolf is NOT USED until the full text arrives. It
  stands as our own derivation, checked against Lo's iid variance and by the gate (E). Where the research
  disagrees with the vault: S1, S2 and S4 suggest that the architecture's stage-4 "challenger
  replacement" would be hard to decide on daily returns at all. That fits the stage-4 placement and
  does not contradict it.

## 9. Own measurement (drill step 10) — measured on this tree's code over the live tree's stores, 2026-12-24

`research/data/R-CL1314/measure_pairs.py` (derived from data: `data/tester/registry.jsonl`, 49 rows, and
`data/tester/t1_state.jsonl`, 31,745 rows, read-only from the live tree; output `measure_pairs.json`).
Every strategy treated as an incumbent in turn, every same-instrument pair counted once:

| Pair (instrument) | Paired days | SR diff (per day) | 95% interval | Days needed (MinTRL) | Verdict |
|---|---|---|---|---|---|
| HOLD-DPLM.LSE-1d vs S-BG-12567 (DPLM.LSE) | 39 | +0.016 | [-0.016, +0.048] | 40 | INTERIM |
| S-BG-0238 vs S-BG-0239 (AMD.US) | 55 | -0.022 | [-0.221, +0.177] | 291 | INTERIM |
| S-BG-7900 vs S-BG-7903 (MXNZAR.FOREX) | 5 | 0.000 | [-0.707, +0.707] | 31 | INTERIM |

Three instruments carry two strategies; no pair has reached the 120-day horizon; the AMD pair would need
about 291 paired days at its observed difference. **Live incumbents today: zero** (no `live_orders.jsonl`).

## 10. Contract (drill step 11)

Quiet: this row's defect — the plants of `tests/test_cl1314_champion_challenger.py`. Unmoved: every
existing key of the T2 status file (the record is one new key, `champion_challenger`, written beside
`live_settlement`); every gate, order and allocation (nothing reads the record). By: this commit.

## 11. Plants and twins (drill step 12)

`tests/test_cl1314_champion_challenger.py`: RED plants
`test_plant_a_challenger_with_a_real_lead_is_found_on_the_same_days` and
`test_plant_the_t2_status_carries_a_champion_challenger_record`; GREEN twins
`test_twin_equal_strategies_are_undecided_not_ahead` and
`test_twin_t2_helper_records_no_incumbent_and_says_why`; 18 more (mirror, mixed stage, unknown stage,
interim, verdict fixed on the first horizon days, same-day pairing, no overlap, degenerate leg, pairing
narrows the interval, the delta method against Lo's iid variance, MinTRL, paper returns, chain break,
instrument pairing with multi-leg rows, the station record, a live fill as incumbent, fail-open, the
gate's declared plants). On base d02565f24 (module absent, t2_live_run at HEAD) the file fails at
collection: `research/data/R-CL1314/plants_on_base.txt`. Built: 22/22.

## 12. Simulation (drill step 13)

**Simulation leg:** scripts/mc_cl1314_champion_challenger.py

Worlds (chosen a priori, described in the gate's docstring): paired legs on one instrument, Student-t(4)
innovations, AR(1) phi in [0, 0.2], leg correlation in [0.3, 0.95], vol per leg in [0.5%, 3%];
null (equal Sharpe), alt (challenger +0.20 per-day Sharpe), mixed (live incumbent, paper challenger with
+0.10 optimism, true live Sharpes equal). 600 worlds per seed, 200 of each kind.

| Arm | Seed | I1 size (<= 0.08) | I2 power, rho >= 0.7 (>= 0.60) | I3 mixed AHEAD (= 0) | I4 any read (<= 0.08) | Gate |
|---|---|---|---|---|---|---|
| shipped | 1314 | 0.060 | 0.885 | 0 | 0.060 | GREEN |
| shipped | 20261224 | 0.075 | 0.899 | 0 | 0.075 | GREEN |
| shipped (fresh) | 777001 | 0.080 | 0.959 | 0 | 0.080 | GREEN |
| `--plant-peek` | both fixed | 0.060 / 0.075 | 0.885 / 0.899 | 0 | **0.385 / 0.410** | RED (I4) |
| `--plant-unpaired` | both fixed | 0.000 / 0.015 | **0.241 / 0.190** | 0 | 0.000 / 0.015 | RED (I2) |
| `--plant-mixed` | both fixed | 0.060 / 0.075 | 0.885 / 0.899 | **58 / 63 of 200** | 0.060 / 0.075 | RED (I3) |

Records: `research/data/R-CL1314/gate_fixed.txt`, `gate_fresh.txt`, `gate_plant_{peek,unpaired,mixed}.txt`.
Each plant turns exactly its own invariant RED: the fixed horizon, the pairing and the stage refusal are
each load-bearing. **The size is 6–8% against a nominal 5%** (200 null worlds per seed: binomial SE about
1.5 points) — the small-sample liberalness of HAC inference the research names; it is a LIMIT on the
record, not a gate.

**Scenario coverage.** These are the scenarios the research covers, and where each one sits:
* repeated looks (S3, S5) are covered by I4 and `--plant-peek`;
* synchronous observations (S2) are covered by `test_only_days_both_legs_ran_are_paired`;
* under-power and an exaggerated lead (S6) are covered by I2's power figure and `days_needed`;
* serial dependence (S1 excludes it) is covered by AR(1) worlds with phi up to 0.2;
* fat tails are covered by t(4) innovations.

The gate does NOT cover regime shifts within the window (S4 notes one between IS and OOS), or more than
two strategies with selection across them (S2's PBO). Both are stated as limits: the record gates
nothing, and a contest that selects among k challengers owes the multiplicity correction named in
section 15.

## 13. Break-test before adopting (drill step 14)

* **Reused holdout.** None: the comparison reads forward paper days only, on a fixed window starting at
  the first shared day; no backtest data enters.
* **Hindsight labels.** None: the window is the first 120 paired days, fixed before any later day exists.
* **Small N per cell.** Yes, and stated: 3 pairs today, none at horizon; the gate's 200 null worlds per
  seed carry a ~1.5-point SE on the size.
* **Uncounted trials.** The station re-reads every cycle: counted and answered by the fixed horizon
  (I4, `--plant-peek`). Pairing one incumbent with k challengers is k comparisons; the record reports
  each and corrects none (it gates nothing). A future contest that ACTS on k comparisons owes a
  multiplicity correction — stated as a residual for the owner's ruling, not built.
* **Cost differences.** Both legs are paper, net of the same paper charge from the same cost registry;
  a live leg (when one exists) would carry realised costs, which is why live-versus-paper is refused.
* **A settled ruling it re-opens.** P5 fix 2 (no replacement contest) is untouched: the record replaces
  nothing. T-R18 (the envelope is Hussain's) untouched: it allocates nothing.
* **An existing module it duplicates.** None found (section 2); `twin_shortfall` compares one strategy
  across stages, this compares two strategies within a stage.

## 14. Triangulation (drill step 15)

**Agreement:** All three legs agree on what is missing and what is buildable. The code compares nothing.
The vault names challengers and puts replacement at stage 4. The research says a comparison must pair
synchronous days and must not be re-decided on every read. The own measurement shows 3 formable pairs and
no live incumbent today. The gate shows each of the three design choices is load-bearing.

**Disagreement:** (1) The paired interval's formula has no full-text source this session (Ledoit-Wolf
NOT USED); the code stands on its own derivation, and the gate measures a size of 6–8% against a
nominal 5%. (2) The row asks for a LIVE comparison, but no live leg exists (CL-174, CL-809), so
every record today is paper against paper, labelled as paper.

## 15. Build (drill step 17)

* `adaptive_apex/testing/champion_challenger.py` (new): `compare`, `sharpe_difference` (paired HAC delta
  method), `days_needed` (MinTRL), `pairs_by_instrument`, `paper_returns`, `station_record`.
* `scripts/t2_live_run.py`: `INCUMBENT_STATES`, `_champion_challenger` (fail-open), and the status key
  `champion_challenger`.
* `scripts/mc_cl1314_champion_challenger.py` (the gate), `tests/test_cl1314_champion_challenger.py`.

**What the mechanism does that the check does not require.** The row asks that something compare a
candidate with an incumbent. The mechanism also: pairs the two on the same days and uses their
covariance (the plant without it loses three quarters of its power); fixes the verdict at a horizon so a
cycle-by-cycle re-read cannot manufacture one; refuses a live-versus-paper verdict; states how many days
a decision would need; and states, on every record, that the live leg does not exist and why.

**Residual (stated, not built).** (a) The live leg: no per-strategy live return series exists while T2
sends entries only (CL-174, CL-809 hold it). (b) The capital split and the replacement itself: the
owner's (T-R18, P5 fix 2), stage 4 by ARCH-06 §40. (c) A multiplicity correction for a contest that acts
on k challengers: owed the day a contest acts.
