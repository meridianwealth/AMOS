# R-F59 — a shadow-proposal generator for D7's FIRST Stage-1 adaptation class

*Written 2026-10-09 by the session folding cluster `F59-D7-CLASS-UNPROPOSED`
(fault `CL-168`). The question is not "can we propose something about the
regime estimator" — it is **what occasion, measured on market data, justifies a
proposal, and what statistic may declare it**. Three of this note's own
candidate designs were refuted by measurement before anything was built; §6
names them, because the refutations are the load-bearing part.*

---

## 1. THE GAP, NAMED BEFORE THE BUILD (R3)

**What is missing.** D7 §4 grades **two** adaptation classes shadow-testable at
Stage 1. `adaptive_apex/research/shadow_proposals.py` emits proposals in one of
them, and its own docstring asserts the other does not exist:

> *"Only the universe response (which arms to hunt) is raised, because only
> that is graded Stage-1 by D7."*
> — `adaptive_apex/research/shadow_proposals.py`, module docstring

D7 §4's table says otherwise, verbatim:

| Adaptation class | Driven by | Earliest meaningful shadow evidence |
|---|---|---|
| Regime thresholds, volatility-conditioned sizing, signal decay | Market data | **Stage 1** (PAPER) |
| Universe and eligibility responses | Market and reference data | **Stage 1** (PAPER) |

That is **R4 clause (a) in pure form — a contradiction between two owners IS
the finding**, and it is the whole of `CL-168`.

