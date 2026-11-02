# R-F07 — the hunt allocator and its learner (cluster F07-HUNT-ALLOCATOR-LEARNER)

Session adaptive-apex-oneclick-prod-2f, 2026-11-02. Rows CL-24, CL-48, CL-53,
CL-82, CL-475. Handed F07#2 by amos-assistant on Hussain's "yes" (re-hand from
prod-8a, which confirmed it held nothing).

## 1. Route (R4), each claim with its file and quote

**CL-82.** `adaptive_apex/research/hunt_allocation.py` `arm_of_cell_key`:
*"if "@" in head: head, iv = head.split("@", 1)"* — a `SYM@8h@eodhd` key yields
the interval `8h@eodhd`. Step 5 (the store that records what happened),
measured on this tree 2026-11-02 over `data/loop_state/bg_progress.jsonl`
(447,805 rows): **15 phantom arms carrying 292,630 rows**, not the row's
"14 arms with 3,894 looks". Every one is an instrument-level gate refusal
(vendor 400 / short series / stale / vendor-blocked / seam); not one is a
scored family cell. The latest plan (tick 289) carries all 15 as shadow arms
with 0 capacity, so they dilute the shadow slice's spread and split each real
arm's history across two keys (equity@8h reads 1,530 looks; its phantom twin
36,348).

**Clause (a) contradiction found by the routing, R-A versus the code.** R-A
(addendum 289, ruled): *"yield is passes per cell, **cost is cells scored**"*.
`fold_arms`'s docstring: *"looks = spend = ALL rows for the arm"*. The two
owners disagree; the contradiction IS the finding. 35,898 non-phantom
instrument-level refusal rows (and 539 `seeded` rows) are counted as looks too.
The loop's own cap counter (`_run_by_arm`, `scripts/loop_background.py`
`run_instrument_cells`) charges only family cells that pass the F04, re-ask and
F03 gates — so the budget and the yield denominator measure different things
today.

**CL-53.** `hunt_allocation.build_plan`: *"tier_note": "R-CL-14 split reported
per arm; this loop spawns known_known and known_unknown only — no UU lane"*;
`tier_cells` is written and nothing reads it as a cap. Measured: the last
2,695 tiered family cells ran **KK 33.2% / KU 66.8% / UU 0%** against the
ruled 50/35/15. `data/loop_state/bg_tier_rerule.json` (2026-11-01): KK
5 of 2,210 survived, KU 6 of 3,450, UU 0 of 0.

**CL-48.** Dispositions on record: link 1 RULED as R-CL48-1 (addendum 764,
the design, build order: allocator that spends the split -> UU lane ->
R-CL48-1); links 2 and 4 CONFIRMED (addendum 780); link 3 closed for the
market-data class by D7 §3.2 (addendum 796, built under F87). Prerequisite
(2), a running UU lane, is register row L22's open item (b) (*"no loop runs
the finder"*) — not F07's. `adaptive_apex/research/uu_finder.py` has no
consumer outside `scripts/mc_*`. So UU holds 0 tries and R-CL48-1's 30-try
floor (R-CL14-FLOOR, addendum 702) cannot be met until L22(b) lands: the
re-rule must read REFUSED, which is the ruled behaviour.

**CL-24.** `data/prospecting/targeting_table.json` measured 2026-11-02:
**79 rows** (the loop's queue holds ~1,276 instruments), **76 of 79 `1d`
labels UNMEASURED**, 3 SUITABLE, 0 UNSUITABLE, **no label at any other bar**
(the hunt runs five). Cause, read in the producer
`adaptive_apex/prospecting/condition_stamps.py` `stamps_for`: the label is
computed at `1d` only (*"stamps["timeframe_labels"] = {"1d": ...}"*), and
`timeframe_labels.raw_label` returns UNMEASURED whenever vetted volume is
absent. A further defect not in the row: the consumer
`creation_feedback.prior_order` calls *"family_bar_prior(st, family="",
bar=bar)"* — the family is discarded, so the "instrument-to-family link" is an
instrument-to-bar link.

