# R-CL1565-8 — Step 1: pre-registration of simulation 7, REINFORCEMENT-LEARNING agents on the CL-1565 panel, every configuration and seed counted, the existing judge's bar beside an uncorrected reading

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE),
under Hussain's direction of 2026-12-23 (ledger addendum 1958, part 1). RESEARCH
ONLY: committed BEFORE the gate `scripts/mc_cl1565_rl_agents.py` is written.
Nothing is admitted, nothing reaches paper from this note, and the judge is
unchanged. Survey `research/R-CL1565-algo-ml-family-set-survey.md` §4.3 (the RL
leg: no source meets pre-registered OOS + costs + seeds + snooping control; where
a study comes close the edge shrinks to the simple baseline) and §5 (DEFER).*

## 0. The question and why

Does an RL agent trading one series long-only, trained only on that series' or
the panel's past, beat the best pre-registered family B on the test span, net of
the series' registered cost? **Falsifiable expectation (survey §4.3):** no —
WORSE or INCONCLUSIVE, with large seed-to-seed variance (Henderson et al., A).
Two arms, the number simulation 6 reserved (R-CL1565-6 §3): one cheap tabular
agent per series, one deep agent pooled across the panel.

## 1. Objects

- **Panel, spans, costs, B, charge:** exactly as R-CL1565-6 §1 (R-CL1565-5's
  1,038-series panel at 273c405a8; fit = first 2/3 of development, test = last
  1/3; the HOLDOUT IS NOT READ; registry cost else same-kind median; B = best fit
  family; `s1._charge`, positions in [0, 1], long-only).
- **Actions:** {flat, long}, decided at bar t's close, held for t+1 (the
  families' timing). **Reward** = the charged net of bar t+1 for the action taken
  at t (cost on every change of position), divided by sd60 of log returns through
  t (causal vol scaling, as MQ in simulation 6), so series of different
  volatility give comparable rewards.

## 2. Arms (chosen a priori, all counted)

- **QT — tabular Q-learning, per series.** State = (sign of the 1-, 5- and 20-bar
  log return, the tercile of sd20 against the FIT span's sd20 terciles, current
  position): 48 states. α = 0.05, γ = 0.9, ε = 0.1 greedy, 20 passes over the fit
  span, Q initialised to 0 (textbook defaults, Sutton & Barto ch. 6; chosen a
  priori, untuned). **5 seeds** per series; the test position is the MEAN of the 5
  greedy policies' positions (fractional, charged as such). Trials counted: 1
  configuration × 5 seeds per series.
