# R-CL1460 — the spread-distribution tripwire fired; the question it reopened, answered

Session A10, F10-LOOP-COST-INPUT (hand #14, batch B-2026-12-21), 2026-12-21.
Row: CL-1460 (eng, needs_ruling no).

## Route (R4)

**The claim, with its file and quote.** `tests/test_band_bound_is_declared.py`
`test_the_uniform_correction_is_ARITHMETICALLY_right_and_REFUTED_HERE` asserts
every resolved width has its median at an endpoint, and says *"if that stops
being ALL of them the samples have started to move and the distributional
question reopens"*. It reads red in the sealed live lane (register row: 48 of
248 interior on 2026-12-18).

1. **Our own cached data** answered it (below, Measurement). Step 2, the failing
   thing's own docstring, scoped it: the refusal in `G33 CP-RANGE-BIAS`
   (`adaptive_apex/execution/per_instrument_cost.py` `fold_samples`) rests on
   *"because two of every three reads are IDENTICAL"*. The endpoint figure was
   that tie structure's symptom, not the premise.
   Step 4, the consumers: `research/cost_abstain.py` `measured_band` (the
   creation cost door, half-range as `bound_bps`) and
   `prospecting/cost_coverage.py` `second_read` (CL-439's agreement band, the
   larger of the half-widths and one tick). Neither consumer reads the endpoint
   statistic. Both read the width, which `G33` declares a LOWER BOUND for any
   distribution. Steps 5-7 were not needed.

## Differential

- **H1, a sampling change.** The sampler moved: a new interval, more reads, or a
  new endpoint. **Refuted by the store.** Every r20261207-0ba5bb7 row carries 3
  samples at 1.2 s, the same as r20261118. The release's change is CL-845: the
  standing loop reads every target, about 53-144 rows a day instead of 3.
- **H2, uniformity has returned.** The book now moves within 1.2 s as uniform
  draws, so the correction `(n+1)/(n-1)` would apply. **Refuted.** Of the 259
  resolved tick rows of the new release, 193 carry a tie. Reads uniform on each
  row's own [min, max] would give 124.7 ties (exact conditional null),
  P ~ 7e-34.
- **H3, excursions.** The touch sits at its floor, and an occasional read is
  tens of ticks wide (ETH-USD: 1 tick on most reads, then 27, 40, 104).
  Three-state rows come from two wide reads landing in one row. **Supported.**
  ETH and BTC are read daily under both releases, with the same code and
  interval. They show the same excursions under r20261118 too (ETH 2026-12-05
  [56, 56, 95], BTC [274, 274, 161]). The interior count rose with the
  instrument count, not with a regime change. The positions of the 66 interior
  medians are near-uniform on their own ranges (KS p ~ 0.045), as excursions of
  arbitrary size would give.
- **H4 (alternative, NOT built), excursion reads are venue artefacts.** A
  depleted or stale depth snapshot, not a real touch. **Not separable from our
  stores**: no trade or second-source quote at those instants. Carried to
  LEFTOVERS. It cannot move this row's verdict, because artefact excursions
  refute uniformity the same way.

## Gap

