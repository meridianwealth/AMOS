# R-CL410 — which clock a daily file is on, period by period, and a join that respects it

Session adaptive-apex-oneclick-prod-8a, 2026-10-27. F14 `VENDOR-FETCH-AND-TIME`, fault
CL-410 (logged by prod-49 while folding F02 / CL-396). Pre-registration:
`artifacts/mc_cl410_series_clock/preregistration.md` with ten dated amendments, the
governing SHA-1 first in `prereg_sha1.txt`. Gate: `scripts/mc_cl410_series_clock.py`.
Library: `adaptive_apex/series/series_clock.py`. Tests: `tests/test_cl410_series_clock.py`.

## Gap (R3, named before the build)

The row: *"For 42 of 152 FX crosses and 9 of 237 crypto series, the SAME instrument's
daily file and intraday file disagree by one day ... and nothing records which clock a
series is on."* What the estate did in its absence: every reader that joins two
instruments' daily series by date pairs the vendor's stamps as they are. Measured on
the cache, 2026-10-27, on the dates since 2021: **CHFZAR against its own USD leg
ZARUSD reads 0.002 joined that way, and -0.797 on the two 1h files compounded on one
day** (CHFZAR-USDZAR 0.800 / -0.005; EURZAR-USDZAR 0.827 / -0.002).

What the mechanism does that no check requires: it reads EVERY period rather than one
window, names the anchor and the ruled close each verdict stands on, returns the dates
it holds so a caller can count what its answer does not stand on, and keys its reading
on the files' content so a vendor restatement is a new reading.

## 1. Station 1 — the row re-verified, and restated three times

`scripts/measure_series_clock.py` reproduces the row's tally exactly (FX 107 / 39 / 3 /
3; crypto 204 / 5 / 4 / 24). Three of its readings do not survive:

1. **The offset is in the vendor's DAILY file, and only from 2010Q4.** Triangulating
   each cross from its two USD legs, the cross's 1h file agrees at lag 0 (CHFZAR
   0.987 against the legs' 1h, 0.957 against the legs' daily) and its daily file is the
   outlier. Year by year against the triangulation, CHFZAR, CHFSGD, EURZAR and GBPZAR
   read lag 0 every year to 2010 and lag -1 every year from 2011; by quarter the change
   is 2010Q3 (MIXED) / 2010Q4 (OFFSET). Ledger addendum 818 measured the same close
   time from the vendor's own minutes (crosses close at 00:00 UTC on the date itself).
   **A single lag per symbol is wrong for every year it does not cover**, and two
   series changed clock inside the 1h window: EURCHF went back to ALIGNED in 2026Q1, and
   **EURUSD, a major and a triangulation leg, read OFFSET 2020Q4-2022Q3 (r -1 0.96-0.98)
   and ALIGNED from 2022Q4 (0.988)** — the row's whole-window argmax reads 0 there.
2. **None of the 9 crypto "offsets" and none of the 7 "+1 lags" is a clock.** Every lag
   reads near zero (UNI-USD.CC -0.028 / -0.004 / 0.003; JPYCHF 0.002 / 0.002 / 0.039):
   the two files describe unrelated returns, and the script took the largest noise.
   Logged as **CL-415** (F03, K05). REQ-USD reads 0.50 / 0.46: a mixture.
3. **The cross-asset panel is not exposed.** It reads S&P members and FRED only, all
   aligned. The exposed joiners, from a census of every cross-instrument date join in
   `adaptive_apex/` and `scripts/` (28 sites): g4's held book (S-BG-7685 runs on CHFZAR;
   recorded, gates nothing), and two DECISION paths — ERC sizing
   (`testing/capital_framework.instrument_risk`) and the seam repair's FX triangulation
   (`series/seam_repair.repair` step 3). Logged as **CL-416** (F14, K11, Needs a ruling).