**What the estate does in the gap's absence.** `adaptive_apex/health/
milestone_score.py` `read_adaptation_record` reads Stage-1 exit measure 7
("scored adaptation-proposal record for the testable classes") and returns
`UNMEASURED / NO_INSTRUMENT`, because `proposal_generators()` maps only the
second class. MEASURED 2026-10-09: `data/loop_state/bg_proposals.jsonl` holds
**44 rows over 22 sweeps, 2026-09-19 → 2026-10-08, 0 raised**, every
`considered` row carrying the same declined reason — *"funnel FLOWING: no
starvation to respond to"*. The one wired class has had no occasion in 22
consecutive sweeps, so **measure 7 cannot close by running**; it needs a second
generator whose occasion is market data rather than a funnel state.

**What this mechanism does that the check does not require.** The check wants a
record with one scored campaign. The mechanism instead (a) applies a
serial-dependence correction without which the occasion statistic is
oversized by a factor of 18–30 on this estate's own series, (b) bounds every
proposal by the parameter's own documented purpose and **declines, with both
figures written, where the bound binds** — which it does on 6 of 10
instruments today, (c) scores **both** forecast heads from market data, so no
proposal's claim waits on a human act, and (d) names the class's other two
parameters ABSENT with what the estate holds instead, rather than letting one
covered parameter imply a covered class.

---

## 2. LEG ONE — THE GRADED SOURCES

The object is a **quantile threshold whose realised exceedance rate is being
compared with its declared level**. That is the subject of the VaR-backtesting
literature, which is mature, peer-reviewed and replicated; it is the right
literature and it is not a loose analogy — a volatility threshold set at the
0.70 quantile of past volatility makes exactly the claim a VaR number makes,
that 30% of future observations exceed it.

| Grade | Source | What it establishes | Read from source? |
|---|---|---|---|
| A | Christoffersen, P. (1998), "Evaluating Interval Forecasts", *International Economic Review* 39(4):841–862 | The three properties of a hit sequence: **unconditional coverage** P(I=1)=p, **independence** P(I=1 \| F) = P(I=1), and **conditional coverage** as their joint test | **CITED AND NOT QUOTED** — paywalled. Its three properties are quoted at one remove from the two reviews below, which state them in the same terms |
| A | Campbell, S. (2005), "A Review of Backtesting and Backtesting Procedures", Federal Reserve FEDS 2005-21 (later *Journal of Risk*) | Unconditional-coverage tests have **low power at realistic sample sizes**, and the independence property is a *strong* restriction | **QUOTED FROM SOURCE** (PDF extracted) |
| A | Nieto, M.R. & Ruiz, E. (2016), "Frontiers in VaR forecasting and backtesting", *International Journal of Forecasting* (Manchester eprint of the review) | Kupiec's POF test is weak at one-year samples and **"may fail to reject a model that produces clustered violations"** | **QUOTED FROM SOURCE** (PDF extracted) |
| A | Christoffersen, P. & Pelletier, D. (2004), "Backtesting Value-at-Risk: A Duration-Based Approach", *Journal of Financial Econometrics* 2(1):84–108 | Duration-based tests have materially more power than the Markov independence test | **CITED, quoted at one remove** via Nieto & Ruiz's own sentence listing it |
| A | Pesaran, M.H. & Timmermann, A. (2007), "Selection of estimation window in the presence of breaks", *Journal of Econometrics* 137(1):134–161 (working version Jan 2006) | **THE SOURCE THAT ARGUES THE OTHER WAY**: it can be *optimal* to keep pre-break data in the estimation window | **QUOTED FROM SOURCE** (PDF extracted) |

**Campbell (2005), quoted:**

> *"these tests are known to have difficulty detecting VaR measures that
> systematically under report risk. From a statistical point of view these
> tests exhibit low power in sample sizes consistent with the current
> regulatory framework, i.e. one year."*

> *"The problem of low power may be ameliorated to some extent by increasing
> the sample over which the test is constructed."*

> *"Independence Property — the unconditional coverage property places a
> restriction on how often VaR violations may occur. The independence property
> places a strong restriction on the ways in which these violations may
> occur."*

**Nieto & Ruiz, quoted:**

> *"One advantage of Kupiec's POF (1995) test is that it is simple to implement
> and use. It is statistically weak if a sample size consistent with a
> framework of one year is used. Also, the test only considers the frequency of
> losses and not the time when they occur. Therefore, it may fail to reject a
> model that produces clustered violations."*

> *"duration based likelihood ratio tests … have considerably better power in
> many cases compared to traditional violation-based approaches"* — and the
> same review records that these duration tests *"have relatively small power
> for realistic sample sizes (Haas, 2007)"*.

**Pesaran & Timmermann, quoted — the other way:**

> *"In situations where a regression model is subject to one or more breaks it
> is shown that it can be optimal to use pre-break data to estimate the
> parameters of the model used to compute out-of-sample forecasts."*

> *"In practice when this assumption cannot be maintained and both the time and
> size of the breaks are unknown the optimal choice of the observation window
> will be subject to further uncertainties that make exploiting the
> bias-variance trade-off difficult."*

**What the other-way source actually costs this design.** The measurement in §3
finds the estimator's expanding quantile window carrying a high-volatility past
into today's threshold, and the obvious reading is *"shorten the window"*.
Pesaran & Timmermann refuse that reading as a general rule: pre-break data buys
variance reduction that can outweigh its bias, and with the break time and size
unknown — which is this estate's position exactly — the trade-off cannot be
exploited reliably. **So this build proposes nothing about the window.** It
proposes only the parameter the live labeller already takes, and records the
window as the measured *cause* rather than as the recommended fix.

---

## 3. LEG TWO — THE MEASUREMENT ON OUR OWN STORES

All figures **derived from data** on 2026-10-09, from the series the live loop
itself reads (`scripts/run_specifications.load_prices()`, the same loader
`scripts/regime_loop.py` seeds from) and the live causal labeller
(`adaptive_apex/runtime/regime_estimator.filtered_labels`) at its shipped
defaults. Nothing is re-implemented: the hit sequence is
`state != "LOW_VOLATILITY_RANGE"` over that function's own output.

### 3.1 The parameter is live, consumed, and at its a-priori default

`filtered_labels(window, vol_quantile=0.70, min_history=252)` is called at
**three live sites**, every one at the defaults:

* `scripts/loop_background.py:191` — the forward regime weights the creation
  loop reads.
* `scripts/loop_background.py:2509` — the per-instrument gate; `"gate: no
  labels"` drops the cell.
* `scripts/run_specifications.py:1681` — the library backtest's
  `returns_by_regime`, which is what `regimes_declared_in_real_time=True` then
  asserts about.

