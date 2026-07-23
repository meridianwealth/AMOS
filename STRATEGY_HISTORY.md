# Phase 0 Pre-Registration — v4 Crash-Protection (SMA-50 Long/Cash Regime Allocation)

**Status:** DRAFT — not frozen.
**Date drafted:** 2026-06-09.
**Authorship:** Claude drafted the scaffold and the mechanical sections (rule mechanics,
benchmark, kill criteria, multiple-comparisons bar, data plan). **Meridian owns Section 4
(Mechanism & Counterparty) and ratifies the kill thresholds in Section 6.** The document is
not frozen — and v4 is not eligible to test — until both are done (see freeze block, §12).

The purpose of this document is to commit *what* will be tested, *how*, and *what result
kills it* — **before any clean validation data is touched.** Anything decided after looking
at the validation data is in-sample optimisation, not a test.

---

## 1. Purpose

Test whether a long/cash regime allocation that exits to cash below a 50-day moving average
delivers better risk-adjusted return than simply holding — i.e. whether the "crash-protection"
property observed on BTC is a real, repeatable edge or was path-luck.

This is the first candidate after three kills (v1, v2, v3) and one diagnostic illustration
(SMA-50 on BTC). It is **attempt #4+** at finding edge — see §7.

---

## 2. The Frozen Rule (exact specification)

- **Instrument basis:** daily spot bars. One decision per daily close. Spot-only, long-only,
  no leverage, no shorting (Sharia).
- **Indicator:** `SMA_50(t)` = simple mean of the 50 most recent daily closes, through and
  including close of day *t*.
- **Target state for day *t+1*:** `LONG` if `close(t) > SMA_50(t)`; otherwise `FLAT` (cash).
- **Comparison is strict** (`>`). On exact equality → `FLAT`.
- **Execution / lookahead safety:** the decision at `close(t)` uses only data up to `close(t)`.
  The chosen state is held over day *t+1*, and day *t+1*'s close-to-close return is attributed
  to it. No intrabar logic.
- **Cash leg:** quote currency, **0% return** (no interest — Sharia, and conservative).
- **Position size:** binary — 100% allocated in `LONG`, 0% in `FLAT`. No sizing,
  no conviction-weighting. (Sizing is a later layer and is explicitly **out of scope** for v4
  validation; v4 tests the raw allocation rule only.)
- **Transaction cost:** charged on every state change. One change = one market order =
  **40 bps** (measured per-side taker, Kraken). A full `FLAT→LONG→FLAT` cycle = **80 bps**
  round-trip. The figure is the centralised measured cost in config — not re-typed here.
- **Filters:** none. Exactly one parameter (the 50-day lookback), committed at **50**. Frozen.

---

## 3. Why 50 — and why BTC cannot validate this

The 50-day lookback was chosen by **eyeballing BTC daily candles over roughly 2023–2026**.
It was not derived from data and not swept. That is acceptable as a *hypothesis source* — but
it means **BTC over any window overlapping the eyeball period is in-sample and contaminated.**

**Consequence (hard rule):** BTC is the hypothesis generator only. It **cannot** serve as a
validation asset for v4. Validation must run on assets/periods the eye never trained on —
ETH in Phase 1, the remaining qualifying coins in Phase 2.

---

## 4. Mechanism & Counterparty — *[ TO BE COMMITTED BY MERIDIAN ]*

> Per the v2 lesson, this section is not Claude's to fill. A Claude-proposed hypothesis was
> the documented mistake in v2. A blank or a hand-wave here means **v4 is not ready to test.**

**Q1 — Mechanism.** Why should "exit to cash when price is below its 50-day average" produce
better return-per-drawdown than holding? State the behavioural or structural reason.

> _[ answer ]_

**Q2 — Counterparty.** When the rule sells on the cross-down and rebuys on the cross-up, who
is on the other side of those trades, and why do they persistently take the losing side?

> _[ answer ]_

**Q3 — Crowding.** Trend-following / crisis alpha is a known, published phenomenon already
harvested by managed-futures funds. Given that, why is any edge left for a retail spot-only
long/cash version, and why isn't it arbed away?

> _[ answer ]_

**Q4 — Mechanism-level falsification.** State the observation that would convince you the
mechanism is *absent* — independent of the statistical kill criteria in §6.

> _[ answer ]_

---

## 5. Benchmark

- **Comparator:** buy-and-hold of the same asset over the same window. B&H pays one entry
  cost (negligible amortised) and is otherwise cost-free; v4 pays cost on every switch. This
  is the honest, hard comparison — the passive option is nearly free.
