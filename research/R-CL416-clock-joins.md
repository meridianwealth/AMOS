# R-CL416 — the sizer's and the seam repair's date joins, through the clock reader

Session adaptive-apex-oneclick-prod-8a, 2026-10-28. F14, fault CL-416, RULED by
Hussain, *"yes"* (ledger addendum 967): `instrument_risk`'s ERC correlations and the
seam repair's FX triangulation read the clock reader's checked dates
(`series_clock.align`) and HOLD a quarter the reader has not checked; per-pair
intersections, never all-member; the candle is not adopted for any consumer.

## Gap (R3, named before the build)

What is missing: no decision path asks which trading day a daily bar summarises.
What the system does today in its absence:

* `testing/capital_framework.instrument_risk` intersects EVERY member's vendor
  stamps, takes returns between consecutive common dates, and feeds `size_book`'s
  ERC. A cross stamped a day late (CL-410: the crosses from 2010Q4) is paired with
  the equities a day apart, and reads as uncorrelated with them (CHFZAR-AMD -0.006).
* `series/seam_repair.repair` step 3 compares the cross's seam return with its USD
  legs' return on the cross's STAMPS, so a day-late cross is repaired by a factor off
  by one day's move.

What the mechanism does that the ruling does not require: it records, per member,
the reader's tally and how many returns it held and why; per pair, n, the held
count and the span; it names every pair it could not measure; and step 3 says on
the result which seam it did not triangulate and why.

## 1. Station 1 — the row re-verified

* The two consumers are the only decision paths the CL-410 census found
  (`research/R-CL410-series-clock.md` §1); a fresh grep of `instrument_risk(` and
  `cache_usd_leg(` finds the same callers: `testing/framework_deployment.py` (the
  sizer), `research/creation_gate.py` and `research/held_book.py` (the seam repair),
  and the F03 gate.
* The all-member intersection through the reader: 2,269 to 148 dates on the live
  ibkr book (CL-416's evidence cell, corrected 2026-10-27). That is why the ruling
  says per pair.
* Step 3 on the live cache today: three FX daily series carry a seam (CHFMXN,
  MXNZAR, USDMXN); step 3 fires once (CHFMXN 2011, still REFUSED after it). No live
  series is REPAIRED by the triangulation.

## 2. Sources, graded

| Grade | Source | What it says (quoted where read from text) | What it shapes |
|---|---|---|---|
| A | Hayashi & Yoshida, Bernoulli 11(2) (2005), abstract read | the realized covariance "has potentially a serious bias when the processes are not synchronously observed"; their estimator needs no pre-processing to align observation times | why a join on the vendor's stamps is biased, and why each pair is read on its own overlap |
| A | Burns, Engle & Mezrich, J. Derivatives (1998), read for CL-410 | "correlations are understated"; synchronising "simply reassign[s] a portion of the ... returns to today rather than tomorrow" | the direction of the stamped arm's error on a day-late member |
| A | Higham, IMA J. Numer. Anal. 22(3) (2002), abstract read | the finance problem: the input matrix "often has many zero or negative eigenvalues" | the per-pair matrix need not be positive semidefinite; read against `size_book` in §3 |
| D | prod-49's four-arm simulation (addendum 959, repo e0655e81) | the READER arm: 0 permissive cells on every member and seed; per-member failed M1 on real data | the ruling's evidence; not re-run here |
| D | this build's gate, §4 | — | the build |

CITED AND NOT QUOTED, shaping nothing: Little & Rubin, *Statistical Analysis with
Missing Data*, on pairwise deletion; Forbes & Rigobon (2002) on stress-conditioned
correlation, which the module's docstring already cites for max(all-day, stress-day).

## 3. Design, and the break test of each choice

* **Returns first, then the reader.** Each member's returns are taken on its own rows
  and aligned (`align(kind="return")`); a held close would break the chain (CL-410's
  defect: AMD-CHFSGD +0.53 for -0.07).
* **The pair chain.** At each common weekday date k, each member's aligned returns are
  compounded over (previous common date, k]; a k whose interval holds a held stamp of
  either member is HELD. Break test: with every quarter ALIGNED and every member on
  every date, the result equals the stamped arm's exactly for a two-member book
  (telescoping), checked by I7's revert on the same worlds.
* **No entry below 60.** The floor the module already applied, now per pair. A missing
  pair is read by `size_book` at 1.0, its existing conservative default.
* **Positive semidefiniteness.** A per-pair matrix need not be PSD (Higham). `size_book`
  floors every entry at 0 and sets a missing pair to 1.0, so the covariance has
  non-negative entries and the multiplicative ERC iteration
  (`rc = w * (cov @ w)`, `w > 0`) stays positive. PSD was not guaranteed before either:
  the element-wise max of two correlation matrices and the floor at zero both break it.
* **R-CL416-1 (self-resolved): the stress subset is BOOK stress days.** The ruling names
  the intersection, not the stress set. A book stress day is a weekday on which the
  mean of the members' aligned weekday returns PRESENT that day (at least two) is at or
  below its 5% quantile; a pair's stress correlation is over its own common dates that
  are book stress days. The alternative, each pair's own worst days, conditions on the
  pair's sum and inflates its correlation by selection. Break test: I1 (the gate's
  re-implementation on the true returns agrees exactly).
