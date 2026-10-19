# R-F12 — Registered costs for the five fitting arms (CL-45 / CL-51, option (D))

*Session adaptive-apex-oneclick-prod-c5, 2026-10-16. Assigned by Hussain through
amos-assistant under ledger addendum 767 (verbatim ruling "yes" to "(D), yes or
no?"). This note is the research, measurement and break-test record for the
registration of SPY.US / ibkr, EURUSD.FOREX / ibkr and XAUUSD.FOREX / ibkr in
`adaptive_apex/execution/cost_registry.py`, and for the re-run of
`scripts/mc_fit_arms.py` at registered costs on all five of CL-18's
instruments. It chooses NOTHING: (A) ensemble against (B) pooled, and CL-51's
merge line, are Hussain's, on §5 and §6 below.*

## 1. Route (R4, in order)

**The claim being routed** is not a defect claim but an ABSENCE claim with the
ruling's own words as its file and quote: addendum 767, *"three of the five
measured instruments resolve `CostScheduleAbsent`, so the comparison at real
costs rests on two instruments 93x apart"*; `research/R-F24-evidence-in-the-tree.md`
§"AND THE RULING CANNOT BE MADE ON NET-OF-COST EVIDENCE", the registered-costs
table (SPY, EURUSD, XAUUSD each `CostScheduleAbsent`).

1. **Our own cached data first.** `data/cache/` holds SPY_US_15m (39,505 closes
   2020-10-12..2026-10-15), EURUSD_FOREX_15m (142,286, 2020-10-11..2026-10-16),
   XAUUSD_FOREX_15m (**427 closes, 2023-01-29..2023-02-03 — one week**), and daily
   series for all three back to 1990 / 1993. A refetch of gold over the vendor's
   whole intraday span (2020-10-01..2026-10-16, 600-day windows) returned the same
   427 bars; the hourly endpoint served nothing (`IntradayUnavailable`). The
   account's quote-sample ledger (`data/health/ibkr_quote_spreads.jsonl`) carries
   AMD, CHRW, AIQUY, ATEYY, CHFZAR and ISUS — none of the three.
2. **The failing thing's own docstring.** `registered_round_trip` in
   `scripts/mc_fit_arms.py`: *"instruments without a schedule are named and
   EXCLUDED rather than given a default"*. Correct by §29; the absence is the
   registry's, not the gate's.
3. **Provenance and its scope.** Each existing fx cross carries an EODHD-derived
   Roll-15m (G16) or an IBKR realtime-quote figure (G17, G18); each US name a
   per-share fee leg (addendum 325) with a quote-measured (F81) or Roll-15m point.
   The scopes are exactly the methods addendum 767 names.
4. **Who consumes.** `registered_round_trip` → `real_cells` → `fit_arms.arm_table`;
   `cell_cost` (creation, through `cost_dial`); `asset_access.widest_open_fx_side_cost_bps`
   (the fx paper class figure — **a consumer the registration could move**, §3.4).
5. **The store.** `data/tester/registry.jsonl`: no paper strategy on any of the
   three; the fx class figure reaches four fx strategies.
6. **The ledger.** Addenda 266/267 (the fx footing), 325, 441/454/490 (G16–G18),
   665 (R-COST-CORRECTIONS), 757 and 765 (the thin rule and its liquid case),
   760 (F81). Step answered here: the method for each leg is already ruled; what
   is not ruled is a SPREAD for an instrument whose bounce no estimator can see.
7. External research only for IBKR's metals pricing (§2) and the estimator
   literature already in the tree.

## 2. Check what exists

`tools/capability_inventory.py --check` for SPY (20 modules), EURUSD (6), XAUUSD
(3): every hit is a breadth / collinearity / screening reader of the SERIES; no
module prices any of the three. `cost_registry.py` holds two builders that fit:
`us_equity_ibkr_tiered` (the per-share leg) and `fx_cross_ibkr_interim` (the
notional leg). Both were extended by keyword with byte-identical defaults rather
than copied (R-002): every one of HEAD's 18 rows and 6 corrections is
field-identical after the change (measured, §9).

## 3. The three figures — provenance in the same breath (R1)

### 3.1 SPY.US / ibkr — per-share tiered, spread by the registry's path (addendum 765)

| component | figure | basis |
|---|---|---|
| commission, min, max, venue, SEC, FINRA | the 2026-09-22 US constants, unchanged | PRIMARY (SEC/FINRA) and as-read (IBKR tiered); `us_equity_ibkr_tiered` |
| spread POINT | **7.11 bps** — a one-sided 99% UPPER BOUND | DERIVED FROM DATA: `spread_estimate.roll_upper_bound_bps` over 6,564 15-minute closes 2025-10-16..2026-10-15 (`tests/fixtures/SPY_US_15m_roll_window.csv`); Roll UNIDENTIFIED, z −0.39, raw 2.69 |
| band | **5.09 bps** | DERIVED FROM DATA: sd of the bound over five year-stepped windows (7.11 / 18.71 / 6.35 / 8.86 / 7.79); the wider of G16's two tests (raw sd 1.96) |
| floor | one tick, live (`spread_floor_tick_usd` = 0.01) | PRIMARY, Rule 612; 0.13 bps at 771.79 |

Roll is UNIDENTIFIED on SPY in **every** one-year window since 2021 (|z| ≤ 0.97)
and on the whole five-year series (z −0.01). That is not a data defect: the
bounce on the most liquid ETF in the world is one tick on a USD 770 price, far
below what 15-minute returns can resolve. An unidentified estimate has no point.
What it has is the largest spread its gamma1 does not reject at the ruled
one-sided level — the gamma-scale form of the bound `cell_cost` charges on
identified names (addendum 757's 99%). **7.11 bps overstates SPY's quoted
spread by roughly fifty times**; the row says so. A floor published as the point
is the defect F81 corrected eight hours earlier, so the tick is the floor and
not the point.

### 3.2 EURUSD.FOREX / ibkr — the fx method (addendum 266 as G16 re-measured it)

| component | figure | basis |
|---|---|---|
| commission | 0.20 bps, **minimum USD 2.00** | PRIMARY: IBKR published tiered forex (≤ USD 1bn/month), the 2026-09-11 read; carried on the MINIMUM form `notional_bps_min_v1` (G37) — see §7 for why the crosses differ |
| spread POINT | **1.40 bps** | DERIVED FROM DATA: Roll-15m over 23,739 closes 2025-10-16..2026-10-16 (`tests/fixtures/EURUSD_FOREX_15m_roll_window.csv`), IDENTIFIED z −3.26, se 0.21 (measured to cover) |
| band | **0.57 bps** | DERIVED FROM DATA: sd of the raw Roll over five year-stepped windows (1.40 / 1.27 / 1.03 / 1.92 / 2.45); wider than the delta-method se |

Charged at the POINT, as every fx cross is (G16/G17/G18) — the method the
assignment names — and not at the 99% bound (1.83), which addendum 757 ratified
for US equities only. The asymmetry against SPY is stated on the row. Direction,
carried from X21: EODHD Roll-15m read 2.39x wider than IDEALPRO realtime quotes
on the one cross with both feeds; EUR.USD quotes a fraction of a basis point in
liquid hours, so 1.40 most likely overstates. No factor applied.

### 3.3 XAUUSD.FOREX / ibkr — spot (London) gold

| component | figure | basis |
|---|---|---|
| commission | **1.50 bps, minimum USD 2.00** (tier 1, ≤ USD 500k) | IBKR's published London Gold schedule (1.5 / 1.0 / 0.7 bps by trade value; USD 2.00 minimum on tier 1 only), AS READ 2026-10-16 via search excerpts of IBKR's own regional metals pricing pages (interactivebrokers.co.uk / .ie `commissions-metals.php`); the pages return HTTP 403 to this environment — the same gap the US rows recorded 2026-09-22. VERIFY on the account's own page. |
| storage | 10 bps a year, carried not charged (`typical_hold_days` 0) | same read: London Gold storage 0.10% p.a. |
| spread POINT | **6.48 bps** — a one-sided 99% UPPER BOUND on ONE STALE WEEK | DERIVED FROM DATA: `roll_upper_bound_bps` over the only 427 15-minute closes the vendor serves (2023-01-29..2023-02-03, `tests/fixtures/XAUUSD_FOREX_15m_roll_window.csv`); UNIDENTIFIED, z +1.54 |
| band | 0.0, `spread_cost` UNMEASURED | one window has no between-window dispersion (G08's convention) |
| class | **commodity** | the universe's own word; §3.4 |

The assignment names the fx-cross method. Two deviations, both forced by the
primary source or the data: the fee leg is the METALS tier (forex's 0.20 bps is
not what IBKR charges for gold), and no Roll-15m over a year exists because the
vendor has no series. §4 is why no daily-bar figure replaced it.

### 3.4 Why gold is `commodity`, and what that moved

`asset_access.widest_open_fx_side_cost_bps` selected fx crosses by `"FOREX" in
instrument_id`. With gold registered, its side cost (1.50 + 6.48 = 7.98 bps)
exceeds MXNZAR v2's 6.20, so on that selector **`SIDE_COST_BY_CLASS["fx"]` would
have moved from 6.20 to 7.98 bps — a gold figure raising four live fx paper
strategies' charges by 29%.** The selector now reads the schedule's declared
class (`asset_class == "fx"`), the invariant unchanged (the class figure IS the
widest open fx cross), and five test selectors that restated the suffix proxy
were re-pointed the same way. The alternative — leaving the suffix proxy and
letting gold set the fx figure — was the only option that changed no test, and
it would have been a money-path change the test's own docstring calls wrong
("the widest registered CROSS"). The residual — the suffix parse reading all
four metals as fx — was logged as CL-301 (new cluster F90) and then fixed in
this build's own diff when `tests/test_asset_class_authority.py`'s agreement
invariant went RED on XAUUSD (the two classifiers must not disagree where both
answer): `class_from_suffix` now reads ISO 4217's metal codes XAU / XAG / XPT /
XPD as commodity, with its plant and twin in
`tests/test_cost_registry_f12_registered.py`. Open on CL-301: whether the parse
should read the universe's own `commodity:` key rather than a code list, and
what the commodity class COSTS in paper (no `SIDE_COST_BY_CLASS` entry: it
blocks).

With `commodity` declared, `asset_class_of("XAUUSD.FOREX")` returns commodity
(schedule first, G13); paper's class fallback has no commodity entry and BLOCKS
rather than charging a currency's fee; `witnesses.py` already blocks the class
by ruling. No paper strategy holds any metal today (store, step 5).

## 4. Why no daily-bar estimator was used for gold — measured (grade D, own simulation)

Gold's daily OHLCV (10,001 bars, 1990..2026-10-15, fetched this day) read, over
five one-year windows:

| window ending | EDGE | Corwin-Schultz | Abdi-Ranaldo |
|---|---|---|---|
| 2026-10-16 | 16.67 | 45.93 | 61.82 |
| 2025-10-16 | 11.46 | 25.14 | 0.00 |
| 2024-10-16 | 6.60 | 24.86 | 9.43 |
| 2023-10-16 | 7.31 | 22.88 | 19.63 |
| 2022-10-16 | 13.17 | 37.48 | 18.95 |

Planted worlds at gold's measured daily volatility (1.60% over the last year),
360 daily bars built from 96 intraday steps each, a planted half-spread bounce on
every print, 40 seeds per spread:

| planted spread | EDGE median | p10 | p90 |
|---|---|---|---|
| 0 bps | 12.56 | 6.23 | 17.04 |
| 1 bps | 12.80 | 6.71 | 17.42 |
| 5 bps | 12.05 | 7.00 | 18.39 |
| 15 bps | 14.27 | 6.78 | 22.57 |

**EDGE cannot tell a zero spread from a 15 bps spread at gold's volatility and a
one-year daily window**; every live reading above sits inside the zero-spread
band. That is the 2026-09-22 noise-floor finding (addendum 326, ~20 bps on
volatile names) reproduced at 1.6% vol. Registering any daily figure would have
been the CHFZAR 20.37 artefact repeated knowingly; registering a declared zero
would have been the silent zero §29 forbids. The one data-derived figure that is
a BOUND rather than noise is the week of 15-minute closes, and it is registered
as exactly that. **Indistinguishable states: hold, never decide** — the hold here
is the gateway login's quote sample, the same closer as every other row.

### 4a. Sources, graded (dated addition 2026-10-19, session prod-c5, routed by prod-f7 under F74 / CL-322: the sources were cited in §3–§4 and never set out in a graded row)

| Grade | Source | What it says, and what it is used for here |
|---|---|---|
| A | Roll, *J. Finance* 39(4) 1984, "A simple implicit measure of the effective bid-ask spread" | the spread from the serial covariance of price changes; identified only where that covariance is negative — the Roll-15m points and the UNIDENTIFIED verdicts of §3.1 and §3.3 |
| A | Corwin & Schultz, *J. Finance* 67(2) 2012; Abdi & Ranaldo, *Review of Financial Studies* 30(12) 2017; Ardia, Guidotti & Kroencke, *J. Financial Economics* 161 2024 (EDGE) | the daily-bar spread estimators; **refuted here on planted worlds at gold's volatility** (§4: EDGE cannot tell 0 from 15 bps) — used as the measurement that justified NOT using them |
| A | SEC Rule 612 (Regulation NMS, the sub-penny rule); SEC Section 31 fee rate and FINRA TAF as published | the one-tick FLOOR on a US quoted spread; the SELL-only fee legs — primary regulation, read as written |
| B | Interactive Brokers' published commission schedules (US tiered per-share; forex tiered by monthly notional; London gold by trade value), as read 2026-09-11 / 2026-09-22 / 2026-10-16 (the venue sells the service; a schedule is its own word, not a measurement of what this account paid) | the fee legs of all three rows and the MINIMUM-as-floor form; the metals tier for gold rather than forex's |
| D | this note §4 and §5 (own simulation and own measurement) | the planted-world refutation of the daily estimators; the five arms at registered cost |

**Agreement (this addition):** unchanged from §11 — the registry forms, the research (Roll's identification, EDGE's measured noise floor, the published tiers) and the code agree on the fee legs and on EURUSD's point; they disagree on the SPY and gold spreads, where the research says UNIDENTIFIED and the registry carries a one-sided bound and says so.

## 5. The five arms at registered costs — the table Hussain rules on

`scripts/mc_fit_arms.py --real --twice --run-on 2026-10-16`, artifact
`artifacts/mc_fit_arms_2026-10-16_registered.json` (a NEW dated record; the
2026-10-08 record is untouched). J1–J5 GREEN, identical on a repeat; the three
plants RED in their own dated artifacts beside it. All five instruments, 22
families each, **110 cells per arm**, the reserved last-25% holdout, holdout
reservations written for all five. Registered round trips at the gate's own
lookup (USD 10,000; share price USD 100): AMD 10.71, BTC 160.00, EURUSD 5.40,
SPY 8.68, XAUUSD 10.48 bps.

**Net of REGISTERED cost, all five instruments** (holdout annualised Sharpe):

| arm | mean | median | P(>0.5) | P(>0) |
|---|---|---|---|---|
| static (the cited default) | +0.144 | +0.218 | 26.4% | 58.2% |
| fitted | +0.179 | +0.196 | 30.0% | 61.8% |
| shrunk | +0.208 | +0.245 | 30.9% | 64.5% |
| **pooled (B)** | **+0.217** | **+0.263** | **32.7%** | **64.5%** |
| ensemble (A) | +0.179 | +0.260 | 28.2% | 62.7% |

**Gross (cost 0), all five** — the level the F24 table was read at:

| arm | mean | median | P(>0.5) | P(>0) |
|---|---|---|---|---|
| static | +0.291 | +0.320 | 33.6% | 68.2% |
| fitted | +0.310 | +0.321 | 39.1% | 70.0% |
| shrunk | +0.320 | +0.343 | 40.0% | 70.0% |
| pooled | +0.323 | +0.339 | 38.2% | **72.7%** |
| **ensemble** | **+0.362** | **+0.425** | **40.9%** | 70.9% |

**Fee-floor sensitivity** (SPY, EURUSD and XAUUSD at every registered component
except the spread — SPY keeps its live tick — AMD and BTC at their registered
round trips; computed through the gate's own `real_cells` / `arm_table`, the
invocation in §12, the record `artifacts/mc_fit_arms_2026-10-16_registered.fee-floor-sensitivity.json`; a sensitivity, not a registration):

| arm | mean | median | P(>0.5) | P(>0) |
|---|---|---|---|---|
| static | +0.164 | +0.244 | 28.2% | 58.2% |
| fitted | +0.191 | +0.223 | 32.7% | 61.8% |
| shrunk | +0.213 | +0.241 | 33.6% | 65.4% |
| **pooled** | **+0.214** | +0.254 | **34.5%** | **65.4%** |
| ensemble | +0.204 | **+0.275** | 31.8% | 62.7% |

**Per instrument, net of registered cost** (mean / median / P(>0.5) / P(>0),
22 cells each):

| instrument (round trip) | static | pooled (B) | ensemble (A) |
|---|---|---|---|
| AMD (10.71 bps) | +0.377 / +0.418 / 36% / 82% | +0.457 / +0.533 / 50% / 82% | **+0.466** / +0.491 / 50% / **86%** |
| SPY (8.68) | +0.341 / +0.323 / 41% / 77% | +0.404 / +0.410 / 45% / 77% | **+0.420** / **+0.421** / 41% / **82%** |
| XAUUSD (10.48) | +0.315 / +0.350 / 32% / 73% | +0.374 / +0.453 / 45% / 82% | **+0.390** / **+0.469** / 41% / 82% |
| EURUSD (5.40) | −0.102 / −0.118 / 9% / 14% | **−0.082** / **−0.095** / 9% / **18%** | −0.135 / −0.135 / 5% / 14% |
| BTC (160.00) | −0.211 / +0.000 / 14% / 45% | **−0.069** / **+0.170** / **14%** / **64%** | −0.245 / +0.028 / 5% / 50% |

**Paired per-cell differences** (the honest size of each gap; n = 110, se of the
mean difference):

| level | pooled − ensemble | pooled − static | ensemble − static | pooled − shrunk |
|---|---|---|---|---|
| gross | −0.039 (se 0.015, t −2.7) | +0.032 (t +1.7) | +0.071 (t +4.2) | +0.003 (t +0.3) |
| **registered** | **+0.038 (se 0.020, t +1.9)** | **+0.073 (t +3.5)** | +0.035 (t +1.7) | +0.008 (t +1.0) |
| fee floor | +0.009 (se 0.022, t +0.4) | +0.050 (t +2.4) | +0.040 (t +1.9) | +0.001 (t +0.1) |

Per instrument, pooled − ensemble at registered cost: AMD −0.009, SPY −0.015,
XAUUSD −0.016, EURUSD +0.053, **BTC +0.176**. Four-of-five orderings by mean at
registered cost: without BTC the ensemble is FIRST; without any other
instrument shrunk or pooled is first and the ensemble third or fourth.

## 6. Reading, and the CL-51 merge line

**What the table says for (A) ensemble against (B) pooled — a reading, not a
choice.** At the costs the registry holds today, (B) pooled leads every
aggregate statistic — mean +0.217 against +0.179, median +0.263 against +0.260,
P(>0.5) 32.7% against 28.2%, P(>0) 64.5% against 62.7% — and both beat the cited
default (pooled − static +0.073, t 3.5; ensemble − static +0.035, t 1.7). But
the lead of (B) over (A) is +0.038 Sharpe with t 1.9 across 110 paired cells,
and **it is BTC's.** On the three instruments whose round trip is 8.7 to 10.7 bps
(AMD, SPY, XAUUSD) the ensemble is level or marginally ahead (−0.009 / −0.015 /
−0.016, all inside noise); on EURUSD no arm has any edge gross or net (every
P(>0) ≤ 32%); on BTC at 160 bps every arm is negative and the ensemble loses
most (+0.176 in pooled's favour) — the arithmetic F24 verified on AMD's
`ma_crossover` grid: averaging a grid trades more than any one member, and at
160 bps the extra turnover is the whole result. With the two bounded spreads at
their fee floor the aggregate gap closes to +0.009 (t 0.4), so the registered
upper bounds move the margin, not the sign. Gross, the ensemble is first on
every statistic but P(>0) (t 2.7 over pooled). **So the table does not rank two
fitting policies; it says the answer is a function of the cost level, now
measured on five instruments rather than two: the ensemble wins where a round
trip is near 10 bps and loses where it is 160.** Shrunk is pooled (James-Stein
collapses to 0.00 on 5 of 22 families and the two differ by +0.008, t 1.0).
Limits unchanged from CL-45's: one holdout split, 22 cells per instrument,
EODHD-derived and bounded costs on three of five, and two of five cost figures
are upper bounds that overstate.

**The CL-51 merge line (~0.95 within-family correlation, Carver, a priori) —
measured on the same 110 cells, break-tested against its neighbours.**
Development span only, gross (`artifacts/f12_merge_line_2026-10-16.json`):

| | pairs / members | at 0.90 | **at 0.95** | at 0.98 |
|---|---|---|---|---|
| share of member pairs at or above the line | 1,523 pairs, median ρ 0.730 (p10 0.403, p90 0.910) | 12.0% | **3.5%** | 0.9% |
| members → bets (merged) | 590 members | 434 (156 merged, 26%) | **538 (52 merged, 9%)** | 577 (13 merged, 2%) |
| cells collapsing to ONE bet | 110 cells | 8 | **0** | 0 |
| cells untouched | | 43 | **77** | 102 |

What the break-test says: at 0.95 the line merges 9% of the grid into one bet
and never collapses a whole cell — the grid members this estate builds are
mostly NOT one bet (median pairwise ρ 0.73), so the station would average a
minority of near-duplicates and leave the speeds, exits and conditionings
separate, which is CL-44's stated intent. The line is not knife-edged: moving it
to 0.90 triples the merged share (26%) and collapses eight cells to a single
strategy; moving it to 0.98 merges almost nothing (2%). **0.95 sits where the
merged count is small and stable** (the share of pairs between 0.95 and 0.98 is
2.6 points), which is the property an a-priori line should have, and the
figure is Carver's own (Systematic Trading, 2015: forecasts correlated above
about 0.95 "are essentially the same"). What it does NOT settle, and is for
Hussain: whether the merge reads correlation on the DEVELOPMENT span (as here,
so the holdout stays unread) or on a fixed earlier window; and whether a merged
member's trial count is one or its members' count (R-CL-22). Both are rulings,
neither moves the measurement above.

**One reading the hand-off carries, not a proposal:** on this table a rule that
pooled by default and ensembled only below some round-trip level would be a
THIRD design, and the level would be a new number in a decision path — named so
it is not taken silently by whoever reads the table next.

## 7. Differential, gap, classification, pre-mortem

**Differential.** (i) The gap is in the gate — it should default an absent
schedule. Refuted: §29's no-default rule is the gate's correct behaviour and the
F24 note says so. (ii) The gap is three missing schedules — the ruling's reading,
and the one built. (iii) The gap is deeper: two of the three instruments have no
measurable spread in any data the estate holds. **Found true while building (ii)**
and carried onto the rows as bounds rather than hidden; it is why all three are
PROVISIONAL and why the fit-arms table carries a fee-floor sensitivity (§5).

**Gap (R3).** Missing: a registered charge for SPY.US, EURUSD.FOREX and
XAUUSD.FOREX at IBKR. Today in its absence: `CostScheduleAbsent`, the arms
measured on two instruments, and creation's fallback pricing an unregistered US
name by the thin rule and an fx or metal name by the class figure. **What the
mechanism does that the check does not require:** the gate only needed three
numbers; the rows carry a fee FORM the crosses lack (the minimum as a floor,
§7 below), a live tick floor, declared classes, and `roll_upper_bound_bps`, a
bound defined on every Roll verdict that `cell_cost`'s unidentified branch can
now use instead of falling to the constant.

**Classification.** Not a venue order, not the universe or compliance (SPY stays
FAIL-as-fund; XAUUSD's route stays its ETFs; both said on the row), not a §51 /
§46.3 amendment, not an append-only rewrite, not an external send. It IS three
new numbers in a decision path (the T2 dial, every edge gate, the fit-arms
table). Built on the footing the fx crosses and F81 were: delegated cost acts
under addendum 665, PROVISIONAL R-F12-1..3 (§8), IN FORCE, AWAITING PRESENTATION
(addendum 718), reverting in one act each (three builders out of
`F12_SCHEDULES`).

**Pre-mortem — "this failed in a month: why?"** (a) Someone read 7.11 or 6.48 as
a measured spread and tuned a strategy's edge bar to it. Mitigated: the rows say
UPPER BOUND in capitals, `spread_cost` is in the unmeasured set, and the
conformance tests pin the sentences. (b) A quote sample arrived and nobody
re-registered. Mitigated only by the closer being named on every row; the
venue_fees drift loop reads realtime medians only and is blind to these names
(F81's pre-mortem, unchanged). (c) The fx class figure moved after all because a
new reader restated the suffix proxy. Mitigated: `test_spot_gold_is_commodity_
and_the_fx_class_cost_did_not_move` carries the plant (on the suffix selector gold
IS the widest). (d) The 2023 gold week is a different market from 2026's; the
bound is stale. True, stated, and the only intraday gold data that exists.

## 8. Rulings — self-resolved, PROVISIONAL, break-tested

- **R-F12-1 (SPY).** An unregistered-by-quote liquid US name is registered at the
  one-sided 99% UPPER BOUND of its unidentified Roll-15m, with the live tick
  floor, `spread_cost` unmeasured, research-only stated. *Alternatives rejected:*
  one tick as the point (F81's corrected defect); the class constant (a blur the
  registry exists to replace); wait for the login (the ruling says register).
  Break-test: the bound is defined and monotone on every verdict, finds a planted
  2 bps bounce, and reproduces from the committed fixture
  (`tests/test_cost_registry_f12_registered.py`); the registered run's SPY
  figures are re-derivable at the gate's lookup.
- **R-F12-2 (EURUSD).** Roll-15m point with the year-stepped band, EODHD-derived
  and stated, on the MINIMUM fee form. *Alternative rejected:* the add form the
  crosses use — IBKR's figure is a minimum; carrying it as an add would repeat
  the ISUS v2 defect on a row registered the same day it was named (CL-300).
  Break-test: at USD 5k the commission is the floor exactly (4.0 bps), at USD 1m
  the rate exactly (0.20); a row given both forms is refused.
- **R-F12-3 (XAUUSD).** Spot London gold at the metals tier, storage carried,
  the one-week bound as the point, class commodity, route stated.
  *Alternatives rejected:* EDGE daily (§4: noise); forex's 0.20 bps (not the
  published metals figure); class fx (would move the fx class figure, §3.4);
  leave unregistered (the ruling says register; the alternative is listed for
  Hussain in the hand-off as option (iv)). Break-test: §3.4's plant; the bound
  reproduces from the fixture; the commodity class blocks paper's fallback
  rather than charging fx.

**What closes all three:** one quote sample each through
`scripts/ibkr_quote_spread.py`, behind the gateway login deferred 2026-09-23.
SPY needs only the delayed feed (F81's reader); EURUSD and XAUUSD need the
realtime IDEALPRO quote, which the account has for forex (G17 measured on it).

## 9. Measured on this tree

- Every pre-existing schedule (18) and correction (6) field-identical to HEAD
  after the builders gained their keywords (`dataclasses.asdict` comparison,
  2026-10-16).
- Round trips at the gate's lookup (USD 10,000; share price USD 100 for SPY,
  i.e. 100 shares): SPY 8.68 bps (2 × 3.555 spread + per-share commission,
  venue, SEC and FINRA at 100 shares), EURUSD 5.40 (2 × (2.00 floor + 0.70)),
  XAUUSD 10.48 (2 × (2.00 floor + 3.24)). At the 2026-10-15 SPY close of
  771.79 (13 shares, the USD 0.35 minimum binding) SPY reads 8.10. At USD
  5,000: EURUSD 9.40, XAUUSD 14.48; at USD 100,000: 1.80 and 9.48. The USD 2.00
  minimum dominates both notional rows at the creation and paper sizes — the
  #37 distortion, disclosed; at the gate's lookup it is 4.0 of EURUSD's 5.4 bps.
- fx class figure before and after: 6.20 bps both (MXNZAR v2); on the suffix
  selector it would have read 7.98.
- Cost-registry test files: 206 passed → 2 re-pointed (the form census and the
  tick-floor census, both with dated notes) → all green; the new file 19 tests.
- The first full suite after the build found 15 more failures, all one shape:
  census and selector pins that read "registered" without a date, now that
  three TARGETED instruments hold schedules effective 2026-10-16 —
  `test_cost_block_round_trip_unit` (9: its row builder took every registered
  pair at a frozen AS_OF of 2026-10-12, four days before the rows exist; it now
  takes the pairs whose schedule COVERS that day), `test_cost_coverage` (the
  "targeted and registered are DISJOINT" finding, now a named three-pair
  meeting by ruling; and the coverage gate's I3 label, §9a), the venue-fee form
  census (7 per-share; three declared minimum-form rows), and
  `test_asset_class_authority` (the two classifiers disagreed on XAUUSD — the
  finding that fixed CL-301's parse half). No assertion's criterion changed;
  each edit carries its dated note.

## 9a. The coverage gate's label, and why the gate was edited

`scripts/mc_cost_coverage.py` builds its worlds from `REGISTERED`, a list of
every schedule the registry holds, and labels a per-share row drawn without a
price NEEDS_SHARE_PRICE. Its `AS_OF` is 2026-09-26. With SPY.US registered
effective 2026-10-16 the registry answers `CostScheduleAbsent` for 2026-09-26 —
correctly — and I3 read a true answer as a conflation (21 of 200 worlds). The
LABEL was wrong, not the mechanism: `REGISTERED` is now the schedules that
COVER `AS_OF`, with a dated comment; I1–I5 are unchanged, the clean run is
GREEN and the three plants still go RED (`tests/test_cost_coverage.py`). The
gate writes no record, so the artifact census does not move; the write-site
census (`tests/test_f66b_scratch_and_sites.py`) and `tests/test_artifact_records.py`
were run after the edit.

## 10. Leftovers (every line tagged)

- The three fx crosses carry IBKR's USD 2.00 minimum as an ADD — `CL-300`
  (F82-NON-US-EQUITY-COST; a CORRECTION on four live paper strategies, not this
  act's).
- XAG / XPT / XPD .FOREX parsed fx by suffix while the universe says commodity —
  `CL-301` (new cluster F90-METAL-CLASS-BY-SUFFIX): the parse half fixed in
  this diff (ISO 4217 metal codes → commodity); the row stays OPEN for the
  universe-read design and the commodity class cost.
- SPY's and XAUUSD's spread points are bounds, closed only by a quote sample —
  `LIMIT — measured: Roll unidentified on every window; the closer is the
  gateway login Hussain deferred 2026-09-23 (the login-deferred register rows)`.
- The venue_fees drift loop cannot see these three names (realtime medians only)
  — `LIMIT — by design, F81's pre-mortem, unchanged`.
- `cell_cost.derive_us_equity` still falls to FLOOR_OR_CONSTANT where Roll is
  unidentified although a bound now exists — `LIMIT — not this cluster's file;
  F10's one open row owns `derive_us_equity` (addendum 765's build)`.

## 11. Agreement

**Agreement:** code (the registry's three rows, the gate's registered run),
record (addendum 767's method for each leg; addenda 325 / 266 / 757 / 765 for the
forms and the bound) and research (Roll's identification, EDGE's measured noise
floor, IBKR's published tiers) agree on the fee legs and on EURUSD's point. They
DISAGREE on whether a spread can be stated at all for SPY and XAUUSD: the record
says register, the data say no estimator sees it. The disagreement is resolved
by registering the BOUND and saying so — not by a number that would read as a
measurement, and not by refusing the ruling.

## 12. Reproducibility — the two measurements made outside the gate

Both run against the gate's own committed functions and the live cache as it
stood on 2026-10-16; neither changes the gate (R3). Their records are
`artifacts/mc_fit_arms_2026-10-16_registered.fee-floor-sensitivity.json` and
`artifacts/f12_merge_line_2026-10-16.json`.

**Fee-floor sensitivity (§5).** For each of CL-18's five labels, resolve both
legs through `build_default_registry()` at the gate's `LOOKUP_SIZE_USD` and
`LOOKUP_SHARE_PRICE_USD` on 2026-10-16; for SPY, EURUSD and XAUUSD subtract the
spread component of each leg and add back SPY's live one-tick half-spread at
the lookup price; AMD and BTC keep their registered total. Feed the resulting
`{label: round_trip_fraction}` to `scripts.mc_fit_arms.real_cells(cost,
"data/cache")` and `adaptive_apex.research.fit_arms.arm_table(cells,
cost=cost)`; the four-of-five orderings are `arm_table` on each `cells` subset
with one instrument dropped. Fee-floor round trips: SPY 2.5655, EURUSD 4.0000,
XAUUSD 4.0000, AMD 10.7055, BTC 160.0000 bps.

**Merge line (§6).** `real_cells(0.0, "data/cache")` (gross, so no cost
convention enters a correlation); for each cell, every grid member's DEVELOPMENT
span only (`holdout.boundary_for_dated` at the ruled fraction — the holdout is
never read), truncated to the shortest member; Pearson correlation of every
member pair; for each candidate line, union-find over pairs at or above it and
count the connected components — the number of BETS the cell holds at that
line. Reported: the pooled pairwise distribution, the share of pairs at or
above 0.90 / 0.95 / 0.98, members → bets at each line, and the per-family
median correlation.
