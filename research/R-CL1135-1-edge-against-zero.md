# R-CL1135-1: what the sizing edge and the G6-2 scale test are measured against (F284 / CL-1135)

**Session A7, worktree wt-A7, cluster F284-EDGE-AGAINST-ZERO, dispatched 2026-12-21 from batch B-2026-12-18.**
**A KEPT KIND:** the row's Where cell names `adaptive_apex/testing/evidence_sizing.py`, which is sizing, so
`provisional_build.KEPT_LOCI` keeps it (ledger note 0766b79b, live orders or money). The four steps run here;
**nothing is built until Hussain rules.**

**The row, verbatim (vault `05-build/open-items.md`, CL-1135):** *"The sizing edge and the G6-2 scale gate are
measured against zero: no benchmark, beta or excess term exists in testing, governance or runtime, though S1-1
already builds a baseline (audit V-403, V2)"*. Its ruling cell: *"which benchmark sizing and scale are measured
against is an owner ruling; engineering raises it and does not pick it"*.

**Simulation leg:** scripts/mc_size_by_evidence.py (the sizer's own gate, which the options below would be
scored beside); the gate that scores the options is committed alone after this note's pre-registration.

## Route (R4, the defect claim with its file and quote)

The claim: a strategy that only carries its instrument's market exposure reads as edge to the sizer and to the
scale test. FILE `adaptive_apex/testing/evidence_sizing.py`, QUOTE: `edge_lower_95: float  # mean - z *
sqrt(variance / n_informative)`, and `_rolling_evidence`'s `if m <= 0.0: ... NON_POSITIVE` with `sized =
min(1.0, KELLY_FRACTION * k * full)` otherwise, where `m` is the mean of the strategy's own returns. FILE
`adaptive_apex/testing/scheduler.py`, QUOTE: `if not lo_f > 0.0: return False, (f"G6-2 unmet: lower 95% bound
on net edge over the pre-registered window is {lo_f:+.4f}, not above zero")`.

1. Our own cached data: answered it (step 1 below). The live paper book has 34 HOLD-* legs that are pure
   buy-and-hold (alpha 0, beta 1.00 on their own closes) and 13 of them read **SIZED** today.
2. The docstring: `evidence_sizing` says what it shrinks (estimation error) and is silent on market exposure.
   Silence is not an explanation (R4 (b)).
3. The provenance and its scope: ARCH-06 §43 G6-2, verbatim from vault `01-architecture/S43-governance-gates.md`:
   *"The lower 95% bound on realised NET Sharpe, computed after registry-resolved costs, shall exceed zero over a
   pre-registered window."* The architecture itself says **zero**. So for the scale test, "against zero" is the
   ruled text, and a change is a §51 amendment, not a fix. Sizing has no architectural benchmark text.
4. The consumers: `dynamic_envelope` (allocation), `budget_estimator.estimate_budget` from
   `scripts/t2_live_run.py` `_budget_for` (the GBP budget), `scheduler.pilot_eligibility_from_evidence` and the
   scale test read by `t2_live_gate.next_ramp_step` and `order_notional_gbp`, plus `reporting/trading_headline.py`.
5. The store: `data/tester/t2_status.json` shows `HOLD-AAPL.US-1d` budgeted *"quarter-Kelly x evidence shrink
   0.017 ... -> GBP44 point estimate"*, `viable: True`.
6. The ledger: three settled rulings bear on the comparator, quoted in the Reconciliation below: KC1 amended to
   *"ANY better than buy-and-hold"* (addendum 130), the HOLD route (*"be open to pursuing buying and holding an
   asset as a strategy"*, 2026-08-28, and addendum 533 R4), and S1-1's comparator (ledger notes 334496a8,
   e58697b6).
7. External research: step 2.

**The step that answered:** 3 with 6. The claim SURVIVES for sizing (no owner text says zero is intended there,
and the store shows a pure hold sized). For the scale test the "defect" is the architecture's own wording; that
part is an amendment question and is routed separately (step 3).

## Differential (at least two candidate gaps)

- **G-a, no benchmark anywhere:** sizing and scale have no beta or benchmark term. Evidence for it: the grep in
  the row (0 files), and `evidence_sizing` reads only `returns`.
- **G-b, the benchmark exists but at the wrong stage:** KC1 already compares every timing rule with its own
  instrument's buy-and-hold (`strategy_testing/kill_criteria.py` `kc1_comparison`, return per max drawdown), but
  only at creation, on the development window. Forward evidence never sees it.
- **G-c, the HOLD route is the benchmark, priced as a strategy:** a hold is a ruled strategy whose edge IS its
  premium, so "against zero" is correct for it, and the gap is only in TIMING strategies.

What separates them: the store (step 1). HOLD legs are the 34 pure-beta cases and are a ruled route (G-c holds for
them); the timing legs show beta between 0.05 and 1.00 that nothing forward subtracts (G-b holds for them). G-a is
the row's wording and is too wide: a benchmark does exist (KC1, S1-1) and is used at creation and at the stage
exit.

## Gap (R3)

**Missing:** a forward measure of whether a TIMING strategy's edge is more than the exposure it carries to the
instrument it trades, read where capital is sized and scaled. **What the system does in its absence:** sizes every
strategy on its mean return against cash, so a timing rule that is long its instrument part of the time is
credited with that instrument's drift as if it were skill (live: `S-BG-0238` is SIZED on a mean of +0.0015 a bar
with alpha -0.00006 and beta 0.24 on AMD.US). A HOLD leg is the honest case of the same arithmetic and is ruled
legitimate.