**CL-475.** Measured on this tree, sweep tick 288 (2026-11-01T17:36 to
2026-11-02T02:36, 8.9 h, 928 progress rows): **~1.0 h precedes the 215
family-cell rows and ~7.9 h (89%) precedes the 713 instrument-level rows** —
preparing and gating instruments. The arm caps bind hard (equity@1d runs 64-81
family cells a sweep and DEFERS 5,200-6,000; every intraday arm runs one), and
`prepare_instrument` runs for every queued instrument cell before the cap is
consulted, so most of a sweep prepares instruments whose cells are then
deferred, and re-gates series that are permanently dead (e.g. a ticker whose
last bar is 3,533 days old, every sweep).

**A defect found by the routing, not in any row (to be logged through the
door).** `hunt_allocation.budget_per_sweep`: *"Measured recent throughput:
family cells per data day ... (measured throughput)"*. It is (i) circular — it
measures the loop's own CAPPED output, and the cap is the budget — and (ii) a
per-DATA-day count applied per SWEEP. Measured: 811 (2026-09-18) falling to 83
(2026-10-22), back to 224 (2026-11-02), while deferrals ran 7,000-110,000 a
day. The R-A Monte Carlo it rests on (`scripts/mc_hunt_allocation.py`, addendum
289) used `budget_per_day` 4,761 from the UNCAPPED fortnight and found the
daily arms saturate at CAPACITY — the ruled design's premise is
capacity-bound, the live loop is budget-bound. Sizing the budget is a NEW
NUMBER in a decision path (FIX_DRILL step 6): Hussain's.

## 2. Research, graded

A = peer-reviewed and replicated; B = practitioner-measured, self-published by
a seller; C = marketing or anecdote; E = to pre-register; arith. = computed
here from our counts, not literature.

| Grade | Source | Finding | Design implication |
|---|---|---|---|
| A | Kleinberg, Niculescu-Mizil & Sharma, "Regret bounds for sleeping experts and bandits", Machine Learning 80 (2010), https://www.cs.cornell.edu/~rdk/papers/colt08.pdf | An unavailable arm records nothing; regret is measured over available rounds only | A data refusal is a sleeping arm, never a zero-reward look (CL-82) |
| A | Nguyen & Mehta, AISTATS 2024, https://arxiv.org/html/2403.01315v2 | Per-action regret sums only over rounds the arm was active | Same; availability is a separate ledger |
| A | Agrawal & Goyal COLT 2012; Garivier & Cappé COLT 2011; Chapelle & Li NIPS 2011 | Thompson sampling and KL-UCB dominate Hoeffding-bonus UCB for Bernoulli arms, and TS degrades least under batched feedback | Recorded for CL-77; replacing R-A's index re-opens a settled ruling, so NOT adopted here |
| A | Hong, Kveton et al., "Hierarchical Bayesian bandits", AISTATS 2022, https://arxiv.org/abs/2111.06929 | A shared prior lowers regret | CL-24: a pass-rate prior pooled over family x class x bar |
| A | Efron & Morris, JASA 70 (1975) | Stein shrinkage can make the extreme component's risk ~k/4 times the MLE's; limited translation caps it | Cap the pull on the two winning arms |
| A | Jensen, Kelly & Pedersen, JF 78 (2023), https://www.nber.org/papers/w28432 | Hierarchical pooling across factors raises replication from 35% to ~82% | Pooled priors are the evidenced form of "which family where" |
| A | Nie, Tian, Taylor & Zou, AISTATS 2018, https://proceedings.mlr.press/v84/nie18a.html | Adaptively collected means are biased DOWN | Keep a forced-exploration share; under-tried arms look worse than they are |
| A | Novy-Marx & Velikov, RFS 29 (2016); Heston, Korajczyk & Sadka, JF 2010 | Turnover x cost against gross edge predicts survival; intraday patterns are largely eaten by 4-7 bps one-way | Range/cost is a necessary, not sufficient, condition |
| A | Corwin & Schultz, JF 67 (2012); Abdi & Ranaldo, RFS 30 (2017) | The high-low range contains the spread itself | Raw range/cost is biased optimistic where cost is worst |
| A | Gârleanu & Pedersen, JF 68 (2013) — argues the other way | Tradeability net of cost depends on signal decay, not range | Against making the range label the main prior |
| B | Frazzini, Israel & Moskowitz, "Trading Costs", SSRN 3229719 (AQR, which sells factor funds) | Impact rises with volatility | Flat-bps cost understates high-vol cells |
| A | Bailey & López de Prado, JPM 40 (2014); Bailey, Borwein, López de Prado & Zhu, Notices AMS 61 (2014) | The hurdle is the expected max Sharpe over N trials | arith.: N 70,000 -> 140,000 raises E[max] by 0.151 sigma (+3.5%) |
| A | Harvey & Liu, JF 75 (2020), https://arxiv.org/abs/2006.04269 — argues the other way | Strict bars have low power; misses cost too | A trial budget is set by the miss/false-discovery trade, not a fixed cap |
| A | Blumofe & Leiserson, JACM 46 (1999); Amdahl 1967 | Speedup is capped by the serial share | CL-475: remove the 89% thrown-away preparation before adding workers |
| A | Bojinov, Simchi-Levi & Zhao, Mgmt Sci 69 (2023); Hu & Wager, arXiv 2209.00197 — argues against plain switchbacks | Under-estimated carryover biases; burn-in restores the rate | R-CL48-1's switchback: carryover and cell-pool interference are known gaps |
| A | Lydersen, Fagerland & Laake, Stat Med 28 (2009); Lan & DeMets 1983 | Exact conditional tests are conservative; spent alpha falls short of nominal | R-CL48-1's exact test: realised alpha below 0.05/8, recorded |
| vendor doc | EODHD API limits, https://eodhd.com/financial-apis/api-limits | 1,000 requests/min; paid plans from 100,000 calls/day; intraday costs 5 calls; 404s are charged | The binding vendor limit is daily, not per-minute |
| E | — | No source validates "median range / round trip >= 1" as a cross-sectional selector, or a fixed 50/35/15 prior-strength split | Pre-register: does a prior rank LATER passes better than the inert order? |

