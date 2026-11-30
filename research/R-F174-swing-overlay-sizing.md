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

- Zakamulin (2014), J. Asset Management 15(4): paywalled, abstract only. NOT USED.
- Zakamulin's book: not found open. NOT USED.
- Glabadanidis (2015, IRF; 2017): no open full text, and disputed by 2.4. NOT USED.
- Merton (1981) Part I: the copy refused the fetch (HTTP 429). NOT USED.
- Faber (2007), Asness-Ilmanen-Maloney (2017) and Liu-Tsyvinski (2021): abstract or summary only. NOT USED.
- Swedroe's, CXO's and Alpha Architect's summaries: grade C. NOT USED.
- The published versions of 2.1 and 2.3: working papers were read in their place. NOT USED.

*Dated note, 2026-11-30, after the results (0628f5bc): each line above now carries "NOT USED" in its own words, as ask_readiness Q1 reads per line. Labelling only; the list was already headed NOT USED and no source was added, dropped or used.*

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

## 3. Step 3 — options refined, each broken, and the recommendation

*2026-11-30, session A15. Built on step 1 (5cd5a351) and step 2 (9575d4a1). Each option is broken on its own, against
the seven break-test items and against step 1's measurement on our stores.*

### 3.1 The options

| Option | What it is |
|---|---|
| O1 | Keep things as they are: standalone long/flat, and no reading of edge against exposure |
| O2 | Add core-plus-overlay as a fifth sizing form: position = w_c + (1 - w_c) x signal, with w_c in {0.25, 0.5, 0.75} |
| O3 | Build G2 as a READING, not a gate: for each strategy, the capture spread (up-capture minus down-capture, the Henriksson-Merton p1 + p2 - 1 shape) and the excess over an exposure-matched holding. The p-value comes from a circular-shift null, which keeps the strategy's own persistence and time in market. It is reported on paper legs and judged replays |
| O4 | O3 now, and O2 only later: the overlay is asked again for a named strategy only once that strategy's G2 shows alpha out of sample, as an R-CL-09 amendment put on its own |

### 3.2 Each option broken alone

**O1, the status quo.**
- It breaks on the row's own finding. CL-695's diagnosis ("an exposure cut, not yet an edge") cannot be computed by
  the estate. Its author worked it out by hand, and step 1 had to write a script to repeat it.
- A strategy that only cuts exposure still reads as a modest edge to the Sharpe- and PSR-based judges.
- **Not recommended.**

**O2, the overlay form.**
- **It cannot add alpha.** Return is linear: w_c x hold + (1 - w_c) x standalone (1.3). On our record the 50% arm made
  -3.83%, against -2.89% for the standalone.
- **Sharpe gains need alpha.** A blend beats both of its parts on Sharpe only when the timer carries alpha (2.2, 2.3).
  The gain was ex post and failed out of sample (Cederburg et al., 0.42 against 0.46).
- **It re-opens a settled ruling, R-CL-09.** The form is not signal x w, so spawn's closed W_FORMS would need amending.
- **Cost differences.** The core pays its entry and the timer pays its turnover: two cost schedules on one instrument.
- **Universe.** CHFSGD and MXNZAR are RESEARCH-ONLY (G26). A permanent core on either is a live-money act on an
  instrument with no contract.
- **Existing module.** `size_book` would see the core and the timer as two cells with correlation 1 on one name, and
  the gap budget would double up.
- **Small N.** Nothing on our stores says any timer has alpha: the spread is +0.051, t 1.22, across 11 strategies of
  45-67 days.
- **Not recommended now.**

**O3, the G2 reading.**
- *Small N per cell:* on a 45-67 day paper leg the reading has little power. That limit is stated, not a defect.
  Step 4 measures the power by window length, so the reading reports it and nobody reads silence as "no edge".
- *Uncounted trials:* read across ~14 paper strategies and many replays, some will look skilled by chance. It
  therefore stays a reading. Any gate on it would be a new number in a decision path, and that is Hussain's.
- *Hindsight labels:* the exposure decided at d0 is applied to the return from d0 to d1. It is causal, the same
  alignment as `forward_exposure.bar_path`.
- *Reused holdout:* none. It reads paper legs forward, and replays as they are judged.
- *Duplicate module:* `promotion_judge.capture_ratio` measures extraction against PERFECT timing over detected
  episodes, which is a different quantity. The inventory finds no up/down capture and no exposure-matched benchmark.
- *Settled ruling:* none re-opened. It measures and decides nothing.
- *Cost differences:* the strategy's equity is net of registry costs, and the exposure-matched holding is charged
  nothing. So the reading is conservative AGAINST the timer, and it says so.
