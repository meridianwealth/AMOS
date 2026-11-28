# CL-476 fill convention — pre-registration

*Written 2026-11-02 by session adaptive-apex-oneclick-prod-f7 BEFORE any run of
`scripts/mc_cl476_fill_convention.py`. Its sha1 is declared in
`prereg_sha1.txt` beside it, and the gate refuses to run on any other text.
An amendment is a NEW dated section appended below, with its own reason, and a
new sha1. It is never an edit.*

## 1. The question

Which fill should the creation judge price a decision at, so that a pass
means a strategy the live path can execute? And when the executable fill
cannot be priced from a series' own columns, which proxy should stand in?

## 2. The worlds (hourly latent price, daily decisions)

Each world is `DAYS = 252 + 1500` days of 24 hourly log-price steps, hourly
sigma `0.01 / sqrt(24)` (a 1% daily vol, chosen a priori). Each world adds one
component to a random walk:

| world | component | executable edge, by construction |
|---|---|---|
| W-NULL | none | none |
| W-TREND | daily drift, AR(1), half-life 60 days | yes, on both venue classes |
| W-REV-SLOW | hourly OU, half-life 72 h | yes, on both venue classes |
| W-REV-FAST | hourly OU, half-life 6 h | continuous: yes; session: decided by the reference run |
| W-CLOSE-NOISE | observed CLOSE = latent x exp(e), e iid, reverting before +1h and before the next open | none |

The magnitudes are set in the gate's constants with their basis. TRUTH is
not assumed. For each (world, venue class), one REFERENCE run of
`REF_DAYS = 20000` days under the venue's executable fill gives the
executable Sharpe. EDGE if it reads above 0.30 annualised, NONE if its
absolute value is below 0.10, AMBIGUOUS otherwise. An ambiguous cell is
reported and scored by nothing.

Venue classes: CONTINUOUS (every hour trades; the executable fill is the
close plus one hour, `LATENCY_H = 1`) and SESSION (7 trading hours; the
executable fill is the next session's open, CL-479's live path).

Rules: `stretch_reversion` {N 20, k 2.0} in every world but W-TREND, and
`breakout` {N 20, M 10} in W-TREND. Each is the judge's own `rs.SINGLE`
function. Cost is 5 bps a round trip, the same under every convention.

## 3. The judges

- J-SAME: same-close (the judge today)
- J-NEXT-CLOSE: next close (the paper twin today)
- J-EXEC: the venue's executable fill
- J-PROXY-SAME and J-PROXY-NEXT-CLOSE: the fallback question

A judge PASSES a world when the one-sided t of its mean net return over the
1500 post-warmup days exceeds 1.96.

## 4. Invariants (GREEN requires every one, on every seed)

- I1 TWIN: `fill_convention.convention_returns` under SAME_CLOSE equals
  `rs.single_returns` float for float on the simulated series.
- I2 SIZE: J-EXEC's false-pass rate on NONE cells has a binomial 95% upper
  bound at or below 0.10.
- I3 DETECTION: on W-CLOSE-NOISE worlds where J-SAME passes, `sensitivity`
  reads SENSITIVE on at least 80% (when there are at least 10 such worlds;
  else the invariant reads UNMEASURED and FAILS).
- I4 QUIET TWIN: on W-TREND, `sensitivity` reads ROBUST on at least 90%.
- I5 OPEN CLOCK: a continuous series whose open is the same row's close (the
  vendor FX crosses' shape) reads MISALIGNED in every year. The same series
  with the open set to the previous close reads ALIGNED in every year.
- I6 DETERMINISM: the same seed twice gives byte-identical JSON.

## 5. Plants (each must break the invariant it names)

- P-noturncost: `convention_returns` drops the turn's cost. Breaks I1.
- P-same-as-exec: J-EXEC uses SAME_CLOSE. Breaks I2 on W-CLOSE-NOISE.
- P-blind: the materiality line is infinite. Breaks I3.
- P-noclock: `open_clock` returns ALIGNED for every year. Breaks I5.

## 6. Decision mode (reported for the ruling, gates nothing)

For each venue class:

1. The false-pass rate (NONE cells) and the miss rate (EDGE cells) of
   J-SAME, J-NEXT-CLOSE and J-EXEC.
2. THE FALLBACK RULE, fixed now: the proxy with the lower total error
   (false-pass rate plus miss rate, equal weight) is recommended for the
   class, if its advantage exceeds twice the Monte Carlo standard error of
   the difference. Otherwise the more CONSERVATIVE proxy, NEXT_CLOSE, is
   recommended by this tie rule.

## 7. Seeds

fixed: 20261102, 476, 7. fresh: 1102476, declared here before any run.

## Amendment 1 — 2026-11-02, before any scored run

**Found by:** one smoke run (seed 7, 12 worlds a cell) and a calibration of
the REFERENCE Sharpes alone. Constants were chosen from the reference truth
only, never from the judges' decision rates. The smoke run's decision lines
were printed, and they are discarded: 12 worlds a cell resolve nothing.

1. `REF_DAYS` changes from 20,000 to **200,000**. At 20,000 days the
   reference Sharpe's own standard error is about sqrt(252/20000) = 0.11,
   larger than the NONE line of 0.10. The seed-7 session null world read
   AMBIGUOUS from that alone. At 200,000 days the error is about 0.035, and
   two null references read within ±0.015.