arith.: 23 passes in ~120,000 scored family cells is ~1.9e-4; a zero arm needs
~15,000 looks before its rule-of-three bound falls below the pool mean, so per-arm
data alone cannot rank the zero arms on any horizon we run. A switchback at
~0.04 passes a sweep needs ~2,200 sweeps a half to see 1.5x at 80% power.

## 3. Reconciliation (code, vault, research)

- **CL-82 + R-A's cost clause.** Code counts every row; the vault rules "cost is
  cells scored"; the literature (sleeping bandits, A) says an unavailable arm
  records nothing. Why they disagree: the fold was written to match the 2026-09-17
  measured table's denominator, before the gate rows and vendor-suffixed refusal
  keys existed in the ledger. Decision: a look is a family cell the budget
  CHARGED; refusals become a per-arm AVAILABILITY count on the plan; the vendor
  suffix is dropped and an unknown interval reads None (counted, never a phantom
  arm).
- **CL-53.** Ruled numbers, unspent. Applying them is conformance. The UU share
  has no lane (L22(b)): held in reserve and reported, never lent — lending it
  would make the applied split 59/41 and not the ruling.
- **CL-48 link 1.** Ruled design; the research's objections (switchback power,
  carryover, exact-test conservatism) were already measured or named in addendum
  764's known gaps. Built as ruled; the gaps are carried, not re-opened.
- **CL-24.** The label is the ruled mechanism (R-CL-30, P-R34); the research
  says the evidenced replacement is a pooled pass-rate prior. Whether a pooled
  prior beats the inert order on OUR record is E — decided by the pre-registered
  temporal test in §5, and dropped if it does not.
- **CL-475.** The row frames throughput as cores. The measurement says the serial
  share is waste (89% of a sweep). The trial-rate question it raises is the same
  question as the budget defect: once a sweep is fast, trials per day are set by
  the budget per sweep times sweeps per day.