Weekday counts do not separate the clocks (the row's own finding, confirmed).

## 2. Sources, graded

| Grade | Source | What it says (quoted where read from text) | What it shapes |
|---|---|---|---|
| A | Lo & MacKinlay, NBER WP 2960 (1989), J. Econometrics 45 (1990) | p.1: ignoring non-synchronicity "can result in substantially biased inferences"; a lagged response "induces spurious cross-autocorrelation between the closing prices" | the mechanism: a stale close moves covariance from lag 0 into lag 1 |
| A | Burns, Engle & Mezrich, J. Derivatives (1998) | p.1 "correlations are understated"; p.9 S&P-Nikkei ".146 in daily data ... .298 synchronized"; p.3 synchronising "simply reassign[s] a portion of the ... returns to today rather than tomorrow"; p.12 weekly data "reduce these biases, though not to zero" | the size; the LIMIT that a whole-day relabel leaves a partial-day gap; step 4b |
| A | Hoffmann, Rosenbaum & Yoshida, Bernoulli 19(2) (2013) | p.10: the lead-lag estimator maximises the contrast "over the finite grid"; "if rho is too small ... maximizing \|U_n\| does not locate the true value" | an UNRELATED verdict before any lag; the argmax needs its own test |
| A | Steiger, Psych. Bulletin 87(2) (1980) | eq. (3) psi for two correlations sharing an index; eq. (14) Z1* = (N-3)^0.5 (z_jk - z_jh)(2 - 2 s)^-0.5; p.247 usable "with confidence when sample size exceeds 20" | step 4's statistic, exactly |
| A | García-Pérez, Brit. J. Math. Stat. Psych. (2024), abstract read | "none of them was robust across all forms of non-normality" | I8: the test's size measured on t(4) GARCH, not assumed |
| A | Forbes & Rigobon, NBER WP 7267 (1999) | p.20 "average two-day returns to control for the fact that markets ... are not open during the same hours" | the CONTRARY arm J4 |
| A | Bai & Perron, MIT WP 95-17 / Econometrica (1998), abstract read | break fractions estimated "at rate T" | calendar quarters are a choice; the head/tail windows locate an edge break without estimating it |
| B | LSEG developer forum, LSEG staff (LSEG sells the data) | the close is the "last available tick prior to 5 PM New York time"; the next tick opens the next day | the 17:00 New York day, labelled by its end — the ruled FX day (addendum 768) |
| B | EODHD API documentation (EODHD sells the data) | FX "last bar is the current UTC day"; data aggregated "over 100+ sources ... via VWAP" | no documented FX cut-time: the clock must be measured, and can change |
| C | QuantConnect forum, staff/AI answer | OANDA daily bars "timestamped with an end-time of 00:00:00 UTC" | shapes nothing |

CITED AND NOT QUOTED, shaping nothing: Scholes & Williams (1977), Dimson (1979), Martens
& Poon (2001), Meng, Rosenthal & Rubin (1992) and Zou (2007) beyond their abstracts.
Dimson's lead-lag sum is run as arm J3 because it is a one-line computation, not
because its source was read.

## 3. Measured on our own stores (D)

* The reader over the whole cache (live leg of the gate, 916 symbols with a 1h or a
  triangulable daily file): the verdict per class and the quarters UNMEASURED by the
  floor are in the gate's live record; FX OFFSET quarters 2,088 across 60 symbols.
* **Ruled-close anchor (amendment 7):** a UTC-day anchor read 15 `.AU` quarters
  OFFSET(-1) — the ASX session opens 23:00 UTC in Australian summer — and `align` would
  have moved aligned AU dates a day wrongly; prod-49 measured the same independently
  (ASX median r 0.646 at a UTC-midnight window, 0.985 at 07:00 UTC). With the anchor's
  day ending at the venue's ruled close, all ten `.AU` symbols read ALIGNED, OFFSET in
  no quarter.
* **The floor (amendment 2):** a winter quarter of a cross forms 52-56 pairs at lag -1
  (no Sunday 1h bar in US winter); g4's floor of 60 left every winter quarter
  unmeasured. N_MIN is 40, the estate's floor for this question
  (`series/fx_vendor_compare.MIN_DAYS`).
* **Dominance (amendment 5), what it refuses on real data before choosing it:** applied
  to every verdict it would hold 878 of 10,462 aligned FX quarters (8.4%) for no gain;
  scoped to verdicts that ACT it holds 196 of 2,070 FX OFFSET quarters (9.5%) instead of
  moving them on a weak reading.
* **Triangulation against intraday where both measure:** agree on 2,077 of 2,079
  quarters. The drop of amendment 8 stands: that agreement is measured where the legs'
  clocks are known, and the triangulation anchor was only ever used where they are not.
* **Sizing (the ruling's evidence, CL-416), and a defect of this session's own
  first reading.** With EVERY cross date shifted one day back (a whole-series shift,
  no holds; a scratch probe), `instrument_risk` on the live ibkr book (as_of
  2026-10-26) moves CHFZAR-AIQUY -0.009 -> -0.286, CHFZAR-AMD -0.006 -> -0.226,
  CHFZAR-PSO +0.097 -> -0.192, CHFSGD-CHFZAR +0.534 -> +0.594. Through the reader it is
  not decision-ready: the gate's first live leg aligned CLOSES, and a held quarter then
  became one return spanning it (AMD-CHFSGD read +0.53 for -0.07) — `align`'s contract
  now says a correlation consumer aligns RETURNS. Aligned as returns, the held quarters
  (MXNZAR is held in most, CL-308's unit steps) cut the all-member date intersection
  from 2,269 dates to 148, starting 2025-06-30, and on 148 dates with a stress subset
  of about 15 both columns are noise. So adopting the reader for sizing is not only a
  ruling on which dates (CL-416) but also needs a per-pair intersection, or the own
  17:00 New York candle; ~~the gate's live record carries both tables.~~ *(struck 2026-10-28, see the dated note at the end)*

## 4. Simulated (pre-registered; the deciding run is seed 271027)

`scripts/mc_cl410_series_clock.py`: hourly t(4) GARCH paths with a U-shaped intraday
volatility, two assets at correlation rho, twelve scenarios (aligned, a 16:00 New York
close, the 00:00 UTC offset, a mid-history break, a half-day clock, unrelated files,
autocorrelation, a split, thin quarters, a tied null, a circular triangulation, an
ASX-like session), arms K0 (the row's rule) / K1 (years) / K2 (the build) and joins
J0-J4, eleven invariants, five plants and a twin; 200 worlds per scenario.

**The pre-registration was amended ten times before the build it decides ran, and the
amendments are the finding** (each names whose defect it was): two derivation slips in
the dominance rule (amendments 3-5), three false or mis-stated invariants of the gate
(I3, I4's strict form, I5's exact form), one floor borrowed from another quantity
(amendment 2), the anchor's day (amendment 7), and a triangulation anchor that cannot be
made honest, DROPPED (amendment 8). Seeds 7, 20261027 and 410 ran RED at full size under
amendment 7's build, with the same three failures each (I4, I4b, I9); their records are
under `seen_runs/`. Seed 271027 was fixed in amendment 9 before amendment 8's build ran
on any seed.

**RESULT, deciding seed 271027 (amendment 10's build, 200 worlds per scenario): RED on
I4b alone.** Every other invariant holds on all four seeds (271027 fresh; 7, 20261027,
410 seen): no false move on aligned worlds (I1 0.13%, bound 0.5%), power 99.86% (I2),
UNRELATED 99.97% with no offset (I3), wrong moves 0.10% of moved dates and no break
quarter moved whole (I4), the join beats the naive and the one-lag joins (I5: RMSE J0
0.358, J1 0.126, J2 0.040) and is exact on aligned worlds, the contrary arms do no better
(I6: J3 0.054, J4 0.186 on offset and break worlds), Steiger's size on the tied null 0
of 607 at ALPHA 0.001 (I8), no ALIGNED on the circular anchor (I9), every input
accounted (I10), the ASX-like session ALIGNED in every quarter (I11), deterministic
(I7); 5 of 5 plants RED, the twin GREEN.

**I4b fails: 4, 2, 1 and 2 break quarters of 200 read ALIGNED with 15 or more
post-break DATES.** In every case those dates form only 11-15 PAIRS with the anchor at
the minority lag (an offset file's summer weekend rows pair with nothing), below the
M_MIN pairs any window needs to read a lag: the reader's resolution, not a rule that a
further constant would honestly fix. The failure is in the STATUS-QUO direction — the
dates stay on the vendor's stamp, as today; none is moved wrongly. The check is NOT
redefined to count pairs after a fresh seed failed it; the verdict stands RED and the
residual is a stated limit (§6). Sensitivity (deciding nothing): R_MIN 0.4 / 0.6 and
ALPHA 0.01 change no invariant's verdict; the year unit (K1) holds 18% of break-world
periods against the quarter's 3.75%. J2's residual attenuation on S-OFF is 0.922 of rho
(the partial-day gap).

## 5. Reconciliation — code, vault, research

* **Code vs vault:** the vault ruled the FX day (17:00 New York, addendum 768) and the
  trust time of a vendor FX bar (00:00 UTC next day, R-F14-1, addendum 818); no code
  read either to decide which DATE a bar belongs to. The reader uses both owners as they
  stand and re-derives neither.
* **Vault vs data:** addendum 818 said the crosses close at 00:00 UTC "in 2026" and "in
  2016 the clocks were different again"; the per-quarter reading locates the change at
  2010Q4 and finds two more (EURCHF 2026Q1, EURUSD 2022Q4) — consistent, and more exact.
* **Research vs design:** Burns, Engle & Mezrich synchronise rather than relabel; a
  whole-day relabel leaves the 2-3 hour gap between a 00:00 UTC close and a 17:00 New
  York day (the gate reports J2's attenuation on S-OFF). The estate's own 17:00 New York
  candle (`series/fx_candle.py`, CL-327) removes it; WHICH series a reader takes is
  Hussain's open ruling (addendum 818) and CL-416's, not this build's.
* **The contrary** (Forbes & Rigobon's two-day returns, J4; Dimson's sum, J3) needs no
  relabel, but yields a coefficient, not a dated series: g4's tail correlation and ERC
  sizing both need aligned OBSERVATIONS. I6 requires J2 to be no worse than either by
  more than 0.02 RMSE; on the quick runs J2 beat both on S-OFF and S-BREAK.

**Agreement:** the three legs agree on the mechanism and its size — the literature (A)
says asynchrony understates correlation, sometimes by half; our own cache shows a
traded cross reading 0.002 against its own leg whose true correlation is -0.8; the
simulation reproduces it (J0's RMSE about 0.35 against J2's about 0.04 on offset and
break worlds). They DISAGREE on one thing and the disagreement decided a drop: the
real cache's triangulation agrees with the intraday reading on 2,077 of 2,079 quarters,
while the simulation shows a circular triangulation reads ALIGNED in about 0.14% of
quarters with no way for any reader to tell; the agreement is measured only where the
legs' clocks are known, so the anchor was dropped rather than trusted.

## 6. Limits (stated, each tagged in the addendum)

* A whole-day relabel leaves a partial-day gap (about 2-3 hours for a 00:00 UTC close
  against a 17:00 New York day); the residual attenuation is reported, not removed.
* A cross's history before its 1h file is HELD (triangulation decides nothing).
* The gate is RED on I4b: at a break inside a quarter, up to about 19 dates whose
  pairs number fewer than M_MIN are LEFT on the vendor's stamp (1-4 break quarters per
  200 worlds); wrongly moved dates are 0.10% of moved dates.
* A correlation consumer must align RETURNS: a held close breaks the close chain.
* An all-member date intersection inherits every member's holds (148 of 2,269 dates on
  the live ibkr book).
* No decision path calls `align`: ERC sizing and the seam repair are CL-416 (a ruling);
  g4 is F02 / CL-409 (prod-49).
* The reader explains no UNRELATED pair; which file is wrong is CL-415's.

*Dated correction, 2026-10-28 (session prod-8a, found answering amos-assistant on CL-416's option c):* the struck clause in §3 read as if the gate's live record carried a table for the own 17:00 New York candle. It does not. The live sizing leg in `artifacts/mc_cl410_series_clock/run_seed271027.json` has two tables, `naive_full` / `naive_same_dates` and `aligned`, and no simulation arm J0-J4 reads a candle. What IS measured is the vendor daily against a 17:00 New York day: the reader's own anchor, compounded from the series' 1h bars (not `series/fx_candle.py`'s file). The candle as the series a sizer or the seam repair would read is UNMEASURED; J2's residual attenuation (0.922 of rho on S-OFF) is the only figure bearing on the gap it would close.
