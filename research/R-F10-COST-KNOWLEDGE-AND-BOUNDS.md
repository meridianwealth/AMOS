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
