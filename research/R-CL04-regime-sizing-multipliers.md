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

## 10. Simulation results (run after section 6 was committed)

Record: `artifacts/mc_cl04_regime_sizing/run_20261116.json`. Script:
`scripts/mc_cl04_regime_sizing.py`, committed in 3c01eeab.

**The book.** 13 of the 15 strategies in `strategy_metrics.json` are on the registry's live view.
The two missing are not live, and none was skipped for a missing series. The regime labels
span 2019-11-18 to 2026-11-12. The held-out half runs from 2023-03-16 to each strategy's newest
bar.

**Derived tiers (c1), from the estimation half.**

| | RISK_ON | RISK_OFF | DISLOCATION |
|---|---|---|---|
| Pooled median daily vol of the book's instruments | 1.48 % | 1.96 % | 2.71 % |
| Multiplier (vol in calm ÷ vol in the state) | 1.0 | 0.755 | 0.547 |

**Fragility (d).** The monitor was fitted on the estimation half and gives a MODEL answer on
90.9 % of bars. The cut threshold q (its 80th percentile) is 0.938.

**Held-out half, equal-weight book:**

| scheme | CAGR % | max DD % | Sharpe | Calmar | mean m | matched-constant Calmar |
|---|---|---|---|---|---|---|
| (a) none | 24.01 | -9.58 | 2.025 | 2.508 | 1.000 | — |
| (b) inverse-vol, cap 1 | 18.86 | -8.79 | 1.977 | 2.145 | 0.903 | 2.479 |
| (c1) derived tiers 1 / 0.755 / 0.547 | 18.70 | -9.58 | 1.805 | 1.952 | 0.911 | 2.481 |
| (c2) 1 / 0.75 / 0.5 | 18.56 | -9.58 | 1.799 | 1.938 | 0.909 | 2.480 |
| (c2) 1 / 0.5 / 0.25 | 13.45 | -9.59 | 1.473 | 1.403 | 0.822 | 2.454 |
| (c2) 1 / 0.5 / 0 | 13.31 | -9.59 | 1.461 | 1.388 | 0.818 | 2.453 |
| (d) fragility cut 0.5 | 22.99 | -9.58 | 2.039 | 2.401 | 0.934 | 2.488 |

**Placebo** (200 rotations of the labels by at least 60 bars): the real labels' Calmar beats
only 14 % (c1), 15 %, 12 % and 19 % (c2) of the draws. **The real labels do WORSE than
randomly placed ones 81-88 % of the time.**

**Lateness:** the tiers IMPROVE when the labels are made later. c1's Calmar is 1.952 at L=0,
2.201 at L=1, 2.137 at L=3, 2.243 at L=5 and 2.296 at L=10. In this half the detector's
crisis and transition labels sit at the turns. A cut made on them is a cut into the rebound,
which is CL-719's lateness finding, read on history.

**MCK (S-BG-14325) and PSO (S-BG-15164), held-out:**
- MCK, max DD: none -24.1 %, inverse-vol -19.8 %, c1 -19.4 %, (0.5/0.25) -14.3 %, frag -24.1 %.
  Calmar: 1.08, 1.38, 1.14, 1.29, 1.05.
- PSO, max DD: -8.8 % in every scheme (-8.0 % under inverse-vol). Its Calmar falls under every
  tier scheme (0.96 to 0.61-0.80).

**Decision rule, applied: NO scheme passes.** Not one reaches clause 1 (a 20 % drawdown cut on
the book): the best is inverse-vol's 8 %. Every tier scheme and the fragility cut fail clauses
2 and 3.

**What this half CANNOT say.** The -58.95 % and -51.6 % drawdowns are FULL-HISTORY figures
from 1990/1996. The regime labels begin in 2019-11, so the detector's sizing has never been
tested on the episodes that made those numbers. The held-out half (2023-26) holds no crash.
The estimation half holds the 2020 crash, but it fits the tiers, so it cannot score them.

### 10a. Exploratory, NOT pre-registered (grade E: it shapes a pre-registration, decides nothing)

Inverse-vol needs no regime label, so it CAN be run over each strategy's whole history. σ* is
the median over the first half of each series; the measure is over the whole series. It is
in-sample on σ* and was run AFTER section 10 was seen.

| strategy | none max DD | inverse-vol max DD | matched max DD | Calmar none / inverse-vol / matched |
|---|---|---|---|---|
| MCK S-BG-14325 (1990-) | -58.95 | **-47.62** | -53.70 | 0.192 / **0.217** / 0.191 |
| PSO S-BG-15164 (1996-) | -51.63 | -48.90 | **-47.15** | 0.160 / 0.121 / 0.160 |
| S-BG-0238 | -74.69 | -56.67 | -69.41 | 0.284 / **0.353** / 0.278 |
| BH-ISUS-001 | -55.19 | -43.13 | -50.34 | 0.197 / **0.208** / 0.193 |
| S-BG-10924 | -62.59 | -53.58 | -57.59 | 0.252 / **0.271** / 0.250 |

On the 8 other strategies inverse-vol's Calmar is at or below its matched constant. So
inverse-vol beats plain de-risking on 4 of 13, all of them long-only equity strategies with
a deep crash drawdown. On the strategies that are already low-drawdown, it only costs
return.

## 7. Research, graded (at the breaks; sources re-read where marked)

Gathered by a research agent of this session on 2026-11-16. Its reading depth is marked on each
source: PRIMARY means the PDF or HTML was read; ABSTRACT means abstract or summary only. Its
"E (PR)" means peer-reviewed but not independently replicated. The four-letter scale has no
slot for that, so it is held at E.

| # | Source | Grade | Finding (numbers from the stated depth) | Bears on |
|---|---|---|---|---|
| L1 | Moreira & Muir 2017, JF (PRIMARY) | A in-sample, OOS not replicated | Variance-scaled market: alpha 4.86 %/yr. Weights cap 1: turnover \|Δw\| 0.73 → 0.16/mo, break-even cost 56 → 110 bps; "Sharpe ratios do not change" under cap 1 or 1.5 | (b), cap 1 |
| L2 | Cederburg, O'Doherty, Wang & Yan 2020, JFE (PRIMARY) | A, **argues the other way** | 103 strategies: 53 better, 50 worse; real-time only 45/103 beat on Sharpe (49/103 at cap 1); bootstrap rejects the "should help" null, p 0.01 | (a) |
| L3 | Liu, Tang & Zhou 2019, JPM (ABSTRACT) | A (agrees with L2), **against** | Look-ahead in the scaling constant; corrected, max DD 68-93 % "in almost all cases" | (a); never lever up |
| L4 | Barroso & Detzel 2021, JFE (ABSTRACT) | A, **against** for factors | After costs, managed non-market factors earn zero; the managed MARKET survives | (b) for broad long equity only |
| L5 | Harvey et al. 2018, JPM (PRIMARY) | B: Man Group sells vol-targeted funds | US equity Sharpe 0.40 → 0.48-0.51; left tail and vol-of-vol "materially improve"; no effect on bonds, FX or commodities (the leverage effect); the target is set ex post | (b) for risk assets |
| L6 | Bongaerts, Kang & van Dijk 2020, FAJ (ABSTRACT) | E (PR), **against** plain (b) | Plain targeting "can lead to markedly greater drawdowns"; acting at the extremes only helped in all markets | (c) at extremes, or (b) with a dead band |
| L7 | Daniel & Moskowitz 2016, JFE (PRIMARY) | A | Crashes come in panic states, AT MARKET REBOUNDS (loser decile +163 % Mar-May 2009); a mean-and-variance forecast beats constant vol | against late crisis cuts; (b) |
| L8 | Barroso & Santa-Clara 2015, JFE (SECONDARY, unverified numbers) | A | Risk-managed momentum: Sharpe 0.53 → 0.97, crash max DD sharply reduced | (b) for momentum |
| L9 | Shu, Yu & Mulvey 2024, JAM (PRIMARY) | E (PR) | S&P 500 1990-2023, 10 bps, 1-day delay: buy-and-hold max DD -55.2 %; HMM -28.9 % at 141 %/yr turnover; a persistence-penalised jump model -26.6 % at 44 %; HMM whipsaws; the jump model tolerates a 5-10 day delay, the HMM does not | (c) binary, ONLY with persistent labels |
| L10 | Ang & Bekaert 2002/2004; Nystrup et al. 2015/2018; Bulla et al. 2011 (ABSTRACT) | E (PR) | Regime-switching allocation beats static out-of-sample (claims; numbers unseen) | (c) |
| L11 | Kritzman, Page & Turkington 2012, FAJ (ABSTRACT) | B: State Street / Windham sell regime analytics | Event regimes help investors avoiding large losses | (c) |
| L12 | Grobys et al. 2025, FMPM (ABSTRACT + excerpts) | E (PR), **against** for crypto | Vol scaling of crypto momentum raises mean return but tail exponents are statistically UNCHANGED | not (b) for crypto drawdown |
| L13 | Sizing on P(regime exit) | none found | No peer-reviewed paper sizes on a transition probability and reports net results. AUC is classification, not economic value | (d) unsupported |

**No source** supports the a priori tiers 1.0 / 0.6 / 0.3 or any specific tier values. **No
A source** supports scaling UP. The A evidence supports a de-risk-only (b), with cap 1, on
long market-like equity exposure. Everywhere else the A evidence is (a).

## 8. Reconciliation (code, vault, research)

