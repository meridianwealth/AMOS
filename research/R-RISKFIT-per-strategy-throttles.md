# R-RISKFIT — the drawdown door transformed: how well do the per-strategy throttles manage each strategy?

*Research and break test, 2026-10-09. Asked by Hussain when R-CL-31 (the
re-raise of the retired `drawdown_envelope`, addendum 622) came due on
addendum 665's L = 30%: "can we upgrade and transform the check ... to check
the thresholds per strategy and how well do they manage? research and break
test". Module `adaptive_apex/research/strategy_risk_fit.py` (SHADOW, gates
nothing); gate `scripts/mc_strategy_risk_fit.py`; artifact
`artifacts/mc_strategy_risk_fit.json`. Not wired; nothing decides on it.*

## 1. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Kaminski & Lo, *When do stop-loss rules stop losses?*, J. Financial Markets 2014 — read from source; **the source arguing against throttles** | *"the Random Walk Hypothesis implies that the stop-loss policy will always reduce the portfolio's expected return"*; under momentum *"the stopping premium can be positive and is directly proportional to the magnitude of return persistence"* — whether a throttle helps is a property of each strategy's loss persistence, measurable per strategy |
| A | López de Prado, *Determining Optimal Trading Rules without Backtesting*, 2014 — read from source | *"Calibrating a trading rule using a historical simulation (also called backtest) contributes to backtest overfitting"* — so no threshold is tuned per strategy; the ruled ladder is MEASURED |
| A | Bailey & López de Prado, *Drawdown-based stop-outs and the triple penance rule*, J. Risk 2015 — CITED AND NOT QUOTED (abstract only) | serial correlation understates downside by up to 70%; the stop-out is a quantity of the strategy's own moments (R-CL-16's basis) |
| A | Grossman & Zhou 1993 — via `testing/risk_switches.py`, not re-read | the ladder is their drawdown control made discrete (addendum 151) |
| D | this estate: the gate's planted worlds and the census of 73 real judged daily cells | below |

## 2. What was built

Per strategy, on its DEVELOPMENT window: 400 stationary-block forward paths of
one year; on each, the ruled ladder (addendum 151: exposure ½ at half the
strategy's own R-CL-16 stop-out, ¼ at three quarters, zero AT it — the live
switch, decided from the previous bar's drawdown) against no ladder. Reported:
stop-out rate, p95 drawdown with and without, the **stopping premium**
(Kaminski & Lo's quantity) with a 95% interval, and lag-1 persistence.

## 3. Break test (simulation; seeds 20261009 and 20261010; GREEN, 6 of 6 plants RED)

**The pre-registered direction invariant was REFUTED on the first run and is
recorded, not loosened:** the ladder's premium was negative on a persistent-
crash world and about zero on momentum. A **positive control** — Kaminski &
Lo's 0/1 stop with re-entry through the same harness — reads **+0.024 to
+0.026 on momentum and −0.025 to −0.028 on a random walk**, the paper's two
signs; so the harness measures correctly and the negative premium is the
ladder's. (The control also reads negative on the crash world: its 40-bar
crashes whipsaw a 10-bar stop — a mis-specified world, not a harness fault.
Politis–White blocks, tried, select ≤ 17 and change nothing.) What holds:
size (random walk never reads ADDS), the ladder's premium RISES with
persistence (mean-reverting −0.0038 < random walk −0.0016 to −0.0022 <
momentum ≈ 0), drawdown saved in 76–100% of worlds, gates False. Plants: an
iid resampler, a look-ahead ladder and a gating record each go RED.

## 4. Measured on the estate's own strategies (the finding)

73 real daily cells (13 passed, 60 failed; each family's DEFAULT candidate at
the loop's default cost on the first 75% — an approximation, rows do not carry
the candidate): **0 ADDS; passed 6 NEUTRAL / 7 COSTS; failed 22 / 22, 16
unmeasurable** (the R-CL-16 limit refuses). **The stop-out rate is 0.000 on
every one of the 57 measured cells, and the ladder saves essentially no
drawdown** (e.g. AIQUY 0.180 → 0.180, CHFZAR 0.111 → 0.111). The reason is the
limits themselves: each strategy's own R-CL-16 stop-out runs **0.19 to 0.94**
of its exposure (CHFSGD 0.19, AMD 0.94), so the first rung (half the limit,
10–47%) is rarely reached inside a year. **The per-strategy throttles, as
calibrated, do not manage these strategies at all** — they never engage, and
where they would, the book's L = 30% (halving at 15%) acts first.

## 5. Checked before adopting

Reused holdout: none — dev window only. Hindsight: the ladder reads the prior
bar (a look-ahead plant proves the harness would see it). Small N: 60 worlds
per kind per seed, 73 real cells, stated. Uncounted trials: nothing registered;
the refuted invariant is counted here. Cost: the loop's default cost, stated as
an approximation. Settled rulings: R-CL-16 and addendum 151 measured, not
changed; R-CL-15 untouched (shadow). Duplicates: the ladder is
`risk_switches.evaluate_risk_tier`, the resampler `hansen_spa`'s, the limit
`drawdown_limit.calculate` — reused, none re-implemented.

## 6. Agreement

**Agreement:** the literature, the simulation and our own strategies agree
that a drawdown throttle cannot be judged in general — its value is set by the
strategy's loss persistence (Kaminski & Lo; reproduced by the positive
control) — and that this estate's per-strategy ladder, keyed to each
strategy's own R-CL-16 stop-out, is too wide to act: zero stop-outs and no
drawdown saved on 57 real cells, a small cost on most. **Where they disagree:**
the a-priori expectation that the ladder pays for itself under persistent
losses (refuted). **The open question this hands to Hussain:** whether the
per-strategy thresholds should be derived from his L — each strategy's share
of the venue's 30% — rather than from the strategy's own 19–94% quantile, and
whether the transformed check becomes a door; it re-opens R-CL-15 and R-CL-16
and is his.

