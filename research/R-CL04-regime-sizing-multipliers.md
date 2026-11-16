# R-CL04 — the regime-sizing multipliers (CL-04, register row CR-REGIME-REACH)

Session A5, worktree wt-A5, started 2026-11-16. Asked by Hussain through amos-assistant
(ledger note under addendum 1222, 0bebcdd3): *"Send CL-04 for that research?"* — *"yes"*. The
method is his four steps: break-test candidate schemes, research at the breaks (graded),
refine, then a pre-registered simulation of drawdown and return on the held strategies. The
output is ONE ask, with multipliers to rule. Nothing is built or wired by this note.

## 0. What is settled and what is not

**Settled** (R-RGM-1, ratified 2026-08-19, `MILESTONE_LEDGER.md` section II of the Domain C
rulings): *"A regime change obliges an exposure change: CONSTANT RISK, VARIABLE SIZE, size
scaling INVERSELY with regime volatility — normal in calm, reduced in transition,
significantly reduced in crisis. NOT a blanket cut on any change. ... ACTIVATION WAITS ON A
SCORED DETECTOR."*

The mapping of the three emitted states onto the ruling's three words is stated in the ledger
without invention: RISK_ON_TREND is calm, RISK_OFF_TREND is transition,
HIGH_VOLATILITY_DISLOCATION is crisis.

**Not settled:** the multipliers. *"The multipliers are a capital decision and nobody has
ruled them."*

**Read from the ruling, and binding on every candidate:**
- "normal in calm" means 1.0 in RISK_ON_TREND. **No candidate levers up.**
- "NOT a blanket cut on any change" rules out a flat haircut on every transition.

**Added 2026-11-16** (CL-719, A2): late labels cannot be reliably caught. So any scheme
carries its own lateness check against its own forward paper P&L before it is wired.

## 1. The state of the detector and the monitor (measured 2026-11-16, 11:20Z)

**The cross-asset loop.**
- It IS running: pid 30584 is alive, under release r20261111-b88fad4, and its log was written
  at 11:13Z. CL-123's "not running" reading is out of date.
- Its record holds 6,717 calls: 6,625 historical-sweep, 24 live (bars 2026-10-08 to
  2026-11-12), 65 panel-stalled and 3 panel-refused.
- **No call since 2026-11-13 15:07Z.** Every poll since reads "panel refresh: already current
  through 2026-11-12". By Monday 11:13Z, the Friday 2026-11-13 bar has not been taken.
  (Routed separately; not this note's question.)

**The fragility monitor, live.** All 11 live RISK_ON_TREND calls carry fragility basis
BASE_RATE, meaning no model. All 13 RISK_OFF_TREND calls carry MODEL. The re-measure of
2026-10-07 (`regime_exit.py` docstring, `scripts/mc_f11_regime_modules.py`) read:
- HIGH_VOL_DISLOCATION: AUC 0.814;
- RISK_ON_TREND: AUC 0.699;
- RISK_OFF_TREND: base rate (n < 200).

The original 0.846 / 0.753 do not reproduce: the script that made them was never committed.
**So the "AUC 0.846 / 0.753" in the ask is the superseded figure; the current measurement is
0.814 / 0.699 / none.**

## 6. Pre-registration of the simulation (written before the first run, 2026-11-16)

**Script:** `scripts/mc_cl04_regime_sizing.py`.

**Inputs, all read-only from the live root:**
- Each held strategy's daily position, replayed from its registered rule through the
  machinery `scripts/measure_strategy_metrics.py` uses: `t0_parity._rule_signals`, or the
  averaged position for a station; the same adjusted series and the same R-A1 cleaning.
- The declared regime per bar from `cross_asset_regime_calls.jsonl`. One label per as_of_bar,
  the newest recorded row.
- Panel covariates from `cross_asset_panel_i2.json`, for the monitor.

The held book is the 15 strategies of `strategy_metrics.json` measured on 2026-10-17. MCK
(S-BG-14325, -58.95 %) and PSO (S-BG-15164, -51.6 %) are among them. A strategy whose series
ends before the regime span is reported, not dropped.

**Mechanics:**
- The exposure on day t is the position at t-1 times the multiplier decided at t-1's close,
  from data at or before t-1. It earns day t's return.
- Every change in exposure pays the strategy class's side cost (`SIDE_COST_BY_CLASS`) on the
  size of the change.

**Split:**
- ESTIMATION half: regime bars 2019-11-18 to 2023-03-15.
- HELD-OUT half: 2023-03-16 to the end of data.

Every parameter below that is derived from data is derived on the estimation half only.

**Candidates:**

(a) **NONE:** m = 1.

(b) **INVERSE-VOL:**
- m_t = min(1, σ* / σ̂_t).
- σ̂ is the RiskMetrics EWMA (λ 0.94) of the instrument's own daily returns.
- σ* is the median σ̂ on the estimation half, per strategy.
- Capped at 1 by the ruling's "normal in calm".

(c) **TIERS:**
- m = 1 in RISK_ON. In RISK_OFF and DISLOCATION, m is a constant per state.
  - (c1) DERIVED: m_s = min(1, σ_ON / σ_s). Here σ_s is the pooled median, over the held
    book's instruments, of the daily return volatility on estimation-half bars labelled s.
    This is the ruling's "inversely with regime volatility", read literally.
  - (c2) A PRIORI GRID: (OFF, DISLOC) in {(0.75, 0.5), (0.5, 0.25), (0.5, 0.0)}.

(d) **FRAGILITY CUT:**
- m = 1 unless p_exit ≥ q, in which case m = 0.5.
- p_exit comes from `regime_exit.fit` on the estimation half, applied forward through
  `features_from`, as `cross_asset_loop.py` does.
- q is the 80th percentile of p_exit on the estimation half, chosen a priori.
- A state with no model (BASE_RATE) never cuts.

**Controls:**
- **EXPOSURE-MATCHED:** each scheme against a constant m equal to its own mean held-out
  exposure. This separates TIMING from merely holding less.
- **PLACEBO:** the regime labels rotated circularly by a uniform random offset of at least 60
  bars. 200 draws, seed 20261116.
- **LATENESS:** labels shifted L later, for L in {0, 1, 3, 5, 10} bars. This is CL-719's
  check, done on history. The forward check stays owed.

**Measures** (held-out half, per strategy and for the equal-weight book): CAGR, max drawdown,
annualised Sharpe, Calmar, and the mean multiplier.

**DECISION RULE** (fixed now). A scheme is RECOMMENDED for ruling only if, on the held-out
half and for the equal-weight book, all four hold:
1. max drawdown improves by at least 20 % relative to NONE;
2. Calmar is at least that of its exposure-matched constant;
3. its Calmar beats at least 95 % of the placebo draws (for (c) and (d));
4. at L = 3, at least half of its drawdown improvement remains.

If no scheme passes, the recommendation is: no multipliers yet (m = 1). The detector keeps
recording, and its forward record is the lateness check.

The numbers go to Hussain either way, MCK and PSO named.