**What is missing:** nothing re-tests the PREMISE of G33's refusal on the store.
The only watcher, the live-lane test, re-tested a proxy (median at an endpoint).
That proxy cannot tell "the reads became uniform" (reopen) from "the reads
carry excursions" (the refusal holds more strongly). The basis string stamped
on every new row also states the 2026-10-03 pooled figures (*"38 of 38 ...
because two of every three reads are IDENTICAL"*) as present fact. Those
figures are false of the store since 2026-12-08, and false of every
three-state row that carries them.

**What the system does today in their absence:** the test reads red with no
owner (since 2026-12-08). Every run, the live lane says the question has
reopened when it has not. A reader of a three-state row's basis is told its
reads were two-of-three identical.

**What the mechanism does that the check does not require:**
`range_shape_census` is a reusable, pure measurement. It gives the observed and
expected tie count, the exact Poisson-binomial tail, and the old endpoint
figures beside them. It refuses raw-bps and unresolved rows by count rather
than silently. It reads NO EVIDENCE, never a pass, on an empty store. A uniform
world on the same path reads NOT REFUTED, so the tripwire can still fire. The
row basis now dates the frozen figures and names the census.

## Classification

Engineering. No money, venue order, universe, compliance, §51 / §46.3
amendment, append-only rewrite or external send. **No number in a decision
path moves:**
- `quoted_spread_width_bps`, `MeasuredBand.bound_bps` and `second_read` are
  unchanged.
- `fold_samples` changes only a basis string.
- The census's alpha (0.001, chosen a priori, stated at `RANGE_SHAPE_ALPHA`
  with its basis) decides a test verdict, not a cost.

The test edit re-points a tripwire whose own message called for this answer.
It was edited by function identity, with a dated note and the struck assertion
kept. Collected before: 18 (17 passed, 1 deselected). After: 18.

## Pre-mortem

*Assume this failed in a month. Why?*
1. **The excursions disappear** (an all-floor month). Then the store's resolved
   rows are mostly k = 1 two-state rows, where p_tie = 1 and the test has no
   power. The census still reads REFUTED on the accumulated store, because it
   is cumulative. A per-release reading could go NO EVIDENCE, and that is
   correct.
2. **The venue moves to sub-tick or continuous quoting.** Then ties vanish, the
   census reads NOT REFUTED, and the tripwire fires. That is the intended
   reopening.
3. **H4 is true** and excursions are artefacts. Then the widths of those rows
   overstate the real touch dispersion, a CONSUMER question this row does not
   change (LEFTOVERS).
4. **A store row whose tick samples are mis-recorded.** The census reads
   `quoted_spread_tick_samples` as recorded. `scripts/mc_f10_late_inputs.py`
   already gates that field's derivation.

## Research

Graded, through a research-leg agent, 2026-12-21:

| Grade | # | Source | Depth | Finding, scope |
|---|---|---|---|---|
| A | S1 | J. D. Cook, "Distribution of a range" (2014), johndcook.com | secondary | E[range] = (n-1)/(n+1) for continuous iid uniform draws. Those are the correction's own conditions. (grade note: A for the maths (textbook); the source is a blog) |
| A | S2 | Dayri & Rosenbaum, "Large tick assets: implicit spread and optimal tick size", Market Microstructure and Liquidity 1(1), 2015, arXiv 1207.6325 | full text | *"a spread almost always equal to one tick"*: 72.7% to 99.6% of trades at one tick. Ten futures, 2009, trade times. Not crypto. |
| A | S3 | Eisler, Bouchaud & Kockelkoren, "The price impact of order book events", arXiv 0904.0900 | full text | Large tick means *"the bid-ask spread is almost always equal to one tick"*. Spread autocorrelation has long memory. 1,414 NASDAQ stocks, 2008. |
| A | S4 | Ponzi, Lillo & Mantegna, Phys. Rev. E (2009), arXiv physics/0608032 | full text | *"the unconditional spread distribution has a density function with a fat tail"*. Widenings relax as a power law with *"not a typical scale"*. LSE, sampled every second: the closest to our 1.2 s. |
| A | S5 | Harris, "Stock Price Clustering and Discreteness", RFS 4(3), 1991 | abstract | Prices cluster on round fractions. Supports discreteness only indirectly. |
| A | S6 (the other way) | Brauneis, Mestel, Riordan & Theissen, J. Banking & Finance 124 (2021) 106041 | abstract | Range-based (high-low) estimators, which assume continuous prices, track crypto liquidity. Scope: trade-price ranges under a diffusion, many observations. Not the range of three spread reads, and no uniform assumption. |
| E | E1 | (none found) | — | Second-scale spread shape and autocorrelation on Kraken. Worth pre-registering: many reads per row, measuring the one-tick share and the 1.2 s autocorrelation. |

