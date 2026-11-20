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

**Four-step: step 1 of 4**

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
