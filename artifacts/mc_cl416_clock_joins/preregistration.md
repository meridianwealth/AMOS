# CL-416 — the sizer's and the seam repair's date joins read the clock reader — PRE-REGISTRATION

Written 2026-10-28 by session adaptive-apex-oneclick-prod-8a BEFORE any code of the
build or of the gate `scripts/mc_cl416_clock_joins.py`. Its SHA-1 (LF bytes) is
declared in `prereg_sha1.txt` beside it; the gate refuses on a mismatch.

## The ruling under build (ledger addendum 967, Hussain, "yes")

`testing/capital_framework.instrument_risk`'s pairwise correlations and
`series/seam_repair.repair`'s step-3 FX triangulation read the clock reader's
CHECKED dates (`series/series_clock.align`), and HOLD a quarter the reader has not
checked — never the vendor's stamp. Per-pair intersections, never all-member. The
17:00 New York candle is not adopted for any consumer.

## The build under test

* `instrument_risk`, policy `RISK_JOIN_POLICY = "reader"` (one-word revert
  `"stamped"`, which is the code at HEAD before this build, unchanged):
  1. each member's returns are computed on its OWN rows (cleaned and windowed as
     before), then `align(returns, reading, kind="return")` puts them on trading
     days; held dates are kept by stamp;
  2. for each PAIR, the weekday dates both members carry; the pair's return at a
     common date k is each member's aligned returns compounded over
     (previous common date, k]; a k whose interval contains a held stamp of either
     member is HELD (the chain is broken there);
  3. a pair with fewer than 60 returns (the floor `instrument_risk` already used)
     carries NO correlation entry — `size_book` then reads 1.0, the conservative
     default it already applies to a missing pair;
  4. the stress subset: BOOK stress days, the dates on which the mean of the
     members' aligned weekday returns present that day (at least two) is at or below
     its `STRESS_FRACTION` quantile; a pair's stress correlation is over its own
     common dates that are book stress days (R-CL416-1, self-resolved: the ruling
     names the intersection, not the stress set);
  5. per-member volatility and worst day are unchanged: a date relabel cannot move a
     univariate statistic, and holding a member's unchecked dates there would drop
     every member without a 1h file from the book (R-CL416-2, self-resolved).
* `repair` step 3, policy `FX_JOIN_POLICY = "reader"` (revert `"stamped"`): the
  cross's two seam bars and both legs are put on trading days by their own readings;
  a seam whose cross bar or leg value is on a held date is not triangulated (it falls
  to step 5, refused for a refetch) — never repaired on the stamps.

## Worlds

A synthetic cache in a temporary folder per world (the shipped readers read it;
nothing reads the live cache in the worlds). A latent hourly log-price path per
instrument on weekday UTC hours, a one-factor model: hourly return
b_i f_h + sqrt(1 - b_i^2) e_ih, sigma 0.4% an hour, b_i drawn per world from
U(0.3, 0.9) with a random sign for the FX members. Ten years of daily bars; 1h files
for the last three years only. Members:

* E1, E2 — `.US`, daily close = the latent at the NYSE session close of the day
  (`session_calendar`), 1h bars in session;
* X1 — `.FOREX` cross, daily value = the latent at 17:00 New York of trading day D,
  stamped D for the first half of the 1h window and D + 1 (a Friday on the
  Saturday) from a break date drawn per world inside the window; 1h bars every
  weekday hour;
* X2 — `.FOREX` cross, aligned throughout, 1h every weekday hour;
* U1 — `.US`, no 1h file (every quarter UNMEASURED).

The X1 offset is a pure stamp shift with no hour gap (the 2-3 hour gap of the real
vendor's 00:00 UTC close is a stated LIMIT of CL-410, J2, and is not this gate's).

## Invariants (all must hold on every registered seed)

* **I1 exactness.** For every pair whose correlation the reader arm reports, the
  reported value equals the same estimator (step 2-4 above, implemented again in the
  gate) on the TRUE trading-day returns over the dates the gate derives from the
  planted design as checked for both members (1h coverage, minus X1's break quarter),
  to 1e-9, in at least 95% of world-pairs. (Not 100%: the reader may read a planted
  quarter MIXED by chance; each such pair is counted and named.)
* **I2 no stamp in an unchecked quarter.** No pair-return date of the reader arm lies
  in a quarter the planted design leaves unchecked for either member: 0 in all worlds.
* **I3 per-pair.** E1-E2's pair count is at least its checked overlap even though X1
  is held on the break quarter: the all-member intersection would cut it.
* **I4 unmeasured member.** U1 carries no correlation entry and its vol and worst day
  equal the stamped arm's to 1e-12.
* **I5 power.** On X1's pairs the stamped arm's error against the truth on its own
  dates exceeds 0.2 in at least 80% of worlds where |true rho| >= 0.4 (the worlds can
  show the defect the build fixes).
* **I6 seam repair.** A vendor x1000 error planted on an X1 bar inside a checked
  OFFSET quarter is REPAIRED by the reader arm with the repaired series equal to the
  truth to 1e-9 relative; the same plant in an UNMEASURED quarter is never REPAIRED
  by `fx_triangulation` (it reads REFUSED). 100% of worlds.
* **I7 revert.** With both policies `"stamped"`, `instrument_risk` and `repair`
  return exactly what HEAD's code returns on the same world (the HEAD module loaded
  from `git show`), 100% of worlds.