`vol_quantile=0.70`'s own basis, in the code: *"chosen a priori. The volatile
states are meant to name the tail, not the median bar"*
(`regime_estimator.py:194`). **That sentence is load-bearing in §4** — it is the
bound, cited, not invented.

**The dated fit is NOT the live path, and that matters.** `FittedQuantile
Estimator` and `regime_parameters.py`'s frozen `vol_threshold` (fit span ending
2026-05-21) have **zero callers outside `tests/`** — grepped 2026-10-09. A
build proposing a refit of that threshold would have been proposing a change to
a parameter nothing reads. R4 step 4, who consumes the value, is what found
this.

### 3.2 The realised tail share is 0.083–0.200 against a declared 0.300

Per instrument, over the whole labelled series, for the ten the regime loop
runs (`scripts/regime_loop.py` `PAIRS`):

| Instrument | labelled bars | realised tail share | ρ (p11−p01) | variance inflation | Kupiec LR | **adjusted LR** | q restoring 0.300 |
|---|---|---|---|---|---|---|---|
| BTC-USD | 5,612 | 0.124 | 0.933 | 28.7 | 979.8 | **34.18** | 0.506 |
| ETH-USD | 3,765 | 0.115 | 0.911 | 21.6 | 730.0 | **33.82** | 0.476 |
| ADA-USD | 2,978 | 0.126 | 0.915 | 22.4 | 505.1 | **22.54** | 0.481 |
| ATOM-USD | 2,449 | 0.171 | 0.925 | 25.7 | 217.1 | **8.46** | 0.521 |
| AVAX-USD | 1,938 | 0.087 | 0.896 | 18.3 | 524.5 | **28.69** | 0.467 |
| DOT-USD | 1,924 | 0.136 | 0.916 | 22.9 | 287.1 | **12.53** | 0.471 |
| LINK-USD | 2,990 | 0.119 | 0.914 | 22.2 | 555.5 | **25.05** | 0.446 |
| SOL-USD | 2,055 | 0.083 | 0.930 | 27.6 | 581.1 | **21.08** | 0.369 |
| XLM-USD | 4,131 | 0.200 | 0.932 | 28.4 | 212.8 | **7.50** | 0.573 |
| XRP-USD | 4,497 | 0.196 | 0.935 | 29.8 | 251.7 | **8.45** | 0.564 |

Every adjusted LR exceeds the chi²(1) critical value at the estate's own level
(3.8415 at α = 0.05). **The deviation is not a serial-dependence artefact**, and
the correction is not cosmetic: the raw LRs are 8–30× too large and would have
been reported as overwhelming on a series where the honest statistic is merely
significant.

The correction itself: the hit sequence is a two-state chain with lag-1
autocorrelation ρ = p11 − p01, so the variance of its sample mean is inflated by
(1+ρ)/(1−ρ). ρ is **0.896–0.935** here, which is why the factor is 18–30.
MEASURED across all 51 instruments the loader holds, ρ never fell below 0.89.

### 3.3 The drift is real and directional on three of four majors

First half vs second half of each labelled series:

| Instrument | first half | second half | change |
|---|---|---|---|
| BTC-USD | 0.153 | 0.094 | **−38%** |
| ETH-USD | 0.160 | 0.071 | **−56%** |
| SOL-USD | 0.122 | 0.044 | **−64%** |
| XRP-USD | 0.190 | 0.202 | +6% (flat) |

So the under-coverage has two distinct causes and they must not be merged:
**drift** (BTC, ETH, SOL) and **level** (XRP, flat and still at 0.196). The
generator reports both figures on every row for that reason.

### 3.4 Two things the measurement REFUTED (details in §6)

* The independence leg of Christoffersen's test rejects on **51 of 51**
  instruments (LR 707–5,179). It is useless as an occasion rule here.
