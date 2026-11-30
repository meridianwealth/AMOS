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