- **Code** (what runs):
  - The detector runs and records.
  - The monitor answers MODEL in RISK_OFF only (live) and is unfitted in DISLOCATION.
  - Nothing sizes on either; every strategy trades "full".
- **Vault and ledger** (what was ruled): R-RGM-1 asks for constant risk, variable size: "normal
  in calm, reduced in transition, significantly reduced in crisis". Its own condition:
  "ACTIVATION WAITS ON A SCORED DETECTOR".
- **Research** (what is known): inverse-volatility de-risking helps long equity tails (L1,
  L5, L7), and fails out-of-sample across the broad universe (L2, L3, L4). Regime tiers only
  help with PERSISTENT labels (L9), and crashes recover at the rebound (L7).

**Where they disagree, and why.**
- The ruling reads "regime volatility" as the regime's LABEL. The literature's working
  mechanism is the instrument's own volatility (b), and a label only matters through its
  persistence (L9).
- Our data agrees with the literature, not with the label reading. The labels are late
  (lateness improves them) and worse than placebo, which is L7's rebound finding and L9's
  lag finding seen on our own detector.
- The cause is **an assumption the record held that the literature does not**: that a
  scored CLASSIFIER is a scored SIZING SIGNAL. AUC 0.814 / 0.699 is the first. Section 10 is
  the first measurement of the second, and it is negative.

## 11. Break test (step 14)

- **Reused holdout:** the held-out half was used once, as pre-registered. The exploratory 10a
  is labelled E and decides nothing.
- **Hindsight labels:** the labels are the record's own calls. The historical sweep is the
  estimator's own as-of sweep, and its lateness is tested, not assumed away.
- **Small N per cell:** 13 strategies over 3.6 held-out years. DISLOCATION is a small share
  of bars, and the held-out half holds no crash. **This is the binding limit**: section 10
  cannot show a scheme helping in a crash that is not in it. It also cannot show it NOT
  helping. 10a covers crashes for (b) only, in-sample.
- **Uncounted trials:** 7 schemes, 5 lags and 200 placebo draws, all listed. 10a was run
  after seeing section 10 and is marked E.
- **Cost differences:** class side costs are charged on every change in exposure. Crypto's
  80 bps/side is above L1's break-even, so any continuous scheme for crypto is
  cost-dominated.
- **A settled ruling it re-opens:**
  - **Recommendation A does not re-open R-RGM-1.** The ruling's own activation clause ("waits
    on a scored detector") is not met, because the detector is scored as a classifier and
    measured NEGATIVE as a sizing signal.
  - Keeping m = 1 holds the exposure obligation dormant under the ruling's own condition.
  - Option C (inverse-vol) READS "regime volatility" as instrument volatility. That is an
    interpretation for Hussain, stated as one.
- **An existing module it duplicates:**
  - `testing/evidence_sizing.py` sizes on EVIDENCE (the 2x-Kelly bound), a different axis.
  - `runtime/regime_exit.py` is reused, not re-implemented.
  - Whether a vol-targeting module exists is to be checked with `capability_inventory` at
    build time, if C is chosen.

**Agreement:**
- Where the three legs agree: our own held-out data and the A literature both say regime-label
  tiers do not earn their cost. Late labels cut size into rebounds (L7, and this note's
  lateness and placebo results).
- Where they disagree: the ruling's three-tier language assumes a label is a good sizing key,
  and both the data and the literature contradict it.
- Where they partly agree: inverse-vol de-risking is the one scheme with A support for long
  equity. On our data it is directionally right but below the bar on the held-out half; it is
  strong on MCK and three others over full history (E only) and useless for PSO.

## 12. THE ASK (one ruling, R-CL04-1)

**Recommendation A — no multipliers yet: 1.0 / 1.0 / 1.0. Shadow-record the candidates and
re-ask on forward evidence.** Basis: section 10's pre-registered decision rule, failed by every
scheme; the placebo and lateness results; the A sources L2, L3, L4 and L7.
- The detector keeps recording.
- The tester records, beside each held strategy's paper P&L, what (c1) and (b) WOULD have
  sized. That record is CL-719's own lateness check on forward P&L, before any wiring.
- Re-ask once one of these holds:
  - the shadow record holds 2 dislocation episodes; or
  - experiments E1 to E4 (below) report.

**Option B — the ruling read literally: 1.0 / 0.755 / 0.547** (RISK_ON / RISK_OFF / DISLOCATION).
- Derived from data: the pooled median daily vol of the book's instruments, estimation half.
- Held-out: book CAGR 24.0 → 18.7 %, max DD unchanged (-9.58 %).
- Worse than its matched constant, and beats only 14 % of placebo draws.

**Option C — de-risk-only inverse volatility, per instrument, cap 1, equities and ETFs only.**
- Not crypto: L12, and 80 bps/side against L1's break-even.
- Parameters: RiskMetrics EWMA λ 0.94; σ* = the instrument's median EWMA vol.
- Held-out book: max DD -9.58 → -8.79 %, CAGR 24.0 → 18.9 %, below its matched constant.
- Full history (E): MCK -58.95 → -47.62 %, PSO -51.63 → -48.90 %.