* The downstream consequence the design first reached for — the library
  backtest's `len(v) >= 60` bucket floor at `run_specifications.py:1694` — is
  **not breached on any of 51 instruments** (thinnest bucket 61, AVAX-USD 71).
  `regime_conditional` is null on **393 of 1,369** recorded backtest rows
  (28.7%), and the window length is not the cause: the null rows' median
  evaluated window is *longer* (7,169 calendar days) than the present rows'
  (7,534 at p50, 4,805 at p10, n=183 rows carrying both bounds). The null cause
  is elsewhere and is not this fault's.

---

## 4. THE DECISION — what the generator proposes, and what bounds it

**OCCASION (per instrument, per sweep).** The Markov-adjusted unconditional
coverage LR on the live labeller's own hit sequence exceeds the chi²(1)
critical value at α, where α is the estate's existing level —
`hansen_spa.KC4_SIGNIFICANCE_LEVEL = 0.05`, ruled by R-KILL-4 on 2026-08-22,
**imported and not restated**. A second level in one estate is what addendum
477 (a) refused and this build does not introduce one.

**PROPOSAL.** The `vol_quantile` that restores the declared tail share on the
evaluated window, found by bisection on the live labeller itself.

**THE BOUND, AND IT BINDS.** A proposal is raised only if the restoring value
stays **at or above 0.50**. The basis is not a tolerance and not a choice: it is
the parameter's own documented purpose, quoted on every row —
*"the volatile states are meant to name the tail, not the median bar"*. A
proposal that asked the volatile states to name the median or more would be
asking the parameter to stop being what it is.

MEASURED against today's data: **4 RAISE** (BTC 0.506, ATOM 0.521, XLM 0.573,
XRP 0.564) and **6 DECLINE** (ETH 0.476, ADA 0.481, AVAX 0.467, DOT 0.471,
LINK 0.446, SOL 0.369). Every one of the ten clears the occasion; the split is
the bound alone. **The six declines are the finding, not a silence** — on those
six the estimator cannot be recalibrated to its declared share without
violating its own stated purpose, and both numbers are written on the
`considered` row so a reader sees the contradiction rather than an absence.

**TWO FORECAST HEADS, BOTH SCORABLE FROM MARKET DATA.** This is the honest
advance over the universe class, whose `if_applied` head resolves
UNRESOLVABLE unless a human applies the change:

* `no_change` — a distribution over the next H bars' tail-share bucket under
  the CURRENT q, fitted from the instrument's own history of H-bar shares under
  Dirichlet(1) add-one. Scored by Brier against a stated uniform pool baseline
  at the horizon, always.
* `if_applied` — the same distribution under the PROPOSED q, scored at the
  horizon by re-running the **causal** labeller with the proposed value over
  data through the horizon. **No application is needed and no lookahead is
  possible**: q is fixed before the horizon, and `filtered_labels` sets each
  bar's threshold from bars strictly before it. The counterfactual is a
  pre-registered out-of-sample forecast, which is what D7 §2 and §43's G6
  adaptation-calibration evidence actually want.

**BUCKETS**, pre-registered from the declared share d = 1 − q: `ZERO` (exactly
no volatile bar), `THIN` (0, d/2), `AT` [d/2, d], `OVER` (d, 1]. The separate
`ZERO` bucket is **derived from data**: at H = 63 the median window's share is
0.000 for BTC, ETH and SOL, so a partition without it would put most mass in
one cell.

**HORIZON**, selected per instrument: the shortest of (21, 63, 126, 252) daily
bars — the conventional calendar divisions, chosen a priori — whose own
historical bucket distribution puts no more than half its windows in a single
bucket. MEASURED: **126 for eight** of the ten, **63 for XLM and XRP**, with
peak bucket mass 0.358–0.486.

**WHAT IS NOT PROPOSED, and why each is named rather than covered:**

* **The estimation window.** §2's other-way source refuses it as a general fix
  and this estate does not know its own break times. Logged separately, through
  the door, not proposed here.
* **Volatility-conditioned sizing — ABSENT.** Grepped 2026-10-09: the estate
  holds `KELLY_FRACTION` (a ruling, and re-opening a settled ruling is not a
  proposal), `config/system.yaml`'s flat `max_position_size: 0.001`, and
  `testing/evidence_sizing.py`'s evidence shrink. **No parameter conditions
  size on volatility**, so there is nothing in this sub-class to propose. The
  generator records that, with the enumeration.