* **R-CL416-2 (self-resolved): vol and worst day stay on the member's own rows.** A date
  relabel cannot move a one-series statistic, and holding unchecked quarters there would
  drop every member with no 1h file from the book. Break test: I4.
* **R-CL416-3 (self-resolved): step 3 reads the cross's clock with its seams' own
  returns left out.** Found by running the gate (pre-registration amendment 2): a x1000
  return collapses its quarter's correlation, the reader reads it UNRELATED, and under
  the ruling no seam could ever be triangulated. The reading leaves those returns out
  (`series_clock.read_clock` / `reading_for` gain `exclude`); every date is still
  aligned. Break test: I6.
* **A held seam on a resolution-starved segment is REFUSED:resolution**, as step 3's own
  rule says whatever the date: on the live cache MXNZAR would otherwise have moved from
  REFUSED:resolution to REFUSED:unexplained, and the F03 gate pins the former.

## 4. Simulated (pre-registered; `artifacts/mc_cl416_clock_joins/`)

Pre-registration written before the build and the gate, with three dated amendments, each
naming whose defect it fixed (sha1 `9632d6f4`, superseded shas in `prereg_sha1.txt`):

* 1 (GATE, before any world existed): X1 aligned for 85% of the window gave I5 no power;
  X1 now the vendor's real shape — day late from the first bar, aligned from a break.
* 2 (after development seed 1): GATE — a 2-day last quarter the reader correctly reads
  UNMEASURED; X1's loading too small for I5. BUILD — I6 failed because a x1000 seam makes
  its own quarter unreadable, so no seam could ever be triangulated: R-CL416-3.
* 3 (after the registered seeds' first run): GATE — the twin and plants ran on five worlds,
  where I5's population can be empty; the twin read RED on seed 4160 on a vacuous I5. Now
  full size. The first run's records are under `seen_runs/`; on it every invariant had held
  on every seed and every plant read RED.

Deciding run, seeds 20261028, 416, 4160, 20 worlds each — **GREEN**:

* I1: 200 of 200 world-pairs per seed equal the gate's re-implementation on the TRUE
  returns over the design's checked dates (to the module's 6-decimal rounding).
* I2: 0 pair dates in a quarter the design leaves unchecked.
* I3: E1-E2 keeps its full checked overlap (782 of 782) while X1 is held on its break
  quarter and U1 is held throughout.
* I4: the unmeasured member has no correlation and its vol and worst day equal the
  stamped arm's exactly.
* I5 (power): the stamped arm misses the truth by more than 0.2 on 13 of 13, 8 of 8 and
  6 of 6 X1 pairs with |true rho| >= 0.4.
* I6: 20 of 20 worlds per seed repair a seam in a checked day-late quarter to a constant
  multiple of the clean series (relative 1e-9), and refuse one before the 1h window.
* I7: with both policies "stamped", both readers return exactly what HEAD's code returns.
* Plants: stamp_unchecked (I1, I2, I4), allmember (I1, I3), closes (I1, I3) and
  seam_stamps (I6) each RED on every seed; the twin GREEN.