2. World magnitudes, so that every cell's truth reads EDGE or NONE, never
   AMBIGUOUS. Reference executable Sharpe (continuous / session) on seed 5
   at 60,000 to 200,000 days:
   - `TREND_SD` 0.0012 → **0.003**: 0.56 / 0.35 → 2.20 / 1.74
   - `SLOW_SD` 0.015 → **0.03**: 0.61 / 0.53 → 1.35 / 1.13
   - W-REV-FAST half-life 6 h → **3 h**, `FAST_SD` 0.008 → **0.016**:
     0.48 / 0.04 → 1.08 / 0.002. The session cell becomes NONE by
     measurement, not assumption. At 6 h it read 0.18 at 0.016, which is
     AMBIGUOUS and would have been scored by nothing, losing the very cell
     the ruling turns on.
   - `NOISE_SD` 0.006 → **0.015**. This is a POWER level for I3, not a
     realism claim. At 0.006 the same-close reference already reads 0.37
     against an executable -0.05 (continuous), but too few 1,500-day worlds
     falsely pass for I3's denominator of at least 10. That shortage is
     itself the finding at a realistic level: a fictitious close-noise edge
     rarely passes at daily bars. It agrees with the 2026-10-08 bounce
     Monte Carlo (`artifacts/data_requirements_2026-10-08/bar_latency_mc.json`:
     at 1440-minute bars, stretch false passes 0.02-0.08 under either fill).

Everything else in §1-§7 stands.

## Amendment 2 — 2026-11-02, after run 1 (`run.json`, GREEN), before run 2

**Found by running, not by reading.** Run 1's LIVE leg read the three FX
crosses' stretch passes at the same Sharpe under all three conventions
(-2.91, -2.91, -2.91). The cause is in the mechanism, not the world.
`sensitivity` intersected the holdout dates across conventions. A next-open
fill refused on every HELD bar of a misaligned open-clock year therefore cut
the common window down to the FLAT bars, and every convention was scored on
cost-only days. The Monte Carlo could not see it: its fills are never None
except on the last bar. The fix: a convention unpriced on any holdout bar
other than the last is ABSENT, named with the count. It is never intersected.

1. **I7 (new):** the deterministic plant of `tests/test_fill_convention.py`
   `test_a_convention_unpriced_on_held_bars_is_absent_never_a_shrunk_window`,
   re-run inside the gate. The held-bar-voided convention must read absent,
   and the judged convention must keep every holdout bar.
2. **P-shrink (new plant):** `sensitivity` with the old intersection. It must
   break I7.
3. **Reporting only:** the pass rate of each judge per (world, venue), so the
   decision can be read by mechanism. A judge's error on W-CLOSE-NOISE at the
   amendment-1 POWER level is not a realistic rate, and the decision must
   not rest on it alone.
4. Run 2 writes `run_a2.json`. Run 1's `run.json` stays as the record it
   was. Its decision mode is unaffected (the simulated fills are never None
   on a held bar); its live leg is superseded.

Everything else stands.

## Amendment 3 — 2026-11-02, after the ruling (ledger addendum 1019), before run 3

**Why.** Hussain ruled option (1), R-CL476-1. The BUILT judge does not price
a whole series at one convention, which is what runs 1 and 2 measured. It
prices bar by bar: each decision fills inside the next bar at the venue's
fill, or at the next close where the series cannot price that. Its returns
are DATED BY THE MARKET BAR (the position from two bars back holds to the
fill, the one from one bar back from it), not by the decision. The shipped
path is `run_specifications.single_returns` handed a
`fill_convention.FillPlan`. A design that wins on the research primitive is
re-measured through the code that ships, before it is trusted (memory:
simulate on the shipped path).

1. **J-PLAN (new judge):** each world's executable fill, built by
   `plan_fills` itself (session: opens; continuous: hourly closes keyed by
   their close instant, the bar's close instant, latency `LATENCY_H` hours),
   scored through `single_returns(..., fills=...)`, same t-line.
2. **J-PLAN-MIX (new judge):** the same plan, with the FIRST HALF of the
   post-warmup bars at the next-close fallback (no opens or no hourly bars
   there), so every world carries a seam.
3. **I8 (new): the shipped path agrees with the research judge.** Per venue,
   the share of cells where J-PLAN and J-EXEC disagree is at most 0.05.
   CHOSEN A PRIORI: the two differ only in the date a return is filed under
   and the bar a turn's cost lands on, so they should disagree only at the
   t-line's edge.
4. **I9 (new): a seam creates no edge.** Per venue, the Wilson 95% upper
   bound of J-PLAN-MIX's false-pass rate on NONE worlds is at most 0.10,
   I2's own line.
5. **I10 (new): causality on the shipped path.** On the first three worlds
   of every (world, venue), every close, open and hourly price after bar K
   (K = the holdout start) is moved by a factor of 1.3. J-PLAN's returns on
   bars up to K must be identical.
6. **P-peek (new plant):** every plan's fill replaced by the close of the bar
   AFTER the one it must lie in. It must break I10.
7. **Decision mode: unchanged.** The ruling is given. Run 3 re-runs every
   earlier invariant and plant, and writes `run_a3.json`. `run.json` and
   `run_a2.json` stay as the records they were.

Everything else stands.