**PROVENANCE OF EVERY FIGURE ABOVE:** derived from data (section 10, the record named), except
λ 0.94 (primary source: RiskMetrics) and cap 1 (the ruling's "normal in calm" and L1).

**Pre-registerable experiments (E), in the order they matter:**
- E1: fit the fragility monitor for DISLOCATION. Today (d) is inert exactly where L7 puts the
  crashes.
- E2: a persistence-penalised label (L9's jump model) against the current classifier, on the
  lag and placebo tests of section 6.
- E3: the rebound test. Returns in the 20 bars after a DISLOCATION label clears, cut versus
  held.
- E4: (b) with a dead band and with a downside-vol estimator (L6, Wang & Yan), cost
  break-even per class.

**Found on the way, routed separately:**
- **Cross-asset loop stalled at bar 2026-11-12.** It has taken no 2026-11-13 bar as of
  2026-11-16 11:13Z, while its process lives.
- **Monitor live basis.** RISK_ON_TREND's live fragility is BASE_RATE on every call, while the
  2026-10-07 re-measure fitted RISK_ON (AUC 0.699) and could not fit RISK_OFF. The live fit is
  the reverse.

## 13. After the ruling: R-CL04-1 RULED A (2026-11-16)

Hussain ruled option A, in the ledger note under addendum 1222 by amos-assistant. The
multipliers stay 1.0 / 1.0 / 1.0. Two things follow:
- the candidates are shadow-recorded beside each held strategy's forward paper P&L;
- the question is re-asked after 2 dislocation episodes, or when E1 to E4 report.

Both the shadow record and E1 sit with A5 under F11. E1 is tied to CL-725's missing refit
route. Everything below was written and committed BEFORE any run of E1 to E4.

### 13.1 The shadow record (design, before the build)

- **Store:** `data/tester/regime_sizing_shadow.jsonl`. It is written by the tester cycle, in
  SHADOW: guarded like `proxy_fidelity`, it never breaks the cycle, and nothing reads it to
  decide.
- **Row:** one per (strategy, forward bar), appended once.
- **The two candidates, frozen:**
  - (c1) tiers 1.0 / 0.755 / 0.547, keyed on the newest regime call dated at or before the
    previous bar;
  - (b) inverse volatility, cap 1: `min(1, σ*/σ̂)`. σ̂ is the RiskMetrics EWMA (λ 0.94) of
    the instrument's adjusted returns through the previous bar. σ* is that instrument's
    median EWMA vol over its series through the strategy's ADMISSION date, so it is fixed
    and never looks forward.
- **Shadow return:** m_prev × the paper's own daily return. This is the T1 equity ratio, net
  of the paper's own costs. On top of that, a change of multiplier while held pays
  |Δm| × the class side cost.
- **Approximation, stated:** scaling the net paper return also scales the paper's own entry
  and exit cost. That holds to first order and is named on every row's basis.
- **Each row also carries:**
  - the label's own `as_of_bar`, so lateness can be read;
  - whether the label came from a live call or the historical sweep;
  - the DISLOCATION episode count to date: maximal runs of consecutive DISLOCATION live
    calls. That count is the re-ask trigger, 2.
- **The lateness check (CL-719):**
  - `lateness_summary` reads the store per strategy and for the book: cumulative paper
    return against each shadow, the max drawdown of each, and the shadow-minus-paper return
    over the 20 bars after each DISLOCATION episode ends.
  - It is written into the cycle row and decides nothing.

### 13.2 E1 — can the decay monitor be fitted for DISLOCATION? (pre-registered)

- **Data:** the record's PANEL-I1 historical sweep calls with PANEL-I1 covariates
  (`cross_asset_panel.json`), plus the PANEL-I2 sweep with its own panel. These are two
  worlds, each fitted and scored separately; they are never pooled, because they are two
  definitions.
- **Fit and score:** `regime_exit.fit` on the first 60 % of each world's bars by calendar,
  scored on the last 40 %. The labels come from `regime_exit.observations` (horizon 5).
- **Measure:** the per-state AUC on the test part, with a bootstrap 95 % interval (2,000
  resamples, seed 20261116). Also n_test and n_ends.
- **PASS for DISLOCATION in a world:** the fit is not refused (n ≥ 200 and minority ≥ the
  module floor), n_test ≥ 100, and the lower 95 % bound of the AUC is above 0.55.
- **Controls:**
  - RED plant: covariates shuffled among the test rows, which must read near 0.5.
  - Second fit: 40/60 instead of 60/40, reported beside the first, never chosen between.
- **What follows:**
  - PASS in either world: CL-725's refit route has a state worth fitting, and (d) can be
    simulated on DISLOCATION.
  - FAIL in both: DISLOCATION stays at the base rate by evidence, and (d) is retired for
    that state.

### 13.3 E2 — a persistence-penalised label (pre-registered; not run today)

- **Method:** a penalised relabelling of the declared sequence, in the jump-model form of
  Shu, Yu & Mulvey 2024. A switch costs λ, and λ is fitted on the ESTIMATION half by
  validation Calmar of the c1 tiers.
- **Comparison:** against the raw labels, on section 6's held-out half, lag sweep and
  placebo.
- **PASS:** c1 on the penalised labels beats its exposure-matched constant AND 95 % of
  placebo draws.

### 13.4 E3 — the rebound test (pre-registered; not run today)

- **Data:** over all sweep and live calls.
- **Method:** for each DISLOCATION episode (a maximal run, of at least 1 bar), compare the
  book's equal-weight paper return over the 20 bars after the episode ends: held at 1.0
  against cut at c1's 0.547 for those bars.
- **Reported:** the mean, and a sign test over episodes. **The test asks whether a cut
  that lingers past a crisis label costs the rebound** (Daniel & Moskowitz 2016).

### 13.5 E4 — inverse volatility with a dead band, and on downside vol (pre-registered; not run today)

- **Variants:** (b) changed only when the target multiplier moves by more than a band in
  {0.05, 0.10, 0.20}, and (b) on downside semivariance (Wang & Yan 2021).
- **Data:** section 6's held-out half and mechanics.
- **Measure:** per class, the cost break-even in bps per unit traded, against the
  registry's class side cost.
- **PASS:** a variant clears section 6's four clauses.

### 13.6 E1 result (run after 13.2 was committed in caaa1408)

Record: `artifacts/mc_cl725_e1/run_20261116.json`. Script: `scripts/mc_cl725_e1_dislocation_fit.py`.

**FAIL in both worlds, as pre-registered.** In each world's historical sweep, DISLOCATION holds:
- 6 to 9 bars in the 60 % fit share, and 7 to 9 in the 40 % share;
- 11 to 16 bars in the test share.

That is far under `regime_exit`'s fit floor of 200 and E1's n_test of 100. The fit refuses it in every run, so no AUC exists to read.

**Consequence:**
- DISLOCATION stays at its base rate, BY EVIDENCE. Candidate (d) is retired for that state.
- More history is the only route. Each world carries about 20-29 DISLOCATION bars since 2021, so the floor is years away at this rate.

**Found beside it, for CL-725:** at the pre-registered 60/40 split, RISK_ON_TREND IS fitted in both worlds.

| world | AUC | 95 % interval | n_test | shuffled plant |
|---|---|---|---|---|
| PANEL-I1 | 0.670 | 0.610-0.732 | 309 | 0.461 |
| PANEL-I2 | 0.699 | 0.635-0.760 | 307 | 0.482 |

At 40/60 the fit share has 165-166 RISK_ON bars and is refused. That is the state the live loop is stuck in, because its share is pinned at 2023-07-28.

RISK_OFF_TREND fits in all four runs, with AUC 0.70-0.79 and every lower bound ≥ 0.63.

**So CL-725's refit route would gain a real model for the calm state, and none for the crisis state.**

### 13.7 E2, E3 and E4 results (run after the script was committed in daa92572)

- **Record:** `artifacts/mc_cl04_e2_e4/run_20261116.json` (sha1 93332a10).
- **Script:** `scripts/mc_cl04_e2_e4.py`. Its docstring states, before the run, the implementation choices sections 13.3 to 13.5 left open.
- **Held book:** 13 strategies, none skipped.
- **Labels:** 1,756 bars, 2019-11-18 to 2026-11-12.

**E2 FAILS** (persistence-penalised labels).
- λ was chosen on the estimation half at 0.25, from the a priori grid. Estimation Calmar of c1 by λ: 0 → 1.174, 0.25 → 1.210, 0.5 → 1.167, 1 → 1.142, 2 → 1.193, 4 → 1.198, 8 → 1.005.
- GREEN: λ = 0 reproduces the raw argmax exactly, and c1 on raw labels reads 1.951 held-out, section 10's 1.952 to rounding.
- Held-out switches fall from 107 (raw) to 75 (penalised).

| held-out book | CAGR % | max DD % | Calmar |
|---|---|---|---|
| NONE | 24.01 | -9.58 | 2.508 |
| c1, raw labels | 18.69 | -9.58 | 1.951 |
| c1, penalised | 18.92 | -8.67 | 2.182 |
| exposure-matched constant (0.908) | 21.64 | -8.73 | 2.480 |

- c1 on the penalised labels is below its exposure-matched constant and beats only 34 % of 200 placebo draws. Both PASS clauses fail.
- In the lag sweep, Calmar raw → penalised reads L0 1.95 → 2.18, L1 2.20 → 2.25, L3 2.14 → 2.11, L5 2.24 → 2.31, L10 2.30 → 2.51. LATER labels do no worse, and mostly better. That is section 10's finding again: the tiers' timing carries no value on this book.

**E3: the cut costs the rebound. It is significant over all episodes, but most of it is the book's drift.**
- Over 27 DISLOCATION episodes, holding at 1.0 for the 20 bars after an episode beat lingering at 0.547 in 24 of them. Mean +1.09 pts, median +0.98 pts, exact two-sided sign test p < 0.0001.
- Grade E, beside it and deciding nothing:
  - The PANEL-I2 era alone (from 2021-07-22): 8 of 10 episodes, mean +0.68 pts, p 0.11.
  - Unconditional control, not pre-registered: the same comparison on every fifth bar's 20-bar window (349 windows) gives mean +0.79 pts, positive in 63 %.
- So a cut always forgoes the long book's drift. After a crisis label it forgoes somewhat more, and more reliably: 89 % of windows against 63 %.
- Read with Daniel & Moskowitz (2016): a crisis cut that lingers pays for it. That counts AGAINST c1's DISLOCATION tier, not for it.

**E4 FAILS, every variant.** These are inverse vol with a dead band of 0.05, 0.10 or 0.20, and on downside vol.

| variant | CAGR % | max DD % | Calmar | matched | DD −20 %? | Calmar ≥ matched? |
|---|---|---|---|---|---|---|
| (b) | 18.86 | -8.79 | 2.145 | 2.479 | no | no |
| band 0.05 | 18.52 | -8.62 | 2.149 | 2.474 | no | no |
| band 0.10 | 18.39 | -8.10 | 2.270 | 2.467 | no | no |
| band 0.20 | 17.60 | -7.74 | 2.275 | 2.451 | no | no |
| downside | 20.33 | -9.34 | 2.177 | 2.480 | no | no |

- The break-even is not a cost question. On equities the variants LOSE gross return before any cost: the summed daily return falls by 1.70 to 3.01 against NONE.
- So no break-even bps exists where they add turnover: (b) −1,320, downside −520 per unit traded. The banded variants trade LESS than NONE, which leaves their break-even undefined.
- The registry's side costs are 5.51 bps (equity) and 6.2 bps (fx). They are not what fails.

**What follows for R-CL04-1.**
- All four experiments have now reported. E1 retired (d) for DISLOCATION, and E2 to E4 each fail as pre-registered.
- Nothing here supports moving off option A. The evidence points the same way as section 10: on this held book, regime tiers and inverse vol buy less drawdown than holding less at a constant, and a lingering crisis cut pays for the rebound.
- **The recommendation stays A**, and the re-ask is answered on the record.
- The shadow record keeps running. The second trigger, 2 live DISLOCATION episodes, stands.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Daniel & Moskowitz 2016, JFE (PRIMARY) (line 218) |
| A | Barroso & Santa-Clara 2015, JFE (SECONDARY, unverified numbers) (line 219) |

## 14. The live trigger FIRED, and nothing read it (2026-12-02, session A1, F11 handed from batch B-2026-12-02)

**Route (R4), the claim with its file and quote.** `adaptive_apex/testing/regime_sizing_shadow.py`
`measure`: *"summary["reask_due"] = summary["episode_count"] >= 2"*. Step 5, the store that
records what happened: the newest `data/tester/loop_progress.jsonl` row on the live tree
(cycle of 2026-12-02) reads `episode_count: 2, reask_due: True`, with episodes
`2026-11-20 to 2026-11-23` and `2026-11-25 to 2026-11-25`. Step 4, who consumes the value: grep of
`reask_due` in `adaptive_apex/`, `scripts/` and `tools/` finds only its writer. No rule, tester
station, emitter or ask reads it. **The ruling's second trigger fired a week ago and reached
nobody.**

**Differential.** (G1) The gap is only a missing reader. (G2) The trigger itself is wrong. G2
holds in part: it counted every episode ever recorded, those before the ruling of 2026-11-16
included, so an answered re-ask could never stop being due. Both the reader and the count are
missing. The two live episodes both began after 2026-11-16, so the count's defect did not change
today's answer.

**Gap (R3).** Missing: a reader that raises a ruled re-ask when its trigger fires, and a trigger
counted from the ruling. Today, in their absence, the shadow computes the flag every cycle and
nobody is told. The mechanism does what no check requires: an answered re-ask goes quiet, because
`REASK_SINCE` moves with the re-ruling, and a new episode is a new alert.

**Classification.** Not money, an order, the universe or compliance. An alert to the existing
ruling channel (`adaptive_apex/alerts/rules.py`, P2) is a health upgrade (Hussain, 2026-10-05: those
need no ruling). The 2 is HIS number, cited. `REASK_SINCE` is the ruling's own date. No new
number enters a decision path.

**Built.** `regime_sizing_shadow.reask_state` with `REASK_RULING`, `REASK_SINCE = "2026-11-16"`
and `REASK_EPISODES = 2`; the summary carries `reask_ruling`, `reask_since` and
`reask_episodes`. `rules.reask_due` reads the newest tester row and is carried in `evaluate`.
Plants `tests/test_cl04_reask_due.py`: 4, all RED on b18de256, all 4 pass. On the live tree the
rule raises `reask:R-CL04-1:2026-11-25`.

**The forward evidence for the re-ask (measured on the live store, 2026-12-02 cycle, 47
strategies, none without a series; grade D, our own measurement).**
- Equal-weight book over the shadow record, as (cumulative return, max drawdown):
  - paper: −9.71 %, −13.81 %;
  - c1: −10.12 %, −12.71 %;
  - inverse vol: −8.72 %, −11.18 %.
- c1 minus paper over the bars after each episode: −0.69 pts (9 bars) and −0.83 pts (7 bars).
  That is E3's finding forward: the crisis tier pays for the rebound.
- Inverse vol shows less loss and less drawdown forward, which E4 did not find on history. It is
  NOT read as evidence. The book fell, and on a falling book any de-risking shows less loss.
  E4's own criterion is the comparison against the exposure-matched constant, and the shadow
  record does not compute that forward. Two episodes is small N.

**Recommendation for the re-ask (R-CL04-1, re-asked): A stands, provisionally.** The multipliers
stay at 1.0. Re-arm the same trigger from the re-ruling date by moving `REASK_SINCE` there, with
the ruling cited. A stands as already ruled, so nothing is built on it. Break-test of
recommending A:
- reused holdout: none, the shadow is forward;
- small N: yes, 2 episodes, which is why the recommendation is to wait and not to act;
- cost: shadow returns are net of the registry figures (13.1);
- a settled ruling re-opened: the re-ask is the ruling's own clause, not a re-opening.
The case against A is inverse vol's forward drawdown, −11.18 % against −13.81 %. Its test, the
forward exposure-matched constant, is named in LEFTOVERS and not built here.

## 15. Step 1 — each sizing option broken alone on our stores (CL-04 / CL-1370, session A1, 2026-12-10)

*Handed by amos-assistant on Hussain's word of 2026-12-10: "but then we're checking something wrong as
ive created a regime decay monitor along with the estimator", and "yes and can we make sure by the end
of it we have on module where those two components are folded in as thats what makes it the regime
predictor". The paper book since 2026-11-16 (`data/tester/t1_state.jsonl`) is HELD by his ruling of
the same day: no figure below is computed from it. Everything is the held book replayed from each
strategy's registered rule on vendor history (`scripts/mc_cl04_regime_sizing.py`'s own loaders), or the
regime stores.*

**Why this note and not a new one.** `tools/ask_readiness.py` reads this note NOT READY (C1, O1, G1).
The history shows why, and that a heading rename cannot cure it: section 1 landed in the same commit as
the pre-registration (97b1499c), and sections 7, 8 and 11 landed AFTER it, with the results (3c759173);
the gate 3c01eeab carried its record. A rename would date a step 1 into the pre-registration's commit
(O3) and could not move the research before it (O1). The honest repair is a new four-step sequence
here, each step its own commit, whose results cite their own pre-registration. Sections 0 to 14 stand
as written.

**Script:** `research/R-CL04-step1-break.py` (a measurement, not a gate; it prints its result and writes nothing; committed with this section).
Run: `py -3.14 research/R-CL04-step1-break.py --placebo 200`, 2026-12-10, live root read-only. Held
book: 13 strategies, none skipped, newest bar 2026-12-09.

### 15.1 The decay monitor's own recorded forecasts, scored forward (read-only)

`scripts/cross_asset_loop.py`'s `score_recorded_calls`, run on the live log
`data/loop_state/cross_asset_regime_calls.jsonl` (9,101 rows; PANEL-I2 / CROSS-2 pair: 1,348 bars,
1,306 historical-sweep and 42 live), derived from data:

| scope | monitor AUC | n (MODEL calls) | candidate Brier skill vs climatology | n scored |
|---|---|---|---|---|
| every recorded held-out call | 0.800 | 274 (RISK_OFF only) | +13.2 % | 835 |
| bars on or after 2026-10-07 (out of sample since the re-measure) | 0.679 | 25 | +2.5 % | 40 |

- Of the 25 forward MODEL calls, 21 regimes ended within five bars and 4 survived. AUC bootstrap 95 %
  interval (2,000 resamples, seed 7): **0.39 to 0.95**. The forward record cannot yet say whether the
  monitor discriminates out of sample. Mean predicted p 0.76 against 0.84 realised: under-, not
  over-confident, on this window.
- Every forward RISK_ON_TREND call (12) and every DISLOCATION call (3: 2026-11-20, 11-23, 11-25) was
  answered at BASE_RATE: no model. RISK_ON's base rate is 0.342 on all of them; DISLOCATION's is 1.0.
  **The monitor was silent, by construction, on exactly the dislocation episodes.**
- The labels flicker: RISK_ON and RISK_OFF alternate on single bars through October and November, so
  "ends within five bars" is near-certain in RISK_OFF (p 0.55 to 0.95 on every forward call).

### 15.2 The options, each alone

Two worlds, because the hand names two estimators. **World X** is the composition that runs: the
cross-asset loop's own CAUSAL calls (PANEL-I2 / CROSS-2, historical-sweep and live rows; CL-973
back-label rows excluded) and the fragility the loop RECORDED on each call. Window 2023-07-31 (the
first recorded fragility) to 2026-12-09, which holds the 2026-11-20..23 and 11-25 dislocations.
**World S** is the single-asset estimator, `regime_estimator.filtered_labels`, on each strategy's own
instrument, with `regime_exit` fitted on every book instrument's bars through 2019-12-31 on
`mc_f11_regime_modules`' price-derived proxies. Window 2020-01-01 to 2026-12-09, so 2020 and 2022 are
scored, not fitted.