- **It survives**, provided it stays a reading and reports its power.

**O4, O3 now and O2 conditional.**
- It inherits O3's limits.
- The overlay is never adopted on today's evidence. It is re-asked per strategy, with out-of-sample G2 alpha in hand,
  which is the condition 2.2 and 2.3 put on any blend.
- Nothing settled is re-opened now.
- **It survives.**

### 3.3 What G2 does that the check does not require (R3)

- CL-695 asks for "a pre-registered simulation of overlay against standalone". A simulation would answer that once.
  G2 is a standing mechanism and keeps answering:
- it reads EVERY live paper leg and every judged replay, not the 12 the row looked at, and keeps reading them as the
  record grows;
- it gives each strategy a null built from its OWN persistence and time in market (the circular shift), so a timer
  that sits out 84% of the time (S-BG-10696) is not compared with a coin flip;
- it answers the overlay question per strategy, which is what any future overlay ask has to carry;
- it states its own power at the strategy's window length, so a short record reads "cannot tell", never "no edge".

### 3.4 Recommendation, with its reason

**Recommended: O4.**
1. Do not adopt the core-plus-overlay form now.
2. Build G2 (O3) as an engineering reading. It needs no ruling, because it measures and decides nothing.
3. Ask about an overlay again only for a named strategy whose G2 shows alpha out of sample, as its own R-CL-09
   amendment.

**The reason:**
- The overlay cannot add alpha (1.3).
- Its only route to a better Sharpe runs through an alpha the timer must have (2.2, 2.3), and that route failed out
  of sample in the one A-graded direct test (2.2).
- Our record shows no measurable alpha: the spread is +0.051, t 1.22 (1.5).
- O2 also re-opens R-CL-09, adds a second cost schedule, and would place cores on research-only instruments.