## 4. Pre-mortem

Assume the fold failed in a month. Why: (1) merging the phantoms raised the
intraday arms' look counts and the index pushed them out further — prevented by
excluding refusals instead of merging them; (2) the tier caps cut spend 15% and
the circular budget ratcheted the loop down — measured in §5 before adoption;
(3) the pooled prior steered by holdout-informed passes — the prior reads only
pass/fail outcomes of OTHER instruments and orders, never gates; KC4 counts
every trial unchanged.

**A correction of my own, found by routing step 2.** I first read
`prior_order`'s `family=""` as the consumer dropping the family. The function's
own body says otherwise: `family_bar_prior` never reads its `family`, because a
P-R34 label is BAR suitability, and `prior_order` orders instrument cells before
any family is chosen. Not a defect; the plant written for it was replaced
before any code changed. The real absence is a family dimension at all.

## 5. Simulation and own measurement

**Before / after on the live store** (derived from data, 2026-11-02, the plan
HEAD's code and the fold's code would each make from the same 447,805 rows,
computed offline, nothing written): arms 30 -> 15; pool yield per look
0.51e-4 -> 1.94e-4 (the true rate per scored cell); focus unchanged
(equity@1d, forex@1d); the shadow slice 13 -> 26 cells — **the phantom arms had
been taking half of R-A's ruled 10% slice**, so each real intraday arm now gets
2 cells a sweep, not 1.

