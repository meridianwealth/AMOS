# R-CL779 — the priceable span: how much priced history research needs, and whether to register backward (F213 / CL-779, G39 CP-PRICEABLE-SPAN)

**Four-step: step 1 of 4**

Session A13, worktree wt-A13, 2026-12-02. Handed by the dispatcher (F160 / CL-658) from batch B-2026-12-02
(Hussain, 2026-12-02: "batch approved and sessions cleared with build order called"), labelled RESEARCH ONLY
to station 3 because the row needs a ruling. amos-assistant's standing word (2026-12-01, memory
`feedback_ruling_never_parks_a_build`): solve the ruling with graded research, build the recommendation
PROVISIONAL with its break-test, and stop only at an act that is Hussain's own. A backward registration is
such an act (a new number a decision path reads, HALT class under `config/delegation_interval.yaml`; G39's
own cell: *"a schedule extended backwards carries its own provenance and is the operator's act, never
engineering's"*). Nothing in this note registers a schedule.

**The row, quoted** (vault `05-build/open-items.md`, CL-779): *"History before 2026-05-31 cannot be costed:
how much priced span research needs, and whether the operator registers backward, are both undecided."*
G39's Done cell: *"the priced span is stated as a figure beside the available span, and whichever route is
taken is DATED"*.

**Settled rulings this note does not re-open** (R2): CL-222 / L67 (addendum 753): an EDGE backtest through
`price_window` prices each bar at what the trade COST, with the run's own `known_by`; addendum 291 (R-B):
research may run on a DECLARED interim, promotion may not; F10 / CL-06 (`cell_cost`): the creation loop
asks T2's own oracle, so `cost_source == registry` IS T2 priceability; addendum 293 item 10: the crypto
cost grid of `research/cost_sensitivity.py`; ratified 3070381a (F12 / CL-361): a registry-priced cell's
station pays the registry per order.

## 1. Step 1 — the measurement, and every option broken alone on our stores

`research/measure_cl779_priced_span.py` (read-only; run 2026-12-02 ~11:10Z against the live tree
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`). Every figure below is **derived from data** from it.

### 1.1 What the registry can price, and what research stands on

* **Registry:** 70 schedules over 50 instruments; earliest `effective_from` 2026-05-31 (BTC-USD v1), newest
  2026-11-16. By the month each instrument's FIRST schedule begins: 2026-05: 1, 2026-07: 1, 2026-09: 8,
  2026-10: 3, 2026-11: 37. G39's 16 schedules (2026-10-06) are now 70; its earliest date has not moved.
* **BTC history** (`data/BTCUSDT_1d_full.csv`, 3,180 bars, 2017-08-17..2026-05-31): 3,179 bars (100.0%)
  lie before BTC-USD's first schedule. G39's "8.8 years" holds.
* **The creation loop's judged rows** (`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`,
  `bg_pending.jsonl`, judged on or after 2026-10-12, 1,410 rows, 1,396 with a recorded series span in
  `data.consumed`): series span median **26.7 years** (min 4.8, max 36.9). The share of each series that
  lies on or after its instrument's first schedule (calendar share of [first, last]; bars are not dated one
  by one in the row, an approximation): **median 0.00%, mean 0.01%, max 2.83%**; no row reaches 10%. The
  longest priced span any judged row stands on is 0.19 years. Charged cost source: class interim 1,310,
  venue measurement 63, registry 37.
* **The 37 registry-priced rows are no exception:** each charged a schedule that began in 2026 to a series
  that began decades before it. Example, the newest: COST.US judged 2026-12-01 at *"registry
  USEQ_COST_IBKR_TIERED_INTERIM_UNMEASURED@1 ... as of 2026-12-01 ... ALL-IN round trip 16.28 bps"* over
  9,297 bars from 1990-01-02. Median priced share of the 37: 0.27%.

**So G39 understates the gap.** It is not that BTC's history before 2026-05-31 cannot be costed; it is that
**no judged series in the creation loop has more than 2.83% of its span inside any registered schedule**,
for every asset class. The registry cannot price the past of anything research judges.

### 1.2 What the estate does today in the gap's absence — two conventions, one per owner

* **The creation loop** (`adaptive_apex/research/cell_cost.py` `registry_cost`, called with
  `as_of=run_on`): resolves ONE figure through `testing.cost_dial.resolve_cost_dial(on=run_on)` and charges
  it to every bar of the series. That is a **decision-date convention**: every past bar is charged what the
  trade would cost if placed on the judgement day. The judged row's `cost` record
  (`cell_cost.cost_record`) carries `round_trip_bps`, `notional_usd`, `source`, `basis`, `t2_priceable`,
  and nothing about the span: the basis text says *"as of 2026-12-01"* and never that the figure was charged
  to 36 years that predate the schedule.
* **The library backtests** (`adaptive_apex/research/backtest_costs.py` `price_window`, called by
  `scripts/library_backtest.py`, `backtest_all_runnable.py`, `backtest_s023_breadth.py`,
  `backtest_s054_crisis.py`, `backtest_s210_index_add.py`, `loop_first_pass.py`,
  `loop_open_universe.py`, `loop_extended_pilots.py`): resolves EACH BAR at its own date, and where the
  registry refuses (every bar before the first schedule) charges a declared interim and COUNTS the bar as
  ASSUMED. That is a **bar-date convention**, and its count is exactly G39's "priced span beside the
  available span", but only on these scripts, and only in a summary string
  (`CostBasis.summary()`); the `post_test.jsonl` row (newest read: `data/backtests/s276`) carries
  `cost_model_version: "11.0bps round-trip"` and no count.

R4 clause (a): **a contradiction between two owners is the finding.** The two conventions answer different
questions (what the trade would cost now; what it cost then) and neither owner states which question it
answered, beside the span it could answer it for.

### 1.3 Every option, broken alone on our stores

**O1 — register backward** (dated schedules reaching before 2026-05-31, from venues' published historical
fee pages). Broken on three counts:
* *The registry's own standard cannot be met.* Every registered crypto schedule is *"Measured against
  real fills routed through the real compliance pipeline"* (BTC-USD v2's docstring) or declared interim and
  unmeasured; BTC-USD v1's own stated gap records that *"The actual measurement fills are both dated
  2026-06-01"*. Before 2026-05-31 this account has no fill to measure against, so a backward schedule would
  be the first in the registry that cannot be checked against what the account paid. The account's fee
  doubled within two months of opening (40 to 80 bps a side, both schedules verified): a published base-tier
  page does not say what THIS account class would have paid.
* *It changes no creation judgement.* The creation loop resolves at `run_on` (1.2), so a schedule dated
  2019 is never read by `registry_cost`; 1,396 of 1,396 judged rows would charge what they charge today.
* *Where it does bite, it loosens.* In `price_window` an assumed bar becomes a resolved one at the historical
  fee. Where that fee is below today's (Kraken's: the account now pays 80 bps a side), history is charged
  less than the account will pay. On the cost-sensitivity record (`data/health/cost_sensitivity_latest.json`,
  run_on 2026-12-01, crypto toll leg) 686 cells clear the toll at 160 bps a round trip and 1,933 at 50: a
  cheaper historical charge is not a refinement, it roughly triples the crypto cells that clear the toll.
  The past fee is the right answer to *"what did it cost then"*; it is the wrong answer to *"will it pay
  now"*, which is the decision research feeds.

**O2 — refuse to judge outside the priced span** (research needs its whole series priced). Broken at once:
the longest priced span any judged row stands on is 0.19 years (about 48 daily bars); every judged series
would shrink below the judge's own `sample_sufficiency` door. It is the outage `cell_cost`'s docstring
already measured for refusing unpriceable instruments (*"1,252 of the 1,265 universe members are ABSENT to
T2's oracle today; refusing them is the outage"*), in the time dimension.

**O3 — judge the recent span only** (truncate each series to an era whose cost resembles today's). Breaks
on the measurement it needs: which era resembles today is an era-cost measurement, and O4 shows our stores
cannot make one. Truncating to the priced span is O2.

**O4 — estimate each era's cost from our own bars** (a historical spread series from the cached daily
bars, charged per era, kept OUT of the registry). Measured, part B of the script, through the estate's one
implementation `adaptive_apex/execution/spread_estimate.py`:
* BTC, EDGE (Ardia, Guidotti & Kroencke 2024) per year on daily OHLC: 37.1, 6.4, 9.1, 0.8, 8.7, 5.3, 1.5,
  0.3, **45.2** (2025), 0.2 bps for 2017..2026. No trend; 2025 reads as wide as 2017.
* Ten US large caps (AAPL, MSFT, JPM, XOM, KO, PG, IBM, GE, WMT, JNJ), Roll (1984) per year on the cached
  close (the caches hold one adjusted close a day, no high or low): median 72.6 bps in 1990, 52.6 in 1999,
  **199.3 in 2008**, 28.8 in 2024, **207.3 in 2020**; in 157 of 370 name-years the serial covariance is
  non-negative and the spread is not identified at all.
* The readings track volatility events (2008, 2020), not trading cost. `spread_estimate.py`'s own
  docstring predicted it from its planted worlds: *"at daily frequency on a 3%-vol name the range
  estimators read volatility as spread and the close estimators read nothing"*. **Our stores cannot
  measure a historical cost**; O4 has no honest input here. Era costs, if needed, can only come from the
  literature (step 2).

**O5 — keep the decision-date convention and STATE the priced span on every judged row** (the figure G39's
Done cell asks for, beside the available span; recorded, gating nothing). Not broken on the stores: it
changes no charged figure and no verdict (1,396 rows charge what they charge today). What it does not do:
it says nothing about whether the past was cheaper or dearer than today. Its break-test is whether stating
the span is enough for the decision, which depends on step 2's answer to *does charging today's cost to
the past mislead a forward decision?*

**O6 — O5 plus a declared era stress** (each judged row also records whether its verdict survives a
pre-span cost multiple taken from graded era-cost literature, recorded, gating nothing). Needs a NEW
number (the multiple); kept open for step 3, where its source would have to be graded A and the number
itself would be a HALT-class proposal, not a build.

**Step-1 reading:** O1, O2, O3 and O4 break on our stores. O5 survives and closes G39's first Done clause
without a new number. O6 is open on step 2.

## 2. Step 2 — graded sources, quoted from full text, at each break

**Four-step: step 2 of 4** (this section; the header line above stays as written at step 1).

The question asked of the literature: *when judging whether a strategy will pay going forward, should a
backtest charge each past bar the cost of its own era, or the cost the account will pay now, and what is the
risk of each?* A research-leg agent searched on 2026-12-02 (sources below); it could fetch no new full text
(SSRN, Wiley and the Wayback Machine refused; no PDF reader). **Every quote used to decide is therefore one
already read in full text and page-cited in this tree's `research/F10-literature-leg.md`** (F10 / CL-06,
2026-10-12), re-checked here against that file. The new finds are abstract or second-hand and are listed
NOT USED, as context only.

| Grade | Source | Quote (verbatim, from full text) | Bears on |
|---|---|---|---|
| A | Patton, A.J. & Weller, B.M. (2020), *JFE* 137(2):515-549, Duke WP p.31 (via `F10-literature-leg.md`) | "...suggesting that the firm examined in Frazzini, Israel, and Moskowitz (2015) is exceptional ... the longstanding disagreement on the profitability of momentum strategies likely arises in part because market-wide and single-firm analyses ... focus on different sets of institutions with different factor implementation technologies." | **Whose cost.** The cost that decides is the one facing the trader who will trade. For a forward decision that is this account's, which is the registry's figure on the decision day: O1's published historical fee is another trader's. |
| A | Chen, A.Y. & Velikov, M. (2023), *JFQA* 58(3), printed p.28 (via `F10-literature-leg.md`) | "FIM's conclusions, however, come from examining long historical samples going back to 1926, and mean net returns are highly sensitive to the sample period. Indeed, FIM's results for the 1998-2013 sample show more of a mixed result." | **The era risk.** A net result over a long sample can be carried by its early part. Applying today's cost to all bars does not remove that: it is a statement about gross edge across eras, which the cost leg cannot settle. |
| A | Chen & Velikov (2023), printed p.5 (via `F10-literature-leg.md`) | "Spreads are a lower bound trading cost because they correspond to the smallest market orders, but one might argue that even lower costs can be obtained with the strategic use of limit orders." | The cost a small taker pays is at least the spread; a backward fee page alone (O1) is a floor of a floor. |
| A | Hasbrouck, J. (2009), *JF* 64(3), p.1457 (via `F10-literature-leg.md`) | "The second important feature is that cross-sectional variation is larger than the aggregate time-series variation." | **Against O4 and O6's need.** For US equities the cost difference across instruments exceeds the difference across years; the estate already prices per instrument (`cell_cost`), which is where the larger error lives. |
| A | Abdi, F. & Ranaldo, A. (2017), *RFS* 30(12), St. Gallen WP p.5 (via `F10-literature-leg.md`) | "...the high-low estimator proposed by Corwin and Schultz (2012) further underestimates effective costs when the daily number of trades are lower, that is, when stocks (and markets) are less liquid." | **O4 broken twice.** Daily-bar estimators are biased low exactly in the illiquid early eras whose cost O4 would need; our own readings (1.3) track volatility instead. |
| B | Frazzini, A., Israel, R. & Moskowitz, T.J. (2018), "Trading Costs", AQR WP, SSRN 3229719; **AQR sells factor and style funds whose viability is the paper's conclusion** (via `F10-literature-leg.md`) | "We find actual trading costs to be an order of magnitude smaller than previous studies suggest" | **The source that argues the other way**: estimated historical costs overstate what a skilled trader pays, so era costs charged from estimators would be too dear. Scope: a large limit-order institution; Patton & Weller (A) find that firm exceptional. Shapes, does not decide. |

**Found on 2026-12-02 and NOT USED** (abstract-only or second-hand; context, never a basis):
- Jones, C.M. (2002), "A Century of Stock Market Liquidity and Trading Costs": abstract-only via a third-party page, figure second-hand (CXO, a subscription site). NOT USED. It would say US equity costs fell over the century; nothing below rests on it.
- McLean, R.D. & Pontiff, J. (2016), *JF* 71(1): read only through the CFA Institute digest. NOT USED. Its claim, that an edge can persist where frictions block arbitrage, is the mechanism behind the era risk.
- Chordia, Subrahmanyam & Tong (2014), *J. Acct. Econ.* 58(1): abstract-only. NOT USED. Anomaly returns *"approximately halved after decimalization"* per its abstract.
- Auer & Rottmann (2019), *J. Econ. & Business* 103: abstract-only, the replication that argues against Chordia et al. outside the US. NOT USED.
- Ardia, Guidotti & Kroencke (2024), *JFE* 161 (EDGE): abstract-only in this run. NOT USED here (the estimator itself is in `spread_estimate.py` and was used in 1.3 as code, not as a claim).
- Galati (2024), *JBF* 165 (Binance zero-fee pilot): search snippet only. NOT USED. It would say a fee cut can widen the spread, so a fee page alone does not give an era's cost.
- Kraken's historical fee schedule: not reachable (current page carries no dated history; archive refused). NOT USED. Our own registry is the only dated Kraken record, and it shows the fee RISING 40 to 80 bps a side in 2026, so for crypto "today's cost" is not the generous choice by construction.

### 2.1 What the sources change against step 1

1. **O1 is broken by the literature as well as the stores**: the cost that governs a forward decision is the
   trader's own (Patton & Weller, A). A published historical page is neither this account's past (it had
   none) nor its future.
2. **The decision-date convention (creation's) is the right cost for the forward question, and it is not a
   full answer.** Chen & Velikov (A) show the residual: net results over long samples are sample-period
   sensitive. That risk is in the *gross* edge's stability across eras, not in which cost figure is charged,
   so it belongs to the estate's existing era/holdout machinery (`forward_edge_check`, walk-forward with
   holdout, `regime_conditional`), not to the cost registry.
3. **O4 and O6 have no A-graded input.** No full-text source available here gives an era cost figure for
   this account's instruments, and the only quantitative era sources found (Jones, Chordia et al.) are
   abstract-only. O6's multiple would be a new number with no A basis: dropped for now, reopened only if an
   A source is read in full.
4. **The bar-date convention (price_window's) answers "what did it cost then"**, the question CL-222 ruled
   for library backtests. It stands (R2). What both owners lack is the sentence saying which question was
   answered, over how much of the span.

**Agreement:** the stores (1.3) and the full-text sources agree that historical cost cannot be measured
honestly from our bars and that the deciding cost is the account's own; they DISAGREE with nothing in the
code's creation convention, and they expose one gap the code does not close: no judged row states its priced
span or the convention its cost was charged under. The legs disagree only on the era risk, which the
sources raise and the cost leg cannot answer.

## 3. Step 3 — the options refined, and the recommendation

**Four-step: step 3 of 4** (this section).

Refined against steps 1 and 2:

| Option | Step 1 (stores) | Step 2 (sources) | Standing |
|---|---|---|---|
| O1 register backward | broken: no fill to verify against; changes no creation judgement; loosens `price_window` | broken: the deciding cost is the trader's own (Patton & Weller, A) | **drop** |
| O2 refuse outside the priced span | broken: 0.19 years at most, below the sample door | — | **drop** |
| O3 truncate to a like-cost era | broken: needs an era cost our stores cannot measure | era sources abstract-only | **drop** |
| O4 era cost from our own bars | broken: readings track volatility; 157 of 370 equity name-years unidentified | broken: daily estimators biased low in illiquid eras (Abdi & Ranaldo, A) | **drop** |
| O5 state the priced span and the convention on every judged row | survives; moves no figure | consistent: the forward cost is the account's own, and the record should say which question its cost answered | **recommend, build** |
| O6 O5 plus an era cost multiple | needs a new number | no A source for the multiple | **drop for now**; reopens only on an A source read in full |

### The recommendation (PROVISIONAL R-CL779-1, self-resolved under the 2026-12-01 word; Hussain confirms)

**I recommend** that the row's two undecided questions be dated as follows, and that O5 be built:

1. **No backward registration.** The registry remains the record of what THIS account pays, from its first
   verified fill. A historical schedule could not be checked against a fill, would change no creation
   judgement, and would charge library backtests less than the account pays. *This is the HALT-class act
   G39 names as the operator's; recommending NOT to take it adds no number to any decision path.*
2. **The priced span research needs is the decision date, not a historical span.** A forward judgement
   needs one figure priced: what the account would pay on the judgement day, which is what T2's oracle
   prices and what the creation loop already charges (`cell_cost.registry_cost(as_of=run_on)`). The
   bar-date convention of `price_window` stands for library backtests, as CL-222 ruled (R2). The available
   span stays as long as the data gate allows; nothing is cut.
3. **Build O5**: every judged row's `cost` record carries a `span` block: the convention the figure was
   charged under (`decision_date`), the date it was charged as of, the first date any schedule for the
   instrument is effective (`registered_from`, None where the registry holds none), the series' first and
   last dates and bar count, the bars on or after `registered_from` (exact, counted from the series dates
   the judge consumed), and their share. RECORDED, `gates: false`, like `performance` and `trade_unit`.
4. **The era risk is not a cost question** and is routed, not built: a long sample's net result can be
   carried by its early part (Chen & Velikov, A). That is the stability of the GROSS edge across eras, which
   the estate's walk-forward with holdout, `regime_conditional` and `forward_edge_check` already read. No
   new mechanism and no new number here.

**What the build does that the check does not require:** G39's Done cell asks for the priced span *"as a
figure beside the available span"*. The block also names the CONVENTION, so a reader can no longer take a
decision-date figure charged to 1990 for a figure measured in 1990 (the confusion step 1.2 found between
the two owners), and it counts priced bars from the very dates the judge consumed rather than from a
calendar approximation, so the figure is exact on every row.

**Break-test of the recommendation (the seven items):** reused holdout: none, nothing is judged. Hindsight
labels: none, the span is computed from the row's own series and the registry as of the judgement date.
Small N per cell: not applicable, a count per row. Uncounted trials: none, no trial is run or retried.
Cost differences: none, the charged figure is unchanged by construction (the gate proves it). A settled
ruling it re-opens: CL-222 is kept (`price_window` untouched); addendum 291 is kept (research still runs on
a declared figure). An existing module it duplicates: `backtest_costs.CostBasis` counts resolved and
assumed bars for the bar-date convention; the build REUSES its vocabulary and does not re-implement
resolution, it reads the registry's schedules once through `testing.cost_dial`'s own candidate match.

## 4. Step 4 — pre-registration (committed alone, before its gate exists)

**What is tested.** The priced-span rule of recommendation 3, as a pure function of (the series dates the
judge consumed, the registry's schedules, the instrument, the charged-as-of date), and the claim that adding
it moves no charged figure.

**The rule, fixed here.** `registered_from` = the earliest `effective_from` among the schedules
`testing.cost_dial._candidates` matches for the instrument (exact spelling, then the crypto vendor alias),
counting only schedules with `recorded_at <= as_of`; None when there is none. `priced_bars` = the number of
consumed series dates `d` with `d >= registered_from` (0 when None); `available_bars` = the number of
consumed dates; `priced_share` = priced/available (None when available is 0). `convention` =
`"decision_date"`, `charged_as_of` = the run's `run_on`. `gates` = False.

**The gate:** `scripts/mc_cl779_priced_span.py`, committed ALONE after this section and before any run. It
carries its own copy of the rule above (it may not import the build), an `R24` literal, and:
* **GREEN worlds**: seeded random registries (1-5 schedules per instrument, effective dates 2016-2026,
  random `recorded_at`) and seeded random daily date series (1990-2026 starts, gaps allowed); the rule's
  counts must equal a brute-force count bar by bar on every world.
* **RED plants**, each must be CAUGHT (the gate's comparison flags the planted recorder as wrong), each on
  worlds SHAPED so that plant can differ (P1: `registered_from` inside the series and bar density after it
  one fifth of before, the shape of a vendor gap or a 5-day to 7-day calendar; P2: a bar ON
  `registered_from`; P3: an early schedule learned after `as_of`; P4: no schedule; P5: a vendor `.CC`
  spelling):
  P1 calendar share in place of a bar count (the step-1 script's approximation); P2 `d > registered_from`
  (the effective date itself not counted); P3 a schedule recorded AFTER `as_of` admitted (hindsight);
  P4 no schedule read as `registered_from = min(series)` (an unpriced instrument reported fully priced);
  P5 the crypto alias not followed (a vendor spelling such as `BTC-USD.CC` read as unregistered when `BTC-USD` holds a schedule).
* **Unmoved figure**: on the live judged rows (`data/loop_state/bg_failures.jsonl`, judged on or after
  2026-10-12), recomputing each row's `cost.round_trip_bps` is out of the gate's reach; instead the gate
  asserts the rule's signature takes no cost input and returns no cost field (a structural check), and the
  build's twin test asserts `cost_record`'s existing four fields are byte-identical with and without the
  span.
* Seeds: `{"fixed": 779, "fixed2": 20261202, "fresh": "YYYYMMDDHH of the run, printed"}`; 2,000 worlds a
  seed.

**Decision rule, fixed now.** ADOPT the rule for the build only if: every GREEN world matches the brute
force exactly on all three seeds (tolerance 0, a count); each of P1-P5 is caught on at least 99% of its
worlds on every seed (basis, chosen a priori: a plant that slips past 1% of worlds is a recorder defect a
reader would meet weekly at the loop's ~200 judged rows a day); the structural check passes. Anything else:
DO NOT ADOPT, and the build waits on a re-registered rule. **Materiality:** the span block is a record, so
the material outcome is a WRONG count read as right; exactness is therefore the bar, not an effect size.

**What this cannot show**, stated now: that a reader acts better with the block (no reader study), and the
era risk (routed, step 3 item 4).

## 5. Step 4 — results (pre-registration 44b542e3, gate 70d6331a, every run counted): ADOPT

One scored run, 2026-12-02 12:17Z, `py -3.14 scripts/mc_cl779_priced_span.py --json`, the gate exactly as
committed at 70d6331a; no run before it (the gate was only byte-compiled before its commit). Output kept
whole in `research/R-CL779-gate-run-20261202.json`.

| Seed | GREEN mismatches (of 2,000) | P1 calendar share | P2 strict after | P3 hindsight | P4 absent as priced | P5 alias |
|---|---|---|---|---|---|---|
| 779 (fixed) | 0 | 99.95% | 100% | 99.90% | 100% | 100% |
| 20261202 (fixed2) | 0 | 100% | 100% | 99.85% | 100% | 100% |
| 2026120212 (fresh) | 0 | 99.95% | 100% | 99.80% | 100% | 99.90% |

Structural check (the rule takes no cost input and returns no cost field): passed.

**Against the pre-registered rule (section 4):** every GREEN world matched brute force exactly on all three
seeds (tolerance 0: met); each plant was caught on at least 99% of its worlds on every seed (lowest 99.80%,
P3 on the fresh seed: met); structural: met. **Verdict: ADOPT** the rule for the build.

**What the misses are**, read and not hidden: P3's 0.1-0.2% are worlds whose series has no bar between the
hindsight schedule's date and the known schedule's, so the wrong and the right recorder count the same bars;
P1's 0.05% are worlds where the rounded calendar share happens to equal the bar count. Neither is a world in
which the RULE is wrong (GREEN 0 of 6,000).

**What this does not show** (as pre-registered): that a reader acts better with the block, and the era
risk (step 3 item 4).

**The build that follows** (PROVISIONAL R-CL779-1): `adaptive_apex/research/cell_cost.py` `priced_span`
and `cost_record(span=...)`, called in `scripts/loop_background.py` `run_cell_pipeline` over the same
`series` the judge's `data.consumed` digest covers; plant and twin in `tests/test_cl779_priced_span.py`
(5 RED on HEAD 70d6331a's code, 5 GREEN with the build).

**Simulation leg:** scripts/mc_cl779_priced_span.py

**Agreement:** the three legs agree: the stores show no judged series priced beyond 2.83% of its span and no
honest era cost from our bars; the full-text sources put the deciding cost on the account's own forward
figure; the gate shows the span rule exact and every planted mis-count caught. They disagree only on the
era risk, which the sources raise and neither the stores nor the gate can answer; it is routed, not built.

## 6. Hand #2 (session A12, 2026-12-22) — the build re-read on the live record, and its break test

**Why a second hand.** A13's close F213-20261202T165459Z-400 was cancelled by amos-assistant on 2026-12-22 in the stale-close sweep (*"the cluster has open rows, so this queued close is certain to fail R"*); CL-779 now reads folded (`tools/handoff_check.py F213-PRICEABLE-SPAN --no-tests`: R ok, B ok). Nothing in the build is changed by this hand. R-CL779-1 stays PROVISIONAL with Hussain (provisionals queue since amos-assistant's word of 2026-12-02).

**Measured on this tree, live store** (derived from data: `data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`, `bg_pending.jsonl` in the live tree, rows judged from 2026-12-03): 95 of 95 rows judged from 2026-12-09 carry the span block; 0 of 35 judged 2026-12-03..08 do. The split is the release: ba1df8c3 is an ancestor of 0ba5bb7e, and r20261207-0ba5bb7 was adopted 2026-12-08 (ledger addendum 1651). Largest live `priced_share` 0.057, so step 1's finding (no judged series is materially priced) still holds.

### Break test F213-PRICEABLE-SPAN#1
- attack the check's own claim :: `py -3.14 research/cl779/break_test_f213_1.py --live-root C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` — the claim "every creation judgement states its span" holds only from adoption: 95/95 from 2026-12-09, 0/35 before; the earlier rows stay as written (append-only)
- include files I did not write :: `data/loop_state/bg_failures.jsonl` (written by the standing creation loop, not by this build) read by the same script; `adaptive_apex/testing/cost_dial.py` `_candidates` (T2's matcher) exercised through `tests/test_cost_dial.py`
- vary the world size :: `py -3.14 scripts/mc_cl779_priced_span.py --worlds 200 --fresh 2026122221` — GREEN 0 of 200 on seeds 779, 20261202 and 2026122221; plants 99.5%-100%; structural True; ADOPT (pre-registered size was 2,000)
- try the obvious fix and show it is wrong :: research/R-CL779-priceable-span.md:77 — O1 (register backward) has no fill to verify against, changes no creation judgement and would loosen `price_window`
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_cell_cost.py tests/test_cost_dial.py tests/test_cl779_priced_span.py -q` — 42 passed, 1 deselected
- reproduce on the unchanged code first :: `git show ba1df8c3^:adaptive_apex/research/cell_cost.py` carries 0 occurrences of `priced_span`, so every rule test raises AttributeError on the parent (A13's addendum 1501: 6 of 6 RED on HEAD's code); and the 35 pre-adoption live rows above are the unchanged code observed running
- walk it on the AST, not on a string :: `research/cl779/break_test_f213_1.py` `ast_leg` — inside `run_cell_pipeline`, exactly one `priced_span` call, `dates=` a comprehension over `series`, `as_of=run_on`: PASS; mutated copies (`other` for `series`, `None` for `run_on`) each FAIL by name

**Agreement:** the live store, the code's AST and the gate agree that the span block is built, wired over the judge's own series, and running since adoption; they disagree only on the 35 pre-adoption rows, which is the release boundary and not a defect.