## 7. Follow-on (Hussain, "yes", 2026-10-09): per-strategy limits DERIVED FROM L

Gate `scripts/mc_per_strategy_limits.py` (artifact
`artifacts/mc_per_strategy_limits.json`; GREEN, 2 plants × 2 seeds RED).
Sources added: Goldberg & Mahmoud, *Drawdown: from practice to theory and back
again* (Math. Fin. Econ., A, read from source): Conditional Expected Drawdown
*"is a degree one positive homogenous risk measure, so that it can be linearly
attributed"* — the basis of rule R3; Maillard, Roncalli & Teïletche 2010
(equal risk contribution, A) — CITED AND NOT QUOTED. Data: the 11 passed daily
cells (the two MXNZAR cells VOID by addendum 665 excluded), 5,102 common days;
every budget fitted on 2004-10-08..2015-09-01 and tested on
2015-09-02..2026-10-08 only. 600 three-year paths per mix per seed. **A defect
in this harness was found on its first run and fixed:** R-CL-16 refuses a
zero-mean series, so fitting R0 on demeaned data left 10 of 11 limits blank and
silently "no limit"; R0 is now fitted on each strategy's raw record (2 of 11,
AMD and ATEYY, still have no calculable limit — as today).

Budgets, in venue capital: R0 (own R-CL-16 × weight) 2.9–4.4%; R1 (L/N) 2.7%;
R2 (L/√N_eff, N_eff 9.35) 9.8%; R3 (Euler-CED) 3.9–26.8%.

| rule | P(book > L) | annual return, 27% / 50% non-real | stops a DEAD edge | stops a REAL edge | days after death |
|---|---|---|---|---|---|
| NONE (book ladder only) | 0.000 | +6.4–6.8% / +4.2% | 0% | 0% | — |
| R0 own limit | 0.000 | +5.9–6.0% / +4.0–4.1% | 3–4% | 0.4–0.6% | 385–413 |
| R1 L/N | 0.000 | +5.2–5.3% / +3.1–3.4% | 15–19% | 4.6–5.0% | 344–368 |
| R2 L/√N_eff | 0.000 | +6.1–6.2% / +4.5–4.6% | 0% | 0% | — |
| R3 Euler-CED | 0.000 | +6.1–6.3% / +4.0–4.1% | 0.2–0.7% | 0% | 347–489 |

**Finding.** The book never passes L under any rule, including NONE: the
ratified book ladder already holds the 30%. Per-strategy drawdown limits add no
protection to the account and are poor detectors of a dead edge — the best (R1)
catches 15–19% of dying strategies about a year after they die, falsely stops
about 5% of real ones, and costs about 1.1–1.6 points of annual return. This is
Kaminski & Lo's result at the strategy level: a bleeding dead edge's losses look
like ordinary variance until they are large. **The instrument for a dead edge
is not a drawdown limit but the forward stage's edge re-check** (T-R14, ruled
under addendum 651; CL-150's forward judge). Recommendation to Hussain: no
per-strategy drawdown stop; the book ladder holds L; the per-strategy record
stays as a SHADOW diagnostic; R-CL-31 closed as considered.

## 8. Do the ratified throttles FIRE, and how often do they MISS? (Hussain, 2026-10-09)

Gate `scripts/mc_throttle_reliability.py` (artifact
`artifacts/mc_throttle_reliability.json`). Source: Broadie, Glasserman & Kou,
*A Continuity Correction for Discrete Barrier Options* (Math. Finance 1997, A,
read from source): *"Many (if not most) real contracts with barrier provisions
specify discrete monitoring instants"*; the discrete barrier behaves as the
continuous one *"shift[ed] ... by a factor of exp(βσ√Δt), where β≈0.5826"*.
The throttles (addendum 665, L = 30%) are checked once a day at the close and
act from the next bar; the truth between closes is a Brownian bridge (BGK's
model) on the 11-cell book; gaps are planted separately (SHOCK, twice every
cell's worst day in one jump). 1,000 three-year paths per world, two seeds.

**Every line fires when the closing drawdown reaches it — no crossing that
mattered went unseen.** The only misses are intraday dips that recovered by the
close: 0.9–3% of crossings at 15% and 22.5%, 1 of 78 at the 30% stop, and in
EVERY such case the path never went on to a deeper close drawdown (0 "later
worse"). That is Kaminski & Lo's point: a dip that recovers is not a loss to act
on.

**The real weakness is OVERSHOOT, and it is gaps.** At the close that fires: 15%
line overshot by ~1 point (p95) in normal and crisis markets but by **~14
points in one jump** under the forced shock; 22.5% by ~0.5–1 point, ~7.4 under
the shock. The stop lets the account end **up to 2.6 points past 30%** (p95
2.0–2.1 points) under the shock, and under 1 point otherwise. **Lag:** after a
true crossing that the close missed, the throttle fires a median of a few days
later (p95 up to ~40 days while the drawdown hovers just under a line).
**Circuit breaker:** fires on every shock day; slow multi-day crashes the
one-day breaker cannot see by construction occurred in at most 0.3% of stressed
paths.

**Break test.** Plant M (a monitor reading the intraday low) goes RED on both
seeds — the harness tells the two monitors apart. Plant A (acting same-bar) was
**refuted as a test**: the overshoot is the gap itself, which no acting bar
prevents. Its replacement S (the 30% stop disabled) adds only +0.9 / +1.5 points
of loss past L, against a 1-point margin chosen a priori: **RED on one seed,
short on the other — recorded, not loosened.** It is itself a finding: by 30%
the "quarter at 22.5%" rung has already done most of the work.