* **Signal decay — ABSENT.** `alpha/ema_regime_v3.LOOKBACK_BARS = 200` is a
  signal window, not a decay constant, and changing a strategy's lookback is a
  specification act under the registry's pre-registration discipline, not a D7
  parameter adaptation. The decay *response* is owned by T-R14 via
  `research/decay_monitor.py`, which holds no adaptable constant. Recorded with
  that route named.
* **`min_history` — PROBED, NO_OCCASION today.** All ten instruments yield
  1,938–5,612 labelled bars. The probe exists because the occasion is real for
  a newly admitted instrument with a short series, which `prospecting/
  catalogue_discovery.py` can produce; it reports the figure rather than
  nothing.

---

## 5. LEG THREE — THE SIMULATION

`scripts/mc_f59_regime_proposals.py` — planted worlds, fixed seeds plus one
fresh, with the two-way R24 declaration the scanner reads. The plants that must
go RED, each aimed at a way this design could be wrong rather than at a way it
could be miscoded:

1. **The uncorrected statistic.** A stationary world with the measured ρ ≈ 0.93
   and *correct* coverage: the raw Kupiec LR must fire and the adjusted one must
   not. Without the correction the generator would propose on a healthy world.
2. **The bound removed.** A world whose restoring q is below the median: a
   proposal must NOT be raised and the declined row must carry both figures.
3. **A hindsight labeller.** The `if_applied` head scored with a
   non-causal threshold must be refused, not scored.
4. **A degenerate horizon.** A world whose bucket mass sits above the
   concentration rule at every candidate must select the longest and SAY the
   rule did not clear, never silently pick the shortest.
5. **Silence as a pass.** A sweep on which the seam did not run must be
   distinguishable from one that ran and raised nothing.

The GREEN twin: the same stationary world, healthy on the same path, must stay
quiet across the fixed seeds. Two runs must be byte-identical — the L09 session
found its own harness non-deterministic through `hash()` of a world name, so
this one seeds from integers only and the gate diffs its own two runs.

---

## 6. WHAT THE MEASUREMENT REFUTED — three designs dropped before the build

**This is the part to read before changing anything.** Each of these looked
right from the literature and died on our own data.

**(a) Christoffersen's independence test as the occasion rule — REFUTED, and
this is the load-bearing refutation.** It was the obvious choice: the
literature's own answer to serial dependence in a hit sequence. MEASURED: it
rejects on **51 of 51** instruments, LR 707–5,179, p01 ≈ 0.01–0.05 against
p11 ≈ 0.92–0.97. The reason is not a defect in the threshold. **A VaR model is
supposed to be conditional, so its violations should be i.i.d.; a regime label
is supposed to be persistent, and this estate's own R-EST-3 conjunct 3 grades a
transition diagonal of 0.7556 as FAILING a 0.80 floor** — it wants *more*
persistence, not less. An occasion rule that fires on every instrument every
day is not a rule, and one that reads a model's intended property as its defect
is worse than none. **This is the assumption the literature makes about its
object that does not hold of ours**, and it is why the design reconciles the
three sources rather than ranking them.

**(b) Restoring a 0.300 tail share as the proposal, unbounded — REFUTED by its
own arithmetic.** It needs q ∈ [0.369, 0.573], i.e. at or below the median on
6 of 10 instruments, which contradicts the parameter's documented purpose. The
answer was to **declare the bound and write the contradiction** (§4), not to
widen a tolerance — the L09 precedent exactly.

**(c) The library backtest's 60-bar bucket floor as the downstream
consequence — REFUTED as currently biting.** It would have been the strongest
possible basis: a *cited* consumer criterion rather than a statistical one.
MEASURED: 51 of 51 instruments clear it with ≥2 buckets (thinnest 61).
`regime_conditional` is null on 28.7% of recorded backtest rows and window
length does not explain it. So the proposal's basis says, in its own words,
that its downstream benefit is **unproven** — D7 requires a proposal be
*scored*, not be beneficial, and the `if_applied` head is how that gets
settled.