- **Primary metric:** return-per-max-drawdown = `total_return / |max_drawdown|`, computed on
  the **equity curve**, net of cost.
- **Secondary metric:** total net return.

Note: a result *within noise* of buy-and-hold is a **fail**, not a pass. In the SMA-50 split
test, the eyeballed 2023–2026 window produced a tie (3.44 vs 3.43) — that outcome would fail.

---

## 6. Pre-Committed Kill Criteria — *[ PROPOSED: ratify or adjust before freeze ]*

Any single criterion failing kills v4. Thresholds are proposed defaults; Meridian ratifies.

- **KC1 (primary, Phase 1 / ETH):** net of cost, v4 return-per-maxDD must be **≥ 1.25 ×**
  buy-and-hold's. Within ±25% or below = **FAIL** (a tie is a fail).
- **KC2 (raw-return floor):** v4 net total return must be **≥ 50%** of B&H net total return.
  Guards against a flattering ratio built on a trivial absolute return.
- **KC3 (single-episode robustness):** remove the single largest drawdown-avoidance episode;
  if v4's return-per-maxDD then falls below B&H's, **FAIL** — the result was path-luck, not a
  repeatable property.
- **KC4 (multiple-comparisons haircut):** v4 is attempt #4+. The KC1 margin must survive a
  deflation adjustment for the number of rules tried (deflated-Sharpe-style). If it only
  clears the naive bar, **FAIL**. See §7.
- **KC5 (cross-asset, Phase 2):** v4 must clear KC1 on a **majority** of qualifying
  crash-inclusive coins, with correlated coins down-weighted as fewer than one independent
  vote each. Failure to replicate = **FAIL**.

---

## 7. Multiple-Comparisons Ledger

Rules tested in the edge search so far:

1. v1 — trend_breakout (killed)
2. v2 — mean_reversion (killed)
3. v3 — SMA-200 regime allocation (killed)
4. SMA-50 on BTC (diagnostic illustration; in-sample)
5. **v4 — this candidate**

Commitment: this count is **never reset**. Every additional rule tried raises the bar the
next winner must clear. The KC1 margin is read against this count, not against a single
isolated test.

---

## 8. Data Plan

- **Phase 1 validator:** ETH — the cleanest long, crash-inclusive second asset, and **not**
  the eyeball source.
- **Phase 2 universe:** qualifying top-10 coins by history length. Flag SOL / AVAX / and other
  late listings as **too young for the 2018 and 2022 crashes** → weak tests, recorded as such.
- **Source:** Binance daily **spot** OHLCV, full history (BTC/ETH from 2017; alts from listing).
- **Granularity:** daily. Justified — the signal is a 50-*day* average; finer data adds noise
  and overfitting surface, not signal.
- **Integrity gate (every series, before any committed run):** re-pull the missing **Nov-2025**
  month in the BTC archive; verify no missing days, monotonic timestamps, no zero or duplicate
  bars. A series that fails integrity is not used.
- **Sharia screen:** Meridian screens the nine alts (business activity + financial ratios;
  exclude interest-/staking-yield-bearing or non-compliant tokens) **before** they enter the
  universe.

---

## 9. Falsification & Kill Handling

Any KC failure → v4 is **killed**, logged in `STRATEGY_HISTORY.md` with the measured numbers
(no vague language), and the project returns to the B-vs-C fork (new owned hypothesis, or stop).

**Banned:** "if we had used 45 / 55 it would have worked." That is in-sample optimisation, not
learning. Record what was committed and what happened.

---

## 10. Standing Discipline (restated)

- Parameters committed before measurement; no in-sample optimisation.
- Validation only on clean, held-out assets; **BTC is contaminated** and is generator-only.
- Costs measured, not assumed (80 bps round-trip, centralised in config).
- Full file contents when sharing code, not diffs. One thing at a time; one commit per phase.

---

## 11. Implementation Note (built only *after* this doc is frozen)

v4 becomes a **registered strategy** defined once against the system's strategy interface; the
new allocation-eval path in `strategy_testing/` consumes that one definition plus the
centralised cost model. **No re-implementation in throwaway scripts** — that is the drift bug
this is designed to remove. Backtests run through Apex, reproducibly. Walk-forward and the
parameter sweeper stay out until Phase 3.

---

## 12. Freeze Block

v4 is eligible to test only when all three are signed and dated:

- [ ] **Rule frozen** (§2) — date: ____________
- [ ] **Mechanism & counterparty committed by Meridian** (§4) — date: ____________
- [ ] **Kill thresholds ratified** (§6) — date: ____________

Until all three are checked, status remains **DRAFT** and no clean validation data is touched.