**The ask (R-CL695-1, for Hussain through amos-assistant once step 4's results land):** adopt O4. That means no
overlay sizing form now, the edge-against-exposure reading built as engineering, and an overlay re-asked per
strategy only on out-of-sample evidence. Yes or no.

**Prediction for step 4, stated before it is run:**
- On the planted no-edge timer, no overlay arm beats its exposure-matched holding on return or Sharpe beyond chance.
- On the planted edge timer, the overlay's excess return is (1 - w_c) x the standalone's.
- At 60 days G2's power is low (below 0.3). Our paper record is therefore too short to decide.

## 4. Step 4 — pre-registration

*2026-11-30, session A15.* This section is committed BEFORE the gate script `scripts/mc_f174_swing_overlay.py`
exists. Every number the gate uses is set here with its basis (R1). Each criterion says what a miss means.

**What the gate tests.** Two claims from step 3, on simulated worlds where the truth is planted:
- (a) an overlay adds no excess over an exposure-matched holding unless the timer has an edge;
- (b) the G2 reading (capture spread with a circular-shift null) holds its type I error, and has the power O4's
  re-ask condition relies on.

**What it does not test:** whether any live strategy has an edge.

### 4.1 The simulated world (one instrument, daily)

| Figure | Value | Basis |
|---|---|---|
| Regime | two-state Markov, bull and bear, P(stay) 0.975, so a mean spell of 40 days; starts at the stationary 50/50 | chosen a priori: swing strategies of weeks to months (R-CL473 swing horizon); symmetric so that the drift is zero |
| Daily return | N(mu_state, 0.02); mu_bull +0.002, mu_bear -0.002 | chosen a priori: 0.02 daily is about 32% a year, inside the range of our paper instruments (FX lower, single equities higher; not measured per instrument here) |
| No-edge timer (plant) | exposure follows its own two-state Markov chain, independent of the regime: time in market 0.45, mean holding spell 10 days | time in market derived from data: 0.4536 measured in step 1 (1.5); the spell is chosen a priori |
| Edge timer | held = (regime is bull) XOR noise, where noise is a Markov chain with stationary P(1) = 0.30 and a mean spell of 10 days, independent of the regime. Accuracy 0.70 | chosen a priori: a modest, persistent skill; p1 + p2 = 1.4 by construction |
| Causality | exposure at day d earns the return from d to d+1 | the alignment of `forward_exposure.bar_path` |
| Cost | 10 bps per side, charged on every change of exposure, scaled by the size of the change; the core pays one entry | chosen a priori, near the registry's liquid-equity figures; the same for every arm |
| Arms | standalone (w_c = 0), overlay w_c in {0.25, 0.5, 0.75}, hold (w_c = 1) | step 3's O2 grid |
| Windows | T = 60, 250 and 750 trading days | 60 is our paper record's length (45-67 days, 1.5); 250 and 750 are one and three years, a priori |
| Worlds per condition | 400 | chosen a priori: the Monte-Carlo standard error on a 0.05 rate is 0.011 |
| G2 null | 199 circular shifts of the exposure series against the returns, each shift at least 20 days; one-sided (spread greater than the null), alpha 0.05 | chosen a priori: the shift keeps the timer's own persistence and time in market (3.3) |
| Seeds | fixed 6951 and 69512; fresh 202611301, run once after both fixed seeds pass | chosen a priori |

**The statistics, per world, arm and window:**
- **G2 spread:** sum of the arm's return on up days over the instrument's sum on up days, minus the same ratio on
  down days.
- **Excess:** the mean daily (r_arm − ē_arm × r_instrument), where ē_arm is the arm's mean exposure in the window.
- **Sharpe:** annualised on 252 days.

### 4.2 The criteria (every fixed seed must meet every one)

| # | Criterion | Threshold | What a miss means |
|---|---|---|---|
| C1 (identity) | Every world: the overlay's daily return, before costs, minus (w_c × r_instrument + (1 − w_c) × r_standalone, before costs) | max abs at most 1e-12 | the gate's arithmetic is wrong: unsound |
| C2 (plant RED: no edge, no overlay benefit) | No-edge timer, T = 750, overlay w_c = 0.5: the share of worlds whose excess after costs is above 0 | at most 0.55 | an overlay makes excess without an edge: step 3's reason falls and the recommendation is withdrawn |
| C3 (G2 type I) | No-edge timer, standalone: the G2 rejection rate at alpha 0.05, at T = 60 and at T = 750 | at most 0.072 at each (0.05 + 2 SE) | G2's null is unsound: O3 as designed is withdrawn |
| C4 (GREEN: G2 power) | Edge timer, standalone, T = 750: the G2 rejection rate | at least 0.80 | G2 cannot show a real edge in three years: O4's re-ask condition cannot be met, and the recommendation is withdrawn |
| C5 (GREEN: overlay excess) | Edge timer, T = 750: the mean over worlds of the overlay's excess after costs at w_c = 0.5, divided by the standalone's | between 0.40 and 0.60 | the overlay's excess is not about (1 − w_c) of the standalone's: step 1's identity does not carry through costs as claimed |

**Reported, and read for nothing:**
- G2's power at T = 60 and T = 250. The prediction is below 0.3 at 60.
- The share of worlds where the 50% overlay's Sharpe beats both of its parts, for each timer at each T.
- Every arm's mean excess and Sharpe.

**If any criterion misses on a fixed seed, the recommendation is withdrawn** and the results say which criterion
and why. Nothing here is changed after the gate runs (R3). If a criterion looks wrong, that goes in a new note.

**Limits declared now:**
- Gaussian returns: no fat tails or jumps.
- A single instrument: no ERC book or gap budget.
- The edge is planted as regime accuracy, not as a rule run on prices.
- Excess is measured in sample, against the window's own mean exposure.

## 5. Step 4 — results, against the pre-registration fc14dec3

*2026-11-30, session A15.* The gate is `scripts/mc_f174_swing_overlay.py`, committed alone at 4afc9215 after the
pre-registration fc14dec3 and not edited since. Before that commit it had one mechanics dry run: an unregistered
seed (1), 6 worlds, written to the scratchpad. Records: `artifacts/f174_swing_overlay/gate_seed6951.json` and
`gate_seed69512.json`. The fresh seed 202611301 was **not run**, because the pre-registration runs it only after both
fixed seeds pass.

### 5.1 The criteria

| # | Seed 6951 | Seed 69512 | Verdict |
|---|---|---|---|
| C1 identity (at most 1e-12) | 0.0 | 0.0 | pass |
| C2 no-edge: 50% overlay excess above 0 (share at most 0.55) | 0.4225 | 0.3825 | pass |
| C3 G2 type I at T 60 / T 750 (at most 0.072 each) | **0.1525** / 0.060 | **0.1425** / 0.0375 | **MISS** at T 60 |
| C4 G2 power, edge timer, T 750 (at least 0.80) | **0.24** | **0.27** | **MISS** |
| C5 overlay over standalone excess, edge, T 750 (0.40 to 0.60) | 0.498 | 0.498 | pass |

**VERDICT: RED by the registered rule.** C3 and C4 miss on both fixed seeds, so **the recommendation (O4) is
withdrawn as registered**: *"G2's null is unsound: O3 as designed is withdrawn"* and *"G2 cannot show a real edge in
three years: O4's re-ask condition cannot be met"*.

### 5.2 Reported, read for nothing

On both seeds:
- **G2 power**, edge timer: 0.23 and 0.19 at T 60, 0.155 and 0.1525 at T 250. The prediction (below 0.3 at T 60)
  holds, but so does the low power at every length.
- **The 50% overlay's Sharpe beats both its parts** in 4.5% to 7% of worlds, whether or not the timer has an edge.
- **Edge timer, T 750:**
  - standalone excess +7.09% and +7.34% a year, Sharpe 0.30 and 0.31;
  - 50% overlay excess +3.53% and +3.65%, Sharpe 0.10 and 0.11;
  - hold Sharpe -0.04 on both seeds.
- **No-edge timer, T 750:** standalone excess -1.53% and -2.79% a year (the costs), and the overlay half that.

### 5.3 What stands and what falls

- **STANDS, the overlay half of step 3.**
  - C1, C2 and C5 pass. Without an edge the overlay makes no excess, and with one it keeps (1 − w_c) of the
    standalone's: 0.498 against 0.5.
  - In this world the overlay's Sharpe also falls below the standalone's when the timer has an edge, and beats both
    parts only about as often as chance allows.
  - Not adopting O2 rests on C2 and C5, which passed.
- **FALLS, G2 as designed (the daily capture spread with a circular-shift null).**
  - Its null is too liberal at 60 days (0.14 to 0.15 against 0.05). With T = 60 the only admissible shifts are 20
    to 40 days, too few to form a null.
  - At three years it finds a planted 0.70-accuracy timer only one time in four, although that timer earns about 7%
    a year over its exposure-matched holding.
  - The ratio of daily up and down sums is dominated by daily noise (sd 0.02 against a drift of 0.002).
  - **So O3 and O4, as registered, are withdrawn.**
- **FINDING (R3: the build did not move the verdict, so the gap is larger than the build):**
  - On a 45-67 day paper record, the shape CL-695 read (0.55 of rises and 0.55 of falls) cannot tell an edge from
    an exposure cut. Nor can this statistic at three years.
  - CL-695's own words, "an exposure cut, not yet an edge", are therefore a reading the record cannot support either
    way. R4 (c) applies: a gap in measurement places no bound on the value.
  - In the same worlds the excess return over the exposure-matched holding separated the edge timer clearly (+7% a
    year against -1.5% to -2.8%). That points to the statistic a NEW note should register: an excess test on the
    exposure-matched holding, with a null that holds at short windows. It is not adopted here. Changing the check
    after the run is exactly what R3 forbids.

### 5.4 What goes to Hussain

- **No ask is ready.** Step 3's recommendation is withdrawn by its own rule, and an ask with no standing
  recommendation is not presented.
- The overlay part is settled by C2 and C5 and needs no new run. Do not adopt the core-plus-overlay form.
- The part about how to measure edge against exposure goes into a new pre-registration in a new note, with the
  excess statistic and a null that holds at 60 days. The four steps run again for that part only.
- **This is the assistant's to route.** CL-695 stays OPEN and ruling-blocked. The overlay design alone could be
  asked once the measuring half is settled, or now as its own ask on C2 and C5. That choice is the assistant's.

**Agreement:**
- Code, research and the gate agree that a core-plus-overlay form cannot add excess without an edge. They pass C2
  and C5, and they match Cederburg et al. out of sample.
- They DISAGREE on whether the estate can measure edge against exposure from paper. Step 3 assumed G2 could; the
  gate shows that the capture spread cannot.
- The literature's version of the test (Henriksson-Merton, monthly, decades of data) never faced our window
  lengths. That is the reason they disagree.

RULINGS: none asked. R-CL695-1 is not presented, because the recommendation was withdrawn by C3 and C4.

*Dated correction, 2026-11-30, session A15, after the second note's results (`research/R-F174-2-excess-measure.md`
section 5):* section 5.3's line *"the excess return over the exposure-matched holding separated the edge timer clearly
(+7% a year against -1.5% to -2.8%)"* compared MEANS ACROSS 400 WORLDS. That separation is real for the mean, but it
is **not** the power of a test inside one world. The second note's gate measured that power at 0.19-0.26 at T 750,
about what the arithmetic gives (an excess Sharpe near 0.45). The pointer it gave was right to try, and it was wrong
to expect power. The finding stands as the second note's: the limit is information, not the statistic.