## 5. Measured on our own stores (D)

The gate's live leg, as_of 2026-10-26, the live ibkr book (13 instruments; ISUS has no
cache and is absent under both policies, as before):

* Every member's reader: CHFSGD 23 quarters OFFSET (1,589 returns moved), CHFZAR 22 OFFSET
  (1,490); every equity and LSE/SW/KO member ALIGNED where measured, OFFSET in none. Every
  quarter before a member's 1h file is held: the correlations now rest on about six years
  (from 2020-10) rather than ten.
* 55 pairs, every one above 60 returns (n 809 to 1,505); none reads 1.0 by absence.
* The crosses against the equities they hedge, stamped -> reader: CHFZAR-AMD -0.006 ->
  -0.224, CHFZAR-AIQUY -0.009 -> -0.199, CHFZAR-PSO +0.097 -> -0.159, CHFSGD-AMD -0.002 ->
  -0.090, CHFSGD-CHFZAR +0.534 -> +0.595. Equity pairs move too, from the shorter window
  and the per-pair stress set (CHRW-MCK +0.247 -> +0.118, AIQUY-DPLM +0.507 -> +0.263).
* The asynchronous members move most: 009150.KO-CHFSGD -0.061 -> +0.251. A Korean day ends
  06:30 UTC and an FX day 21:00 UTC; on trading days the pair shares about 9.5 hours of
  window. Neither join is exact there (§7).
* Step 3's census over every cached FX daily series with a seam: the verdict is unchanged on
  all three (CHFMXN REFUSED:unexplained, MXNZAR REFUSED:resolution, USDMXN
  REFUSED:unexplained); the one stamped triangulation (CHFMXN 2011, still refused after it)
  is not run under the reader, its quarter unchecked.

## 6. Reconciliation — code, vault, research

* Code: both consumers now call `series_clock`; the one-word reverts
  `RISK_JOIN_POLICY` and `FX_JOIN_POLICY` restore HEAD's behaviour exactly (I7).
* Vault: CL-416's cell asked which dates; the ruling answered option (1); this build
  is option (1) and nothing else (no candle, no per-member rule).
* Research: Hayashi-Yoshida's point, read on daily bars, is that each pair is read on
  its own overlap; the all-member intersection is the opposite and was refused.

**Agreement:** the literature (A), the four-arm simulation (D, prod-49) and this
gate's worlds (D) agree that the stamped join understates a day-late member's
correlation and that the reader's checked dates read it without error where they
read it at all; they disagree on nothing. What they leave open is how much the live
book measures: see §5 and §7.

## 7. Limits (stated, each tagged in the addendum)

* Every date before a member's 1h file is held, for every member, including equities
  whose clock was never in question: the sizer's correlations now rest on about six
  years, not ten. This is the ruling's trade ("fewer dates and none wrong").
* A whole-day relabel leaves the 2-3 hour gap of a 00:00 UTC close (CL-410, J2); the
  candle that would remove it is not adopted, by the ruling.
* A pair below 60 returns reads 1.0 in `size_book`, the conservative direction.
* A venue whose day ends far from another's (Korea 06:30 UTC, FX 21:00 UTC) is paired by
  trading day and shares only part of a window; prod-49's simulation measured such a
  member on 0-1 of 200 cells. The ruling reads trading days.
* What it does to the sizing, MEASURED rather than argued (a scratch run of `size_book`
  on the live book's risk inputs, gross and cost held fixed so only the risk solve moves;
  the deployed sizes also pass the economics): `size_book` floors every correlation at
  zero, so the negative cross-equity readings CANNOT raise the crosses' weights, and they
  fall slightly — CHFSGD 0.3672 -> 0.3371, CHFZAR 0.1536 -> 0.1521 — because their
  positive readings rose (CHFSGD-CHFZAR, 009150.KO-CHFSGD); the equities rise by 0.4 to
  0.9 points each; gross <= 1 binds under both. CL-416's evidence cell argued the
  opposite direction (fixing it "RAISES their weights"); that argument did not read the
  floor, and the measurement replaces it.
