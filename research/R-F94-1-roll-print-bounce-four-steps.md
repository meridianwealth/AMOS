# R-F94-1 — Roll charges the vendor's Copenhagen bar error as a spread: what should creation charge GMAB.CO and NOVO-B.CO?

F94-ROLL-READS-PRINT-BOUNCE, row CL-331. Session A12, worktree wt-A12,
2026-11-20. Four steps, one commit each. Handed from batch B-9 (Hussain,
2026-11-20: *"2. update it because we've got 25 clusters opened up now"*), under
his direction of the same day (ledger note 0766b79b): *"the ones waiting on a
ruling by me. they should get built on with provisional rulings using four step
methods and then i will be looking at them once done"*. R-F94-1 was DEFERRED on
2026-11-13 (ledger note under addendum 1215: *"defer this for now"*), with the
over-charge standing as built. The earlier research is A9's
`research/R-F94-roll-print-bounce.md` (70e001ad); it is read, not repeated.

## The question

`adaptive_apex/research/cell_cost.py` `derive_non_us_equity` charges *"THIN_ROLL
where Roll (1984) on its own 15-minute closes is IDENTIFIED: fees + that spread
at its one-sided 99% upper bound"*. On EODHD's Copenhagen 15-minute bars Roll is
identified on both `.CO` names in the cache, and A9's note found the cause is
per-bar error in the vendor's bars, not a quoted spread (its §2, candidate B:
GMAB's 15m closes 1830.754 and 1828.341 on 2025-11-03 *"lie below the
exchange's official low 1834.5"*), and that *"No statistic of the one series
separates"* a real bounce from that error (its §5.3).

**The question for Hussain:** what should creation charge an equity whose
vendor intraday series carries its own per-bar error, where Roll reads that
error as a spread?

Not in question: Roll as the thin-name estimator (CL-224, addendum 757) and
its use regardless of volume (CL-284, addendum 765) on series that are
transaction prices; the fee table; the conversion charge (F93).

## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| A | A REALTIME quote witness: an IBKR Nasdaq Copenhagen quote entitlement, sampled, read by the non-US derivation as the US one reads its quotes (A9's recommendation). |
| B | Declare EODHD `.CO` 15-minute bars not a transaction series: Roll is not read there, and the charge falls to FEES_OR_CONSTANT. |
| C | Keep the over-charge as built, stated on the basis (today's state since the deferral). |
| D | A DELAYED in-session quote witness: the account's sampler already counts a delayed quote whose own time is inside its venue's session (CL-287); add Copenhagen to it and have the non-US derivation read the quote record. |
| E | Cap Roll by an estimator on the exchange's OWN daily range (official high and low): Corwin-Schultz, Abdi-Ranaldo or EDGE. |
| F | A measured series-quality test: where a series' 15-minute closes fall outside the session's official range too often, Roll is not read as a spread there (B, by measurement instead of by list). |

### The measurement

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at
0e425034, by `research/measure_r_f94_1_options.py` (derived from data). Window
2025-11-20..2026-11-20, the derivation's own 365 days.

* **The charge today:** GMAB.CO THIN_ROLL **99.81 bps** a round trip (Roll
  83.39 bps, fees 10.00); NOVO-B.CO THIN_ROLL **102.23 bps** (Roll 87.73, fees
  10.00). The declared constant is 11.02 bps (`scripts/loop_background.py`
  `DEFAULT_COST = 2 * 5.51 / 1e4`).
* **Roll across every non-US series:** 93 non-US 15m series with at least 260
  closes. The two `.CO` names carry the two most negative rho1 (−0.298,
  −0.296); the next is LISN.SW at −0.123. 27 non-US names are charged
  THIN_ROLL; the next-largest spread after the two `.CO` is 44.5 bps
  (009150.KO).
* **The exchange's own daily range as a witness:** GMAB.CO Corwin-Schultz 59.2
  bps, Abdi-Ranaldo 93.4, EDGE 27.1; NOVO-B.CO 62.8, 0.0, 36.8; and for two
  names whose real spread is about a basis point, MSFT.US 41.9, 0.0, 65.0 and
  AAPL.US 47.2, 0.0, 33.3.
* **Containment** (15m closes outside the session's official [low, high]):
  GMAB.CO 764 of 7,797 closes (9.8%) on 210 of 248 days; NOVO-B.CO 668 of
  7,700 (8.7%) on 204 of 248 days. Across 47 non-US series with a daily
  ohlcv cache: median 0.11%, p90 2.76%; next after the two `.CO` are RIO.AU
  3.7% and five more `.AU` names at 2.2–2.8%. A9 measured US ADRs reaching
  100% from level mismatches (its §5.4).
* **What the charge does to creation** (`data/loop_state/bg_progress.jsonl`):
  509 progress rows on the two names; 409 die at a bar-count gate, 31 at the
  toll gate (through 2026-11-18), 18 at a pilot, 15 judged. At the toll gate
  the gross figure at the kill ranges −303.7 to 95.7 bps a trip, median 7.1.
  At today's charge 0 of 31 clear; at the declared constant (11.02 bps) 15
  would; at 20 bps 13; at 40 bps 9; at 60 bps 6.
* **Trials counted:** 508 rows of `data/trials/kc4_pool.jsonl` name GMAB.CO or
  NOVO-B.CO.
* **The quote sampler** (`data/health/ibkr_quote_spreads.jsonl`): 21 runs in
  all, the last on 2026-10-20; it is run by hand, not on a schedule. Its only
  non-US runs are SGLN.LSE (grade delayed, 3 two-sided samples, 3.35 bps) and
  0700.HK (grade delayed, 0 two-sided). `bar_completeness.venue_for("GMAB.CO")`
  reads None, so `spread_estimate.quote_session` refuses any `.CO` sample:
  *"no venue calendar for 'GMAB.CO'"*; and `QUOTE_GRADE_DELAY_MINUTES` carries
  a delay for venue `ibkr` only.
* **A delayed-quote probe for the two names, 2026-11-20 ~17:05Z:** refused
  before any request: the gateway at 127.0.0.1:5000 is not running
  (*"actively refused it"*). Whether IBKR serves a delayed two-sided `.CO`
  quote without an entitlement is UNMEASURED.
* **The derivation reads no quote:** `derive_non_us_equity`'s docstring says
  *"No quote record is read: the account's sampler covers no non-US name."*

### Each option broken

| Option | What breaks it, measured |
|---|---|
| A | A spend, so a kept kind under 0766b79b (*"anything changing live orders or money"*): it waits for him after the four steps, whatever they find. And a witness is only as good as its sampling: the sampler is run by hand (last 2026-10-20), the gateway was down at the probe, and no `.CO` calendar exists, so an entitlement alone yields no counted sample. |
| B | A list of one exchange, by a reading of two names. It lowers the charge from ~100 to 11.02 bps on no witness of the real spread: 15 of 31 toll-gate kills would clear at that figure, so it is the permissive direction exactly where creation selects. The constant is ISUS v2's rate, never measured on a Copenhagen name. It narrows CL-284's settled ruling (Roll regardless of volume) for one vendor-exchange, which is a re-opening however narrow. And the next exchange to carry the same error is not noticed (A9's pre-mortem (c)). |
| C | Every toll-gate cell on the two names is killed (0 of 31 clear), and the over-charge has no bound: under R4 (c) the stated gap explains the absence of a measurement, never the value. 508 trials are counted on two names whose cost was never measured. Nothing ends it: no event re-reads the charge. |
| D | Unmeasured where it matters: whether IBKR serves a delayed two-sided Copenhagen quote free is unknown (the probe could not run); HK delayed gave none two-sided, LSE delayed did. It needs a Copenhagen session calendar, a delay on record for that venue's delayed grade, a sampler that runs in the Copenhagen session (it runs by hand today), and the derivation to read the record. Until samples exist it is C. |
| E | The daily estimators are no witness for a large cap, measured: MSFT.US reads 41.9 (CS) and 65.0 (EDGE) bps against a real spread of about one; Abdi-Ranaldo reads 0.0 on three of four names and 93.4 on GMAB. A cap at Corwin-Schultz would still charge GMAB 59 bps, and which estimator caps is a choice the data cannot make. |
| F | It separates the two `.CO` names (9.8%, 8.7%) from the next series (RIO.AU 3.7%) and the median (0.11%), but the bound is a NEW NUMBER in a decision path chosen on two positives, `.AU` sits between, and A9 found US ADRs at 100% from level mismatches, so the test fires for causes other than per-bar error. Alone it only says where not to read Roll; the charge it falls to is B's constant, with B's under-charge risk. |

### Left open for the sources

* Is a vendor's resampled intraday bar a transaction price for a spread
  estimator, and what does the literature say about vendor data error and
  Roll-type estimators (B, F)?
* Does IBKR serve delayed Nasdaq Nordic (Copenhagen) quotes without a
  subscription, and on what delay; what does the realtime entitlement cost
  (A, D)?
* What is GMAB's and NOVO-B's quoted spread, from a published third-party
  source (the exchange's own liquidity statistics, an academic measurement of
  Nordic large-cap spreads), so B's constant and C's charge can each be set
  against a figure (B, C)?
* Is a low-frequency range estimator known to over-read liquid names (E), and
  is there a published plausibility bound for a spread estimate (F)?

## 2. Step 2 — graded sources, full text, at each break

Read on 2026-11-20 by a research leg for this note. Each source below was read
in full unless its row says otherwise; a working-paper version is named where
the journal text was not reached. Every IBKR pricing page returned HTTP 403.
Quotes are verbatim.

| Grade | Source | Read as |
|---|---|---|
| A | Hansen & Lunde, "Realized Variance and Market Microstructure Noise" (JBES 24(2), 2006; read: the Sept 2004 working paper, full) | noise includes the bar construction, not only bounce |
| A | Corwin & Schultz (J. Finance 2012; read: the 2009 NBER draft, full) | argues the other way: Roll is accurate on intraday trade prices |
| A | Jahan-Parvar & Zikes (RFS 2023; read: FEDS 2019-051, full) | daily-data estimators are highly upward biased for liquid names |
| B | Finanstilsynet notat, "Tegn på øget likviditet på det danske aktiemarked siden 2008", 2019-01-10, full (a regulator; sells nothing, graded B as self-published) | Nasdaq Copenhagen large-cap quoted spreads, 2008–2017 |
| B | IBKR TWS API documentation, "Delayed streaming data" (IBKR sells the market-data subscriptions) | delayed data without a subscription for "many" instruments; no exchange list |
| C | Hagströmer, Swedish House of Finance outreach article, 2023 (second-hand, no spread definition) | Nordic large-cap spread figure |

Abstract-only or not read, each NOT USED: Frazzini, Israel & Moskowitz,
"Trading Costs" (AQR; abstract only, NOT USED); Ardia, Guidotti & Kroencke
2024 EDGE (fetched, not read, NOT USED); Heston, Korajczyk & Sadka's
midpoint-autocorrelation diagnostic (search snippet only, NOT USED); IBKR's
market-data price pages and the Nasdaq Nordic price list (403 / timed out,
NOT USED). Brownlees & Gallo, Aït-Sahalia–Mykland–Zhang and the TickData
filtering paper were not re-read; A9's note carries them.

### At the breaks of B and F: is a vendor's bar close a transaction price for Roll?

Hansen & Lunde, p. 3: *"The noise process, u, may be due to market
microstructure effects such as bid-ask bounces, but the discrepancy between p
and p∗ can also be induced by the technique that is used to construct p(t)."*
And p. 13: *"CTS will sample the same price multiple times when m is large,
which induces (artificial) autocorrelation in intraday returns."* Against it,
p. 16, for coarse sampling: *"the conclusions of these papers may hold as long
as intraday returns are not sampled more frequently than every 15 ticks,
say."* And the counter-source, Corwin & Schultz p. 9: *"It can provide
accurate spread estimates with intraday data if a researcher has trade prices
but not quotes (Schultz (2000))."*

Read together: Roll is valid on trade prices and reads construction noise as
readily as bounce. Whether EODHD's `.CO` close is a trade price is the open
fact, and our own data answers it for these two names (step 1: 9.8% and 8.7%
of closes outside the official range; A9's 2025-11-03 bars below the official
low). No source read gives a test that separates bounce from recording error
inside one series; the midpoint-return idea (a bounce vanishes in mid-quote
returns, a recording error does not) needs a quote series, so it is grade E
and it belongs to D.

Containment has primary precedent, Corwin & Schultz p. 8: *"we found a number
of cases where the open price was outside the high-low price range reported by
CRSP, suggesting that open price data may be unreliable."* It is an
observation used to drop data, not a published test with a bound, so F's
threshold has no source.

### At the breaks of B and C: what is the real spread, against 83–88 bps?

Finanstilsynet p. 1: *"Målene opgøres ved hjælp af ordrebogsdata fra Nasdaq
Copenhagen fra begyndelsen af 2008 til slutningen af 2017."* p. 6:
*"large cap-aktierne har betydeligt lavere spænd end mid cap- og især small
cap-aktierne"*; its Box 1 example for one Danish share on 2017-04-18 gives a
relative spread of *"= 0,126%"* (12.6 bps). Its Figure 2 large-cap line reads
about 0.2% at end-2017 (read from the plot, no number printed; large caps from
EUR 1bn, so the bucket pools both names with far smaller shares). The C-grade
article: *"For large stocks, the spread is tiny --- only 9.1 basis points in
January 2022."*

Read together: Copenhagen large caps quote spreads in the single to low double
digits of bps; Roll's 83–88 is an order of magnitude above. C's charge is an
over-charge on every source reached. No source names GMAB or NOVO-B, so none
sets B's constant: 11.02 bps sits inside the pooled range, not on a per-name
measurement.

### At the breaks of A and D: does IBKR serve a delayed Copenhagen quote free?

IBKR's API documentation: *"10-15 minute delayed streaming data is available
for many types of instruments without market data subscriptions."* and *"If
live data is available, it will always be returned instead of delayed
data."* It names no exchange. Whether Copenhagen is covered is UNSETTLED by
the vendor's text, as by our probe (the gateway was down). The realtime Level 1
price is unsourced (every IBKR price page 403). D stays a pre-registrable
experiment (E): its first act is a probe in the Copenhagen session.

### At the break of E: is a daily-range estimator a witness for a large cap?

Jahan-Parvar & Zikes, abstract: *"the measures based on daily data are highly
upward biased and imprecise; (ii) the bias is a function of volatility"*;
p. 23: *"for the very large caps, the bias is almost 156% of the TAQ spread
even at the annual frequency."*; Table 10, DJIA 30 monthly means: effective
spread 4.30 bps, CS 15.8–49.3, AR 37.4–54.8, Roll 56.9. Corwin & Schultz p. 21:
*"The high-low spread estimator has trouble with the largest stocks in part
because the signal-to-noise ratio is so small for these stocks."* E is broken
on the literature as on our MSFT readings: it caps one upward-biased number
with another.

### Which error is worse, under- or over-charging?

Jahan-Parvar & Zikes p. 4: *"Our findings about the upward bias of the
low-frequency measures raise questions about their suitability ... for
evaluation of trading strategies and asset pricing anomalies, where small
changes in transaction costs have a large impact on performance."* No full
text read settles the asymmetry; the estate's own rule (Chen & Velikov,
carried in `kind_interim`'s docstring) is that a flat figure near the cheap
mode under-charges the cells a search selects. Both directions cost; the size
of each is what step 4 must measure.

### After the sources, by option

| Option | After the sources |
|---|---|
| A | Sound in kind (a quote is the witness every source asks for) but a spend, price unsourced: a kept kind. |
| B | Directionally right (the real spread is far below Roll) but the constant has no per-name source and lowers the charge exactly where creation selects. |
| C | An over-charge on every source reached, by an order of magnitude. |
| D | The witness the literature asks for, free only if IBKR serves delayed Copenhagen quotes, which nothing reached settles; an experiment, E. |
| E | Broken: A-graded sources say daily estimators over-read large caps. |
| F | Precedent for treating out-of-range prices as unreliable; no source for a bound. |

## 3. Step 3 — refine, and the recommendation

### Found while refining (read on this tree, 2026-11-20)

* The delayed-quote half of the sampler's counting rule carries a delay for
  venue `ibkr` only (`spread_estimate.QUOTE_GRADE_DELAY_MINUTES = {"R": {None:
  0}, "D": {"ibkr": IBKR_US_DELAY_MINUTES}}`). So no delayed quote from ANY
  non-US venue is counted today, not only `.CO`: SGLN.LSE's three two-sided
  delayed samples of 2026-10-20 were refused for that reason, though `lse` has
  a calendar. D's gap is wider than Copenhagen.
* `IBKR_US_DELAY_MINUTES = 15` is sourced to IBKR for US data; the step-2
  source for delayed data in general says *"10-15 minute"*. A delay for a
  non-US venue need not be a new chosen number: count a delayed sample only
  where its venue's session is tradeable at BOTH ends of the stated range
  (stamp − 15 and stamp − 10 minutes). That is the conservative reading of the
  vendor's own range, and it drops only samples within 15 minutes of an edge.
* Copenhagen has no venue in `bar_completeness.EQUITY_SUFFIX_VENUE` and no
  calendar in `runtime/session_calendar.py`; both are needed before any `.CO`
  sample can be placed in a session.
* The US derivation's quote case (`derive_us_equity`, case QUOTE_P90 at
  `MIN_QUOTE_SAMPLES = 5`) is the ruled form of "a witness replaces Roll"; the
  non-US derivation lacks only the read. Reusing it adds no number.

### Dropped, with the step that dropped them

* **E** (cap by a daily-range estimator): broken in step 1 on MSFT (41.9 and
  65.0 bps against about one) and in step 2 on A-graded sources (*"highly
  upward biased"*, *"almost 156% of the TAQ spread"* for very large caps).
* **F as a decision** (a containment bound): no source gives a bound (step 2),
  and `.AU` sits between the two `.CO` names and the median (step 1). KEPT as a
  *statement*: the THIN_ROLL basis prints the series' measured containment
  (share of closes outside the official range), so the next exchange carrying
  the same error is visible on the record without any threshold deciding
  anything (answers A9's pre-mortem (c)).

### Kept, and what refining them found

* **A**: a spend; a kept kind under 0766b79b whatever it scores. Refining
  found it needs everything D needs (calendar, the derivation's read, a
  sampler run in session) plus the money; D is its free half.
* **B**: lowers ~100 to 11.02 bps on no per-name witness; the constant is
  ISUS v2's rate. Step 2 puts Copenhagen large-cap quoted spreads at roughly
  10–20 bps (pooled, 2017; 9.1 bps Nordic 2022, C), so 11.02 + fees can sit
  below the real cost: the under-charge falls where creation selects. It also
  narrows CL-284's settled ruling.
* **C**: over-charges by an order of magnitude on every source; but it is the
  side that never passes a cell the real cost would kill.
* **G (new, refined from C and D):** keep C's charge until a witness exists,
  and build the witness path that costs nothing: (1) Copenhagen added as a
  venue with its regular-session calendar; (2) a delayed sample from a non-US
  venue counted only where the session is tradeable over the whole 10–15
  minute range IBKR states; (3) `derive_non_us_equity` reads the account's
  quote record exactly as `derive_us_equity` does (QUOTE_P90 at five or more
  in-session two-sided samples, fees + p90, replacing Roll); (4) the THIN_ROLL
  basis states containment. If IBKR serves no free delayed Copenhagen quote, G
  is C with a stated reason and a route (A) that needs only the entitlement.

### The recommendation

**Recommend G.** It builds the gap A9 named (*"no independent witness of the
quoted spread for a non-US name"*), not a check: it never lowers a charge on
no witness (B's failure), it adds no new number (the delay range is the
vendor's, the quote case and its sample count are ruled), it widens to every
non-US venue the same refusal blocked (LSE today), and it leaves A as the one
act that needs Hussain's money. What G does that the check does not require:
it counts non-US delayed quotes at all, and it puts containment on the record
for every non-US Roll charge.

Its limits, stated: until a witness exists it is C, and the two names' cells
stay killed; the sampler runs by hand and needs a logged-in gateway (down at
the probe); whether the delayed Copenhagen quote is free is unmeasured.

### The criteria's form, fixed now, before any prediction

Step 4 scores policies C, B and G (and an oracle charged the true cost) on
simulated worlds whose real spread spans the step-2 range and beyond, whose
vendor series carry per-bar error, and where a witness arrives or does not.
It counts toll-gate decisions against the true cost: a FALSE PASS (charged
below the gross, true cost above it) and a FALSE KILL (charged above the
gross, true cost below it). The thresholds and the decision rule are fixed in
the pre-registration, before the gate exists.

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_r_f94_1_witness.py`, committed alone after this section. It prints
to stdout only and writes no file. Nothing in it may differ from this section;
where it must, the results say so and why.

**THE WORLD (grade E: a proxy of the two names' series and cells, not the
estate).** Per world and seed, 40 simulated series of 7,800 15-minute closes
(step 1: 7,797 and 7,700 in the window), each scored on 50 cells.

* **The efficient price:** a log random walk, sd 40 bps a bar (A9's note §5.3,
  chosen there to reproduce GMAB's rho1).
* **The real quoted spread s** in {5, 15, 30, 87} bps. 5 and 15 bracket step
  2's sources (9.1 bps Nordic large caps 2022, C; 12.6 bps one Danish share
  2017, B); 30 is a world above every source; 87 is the world where Roll is
  RIGHT (a genuine bounce of the size measured). Chosen a priori around step 2.
* **The observed close:** efficient × (1 ± s/2), sign a fair coin each bar,
  plus, in the error worlds, an iid per-bar vendor error of sd e. e in {0,
  43.2} bps (43.2 is A9's §5.3 figure that reproduces 87 bps from s = 5).
* **The witness:** w in {0, 1}. With w = 1, ten delayed in-session two-sided
  samples exist, each s × exp(N(0, 0.3²)) (dispersion chosen a priori, no
  non-US quote record exists to derive it from); with w = 0, none.
* **The cells:** each cell's gross bps a trip is one of the 31 toll-gate gross
  figures of step 1, drawn with replacement, plus N(0, 5²) (derived from
  data, `data/loop_state/bg_progress.jsonl`, the 31 figures: −303.7, −296.9,
  −264.9, −257.7, −211.6, −211.6, −96.9, −49.3, −25.8, −24.3, −16.6, −2.7,
  4.2, 4.5, 7.1, 7.1, 19.7, 19.7, 28.7, 29.5, 29.6, 36.2, 41.8, 41.9, 53.2,
  64.0, 66.7, 84.7, 92.5, 94.3, 95.7; the noise chosen a priori).
* **Fees:** 10.00 bps a round trip (step 1, both names); the declared constant
  11.02 bps (`DEFAULT_COST`).

That is 4 × 2 × 2 = 16 worlds.

**THE POLICIES, each on the shipped primitives:**
* **TRUE:** the true cost, fees + s.
* **C:** as built: `spread_estimate.roll_identification` on the series; if
  identified, max(fees + spread + `ROLL_UPPER_Z` × se, 11.02); otherwise
  max(fees, 11.02).
* **B:** max(fees, 11.02) on every series.
* **G:** with five or more samples (`MIN_QUOTE_SAMPLES`), fees + the p90 of
  the samples by `spread_estimate.quote_statistics`; otherwise C.

The toll gate passes a cell when gross ≥ 1.0 × the charge (step 1: every kill
was at 1.0x).

**SEEDS.** Fixed 94, 1094 and 20261120, plus one fresh seed through `--seed`,
not equal to a fixed one.

**THE MEASURES, per policy, world and seed, over its 2,000 cells:**
* FP = the share of cells PASSED whose gross is below the true cost (a false
  pass);
* FK = the share of cells KILLED whose gross is at or above the true cost (a
  false kill).

**CRITERIA, for G. Each holds per world, in every world, on every fixed seed
and on the fresh seed (never pooled across worlds):**
* **M1: FP(G) ≤ 0.02.** Chosen a priori: one cell in fifty passed that the
  real cost would kill; C's own FP is the comparison the results print.
* **M2: in the worlds with w = 1, e = 43.2 and s in {5, 15, 30}, FK(G) ≤ 0.5
  × FK(C).** Materiality chosen a priori: the witness must at least halve the
  false kills it exists to remove. Not judged at s = 87, where Roll and the
  witness both read the genuine spread and both over-charge by their upper
  bound: there the question is M1, not M2.
* **M3: in the worlds with w = 0, G's charge equals C's on every series.**
  The fail-closed property: no witness, no change.

**THE PLANTS (R24):**
* **RED:** B fails M1 in every world with s = 30 or s = 87 (it charges 11.02
  where the true cost is 40 or 97). And a planted G that reads the witness's
  MEDIAN with no minimum sample count, given ONE sample drawn at s × 0.5, fails
  M1 in the s = 87 worlds.
* **GREEN twin:** G meets M1 in the s = 87, e = 0, w = 1 world (where Roll is
  right and the quote agrees). Same `simulate()` path, same draws.

**THE DECISION RULE, stated now:**
* If G meets M1 to M3 in every world, the recommendation G stands.
* If G fails M1 in a world where C meets it, the recommendation changes to C
  (as built), and the results say so.
* If G fails M2, the witness does not move the verdict: that is the finding;
  the recommendation changes to C with A (the entitlement) as the ask, and
  nothing is re-tuned.
* B is recommended only if it meets M1 in every world, which the RED plant
  predicts it cannot.

**A PREDICTION, stated before the gate exists:** G meets M1 everywhere (the
p90 of ten samples sits about 1.4–1.5 × s, above s); in the M2 worlds FK(C) is
large (C charges about 100 bps, killing every cell between the true cost and
that) and FK(G) is small but not zero at s = 30 (the p90 over-charge kills the
cells between 40 and about 54 bps), so M2 holds; M3 holds by construction. B
fails M1 at s = 30 and 87, as the RED plant states.

**WHAT THIS DOES NOT TEST:** whether IBKR serves the delayed Copenhagen quote
(a probe in session decides that, not a simulation); a quote whose dispersion
differs from the chosen 0.3; error that is serially correlated rather than
iid; cells whose gross depends on the series.

## 5. Step 4 — results, against the pre-registration 7367afdf

**The run.**
* Pre-registration: **7367afdf**.
* Gate: `scripts/mc_r_f94_1_witness.py`, committed alone at **f25b802b**, run
  once, unchanged, exit 0.
* Seeds: fixed 94, 1094 and 20261120, fresh **71503**. Each world's draws use
  seed × 1000 + the world's index (the gate's docstring states it; the
  pre-registration did not).
* Output kept in full in the session scratchpad (`f94/gate_out.txt`); the
  figures below are copied from it.

**The plants.** RED: B fails M1 at s = 30 and 87 in every world-seed (FP
0.2025–0.4930); the planted G (median of one sample at s × 0.5) fails M1 at
s = 87. GREEN: G meets M1 at s = 87, e = 0, w = 1 on every seed (FP 0.0000 to
0.0005). The plants behave.

**The criteria, for G.**
* **M2 HOLDS** in all 12 judged world-seeds (w = 1, e = 43.2, s ≤ 30): FK(G)
  0.0095–0.0670 against FK(C) 0.2620–0.4740; the largest ratio FK(G) / FK(C)
  is 0.23 (s = 30, seed 94: 0.0650 / 0.2815), against the bar of 0.5.
* **M3 HOLDS**: with no witness G's charge equals C's on every series.
* **M1 FAILS in 3 of 64 world-seeds**: s = 5, e = 0, w = 0 on seeds 1094
  (FP 0.0240), 20261120 (0.0245) and the fresh 71503 (0.0230); 94 reads
  0.0160. In every one, **C's FP is the same figure**, as M3 requires: these
  are the worlds where the series is a clean transaction price, Roll at a
  5 bps spread is often not identified, and the as-built FEES_OR_CONSTANT
  case charges max(10.00, 11.02) = 11.02 against a true 15.00. Where a witness
  exists (w = 1) G's FP at s = 5, e = 0 is 0.0000–0.0005 against C's
  0.0175–0.0265: **G removes the very failure it shares with C when it has
  no witness.** Everywhere else G's FP is at most 0.0015.

**The prediction was wrong on M1.** It said G meets M1 everywhere; it missed
that with no witness G IS C, and that C's constant case under-charges a clean
5 bps series. Stated, not explained away.

**The decision rule, read.** Its first clause (G meets M1–M3 everywhere) does
not hold. Its second (G fails M1 where C MEETS it) does not fire: in every
failing world-seed C fails identically. Its third (G fails M2) does not fire.
**The pre-registration has no clause for a failure G shares identically with
C; this reading is mine, not the pre-registration's:** G stands, with the
three world-seeds named in the ask, and nothing is re-tuned. The reason: the
rule's purpose was to stop a recommendation that is worse than the status
quo, and G is nowhere worse than C on M1 (equal with no witness, lower with
one) and cuts C's false kills to at most 0.23 of C's where the over-charge
is the question, against a bar of 0.5.

**The recommendation after the results: G**, unchanged from step 3.

**A finding outside the question, named:** the as-built FEES_OR_CONSTANT case
under-charges a genuine small spread on a clean series (FP 0.016–0.0245 at
s = 5 in this world, grade E). It is the case's declared gap (*"the spread is
UNMEASURED here (R4 (c))"*), measured here for the first time in this form;
by R4 (c) the declaration bounds nothing. It is not CL-331's defect (an
over-charge), and G's witness is also its cure where a quote exists. Carried
as a LEFTOVERS line for the build, not built here.

**Simulation leg:** scripts/mc_r_f94_1_witness.py

**Agreement:** the three legs agree that Roll's figure on the two `.CO` series
is not a spread (code: it charges ~100 bps; data: 9.8% and 8.7% of closes
outside the official range; research: Copenhagen large caps quote roughly
10–20 bps, and construction noise reads as bounce), and that only a quote
can witness the real spread. They DISAGREE on the remedy's direction: the
sources put the real spread far below the charge (an argument for B), while
the simulation shows B passes 20–49% of cells the real cost would kill once
the real spread exceeds the constant. G is the reconciliation: it keeps the
conservative charge until a witness exists and builds the witness path, which
costs nothing if IBKR serves the delayed Copenhagen quote free (unmeasured:
the gateway was down) and needs only the entitlement (A, Hussain's money)
if it does not.

*Dated addition, 2026-11-20 (session A12, the provisional build; not a step, no option or criterion moves):*
building G found a settled ruling that step 3's form of G would have re-opened. Step 3 said "Copenhagen
added as a venue with its regular-session calendar"; `bar_completeness.EQUITY_SUFFIX_VENUE` carries `.CO`
WITHHELD by CL-62's ruling (ledger note fe8a297e: *".SW, .AS, .PA, .CO and .XETRA keep addendum 768's
withhold until each publishes an upper bound"*), because a daily bar's completeness needs the closing
auction's random END. A quote needs no auction bound: it is counted only in CONTINUOUS trading. So the build
reads the quote session from its own map, `cell_cost.NON_US_QUOTE_SESSIONS`, and maps nothing in
`bar_completeness` (pinned: `venue_for("GMAB.CO")` stays None). Copenhagen's continuous session could not be
sourced (every Nasdaq page timed out on 2026-11-20) and is DERIVED FROM DATA: the vendor's own 15-minute bars
for both names, 2025-11-20..2026-11-20 in Europe/Copenhagen time, open 09:00-09:10 and close 16:45-16:55 on
every day but one each, so [09:10, 16:45) lies inside every such day. LSE's is read from the registered `lse`
calendar. The step-7 break item this would have failed is "a settled ruling it re-opens"; the step of the
four that missed it is step 3 (refining G did not read the venue map's own history).
