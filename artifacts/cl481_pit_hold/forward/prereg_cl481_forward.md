# Pre-registration — CL-481 FORWARD: does a hold pass, made point-in-time, predict anything?

Written 2026-11-02 by session adaptive-apex-oneclick-prod-8a BEFORE any run of `measure_cl481_forward.py`.
It complements prod-49's `prereg_cl481_pit_hold.md`. That measurement asks how far TODAY's roster inflates the
pass rate, a backward question. This one asks the forward question the ruling turns on: if the route had run at a
past date T on the roster as it stood at T, did its passes beat that roster over the following five years? And
did the estate's construction (today's roster applied at T) make the passes look better than they were?

## Data (cached, no network)
The same as prod-49's: `artifacts/breadth_pit_cache` adjusted closes, 2010-01-01..2026-08-21, departed names
included; membership from `index_membership` over the cached wikitext (`scripts/rebuild_breadth_pit.py`).

## Design (chosen a priori)
* Creation dates T ∈ {2014-01-02, 2016-01-04, 2018-01-02, 2020-01-02}: four dates spread over the window,
  each with at least 3 years of history from 2011-01-03 and a full 5-year forward window before 2026-08-21.
* Universe at T, arm **PIT**: `members_on(T)` with a cached price on or before T.
  Arm **NOW**: today's roster (`_current`) with a cached price on or before T. This is the estate's construction.
* The route on data up to T only: series 2011-01-03..T → `hold_returns` (round trip 0.002) →
  `boundary_for_dated` → `nominate_hold` → `judge_hold` (trials = the arm's screens at T, variance = their dev
  Sharpe variance, seed 20261102, empty book). This is exactly what the creation loop would have done at T.
* Forward outcome: R_i = P_end / P_T − 1 over the 5-year window [T, T+5y]. A name whose last cached bar falls
  before the window's end has DEPARTED. Its terminal value is last price × (1 + δ), held as cash after that.
  δ ∈ {0, −0.30, −1.0}: no loss, Shumway (1997)'s corrected performance-delisting return, and total loss.
  **δ = −0.30 is the DECISION variant**; the other two are bounds.
* Benchmark: the equal-weight buy-and-hold of the SAME arm's universe at T, with the same δ treatment.
  Excess_i = R_i − mean_j R_j.

## Statistics and decision rule (fixed now)
* **H1, primary: is a point-in-time pass informative?** The PIT passes' mean 5-year excess, pooled over the four
  T (T as a stratum: resample passes within each T), with a 95% bootstrap interval from 5,000 resamples, seed
  20261102. **INFORMATIVE** only if the interval excludes 0 AND the mean is ≥ +0.10, i.e. 10 points over 5 years,
  about 2%/yr. That floor is chosen a priori as the size of the large-cap survivorship inflation the secondary
  literature cites (1.5–2%/yr, grade C, used only to set a materiality floor, never to decide). **Otherwise NOT
  INFORMATIVE.** A tie or an inconclusive interval resolves to NOT INFORMATIVE, the conservative default:
  nothing nominates on a pass that is not shown to carry information.
* **H2, secondary but stated: the inflation from the estate's construction.** The NOW passes' mean 5-year excess
  measured against the PIT universe's benchmark at the same T, minus H1's PIT-pass excess. The bootstrap is as
  above. Reported with its interval. It is the forward-return analogue of prod-49's D.
* Reported, never decisive: pass counts per T and arm; the share of passes with R_i < 0; the share of passes
  that departed within 5 years; the universe's share with R_i < 0.
* **Prediction:** H1 NOT INFORMATIVE. Holding a single name earns the premium plus idiosyncratic noise, and a PSR
  screen on the name's own past selects past winners, which carry no reliable forward excess at a 5-year horizon.
  The literature predicts 3–5-year reversal (De Bondt & Thaler 1985) or nothing; momentum (Jegadeesh & Titman
  1993) works at 3–12 months, not 5 years. H2 is positive.
* Whatever H1 reads is recorded, never re-run on other dates or another δ to get a different answer.

## Known limits (stated before the run)
1. Only 4 creation dates, and their forward windows overlap (2014→2019 and 2016→2021 share three years), so the
   pooled interval treats overlapping windows as independent strata. It understates the uncertainty, which errs
   toward finding information. That direction favours INFORMATIVE, against the prediction.
2. Mergers are not separated from failures. δ = −0.30 applies Shumway's figure to every departure, which is too
   harsh for acquisitions (usually a premium). The δ = 0 bound covers that case.
3. Membership is reconstructed from Wikipedia (RECONSTRUCTION_CAVEAT). These are a research measurement, not KC4
   trials: nothing is registered in the live pool and nothing reaches the tester.
4. S&P 500 large caps, not the estate's full universe (SPUS ⊂ S&P 500; the non-US names have no PIT roster here).