Decided on A. No source supports scaling a spread range by (n+1)/(n-1). The
A-grade sources show a point mass at one tick, fat tails and long memory. All
of them are equities or futures, and none covers Kraken at 1.2 s; our own
store covers that.

## Reconciliation

- **Code** (what runs): the width is half the raw range, declared a lower
  bound, with no correction applied. The basis string carried the 2026-10-03
  pooled count as a present fact.
- **Vault** (what was ruled): G33 refused the correction. CL-1460 asks whether
  the tripwire's firing reopens it.
- **Research** (what is known): spreads are one-tick dominated, fat-tailed and
  long-memory, and the correction's conditions fail.

They disagree in one place: the basis string's frozen figures. It is a
**stale document** inside the code, true of its date and false of the store
since 2026-12-08. Repaired by dating it, and by naming the census that
re-tests it.

## Measurement

Measured on the live store, read-only: `data/health/per_instrument_cost.jsonl`
in the live tree, 1,289 Kraken rows, by `research/cl1460/measure_census.py`
(derived from data).

| Slice | Resolved (state units) | Ties observed | Expected if uniform | P | Three-state rows |
|---|---|---|---|---|---|
| before r20261207 | 36 | 36 | 14.2 | 6.6e-29 | 0 |
| r20261207-0ba5bb7 | 259 | 193 | 124.7 | 6.7e-34 | 66 |
| all | 295 | 229 | 138.9 | 6.5e-52 | 66 |

The census reads REFUTED on every slice. 38 raw-bps rows (2026-10-01) are
counted, not tested. 851 rows are unresolved (all reads equal).

## Simulation

**Simulation leg (planted run):** tests/test_cl1460_range_shape_census.py (no figure moves; the null and power worlds are research/cl1460/measure_census.py, counted apart; CL-888)

`research/cl1460/measure_census.py`, R24 = 20261221, and a fresh seed of 77031.
**NULL:** 400 worlds that keep every live row's own (n, k), with reads drawn
from the EXACT conditional null. The sampler was checked against the closed
form: ends 1/(2k) each, interior 1/k.
- The census refused 1 of 400 worlds at the fixed seed and 0 of 400 at the
  fresh seed, against an alpha of 0.001.

**POWER:** 400 excursion worlds at the live row count, with a floor point mass
plus Pareto(1.2) widenings at q in {0.1, 0.2, 0.3}.
- REFUTED in 400 of 400 at both seeds.
- The old endpoint proxy fired in 400 of 400: it cannot tell these worlds from
  the null.

**Scenario coverage against the research:**
- S2 and S3's one-tick point mass is the excursion floor.
- S4's fat tail is the Pareto widening.
- S1's uniform world is the null.
- Not covered: S4's long-memory autocorrelation across reads. The census
  assumes independence within a row under the NULL only, so autocorrelated
  reads produce MORE ties and push further from uniform. That cannot cause a
  false NOT REFUTED.

**Agreement:** the three legs agree that the uniform correction stays refuted.
The store shows a tie excess at P ~ 7e-34. The sources say spreads are
one-tick dominated and fat-tailed, and no source supports the correction. The
simulation shows the census refuses the null at about alpha and catches every
excursion world, where the proxy fires on all of them. They disagree on
nothing in the verdict. They leave open what none of them measured: whether
Kraken's excursion reads are real touches (H4, E1).

## Break-test (FIX_DRILL step 14)

- **Reused holdout:** none. The census reads the whole store, and no threshold
  was fitted to it. Alpha was fixed a priori before the live run (the plant
  file states it).
- **Hindsight labels:** none. The ties are recorded fields.
- **Small N per cell:** 36 resolved rows before the release. Still P ~ 7e-29,
  since a k = 1 row contributes p = 1 and k >= 2 rows carry the evidence.
