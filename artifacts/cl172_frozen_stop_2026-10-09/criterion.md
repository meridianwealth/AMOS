# CL-172 option (c) — the frozen own-limit stop, no rungs: PRE-REGISTERED criterion

Written 2026-10-09 BEFORE `scripts/mc_cl172_frozen_stop.py` existed or ran. Its sha1 is recorded in
`criterion.sha1` beside it and asserted by the script before any world is built, so this file cannot change
after a result is seen.

## The rule under test

At creation, freeze each strategy's R-CL-16 limit (`drawdown_limit.calculate` worse-of with the
`monte_carlo.path_risk` bootstrap p95, on the strategy's DEVELOPMENT returns — addendum 671's `psl.fit` "own").
Retire the strategy when its own drawdown (on its own unthrottled P&L) reaches that frozen limit. No 1/2 or 1/4
rungs. The book ladder (addendum 665, L = 30%) and T-R14 (as built) stay in force. A strategy with no
development limit (the calculator refuses) is never stopped by this rule.

## Options compared on the SAME fresh paths (all carry the book ladder)

* NONE — book ladder only (growth reference).
* (a) A — today's ladder (addendum 151: 1/2 at half, 1/4 at three quarters, 0 at the frozen limit, on MANAGED
  equity) + the forward stage as built (R-CL-16 stop-out re-fitted forward, T-R14).
* (b) B — retire the per-strategy ladder: book + the forward stage as built.
* (c) C — the frozen stop, no rungs, + T-R14; the forward stop-out leg is REPLACED by the frozen limit.
* C_FJ — (c) evaluated the way `forward_judge` would after an F1 fix that freezes the limit: checked every 10 bars,
  only once the leg has 30 informative and 100 steps. Used for the identity question only.
* Diagnostics, not options: C_REFUSE (the other F1 repair: a refusal on a non-positive forward mean counts as a
  breach), A_SHADOW (151's rungs measured on the UNmanaged equity), and sensitivity arms named in the script.

## Fresh worlds (none used to find (c))

Seeds 61009001 and 61009002 (never used by addendum 671 or the first CL-172 run, 20261009/20261010). 400 paths x 5
years per world per seed; mix 27% non-real split equally NULL / BROKEN (bleeding) / DEAD0 (cost-only). Worlds:
W_ORIG_F (death at 1 y, +-0.5, fresh seeds — the hindsight check), W_6M (death at 6 months), W_2Y (death at 2
years), W_GRAD (linear decay +0.5 -> -0.5 over two years from month 6), W_WEAK (true edge 0.08; BROKEN 0.08 ->
-0.25 at 1 y), W_REGIME (REAL edges +0.9 in a good regime, -0.6 in a bad one, common two-state Markov regime, mean
durations 378 / 189 days, long-run Sharpe ~0.4 — they look dead in a bad regime and recover), W_FAT (common
volatility regime, scale 2.0 with probability 0.15, mean duration 40 days, variance-preserving: fat-tailed real
edges with legitimately deep drawdowns, limits fitted on unscaled development data), W_SWAP (roles swapped:
limits, weights and development statistics fitted on 2015-09-02..2026-10-08, worlds bootstrapped from
2004-10-08..2015-09-01).

"Caught" = acted at or after the death and before the horizon. "Falsely retired" = a REAL leg acted on before the
horizon (W_REGIME's REAL legs included). Acts on BROKEN/DEAD0 before their death are reported separately.

## Pass conditions (pooled over both seeds; thresholds chosen a priori)

* H1 catch — C's BROKEN catch >= max(2 x A's, 0.40) in at least 5 of the 6 worlds W_ORIG_F, W_6M, W_2Y, W_GRAD,
  W_FAT, W_SWAP.
* H2 false retirement — C's REAL falsely retired <= 0.15 in every one of the 8 worlds.
* H3 book — C's P(book DD > 30%) <= B's + 0.005 in every world.
* H4 growth — C's growth cost vs NONE (median annual book return) <= 0.50 points a year in every world, and <= A's
  + 0.10 in at least 6 of 8.
* H5 money — mean paired book P&L (C - B) > -2 SE in at least 5 of 8 worlds.

Verdict: HOLDS if H1..H5 all pass. FAILS if H1 passes in fewer than 4 of 6 worlds, or H2 fails in 2 or more
worlds, or H3 fails anywhere. Otherwise HOLDS WITH A FIX OR QUALIFICATION, naming each failing world and test.
Nothing here is loosened after the run; a refuted condition is recorded as refuted.

## Identity question (pre-registered)

(c) IS "F1 fixed by freezing the limit" iff in every world |catch(C) - catch(C_FJ)| <= 0.05 and
|false(C) - false(C_FJ)| <= 0.02.

## Predictions recorded before the run

* P1: at an honest development Sharpe of 0.08 (dev returns demeaned plus a 0.08 edge), R-CL-16 refuses on >= 9 of
  11 cells, so (c) has no limit to freeze for an edge that weak.
* P2: in W_ORIG_F, C's BROKEN catch lies within +-0.05 of the first run's E_FROZEN 0.579-0.610 (acted by 5 y).
* P3: AMD.US|ma_cross and ATEYY.US|macd have no development limit; under (c) their dead edges are covered only by
  T-R14 and the book ladder.

## Plants (R24, each must read RED)

* Q — the script's book loop equals `mc_cl172_retire_option.run_book` on the cases both cover; a rung moved from
  1/2 to 0.6 must disagree.
* K — limits fitted on the worlds' source half must differ from the development limits (a leak is visible).
* D — one small part run twice is byte-identical (determinism; not a plant, an invariant).