**A fourth thing, found by reading rather than measuring:** the call store
`data/loop_state/regime_loop_calls.jsonl` records no volatility feature and no
threshold, and since CL-123 writes only on a label change or a bar roll. Its
171,802 rows are **2.08% VOLATILE**, which is a change-weighted figure over
~1,400 polls per instrument per bar and is **not** a bar-level rate. Computing
the occasion from that log would have been the forward-exposure mistake
(one point per BAR, never per cycle) in a new place.

---

## 7. THE CHECKS BEFORE ADOPTING (the standing list)

| Check | Verdict |
|---|---|
| **Reused holdout** | No. The occasion and the restoring value are computed on the window up to the proposal date; both heads are scored on bars strictly after it. |
| **Hindsight labels** | No. `filtered_labels` sets every bar's threshold from bars strictly before it, and plant 3 refuses a non-causal counterfactual. |
| **Small N per cell** | **STATED, NOT SOLVED.** Effective sample size is n/(variance inflation) — 74 to 196 over the *entire* history. Detecting a 0.300 → 0.200 shift at α=.05 and 80% power needs n_eff ≈ 165, i.e. ~4,100 bars (11.3 years) at the measured inflation. Campbell's low-power finding, measured on our own series. One proposal proves nothing; the §25 record accumulates, which is what measure 7 asks for. |
| **Uncounted trials** | Ten instruments × two probes per sweep, and the count is written on every campaign row. No instrument is selected after seeing its statistic. |
| **Cost differences** | None reached. No order, no size, no cost model is touched; the proposal is never applied. |
| **A settled ruling it re-opens** | None. α is R-KILL-4's existing level, imported. `KELLY_FRACTION` is explicitly left alone as a ruling. The estimation window is left alone under §2's other-way source. |
| **An existing module it duplicates** | No. `tools/capability_inventory.py --check` run 2026-10-09 for "regime threshold", "signal decay", "volatility sizing" (no match), "shadow proposal" and "adaptive proposal" (the two existing modules, both READ). This imports `runtime/adaptive_proposal` for the A4 gate, `research/cell_prediction` for the §25 classes and Brier, and `runtime/regime_estimator` for the labeller. It re-implements none of them, and it writes its own record rather than sharing `bg_proposals.jsonl`, because the two classes' rows carry different fields and `milestone_score` reads them per class. |

**Agreement:** the three legs agree that the coverage deviation is **real,
measurable and under-powered**, and they agree on the statistic: the graded
sources give unconditional coverage as the testable property and warn that its
power is low at realistic samples; our own stores show the deviation on 10 of
10 instruments with the Markov-corrected LR at 7.5–34.2 and the effective
sample at 74–196, which is that warning quantified; and the planted worlds
require the correction to be present or a healthy world proposes. They
**disagree on one point and it is recorded rather than resolved**: the
literature's independence requirement (Christoffersen 1998, and the
duration tests that strengthen it) treats a clustered hit sequence as evidence
of misspecification, while this estate's own R-EST-3 requires the clustering —
so the independence leg is dropped here, with the reason, and only the
unconditional leg is used.

---

## 8. HONEST LIMITS, CARRIED WITH THE BUILD

1. **Under-powered by construction.** See §7. The record's value is cumulative;
   no single proposal's verdict should be read as evidence about adaptation.
2. **The benefit is unproven.** §6(c). The design knows of no consumer
   criterion that the current parameter currently fails.
3. **Two of the class's three named parameters do not exist** and are recorded
   ABSENT rather than covered. The class is therefore *generated*, not
   *complete*, and measure 7 should be read with that in mind.
4. **One real run raises; it does not score.** The first scored row arrives one
   horizon after the first raise — 63 to 126 bars. Measure 7 moves from
   `NO_INSTRUMENT` to `AWAITING_HORIZON` for this class, which is a move in kind
   and not a close.
5. **Christoffersen (1998) is cited and not quoted.** Its three properties are
   quoted at one remove from two reviews that state them in the same terms; the
   exact wording of the original has not been read from source and shapes
   nothing on its own.
