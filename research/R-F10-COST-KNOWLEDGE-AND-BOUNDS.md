# R-F10-COST-KNOWLEDGE-AND-BOUNDS — what a backtest knows, and where creation's cost is bounded

*F10 `LOOP-COST-INPUT`, its last four rows: CL-222, CL-223, CL-224, CL-229. Session prod-49, 2026-10-15/16. Gate `scripts/mc_f10_cost_knowledge_and_bounds.py`. Tests `tests/test_f10_cost_knowledge_and_bounds.py`.*

## 1. Station 1 — every row re-verified on HEAD 5bd426d

| Row | The row's claim | Re-measured | Holds? |
|---|---|---|---|
| CL-222 | `price_window` passes no `known_by`; CHFZAR 09-20 12.385 vs 2.8545 known later; ISUS 09-25 16.3 vs 15.285 | measured the same: CHFZAR 12.385 known that day, 2.8545 known 2026-10-15, `price_window` returned 12.385; ISUS 16.3 / 15.285, `price_window` returned 16.3 | yes, exactly |
| CL-223 | creation charges a Kraken cell its touch round trip, a declared lower bound; the walk past the touch was refuted as a charge | `cell_cost.block_round_trip` returns the touch figure with *"a LOWER BOUND at USD 5,000 (R-CL216-2)"*; R-CL216 §5's break test: P2 passes 12 of 54 break worlds | yes. The row's remedy (*"both book sides walked over many reads and the depth exponent measured"*) does NOT survive its own measurement unchanged: a many-read, both-sided VISIBLE walk still carries kappa, which no number of reads measures (§4) |
| CL-224 | the equity interim has no peers and no floor; 11.02 bps for every unregistered equity | `kind_interim` equity: `floor = None`, returns `equity_rt`; the per-instrument cost store holds 264 rows, none equity; 7 judged cells were charged 11.02 by this branch (FUJIY.US 2, XAGUSD.FOREX 2, SKFRY.US, CTAS.US, XAUUSD.FOREX), from `data/loop_state/bg_failures.jsonl` | yes, and wider than written: the 4 metals routed to US ETFs pay it too |
| CL-229 | two ISUS v2 texts still say v2 *"was true of its own period"* against the ruled CORRECTION | both found (v2's `effective_to` comment, v3's docstring) | yes |

**Absence confirmed, with its search on record.** Does CL-222's shape reach creation itself? `scripts/loop_background.py` prices the cell at `run_on` (the real run day) BEFORE `cell_run_on` (the data's date in `--continuous`) is computed, so creation resolves with today's knowledge and a correction applies. Not a defect. T2's dial resolves at today's date and is likewise unaffected.

## 2. R4 — routed before declaring anything broken

