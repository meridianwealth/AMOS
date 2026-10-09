# Pre-registration — the three data-requirement thresholds (2026-10-09)

Written BEFORE any sweep in `scripts/mc_data_thresholds.py` was run. Its sha1 is recorded in
`prereg_sha1.txt` and in every result artefact, so a later edit would show.

## Loss (identical for all three thresholds)

For a candidate line θ, counted over the planted cells, where each cell is one (world, interval, rep):

    cost(θ) = FP + w_me * ME + w_nd * ND

- FP (false pass): the cell is judged on bars (not sent for data) and passes, and the truth fails.
- ME (missed edge): the cell is judged on bars and fails, and the truth passes.
- ND (needless demand): the cell is sent for data, and the verdict it would have had without the data already
  equals the truth.
- A demanded cell is assumed to be judged correctly once its data arrives. This is optimistic, and it is stated.

**Truth.** The same rule, run on quotes (mid) at the same bar clock, executed λ minutes after the decision at the
ask/bid. The primary truth is λ = 1 min. λ = 5 and λ = 15 are sensitivities.

**Primary weights, chosen a priori.**
- w_me = 1. A missed true edge and a deployed null are the two errors of one verdict, and are treated as symmetric.
- w_nd = 0.10 for T1 (a measured spread). A quote sample is free on Kraken's public book; IBKR's waits on the
  gateway login. The cost is mostly the cell's wait, about a tenth of a wrong verdict.
- w_nd = 0.25 for T2 (sub-15m data plus a measured latency). It needs a build and a latency measurement, and the
  cell waits longer.

**Sensitivity.** w_nd ∈ {0.03, 0.1, 0.3, 1.0} × w_me ∈ {0.3, 1, 3}, and the truth latency λ.

**Why not money.** A money form at £10k with L = 30% was considered and not pre-registered. A false pass's loss
depends on the null share and the haircut (`optimal_L_research.md` §0 gives −0.9%/yr book-wide if every pass is
null), and the data cost is mostly a one-off build rather than a per-cell cost. Any £ figure would be an a-priori
ratio dressed as a measurement. The ratio is stated as a ratio, and swept over a 33× range.

## Choice rule

1. θ* = the line with the minimum cost under the primary weights.
2. The supported band is every θ whose cost is within max(5% of the minimum, one bootstrap SE of the minimum)
   (reps resampled, seeded). Within the band, the line with the FEWEST false passes is chosen (safety first,
   matching the estate's fail-closed default).
3. If the band covers more than half the swept range, the data does not pin the line, and that is reported as
   the finding.
4. **Line vs continuous.** Each threshold is compared with continuous alternatives that have no tuned parameter.
   An alternative is preferred if its cost ≤ the line's in-sample minimum, since a tie favours fewer free
   parameters. As a hindsight guard, the line is also scored leave-one-world-out: θ is chosen on the other worlds
   and scored on the held-out world, summed over worlds, and compared with the alternative on the same cells.

## The three sweeps and their alternatives

**T1, noise share ρ.** The line on ρ is swept over 1%–40% (plus "always" and "never"). Data demanded = a
measured spread replaces the charged one.
- The charged spread is m × the true spread, with log m ~ Uniform[ln 0.25, ln 4], drawn per cell and seeded. This
  is a priori; its basis is the estate's own misestimates (the fx-cross figures ~5× too wide, R4 clause (c);
  Corwin-Schultz's ~20 bp noise floor).
- ρ is the 15-minute share plus estimation noise of se 0.008, as R1 measured, scaled to the bar by Roll's
  invariance. That is the procedure the estate would actually run.
- Alternatives:
  - (C1) always charge max(m·s, Roll ŝ from the cell's own development-half closes), and demand nothing;
  - (C2) a line on ρ × the number of position changes, the √N bounce-t statistic, swept on a log grid and scored
    leave-one-world-out.

**T2, delay retention R.** The line is swept over 0.30–1.00 in steps of 0.05. A passing bar verdict with
R < line is REQUIRE; otherwise the cell is judged at the +15m print net of the spread. Worlds: the six of
`mc_data_requirement_key.py` plus the trend half-life family below.
- Alternatives:
  - (H) haircut: never require, judge at +15m. That IS the edge haircut by measured retention.
  - (F) flip: require exactly when the bar verdict passes and the +15m verdict fails.
  - (X) interpolate the gross edge to an assumed λ = 1 min from the d0 and +15m reads, and judge that.

**T3, declared horizon H.** The line H* is swept over 5–240 minutes. A cell whose declared horizon < H* is
demanded (T2). Worlds: a trend whose drift has half-life h ∈ {5, 10, 20, 40, 60, 120, 240, 480, 1440} min, and
the declared horizon = h.
- The truth is swept over λ ∈ {1, 5, 15, 30} min, and the cache grain g ∈ {15, 60} min (judged at +g).
- The function is fitted afterwards. Expected from d/H, and to be tested, not assumed:
  - T2 is needed only while λ < g;
  - H* ≈ (g − λ)/ℓ;
  - below H ≈ λ/ℓ no data helps, because the bot cannot execute in time.

## Real data (no truth exists; demand volume and effect only)

- **R1 noise shares** (`artifacts/data_requirement_key_2026-10-09/r1_noise_share.json`): instruments ×
  intervals flagged at each ρ line.
- **Retention census**, extended from 6 to as many cached instruments as run in time. Instruments are drawn
  deterministically by name order and stratified across majors, alts, FX and US equity. It covers the 16 loop
  families × 5 intervals, with the gross edge at d ∈ {0, 15, 30, 60} min. Output: the share of cells under each
  retention line, and the shape of the decay curve (does R(30), R(60) follow linear d/H or exponential?).
- **The 14 passes** (`data/loop_state/bg_passes.jsonl`, MXNZAR's two VOID cells excluded → 12), and the 16 × 5
  table, re-read at the chosen lines.

Seeds: 20261009 + offsets. Two runs must be byte-identical. Input digests (sha1 of every file read) are recorded.