- **A** constant, m = 1 (in force, addendum 1224).
- **B** regime tiers: m_s = min(1, σ_calm / σ_s), σ the pooled median daily vol of book instruments on
  bars labelled s BEFORE the window (section 6's c1 rule).
- **C** fragility-keyed: **C-cut** m = 0.5 when p ≥ q80, else 1 (section 6's (d)); **C-rank**
  m = 1 − 0.5 F(p), F the empirical CDF of p before the window (uses the monitor's RANKING, not its
  level). A BASE_RATE answer never moves size.

Equal-weight book, net of the registry side cost on every exposure change; controls as section 6
(matched constant at the scheme's own mean exposure; 200 placebo rotations ≥ 60 bars, seed 20261210;
the signal shifted L bars later):

| world | scheme | CAGR % | max DD % | Calmar | mean m | matched Calmar / DD | placebo beaten | Calmar at L = 0 / 1 / 3 / 5 / 10 |
|---|---|---|---|---|---|---|---|---|
| X | A | 20.51 | −12.33 | 1.663 | 1.000 | — | — | — |
| X | B (1 / 0.68 / none) | 15.36 | −11.81 | 1.301 | 0.897 | 1.644 / −11.12 | 8 % | 1.30 / 1.44 / 1.96 / 1.37 / 1.63 |
| X | C-cut (q80 0.539) | 16.62 | −11.86 | 1.402 | 0.919 | 1.648 / −11.38 | 27 % | 1.40 / 1.54 / 1.77 / 1.41 / 1.77 |
| X | C-rank | 14.26 | −11.65 | 1.225 | 0.881 | 1.641 / −10.93 | 7 % | 1.23 / 1.44 / 1.74 / 1.27 / 1.70 |
| S | A | 18.17 | −17.42 | 1.043 | 1.000 | — | — | — |
| S | B (LOW 1 / ADV 0.551 / DD 0.468) | 15.07 | −10.18 | 1.480 | 0.860 | 1.024 / −15.16 | 100 % | 1.48 / 1.53 / 1.40 / 1.38 / 1.34 |
| S | C-cut (q80 0.413) | 17.27 | −15.12 | 1.142 | 0.909 | 1.030 / −15.96 | 90 % | 1.14 / 1.25 / 1.23 / 1.23 / 1.26 |
| S | C-rank | 13.08 | −11.49 | 1.139 | 0.746 | 1.008 / −13.27 | 98 % | 1.14 / 1.16 / 1.15 / 1.19 / 1.16 |

### 15.3 The breaks

1. **World X breaks every option.** B and both C variants are worse than their matched constant and
   beat 7 % to 27 % of placebos; every one IMPROVES when its signal is made later. Section 10's
   finding holds through the November dislocations.
2. **World X is blind in a crisis, twice over.** On 2026-11-20, 11-23 and 11-25 the tiers had NO
   DISLOCATION multiplier (fewer than 20 DISLOCATION bars before the window, so the state defaults to
   1.0), and the monitor answered at base rate, so neither C variant moved. Every X scheme sized the
   dislocation days at 1.0 and the RISK_OFF days around them at 0.5 to 0.68: a cut on either side of
   the crisis and none in it.
3. **The fragility signal in X is the flicker.** RISK_OFF's p sits at 0.55 to 0.95 because the label
   alternates with RISK_ON bar to bar; C-cut is at 0.5 on 18 of the 19 RISK_OFF bars from 2026-11-13.
   That is the labeller's switch rate (R02 depth item 3.8: 10 switches per 100 bars on a world with
   none) read as fragility.
4. **World S's tiers pass every section-6 clause on this window.** Max DD −17.42 → −10.18 % (−42 %),
   Calmar above its matched constant (1.48 against 1.02), 100 % of placebos beaten, and at L = 3, 82 %
   of the Calmar gain remains, decaying with lag as real timing should.
5. **World S's fragility does not.** C-cut beats 90 % of placebos (under section 6's 95 %), cuts DD
   by 13 %, and improves with lag. C-rank beats 98 % of placebos and its matched constant (1.14
   against 1.01), with DD −11.49 % against the matched −13.27 %, flat under lag; at a mean exposure of
   0.746 it holds less for most of its effect.