- CL-222, step 2 (the thing's own docstring): addendum 677 left it on purpose, *"adopting a late `known_by` for an edge backtest ... is each caller's own cost act and is not done here"*. So it is not a bug in the registry; it is an unbuilt caller act, and the row stands.
- CL-224, clause (c): *"UNMEASURED here, and under R4 (c) a declared gap places no bound on the error in either direction"*. The declared gap explains why nothing was measured. It is not a reason to keep the value.
- CL-229, clause (a): the docstring and `VERSION_STEPS` are two owners in one module, and they disagree. The ruling settles which one is right. Only the text was left standing.

## 3. Research — graded

Every quote was read from source by three research readers (pypdf on the PDFs). Working-paper pagination is stated where the journal text was not read.

| Grade | Source | Quoted | Bears on |
|---|---|---|---|
| A | Croushore & Stark 2001, *J. Econometrics* 105 (Phila Fed WP 99-4 read) | *"the data that should be used in these studies are not the (final, revised) data ... but rather the original, unrevised data available to economic agents who were around at the time"* (WP p.1); yet their forecast test uses *"today's data ... as actuals in calculating the forecast error"* (WP p.32) | inputs are read real-time, and outcomes at the latest vintage (CL-222) |
| A | Croushore 2011, *J. Economic Literature* 49(1) (Phila Fed WP 08-4 read) | *"The best overall measure of the 'truth' may be the latest available data"* (WP p.14). His exception is a REDEFINITION that no one could have anticipated, not a correction | a cost charged to a trade is an outcome, so the corrected figure applies |
| A | **AGAINST** — Orphanides 2001, *AER* 91(4) (FEDS 1998-03 read) | *"estimated policy reaction functions obtained using the ex post revised data can yield misleading descriptions of historical policy"* (p.1) | constrains SIGNAL inputs: where a rule READS the cost, the point-in-time reading is the honest one for that rule |
| A | Jensen & Dyreson (eds.) 1998, *Consensus Glossary of Temporal Database Concepts* | *"The valid time of a fact is the time when the fact is true in the modeled reality"* | a correction changes the valid-time picture and keeps the transaction-time record |
| B | Fowler, *Bitemporal History* (2021; consultancy author) | *"actual history records what history should be given perfect transmission of information"* | the same split, from the practitioner side |
| A | Roll 1984, *J. Finance* 39(4) | *"the more frequent the observations the better"* (p.1130) | Roll on 15-minute closes (CL-224) |
| A | Hasbrouck 2009, *J. Finance* 64(3) | *"positive autocovariances are more likely for low values of the spread"* (p.1448) | the identification test rejects mostly liquid names, which is correct |
| A | **AGAINST** — Jahan-Parvar & Zikes 2023, *RFS* (FEDS 2019-051 read) | *"the measures based on daily data are highly upward biased and imprecise ... when the true transaction costs are small relative to volatility"* (p.1); DJIA 30 effective spread *"4.3 basis points"* (p.19) | low-frequency spreads over-read liquid names (the conservative direction for a charge), and one tick understates names above about USD 100 (CL-281) |
| A | Ardia, Guidotti & Kroencke 2024, *JFE* 161 | *"ROLL is affected by an upward bias for small spreads that arises from truncating negative estimates"* (p.7) | the same direction. The identification test does not truncate; it refuses |
| A | Chen & Velikov 2023, *JFQA* (FEDS 2020-039 read) | *"Spreads are a lower bound trading cost"* (p.5); *"low-frequency spreads are upward biased by 25-50 bps after 2003"* (p.7) | a floor is a floor and never the point; peer imputation inherits the bias |
| B | Yao & Ye 2018, *RFS* (2013 draft read; the 50% figure is Credit Suisse's own measurement, and Credit Suisse sells execution) | *"tick-size constraints are more likely to be binding for large stocks"* (p.13) | one tick is a defensible point only for liquid names priced under about USD 100 |
| A | SEC Regulation NMS Rule 612, 17 CFR 242.612 (primary) | the minimum pricing increment is USD 0.01 at or above USD 1.00 | ONE TICK is the narrowest possible quote: a TRUE lower bound, which is what makes the floor a floor |
| A | Frey & Sandås 2017, *Quarterly J. Finance* 7(3) (CFR WP 09-06 read; Xetra) | *"approximately 80% of the executed shares originate from initially hidden volume for these orders"* (p.13) | kappa < 1: executed depth exceeds displayed depth (CL-223) |
| A | **AGAINST** — Donier & Bouchaud 2015, *PLoS ONE* (MtGox 2013) | *"a large fraction of the liquidity is not latent, but actually posted in the order book"* (p.3) | in crypto (2013, one dead venue) the visible book was close to the true supply, which argues kappa ≈ 1 |
| A | **AGAINST** — van Kervel 2015, *RFS* 28(7) (abstract only; shapes nothing beyond its direction) | *"trades on one venue are followed by sizeable cancellations of limit orders on competing venues"* | kappa > 1: displayed depth fades on arrival |
| B | Kraken docs, WebSocket v2 `level3` and REST `Trades` (the venue documents its own product) | the L3 feed *"excludes ... Hidden quantity of iceberg orders"*; each trade carries *"<buy/sell>, <market/limit>"* | Kraken's visible book provably omits size, and the public tape can group a taker's fills |
| A | Makarov & Schoar 2020, *JFE* 135 | public trades carry a millisecond time stamp and *"an indicator whether the trade was buy or sell initiated"* | precedent for joining signed public trades to book snapshots |

Marshall, Nguyen & Visaltanachoti 2019, Holden & Jacobsen 2014 and Banz & Breen 1986 are **CITED AND NOT QUOTED** and shape nothing. Bessembinder, Panayides & Venkataraman 2009 was read from its abstract only, and its magnitude shapes nothing. No C is leaned on.

## 4. Measured — our own stores

**CL-223, kappa, measured for the first time** (`scripts/measure_kraken_kappa.py`; store `data/health/kraken_kappa_samples.jsonl`, append-only; summaries appended beside it). Run 1 was 2026-10-15, 35 minutes, BTC, ETH, SOL, ALGO and PAXG, PUBLIC endpoints only:
- 5,458 taker runs, of which 825 were informative (the snapshot predicted a walk);
- 302 runs filled more size at the first price than the snapshot displayed there, which is direct hidden-size evidence;
- the pooled median kappa is 0.0. That is not the finding: the snapshots were a median 3.5 s old and the first fill sat a median 0.8 bps off the snapshot touch, so the book had moved;
- on the CLEAN subset (first fill at the snapshot touch, snapshot under 2 s old) n = 63 and the median is **0.32**, interquartile range 0 to 1.0;
- 84% of informative runs are marketable LIMIT orders, which truncate their own walk (kappa is biased DOWN). Takers also choose deep books (DOWN). A stale snapshot pushes kappa UP.

Run 2 (2026-10-16, ETH and SOL, faster polling, 25 minutes): median snapshot age 0.86 s, 1,123 runs, 123 informative; its clean subset alone read median 0.97, lower bound 0.74. **That headline was sampling noise, and the first reading of it was wrong.** I first read run 2 as showing that staleness biases kappa DOWN. The break-down refutes it:
- the clean medians by snapshot age are non-monotone (0.23 / 0.85 / 0.40 at under 0.5 s / 0.5-1 s / 1-2 s);
- per (run, pair) the medians run from 0.0 (SOL, run 1) to 1.0 (ETH, run 2);
- the ratio is BIMODAL, piling up at 0 (more size at the first price than displayed) and at 1 (the walk as shown), with an interquartile range of about 0 to 1.2.

The CL-216 gate, shadow-run with run 2's floor of 0.74, decides P2, and with 0.5 it decides P1, so the decision flips between those two values. **One run's median is not an input to that rule.**

**The reading, both runs pooled:**
- **clean subset (first fill at the snapshot touch, snapshot under 2 s): n = 110, median 0.74, lower 95% bound 0.35, upper 0.92**;
- 6,581 runs in total, 948 informative;
- 346 runs with direct hidden-size evidence;
- 80% of the clean runs are marketable LIMIT orders, which truncate their own walk (DOWN).

The lower bound is below 0.5, the break world P2 failed in, so the touch charge stands on R-CL216-3's own pre-registered rule. The visible walk sometimes over-states a sweep (hidden size) and often does not, and nothing yet says which on a given pair. Minors are UNOBSERVED at the creation notional: ACA-USD had 21 market trades in 247 hours, median USD 19.

**CL-224, measured on the caches.**
- Roll-15m is identified on 94 of 425 cached US names, median 31.5 bps (p10 13.8, p90 104.0). The one-tick median is 1.08 bps.
- Daily volume exists for only 78 US names, and on those the registry's own 1M-share split reproduces all four registered classifications.
- **A zero-return-share proxy (Lesmond, Ogden & Trzcinka 1999) was tried and REFUTED at 15 minutes:** at every threshold the thin and liquid names overlap, for example 3 of 5 thin names caught against 5 of 50 liquid misread. It was dropped.
- At the registry's own window (to 2026-09-22) the derivation reproduces AMD 0.16, CHRW 0.65 and ATEYY 56.00 exactly. AIQUY's registered 14.91 is a raw Roll that the identification test now refuses.

**Live effect, measured on 2026-10-14 data:**

| Instrument | Old charge (bps) | New charge (bps) | Case | Note |
|---|---|---|---|---|
| FUJIY.US | 11.02 | 73.41 | THIN_ROLL | Roll point 41.2 bps, charged at its 99% upper bound |
| SKFRY.US | 11.02 | 194.83 | THIN_ROLL | Roll point 120.5 bps, charged at its 99% upper bound |
| ATEYY.US | registry-priced | 86.96 if unregistered | THIN_ROLL | the registry's own schedule still governs it |
| AMD.US | 11.02 | 1.88 | LIQUID_TICK | registered: the registry governs |
| CHRW.US | 11.02 | 2.80 | LIQUID_TICK | registered: the registry governs |
| CTAS.US | 11.02 | 11.02 | FLOOR_OR_CONSTANT | |
| XAUUSD.FOREX | 11.02 | 11.02 | FLOOR_OR_CONSTANT | held as GLD.US |
| XAGUSD.FOREX | 11.02 | 11.02 | FLOOR_OR_CONSTANT | held as SLV.US |

## 5. Simulated — the equity Monte Carlo, criterion fixed first (sha1 `31e7d412bfe7`)

**Worlds.** A planted 15-minute mid with a half-spread bounce (Roll's own model), with:
- s in 2 / 5 / 15 / 40 / 100 bps;
- sigma in 0.1 / 0.3 / 0.8% per bar;
- n in 600 / 2,500 / 6,500 bars;
- ADV unknown;
- seeds 20261016, 7 and 11, 40 reps each.

**Rule.** Adopt iff (a) pooled over the thin worlds, the rule is permissive on fewer cells than the 11.02 constant, AND (b) in every world it is never more permissive than the constant by more than 2 points.

- **Design 1 (charge the Roll point): REJECTED.** Its median |log error| is 0.01-0.11 against the constant's 0.33-2.23, but as an unbiased estimator it is permissive about half the time, and in the low-volatility 5 bps worlds it is 32-42 points more permissive than a constant that over-charges them.
- **Design 2 (charge the one-sided 99% upper bound, z = 2.326, chosen a priori from (b)'s own 2-point tolerance): ADOPTED.** Its thin-world permissive share is 0.163 against 1.0, with worst excess 0.0. In the 505 cells where the estimator flags that its se does not cover, the bound fell below the truth 0 times. The identified Roll's median ratio to truth is 1.008.
- Two designs were tried and both are recorded; the criterion was not moved.

**The gate is GREEN:** 9 of 9 invariants, and 4 of 4 plants RED, each firing exactly the invariant it attacks. Two of its own invariants were wrong on the first run and are corrected on the record:
- I4 matched the phrase inside the correction note itself;
- I6 compared an exact one-tick floor with the registry's two-decimal rounding.

A third first-run reading was a REAL finding about the registry, logged as CL-281 (§8).

## 6. Pre-adoption checklist

| check | finding |
|---|---|
| reused holdout | none: no strategy is judged |
| hindsight labels | CL-224's window ends BEFORE the cell's day (tested with a planted post-day spread); CL-222's corrected figure is an outcome, never a signal input (§3) |
| small N per cell | **CL-223: decisive.** The clean kappa subset has n = 63, so its lower bound is reported and never charged. CL-224: below 260 closes no spread is derived |
| uncounted trials | equity: 2 designs, both recorded; liquidity proxy: 1 tried and refuted; kappa: no adoption |
| cost differences | creation's derived equity charge is MORE conservative than the registry's own thin rule (upper bound against point). Stated: the registry is senior wherever a name is registered |
| a settled ruling it re-opens | none. R-CL216-3 stands ON a measurement now; addendum 677's design is applied by its own named caller act; the ISUS CORRECTION ruling is executed in the text |
| an existing module it duplicates | none. The US-equity commission is the registry's own builder on a scratch registry; Roll is `spread_estimate`; the book walk is `per_instrument_cost.depth_to_fill_bps`; `kraken_depth_adapter`'s pair map was not extended (the collector names its pairs) |

## 7. Rulings — self-resolved, PROVISIONAL, break-tested

- **R-CL222-1.** An edge backtest prices with `known_by` = the run's own recorded date. The point-in-time reading stays available and is declared on the basis, with its refuted bars COUNTED. *Alternative rejected:* default `known_by` to the registry's newest `recorded_at`. That is deterministic but would hide the knowledge date from the run record. Break test: gate I1/I2 (64 restated bars, 0 mismatches), and the plant `known-by-ignored` goes RED.
- **R-CL224-1.** An unregistered US equity is derived, by the registry's own rule, from its own data: floor = published commission + one tick (Rule 612); LIQUID_TICK by known ADV ≥ 1M; THIN_ROLL at the identified Roll's 99% upper bound; else the larger of floor and constant. It is opt-in for `kind_interim` (`derive_us=True`, passed by the loop), because the function's default contract is pinned by `tests/test_cell_cost.py` and is not edited to fit (R3). Break test: §5, design 1 refuted, design 2 adopted.
- **R-CL223-1.** The touch charge stands, now ON a measurement: the pooled clean kappa is a median of 0.74 with a lower 95% bound of 0.35 over 110 runs on majors, below the 0.5 at which P2 failed its break test, so R-CL216-3's own rule keeps P1. A single run's median (run 2: 0.97, lower bound 0.74) would flip it, which is why the rule reads the pooled clean bound and never one run. Majors' kappa is never transferred to minors: that transfer is the assumption the whole decision would rest on, and nothing measures it. The collector runs on demand. It is not yet a standing loop: wiring it under `daemon_manager` changes a registered loop table, and its first runs should be read first.

## 8. What the mechanism does that no check required (R3)

- `CostBasis` states its knowledge and counts the refuted bars, so a point-in-time run can no longer charge a refuted figure silently.
- The equity derivation reads the HELD instrument (a metal's ETF), never the research series.
- The kappa store records the snapshot age, the order type, the venue clock offset and the hidden-size evidence per run, so a reader can tighten the cut without re-collecting.
- **Two faults found by building, logged through the door rather than fixed outside this diff:**
  - **CL-281** (F81): the registry's liquid one-tick point is frozen at one day's price, and it is a lower bound published as the point;
  - **CL-282** (F82): non-US equities have no registered venue schedule, so creation still charges them the constant.

## 9. Pre-registered experiments (E)

1. **kappa on minors at size:** the WebSocket L2 book (no REST staleness), many days, minor pairs. The adoption rule is R-CL216 §5's, fed with the measured lower bound.
2. **Quote-sampled spreads for a stratified US subset** (`scripts/ibkr_quote_spread.py`, needs the gateway login): one-tick against Roll-15m against EDGE, which decides CL-281.
3. **Strategies whose rule READS the cost:** signals point-in-time and P&L corrected, against everything point-in-time; the difference is the decision-quality component (Orphanides' constraint, measured).

## 10. Limits, stated

1. The kappa figure is about majors at a median USD 1-2k, never minors at USD 5,000. Its biases run both ways and are listed per row.
2. 347 of 425 cached US names have no volume, so a liquid name with an identified Roll is charged as thin: an over-charge, the conservative direction.
3. The 122 non-US equities keep the constant (CL-282).
4. AIQUY now charges less than its registered figure would (11.02 against about 16.5), because its registered Roll is no longer identified. Wherever it is registered, the registry is what creation reads.

**Agreement:** the three legs agree on the mechanism of every row. On CL-222 the literature, the code and the ledger's own design all say the outcome is read at the best vintage. On CL-224 the derivation reproduces the registry where the registry is measured, and the simulation picks the upper bound over the point. On CL-223 they disagree on one magnitude, and that is the finding: the literature does not fix the sign of kappa − 1, and our measurement puts kappa's lower bound at 0.35 on majors with a bimodal spread, which keeps the touch charge as the bound it is.


## 11. CL-284 — the LIQUID_TICK case removed (built 2026-10-17, session prod-07, under ledger addendum 774)

*Ruled by Hussain 2026-10-16, addendum 765, option (a′): the one-tick case goes; a quote record where one exists, the thin rule where none does. F10's last open row. This section is the build's own record; §5 and §7 above stand as the history they are.*

### 11.1 Station 1 — re-verified on HEAD 81d65f1

| The row's claim | Re-measured on HEAD | Holds? |
|---|---|---|
| `derive_us_equity` returns LIQUID_TICK with `round_trip == floor` for a name with known ADV ≥ 1M | the pin `test_a_liquid_name_by_volume_is_charged_commission_plus_one_tick` PASSED in the before-suite on 81d65f1 (9,338 collected, 9,315 passed); gate I5 on HEAD pinned AMD.US and CHRW.US to LIQUID_TICK at 0.16 / 0.65 bps | yes, exactly |
| the registry charges AMD 9.14 and CHRW 16.11 bps of quoted spread for the same names | `build_default_registry()` resolves AMD.US at 2026-10-16 to 10.8633 bps all-in round trip at USD 5,000 and CHRW.US to 18.1747; creation's floor for the same names on the same day: 1.901 and 2.760 | yes — a 5.7x and 6.6x disagreement on the all-in, 25–50x on the spread leg |

### 11.2 R4 — routed before building

1. **Own data.** The account's quote ledger (`data/health/ibkr_quote_spreads.jsonl`, E-class; its 2026-09-30 slice is the committed fixture) holds regular-hours two-sided DELAYED samples for AMD.US (n = 17, p90 9.14 bps) and CHRW.US (n = 5, 16.11). AIQUY.US's fifteen samples are all outside the session after the delay shift; ATEYY.US's fifteen are one-sided. No other US name has a row. So "a quote record exists" is true today for exactly the two names the registry already governs.
2. **The failing thing's own docstring** said *"the registry's own rule for liquid listed names (AMD, CHRW)"* — the owner it copied had refuted that rule the same day (R-F81 §7).
3. **Provenance and scope.** R-CL224-1 (addendum 757) ratified the one-tick case on the registry's then-current rule; addendum 765 amends it in that case only. The thin and fallback cases, and the Monte Carlo that chose the 99% bound (§5), are untouched.
4. **Consumers.** `kind_interim(derive_us=True)`, called by the creation loop (`scripts/loop_background.py`) for an unregistered US route. No judged row in `data/loop_state/bg_failures.jsonl` carries any `DERIVED interim` basis: the newest judged row is dated 2026-10-14, before the opt-in landed (2026-10-16). T2 and the backtests price through the registry and never reach this function.
5. **The store.** Step 4's search is the store read; nothing else records the case.
6. **The ledger.** Addendum 765 rules it; addendum 757 is the ruling it amends; addendum 760 raised it.
7. **Literature.** Not re-graded here: R-F81 §6 carries the graded table (JPZ 2023 A, Barber et al. A, Yao & Ye A, McInish & Wood A, Harris B) and this build adds no number of its own that a source would ground — the statistic is the registry's, by ruling.

### 11.3 The gap (R3), named before building

**Missing:** any path from the account's own quote record to a creation cell's charge. **Today in its absence:** an unregistered name with known volume ≥ 1M shares is charged commission plus one tick, a Rule 612 floor published as the point, 25–50x below what the same account's quotes read on the two names where they exist.

**What the mechanism does that the check does not require.** The ruling could be satisfied by reading the registry's two v2 tuples; that would reach no unregistered name, which is the only kind this function prices. Instead `cell_cost.quote_record` reads the sampler's ledger for ANY held name, pools every run day inside the derivation's own causal window `[as_of − 365 d, as_of)` through `spread_estimate.quote_rth_window_summary` (the one-day read of 2026-09-30 is its exact special case), pools a realtime grade with the delayed one by the conservative order statistic should the entitlement ever arrive (CL-286), refuses a record under `MIN_QUOTE_SAMPLES` as ABSENT rather than charging a statistic of four points, and hands the tick floor to the registry's own schedule (`spread_floor_tick_usd`, R-F81-1) rather than taking a second `max()` here.

### 11.4 Design choices, each with its basis (R1)

| choice | basis |
|---|---|
| pool run days inside the window, one population, p90 of the pool | A PRIORI: the newest-day-only alternative hides the between-day dispersion R-F81 §10 names as unmeasured; a pooled p90 can only rise when days differ. The one-day registry read is reproduced exactly (11.5) |
| `MIN_QUOTE_SAMPLES = 5` | A PRIORI from the registry's own smallest registered sample (CHRW.US v2, n = 5). Stated limit: it is the smallest sample the estate has ever charged on, not a power calculation |
| the statistic | `cost_registry.US_EQUITY_QUOTE_STATISTIC` (p90), read, never re-decided: chosen by F81's pre-registered Monte Carlo fallback and fixed by ruling 765 |
| the tick floor | the registry's `CostSchedule.spread_floor_tick_usd`, priced at lookup by `spread_point_bps` — R-F81-1's mechanism, one owner |
| volume selects no case | ruling 765 (ii): THIN_ROLL regardless of volume. `LIQUID_ADV_SHARES` is kept because the basis still REPORTS the split |
| mixed-grade merge takes the larger p90 / median and the smaller min, counts summed | A PRIORI, conservative: the summaries carry order statistics, not samples; exact re-pooling would need the raw samples re-read, which is the next design if a realtime sample ever lands. Exercised by its test only (CL-286) |

**Alternatives considered and not taken.** (i) Read `US_EQUITY_QUOTE_SPREADS_V2` — reaches only registered names. (ii) Newest run day only — see the table. (iii) Keep the volume gate under a quote-or-thin split — the ruling removes the case; a gate that selects nothing is a false signal of selection.

### 11.5 Measured

**Calibration** (the four registered names; the quote record is the committed fixture; `tests/test_f10_cost_knowledge_and_bounds.py`, gate I5):

| name | as-of | case | spread bps | derived all-in | registry all-in |
|---|---|---|---|---|---|
| AMD.US | 2026-09-22 (v1 window; no quote known) | FLOOR_OR_CONSTANT | — | 11.02 | 1.88 (v1 one tick, since corrected) |
| AMD.US | 2026-10-16 (v2 effective) | QUOTE_P90 | 9.14 (n 17) | **10.8633** | **10.8633** |
| CHRW.US | 2026-09-22 | FLOOR_OR_CONSTANT | — | 11.02 | 2.73 (v1) |
| CHRW.US | 2026-10-16 | QUOTE_P90 | 16.11 (n 5) | **18.1747** | **18.1747** |
| ATEYY.US | 2026-09-22 | THIN_ROLL | 56.00 | 88.73 | (Roll point registered; unchanged by this build) |
| AIQUY.US | 2026-09-22 | FLOOR_OR_CONSTANT | — | 11.02 | (§10 limit 4, unchanged) |

The v2 rows reproduce the registry's ALL-IN to six decimals, which is the registry's own builder with the registry's own floor — nothing is re-typed. The v1-date readings are the point-in-time truth: on 2026-09-22 no quote existed and Roll does not identify a sub-bps bounce, so both liquid names land on the constant. ~~AMD 0.16 / CHRW 0.65 one tick~~ is struck in the gate's own table.

**Before / after on the population the old case governed** (every cached US name with known ADV ≥ 1M, as of 2026-10-14, gate I10 and the record `artifacts/f10_cost_knowledge_and_bounds_2026-10-17/result.json`, key `liquid_before_after`):

| | names | before (the floor the one-tick case charged) | after |
|---|---|---|---|
| QUOTE_P90 | 2 (AMD, CHRW — both registered, so creation never derives them) | 1.88 / 2.81 bps | 10.86 / 18.19 |
| THIN_ROLL | 4 (SHEL, TTE, XOM, WIT) | 3.22 / 3.47 / 2.56 / 130.93 | 18.90 / 20.93 / 24.42 / 130.93 |
| FLOOR_OR_CONSTANT | 44 (AAPL, MSFT, NVDA, …) | 1.70 – 20.89 (median ≈ 2.3) | 11.02 (the constant), except INFY 20.89 and NTDOY 18.45 where the floor is above it |

47 of 50 charge differently; 0 charge below their floor; no name reads LIQUID_TICK. **The honest reading of the 44:** Roll on 15-minute closes cannot see a sub-bps bounce, so a mega-cap without a quote record is charged the 11.02 constant — against JPZ's 4.3 bps effective spread for the DJIA names, an over-charge of roughly two to three times, in the conservative direction the ruling accepts for the 347 names without volume data and now extends to these. It closes with CL-286: one sampled day per name moves each to QUOTE_P90.

**Live effect: none, measured.** No judged row carries a derived basis; the loop has not judged a US cell since the opt-in landed, and under the deploy gate it restarts onto this code only once committed.

### 11.6 Break test

- **Gate** `scripts/mc_f10_cost_knowledge_and_bounds.py`: GREEN on the fixed seeds 20261016 / 7 / 11 — 10 of 10 invariants, 6 of 6 plants RED, record sha1 2da4d27f08d1; fresh seed 20261017 GREEN, 10 of 10 (criterion sha1 31e7d412bfe7 unchanged, fixed before any world). Two plants added: `quote-ignored` (the derivation never reads the record → I5's v2 half and I10 RED) and `future-quote` (a run dated on the cell's day is counted → I10's causal half RED). The four earlier plants still fire their own invariants.
- **Tests** (`tests/test_f10_cost_knowledge_and_bounds.py`, 28 → 34 collected): the retired pin is replaced by its own retirement test (a liquid name without a quote takes THIN_ROLL, or the fallback, never the tick); the quote case reproduces the registry's v2 figure from the planted record; the tick floor binds under a 0.5 bps quote at USD 10; a run dated on the cell's day is not read; four samples read no record and five do; mixed grades pool conservatively; the gate's source names both plants and the before/after key.
- **Two of this build's own first-run expectations were wrong, on record:** the realtime-grade plant counted the 13:31 UTC pre-open run, because a realtime stamp is not shifted (09:31 ET is inside the session) — the reader was right and the plant now keeps only the regular-hours windows; and the pooled p90 compared 9.14 × 3 against a statistic the reader rounds AFTER folding (9.1366 × 3 = 27.41). Neither check was moved; both expectations were corrected to what the reader does.

### 11.7 Pre-adoption checklist

| check | finding |
|---|---|
| reused holdout | none: no strategy is judged |
| hindsight labels | the window is half-open at the cell's day, tested with a run dated on it |
| small N per cell | the minimum is the registry's own n = 5, a stated limit; the only live records are n = 17 and n = 5 |
| uncounted trials | none: no statistic was selected here (fixed by ruling); one design each for pooling and the minimum, both stated a priori |
| cost differences | more conservative than before on 47 of 50 names; the registry stays senior wherever a name is registered |
| a settled ruling it re-opens | R-CL224-1's liquid case — by the ruling that amends it (765), not by this build |
| an existing module it duplicates | none: the reader is `spread_estimate.quote_rth_summary`'s own fold, shared; the fee leg and the floor are the registry's builder; Roll is unchanged |

### 11.8 Rulings and leftovers

RULINGS: none asked; none self-resolved. The ruling was given (765) and is executed as written.

**LEFTOVERS:**
- a liquid name with no quote record is charged the 11.02 constant, two to three times the literature's effective spread for mega-caps — `LIMIT - measured in 11.5; the conservative direction the ruling accepts; closes with CL-286 (Hussain's), one sampled day per name`;
- the mixed-grade merge is conservative, not exact — `LIMIT - stated in 11.4; exact re-pooling is the next design when a realtime sample exists`;
- the sampler's own `counted` statistic keys on grade, not session — `CL-287` (logged 2026-10-16, F84);
- the creation loop has not judged a US cell on the derivation yet — `LIMIT - the deploy gate restarts it onto committed code; no fault`.

### 11.9 Pre-registered (E)

When CL-286 lands and the sampler counts a stratified US subset: for each of the 44 names above, the pooled p90 against the 11.02 constant, and the share of names where the quote reads BELOW the constant (predicted: nearly all; JPZ's 4.3 bps). A prediction that fails is a finding about the delayed feed, not a reason to move the statistic.

**Agreement (§11):** the three legs agree. The code now reads the record the registry read; the ledger's ruling is executed in its own words; the literature predicts the over-charge the measurement shows on the 44 names, and that over-charge is in the direction every leg calls safe.

*Dated note, 2026-10-17, same session, under §11.8:* one more leftover, found by reading the gate's own output while re-running it and logged through the door after R4 (its 2026-10-16 record already carried the reading, so it is not a store regression): the gate's I9 clean kappa subset is n = 4 with no bound, against this note's §4 / §7 n = 110 with a lower bound of 0.35 — two owners of one "clean" definition, and an invariant that passes vacuously on an empty bound — `CL-306` (F10, K05, OPEN; the next F10 window's work, not this build's: it is a check change outside CL-284's diff). The ratchet literal is unchanged in value (53: −1 CL-284, +1 CL-306), measured on HEAD-plus-mine.


## 12. CL-306 — the clean kappa subset has one owner, and I9 cannot pass on no bound (built 2026-10-17, session prod-07, under ledger addendum 778)

*A CHECK repair, its own act (R3): nothing in CL-284's build is touched. Taken on amos-assistant's instruction under addendum 773 (a row logged into a handed cluster belongs to that session).*

### 12.1 Station 1 — re-verified on HEAD f3b3137

The gate's `kappa_live` filtered the live store with `abs(float(r.get("first_fill_vs_touch_bps") or 9)) < 0.05 and float(r.get("snapshot_age_s") or 99) < 2.0` and read n = 4, `kappa_lower95` None; `inv_kappa_decision` then returned OK because `lo is not None and lo >= 0.5` is False on None. The 2026-10-16 and 2026-10-17 records both carry `clean.runs = 4`. Holds, exactly.

### 12.2 R4 — routed, and the contradiction resolved at step 1

1. **Own data.** The live store has 6,581 rows, 948 informative. Of the informative rows, 155 have `first_fill_vs_touch_bps` EXACTLY 0.0 — the first fill at the snapshot touch, the cleanest run there is. In Python `0.0 or 9` is 9: the gate's filter read every one of them as 9 bps off the touch and dropped them. With the field read as a number (None only when absent), the SAME rule — |distance| < 0.05 bps, snapshot age < 2 s — gives:

| subset | n | median | lower 95% | upper 95% |
|---|---|---|---|---|
| both runs, 0.05 bps, < 2 s (the rule) | **110** | **0.7396** | **0.3455** | 0.9170 |
| run 1 (2026-10-15) alone | **63** | **0.3189** | 0.0000 | 0.8461 |
| run 2 (2026-10-16) alone | 47 | 1.0000 | 0.7383 | 1.0075 |
| the gate's buggy read | 4 | 0.2030 | none | none |

Those are the note's §4 figures (n 110 / 0.74 / 0.35; run 1 n 63 / 0.32) to the digit. **The two owners never disagreed on the definition; the gate's restatement of it was wrong.** R4 clause (a) is answered at step 1 and the finding is the restatement.
2. **The docstring.** `kappa_estimate.summarise`'s basis says *"read the clean subset, never the pooled figure"* and defined no clean subset — the definition lived only in the note's prose and the gate's code, which is how a restatement could drift.
3–6. The provenance of 0.05 bps / 2 s is the note's §4 (the fold's own a-priori rule); the consumer is R-CL223-1 (ratified, addendum 758) through gate I9; the records carry the buggy reading; the ledger records the right figure.
7. No literature leg: a falsiness bug is not a research question.

### 12.3 The gap (R3) and what the mechanism does beyond the check

**Missing:** one owner for "clean". **Built:** `kappa_estimate.CLEAN_TOUCH_TOL_BPS = 0.05`, `CLEAN_MAX_AGE_S = 2.0`, `_num()` (a recorded number or None, never `or default`) and `clean_subset(rows)`; the gate reads it and restates nothing. Beyond the check: any future reader (the collector's summary, a health question, the CL-216 gate's `--kappa-floor` input) reads the same subset; a row with either field ABSENT is refused as unknowable rather than defaulted either way; the tolerance is a named parameter so a sensitivity read is one call.

**I9 no longer passes on nothing.** With no bound (n under `MIN_INFORMATIVE`) it FAILS and says UNMEASURED: the touch charge then stands by R-CL216-3's default, not on a measurement — which is a true statement the old OK concealed. With a bound it holds only when n ≥ 20 and the bound is below 0.5.

### 12.4 Measured — the tolerance is not innocuous, the decision is

| tolerance (bps), age < 2 s | n | median | lower 95% | P2 (≥ 0.5)? |
|---|---|---|---|---|
| 0.00 (exact touch) | 106 | 0.768 | 0.346 | no |
| 0.05 (the rule) | 110 | 0.740 | 0.346 | no |
| 0.25 | 138 | 0.414 | 0.206 | no |
| 0.50 | 172 | 0.182 | 0.000 | no |
| 1.00 | 232 | 0.073 | 0.000 | no |

Every row is read through the new owner (`clean_subset(rows, touch_tol_bps=...)`). Off-touch rows pile at 0 — hidden size and fade — so a wider tolerance pulls the median down, and the bimodality the estimator's docstring names is visible in the IQR of the rule's subset (0.0 to 1.01; 79% marketable-limit, censored DOWN). **The decision R-CL223-1 keys on is the same at every tolerance:** the lower bound never reaches 0.5. The bound is seed-stable (0.346 on seeds 20261016 / 7 / 11; 0.352 on 20261017). No ruling re-opens; the ruling's figures are reproduced, not changed.

### 12.5 Break test

- **Gate:** GREEN on the fixed seeds 20261016 / 7 / 11 — 10 of 10 invariants, 7 of 7 plants RED (record sha1 ef520d57691d); fresh seed 20261017 GREEN, 10 of 10 (criterion sha1 31e7d412bfe7 unchanged). New plant `clean-emptied` replants the bug verbatim (the `or 9` filter in place of `clean_subset`) and goes RED on I9; the six earlier plants fire their own invariants.
- **Tests** (`tests/test_f10_cost_knowledge_and_bounds.py`, 32 → 35): the owner keeps an exact-touch 0.0 and a −0.0, drops None on either field, refuses 0.05 and 2.0 themselves, and the buggy filter loses rows on the same planted set; `inv_kappa_decision` FAILS with UNMEASURED on no bound, holds on n 110 / 0.35, and fails on a bound of 0.6 (P2); the gate's source reads `ke.clean_subset` and the `or 9` form survives in code only inside the plant.
- **Two of this act's own first runs were wrong, on record.** (i) The source-scan test matched the docstring's prose and the R24 line and was tightened to the bug's code form. (ii) The first gate re-run (record `artifacts/f10_cost_knowledge_and_bounds_2026-10-17_cl306/result.json`, RED, kept) read `clean-emptied` as MISSED: `run()` took the live kappa reading OUTSIDE the `with planted()` block, after the plant was restored, and from a cache shared across plant runs — so no plant on the live read could ever have fired, which means the `kappa-vs-mid` plant was only ever seen by I8's planted books, never by I9. The live read now happens inside the planted block and is re-read under every plant; the corrected run is record `_cl306b`. No check moved.

### 12.6 Checklist and leftovers

No holdout reused; no label is hindsight; small N: the rule's n = 110 clears `MIN_INFORMATIVE` with room, run 1 alone (63) too; no trials uncounted (one definition, the note's own, five tolerances read and all shown); no cost changes; no settled ruling re-opens (R-CL223-1 reproduced); nothing duplicated (one owner replaces a restatement). The gate's 2026-10-17 record of the CL-284 build keeps its buggy I9 reading as history; the re-run is its own dated record.

**LEFTOVERS:** the 2026-10-16 and 2026-10-17 records' `kappa_live.clean` blocks carry the buggy n = 4 — `LIMIT - records are append-only; the re-run's record is the corrected reading and the addendum says which is which`; the collector's own summaries ledger still reports no clean block — `LIMIT - one owner exists now; wiring the summary is the collector's next run, outside this check repair`.

RULINGS: none asked; none self-resolved.

**Agreement (§12):** the note, the ruling and the gate now read one subset, and the figure each cites is the one the live store returns.


## 13. CL-311 — the kappa collector is a standing loop, and the bound is dated (built 2026-10-17, session prod-07, under ledger addendum 784)

*Raised by amos-assistant's static reach (nothing standing reached `kappa_estimate.py`; the collector was in no loop table). Logged through the door into F10 (K01) and taken under addendum 773.*

### 13.1 Routed (R4), and where the route stopped

Step 3 (provenance and scope) answers the first half at once: the record never claimed a running collector. §7 above: *"The collector runs on demand. It is not yet a standing loop: wiring it under `daemon_manager` changes a registered loop table, and its first runs should be read first."* L67's leftovers tag says the same. So "built and running" was never the claim; on-demand and dated was. What the route does NOT explain away: (i) the LIMIT's own closing condition — first runs read first — was met by CL-306 (§12 read both runs, reconciled the clean rule and reproduced the bound) and nothing acted on it; (ii) a measurement nothing refreshes decays silently, the undated-scalar shape the cost section pins, and I9 re-read the same two run days as current with no notion of their age — R4 clause (c): a recorded date bounds no error. Clause (b) too: no monitor was silent about it, because no monitor existed; a loop absent from `LOOPS` is watched by nothing (CL-123, addendum 626).

### 13.2 The gap (R3) and the build

**Missing:** a lifecycle for the measurement R-CL223-1's decision stands on, and a date on the figure. **Built:**
- `scripts/measure_kraken_kappa.py --continuous --interval-seconds N` — the manager's own pattern (`capture_venue_telemetry`): the run day is read from the clock once per cycle at the I/O boundary, never inside the estimator; a failed cycle is logged and the loop sleeps to the next (no retry storm); `--max-cycles` for tests; a one-off still requires `--on` and reads no clock.
- `scripts/daemon_manager.py` `LOOPS["kappa_collector"]`: one 30-minute collection on BTC-USD, ETH-USD and SOL-USD a day, log under `data/health/`; the script added to the ghost pattern so a stale copy is cleared by the next ensure. Registration IS the alarm: `loop_alerts` `daemon_liveness` iterates `LOOPS`, `daemons_down` raises P0 on a dead member, `HC.daemon_code` asks whether it is on current code.
- `kappa_estimate.newest_run_on(rows)`: the date any pooled figure is AS OF; the F10 gate's I9 now says it (*"AS OF run day 2026-10-16"* on the first run of this act, *"2026-10-17"* on the fresh-seed run minutes later — see 13.4).

**Cadence, a priori (R1):** one 30-minute run a day. The public counter allows about one call a second, so a 30-minute run is the collector's own stated load; the two first runs yielded 63 and 47 clean runs in 35 and 25 minutes, so a day's collection clears `MIN_INFORMATIVE` (20) on its own and the pooled bound gains about 50 clean runs a day; 86,400 s is the consumer's cadence, because `run_on` is the finest unit the store carries and both readers (the gate's I9, R-CL216-3's `--kappa-floor`) read the pooled bound, not a day. The wall-clock hour drifts with the manager's launch time and is recorded per row (`collector_started`), so an hour-of-day read is one query away — a stated limit, not a design.

**Beyond the check:** any reader of the store can now date its figure; the summaries ledger gains one line per day; the deploy gate holds the loop's restart while its closure is uncommitted and starts it onto committed code by itself.

### 13.3 Alternatives considered

| alternative | why not |
|---|---|
| leave it on demand and date the figure on R-CL223-1's record | honest, but the figure then decays by design; the LIMIT's own condition for a loop was met |
| hourly, like `fill_capture` | twenty-four 30-minute runs a day is the public counter at ~1 call/s all day for one figure read daily; no consumer reads hourly |
| weekly, like `cost_sensitivity` | a week between runs leaves I9 on a seven-day-old bound and makes the first failed cycle a fortnight's hole; a day keeps each run's clean n above the bound's minimum |
| register under `scripts/loop_alerts.py` only (watch, not run) | the alarm without the act: CL-123's shape |

### 13.4 Measured — and an estate act recorded as it happened

- Tests: `tests/test_f10_cost_knowledge_and_bounds.py` 35 → 38 (the loop is registered with the standing flag, the daily interval, the three pairs, a `data/` log, and its script in the ghost pattern; under `--continuous` the run day is read once per cycle at the boundary and a failed cycle is logged; a one-off without `--on` is refused; `newest_run_on` dates a pooled figure and I9 says it). `tests/test_daemon_manager.py`'s ghost-pattern test covers the new member; the nine files that read `LOOPS` re-run: 171 passed.
- Gate: GREEN on the fixed seeds 20261016 / 7 / 11 — 10 of 10 invariants, 7 of 7 plants RED (record sha1 1e01ae2e9cc0, I9 AS OF 2026-10-16); fresh seed 20261017 GREEN, 10 of 10 (I9 n 111 AS OF 2026-10-17, the first managed cycle already in the store).
- **The scheduled ensure started the loop before this act was committed.** `daemon_manager status` during the build read `kappa_collector RUNNING pid 9212 on 3fd554b5 — STALE COMMIT`, and the store gained 310 rows dated 2026-10-17 (`collector_started` 1792248951) before the fresh-seed gate run, whose I9 read n 111 AS OF 2026-10-17 against the recorded run's n 110 AS OF 2026-10-16. That is the deploy gate's own rule (*"a loop that is NOT running is always started; onto uncommitted code its patch is kept under the daemon data folder"*), not a hand restart: nothing was started from a tool shell. It is recorded here because the record (`_cl311`) and the fresh run differ by exactly that cycle, and because it is the first evidence the loop runs under the manager at all.

### 13.5 Checklist and leftovers

No holdout; no hindsight (the loop reads the clock only at its boundary); small N: each day's run clears the bound's minimum alone (a priori from the two first runs — a stated expectation, confirmed by the first managed cycle's 310 rows); no uncounted trials (one cadence chosen a priori, three alternatives stated); no cost change; no ruling re-opened — R-CL223-1's RULE (read the pooled clean bound) stands, its FIGURE now moves with the store and is dated; nothing duplicated (the loop pattern is the manager's own).

**LEFTOVERS:**
- the collection hour drifts with the manager's launch time — `LIMIT - recorded per row; an hour-of-day read is one query away`;
- the collector's summaries ledger still reports no clean block of its own — `LIMIT - carried from §12; one owner exists (clean_subset), the summary's wiring is the collector's next change`;
- the door's `CL-311` line in `adaptive_apex/health/benchmark.py` `FAULT_CLASS` and the "311" in `tools/fold_clusters.py` are held by prod-f7's F35 claim at the time of writing — `LIMIT - they follow in their own commit the moment the units are free, as CL-306's did`.

RULINGS: none asked; none self-resolved (the cadence is an engineering default, stated; R-CL223-1 is unchanged).

**Agreement (§13):** the record said on-demand, the code now says standing, and the ledger says why the change was due: the LIMIT's own condition had been met.
