# Pre-registration — break-test of R-CL243-2 (SEAM_MIN_BARS = 3)

Written 2026-10-14 BEFORE any sweep was run. Nothing below is edited after a run;
any later change is appended as a dated addendum.

## What the constant does (read from code, `adaptive_apex/series/split_adjust.py`)
`SEAM_MIN_BARS` is the minimum of (bars before, bars after) the seam reading
(`witness_shift_at_seam`) must pool before its shift is used. It is consulted only
where the primary witness returns None. The before side pools up to 5 witnessed
days of bars (dozens), so in practice the constant binds on the AFTER side: the
bars from the matched bar on, on days the daily witness already has. It therefore
binds only on a THIN first session (OTC ADR with 1-3 hourly prints, halt, early
close) or when the intraday cache holds only part of the first witnessed session.

## Values swept
{1, 2, 3, 4, 5, 7, 10}. Monkeypatched in-process only.

## Data
1. REAL: `scripts/measure_cl243_split_window.py`'s `measure()` over every cached
   1h/15m `.US` series with vendor records, read-only, lags 0/1/2, imported and
   run with the constant patched. Plus the real day-1 after-side bar-count
   distribution (how often the constant could bind at all).
2. PLANTED (A): the gate's own `part_s7` (seed 20261013 and 71) with the constant
   patched — full sessions only.
3. PLANTED (B, my attack worlds), seed 20261014 and 20261015: the gate's
   `_world` intraday generator (7 bars/day), ratios {0.5, 1.128, 1.25, 2, 5, 10},
   sigma {0.005,0.01,0.02,0.04}, 6 reps, RAW and ADJ, witness lag 0, read as of
   n = 1..6 sessions, where the FIRST post-split session is THIN: only m in
   {1,2,3,4,7} of its 7 bars exist (others removed — a halt / thin OTC day), and
   c in {0,1,2} of the first-session after-bars carry the STALE pre-split price
   (c <= m). Also a thin-day variant where the seam day keeps m bars but the
   last kept bar is stale.

## Metrics (per value, per data set)
* ERR_RAW_JUMP: RAW world/record whose reference (full series) verdict is APPLIED,
  read as of a day where it is served with the raw jump (not APPLIED-at-ref-bar-exact
  and not PENDING-cut-before-ref-bar). Real: `RAW_JUMP` record-days.
* ERR_WRONG_ADJ: a raw split read ALREADY_ADJUSTED (planted and real), and an ADJ
  world applied/changed, and real corruptions (applied at another bar / applied
  where full series does not).
* ERR = ERR_RAW_JUMP + ERR_WRONG_ADJ (all count as served-wrong).
* DELAY: record-days (real) / rows (planted, lag 0) where a split the full series
  applies is PENDING (held) — i.e. the serving delay. Also mean first-applied day.

## Refutation rule (fixed in advance)
R-CL243-2 is REFUTED if EITHER:
 (R1) some value v != 3 in the set has ERR(v) <= ERR(3) AND DELAY(v) <= DELAY(3)
      with at least one strict, summed over real lags 0-2 AND over planted B
      (both data sets must agree; a strict improvement on one and a tie on the
      other counts), or
 (R2) value 3 admits a served-wrong error (ERR_RAW_JUMP or ERR_WRONG_ADJ) in some
      world/record where BOTH neighbours 2 and 4 do not.
It HOLDS WITH LIMIT if not refuted but 3 has nonzero ERR in planted B that a
larger value (e.g. 4 or 5) removes at a delay cost — the limit is then the
contamination count it survives, stated.
It HOLDS if neither: 3 is on the Pareto front and admits nothing its neighbours refuse.

The "a priori from the median's breakdown" claim is tested directly: with m=3 and
c=1 the median must not move (no ERR); with m=3 and c=2 it is expected to be
broken — the question is whether that produces a served-wrong verdict or a hold.
