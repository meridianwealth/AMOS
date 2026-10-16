# R-F81-us-equity-spread-point — a floor is not a point, and a tick is not a bps figure

*F81 `US-EQUITY-SPREAD-POINT`, row CL-281. Session adaptive-apex-oneclick-prod-07, 2026-10-16. Gate `scripts/mc_f81_us_equity_spread_point.py` (record `artifacts/f81_us_equity_spread_point_2026-10-16/result.json`). Tests `tests/test_f81_us_equity_spread_point.py`. Register row L69 `CR-US-EQUITY-SPREAD-POINT`.*

## 1. Station 1 — the row re-verified on HEAD 3bfe6dc

| The row's claim | Re-measured 2026-10-16 | Holds? |
|---|---|---|
| the liquid US spread is one tick at ONE day's price, fixed in bps (AMD 0.16 = 0.01 / 615.52; CHRW 0.65 = 0.01 / 152.84) | `US_EQUITY_TIERED_SPREADS` reads exactly that; at the 2026-10-15 closes one tick is 0.178 bps for AMD (562.23) and 0.695 for CHRW (143.82): the registered figures are 11% and 7% stale after 23 days | yes, exactly |
| one tick understates the effective spread of names above ~USD 100 | the account's OWN quote record (`data/health/ibkr_quote_spreads.jsonl`, 2026-09-30, the gateway logged in) holds 17 two-sided AMD quotes inside regular hours reading 3.65 to 9.61 bps and 5 CHRW quotes reading 11.43 to 16.11: 20 to 55 times one tick | yes, and MEASURED on this account rather than only in the literature |
| the point is a lower bound published as the point | `cost_registry.py`'s own comment: *"the POINT is the one-tick spread USD 0.01 / price (a priori, UNRULED)"*; the T2 dial for S-BG-0238 / 0239 read a round-trip rate of 0.608 bps on it this morning | yes |

**Absences, with the search on record.** (i) The forecast note said the closer "needs the operator's gateway login". The login HAPPENED on 2026-09-30 (CHFZAR came back 60 of 60 REALTIME in the same session) and every US sample still came back DELAYED (field 6509 `D`), so the sampler counted 0 of 35 US quotes: the closer needs an ENTITLEMENT the account does not carry, logged as CL-286. (ii) No bid/ask source other than the IBKR gateway exists in the tree: `tools/capability_inventory.py --check quote` and a Glob of `adaptive_apex/`, `scripts/` and `data/` by newest mtime find the sampler, its one ledger, and the bar-based estimators only. (iii) The 15-minute cache carries closes only (`date,value`), so no intraday OHLC estimator (EDGE) can be run on it; Roll on 15-minute closes was already found UNIDENTIFIED for AMD by F10 (reads reversal, 21 bps).

## 2. Route (R4) — before declaring anything broken

1. **Our own cached data first.** The quote ledger answers the row's magnitude directly (§1). That step settled the claim; everything after it is scope.
2. **The failing thing's own docstring.** The registry block says "a priori, UNRULED" of the point, and `derive_us_equity` (F10, ratified today) calls one tick *"the bound the constant never had"* — a FLOOR, in its own words.
3. **Provenance and its scope.** One tick is Rule 612's minimum quoting increment: a floor on the QUOTED spread. Its scope is "no narrower quote exists"; it says nothing about how wide the quote is. Clause (c) applies: "a priori, UNRULED" explains why no measurement existed and bounds no error.
4. **Who consumes the value.** `price()` charges half of it per side to every resolve: the T2 dial (`testing/cost_dial.py`), creation's scratch registry (`research/cell_cost.py`), the coverage blocks (`prospecting/cost_coverage.py`), the drift check (`execution/venue_fee_measure.py`, which reads the raw field), the breadth replay adapter.
5. **The store that records what happened.** The quote ledger (step 1) and `data/tester/t2_status.json` (the dial at 0.608 on v1).
6. **The ledger.** Addendum 325 registered the four schedules with one tick "UNRULED"; addendum 753 logged this row from the F10 gate's own first run (one tick at today's price above the frozen figure); addendum 757 ratified R-CL224-1, whose LIQUID_TICK case copies the same rule — the contradiction CL-284 now names.
7. **External research** — §3, after the claim was already settled by step 1.

