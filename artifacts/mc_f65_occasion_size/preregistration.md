# F65 / CL-203 — pre-registration: the occasion's size under persistent and long-memory volatility

Session adaptive-apex-oneclick-prod-8a, 2026-10-29. Written BEFORE the build and before
the deciding run. The development pilots (seeds 9000000+ and 9100000+, 100-200 worlds a
cell, kept in the research note's §3 as development, never as evidence for the decision)
shaped the arms and cells below and are never pooled with the deciding run.

## The question

`regime_proposals.coverage_test` divides Kupiec's LR by a two-state Markov inflation
(1+rho)/(1-rho) estimated from the hit sequence. Is the occasion's SIZE held at the ruled
alpha on healthy worlds whose volatility is persistent or long-memory, at the LIVE
labeller (FILTERED-2, a 1,008-bar threshold sample)? If not, which variance scale holds it?

## Arms

* **A0 (default, the code today):** the Markov inflation.
* **A1:** a relabelled stationary bootstrap (Politis and Romano 1994). The series' log returns
  are resampled in blocks of geometric length with mean B = 252 bars. Each replicate is
  rebuilt into closes and re-labelled through the SAME labeller, K = 99 times, seeded
  deterministically from the series. The statistic is ((share - declared) / sd_boot)^2 against the
  same chi-square(1) critical value.
* **A2:** A1 with B = 504.

## Worlds (3,000 daily bars, Student-t(5) innovations at unit variance)

* `MARKOV`: F59's own gate world (`mc_f59_regime_proposals.world`), p_stay 0.94.
* `AR0.97`, `AR0.985`: F60's log-AR(1) stochastic volatility (eta 0.11).
* `FD0.35`: an ARFIMA(0, 0.35, 0) log-volatility (truncated MA, 4,000-bar burn-in, sd 0.6),
  long memory in the sense of Bouri et al. (2019).

Healthy = stationary (correct coverage by the labeller's own construction). Power = the same
worlds with the volatility level drifting geometrically at -0.0001, -0.0002 and -0.0004
a bar (F59's POWER_DRIFTS), on MARKOV and AR0.985.

## Deciding run

Seeds 6500000 + i, 200 worlds a cell; every arm is scored on the SAME worlds. The live
labeller decides; the unbounded labeller is reported, never decisive (it is retired).

## The decision rule (fixed now)

1. **SIZE (per arm):** every live-labeller healthy cell has a rate inside F59's ruled
   size band `SIZE_BAND = (0.01, 0.10)`, and the pooled live-labeller rate (800 worlds,
   se about 0.8 points at 5%) is inside [0.025, 0.075].
2. **POWER (A1, A2 against A0):** on each power cell, an arm may not lose more than two
   binomial standard errors against A0.
3. **CHOICE:** A0 stands unless it fails 1 and some other arm passes 1 and 2. Among the
   passing arms, the one whose worst live cell is nearest 0.05 wins, a tie (within one
   binomial se) goes to B = 252, the cheaper arm. If no arm passes, A0 stands and the
   finding is recorded as the limit, and the build does not proceed on the same reading
   (R3).
4. **MATERIALITY:** an arm's size difference from A0 counts only where it exceeds two
   binomial standard errors of the difference on the same worlds; otherwise it is a tie,
   and a tie goes to A0.

## Live leg

Every instrument `scripts/run_regime_proposals.py` probes, read under each arm as of
2026-10-26: realised share, A0 and chosen-arm verdicts, and which verdicts change. Recorded,
never decisive.

## Amendment 1 (2026-10-30, AFTER the deciding run; the decision is unchanged)

The deciding run (seeds 6500000+, 200 worlds a cell, `decide.json`) applied the rule
above mechanically: **A0 stands, no arm passes.** A0 fails the band on MARKOV alone
(0.0%; AR0.97 1.5%, AR0.985 5.0%, FD0.35 4.0%); A1 and A2 fail on FD0.35 (12.5%, 13.0%)
and pooled (8.9%, 9.3%). Nothing below changes that decision.

**Added evidence, measured after the decision and not used by it:** which world class the
estate's own series resemble. GPH (Geweke and Porter-Hudak 1983) on log squared returns,
m = n^0.5, last 3,000 bars of the ten regime-loop instruments: d 0.273 to 0.570. The same
estimator on 100 synthetic worlds a class (seeds 7700000+): MARKOV 0.073 (p10-p90 -0.063 to
0.212), AR0.97 0.311, AR0.985 0.527, FD0.35 0.247. The data are not MARKOV-like in memory,
only in lag-1 hit persistence.

**The standing gate's invariants, fixed before their first run** (`--gate` mode):
* DATA-LIKE cells are AR0.97, AR0.985 and FD0.35 at the live labeller, seeds the gate's own.
* J1 SIZE: A0's rate in every data-like cell is at most SIZE_BAND's upper 0.10, and the
  pooled data-like rate at most 0.075.
* J2 SIGHT: on AR0.985 the retired unbounded labeller's A0 rate is above 0.10 (CL-203's
  over-size, reproduced, so the gate can see an over-sized statistic at all).
* J3 MEMORY (live leg, recorded and not decisive): every real instrument's d sits inside the
  data-like classes' pooled p10-p90 or above it, never inside MARKOV's p10-p90 alone.
* Plants, each must turn J1 RED: `uncorrected` (raw Kupiec), `unbounded` (the FILTERED-1
  labeller substituted on the live cells), `bootstrap` (A1 substituted). The twin, A0 at the
  live labeller, GREEN.
* MARKOV is reported, never decisive: the short-memory under-size is a LIMIT, carried.