**CL-24 on our own record** (measured 2026-11-02, EXPLORATORY — run before this
note's criterion was written, and said so): a pooled family prior fitted on the
rows before a cut ranks the later passes within their arm at AUC 0.511 (cut
30%, 16 later passes), 0.600 (cut 50% and 70%, 11). At 11 positives the AUC's
standard error is ~0.15: indistinguishable from the inert order. The criterion
the build registers is therefore prequential and power-sized (30 passes), and
nothing acts until it reads ADOPTED.

**The gate**, `scripts/mc_f07_hunt_allocator.py`, GREEN on seeds 20261016, 7 and
the fresh run day 20261102; every plant RED on its target. Record under the
gate's own name in `artifacts/`.

| Invariant | Healthy (three seeds) | Plant | Plant reading |
|---|---|---|---|
| I1 no phantom arm | 0 | `split_once` (HEAD's parse) | 30 phantom arms |
| I2 a refused arm is not penalised | leave rate 0.48-0.50 vs 0.50-0.52 for the available arm | `count_refusals` (HEAD's fold) | the refused arm leaves focus in 98% of worlds, the available one in 0.7% |
| I3 applying the split moves no spend | spend ratio 1.000, budget 200 -> 200 | `hold_reserve` (UU held unspent) | spend ratio 0.391, budget 200 -> 45 over 60 sweeps |
| I4 the port decides as the ruled gate | 0 disagreements in 400 x 8 phases | `no_test` (apply at materiality) | 5 disagreements |
| I5 the switchback's false WORKS | 0.0055-0.0070 (bound 0.0555), half the sweeps exactly | `no_bound` (point estimate) | 0.331 |
| I6 the family prior's false adoption | 0.000-0.033 (bound 0.05); power at a 4x family 1.0 | `hindsight` (fitted on all rows) | 0.425 |

**What the simulation misses that the research covered (step 13's second
half).** (1) Nonstationarity: a family whose edge decays is not modelled; the
prequential prior uses full history (Garivier & Moulines, A) — a LIMIT, and the
reason the reading is re-taken every sweep. (2) I6's power of 1.0 is on a world
with ~240 passes; our record holds 23, so real power is far lower — exactly why
the prior stays in shadow. (3) The switchback's carryover and cell-pool
interference (Bojinov et al.; Hu & Wager) are not modelled, as in addendum 764.
(4) I3's budget is a miniature of the real estimator, not the estimator: it
shows the direction and the compounding, which is all the reserve decision
needs; the size of the real drift is CL-488's.

## 6. Break-test before adopting (step 14)

- **Reused holdout.** None of the four builds reads a holdout. The family prior
  reads pass/fail outcomes the judge already produced on OTHER cells and only
  orders; I6's `hindsight` plant is the leak, and it is RED.
- **Hindsight labels.** Prequential scoring: every cell is scored by the prior as
  it stood before that cell. The non-prequential form adopts 42.5% of null
  worlds.
- **Small N per cell.** 23 passes over 240 family x arm cells. The prior shrinks
  toward the arm with one pseudo-pass, and acts only at 30 later passes.
- **Uncounted trials.** Nothing adds or removes a trial: caps defer (unmarked,
  next pass), ordering reorders. KC4 counts what runs, as before.
- **Cost differences.** None touched.
- **A settled ruling re-opened.** R-A's index and MVT are untouched (Thompson /
  KL-UCB recorded for CL-77, not adopted). R-CL-14's split is applied as ruled;
  R-F07-1 decides only what the ruling is silent on (an unspendable share).
  R-CL48-1 is built as ruled, its gaps carried. P-R34 / R-CL-30 untouched.
- **A module it duplicates.** `tier_budget.re_rule` is reused, not
  re-implemented; the gate's test is ported and pinned equal, not re-derived;
  `focus_allocator.TIER_SPLIT` and `tier_budget.OPENING_SPLIT` (one ruling, two
  vocabularies) are reconciled by a mapping and the plan keeps its old form.

## 7. Provisional readings (IN FORCE, AWAITING PRESENTATION)

- **R-F07-1** — with no UU lane, the UU share is released first-come to KK/KU,
  never taken from KK's or KU's own share; with a lane it is held. Break test:
  I3 (held: spend 0.391 and the budget collapses; released: 1.000).
- **R-F07-2** — "0.05 spent over the phases' looks" is the gate's Bonferroni
  over 8 phase looks; after the 8th the split holds and a new horizon is a
  ruling. Break test: I4 (the port equals the gate over the gate's horizon);
  beyond the horizon the gate is silent, so this is the conservative reading.
- **R-F07-3** — the switchback runs only while the split differs from 50/35/15,
  over the gate's 2-phase window from the move, read at the first decision
  after it. Break test: I5.

## 8. CL-475 and CL-488 — one ruling, presented, not built

Measured: 89% of a sweep is instrument preparation, most of it for instruments
whose cells the arm cap then defers, plus permanently dead series re-gated every
sweep. Removing that waste (prepare only instruments with a runnable cell; park
a permanent gate refusal) would cut a sweep from ~9 h to ~1-2 h with no worker
pool — and THAT is why it is a ruling: at today's per-sweep budget, five times
the sweeps is up to five times the trials a day, and the budget that bounds them
measures the loop's own output (CL-488). Literature: the marginal trial is cheap
in hurdle terms (doubling N raises the expected-max Sharpe hurdle 3.5%, Bailey &
López de Prado 2014, computed) but no source gives a daily cap (Harvey & Liu
2020: set it by the miss/false-discovery trade). EODHD's binding limit is daily
(100,000 calls; intraday 5 each; 404s charged).

Options for Hussain: (a) the daily trial budget is R-A's own premise — daily arms
at CAPACITY under the 21-bar re-ask floor (~~~550 family cells a day today~~ *(struck
2026-11-02: that was the R-A gate's 2026-09-17 table at 16 families; the live
arm table gives ~1,337, section 9)*),
enforced per DAY, with the waste removed first and no pool; (b) a fixed daily
figure he names; (c) keep the self-measured per-sweep budget (CL-488 stays).
**Recommendation (a)**: it is the premise the ruled R-A Monte Carlo was graded
on, it makes the trial rate independent of speed, and it needs no workers.
Break-test: the throughput figures are measured; the capacity arithmetic is the
R-A gate's; the effect of skipping preparation on the fabric's hand-off (which
reads the gate records preparation writes) is **untested** and would be the
build's first plant.

**Agreement:** the three legs agree on CL-82 (code measured, R-A's words,
sleeping bandits A), on CL-53 (ruled numbers, a spend-neutral reserve rule the
miniature budget forces), and on R-CL48-1 (built as ruled; the literature's
objections are the gaps 764 already carried). They DISAGREE on CL-24: the
literature (A) says a pooled prior is the right form, our record (D) says it
carries no measurable information yet — so it is built in shadow behind a
registered criterion, and the stamp label's coverage is not extended because no
leg validates it. On CL-475 the measurement overturns the row's premise
(throughput is waste, not cores), and the remaining question is a number:
Hussain's.

## 9. CL-475 and CL-488 — RULED (R-CL475-1, addendum 1024), built

**The ruling, verbatim:** *"yes"* (option (a)). As 1024 reads it:
- (i) the trial budget is DAILY, equal to the daily arms at capacity under the 21-bar re-ask floor, derived by the R-A gate's arithmetic from the live arm table and restated each day;
- (ii) the preparation waste is removed first, and the fabric hand-off is the first plant;
- (iii) no worker pool;
- (iv) the vendor budget is EODHD's daily limit, with F14's fetch memory the one owner of pauses;
- (v) R-A's 10% slice and 50/35/15 are unchanged.

**The figure, corrected.** The ~550 presented was the gate's measured table of 2026-09-17 (`data/loop_state/hunt_arm_rates_measured.json`). Its daily arms at 16 families summed crypto@1d 424 + fx@1d 60 + equity@1d 83 = 567. The live arm table at the loop's 22 effects (plan tick 289, 2026-11-02) gives 1,336.8:
- equity@1d 563 × 22 / 21 = 589.8
- crypto@1d 556 × 22 / 21 = 582.5
- forex@1d 157 × 22 / 21 = 164.5

The equity universe grew from 109 to 563 names after September. The correction went to the assistant before any code landed, and is recorded under 1024 (9d8bd39b). The formula is the ruling, and the plan restates the figure at every sweep with its terms.

### 9.1 Route (R4), before building

1. **Our data.** Sweep 288 in `data/loop_state/bg_progress.jsonl`, seq-ordered: 928 rows (215 family cells, 713 instrument-level refusals). The queue walks symbol by symbol through five intervals; the newest plan queues 556 / 563 / 157 instruments per arm. That is ~6,380 instrument-intervals a sweep, ~5,100 of them intraday, where every intraday arm runs ONE cell.
2. **Docstrings.** `prepare_instrument`: *"it does not touch the budget"*. Preparation runs before the cap is consulted.
4. **Consumers of preparation.** Three, each read:
   - `premium_stage.observe` registers each hold screen *"once per instrument, ever"*, and `sweep_end` groups the members OBSERVED this sweep into a once-ever bucket verdict. Skipping a daily instrument would change what a once-ever verdict is judged on, so the daily interval is ALWAYS prepared.
   - The data-gate file `bg_data_gate.json`, read by `handoff.gate_finding`, `failure_learning` and the emitter.
   - The parked-cell store and the fetch memory. A skipped instrument is neither parked again nor refreshed. Its last record stands, which is the deferred cell's own rule ("not marked: next pass").
5. **The store.** `_GATE_RECORDS` is a process global, rewritten whole to the file. After a restart the file held only what the new process had prepared. That was invisible while everything was prepared every sweep, and it would surface as "gate: unmeasured" in the hand-off once preparation is skipped. This is the plant 1024 (ii) named.

### 9.2 Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| A | Amdahl 1967; Blumofe & Leiserson, JACM 46 (1999) | speedup is bounded by the serial share | remove the thrown-away serial work before adding workers (ruling (iii)) |
| A | Bailey & López de Prado 2014, the deflated Sharpe | the expected-max hurdle grows with the CUMULATIVE trial count N | computed with their expected-maximum formula: at a cumulative 100,000 trials, doubling N raises the hurdle 3.4%, and a pool 1,337/450 = 2.97 times larger raises it 5.3%. The daily rate moves only how fast N grows; every trial is still registered in the trial pool, so none is uncounted |
| B | `scripts/mc_hunt_allocation.py` (R-A, addendum 289) | the daily arms saturate at capacity; the budget is per day | the day budget's arithmetic, taken from its own table's rule |
| B, the other way | Breck et al., "Data Validation for Machine Learning", MLSys 2019 | validate every batch, because drift is caught only where data is re-checked | answered: the daily interval is re-gated every sweep; an intraday series is re-gated whenever its arm can use it; a verdict's AGE is now on its record (`gated_on`), so a reader can see how old it is |
| D | this section's measurements and gate | below | — |

### 9.3 Reconciliation

The code (a budget that measured its own capped output), the vault (CL-475 framed as cores) and the research (a serial share, a per-day premise) agree once the waste is named. The one disagreement was mine: the figure presented. It is corrected above, and the ruling's formula governs.

### 9.4 Simulation and measurement: `scripts/mc_cl475_daily_budget.py`

The invariants were written before the first run; the gate is GREEN on seeds 20261024, 11 and 20261102.

| Invariant | What it checks | Result | Plant(s) |
|---|---|---|---|
| I1 (the FIRST plant) | hand-off over the file a skipping loop writes, across restarts | 120 worlds: 0 wrong states, 0 unmeasured, 0 wrong `gated_on` | `no_carry` RED; `stamp_all` RED |
| I2 | the day budget is a function of the arm table alone | one budget, 1,337, at four throughputs | `sweep_mode` RED |
| I3 | a day of 4–8 sweeps with the shadow rotation moving | charged 1,331 of 1,337; no arm over capacity | `per_arm_only` RED |
| I4 | the cells a skipping sweep RUNS equal a preparing sweep's | 150 worlds: 0 differ; 0 daily skipped | `skip_quota` RED; `skip_daily` RED |
| I5 | the waste, on tick 288's shape | 6,380 → 1,290 preparations (79.8% fewer) | — |

**The gate was wrong about itself once.** Its first I1 plant, `stale_wins` (the file carried in OVER the sweep's measurements), never fired. The loop writes the file from the same records mid-sweep and at the end, so the file is never older than the process: the plant described no reachable failure. It was replaced by `stamp_all` before any result was used. The RED record of that first run is kept beside the GREEN one in the gate's artifacts folder.

### 9.5 Break-test before adopting

- **Reused holdout:** none; nothing here selects on returns.
- **Hindsight labels:** none.
- **Small N per cell:** not applicable.
- **Uncounted trials:** the budget raises trials a day; every one is registered in the trial pool as before, and the hurdle cost is computed above.
- **Cost differences:** vendor calls FALL. A skipped intraday preparation is a refresh not asked, at 5 calls each, against EODHD's daily 100,000.
- **A settled ruling re-opened:** R-A's shares, its 10% slice, water-filling and R-CL-14's 50/35/15 are untouched. The 21 F07 tests and the 6 planted-arm tests pass unchanged.
- **An existing module duplicated:** the inventory found none; the build reuses `capacity_per_arm`, `water_fill`, `is_charged` and `arm_of_cell_key`.

### 9.6 Known limits, carried

- The wall-clock saving is not measured until a release carrying this code runs. The preparation count is measured (I5), the hours are not.
- Daily-interval preparation stays whole, by the premium stage's once-ever rule. That includes daily series the gate refuses every sweep, about 201 of a sweep's 713 refusal rows. That is the ruled knock-again (F03's parked cells are asked again every sweep; F14's fetch memory decides when the vendor is asked), so it is a cost of a ruled mechanism, not a defect. Its time is not measured, and no fault claim is made without that measurement (R4).
- On the adoption day, plans written by the old code carry no progress offset, so that one day's earlier spend is read from the sweep-end rows. `spent_on_day` says so on the plan.

**Agreement:** the three legs agree. The measurement shows the serial share is waste (A: Amdahl), the ruled premise is per day at capacity (B: the R-A gate), and the gate shows the skip changes no cell that runs and no hand-off state (D). The one leg arguing the other way (B: Breck et al.) is met by keeping the daily interval whole and putting each verdict's age on its record.