**Clause (a):** the registry's comment, F10's derivation and the account's own quotes are three owners of "what a liquid US name's spread is", and the first two agree with each other against the third. That is the finding.

## 3. Differential — two candidate gaps, and what separates them

| Candidate gap | What would be true | Evidence | Verdict |
|---|---|---|---|
| G-A: the figure is right in kind (a tick-constrained name's spread IS one tick) and only STALE in price | the quoted spread would be about one tick, moving with price | 17 AMD quotes at 20 to 55 ticks; CHRW at 16 to 24 ticks; Yao & Ye: the tick binds for large stocks priced UNDER about USD 100, and these are at 562 and 144 | refuted for these two names; it remains true in kind for a low-priced liquid name, which is why the FLOOR is kept as a live field |
| G-B: the figure is wrong in kind (a floor published as the point) AND frozen | the quoted spread is many ticks and the registered bps figure does not move with price | both measured in §1 | holds; both halves are built |
| G-C (considered, not a gap of this row): the quoted spread is the wrong target because retail marketable orders pay less than it | E/Q below 1 at this broker | Barber et al.: IBKR Pro E/Q 0.624 | true, and it is the CONSERVATIVE side of charging the quoted spread, which ruling R2 (G22) already settled; not re-opened |

## 4. Gap (R3)

**Missing:** a spread point for a liquid US name that (i) is an estimate of the quoted spread rather than the narrowest quote the rule allows, and (ii) carries the tick as the dollar quantity it is, priced at the lookup, so the floor cannot go stale. **Today in its absence:** AMD resolves 0.08 bps a side at any price and any date; the T2 dial reads 0.608 bps round trip; creation's derivation reproduces the same figure for every liquid unregistered name. The under-statement on the spread leg is 20 to 55x on the account's own quotes.

## 5. Classification (drill step 6) and pre-mortem (step 7)

**Classification.** Not money, not a venue order, not the universe or compliance, not a §51 / §46.3 amendment, not an append-only rewrite, not an external send. It IS a new number in a decision path (the T2 dial, every edge gate that reads the registry). It is therefore built as a measurement CORRECTION under `R-COST-CORRECTIONS` (delegated, addendum 665) and a PROVISIONAL ruling (R-F81-2 below), IN FORCE, AWAITING PRESENTATION under addendum 718's route — the footing ISUS v3 and the fx v2 corrections were registered on. A rule against it reverts in one act: two rows out of `US_EQUITY_QUOTE_SPREADS_V2` and the two `VERSION_STEPS`.

**Pre-mortem — assume this failed in a month.** (1) *The one-day figure went stale in a volatility regime and nothing noticed:* the DRIFT check compares a REALTIME quote median to the registered point, and this account produces none for US names — so the watcher is blind exactly here until CL-286 is acted on. Stated on the row. (2) *A later low-priced liquid registration quoted a figure below one tick at a lower price:* the floor binds and raises the charge, the conservative direction, and the drift check would read it as DRIFT against a quote that cannot be below one tick — harmless, stated. (3) *November 2026 brought the half-penny tick:* it reaches only names whose time-weighted quoted spread is at or under USD 0.015, and these two measure 0.17 to 0.60; the field is per schedule, so a future act sets 0.005 by name. (4) *T2's verdict for the two AMD strategies moved for the wrong reason:* the flat USD 0.35-minimum leg is 199.9 bps of the 200.5 round trip at the USD 25 pilot notional, so the dial's rate moving 0.608 to 9.588 changes the at-notional total by under 5%; measured §6, no state moved.

## 6. Research — graded (every quote read from source unless marked)

| Grade | Source | Quoted | Bears on |
|---|---|---|---|
| A | SEC, 17 CFR 242.612(b)(2) (LII text, amended 89 FR 81774) | *"$0.01, if the Time Weighted Average Quoted Spread for the NMS stock during the Evaluation Period was greater than, $0.015"*; *"$0.005, if ... equal to or less than $0.015"* | one tick is the narrowest QUOTE, a floor; the tick is per-instrument and dated, so the floor is a schedule field, never a global |
| A | SEC press release 2025-130 (2025-10-31) | relief for *"Rules 600(b)(89)(i)(F) and 612 of Regulation NMS implementing the amended minimum pricing increment"* *"Until the first business day of November 2026"* | today the tick is USD 0.01 for every NMS stock at or above USD 1.00; the half-penny tier is three weeks away and does not reach these two names |
| A | Jahan-Parvar & Zikes, FEDS 2019-051 (pypdf read; *RFS* 2023) | *"The largest stocks (DJIA 30) trade with an effective spread of 4.3 basis points on average"*; S&P 500 constituents *"6.1 basis points"*; *"the measures based on daily data are highly upward biased and imprecise"* | names of AMD's class pay single-digit bps, 25x one tick at USD 560; low-frequency bar estimators over-read them, which is why F10 refused Roll for liquid names and why quotes are the only honest source |
| A | Barber, Huang, Jorion, Odean & Schwarz, SEC comment letter S7-29-22 (2023-02-07; pypdf read; the study is *"The Actual Retail Price of Equity Trades"*) | *"E/Q, the ratio of the effective spread to the quoted spread ... varies from 0.056 to 0.624 across the brokers at which we traded"*; Table 1: *"IBKR Pro 83% 76.4% 18.8% 0.624"* | **AGAINST charging the quoted spread as the cost:** at this broker a retail marketable order pays 62.4% of it. Kept as the conservative side of ruling R2; used as the MAIN world's E/Q in the simulation |
| A | Hagströmer 2021, *JFE* 142(1) (abstract, IDEAS) | the midpoint-based effective spread *"overstates the true effective bid-ask spread"*, *"in markets with discrete prices and elastic liquidity demand"*; bias about 13-18% for S&P 500 stocks, *"up to 97% for low-priced stocks"* | **AGAINST, same direction:** even the effective spread over-reads the true cost where the tick binds; the one place one tick might over-charge is a low-priced name, and there the floor is what Rule 612 makes it |
| A | McInish & Wood 1992, *J. Finance* 47(2) (abstract) | *"minute-by-minute spreads versus time of day has a crude reverse J-shaped pattern"*; spreads *"are higher at the beginning and end of the day relative to the interior period"* | a mid-morning sample reads nearer the day's LOW; the simulation's day shape, and why the pre-registered criterion asked for an upper statistic |
| A | Chan, Christie & Schultz 1995 (via the McInish & Wood search; CITED AND NOT QUOTED) | NASDAQ spreads narrow near the close | shapes only the simulation's close-multiplier range (0.7 to 1.3), which runs both findings |
| A | Wyart, Bouchaud, Kockelkoren, Potters & Vettorazzo 2008, *Quantitative Finance* 8(1) (arXiv abstract) | *"a strong, and hitherto unnoticed, empirical correlation between the spread and the volatility per trade"* *"with R^2s exceeding 0.9"* | the spread of a non-tick-constrained name is set by volatility per trade, not by the tick: a tick-based point has no mechanism behind it above the constrained range |
| A | Harris 1994, *RFS* 7; Angel 1997, *J. Finance* 52 (abstracts via search; CITED AND NOT QUOTED) | the relative tick (tick / price) is the economic quantity; the tick is a floor on the spread | the floor is tick / PRICE, so a fixed bps figure is the wrong unit |
| A | Yao & Ye 2018, *RFS* (F10's read of the 2013 draft; graded B there for its Credit Suisse figure) | *"tick-size constraints are more likely to be binding for large stocks"* priced under about USD 100 | G-A refuted for USD 144 and 562 |
| A | Chen & Velikov 2023, *JFQA* (F10's read) | *"Spreads are a lower bound trading cost"* | a floor published as the point is the permissive direction |
| B | IBKR documentation (paper-trading delayed-data page, API delayed-data pages; the venue documents its own product; the pricing page returned HTTP 403 and its fee is CITED AND NOT QUOTED) | *"US Stock \| 15 minutes"* for unsubscribed market data; free realtime streaming from Cboe One and IEX, non-consolidated; the consolidated NBBO is a paid subscription | the reader's 15-minute shift; CL-286's options |
| E | the realtime sampler on a stratified US subset (F10 §9 item 2) | — | the closer, pre-registered again in §11, now with its true precondition |

No C is leaned on. The IBKR fee figure, Chan et al., Harris and Angel shape nothing beyond the direction stated.

## 7. Reconciliation — code, vault, research

- **Code** charged one tick at one day's price because on 2026-09-22 Roll on 15-minute closes read return reversal for AMD (21 bps against a visibly sub-bps quote) and no quote source existed; the session chose the only figure it could defend as a bound and said "UNRULED". That was the right act on that day and the wrong figure to leave.
- **Vault / ledger** ruled the registration (addendum 325, "build the per-share rule first, then a sized sample trade measures it") and later ratified R-CL224-1 (addendum 757) on the same one-tick rule for unregistered liquid names. The ledger never ruled the POINT; it is still "UNRULED" in the code's own words. Nothing in the vault says one tick is the spread.
- **Research** says the tick is a floor whose economic size is tick / price (Harris, Angel, Rule 612), that names of this price class quote single-digit bps (JPZ), that a retail order at this broker pays 0.624 of the quote (Barber et al.) and that an interior-of-day sample under-reads the day (McInish & Wood).
- **Why they disagreed:** an unbuilt intent (the sample trade and the quote sampler were to replace the a priori point) met a stale document (the forecast's "needs the login", when the login had happened and returned delayed data) and an assumption the literature overturns (that a liquid name's spread is near one tick at any price).

## 8. Measured — our own stores

- **The quote record** (`data/health/ibkr_quote_spreads.jsonl`, 2026-09-30; committed copy `tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl`), read by `spread_estimate.quote_rth_summary` (stamps are UTC; a delayed sample is the NBBO 15 minutes earlier; regular hours 09:30-16:00 America/New_York; two-sided only; nearest-rank percentiles):

| Symbol | RTH delayed n | windows (ET) | min | median | p75 | p90 | max | band p90-min | excluded |
|---|---|---|---|---|---|---|---|---|---|
| AMD.US | 17 | 10:26, 11:06, 11:14 | 3.65 | 7.31 | 8.95 | 9.14 | 9.61 | 5.49 | 15 pre-open |
| CHRW.US | 5 | 10:26 | 11.43 | 16.11 | 16.11 | 16.11 | 16.11 | 4.68 | 15 pre-open (the locked 404.16) |
| AIQUY.US | 0 | — | — | — | — | — | — | — | 15 pre-open (5.17 to 7.76 there) |
| ATEYY.US | 0 | — | — | — | — | — | — | — | 15 one-sided (bid only) |

- **The live effect, measured before and after on this tree:** AMD's T2 dial (S-BG-0238 and S-BG-0239, both HOLDING_AT_T1) 0.608 → 9.588 bps round-trip rate (`USEQ_AMD_IBKR_TIERED_INTERIM_UNMEASURED@2`); at the USD 25 pilot notional the at-notional total moves 200.48 → about 209.5 bps because the USD 0.35 minimum dominates. CHRW is in no T2 row. Point-in-time lookups before 2026-10-16: 142 compared, 0 differ (gate I7).
- **The tick today:** AMD 0.178 bps, CHRW 0.695 (2026-10-15 closes) against the frozen 0.16 and 0.65.
- **F10's derivation is untouched and still reads LIQUID_TICK for AMD and CHRW** (`tests/test_f10_cost_knowledge_and_bounds.py` passes) — the contradiction logged as CL-284.

## 9. Simulated — the Monte Carlo, criterion fixed first (sha1 `219cd4eb21ab`)

**Worlds** (gate docstring): price 600 / 150 / 50 / 20; interior median quoted spread 3 / 7 / 15 bps; reverse-J day (open 2.5x decaying over 30 min; close 0.7 / 1.0 / 1.3); AR(1) log-spread noise, stationary sd 0.35 (AMD's within-window log sd is 0.30, rounded up a priori), one-minute autocorrelation 0.8; between-day level sd 0 / 0.3; one window of n = 5 / 17 / 60 starting uniformly 10:00-15:00 ET; the trade on an independent day, intraday or in the last five minutes; E/Q 0.624 (MAIN) and 1.0 (STRESS); seeds 20261016, 7, 11, twelve reps each; 432 worlds. Candidates: one tick; the sample's median, p75, p90, max, each floored at one tick.

**Criterion** (verbatim in the gate's `CRITERION`): admissible iff (a) worst MAIN permissive share ≤ 0.25, (b) worst STRESS permissive share ≤ 0.50, (c) worst MAIN median charge/truth ≤ 3.0; among admissible, smallest pooled median |ln(charge/truth)|; if none, the smallest worst-world permissive share, breach stated.

| Candidate | worst perm MAIN | worst perm STRESS | worst median ratio | median abs log err | admissible |
|---|---|---|---|---|---|
| one tick | 1.000 | 1.000 | 4.13 | 1.41 | no |
| median | 0.472 | 0.861 | 4.13 | 0.56 | no |
| p75 | 0.444 | 0.750 | 4.45 | 0.66 | no |
| **p90** | **0.333** | **0.639** | 4.45 | 0.76 | no — adopted by the fallback |
| max | 0.333 | 0.639 | 4.70 | 0.84 | no |

**The criterion defeated itself, and that is recorded rather than moved.** Clause (a) needs an upper statistic (the trade day's level and close can both exceed the sample's interior); clause (c) forbids one once E/Q 0.624 and a narrowing close (0.7) compress the truth to 0.44 of the level — the floor alone breaches (c) at USD 20 (tick 5 bps over a 3 bps spread), and p90 breaches it at every price. The two clauses cannot both hold under these worlds. The pre-registered fallback applies: p90 and max tie on the worst permissive share (0.333 / 0.639); p90 is listed first and has the smaller error, so p90. **For CHRW (n=5) p90 is the sample maximum.** The remaining permissive share is the one-day gap: the worst worlds are day_sd 0.3 with a 1.3x close, which one day of sampling cannot see.

**One of the gate's own clauses was false on the first run and is corrected on the record:** I6 first required one tick to be inadmissible "in every world above USD 20"; it IS admissible for a USD 50 name quoting 3 bps (nearly tick-constrained). The clause now reads "at or above USD 150", the registered names' price class, where one tick is admissible in 0 of 216 worlds.

**Gate GREEN:** 8 of 8 invariants; 4 of 4 plants RED, each on its own invariant (floor-frozen → I1; reader-counts-preopen → I5; stat-swapped → I5, I6; known-by-ignored → I4); fresh seed 20261016 GREEN with the same choice; two healthy runs give the identical digest `a79130a19d8b`. Record digest `05abe49a7a51`.

## 10. Pre-adoption checklist

| check | finding |
|---|---|
| reused holdout | none: nothing is fitted; the sample day and the trade day are independent draws in the simulation and the real sample is one day |
| hindsight labels | the quote record predates this fold by 16 days and was read by a rule (session, grade, two-sided) fixed in the reader before its figures were seen; the worlds' parameters come from the literature, not from the sample, except the noise sd (0.30 from AMD, rounded up a priori) |
| small N per cell | **decisive and stated:** CHRW n=5 in one window, so p90 is its maximum; AMD n=17 in three windows over 48 minutes of one day. The band is one day's p90-min, never a between-day sd. The grade stays INTERIM, UNMEASURED by realtime |
| uncounted trials | one criterion, five candidates, all recorded; one invariant clause corrected on the record; no world was added or removed after the first run |
| cost differences | the correction RAISES every consumer's spread leg for these names; creation's LIQUID_TICK still charges the floor (CL-284), so creation and the registry now disagree — stated, not hidden |
| a settled ruling it re-opens | **R2 / G22 (half the quoted spread per side): not re-opened** — the point is the quoted spread, exactly what R2 halves. **R-CL224-1 (ratified today): not changed here, and the contradiction is logged as CL-284 with its ruling cell YES** rather than edited around |
| an existing module it duplicates | none: the fee leg is the v1 builder with keyword arguments; the floor is one field read in `price()`; the reader is a new function in the estimator module the registry already derives from; the sampler is untouched (R3 — its counting rule is CL-287's own fault) |

## 11. Rulings

**Self-resolved, PROVISIONAL, break-tested, sent to amos-assistant (IN FORCE, AWAITING PRESENTATION):**

- **R-F81-1.** A schedule may carry the venue's minimum pricing increment in USD (`spread_floor_tick_usd`); where it does, the spread POINT at lookup is max(registered point, one tick at the lookup price), the BAND is untouched, and a lookup without a price is refused. Default 0.0 is inert on every existing row. *Alternative rejected:* keep writing the tick as a bps figure and re-register on each price move — a dated act per price move is not a mechanism. Break test: gate I1, I2, I3; plant floor-frozen RED.
- **R-F81-2.** AMD.US and CHRW.US version 1 → 2 is a measurement CORRECTION (R-COST-CORRECTIONS): the point is the p90 of the account's own delayed regular-hours quotes of 2026-09-30 (the statistic the pre-registered fallback selected), the band is that sample's p90-min, the one-tick floor is live, v1 is closed on 2026-10-16 and retained, and a lookup that knows the correction reads v2 over v1's range. *Alternatives rejected:* (i) keep one tick and flag it a lower bound — R4 (c): a declared gap bounds no value, and every consumer would keep reading a figure the account's own quotes contradict 20 to 55x; (ii) the median — worst MAIN permissive share 0.47. Break test: gate I4, I5, I6, I7; plants stat-swapped and known-by-ignored RED.

**Raised for Hussain, not self-resolved** (each on its fault row's ruling cell and in the hand-off):

- **CL-286 — which US realtime entitlement:** (a) the free Cboe One / IEX non-consolidated feed, (b) the paid consolidated NBBO, (c) none. *Recommendation:* (a) first — free, realtime, and for a liquid name the two-venue top of book is a usable quoted spread published AS non-consolidated; (b) if the sampler then reads a systematic gap against the delayed NBBO record. **UNTESTED:** no measurement of (a) exists on this account, by definition; the delayed record (§8) is what (a) would be compared against.
- **CL-284 — creation's LIQUID_TICK:** (a) charge the registry's v2 statistic where a quote record exists and the live tick floor plus a declared interim where none does; (b) keep one tick until the realtime sampler measures a stratified subset. *Recommendation:* (a). **Break-tested on the registry side by this gate (I6); creation's wiring is not built and not tested.** It re-opens R-CL224-1's liquid case, which is why it is his.

## 12. What the mechanism does that no check required (R3)

- The floor is a FIELD any schedule can carry, so the half-penny tier of November 2026 is a per-name dated act, not a code change.
- `spread_point_bps` is one method every reader can call, so no consumer re-derives the floor.
- The reader carries the grade, the delay, the session rule and the counts it excluded on every summary, so a delayed figure can never be mistaken for a realtime one.
- The v2 rows say in their own stated gaps what they are NOT (realtime, multi-day, depth).
- Three faults were found by building and logged through the door rather than fixed outside this diff: CL-284, CL-286, CL-287.

## 13. Leftovers

- creation's LIQUID_TICK branch charges the floor the registry corrected — `RULING CL-284`
- no US realtime entitlement on the account, so the closer cannot count a US quote — `RULING CL-286`
- the sampler counts by grade, not session — `CL-287`
- one day, mid-morning, n=17 and n=5; between-day variation unmeasured — `LIMIT — measured: the worst simulated worlds (day_sd 0.3, close 1.3) leave p90 permissive 0.33 MAIN / 0.64 STRESS; what closes it is CL-286's entitlement and days of sampling`
- the DRIFT watcher is blind to US names until a realtime quote exists — `LIMIT — by design: it compares realtime medians only; stated in the pre-mortem`
- AIQUY's delayed pre-open quotes read 5 to 8 bps against its registered Roll 14.91 — `LIMIT — pre-open samples are excluded by the reader's own rule and no RTH sample exists for it; a thin name is outside this row`

## 14. Pre-registered experiments (E)

1. **Realtime quote spreads for a stratified US subset**, once CL-286 is ruled: one tick against the delayed record against the realtime sample per name and hour; the adoption rule is this gate's `CRITERION` fed with the measured between-day sd in place of the a priori 0.3, and a v3 registered as MEASURED.
2. **Delayed against realtime on the same instants**, the day (a) is enabled: if the delayed RTH median sits inside the realtime window's band, the delayed reader is a valid interim everywhere the entitlement lapses.

**Agreement:** the three legs agree that one tick is a floor and not a point for a liquid name above about USD 100: the literature says the spread is set by volatility per trade and names of this class quote single-digit bps; the account's own quotes read 20 to 55 ticks; the registry's own comment called the point a priori and unruled. They disagree on ONE thing, and that is the finding of the simulation: no sample statistic satisfies both a permissive-share bound and an over-charge bound once E/Q 0.624 and a narrowing close are in the worlds — the one-day record cannot be made to carry a two-sided guarantee, and p90 is adopted by the rule fixed for exactly that case, with its breach written down.
