# R-F174 (2026-11-30) — swing overlay sizing: does a held core under a timing signal add anything a long/flat strategy lacks?

*2026-11-30, session A15, worktree wt-A15, HEAD 048bd12c. Cluster `F174-SWING-OVERLAY-SIZING`, row CL-695, dispatched
from batch B-9 as RESEARCH ONLY to station 3 (ruling-blocked). Nothing in the code is changed. Measurement script
`research/measure_f174_swing_overlay.py`, record `artifacts/f174_swing_overlay/run1.json` (read-only over the live
tree's stores).*

**Four-step: step 1 of 4**

This note carries the ruled four steps for CL-695's ask. This commit is **step 1**: each option broken ALONE on our stores, with the station-3 research (route, inventory, differential, gap, abstract-level graded sources) it stands on. Step 2 (sources fetched and quoted from FULL text), step 3 (the recommendation) and step 4 (pre-registration, gate, results) follow, each its own commit.

## 1. Step 1 — each option broken alone on our stores

### 1.1 Route (R4)

**The claim** (vault `05-build/open-items.md`, CL-695): *"The swing strategies run as standalone long/flat bets with no
core position under them, so on paper they capture about the same share of their instrument's falls as of its rises:
an exposure cut, not yet an edge."* Its Where cell names `adaptive_apex/testing/capital_framework.py` (`size_book`) and
`adaptive_apex/research/spawn.py` (E13 `w_form` flat). Its Why cell: *"A core holding with the swing signal cutting
exposure keeps those rallies while keeping the step-aside."* Needs-a-ruling: *"YES — a change to how the book is sized
is a design Hussain rules on, after a pre-registered simulation of overlay against standalone"*.

* Step 1, our own data: re-measured in 1.5. The row's shape reproduces.
* Step 2, the owner's docstring: `spawn.py` *"The w-form is one of R-CL-09's cases — flat, volatility-scaled,
  extremes-only, or {0,1}"*; `W_FORMS = ("flat", "volatility-scaled", "extremes-only", "binary")`, and spawn refuses any
  other: *"a free-text form is a regime response nobody pre-registered"*. `size_book` docstring: *"ERC on the
  correlation ... scaled to the volatility budget, clipped by the gap budget ... and by gross <= 1"* — each strategy is a
  cell; no cell is a held core.
* Step 6, the ledger: no disposition for CL-695. Addendum 1206's dated note: *"F174 and F176 stay ruling-blocked on
  their own rows (each needs a design ruling)"*. Ledger line ~111417 (F247 / CL-947) keeps F174 among the clusters
  Hussain kept for himself (live money / sizing), so a PROVISIONAL build under `provisional_build.admit` is not open.
* **R4 (c) applies to the row's own words:** "an exposure cut, not yet an edge" is a reading of the shape, and the row
  itself says the window decides nothing. The estate has no statistic that would tell an edge from an exposure cut
  (1.2). That absence is a finding, not an explanation.

### 1.2 Check what exists

`tools/capability_inventory.py --check` for overlay, core_position, size_book, w_form, vol_target, exposure_scale,
up_capture (run 2026-11-30):

| Noun | Found | Bearing |
|---|---|---|
| overlay | `governance/yaml_scalar_edit.py`, `research/design_sims/harmonysim_repro.py` | neither is a sizing overlay |
| core_position, exposure_scale | none | no core-holding form anywhere (Grep agrees) |
| size_book | `testing/capital_framework.py`, `research/sesoi.py` | per-strategy ERC cells, gross <= 1 |
| w_form | `research/spawn.py`, `scripts/mc_f05_spawn_route.py` | R-CL-09's four closed forms, position = signal x w(regime) |
| up_capture | none | `testing/promotion_judge.py` `capture_ratio` is episode extraction against PERFECT timing, not up/down capture |
| buy-and-hold controls | `HOLD-*` and `BH-ISUS-001` paper legs in `data/tester/t1_state.jsonl` | the paper record already carries hold benchmarks |

**R-CL-09 is a settled ruling the overlay re-opens** (ledger line 20972: *"Arms collapsed into one nested test:
position = signal x w(regime), flat w default"*). Core-plus-overlay is `w_c + (1 - w_c) x signal`: non-zero when the
signal is 0, so it is none of the four forms. Admitting it is an amendment of R-CL-09's closed set.

### 1.3 Differential

| Candidate gap | Predicts | Evidence that separates |
|---|---|---|
| **G1, the row's:** no core-plus-overlay sizing form | an overlay improves the book's result over the standalone | **Refuted as an edge fix by identity** (1.4): with daily rebalancing the overlay's return is exactly `w_c x r_instrument + (1 - w_c) x r_standalone`. It adds w_c of buy-and-hold beta, the rallies and the falls alike; the timing's contribution is scaled DOWN by (1 - w_c). On our record the 50% overlay made -3.83% against the standalone's -2.89% (equal weight), because the instruments fell |
| **G2:** no statistic separates timing EDGE from EXPOSURE CUT | the row's verdict cannot be computed by the estate, only eyeballed | Inventory: no up/down capture, no exposure-matched benchmark anywhere. The row had to compute its 59%/55% by hand. Today's measurement shows the standalone is within 0.2 points of its exposure-matched benchmark (1.5) — the question the row asks is answerable only with this statistic |
| G3: the paper record is too short to read either way | no reading yet | True and stated by the row (2-10 weeks); it limits any verdict but is not a missing mechanism |

**Leading reading: G2 is the gap; G1 is a portfolio-beta decision, not an edge fix.** G1 is still a legitimate design
question (do we want a held core at all?), but it is a question about exposure to the instrument, which is money,
the universe and a settled ruling — his.

### 1.4 Gap (R3), named

**Missing:** a measurement, per timing strategy, of whether it beats an exposure-matched holding of its own instrument
— up-capture minus down-capture (Henriksson-Merton's shape) and the return of `mean exposure x r_instrument`.
**What the system does today in its absence:** the judges score Sharpe, PSR and capture against perfect extraction;
a strategy that only cuts exposure (lower vol, similar Sharpe to holding) reads as a strategy with a modest edge,
and a reviewer can tell otherwise only by hand, as CL-695's author did.
**What the mechanism would do that the row's check does not require:** it would read on every live paper strategy
and every judged replay, not only the 12 the row looked at, and it would separate exposure from timing for the
overlay design too (an overlay of a no-edge timer is buy-and-hold at lower beta, and the statistic says so).

### 1.5 Own measurement (measured on this tree's live stores, 2026-11-30)

`py -3.14 research/measure_f174_swing_overlay.py --out artifacts/f174_swing_overlay/run1.json`. Inputs:
`data/tester/t1_state.jsonl` (one point per bar via `forward_exposure.bar_path`), `data/tester/telemetry.jsonl`
(`bucket_fields`: strategy -> instrument), adjusted cached closes via `series/adjusted_source.resolve`.
14 S-BG strategies on paper today (the row read 12). **S-BG-7900 excluded**: its equity steps 0.958 -> 959.1 on
2026-10-10, the MXNZAR 1000x re-scale, recorded VOID (ledger line ~82628, *"VOID under addendum 665, its act owed
there"*; fault CL-308). Two never held a position (S-BG-10696, S-BG-15164).

**Re-verify: LIVE.** Row (2026-11-10): rose 59% captured, fell 55%. Today (window to 2026-11-27/29):

| Group | n | Strategy mean | Instrument mean | Capture |
|---|---|---|---|---|
| instrument rose | 4 | +6.58% | +11.99% | 0.55 |
| instrument fell | 9 | -7.09% | -12.92% | 0.55 |
| equal weight, 13 | 13 | -2.89% | -5.26% | — |
| exposure-matched (mean time in market 45%) | 13 | -3.06% | | |
| 50% core overlay | 13 | -3.83% | | |

Per-strategy daily capture spread (up minus down), the 11 that held: mean +0.051, median +0.025, sd 0.139, t = 1.22
(derived from data); 7 of 11 positive; 7 of 11 beat their exposure-matched benchmark. The two largest spreads are
S-BG-14325 MCK.US (+0.36) and S-BG-7685 CHFZAR (+0.28). **This decides nothing** (45-67 days per strategy, n = 11):
it is the shape. The shape says the book, on paper, is close to an exposure cut with at most a small timing edge.

### 1.6 Classification

Sizing of the book = money, and a change to R-CL-09's closed form set: **STOP, park for the sitting** (drill step 6).
G2 (a measurement only, no number in a decision path) is engineering, and can be built without his word — **but only
as a reading**, never as a gate: a gate on capture spread is a new number in a decision path, and that is his.

### 1.7 Pre-mortem — assume an overlay was adopted and failed in a month

1. The instruments fell (as they did Sept-Nov): the core lost w_c of every fall, and the book did worse than the
   standalone. The design was sold as "keeps the rallies" and nobody priced "keeps the falls".
2. The timing had no edge (spread ~ 0): the overlay was buy-and-hold at lower beta, paying two cost schedules
   (core entry + timing turnover) for a holding the book could have taken directly.
3. The core held instruments that are research-only or screened out (CHFSGD, MXNZAR are RESEARCH-ONLY under G26):
   a permanent core on them is a live-money act on an instrument with no contract.
4. ERC treats the core and the timer as two cells on one instrument with correlation 1, and the gap budget doubled
   up on one name.

### 1.8 Graded research leg (2026-11-30; ABSTRACT or SECONDARY depth only — step 2 fetches full text, and nothing here is used to decide until it does)

| Grade | Source | Finding | Scope / depth |
|---|---|---|---|
| A | Henriksson & Merton (1981), J. Business 54(4) | Timing skill shows as asymmetric (convex) up/down response; symmetric capture is the no-skill case | funds, not rules; bibliographic + secondary |
| A | Cederburg, O'Doherty, Wang & Yan (2020), JFE 138 **[DISSENT]** | *"Volatility-managed portfolios do not systematically outperform their corresponding unmanaged portfolios"* — scaled exposure does not beat the original out of sample | 103 US equity factors, monthly; abstract |
| B | Zakamulin (2015), MA timing anatomy **[DISSENT]**; grade B with no seller named (author sells nothing; peer review unchecked) | *"the mean returns of the timing rules are less than that of buy-and-hold, their Sharpe ratios are generally higher"*; over 5-10 years *"about equally likely to outperform and underperform"* | US equities 1860-2009; secondary (CXO) |
| C | Swedroe on Zakamulin (second-hand; his employer sells advisory services) | lower vol *"should be expected because, about 30 percent of time, the money is allocated to risk-free"* | secondary |
| B | Asness, Ilmanen & Maloney (2017), "Market Timing: Sin a Little", JOIM (AQR sells funds) | recommends *modest* timing tilts, not all-or-nothing | secondary |
| A | Glabadanidis (2017), Int. Rev. Finance (replication unchecked) | stepped multi-window MA signals (fractional exposure) show timing ability, before costs | US equities daily; abstract |
| B | Faber (2007) (Cambria sells funds) | long/flat 10-month SMA cuts vol and drawdown | secondary |
| A | Liu & Tsyvinski (2021), RFS (replication unchecked) | time-series momentum in aggregate crypto | predictive regressions, not a long/flat rule; abstract |

**No primary source compares core-plus-overlay against long/flat on one instrument** — grade **E**, worth
pre-registering. The identity in 1.3 makes most of that comparison arithmetic: what remains empirical is
only whether the timing has an edge at all, which is G2's statistic.

### 1.9 Reconciliation

* Code: four closed w-forms, each signal x w; `size_book` sizes strategies as independent cells; no capture statistic.
* Vault: CL-695 proposes the overlay as the remedy for symmetric capture; R-CL-09 closed the form set.
* Research: symmetric capture is the no-skill signature (A); scaled or partial exposure does not create edge out of
  sample (A, dissent); a timing rule's lower vol is expected from time out of market (B/C).
* **Why they disagree:** the row's remedy rests on an assumption the arithmetic overturns — that a core "keeps the
  rallies while keeping the step-aside". It keeps w_c of the rallies and gives up (1 - w_c) of the step-aside.
  Code and research agree; the vault row's proposal is the outlier, and its own diagnosis (exposure cut, not edge)
  is the part that stands.

### 1.10 Options as broken in this step, and what steps 2-4 owe

The row asks for a pre-registered simulation of overlay against standalone. Recommended shape, for the four-step
note that follows this station:

* Arms: standalone (w_c = 0), overlay w_c in {0.25, 0.5, 0.75}, a stepped multi-window form (after Glabadanidis),
  and a **planted no-edge control**: random timing at the same time-in-market. Planted edge control: a timer with
  known up/down capture asymmetry.
* Statistic: capture spread and return over the exposure-matched benchmark, after registry costs for the core's
  entry and the timer's turnover; walk-forward (Cederburg's out-of-sample decay).
* Prediction (stated now, a priori): on the no-edge control every overlay equals a beta-scaled holding and none
  beats the exposure-matched benchmark; on the edge control the overlay's excess is exactly (1 - w_c) of the
  standalone's.
* Break-test items already found: **a settled ruling it re-opens** (R-CL-09), **cost differences** (two schedules),
  **small N per cell** (11 held strategies, 45-67 days), research-only instruments in the core (G26).

**Leading reading after step 1 (the recommendation is step 3's, not this step's):** (i) do NOT adopt core-plus-overlay as a remedy for CL-695's finding —
it cannot create edge; (ii) build G2, the exposure-matched capture reading, as an engineering measurement first,
since that is what tells whether any timing strategy is worth overlaying; (iii) a held core, if wanted, is a separate
allocation decision about the instrument (money, universe, R-CL-09), asked on its own.

**Agreement:** code, research and our own measurement agree that the paper book is close to an exposure cut (spread
+0.05, t 1.22, standalone -2.89% against exposure-matched -3.06%); all three disagree with the row's remedy, which the
identity refutes as an edge fix. Where they could still disagree: the literature is equities and monthly, ours is
mixed daily and short; the simulation is what settles it.

RULINGS: none yet. CL-695 waits on Hussain (sizing; kept for himself under F247).

## 2. Step 2 — sources fetched and quoted from full text

*2026-11-30, session A15. Research leg run the same day. Each quote below is copied from the full text at the URL
given, and the reading depth is stated. A source read only as an abstract or as a third party's summary is listed at
the end as NOT USED. Step 1's table in 1.8 is abstract-level, and nothing there decides anything.*

### 2.1 Henriksson & Merton, "On Market Timing and Investment Performance II" — grade A (published J. Business 54(4), 1981)

Read: MIT Sloan working paper #1202-81 (April 1981), OCR full text,
https://archive.org/stream/onmarkettimingin00henr/onmarkettimingin00henr_djvu.txt. The OCR errors are kept as printed.

> "In Part I, it was shown that a necessary and sufficient condition for a forecaster's predictions to have no value is that" [p1(t) + p2(t) = 1] (p.8)

> "a sufficient condition for a positive value is that p, (t) + p^Ct) > 1" (p.8)

p1 is the conditional probability of a correct forecast when the market falls, and p2 when it rises (p.6).
**Bearing:** this is the test G2 is built on. A long/flat timer that holds through the same share of up days as of
down days has p1 + p2 = 1: it has no skill, however much it lowers volatility. CL-695's 0.55 / 0.55 sits on that
line. **Scope:** binary forecasts, with probabilities independent of the size of the move. It says nothing on scaled
positions.

### 2.2 Cederburg, O'Doherty, Wang & Yan (2020), JFE 138, 95–117 — grade A, DISSENT on scaled exposure

Read: the published version on an author's page, https://www.lehigh.edu/~xuy219/research/COWY.pdf, full text.

> "Volatility-managed portfolios do not systematically outperform their corresponding unmanaged portfolios in direct comparisons." (abstract)

> "the increased Sharpe ratios and utility gains referenced in Moreira and Muir (2017) are earned by combinations of two strategies rather than by the volatility-managed portfolios themselves." (p.97)

> "attempting to use volatility management in real time tends to degrade performance relative to constraining the investment universe to the original factors and anomaly portfolios." (p.110)

**Bearing, and it corrects step 1:**
- A FIXED BLEND of the scaled strategy and the original, which is the overlay's shape, can raise Sharpe ex post above
  both parts. The paper's market example is 72% scaled and 28% original, Sharpe 0.53 against 0.42 (p.103).
- Out of sample the blend lost: 0.42 against 0.46.
- So step 1's identity holds for RETURN and ALPHA, which are linear in w. It does NOT mean a blend's Sharpe can
  never beat the standalone's.
- Mean-variance arithmetic says when a blend can win: only when the timer carries alpha against the instrument.
  A zero-alpha timer gets zero weight in the tangency portfolio.
- The overlay's case therefore rests on the same quantity G2 measures, and that quantity has to survive out of
  sample. **Scope:** 103 US equity factors, monthly, variance-scaled rather than long/flat.

### 2.3 Moreira & Muir, "Volatility Managed Portfolios" — grade A (published J. Finance 72, 2017), the PROPONENT

Read: NBER w22208 (revised June 2016), https://www.nber.org/system/files/working_papers/w22208/w22208.pdf, full text.
That copy says it has not been peer-reviewed. Its in-sample results are replicated in 2.2.

> "Volatility timing increases Sharpe ratios because changes in factor volatilities are not offset by proportional changes in expected returns." (abstract)

> "In the case where expected returns and volatility move together, i.e. µt = γσ²t, then trivially α = 0. Intuitively, by avoiding high volatility times you avoid risk, but if the risk-return tradeoff is strong you also sacrifice expected returns" (§4)

**Bearing:**
- This is the strongest case FOR a core-plus-overlay form. Appendix A.6.4 says the efficient portfolio "can be
  replicated by a constant position of the factors and the volatility managed factors". For the market that is
  [0.14; 0.86].
- Its own condition is an alpha: stepping aside pays only if the return given up is less than the risk given up.
- That is G2's question once more. A timer with a capture spread of zero has, on its own §4 terms, α = 0.

### 2.4 Zakamulin, "Revisiting the Profitability of Market Timing with Moving Averages" — not graded A or B, DISSENT on long/flat timing

Read: the SSRN 2743119 revision of 7 March 2016, from a third-party copy,
https://c.mql5.com/forextsd/forum/205/Revisiting%20the%20Profitability%20of%20Market%20Timing%20with%20Moving%20Averages__1.pdf,
full text. It is a working paper that has not been peer-reviewed in this form. It ships replication code and sells
nothing.

> "In statistical terms, the performance of the moving average strategy is indistinguishable from the performance of the buy-and-hold strategy." (abstract)

> "whereas the standard deviation of returns of the MA strategies is still substantially lower than the standard deviation of returns of the respective BH strategies, the average returns of the MA strategies are also lower" (§3)

> "the sole 'driver of abnormal performance' of the moving average strategies, reported in the empirical study by Glabadanidis (2015), is look-ahead bias." (§4)

**Bearing:**
- This is the exposure-cut reading: lower volatility AND lower mean, with no difference that survives a test. That is
  CL-695's own diagnosis.
- It also withdraws step 1's support from Glabadanidis, whose "timing ability" it attributes to look-ahead bias.
- **Scope:** monthly MA(10) and MA(24), US decile portfolios 1960–2011, 0.5% one-way cost.
- **Correction to step 1:** the line *"about equally likely to outperform and underperform"* (1.8) came from a CXO
  summary and is NOT in this text. It is not used.

### 2.5 NOT USED (abstract-only or not read in full)

- Zakamulin (2014), J. Asset Management 15(4): paywalled, abstract only.
- Zakamulin's book: not found open.
- Glabadanidis (2015, IRF; 2017): no open full text, and disputed by 2.4.
- Merton (1981) Part I: the copy refused the fetch (HTTP 429).
- Faber (2007), Asness-Ilmanen-Maloney (2017) and Liu-Tsyvinski (2021): abstract or summary only.
- Swedroe's, CXO's and Alpha Architect's summaries: grade C.
- The published versions of 2.1 and 2.3: working papers were read in their place.

### 2.6 What step 2 changes

- **The identity holds, but its reach was stated too strongly.** An overlay cannot add ALPHA, so a timer without an
  edge gains nothing from one. A blend can raise SHARPE when, and only when, the timer has alpha (2.2, 2.3). That
  happened ex post and failed out of sample (2.2).
- **The question for the overlay is therefore G2's question.** Does the timer beat an exposure-matched holding,
  out of sample? The no-skill line is p1 + p2 = 1 (2.1).
- The simulation in step 4 has to test the overlay's Sharpe as well as its return, on an edge control and on a
  no-edge control, walk-forward.
- The literature is US equity and monthly. Ours is mixed-asset, daily and short. None of it was measured on a
  single traded crypto instrument.