## Plants (each must make the gate RED; the twin, PLANT None, GREEN)

* `stamp_unchecked` — the reader arm uses the stamp for a held date;
* `allmember` — the pair dates are the all-member intersection;
* `closes` — `align` on closes, returns from the aligned closes;
* `seam_stamps` — the triangulation reads the stamps under the reader policy.

## Seeds

Registered: 20261028, 416, 4160. 20 worlds a seed. Seed 1 is the development seed
and never decides.

## Live leg (recorded, gates nothing: the decision is ruled)

`instrument_risk` on the live ibkr book at as_of 2026-10-26 under both policies:
every pair's correlation and n, every member's held tally; the step-3 census over
every cached FX daily series with a seam under both policies.

## Amendment 1 (2026-10-28, before the gate's first run; no world has been generated)

Found by reading the worlds against I5 before writing the gate: with X1 stamped D
for ten years minus half the 1h window, the stamped arm is RIGHT on about 85% of the
all-member intersection and I5 cannot fire — the worlds could not show the defect.
Changed, to the vendor's real shape (CL-410: the crosses stamped a day late from
2010Q4; EURUSD and EURCHF changed back):

* X1 is stamped D + 1 (a Friday on the Saturday) from the first bar, and D from a
  break date; the break is drawn per world as quarter start + U(30, 60) days of a
  quarter in the middle third of the 1h window, so both segments of the break quarter
  carry at least 30 days and the reader's month windows read it MIXED (the minority
  arm below a window's resolution is CL-410's ratified R-CL410-1, not this gate's).
* X1 is the cross AAABBB.FOREX of two USD legs AAAUSD.FOREX and BBBUSD.FOREX, each
  aligned throughout with its own 1h file over the window; log X1 = log A - log B, so
  step 3's triangulation has its truth. A and B are the factor-model members; X1's
  loading is the difference of theirs.
* The 1h window starts on the first day of a quarter.
* I6's seam is planted INTO the cache file the reader reads (the real case), not only
  into the series handed to `repair`.

## Amendment 2 (2026-10-28, after development seed 1 only; no registered seed has run)

Seed 1, two worlds, read I1, I3, I5 and I6 false. Each cause, named:

* GATE (I1, I3): the world ended two days into a quarter. The reader reads that
  quarter UNMEASURED by its floor (n < 40), correctly; the design called it checked.
  Every world now ends on the last day of a quarter.
* GATE (I5 had no cases): X1's loading is the difference of two independent loadings,
  so no X1 pair reached |true rho| >= 0.4. Leg B's loading is drawn from U(0, 0.2),
  so X1 carries leg A's.
* BUILD (I6): the x1000 seam planted into the file makes its own quarter's
  correlation collapse, so the reader reads that quarter UNRELATED, step 3 holds it,
  and NO seam could ever be triangulated under the reader — a capability the build
  would have removed without saying so. Step 3 now reads the cross's clock with the
  seams' own returns LEFT OUT of the reading (`series_clock.read_clock` /
  `reading_for` gain `exclude`; every date is still aligned). R-CL416-3,
  self-resolved. I6 is unchanged.

## Amendment 3 (2026-10-28, after the registered seeds' first run)

The first run of seeds 20261028, 416 and 4160 held I1-I7 on every seed (I1 200 of
200 world-pairs each, I2 0, I5 13/13, 8/8 and 6/6, I6 20 of 20) and every plant read
RED, but the TWIN read RED on seed 4160. Cause, GATE: the plants and the twin ran on
a quarter of the worlds (five), and on seed 4160's first five worlds no X1 pair
reaches |true rho| >= 0.4, so I5's population was empty and a vacuous I5 read false.
The plants and the twin now run at the full world count. No invariant, threshold or
world changed. The first run's records are kept under `seen_runs/` with the suffix
`_amendment2`.

## Amendment 4 (2026-10-29, after F14's hand-off close)

The close's check G ran this gate in a hermetic export of beb0d0fe and read it RED,
on I7 alone, on every seed. Every other invariant held, every plant read RED and the
twin read GREEN. Cause, GATE: I7 loads "HEAD's code" with `git show HEAD:`. That was
the code before the build only until the build landed. At the close, HEAD carries the
build, whose default policy is `"reader"`, so the `"stamped"` revert was being
compared against the reader. I7 is unchanged in meaning: the reverts reproduce the
code BEFORE the build. The reference is now pinned to the build commit's parent,
8b3c5e4cf46840e7448cc8ffabdb38b54c11f16d (`REVERT_BASE` in the gate). No invariant,
threshold, world, seed or plant changed. The records of the 2026-10-28 run stand as
written: they were read while HEAD was the pre-build code.