- **Uncounted trials:** one census, one alpha. The KS position check (p ~ 0.045)
  is reported and not used.
- **Cost differences:** none. No cost figure moves.
- **A settled ruling it re-opens:** G33's refusal stands. This re-tests its
  premise and does not change it.
- **An existing module it duplicates:** the inventory found none ("range
  shape", "tie rate", "spread samples", "poisson binomial", "uniformity").
  `scripts/mc_per_instrument_dispersion.py` gates the fold, not the store's
  shape.

## Diagnosis and contract (steps 4 and 11)

`fix_loop.py diagnose` and `contract` refuse (*"CL-1460 is not a live row in
the queue (state absent); only the checker opens rows"*), so both are written
here, as the ledger's precedent does.

- **Class:** K04 STALE-INPUT. **Locus:**
  `adaptive_apex/execution/per_instrument_cost.py`.
- **Gap:** as in the Gap section above. **Alternatives:** H1, H2 and H4 above.
- **WILL go quiet:**
  `tests/test_band_bound_is_declared.py::test_the_uniform_correction_is_ARITHMETICALLY_right_and_REFUTED_HERE`
  in the sealed live lane, red since 2026-12-08, GREEN on the live store with
  this code (run in-process against the live tree's store, 2026-12-21).
- **Must NOT move:**
  - `quoted_spread_width_bps`
  - `MeasuredBand.bound_bps`
  - `second_read`'s band
  - every other test in `tests/test_band_bound_is_declared.py`: 17 passed
    before and after.
- **By:** the first nightly or release-gate live lane after 2026-12-28.

## Plant and twin (step 12), run on HEAD

On HEAD 392e9afe, `tests/test_cl1460_range_shape_census.py` had 15 collected,
15 failed (the census did not exist). With the build: 15 passed.
- **Plant:** `test_an_EXCURSION_world_with_interior_medians_is_still_REFUTED`.
- **Twin:** `test_a_UNIFORM_world_reads_NOT_REFUTED_so_the_tripwire_can_still_fire`.

## Dated note, 2026-12-22: sources re-read under Hussain's full-text rule (addendum 1833)

Hussain, 2026-12-22, verbatim: *"can we make sure if you need access to literature you ask instead of reading abstracts"*. Under that rule:

- ~~S5 Harris 1991 (abstract)~~ is **NOT USED**: abstract only. The reading list holds Harris, *Trading and Exchanges* (2002 draft, `C:\Users\info\OneDrive\READING LIST FOR EDGE\Microsoft Word - 00 Book Master.doc.pdf`, sha256 aeef40f273f2). A text search of its 113 pages found no passage on spreads at the minimum tick, so it does not replace S5.
- ~~S6 Brauneis, Mestel, Riordan & Theissen 2021 (abstract)~~ is **NOT USED**: abstract only. Its full text is asked of Hussain through amos-assistant.
- **No other-way source therefore stands in this note.** The verdict does not rest on S6: it rests on our own store and on S2-S4.
- S1 (Cook's page, fetched whole, but a blog) is re-graded **C** as a source. The arithmetic it states is not leaned on from it: `tests/test_band_bound_is_declared.py` part (a) re-derives (n-1)/(n+1) by simulation, and `uniform_tie_probability` is checked against enumeration in `tests/test_cl1460_range_shape_census.py`.
- S2, S3 and S4 stand: read in full text (arXiv versions).

No claim, option or recommendation in this note changes. The Agreement line's source leg is S2-S4 only.

## Dated note, 2026-12-22 (later, A10): S5 and S6 read in full from Hussain's reading list

Hussain supplied both full texts (relayed by amos-assistant) in
`C:\Users\info\OneDrive\READING LIST FOR EDGE\Execution costs\`. Both were read in full and are cited by path
and sha256 prefix. They are not committed.

- **S5**: `040389.pdf` (sha256 09c7dfc9d2a7) **is** Harris, "Stock Price Clustering and Discreteness", The
  Review of Financial Studies 4(3), 1991, pp. 389-415. The first page was checked by A10 itself.
  - **How it was read:** the PDF is a scan with no text layer. All 27 page images were read in order by a reader
    A10 briefed with only this note's claim. A10 itself checked page 390's quotes against the image.
  - **What it measures:**
    - US equity transaction and closing prices on a 1/8 grid: CRSP 1963-1987, 14,064,759 prices; the 1854
      NYS&EB; Fitch NYSE 1981-83.
    - Bid and ask quote LEVELS for one week in 1987.
    - It never measures a spread (ask minus bid).
  - **Quotes:**
    - *"Clustering is found in quotes almost to the same extent as it is found in transaction prices"* (p. 391).
    - *"The minimum price variation determines both the minimum quotable bid/ask spread and the maximum value
      of time precedence at a given price. If the bid/ask spread constraint is binding (as it usually is for
      low-price stocks and for actively traded stocks), dealer profits may be supported"* (pp. 390-391).
  - **Correction:** the row's *"Prices cluster on round fractions. Supports discreteness only indirectly"* is
    replaced by this: trade prices and bid/ask quotes cluster on round fractions (US equities, 1/8 tick). The
    paper ASSERTS that the minimum-tick spread constraint usually binds for low-price and active stocks, with no
    frequency shown, and measures no spread distribution.
  - Grade A for its own measurement (peer-reviewed). For this note's question it is background only. It does
    not test whether a few spread reads seconds apart are uniform on their [min, max].
- **S6, the other way**: `1-s2.0-S0378426620303022-main.pdf` (sha256 4cfae49638a7), Brauneis, Mestel, Riordan &
  Theissen, "How to measure the liquidity of cryptocurrency markets?", Journal of Banking and Finance 124 (2021)
  106041.
  - **How it was read:** the full extracted text (pypdf, 26 pages) was read by a reader. A10 checked seven of
    its quotes verbatim against the extraction.
  - **Data:** Bitfinex, Bitstamp and Coinbase Pro; BTCUSD and ETHUSD; *"two-year period from 12/16/2017"*. An
    order-book snapshot *"every nine seconds on average"*. Not Kraken.
  - **Corrections to the row:**
    - *"assume continuous prices"* and *"under a diffusion"* are NOT in this paper. "Diffusion", "Brownian" and
      "uniform" each occur 0 times. The only stated continuity assumption is the Roll estimator's (*"i.i.d.
      returns and continuous trading seven days a week"*, fn. 28). The struck clauses could be cited only to
      the original Corwin-Schultz and Abdi-Ranaldo papers, which are not read here.
    - *"track crypto liquidity"* is narrowed to **time-series variation**. For levels, Kyle-Obizhaeva and
      Amihud win. The authors' own summary: *"there is not yet a universally best measure"*.
    - *"trade-price ranges"* stands (*"our record of all transactions"*).
    - *"many observations"* stands only as the paper's own frequency finding (*"the higher the data frequency
      (and, correspondingly, the number of observations), the better the performance of the Abdi and Ranaldo
      (2017) estimator"*).
    - *"no uniform assumption"* stands as an absence.
  - **Interest:** *"We gratefully acknowledge financial support from the University of Graz"*. No seller.
  - It says nothing about the distribution of spreads: no ticks, point mass, tails or persistence.

**Does anything move? No.**
- Neither paper tests this note's question. S6 is now READ, and it neither supports nor refutes the
  (n+1)/(n-1) correction, so it stands as a scoped other-way source: range estimators work for crypto liquidity
  in time series, on trade ranges, and are silent on spread shape.
- S5 adds direct evidence that quotes are discrete in US equities, and only asserts that spreads sit at the
  minimum tick.
- The verdict rests, as before, on our own store's tie test and on S2-S4. The earlier dated note's *"No
  other-way source therefore stands in this note"* is superseded: S6 now stands, scoped as above.