6. **Hindsight labels in the committed gate.** Re-run unchanged on today's store,
   `scripts/mc_cl04_regime_sizing.py`'s `regime_labels` reads every row with a `declared_regime`:
   the CL-973 back-label rows (SMOOTHED, written after the fact) and the retired panel definitions
   included. Its labels now start 2012-03-19, not 2019-11-18, and its fragility cut reads Calmar 2.038
   against a matched 1.746, which is the opposite of section 10. That reading is contaminated and is
   not used. Any step-4 gate filters to causal calls of one (definition, version).
7. **What S cannot say.** World S's tiers are close to a vol-state switch on the strategy's own
   instrument. E4 found continuous inverse vol losing to its matched constant on 2023-26; the
   difference may be the crash years in this window, the discrete state, or both. The step-4 run must
   carry inverse vol beside it, and a window that starts at the fit end, not one chosen after seeing
   these figures. The window and the fit end here were chosen a priori (before 2020) but are now SEEN:
   reused-holdout risk for step 4, stated.

**Provenance.** Every figure: derived from data, the script and stores named above, except σ-rule,
q80, the 0.5 cut and the 60-bar placebo floor (section 6, chosen a priori) and FIT_END 2019-12-31
(chosen a priori in the script before its first run, so that 2020 and 2022 are scored).

## 16. Step 2 — research at each break, full text, graded (session A1, 2026-12-10)

Read after section 15 was committed. Full text was extracted locally (pypdf 6.16.1) from the PDFs the
research leg fetched, because its fetch tool could not read them; sections 7 and 8's sources (L1-L13)
stand as graded there and are not re-read here. **A** peer-reviewed and replicated · **B**
practitioner, self-published, seller named · **C** marketing or anecdote · **E** worth pre-registering.

| Grade | Source | Read | Bears on break |
|---|---|---|---|
| A | Cederburg, O'Doherty, Wang & Yan (2020), "On the performance of volatility-managed portfolios", JFE 138(1):95-117, doi 10.1016/j.jfineco.2020.04.015 — ARGUES AGAINST timed sizing | full text (23 pp.) | 1, 4, 7 |
| A | Moreira & Muir (2017), "Volatility-Managed Portfolios", JF 72(4):1611-1644 | full text (34 pp.) | 4, 7 |
| A | DeMiguel, Martín-Utrera & Uppal (2024), "A Multifactor Perspective on Volatility-Managed Portfolios", JF | full text (34 pp.) | 4, 7 |
| E | Shu, Yu & Mulvey (2024), "Dynamic Asset Allocation with Asset-Specific Regime Forecasts", arXiv:2406.09578v2 (preprint, one team) | full text (33 pp.) | 1, 3, 5 |
| E | Shu, Yu & Mulvey (2024), "Downside Risk Reduction Using Regime-Switching Signals: A Statistical Jump Model Approach", arXiv:2402.05272v3 | full text, HTML, by the research leg | 1, 3, 5 |
| E | Bianco & Bernardi, "Flexible variational approximations for stochastic volatility-managed portfolios", arXiv:2212.07288v2 | full text, HTML, by the research leg | 7 (cost) |
| E | Walsh & Joshi, "Machine learning for sports betting: should model selection be based on accuracy or calibration?", arXiv:2303.06021v4 — an analogy, not markets | full text, HTML, by the research leg | 5 |
| A | Kritzman, Page & Turkington (2012), FAJ 68(3) | abstract-only, NOT USED | — |
| A | Nystrup, Madsen & Lindström (2018), Quant. Finance 18(1) | not fetched (403), NOT USED | — |
| A | Guidolin & Timmermann (2005 WP; JEDC 2007) | full text, no passage bears on sizing by exit probability, NOT USED | — |

**At breaks 1 to 3 (cross-asset timing loses to its matched constant, improves with lag, reads the
flicker as fragility).** Shu, Yu & Mulvey on why a persistence penalty is needed and what it costs:
"Conversely, a high λ value results in a smoother state sequence that is less sensitive to noise but
experiences greater latency." and "Choosing a non-zero λ enhances the SNR of the identified labels,
albeit at the cost of increased latency." Their companion paper (via the research leg): "the
HMM-inferred regimes display numerous short-lived regimes that are unintuitive and difficult to trade".
Grade E: one team, benchmark buy-and-hold, never an exposure-matched constant. It matches what section
15 measured — a flickering label sized on is noise — and E2 (section 13.7) already tested its remedy on
this book and failed. It does not rescue world X.

**At break 4 (single-asset tiers pass every clause on 2020-2026).** For: Moreira & Muir, "Managed
portfolios that take less risk when volatility is high produce large alphas, increase Sharpe ratios,
and produce large utility gains for mean-variance investors." and "We show that the typical investor
can benefit from volatility timing even if subject to realistic transaction costs and tight leverage
constraints." **Against, and the one that decides:** Cederburg et al., "based on a substantially
broader sample of 103 equity trading strategies, we find no statistical or economic evidence that
volatility-managed portfolios systematically earn higher Sharpe ratios than their unmanaged
counterparts do." and "This poor out-of-sample performance for volatility-managed portfolios stems
primarily from structural instability in the underlying spanning regressions." DeMiguel et al.
summarise the dispute: "(2020) show that the performance gains from volatility management are not
achievable out-of-sample because of estimation error, and Barroso and Detzel (2021) show that
transaction costs erode any such gains." and then claim a conditional version "outperforms its
unconditional counterpart even out-of-sample and net of costs". **Reconciled reading:** the A sources
agree vol-keyed de-risking can cut drawdown; they disagree on whether it beats the unmanaged portfolio
out of sample, and the disagreement is estimation and structural instability. World S's tiers carry one
estimated ratio per state, fitted once before the window, which is the low-estimation form Cederburg's
finding is least about; but one window, one book and a seen holdout are exactly the conditions under
which his instability shows up. **So break 4 is E: worth pre-registering, not adopting.**

