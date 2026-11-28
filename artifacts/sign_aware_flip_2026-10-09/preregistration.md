# Pre-registration — break-test of the SIGN-AWARE FLIP (2026-10-09)

Written BEFORE any sweep in `scripts/mc_sign_aware_flip.py` ran, and before any held-out world was simulated.
Its sha1 goes in `prereg_sha1.txt` and into every result artefact.

## What is under test

The delay-retention proposal (`artifacts/data_thresholds_2026-10-09/data_thresholds.md` §2) has two forms.

- **F, the plain flip (pre-registered winner there).** A cell that passes at the decision price and fails when re-read
  one 15m step later (net of spread) WAITS on finer data.
- **S, the sign-aware flip (found POST HOC there, on the same worlds and census).** As F, but a flip whose shape is
  reversion-signed (`stretch`, `oscillator_extreme` in shape-family-map-2 / `KU_HYPS`) is REFUSED, not sent for data.
  It scored 152.0 against F's 154.75 (reproduced exactly before this file was written: 26 refusals, 3 of them true
  edges in `E_true_daily_reversion`).

Two FIXES of S are pre-registered here, so a fix cannot be invented after looking:

- **B, bounce-confirmed refusal, shape-free.** On a flip, the gross loss L = Σ gross(decision print) − Σ gross(+15m
  print) is compared with the most a bid-ask bounce can explain, Bmax = (number of position changes) × s_meas / 2,
  where s_meas is the instrument's MEASURED spread (owed anyway by ratified proposal 1). REFUSE iff L ≤ Bmax; otherwise
  WAIT on finer data. Bounce is bounded by half the spread per change because a trade's bounce term is
  u_exit − u_entry with |u| = s/2.
- **BS, sign-aware AND bounce-confirmed.** REFUSE iff reversion-signed AND L ≤ Bmax; otherwise WAIT.

Sensitivity only (not eligible to win): **Bn**, B with a noise allowance, refuse iff L ≤ Bmax + 1.96·SE(L), SE from
the per-bar paired difference.

In the MC, s_meas = true spread × exp(N(0, 0.25)) (a priori measurement error, ~±25%; seeded).

## Scoring (inherited unchanged from the 2026-10-09 preregistration)

    cost = FP + w_me·ME + w_nd·ND (+ w_me per missed tick-only edge, xs worlds, as before)

- A WAITING cell is assumed judged correctly once its data arrives (optimistic, stated). ND if its +15m verdict
  already equalled the truth.
- A REFUSED cell is a FAIL. It is ME if the truth passes. **WR (wrong refusal)** = refused AND truth passes, reported
  separately.
- Every other cell is judged at its +15m verdict.
- Truth: the rule on mids, executed λ min after the decision at ask/bid. Primary λ = 1; sensitivity λ ∈ {5, 15}.
- Primary weights w_me = 1, w_nd = 0.25. Sensitivity grid w_nd ∈ {0.03, 0.10, 0.25, 1.0} × w_me ∈ {0.3, 1, 3}
  (12 pairs). Irreversibility sensitivity: a wrong refusal weighted w_wr ∈ {1, 2, 3} × w_me (a refused cell has no
  CL-54 route back: sub-ruling 4 closes the bar-size route, and a refusal is a verdict, not a shortfall).

## Data

1. **HELD-OUT worlds** (never used to find S). Seeds SEED + 5,000,000 + offsets; names hashed with a `SAF|` prefix.
   - `HR_fast_rev_{15,30,60,120}`: a REAL mean-reverting deviation of half-life 15/30/60/120 min on the efficient
     price (beyond the bounce); σ 60%, spread 10 bp; stretch rule n = 20; bars 15m and 1h.
   - `HR_2day_rev_lo`: real reversion, half-life 2 days; σ 10%, spread 20 bp; at 1h, 4h, 1d (E was 1d/4h only).
   - `HR_slow_fx_wide`: real reversion, half-life 5 days, σ 8%, spread 40 bp (a wide FX cross); 1h, 4h, 1d.
   - `HM_trend_wide_fast`: trend, drift half-life 60 min, σ 80%, spread 60 bp (bounce contamination); 15m, 1h.
   - `HM_trend_wide_slow`: trend, drift half-life 1 day, σ 80%, spread 60 bp; 1h, 4h.
   - `HX_mixed_trend`, `HX_mixed_stretch`: ONE world (fast drift half-life 30 min + reversion half-life 1 day), traded
     by a trend rule and by a stretch rule respectively; 15m, 1h, 4h.
   - `HN_alt_bounce`: NO edge, σ 80%, spread 50 bp, stretch rule; 15m, 1h (the case S exists to refuse).
   Amplitudes are tuned for POWER only, on probe seeds disjoint from the scoring seeds, to a truth-at-λ=1 pass rate of
   roughly 0.2–0.8 at the world's finest interval. The probe is recorded and never scores a variant.
2. **FRESH SEEDS of the original worlds** (the six of `mc_data_requirement_key.py` plus the HL family), reps 100+
   (the derivation used reps 0–59).
3. **Misclassification.** The cost is also scored with the shape label SWAPPED on (a) every held-out trend/mixed-trend
   cell, and (b) the reversion cells, reported per world, so the damage of a wrong `KU_HYPS` label (martingale_dca is
   provisional) is a number.
4. **REAL census** (no truth): the 17,808-cell census rows of 2026-10-09 (`census_rows.json`) and, for every flip
   cell, a fresh recomputation from the 15m cache of the per-step series at lag 0 and +1 (15m): L, SE(L), Bmax with
   s = Roll's spread from the series and, as an upper bound, the loop's resolved round-trip cost; and a split-half
   check (does the flip appear in each 365-day half?). Each reversion flip is classed BOUNCE-SIZED (L ≤ Bmax), NOISE
   (|L| < 1.96·SE), or EXCESS (L > Bmax + 1.96·SE).

## Verdict rule (fixed now)

S HOLDS against F iff ALL of:
1. cost(S) ≤ cost(F) on the held-out worlds at primary weights and λ = 1;
2. cost(S) ≤ cost(F) on the fresh-seed originals at primary weights and λ = 1;
3. cost(S) ≤ cost(F) on the held-out worlds in at least 8 of the 12 weight pairs;
4. S's wrong refusals are at most 10% of its refusals on the held-out worlds.

If S fails, a fix (B, then BS, in that order of preference: fewer inputs first) HOLDS WITH A FIX iff it meets the same
four conditions against F. If none does, S FAILS and F stands. Ties go to the form with fewer inputs (F < B < S < BS
counts F as fewest). Real-census results cannot overturn the MC verdict (they have no truth); they report volume, the
noise share of reversion flips, and any refused cell whose loss is not bounce-sized. Those are listed as findings.
