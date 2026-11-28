# Pre-registration — CL-481: the hold route's survivorship, measured on a point-in-time roster

Written 2026-11-02 by session adaptive-apex-oneclick-prod-49 BEFORE any run of `measure_cl481_pit_hold.py`.

## Question
How much of the hold-premium route's pass rate comes from WHICH names it is run on? The two universes compared
are the S&P 500 roster as it stood on T0, departed names included, and today's roster applied backwards.

## Data (all cached, no network)
* Prices: `artifacts/breadth_pit_cache/*.json`. Adjusted closes from EODHD, 2010-01-01 to 2026-08-21, delisted
  names fetched with `expect_delisting=True` (`scripts/rebuild_breadth_pit.py`).
* Membership: `adaptive_apex/data_vendors/index_membership.py` over the cached Wikipedia wikitext.

## Arms (chosen a priori)
* T0 = 2011-01-03, the first trading day of the PIT build's own window (`START`). The series runs from T0 to the
  name's last cached bar.
* **PIT**: `members_on(T0)`, every name with a cached series.
* **SURV**: the PIT members that are still in today's roster. This is the survivor half of PIT.
* **NOW**: today's roster, each name's series from max(T0, its first bar). This is the estate's own construction:
  a universe chosen today and applied backwards.

## The route, as it runs
For each name, the estate's own code:
* `hold_route.hold_returns` at round trip 0.002, the same in every arm. The figure is chosen a priori: cost does
  not differ between arms, so it cannot create a difference.
* `holdout.boundary_for_dated`.
* At least 60 dated returns, as in `premium_stage`.
* `hold_route.nominate_hold` on the DEVELOPMENT window. A nomination goes to `hold_route.judge_hold` on the
  holdout, with `effective_trials` = the arm's screens, `trial_sr_variance` = the variance of the arm's dev Sharpe,
  `seed=20261102`, and an empty book.

## Statistics and decision rule (fixed now)
* **Primary:** the PASS RATE (final passes / names screened) per arm. The bias estimate is D = rate(NOW) − rate(PIT).
* **Materiality:** D is material when its 95% bootstrap interval excludes 0. The interval comes from 2,000
  resamples of names within each arm, seed 20261102. It must also hold that D ≥ 0.05, an absolute 5 points.
  That floor is chosen a priori as the smallest difference that would change how many names enter paper by one
  in twenty.
* **Secondary, reported and never decisive:** the nomination rate; the mean annualised log return of the whole
  series; the holdout Sharpe of passes; and the same D for SURV − PIT.
* **Prediction:** D > 0 and material, rate(SURV) ≥ rate(PIT).
* **If D is not material**, the finding is that survivorship does NOT move this route at this universe's scale.
  The ruling proposal then changes accordingly. That outcome is recorded, never re-run on another T0 to get a
  different answer.

## Known limits (stated before the run)
1. **Delisting returns are missing.** The series ends at the last trade, so a bankruptcy's final loss is absent
   (Shumway 1997). The PIT arm is therefore still biased UP, and D is a LOWER bound on the bias.
2. **Membership is reconstructed from Wikipedia**, not licensed (RECONSTRUCTION_CAVEAT). Renames leave a handful
   of names wrongly in or out.
3. **S&P 500 is not the estate's universe.** It is the only universe for which a point-in-time roster exists in
   the estate. The estate's US singles are SPUS constituents, a subset of today's S&P 500, so NOW is the right
   analogue of how they were chosen.
4. **These looks are a research measurement, not KC4 trials.** Nothing is registered in the live pool, nothing is
   nominated, and nothing reaches the tester.