**At break 5 (fragility fails placebo and lateness; its level is not calibrated).** Shu, Yu & Mulvey
(via the leg): "the discrete nature of the 0/1 weighting scheme we employ here shows no significant
difference in strategy performance" — sizing on the probability rather than the label bought nothing
there (E). Walsh & Joshi (E, an analogy): "This reiterates the danger of using a Kelly-based betting
system, especially when the model is not well-calibrated." Our monitor's level is over-confident at the
loud end (R-EST-16's own table: says 90-100 %, 52.7 % happen), and forward it reads p ≥ 0.55 on every
RISK_OFF bar. **No source found tests sizing on a regime-EXIT probability at all** (the leg's search
and this read): fragility-keyed sizing has no external evidence for or against; ours is the only test.

**At break 7 (S tiers ≈ a vol-state switch; the cost question).** Bianco & Bernardi (E, via the leg):
"SSV delivers positive Sharpe ratio improvements across 10 of 24 strategies" at a 50 bps cost
assumption, and better forecasts "does not guarantee superior profitability". Turnover, not the
forecast, is where vol-keyed sizing usually dies; section 13.7 found our equity side costs (5.51 bps)
are not what fails E4, so the step-4 run must report turnover and the matched control beside inverse
vol, at registry costs.

## 17. Step 3 — refine, and the recommendation (session A1, 2026-12-10)

Read after sections 15 and 16 were committed.

**What the three sources say together.** The code (section 15) shows the composition that RUNS — the
cross-asset estimator with the decay monitor — loses to holding less at a constant, is blind on the
dislocation days, and reads the label's flicker as fragility. The vault rules what was intended:
R-RGM-1 (2026-08-19), constant risk, size inverse to regime volatility, "normal in calm", "NOT a
blanket cut on any change", activation waiting on a scored detector; R-CL04-1 at option A since
2026-11-16. The research (section 16) splits at A grade on whether vol-keyed de-risking survives out
of sample (Moreira & Muir for; Cederburg et al. against, by estimation and structural instability),
and has nothing at all on sizing by a regime-EXIT probability. **Why they disagree:** an unbuilt
intent — the monitor was built to answer fragility for a sizing rule nobody wrote — and a labeller
whose switch rate the monitor learns as hazard.

**Refined, for step 4 (each a candidate, none adopted):**

- **B-S** single-asset tiers, the estimator alone (section 15's B in world S).
- **D-S, the regime predictor's composition** — tiers RELEASED by fragility: in a stressed state s,
  m = t_s + (1 − t_s) F_s(p), where t_s is the state's tier and F_s the empirical CDF of the
  monitor's p within state s on the fit window; in the calm state m = 1 always. The monitor is used
  for what it is for: a stressed regime that is about to END gives size back before the label clears.
  That answers E3 (the crisis cut pays for the rebound) with the monitor's RANKING, never its level,
  so its over-confidence cannot move size. In calm it never cuts, so "normal in calm" holds.
- **C-S rank** fragility alone (section 15), kept as the monitor's own control.
- **(b) inverse vol**, cap 1, the continuous vol-keyed comparator break 7 demands.
- **World X** (B-X and C-cut-X) reported over the same window, the November episodes included, as
  the hand requires; it decides nothing, being broken already in section 15.

**The test must not be the window step 1 has seen.** It decides on an UNTOUCHED universe: cached US
equities never read by any F11 or CL-04 run (mechanical rule in step 4), each held long, the same
fit end and the same window as world S. The held book in world S is scored beside it and must agree.

**RECOMMENDATION.**

1. **Sizing: A stands — constant size, 1.0 / 1.0 / 1.0 — provisionally, until step 4 reports.** No
   option that runs today passes, and the one that passes (B-S) passed on a seen window against an A
   source that predicts exactly this failure out of sample. If step 4's untouched test passes B-S or
   D-S, the recommendation becomes that scheme, PROVISIONAL, to Hussain with its break-test — never
   wired before his ruling (R-RGM-1's unruled multipliers; R-CL04-1's re-ask).
2. **Build the regime predictor now, whatever the verdict** (Hussain, 2026-12-10): one call,
   `regime_forecast.RegimePredictor`, at the seam `RegimeForecaster` already was, folding the causal
   estimator (`FilteredLabelDetector`, or the cross-asset estimator), the decay monitor and a
   forecaster; the R-EST-16 haircut on the acting fragility with the raw kept beside it; each missing
   component named; `cross_asset_loop` re-pointed to it with its record byte-identical. Wired to no
   sizing consumer.
3. **The fragility threshold stays unbuilt.** `ExitAssessment.is_fragile` keeps refusing; D-S uses
   a rank, not a cut, so step 4 introduces no threshold either.

**Break-test of this recommendation (the seven items).** Reused holdout: the step-4 decision is on an
untouched universe; the held book's window is seen and is reported as seen. Hindsight labels: causal
labels only; the CL-973 back-labels are excluded (break 6). Small N per cell: DISLOCATION in world X has
19 forward bars and no model, so X decides nothing; world S's states each hold 11,000+ fit
observations. Uncounted trials: step 1 ran 3 schemes × 2 worlds plus the contaminated re-run; step 4
adds 4 candidates; all are counted in the results. Cost differences: registry side costs on every
exposure change, turnover reported. A settled ruling it re-opens: none — A stands; the re-ask is
R-CL04-1's own clause, and R-EST-16 is applied as ruled. An existing module it duplicates: none — the
predictor is built INTO `regime_forecast`, the existing seam, not beside it; `tools/capability_inventory.py
--check predictor` finds no library module that composes them (only gate scripts).

## 18. Step 4 — pre-registration of the regime-predictor sizing run (session A1, 2026-12-10, before any gate code)

Written and committed after section 17 and before `scripts/mc_cl1370_predictor_sizing.py` exists. The
gate is committed alone after this; the results cite this section's commit.

**Gate:** `scripts/mc_cl1370_predictor_sizing.py`. It imports the step-1 machinery from
`research/R-CL04-step1-break.py` (committed in a7b09d81) and `scripts/mc_cl04_regime_sizing.py`'s
loaders, read-only on the live root. It never reads `data/tester/t1_state.jsonl` (HELD).

**Worlds.**
- **U, the untouched universe (deciding).** From the live cache, every `*_US_daily.csv` with at least
  5,000 rows, sorted by name; drop `mc_f11_regime_modules.SINGLE_UNIVERSE`, drop the first 12 so
  chosen (the F11 holdout, already read), drop any whose symbol is a held-book instrument; take the
  next 12. Each is held long (position 1 on every bar), equity side cost from the registry
  (`SIDE_COST_BY_CLASS["equity"]`). Closes read by `mc_f11_regime_modules._load_closes`.
- **S-book (deciding).** The 13-strategy held book, world S of section 15.
- **X-book (reported, decides nothing).** World X of section 15, window 2023-07-31 to the newest call,
  which holds the 2026-11-20..23 and 11-25 dislocations.
- U and S: labels `regime_estimator.filtered_labels` per instrument; monitor `regime_exit.fit` on each
  world's own bars through **2019-12-31**, effective 2020-01-01, covariates
  `mc_f11_regime_modules._single_covariates`; scored window 2020-01-01 to each series' newest bar.

**Schemes** (section 17): A constant; (b) inverse vol, cap 1, σ* the median EWMA on bars through the
fit end; B-S tiers m_s = min(1, σ_calm/σ_s) from fit-window bars; C-S rank m = 1 − 0.5 F(p); D-S
m = t_s + (1 − t_s) F_s(p) in a stressed state and 1 in calm, F_s the within-state CDF of p on the fit
window. In X-book: B-X and C-cut-X as section 15. A BASE_RATE answer never moves size. Every
multiplier is decided at t−1's close and pays the side cost on every exposure change.

**Deciding inputs, each with its basis (R1):**
- U_window_bars: decision bars of world U in the window, counted from its decision times before any return is read; minimum 250, R-EST-5's floor (cited in `regime_exit` and `parameter_store`)
- S_window_bars: decision bars of world S-book in the window, counted the same way; minimum 250, the same floor
- fit end 2019-12-31: chosen a priori before section 15's first run, so 2020 and 2022 are scored
- 0.5 cut floor and the σ rule: section 6, chosen a priori
- materiality 0.05 Calmar: chosen a priori, about 5 % of A's Calmar in world S (1.043, section 15), so a difference smaller than one twentieth of the baseline is not read as a gain
- placebo 200 rotations of at least 60 bars: section 6, chosen a priori

Deciding inputs: U_window_bars, S_window_bars

**Seeds.** Placebo seed 20261210 (fixed) and 20261211 (fresh). A verdict stands only where both seeds
give it.

**Decision rule, fixed now.** A scheme PASSES in a world when all hold, on the equal-weight book:
1. max drawdown improves by at least 20 % relative to A;
2. Calmar is at least its exposure-matched constant's plus 0.05;
3. Calmar beats at least 95 % of the placebo draws, under each seed;
4. at L = 3 bars later, at least half of its Calmar gain over the matched constant remains.

A scheme is RECOMMENDED for ruling only if it PASSES in U AND in S-book. **The decay monitor adds
value** (Hussain's question) only if D-S is recommended AND D-S's Calmar exceeds B-S's by at least 0.05
in U AND in S-book. If no scheme is recommended, A stands and the predictor ships wired to nothing.

**Plants.**
- GREEN: A reproduces each series' unmanaged path (every multiplier 1, zero sizing turnover).
- GREEN (the test can see timing): B-S on `regime_estimator.smoothed_labels` (hindsight) must beat at
  least 95 % of its placebos in U. If it does not, the placebo cannot detect timing and the run reads
  INCONCLUSIVE, not FAIL.
- RED: D-S with p shuffled WITHIN each state (seed 20261210) must NOT satisfy the "monitor adds value"
  clause. If it does, that clause cannot tell the monitor from noise and the run reads INCONCLUSIVE.

**Reported beside, deciding nothing:** turnover per scheme; per-strategy figures with MCK (S-BG-14325)
and PSO (S-BG-15164) named; every scheme in X-book and in S-book over 2023-07-31 onward, the November
dislocations included, with each scheme's multiplier on 2026-11-20, 11-23 and 11-25.

**Counted trials.** Section 15: 3 schemes × 2 worlds, plus the contaminated re-run. This run: 5
schemes in U and S-book, 2 in X-book, 2 plants. All are reported.

## 19. Step 4 — results against the pre-registration at a1de7a71 (session A1, 2026-12-10)

ONE scored run of `scripts/mc_cl1370_predictor_sizing.py` as committed alone in c2aa889c, after the
pre-registration a1de7a71. Record: `artifacts/mc_cl1370_predictor_sizing/run_20261210.json`. The
feasibility block was read before any return was scored: U_window_bars 1,744 and S_window_bars 1,914
decision bars, each against its minimum of 250. Universe U, by the mechanical rule: AEP, AES, AFL,
AIG, AIZ, AJG, AKAM, ALB, ALGN, ALL, AMAT, AME (US), held long. The held book: 13 strategies, none
skipped. Window 2020-01-01 to 2026-12-09/10. The paper book was not read.

**Outcome, by the pre-registered rule: INCONCLUSIVE.** The GREEN plant failed. B-S on hindsight
(`smoothed_labels`) tiers beats only **72 %** of its placebos in U, against the 95 % the placebo
clause needs. So in U the placebo cannot tell genuine timing from a rotation, and section 18 says such
a run reads INCONCLUSIVE, not PASS or FAIL. The RED plant held: D-S with fragility shuffled within state
reads Calmar 0.380 in U and 1.053 in S, under B-S in both, so the "monitor adds value" clause can tell
the monitor from noise.

**What the run read, equal-weight book, seed 20261210 (seed 20261211 identical except the placebo
shares in brackets):**

| world | scheme | CAGR % | max DD % | Calmar | mean m | matched Calmar | placebo beaten | Calmar at L = 3 | turnover/yr | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| U | A | 15.06 | −40.66 | 0.370 | 1.000 | — | — | — | 0.0 | — |
| U | inverse vol | 11.17 | −24.45 | 0.457 | 0.844 | 0.368 | 93.5 % (93.5) | 0.376 | 3.5 | no (placebo, lateness) |
| U | B-S tiers | 8.90 | −20.68 | 0.431 | 0.796 | 0.367 | 86.5 % (81.0) | 0.396 | 6.8 | no (placebo, lateness) |
| U | C-S rank | 9.52 | −27.72 | 0.343 | 0.712 | 0.365 | 40.5 % (39.5) | 0.346 | 7.1 | no (three clauses) |
| U | **D-S release** | 13.19 | −25.70 | **0.513** | 0.903 | 0.369 | 100 % (100) | 0.442 | 7.2 | **all four** |
| S | A | 18.17 | −17.42 | 1.043 | 1.000 | — | — | — | 9.7 | — |
| S | inverse vol | 14.66 | −12.74 | 1.150 | 0.902 | 1.029 | 88.5 % (85.0) | 1.075 | 10.1 | no (placebo, lateness) |
| S | **B-S tiers** | 15.07 | −10.18 | **1.480** | 0.860 | 1.024 | 99.5 % (100) | 1.401 | 10.3 | **all four** |
| S | C-S rank | 13.08 | −11.49 | 1.139 | 0.746 | 1.008 | 97.5 % (95.0) | 1.146 | 10.4 | all four |
| S | **D-S release** | 15.82 | −12.55 | 1.261 | 0.928 | 1.033 | 100 % (99.5) | 1.171 | 11.5 | **all four** |

- **Recommended by clauses 1-4 in U AND S:** D-S only. **Monitor adds value:** NO. D-S beats B-S by
  0.082 Calmar in U but trails it by 0.219 in S, and the clause needs ≥ 0.05 in both.
- **Over 2023-07-31 onward** (reported), D-S is BELOW its matched constant in both worlds: U 0.511
  against 0.680, S 1.627 against 1.649. Its gain on 2020-26 comes from 2020 and 2022.
- **The November dislocations** (mean book multiplier on 2026-11-20 / 11-23 / 11-25). U: B-S 0.68,
  D-S 0.89 / 0.86 / 0.85. S: B-S 0.69 / 0.69 / 0.61, D-S 0.79 / 0.78 / 0.75. Unlike world X (section
  15.3, break 2), the single-asset estimator did cut on those days.
- **World X, reported** (2023-07-31 to 2026-12-09, through the dislocations), is as in section 15: B-X
  Calmar 1.301 against matched 1.644 (beats 8 % of placebos), C-cut-X 1.402 against 1.648 (27 %).
- **Trials counted:** 5 schemes × 2 deciding worlds × 2 seeds, 2 X schemes, 2 plants, plus section
  15's 6 and its contaminated re-run.

**What this means, read strictly.**
1. **A stands.** An INCONCLUSIVE run recommends nothing for ruling. R-CL04-1 option A (constant size)
   remains in force.
2. **Hussain's question, "is the decay monitor what we should be checking?"**, has a measured answer.
   Folded with the estimator as D-S, the monitor turns a tier scheme that FAILS on the untouched
   universe (B-S) into one that clears every clause there. The red plant shows that is not noise. But
   on the held book the estimator alone does better, and since mid-2023 neither beats holding less at
   a constant. The fold is worth carrying forward; it is not yet evidence for sizing.
3. **Why the green plant failed is itself a finding.** On 12 long-only single stocks, 2020 to 2026,
   even hindsight-labelled tiers beat only 72 % of rotations. Most of the timing value there sits in
   two crash windows, and a rotation that lands a cut on 2020 or 2022 captures it too. A placebo of 200
   rotations over one seven-year window cannot resolve two episodes. That is small N, recorded rather
   than tuned away. The test that can resolve it is FORWARD: the shadow record.

**Provisional recommendation (to Hussain via amos-assistant, with its break-test):** A stands. Add D-S
and B-S, computed by the regime predictor, to the shadow record beside paper P&L, and re-ask on the
existing R-CL04-1 trigger. No sizing consumer is wired.

## 20. Step 4 — pre-registration of the replication that repairs F2 (session A1, 2026-12-10, before the wrapper exists)

**Why.** `tools/ask_readiness.py` read section 19 NOT READY on one finding, F2. Section 18's bold label
"Deciding inputs, each with its basis (R1):" stands on a line that begins with the words the
feasibility reader looks for, so it read that label as the declared list. The gate's block names
U_window_bars and S_window_bars. Section 18 is not edited after its results. The repair is a
replication of the same run under a pre-registration that declares its inputs on a bare line.

**Nothing about the test changes.** Universe, worlds, schemes, fit end, window, seeds, plants,
materiality and the four-clause rule are section 18's, verbatim by reference. The gate under test is the
one committed in c2aa889c, pinned here by its git blob:

- `scripts/mc_cl1370_predictor_sizing.py` at blob 42d1434199b6e86c28e2f9490f28a3c3f90d363b

This test's own gate, committed alone after this section, runs it unchanged and writes its record
under its own folder:

- `scripts/mc_cl1370_replication.py`

**Deciding inputs, provenance as section 18** (decision bars of each world in the window, counted
from its decision times before any return is read; minimum 250, R-EST-5's floor).

Deciding inputs: U_window_bars, S_window_bars

**Decision rule.** Section 18's, unchanged. In addition, the replication must reproduce section 19's
figures exactly; the run is deterministic, with no clock and fixed seeds. Any difference is reported
as a finding about the gate, not averaged.

## 21. Step 4 — results of the replication, against the pre-registration at c6379cd5 (session A1, 2026-12-10)

ONE run of `scripts/mc_cl1370_replication.py`, committed alone in 24286adb after the pre-registration
c6379cd5. It ran the gate under test, `scripts/mc_cl1370_predictor_sizing.py` at blob 42d14341,
unchanged. Record: `artifacts/mc_cl1370_replication/run_20261210.json`. The feasibility block was read
before scoring: U_window_bars 1,744, S_window_bars 1,914, each against a minimum of 250.

**Reproduced exactly: 0 differing fields** against section 19's record (the R24 literal aside, which is
the wrapper's own). **Outcome: INCONCLUSIVE**, for section 19's reason: the GREEN plant failed (72 %).
Every figure and reading in section 19 stands as this run's, and its recommendation stands as this
note's: **A stands (constant size); D-S and B-S go to the shadow record through the regime predictor;
nothing is wired to sizing** until Hussain rules on R-CL04-1's re-ask.

## 22. Step 4 — pre-registration of the second replication, which repairs F2 again (session A1, 2026-12-10, before its wrapper exists)

**Why.** Section 21 reads NOT READY, again only on F2. In section 20 I wrote the input label in bold,
beginning with the same two words the feasibility reader matches, and it read that label as the list.
This was my error, made a second time, and it was avoidable: the parse was not checked before the
commit. It was checked for this section: `prereg_feasibility.declared_inputs` on this section's text
returns exactly the two names below. Sections 18 and 20 are not edited.

**Nothing about the test changes.** Section 18's design and rule apply, by reference. The gate under
test is pinned by its git blob:

- `scripts/mc_cl1370_predictor_sizing.py` at blob 42d1434199b6e86c28e2f9490f28a3c3f90d363b

This test's own gate, committed alone after this section:

- `scripts/mc_cl1370_replication2.py`

Input provenance is section 18's: decision bars of each world in the window, counted from decision
times before any return is read, with a minimum of 250 (R-EST-5's floor).

Deciding inputs: U_window_bars, S_window_bars

**Decision rule.** Section 18's, unchanged, and the run must reproduce section 19's record exactly.

## 23. Step 4 — results of the second replication, against the pre-registration at b5197761 (session A1, 2026-12-10)

ONE run of `scripts/mc_cl1370_replication2.py`, committed alone in e46f3eea after the pre-registration
b5197761. It ran the gate under test, `scripts/mc_cl1370_predictor_sizing.py` at blob 42d14341,
unchanged. Record: `artifacts/mc_cl1370_replication2/run_20261210.json`. The feasibility block was read
before scoring: U_window_bars 1,744, S_window_bars 1,914, each against a minimum of 250.

**Reproduced exactly: 0 differing fields** against section 19's record. **Outcome: INCONCLUSIVE**: the
GREEN plant failed (hindsight tiers beat 72 % of placebos in U). Section 19's figures and reading stand.
**The recommendation, PROVISIONAL, goes to Hussain via amos-assistant:** A stands (constant size); the
regime predictor carries D-S and B-S into the shadow record; nothing is wired to sizing until he rules
on R-CL04-1's re-ask.

**Break-test of the recommendation:**
- Reused holdout: U was untouched before this run; the held book's window was seen in section 15, and
  that is said.
- Hindsight labels: causal labels only; the hindsight labels appear only as the GREEN plant.
- Small N: two crash windows in seven years. That is why the run is INCONCLUSIVE rather than a pass.
- Uncounted trials: all are counted in section 19.
- Cost: registry side cost on every exposure change; turnover is reported.
- A settled ruling re-opened: none, since A stands.
- A module duplicated: none; the predictor sits at the existing seam.

*Dated note, 2026-12-22 (session A5; Hussain's standing rule of 2026-12-22, ledger addendum 1833 a0c0dc31, "can
we make sure if you need access to literature you ask instead of reading abstracts"; amos-assistant's word to mark
them now):* **the section 7 rows read at ABSTRACT depth are NOT USED** until a full text is read:
- L3 Liu, Tang & Zhou 2019, JPM
- L4 Barroso & Detzel 2021, JFE
- L6 Bongaerts, Kang & van Dijk 2020, FAJ
- L10 Ang & Bekaert 2002/2004; Nystrup et al. 2015/2018; Bulla et al. 2011
- L11 Kritzman, Page & Turkington 2012, FAJ (already NOT USED at the table near the end)
- L12 Grobys et al. 2025, FMPM (abstract plus excerpts)

What loses its support, read in place, never rewritten:
- "fails out-of-sample across the broad universe (L2, L3, L4)" now rests on L2 alone.
- "the A sources L2, L3, L4 and L7" are L2 and L7.
- "Not crypto: L12" rests on the 80 bps/side cost against L1's break-even alone.
- E4's (L6, Wang & Yan) rests on Wang & Yan alone.
- (c)'s out-of-sample regime-switching claims (L10, L11) rest on nothing read.

No verdict of this note is re-scored here. The citations went to amos-assistant for Hussain's request file. Where
an open-access full text is read, a later dated note restores the row with its path or URL and what the full text
says.

*Dated note, 2026-12-22, later the same day (session A5; addendum 1833's rule): the section 7 rows, read at FULL
TEXT where an open copy exists.* Every page was read: by me for L6, and by an agent of this session for the rest,
from the PDF's extracted text, run under `py -I` in a scratch directory. Copyrighted texts are not committed;
each is cited by URL and sha256 prefix. Rows below marked **restored** count again, on the reading given here,
which replaces the section 7 row's wording where they differ.

**L8 is added to the NOT USED list.** Section 7 marks it "SECONDARY, unverified numbers", so its full text was
never read. Barroso & Santa-Clara 2015, JFE 116(1):111-120, DOI 10.1016/j.jfineco.2014.11.010: no open copy.

- **L6 restored**: Bongaerts, Kang & van Dijk 2020, FAJ 76(4):54-71, DOI 10.1080/0015198X.2020.1790853. Read
  in full from https://repub.eur.nl/pub/130215/Bongaerts-Kang-van-Dijk-Conditional-volatility-targeting-2020-FAJ.pdf
  (open access, CC BY-NC-ND), sha256 6c2c838342769da8. Grade E (PR). It is double-blind refereed (Editor's
  Note), and the authors report no conflicts.
  - "Plain targeting can lead to markedly greater drawdowns": SUPPORTED. Table 1, 1982-2019, net of 3-5 bps
    futures costs: the implementable conventional strategy RAISES max drawdown in the UK, Canada, Australia and
    Hong Kong "by 4.0%-34.4%" and expected shortfall "in 8 out of 10 markets, including the US".
  - "Acting at the extremes only helped in all markets": PARTLY. Table 3: drawdown fell in every market
    "except the UK" (average 6.6%) and expected shortfall in 9 of 10. Sharpe rose in all 10 but was
    "statistically significant only for the US and Hong Kong". Among US factors only momentum improves; size,
    value, profitability and investment Sharpe all fall.
  - It independently confirms that the Moreira-Muir / Harvey scaling constant is look-ahead
    (`k_scaled` "chosen ex post", p.3). That is the point the NOT USED L3 makes. It does not reproduce L3's
    68-93 % figure.
- **L10, read where open; the row's claim "regime-switching allocation beats static out-of-sample" is NOT
  established by what was read:**
  - Ang & Bekaert 2002, RFS 15(4):1137-1187, DOI 10.1093/rfs/15.4.1137. Published version, from Bekaert's
    Columbia page, sha256 a3ebba46ea01f0de. **NOT SUPPORTED: it has no out-of-sample test.** Its gains are
    model-implied certainty equivalents from a full-sample process fitted to 1970-1997. Regimes are assumed
    known, with no costs (p.1140, p.1182). Ignoring regimes costs "between 0.21 and 0.38 cents per dollar" over
    one year at gamma 5, and about 2.70 cents with the short-rate model. The i.i.d. weights "may serve as good
    proxies" (p.1156).
  - Ang & Bekaert, "How do Regimes Affect Asset Allocation?". **Draft of 30 April 2002**, not the published FAJ
    60(2) 2004 article (DOI 10.2469/faj.v60.n2.2612, not read); Columbia inquire.pdf, sha256 5ffb32195387214e.
    **PARTLY.** It runs a genuine expanding-window out-of-sample test, 1985-2000, re-estimated monthly.
    - All-equity Sharpe: RS 1.07 against non-RS 0.90. US timing at gamma 5: 0.43/0.47 against static 0.32.
    - In-sample, static wins (0.59 against 0.50).
    - No costs: "we exaggerate the performance of the models, because we do not take transaction costs into
      account" (p.16). No significance test.
    - The gain is driven by the US rising and Japan falling, with a large Japan short. The authors write "we do
      not want to claim that the success of the RS strategy shown here is a good indicator for future success"
      (p.10-11).
  - Bulla et al., **MPRA 21154 working paper of 7 January 2010**, not the published JAM 12(5) 2011 version
    (DOI 10.1057/jam.2010.27, not read); sha256 22caca8fb8ca53b2. **PARTLY, against BUY-AND-HOLD, not a static
    allocation.**
    - The test is a rolling 2000-day HMM, switching between 100 % index and 3 % cash, with 10 bps one-way costs.
      Out-of-sample Sharpe: S&P 0.390 to 0.577, DJIA 0.417 to 0.646; volatility falls about 41 %.
    - No significance test. The k=6 filter was chosen with no holdout ("non-negligible impact"). The
      evaluation dates are not stated.
  - Nystrup et al. 2015 (JPM 42(1):103-109, DOI 10.3905/jpm.2015.42.1.103) and Nystrup, Madsen & Lindström 2018
    (Quant. Finance 18(1):83-95, DOI 10.1080/14697688.2017.1342857): NO open full text. Still NOT USED.
- **L11 stays NOT USED**: Kritzman, Page & Turkington 2012, FAJ 68(3):22-39, DOI 10.2469/faj.v68.n3.3 (a
  correction is in v68 i5). No open copy. State Street sells regime "Indicators" (its 2023 page), and the
  authors' 2012 affiliations are unverified.
- **L12 restored**: Grobys, Kolari, Sandretto, Shahzad & Äijö 2025, "Cryptocurrency momentum has (not) its
  moments", FMPM 39(4):443-476, DOI 10.1007/s11408-025-00474-9. Published version, CC BY 4.0, Springer PDF,
  sha256 dc590a2d4acfa9b3. **PARTLY.**
  - The mean rises: plain 0.71 %/wk (t 0.83) to 1.86 %/wk (t 2.09) at j=8. Top-30 equal-weighted, 404 weeks,
    April 2016 to December 2023.
  - "Tail exponents statistically UNCHANGED" is the authors' assertion (p.446), but the only test is each
    exponent against 3 (Table 6: plain 2.87, managed 2.94 / 3.30 / 3.27; none rejects). There is no equality
    test. In the value-weighted robustness check, j=4 gives 4.34, significantly above 3 (Table 9).
  - No out-of-sample test and no costs. One week is 37 % of the compounded return (p.457).
  - Read as: vol-scaling crypto momentum is NOT shown to reduce tail risk. That is weaker than "tails unchanged".

What moves, read in place:
- "Fails out-of-sample across the broad universe (L2, L3, L4)" rests on L2. L6's full text adds that conventional
  targeting fails to improve consistently across 10 markets, net of costs.
- (c)'s regime-switching support is a no-cost 2002 draft its authors disclaim and a buy-and-hold comparison: weak.
- "Not crypto: L12" stands on the weaker reading above, plus the cost against L1's break-even.

Still NOT USED, with their citations sent to amos-assistant for Hussain's request file: L3, L4, L8, both Nystrup
papers, L11, and the published versions of the Ang & Bekaert 2004 and Bulla 2011 articles.

*Dated note, 2026-12-22 (session A5; amos-assistant's routing under addendum 1833): do the full texts move what
R-CL04-1 ruled? NO.* R-CL04-1 (option A, 1.0 / 1.0 / 1.0; RULED 2026-11-16, re-ask RULED "yes" 2026-12-10)
rested on four things. Here is each, re-read:
- **Section 10's pre-registered decision rule, failed by every scheme.** Derived from data, grade D. No literature
  touches it.
- **The placebo and lateness results.** Ours (D); untouched.
- **A sources L2, L3, L4, L7.** L3 and L4 are NOT USED (no open full text). L2 and L7 were read at PRIMARY depth and
  stand. The A basis loses two of its four citations and keeps its own measurement, which was the deciding leg.
- **What the newly read full texts add:**
  - L6 (Bongaerts et al. 2020, read in full) is evidence FOR one candidate, a conditional, extremes-only scheme. Net
    of costs it cut index drawdown in 9 of 10 markets; Sharpe rose in all 10 but only 2 significantly; among factors,
    momentum only.
  - That is the scheme experiment E4 already names ("(b) with a dead band"). It is grade E (PR), not A, and it was
    tested on index futures and factor portfolios, not this book. A is "no multipliers YET; shadow-record; re-ask
    on forward evidence or when E1-E4 report". L6 strengthens the case for running E4. It does not show that this
    book's held-out test was wrong.
  - L10 read in full is weaker than written (no out-of-sample test in Ang & Bekaert 2002; a no-cost, disclaimed 2002
    draft; Bulla against buy-and-hold). That further supports NOT sizing by regime, which is what A says.
  - L12 bore on option C (not chosen). Its weaker reading changes nothing ruled.

So the ruling stands; no re-ask. One thing to carry forward: when E4 is pre-registered, L6's conditional design (top
and bottom realised-vol quintiles, unscaled otherwise, 200 % cap) is the read source to shape it.
