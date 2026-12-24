# R-CL1565-6 — Step 1: pre-registration of simulation 6, MINED (computer-generated) rules on the CL-1565 panel, every configuration counted, the existing judge run beside it

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE),
under Hussain's direction of 2026-12-23 (ledger addendum 1958, part 1): "A11 tests
reinforcement-learning agents and mined rules, each configuration counted and
recorded as a trial, with the existing judge run and reported as the comparator,
paper only, nothing live without him, and heavy runs scheduled off-peak."
RESEARCH ONLY: committed BEFORE the gate `scripts/mc_cl1565_mined_rules.py` is
written. Nothing is admitted, nothing reaches paper from this note, and the judge
is unchanged. Survey `research/R-CL1565-algo-ml-family-set-survey.md` §4.5 (the
generation leg) and §5 (DEFER, with the A evidence against).*

## 0. The question and why

The A-graded evidence read in the survey is AGAINST mined rules after costs:
Sullivan, Timmermann & White 1999 (7,846 rules, in-sample p < 0.002, *"scant
evidence"* out of sample), Allen & Karjalainen 1999 (genetic programming, no
excess return over buy-and-hold after costs), Bajgrowicz & Scaillet 2012 (5-35 bps
one-way erases it), and Wei et al. 2024 on CRYPTO net of Binance costs (one of the
top 15 rules survives). **Falsifiable expectation:** the mined arms are WORSE than,
or at best EQUIVALENT to, the best pre-registered family B on the test span, and
the in-sample winner's fit Sharpe overstates its test Sharpe. Hussain asked for the
test anyway (addendum 1958); this note makes it honest: every configuration is
enumerated and counted, and the existing judge (KC4's SPA) is run beside the panel
statistic so the two readings can be compared.

**A second question this simulation answers, for the exploratory paper lane
(addendum 1958 part 2).** For each series the judge's own p-value is recorded for
the mined winner, so the panel shows whether the luck correction PREDICTS the test
outcome: do mined winners that fail SPA do worse on the test span than those that
pass? That is the measured input the lane's "bar replacing the luck correction"
needs, and it is read here, not argued.

## 1. Objects

- **Panel, spans, costs, families, B:** exactly `R-CL1565-5` §1-§3 as built at
  273c405a8 (1,038 series; fit = first 2/3 of development, test = last 1/3; the
  HOLDOUT IS NOT READ and no reservation is written; registry round-trip cost,
  else the same-kind registered median on the run day). B = the pre-registered
  family with the best fit net Sharpe, as simulations 1-5.
- **Charge:** `mc_cl1565_weighted_ensemble._charge`, `r_t·p_{t−1} − (c/2)·|p_t −
  p_{t−1}|` (CL-361 ruled), long-only positions in {0, 1}.
- **The grammar G (chosen a priori; stateless, causal: each uses closes through
  bar t only, decided at t's close and held for t+1's return, the families' own
  timing):** 51 primitives in six groups —
  - MA: SMA_f > SMA_s, f ∈ {1, 5, 10, 20}, s ∈ {50, 100, 150, 200} (16; a subset
    of STW's moving-average universe);
  - MOM: close_t / close_{t−k} − 1 > x, k ∈ {20, 60, 120, 250}, x ∈ {0, 0.05} (8);
  - CHN: close_t ≥ (1 − b)·max(close_{t−n..t−1}), n ∈ {20, 50, 100, 250},
    b ∈ {0, 0.05} (8; STW's channel/breakout, stateless form);
  - REV: close_t < (1 − x)·SMA_n, n ∈ {5, 20, 50}, x ∈ {0.02, 0.05, 0.10} (9);
  - RSI: RSI_n < 10 or < 30, RSI_n > 50 or > 70, n ∈ {2, 14} (8; Wilder's RSI on
    closes, simple-average form);
  - VOL: sd_20 < sd_250, sd_60 < sd_250 of log returns (2).

  Rules = each primitive (51), its negation (51), AND of two primitives from
  DIFFERENT groups (1,034), OR of the same pairs (1,034): **K = 2,170
  configurations**, every one evaluated on every series and counted. Bars before a
  primitive's window is full read 0 (flat).

## 2. Arms (chosen a priori, all counted)

- **MS — mined, per series (STW / Bajgrowicz–Scaillet design):** the rule of G
  with the best FIT net Sharpe on that series (ties to the lower index), held on
  the test span. In-arm trials: 2,170 per series, recorded.
- **MQ — mined, pooled across the panel, calendar-causal:** for series j, the rule
  with the best pooled score over every panel series' FIT-span bars dated in
  calendar years strictly before the year of j's first test date. Score = mean /
  sd of the vol-scaled net `net_t / sd60_{t−1}` (sd60 of log returns through
  t−1, so the scaling is causal and no one high-volatility series dominates).
  Why calendar-causal: development boundaries are per-series fractions, so one
  series' fit span overlaps another's test span in calendar time; pooling without
  the cutoff would read the future. A series whose test year has no earlier pooled
  year falls back to B and is counted as a zero difference, named in the record.
- **MG — genetic programming per series (Allen & Karjalainen's procedure, a
  fixed budget):** trees over G's 51 primitives with AND / OR / NOT, depth ≤ 4,
  population 100, 10 generations, tournament 3, crossover 0.5, mutation 0.2
  (DEAP defaults for `eaSimple`'s probabilities; budget chosen a priori so the
  run fits one off-peak night); fitness = net Sharpe on the first 2/3 of the fit
  span; the best individual of each generation is scored on the last 1/3 of the
  fit span (AK's selection period) and the best of those is held on the test span.
  3 runs per series (seeds 1, 2, 3 + the series index); the run with the best
  selection-period Sharpe is taken. In-arm trials: every evaluated individual,
  counted (about 3 × 1,100 per series), recorded.

**The judge, beside the statistic (the comparator addendum 1958 asks for).** For
MS on each series: `hansen_spa.spa_candidate_test` (KC4's ruled method, the
vectorised form pinned equal to `spa_test` by `tests/test_cl219_cross_rule_kc4.py`)
on the TEST span, candidate = MS's rule, pool = the other 2,169 rules of G,
benchmark = B, block length `KC4_BLOCK_LENGTH`, seed `KC4_SEED`, **1,000
resamples** (not the ruled 10,000: chosen a priori for run time, a disclosed
deviation; the reading is "would the judge's method admit it", reported, never a
KC4 verdict). Pass = p_candidate ≤ `KC4_SIGNIFICANCE_LEVEL`.

## 3. Statistic and verdict

As `R-CL1565-5` §4-§5: d_i = Sharpe_test(arm) − Sharpe_test(B); mean; Kish design
effect from the measured ρ̄ of the (arm − B) daily test streams (4,000 seeded
pairs, ≥ 250 shared dates); per-kind means. One change:

- **the bar is |t_adj| ≥ 2.94**: Bonferroni two-sided 0.05 over the panel
  programme's **15 arms** — 8 in R-CL1565-5, ML and MRF in R-CL1565-4, MS, MQ and
  MG here, and **2 reserved now for simulation 7 (RL agents)**, which must
  pre-register no more than 2 arms or re-state this bar in a dated note before it
  runs. (z for 0.025/15 = 2.935, scipy `norm.isf`.)

Readings, fixed: ADDS EDGE (t_adj ≥ 2.94 and mean > 0 in ≥ 3 kinds with ≥ 20
series), WORSE (t_adj ≤ −2.94), EQUIVALENT (|t_adj| < 2.94 and |mean| + 2 se_adj ≤
0.10), INCONCLUSIVE otherwise.

**A second, labelled reading (addendum 1958's "overlook the luck problem").**
Each arm is also reported against the UNCORRECTED one-sided bar t_adj ≥ 1.645,
labelled `EXPLORATORY — NOT EDGE`. It decides nothing here: until Hussain rules
the exploratory paper lane, candidates reach paper only by the existing gates. It
is recorded so the lane note can see what an uncorrected bar would have let
through.

**The judge cross-tab (MS only).** Series split by SPA pass / fail; for each
group: n, mean d_i, mean (fit Sharpe − test Sharpe) of the mined winner (the
overstatement), and the share of series where the winner's test Sharpe > 0.
Reported, not gated. The lane's question is whether "fail" series do worse than
"pass" series; the difference of means and its i.i.d. se are reported, with the
caveat that the split is not randomised.

**Power (survey §10):** MDE 0.10 at 80% ⇒ se_adj ≤ 0.10 / (2.94 + 0.84) = 0.026.
N = 1,038; ρ̄ is measured and reported. Where se_adj exceeds 0.026 the reading can
only be WORSE, ADDS EDGE or INCONCLUSIVE, never EQUIVALENT (which the fixed rule
already enforces through its margin).

## 4. The gate: planted worlds first (seeded)

Worlds of 2,000 bars, log returns with sd 0.01, cost 2.5 bps round trip (sims
1-4's low cost):
- **E-world:** one primitive of G (MOM k = 60, x = 0, chosen a priori) carries
  edge: returns have drift +0.0015 on bars where that primitive was 1 at t−1, and
  −0.0005 where it was 0 (a planted rule the miner should find).
- **N-world:** i.i.d. returns, no edge; the families and G have none.

Invariants:
- **K1 (the miner finds a planted rule):** in E-worlds MS's chosen rule contains
  the planted primitive (alone, or in an AND / OR) in ≥ 80% of 30 worlds.
- **K2 (snooping shows in-sample):** in N-worlds, mean (fit Sharpe − test Sharpe)
  of MS's winner > 0 with t ≥ 3 over 100 worlds — the in-sample overstatement the
  literature predicts must be visible, or the harness cannot see snooping.
- **K3 (the judge controls size):** in N-worlds, the share of SPA passes for MS's
  winner on the test span ≤ 0.05 + 3 binomial se (100 worlds, 300 resamples).
- **K4 (causality):** replacing every return after t0 leaves every arm's
  positions through t0 unchanged (MS, MQ on a two-series synthetic panel, MG).
- **K5 (charge identity):** net = gross − (c/2)·Σ|Δp|, to 1e-12.
- **K6 (counting):** the record carries K = 2,170 for MS / MQ and MG's evaluation
  count per series, and the count equals the number of nets computed.

**Plants (each RED):** `--plant-lookahead` (primitives read close_{t+1}: K4 RED),
`--plant-uncounted` (SPA pool = the winner alone, the uncounted search: K3 RED),
`--plant-cost-free` (arms charged nothing: K5 RED), `--plant-calendar-leak` (MQ
pools every fit bar regardless of date: K4 RED on the two-series panel).

## 5. Break-test before running (addendum 411)

- **Reused holdout:** none read (R-CL1565-5 §2); MG's selection period is inside
  the fit span; the test span has been read before by simulations 1-5 (validate
  span), disclosed: it is the programme's common development test span, never
  the holdout.
- **Hindsight labels:** none; rules are causal (K4); MQ's pooled choice uses
  calendar years before the series' test (K4's leak plant).
- **Small N per cell:** a primitive whose window is never full on a series reads
  flat; series with fewer than 1,000 fit bars are named in the record.
- **Uncounted trials:** every configuration counted (K6) and the judge runs over
  the full pool; the 15-arm bar counts the arms.
- **Cost differences:** every arm is charged the series' cost; a zero-cost
  sensitivity is reported, never read as the result.
- **A settled ruling it re-opens:** none. The KC4 method and level are used as
  ruled; the resample count is a disclosed reporting deviation, not a judge change.
- **An existing module it duplicates:** `capability_inventory --check` for
  "mined", "genetic", "grammar", "rule universe" run before the gate is written
  (recorded in the gate's run record); the families (`scripts/loop_background.py`
  EFFECTS) are a curated set, not a mined one.

## 6. Determinism and compute

One seed (20261223) for worlds and pairs; MG's seeds as §2; `--run-on` recorded;
no clock in any path. Heavy run (MG over 1,038 series) is scheduled for the
off-peak hours, as addendum 1958 directs, with `--workers` stated in the record.

## Dated note, 2026-12-23 (session A11), BEFORE the gate is written or any world is run: K3 has no bite for its uncounted plant, so K3b is added

Found by reading §4 against §2 while designing the gate, not from any run. K3
runs SPA on the TEST span for a winner chosen on the FIT span, so on the test
span the winner is an unselected rule: its size is controlled even with no pool,
and `--plant-uncounted` (pool = one rule) cannot turn K3 RED. §4's prediction
that it would is wrong. Added, not substituted (K3 stays as written):

- **K3b (the judge counts the search where it happened):** in N-worlds, SPA on
  the FIT span with candidate = MS's winner and pool = the other 2,169 rules;
  the pass share ≤ 0.05 + 3 binomial se (100 worlds, 300 resamples).
  `--plant-uncounted` (pool = the second-best fit rule alone) must turn **K3b**
  RED; K3 is reported under the plant, not gated.

Two details fixed now, before the gate: in the WORLDS the SPA benchmark is cash
(the method's stated default, `hansen_spa.spa_test`), because the worlds carry
no family set; on the real panel it is B as §2 says. The zero-cost sensitivity
(§5) is computed for MS and B only (MQ and MG are not re-run at zero cost).

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

Gate `scripts/mc_cl1565_mined_rules.py` at e29ff0c07, seed 20261223, 10 workers.
Records: `research/data/R-CL1565-6/planted_first_run_e29ff0c07.json`,
`research/data/R-CL1565-6/plants_first_run_e29ff0c07.json`.

**Planted gate: NOT GREEN — K1 RED.**
- **K1 RED:** in 30 E-worlds, MS's winner contains the planted MOM60 primitive in
  **30%** of worlds (bar 80%). The planted rule's Sharpe over a whole world is
  about 2.3 (seed 6, checked while debugging the harness, disclosed in the gate
  commit), but on a 1,000-bar fit span its sampling se is about 0.5, and the best
  of 2,170 rules on noise reaches a fit Sharpe near it.
- **K2 OK:** in 100 N-worlds the winner's fit Sharpe exceeds its test Sharpe by
  **1.29** on average (t 17.4): the snooping the literature describes is visible
  and large.
- **K3 OK** (test-span SPA pass share 0.00); **K3b OK** (fit-span SPA with the full
  pool, 0.02); **K4 OK** (rules, MG and MQ causal); **K5 OK** (max error 0.0);
  **K6 OK** (K = 2,170 counted).

**Plants: all four RED** — lookahead K4 (rules through t0 move), uncounted K3b
(fit-span pass share **0.72** with a one-rule pool, against 0.02 with the counted
pool; K3 under the plant 0.01, as the dated note predicted), cost-free K5, and
calendar-leak K4 (MQ's choice moves).

**What K1 RED means, stated before the real run, not after.** It is a finding
about the procedure, not a defect to tune away (the gate is not changed): **a
per-series search over 2,170 rules on a few years of daily data cannot reliably
find even a strong planted rule**, because its own noise ceiling (K2) is about as
high as the signal. On the real panel MS therefore has low power to add edge even
where an edge exists in G; a WORSE or INCONCLUSIVE reading is the expected one,
and an ADDS EDGE reading would be surprising. MQ (pooled across 1,038 series)
does not have this limit in the same way, because its search is scored on far
more bars; MG searches a larger space with the same per-series data, so it shares
MS's limit. And K3b's 0.02 against the plant's 0.72 is the measured value of
counting the search: without the pool, 72% of noise winners pass the judge's
method.

## The real panel measurement, 2026-12-23 (A11) — read once, the verdict by the fixed rule (§3)

Gate e29ff0c07 (planted NOT GREEN on K1, recorded 3924bbe76 before this run).
`--real --run-on 2026-12-23`, live cache, 10 workers, 1,000 SPA resamples. Record
`artifacts/cl1565_sim6/real_2026-12-23.json`. N = 1,038, none skipped, no MQ fallback.
Trials counted: 2,170 rules per series (MS), 2,170 pooled (MQ), 2,178,043 GP
evaluations in all (MG).

| arm | mean d (Sharpe vs B) | ρ̄ | se_adj | t_adj | kind means CC / FX / NONUS / US | reading (bar 2.94) | uncorrected 1.645 |
|---|---|---|---|---|---|---|---|
| MS (per series) | −0.018 | 0.008 | 0.051 | −0.35 | −0.03 / +0.08 / +0.02 / −0.04 | **INCONCLUSIVE** | below |
| MQ (pooled, calendar-causal) | +0.080 | 0.058 | 0.133 | +0.60 | −0.27 / −0.07 / +0.19 / +0.18 | **INCONCLUSIVE** | below |
| MG (genetic programming) | +0.035 | 0.005 | 0.043 | +0.81 | +0.03 / +0.11 / +0.02 / +0.02 | **INCONCLUSIVE** | below |

No arm is EQUIVALENT under the fixed rule, because |mean| + 2 se_adj exceeds 0.10 for
each; no arm is ADDS EDGE or WORSE. **None clears even the uncorrected bar**: the
exploratory paper lane, had it existed, would have admitted none of the three
arms on this evidence. MQ's pooled winner is mostly one rule ("MA20>200 OR
REV5x0.05", 465 series), with a ρ̄ seven times MS's: one rule across the panel,
so a design effect of 61 and an se of 0.13 — the panel cannot resolve it.

**The judge, beside the statistic.** The MS winner's median FIT Sharpe is 0.75. Its
fit Sharpe overstated its test Sharpe by 0.68 on average, the snooping that K2
measured in the worlds (1.29 there). KC4's method on the test span, over the full
2,169-rule pool, passed **2 of 1,038** series: MXNZAR.FOREX ("NOT CHN20b0.0") and
SUPER-USD.CC ("REV5x0.1"), both with positive test Sharpe. MXNZAR is a
research-only instrument with no live route (G26). The cross-tab (pass n 2, fail
n 1,036) is too thin to say whether the luck correction predicts the test outcome;
reported, not read.

**Zero-cost sensitivity (MS only):** mean +0.029, t_adj 0.54. Costs do not explain
the null.

**Reading.** The literature's prediction held (survey §4.5: STW, Allen &
Karjalainen, Bajgrowicz & Scaillet, Wei et al.). On this panel, mined rules add
nothing measurable over the best pre-registered family, and the per-series search
cannot recover even a planted strong rule (K1). **Nothing is recommended for
admission.**

**Simulation leg:** scripts/mc_cl1565_mined_rules.py

**Agreement:** the three legs agree. The literature (four A sources against mined rules after costs, survey §4.5), the planted gate (K1: the per-series search cannot find even a strong planted rule; K2: a 1.29 fit-over-test overstatement on noise) and the real panel (all three arms INCONCLUSIVE, none past the uncorrected bar, a 0.68 overstatement) all say mined rules add nothing measurable over the pre-registered families. They DISAGREE only on MQ: pooling across the panel removes the per-series noise ceiling in principle, but the pooled winner is one rule across correlated series (DE 61), so the panel cannot resolve it either way.

### Graded sources this note stands on (grade first; each read in full, survey leg of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Sullivan, Timmermann & White 1999, Journal of Finance 54(5), doi 10.1111/0022-1082.00163 | full text, survey §4.5 |
| A | Allen & Karjalainen 1999, Journal of Financial Economics 51, doi 10.1016/S0304-405X(98)00052-X | full text, survey §4.5 |
| A | Bajgrowicz & Scaillet 2012, Journal of Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| B | Kakushadze 2016, "101 Formulaic Alphas", arXiv 1601.00991 (WorldQuant, whose production alphas these are) | full text, survey §4.5 |