## Classification

Sizing: **live orders or money** (FIX_DRILL step 6, and `provisional_build` kind two). Park for the sitting after
the four steps. The scale test: a **§51 amendment** of §43 G6-2 if its comparator moves. Never in the same act as a
build (R3).

## Pre-mortem ("assume this fix failed in a month: why?")

1. Beta measured on 35 to 85 bars is noisy, so alpha flips sign by sampling and sizing becomes erratic.
2. The benchmark series is not the series the strategy fills against (seen in step 1 on BTC-USD.CC), so beta is
   biased low and "alpha" is a data mismatch.
3. The HOLD route is starved: every hold has alpha exactly zero, and a rule applied to every route sizes none.
4. Long-only and no shorting under the screen, so the beta cannot be hedged away: Treynor-Black sizing of alpha
   alone is not a position the account can hold.
5. A market index benchmark: the book is cross-asset (US, KO, HK, TO, AU, PA, AS, LSE, SW equities, FX crosses,
   BTC), and no one index is the alternative to any of them.

## 1. Step 1: every option broken alone on our stores

**Store and script.** `research/cl1135/measure_live.py` reads the live main tree read-only:
`data/tester/t1_state.jsonl` windowed at each strategy's newest restart (`window_restart.windowed`, as the sizer
reads it), `bar_path` per strategy, `registry.jsonl` for legs, `consumed_bars.jsonl` for the closes the engine
consumed (each date's newest consumption). Output `research/cl1135/measure_live.out.json`, measured 2026-12-21 on
HEAD 456eb247. 46 of 49 strategies measured: `BH-ISUS-001` and the two MXNZAR legs have no consumed 1d closes.
**Derived from data.** The paths are the T1 bar paths, not `paper_rate.restated_bar_path`'s restated ones:
restatement moves cost by basis points a step and cannot move beta, the quantity in question.

**Two artefacts, measured and set aside.**
- Each HOLD path's first pair is its ENTRY bar (filled at a price other than the prior close): `HOLD-STN.TO-1d`
  2026-10-30 to 11-02 reads -0.0006 against a close move of +0.0581. With that pair dropped, the 34 HOLD legs read
  **median alpha 0.000000, median |alpha| 0.000005, median beta 1.000**.
- `HOLD-BTC-USD.CC-1d` reads beta 0.24 even with the entry dropped. 31 of its 50 pairs differ from the consumed
  closes by more than 0.5% (for example 2026-12-04 to 12-05, -0.0286 against -0.1544), so the consumed BTC closes
  are not the series HOLD-BTC fills against. **A LEAD, not a defect claim:** routed to `testing/proxy_fidelity.py`
  (the owner of "which series is a strategy replayed on"), not logged until routed. It matters here as pre-mortem
  2: a benchmark must be read from the series the strategy itself is priced on.

**The options.**
- **E0, against zero (today).** Mean of the strategy's returns, informative steps.
- **E1, excess over its own instrument held.** Mean of r - b over every bar, b the instrument's close return.
- **E2, Jensen's alpha against its own instrument held.** Intercept of r = a + beta b over every bar.
- **E3, by route.** The HOLD route against zero (its ruled comparator is cash); every other route on E2.
- **E4, a market index** (one broad benchmark for the book).
- **E5, excess over a risk-free rate.**

**What each reads on the live book (12 timing legs, 34 HOLD legs).**

| | E0 zero | E1 r - b | E2 alpha | E3 by route |
|---|---|---|---|---|
| HOLD legs with a positive edge | 13 (13 SIZED) | about 0 (r = b, entry aside) | about 0 (alpha 0, beta 1.00) | 13, as E0 |
| Timing legs with a positive edge | 5 (3 SIZED) | 5 | 5 | 5 |
| Timing legs whose sign changes from E0 | - | 6 of 12 | 2 of 12 | 2 of 12 |

(E2's two: `S-BG-0238` from +0.00150 to -0.00006, and `S-BG-12567`, in the market on every bar, from -0.00017 to
+0.0000016, which is rounding on a beta of 1.00. E1's six include `S-BG-10385`, -0.00182 to +0.00332, a leg out
of a falling instrument for most bars: E1 credits a timer for the drop it sat out.)

Timing legs, per leg (mean a bar; exposure is the share of bars with a non-zero return):

| leg | E0 status | E0 mean | E1 mean | alpha | beta | exposure |
|---|---|---|---|---|---|---|
| S-BG-0238 AMD breakout | SIZED | +0.00150 | -0.00238 | -0.00006 | 0.24 | 0.44 |
| S-BG-14325 MCK stoch_rsi | SIZED | +0.00466 | -0.00033 | +0.00068 | 0.70 | 0.66 |
| S-BG-11265 CHRW rsi_rev | SIZED | +0.00012 | +0.00051 | +0.00027 | 0.47 | 0.51 |
| S-BG-12567 DPLM ma_cross | NON_POSITIVE | -0.00017 | 0.00000 | 0.00000 | 1.00 | 1.00 |
| S-BG-7685 CHFZAR stretch | BELOW FLOOR | +0.00530 | +0.00015 | +0.00046 | 0.24 | 0.11 |
| S-BG-15164 PSO stretch | BELOW FLOOR | +0.00135 | -0.00049 | +0.00023 | 0.09 | 0.22 |

(the other six read non-positive under all three, full table in the output file). No leg's lower 95% bound is
above zero under any option: at 35 to 85 bars nothing is yet significant, so today the question is about SIZE
(the shrink sizes a positive point mean), not yet about the G6-2 look (the 1,260-bar window, `G62_WINDOW_BARS`).

**What breaks, each option alone.**
- **E0 breaks on the store.** It sized 13 pure holds and `S-BG-0238`, whose +0.0015 a bar is its 0.24 beta on a
  rising AMD with alpha -0.00006. `S-BG-12567` is a "timing" rule that was in the market on every bar (beta 1.00,
  alpha 0.00000): in a rising month E0 would size it as a timing edge it does not have.
- **E1 breaks on two things.** (i) It zeroes every HOLD leg (r = b), which re-opens the HOLD route ruling (2026-08-28
  and addendum 533 R4): a hold's edge IS its premium. (ii) It charges a partly-invested timer the premium it was
  not exposed to: `S-BG-14325` reads -0.00033 under E1 though its alpha is +0.00068 at beta 0.70. KC1 itself
  compares RISK-ADJUSTED (return per max drawdown), not raw excess, so E1 is not even KC1's comparator.
- **E2 breaks on the HOLD route** exactly as E1 (i): alpha is 0 by construction for a hold. On timing legs it does
  what the row asks (S-BG-0238 to non-positive, S-BG-14325 kept), subject to pre-mortem 1 (beta on 60 to 85 bars)
  which the store cannot score: that is the simulation's job.
- **E3** keeps the HOLD route on its ruled comparator and applies E2 to the timing legs. On the store it changes one
  live SIZED leg (S-BG-0238 to non-positive). It does not break on the store; it is exposed to pre-mortems 1, 2 and
  4, which step 3 and the simulation must answer.
- **E4 breaks on the book's shape.** The 46 legs span nine equity venues, FX crosses and BTC; S1-1's ruled
  comparator is per leg (s42_instruments P3, *"the comparator is built PER LEG (each leg's own instruments,
  held)"*), not an index; and a single index is the alternative to none of the FX or crypto legs.
- **E5 equals E0 on this account.** Cash in the screened account earns nothing and an interest rate is riba, so a
  risk-free hurdle is either zero (E0) or a riba benchmark the screen does not admit (S13: read the ledger before
  asserting anything about Sharia status; step 2 brings the source).

**The scale test (G6-2) is broken by none of this today:** no leg is near its 1,260-bar window, and the §43 text
says zero. Whether G6-2 should read alpha for timing routes is a §51 question, carried to step 3 as a separate ask.

**Four-step: step 1 of 4**