- **PPO — proximal policy optimisation, pooled, calendar-causal.**
  `stable_baselines3.PPO`, `MlpPolicy`, the library's default hyperparameters
  (the least-tuned choice). Observation = the last 20 vol-scaled log returns and
  the current position (21 numbers). One model per test year Y present in the
  panel, trained only on panel fit-span bars dated in years before Y (the
  calendar cutoff of simulation 6's MQ, for the same reason); episodes are 252-bar
  segments drawn from those bars; **200,000 timesteps** per model (a priori, so
  the whole arm fits one off-peak night on this machine); **3 seeds** per model;
  a series' test position = the mean of the 3 seeds' greedy actions. Trials
  counted: 1 configuration × 3 seeds × the number of test years.

Every model's seed, timesteps, training-bar count and test years are written to
the record. **Seed variance is reported** (Henderson et al.): for each series,
the sd across seeds of the single-seed test Sharpe.

## 3. Statistic and verdict

As R-CL1565-6 §3: d_i = Sharpe_test(arm) − Sharpe_test(B); Kish design effect from
the measured ρ̄; per-kind means; **bar |t_adj| ≥ 2.94** (Bonferroni two-sided 0.05
over the programme's 15 arms, of which QT and PPO are the two reserved).
Readings ADDS EDGE / WORSE / EQUIVALENT / INCONCLUSIVE as fixed there; the
uncorrected one-sided t_adj ≥ 1.645 reading is reported, labelled `EXPLORATORY —
NOT EDGE`, and decides nothing (addendum 1958 part 2 is unruled).

## 4. The gate: planted worlds first (seeded)

Worlds of 2,000 bars after a 252-bar warm-up, sd 0.01, cost 2.5 bps round trip:
- **E-world:** drift +0.0015 on bars after the 20-bar return was positive AND
  sd20 was in its lower two terciles, else −0.0005 (an edge QT's state can see).
- **N-world:** i.i.d., no edge.

Invariants:
- **K1 (QT learns a planted edge):** over 30 E-worlds, QT's test Sharpe > 0 with
  t ≥ 2.
- **K1b (PPO learns a planted edge):** on a planted panel of 20 E-world series
  (one cutoff year, 50,000 timesteps, 3 seeds), PPO's mean test Sharpe > 0 on at
  least 2 of 3 seeds. Reported with its seed spread.
- **K2 (size):** over 150 N-worlds, the share with QT's one-sided paired t ≥
  1.645 against always-flat ≤ 0.05 + 3 binomial se.
- **K3 (causality):** QT's positions through t0 are unchanged when every return
  after t0 is replaced; PPO's training-bar selector returns no bar dated in or
  after the cutoff year.
- **K4 (charge identity):** net = gross − (c/2)·Σ|Δp| to 1e-12.
- **K5 (counting):** the record's trial counts equal the number of trained
  policies.

**Plants (each RED):** `--plant-lookahead` (QT's state reads r_{t+1}: K3 RED),
`--plant-calendar-leak` (the PPO selector ignores the cutoff: K3 RED),
`--plant-cost-free` (no charge: K4 RED).

## 5. Break-test before running (addendum 411)

- **Reused holdout:** none read. The test span is the programme's common
  development test span, read by simulations 1-6 (disclosed).
- **Hindsight labels:** none; QT's tercile edges come from the fit span only;
  PPO trains on bars dated before the test year (K3, leak plant).
- **Small N per cell:** a QT state never visited in fit keeps Q = 0 and acts flat
  (argmax tie to flat, stated); series with under 1,000 fit bars are named.
- **Uncounted trials:** seeds and models counted (K5); arms in the 15-arm bar.
- **Cost differences:** reward and test both charged the series' cost.
- **A settled ruling it re-opens:** none.
- **An existing module it duplicates:** `capability_inventory --check` for
  "reinforcement" and "q-learning" found no module (2026-12-23, recorded in
  R-CL1565-6's session); `stable_baselines3` and `gymnasium` are installed
  libraries, used, not re-written.

## 6. Determinism and compute

Seeds: worlds 20261223; QT seeds 1-5 + 1000 × series index; PPO seeds 1-3 + 100 ×
test year; `torch` threads fixed at 1 per worker; `--run-on` recorded; no clock in
any path. PPO's training runs off-peak (addendum 1958), with `--workers` stated.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

Gate `scripts/mc_cl1565_rl_agents.py` at 02ffffd2b, seed 20261223, 8 workers.
Records `research/data/R-CL1565-8/planted_first_run_02ffffd2b.json` and
`plants_first_run_02ffffd2b.json`.

**Planted gate GREEN:** K1 QT's test Sharpe in 30 E-worlds 0.40, t 2.47; K1b PPO on
the 20-series planted panel, mean test Sharpe by seed 0.03 / 0.24 / 0.23 (positive
on 3 of 3 — note the seed spread, Henderson et al.'s point); K2 QT's null rejection
0.033 over 150 N-worlds; K3, K4, K5 OK.

**Plants: two of three RED** (calendar-leak K3, cost-free K4). **`--plant-lookahead`
is NOT RED — a gate defect, found by running it.** K3 replaces returns after ONE cut
bar t0 and compares positions through t0; under the plant only the state AT t0
reads the replaced return, and a replacement of the same sign leaves the action
unchanged, so the check has about even odds of missing a look-ahead.

**Correction, made in a dated commit before any real series is read (the sim 2
K4 precedent, 77f40d8ee):** K3's QT check is run at **20 cut bars** spread evenly
over the test span (each cut replaces every return after it), and passes only if
positions through every cut are unchanged. Nothing else in the gate changes; the
plants and K1-K5 are re-run and recorded beside the first run.

### Re-run after the K3 fix, 2026-12-23 (A11) — gate 3eb80f116, before any real series is read

Records `research/data/R-CL1565-8/planted_rerun_3eb80f116.json`,
`plants_rerun_3eb80f116.json`. **Planted GREEN** (K1-K5 as the first run; K3 now
20 cuts, OK). **All three plants RED**: lookahead K3 (positions move at a cut),
calendar-leak K3, cost-free K4. The real run follows on this gate.

## The real panel measurement, 2026-12-23/24 (A11) — read once, the verdict by the fixed rule (§3)

Gate 3eb80f116 (planted GREEN, plants RED, recorded 3f57e3f82 before this run).
`--real --run-on 2026-12-23`, live cache, 10 workers. Record
`artifacts/cl1565_sim7/real_2026-12-23.json`. N = 1,038, none skipped, no PPO
fallback. Trials counted: QT 1 configuration × 5 seeds on each of 1,038 series; PPO
1 configuration × 3 seeds × 18 test-year models = 54 models trained, 200,000
timesteps each.

| arm | mean d (Sharpe vs B) | ρ̄ | DE | se_adj | t_adj | kind means CC / FX / NONUS / US | reading (bar 2.94) | uncorrected 1.645 |
|---|---|---|---|---|---|---|---|---|
| QT (tabular, per series) | −0.403 | 0.041 | 43.4 | 0.125 | −3.23 | −0.45 / −0.33 / −0.43 / −0.41 | **WORSE** | below |
| PPO (pooled, calendar-causal) | −0.001 | 0.068 | 72.0 | 0.166 | −0.01 | −0.52 / −0.14 / +0.12 / +0.13 | **INCONCLUSIVE** | below |

**Seed variance (Henderson et al.):** the median, across series, of the sd of the
single-seed test Sharpe is **0.30** for QT and **0.16** for PPO. One seed's result
would have moved by about that much, which is as large as most effects this
programme has measured.

**Reading.** The survey's expectation held (§4.3). The tabular agent loses to the
best pre-registered family in every kind of instrument, by about 0.4 Sharpe. The
pooled deep agent is indistinguishable from it on average. Its kinds split
(crypto −0.52, US equities +0.13), but its ρ̄ makes the panel too correlated to
resolve that split. Neither clears the uncorrected bar. **Nothing is recommended
for admission.**

**Simulation leg:** scripts/mc_cl1565_rl_agents.py

**Agreement:** the three legs agree. The literature (no RL trading study meets pre-registered OOS, costs, seeds and a snooping control; where one comes close, the edge shrinks to the baseline, survey §4.3), the planted gate (both agents can learn a strong planted edge, K1 and K1b, with a wide seed spread) and the real panel (QT WORSE by 0.40, PPO INCONCLUSIVE at −0.001, neither past the uncorrected bar) all say RL adds no edge over the pre-registered families on this panel. They DISAGREE on nothing measured. The one open point, PPO's per-kind split (crypto −0.52, US +0.13), cannot be resolved at DE 72 and is not read.

### Graded sources this note stands on (grade first; each read in full, survey leg of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Henderson et al., "Deep Reinforcement Learning that Matters", arXiv 1709.06560v3 (seed variance; replicated by Agarwal et al.) | full text, survey §4.3 |
| E | Zhang, Zohren & Roberts, arXiv 1911.10107 | full text, survey §4.3 |
| E | Théate & Ernst, TDQN, arXiv 2004.06627v3 | full text (to 100k of 110k chars), survey §4.3 |
| E | Gort et al., arXiv 2209.05559 | full text, survey §4.3 |
