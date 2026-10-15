# F77 break-test — pre-registration (written 2026-10-14, BEFORE any run)

Subject: R-F77-1, R-F77-3, R-F77-4 (second clause, STALE_DAYS) as ruled in
research/R-F77-breadth-record-schedule.md. Code read: tools/breadth.py,
adaptive_apex/health/breadth_schedule.py, scripts/mc_f77_breadth_schedule.py,
adaptive_apex/research/breadth_admission.py (never_fall, paired, representative_rank).

Fact read before registering, which shapes the metrics: `never_fall` is PAIRED ON
TODAY'S WINDOW — it compares the previous record's MEMBERSHIP with today's
membership on the same bars. The baseline record contributes only its membership
list; its stored effective-rank level is never compared. So a record's spacing
matters only through how much membership change accumulates between records, and
a "fall" is a membership act.

Seeds: 11, 7, 20261014 (the gate's), plus 1..N for world draws inside each seed.

## R-F77-1 — anchored anniversaries vs 365 days chained from the newest

Worlds (night-by-night, the real `breadth_schedule.status` for anchored; the gate's
own chained status for chained): the gate's `measured` and `stressed` models, 200
worlds x 30 years per seed; plus a `late-take` world: measured, with ONE outage of
L in {10, 30, 60, 120} days starting on the year-1 anniversary.

Outcome metrics (none restates "records fall in their own anchored period"):
* M1 DRIFT: days between the k-th record and the anchor's k-th calendar anniversary,
  at k = 10 and k = 30 (median, p99, max).
* M2 COUNT: scheduled records dated before anchor + N years, N = 10, 30 (a reader's
  "one a year" expects N, counting the anchor as year 0 -> N records incl. anchor).
* M3 SPACING: longest and shortest gap between consecutive records (days); share of
  gaps < 335 days and > 395 days.
* M4 DECISION: a membership decline at a constant rate r per year (r in 0, 0.05,
  0.10, 0.13, 0.20, 0.30); the comparison over a gap g reads
  delta = -r*g/365.25 + N(0, 0.0807) (the gate's paired sd, derived from the first
  record) and FALLs below -max(1.645*0.0807, 0.10) = -0.1327. Hidden-FALL rate:
  share of comparisons with r >= 0.1327 (a per-YEAR decline over R5's bar) that do
  not FALL; fake-FALL rate: share of comparisons with r < 0.1327 that FALL.
* M5 DELAY: a decline at r = 0.30/yr beginning on a uniformly random day; days to the
  first FALL.

Refutation rule (chosen a priori): R-F77-1 is REFUTED if chained is no worse than
anchored on BOTH M1 (p99 drift at 30 years) and M2 in the stressed world (anchoring
buys nothing), or if anchored's hidden-FALL or fake-FALL rate is worse than
chained's by >= 5 percentage points at any r in any world. It HOLDS WITH LIMIT if
anchored wins M1/M2 but is worse on M4 by 2-5 pp, or its shortest gap p1 is < 300
days. Otherwise HOLDS. Basis of 5 pp: over 30 yearly decisions it is 1.5 wrong
decisions — the smallest difference a reader of the record would act on (a priori).

## R-F77-3 — an off-schedule record is never a never-fall baseline

Worlds use the REAL `breadth_admission` functions on the REAL reference streams
(the five CL-18 series, cut strictly before 2026-10-13, as the first record was),
families = the record's hunted book plus PRE_CAP. A year is 12 monthly membership
steps from the year-start membership M0 to M12:
* SALAMI: an operator drops one family a month, choosing each month the drop with
  the SMALLEST one-step fall (greedy, adversarial), until the year total breaches.
* CHURN: an honest random swap a month (drop one member, add one non-member).
* NULL: monthly swaps between near-duplicate families (|corr| >= 0.9) or no change.
* DIP: a diverse family is dropped in month 3 and re-added in month 9.
Ground truth per series: the year act's representative delta (M0 -> M12, point
estimate on the window) < -0.10 (R5's own sd/floor) = TRUE FALL; otherwise HOLDS.
Policies: A (ruled) — every record, scheduled or not, compares with M0; the year's
reading is the scheduled M12 comparison. B (alternative) — each record compares with
the newest record of any kind (monthly). B-timed — the operator takes an off-schedule
record right after each step.
Outcome metrics: hidden-FALL rate (TRUE FALL, the scheduled reading HOLDS and no
record in the year read FALL), fake-FALL rate (TRUE HOLDS, any record read FALL), and
for A the month of first detection.
Refutation rule (a priori): REFUTED if B's hidden-FALL rate is within 2 pp of A's in
SALAMI and CHURN (the exclusion buys nothing), or if A's fake-FALL rate exceeds B's by
>= 5 pp in NULL or DIP. HOLDS otherwise; HOLDS WITH LIMIT if A carries a cost B does
not (e.g. DIP raises a FALL on an intra-year record that later recovers).

## R-F77-4 (second clause) — refuse a reference series > STALE_DAYS (7) stale

Data, read-only: every `*_daily.csv` in data/cache, and the five reference series
through the record's own reader (`_cached_series`, which prefers *_ohlcv.csv).
* CALENDAR STALENESS: for every calendar night D 2016-01-01 .. 2026-10-13,
  gap(D) = D - (newest bar dated strictly before D). Per exchange class (US, CC,
  FOREX, HK, KO, TO, AU, LSE, SW, ...) and per reference series: P(gap > k) for
  k in {3, 5, 7, 10, 14}, the max gap and its dates. Separately on RECORD NIGHTS:
  the anniversaries of 2026-10-13 and the 30 catch-up nights after each.
* REFRESH STALENESS: today's cross-section — each cached daily series' last bar vs
  2026-10-14 (one day only; no history of refresh lag exists that I know of).
* ADMITTED ERROR: on the real reference streams, |ER(cut at D-k) - ER(cut at D)| for
  k in {3, 5, 7, 10, 14, 30, 42, 365} at several record nights D, using the record's
  own measure (effective rank on the prepared window).
* CL-259: does k = 7 refuse AMD (ends 2026-09-01) and BTC (2026-09-02) on 2026-10-13
  and on 2027-10-13?
Refutation rule (a priori): STALE_DAYS = 7 is REFUTED if it refuses a HEALTHY
reference series on any record night in 2016-2026 (calendar staleness only), or if
the admitted error at k = 7 exceeds half R5's sd (0.05) on any series while a smaller
k refuses no healthy reference series. HOLDS WITH LIMIT if it refuses healthy series
in an exchange class that is not yet a reference series on >= 1% of nights (a limit
if the reference set ever widens), or if the admitted-error metric shows the
threshold is not what protects the record (i.e. errors are negligible for all k up
to 30 and only gross freezes matter).
