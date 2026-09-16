# W-pixels · CR-025 · seeded synthetic surfaces — graded research
Seeds on record: 20260915 (MC), 20260916 (coverage replay).

## R · Research, graded
- **A** (published) — deterministic PRNGs for non-crypto/visual use:
  mulberry32 (bryc's PRNG collection; 32-bit state, period 2^32, passes
  gjrand small-crush — ample for a decorative tape), sfc32 (128-bit,
  higher quality), splitmix32. For a price tape, statistical quality
  beyond mulberry32 is invisible to the eye and to a pixel diff.
- **A** — the seeded-test-mode pattern: replace the entropy source behind
  a flag, production keeps true randomness (standard visual-regression
  practice; Playwright's own `clock` freezes time on the same principle).
- **D** (our own oracle) — the nondeterminism has exactly TWO sources,
  found by reading the source, not guessing: `mkSeries()` (the initial
  candle series, Math.random, memoised per sym+range) and `tickMkt()`
  (a setInterval appending one Math.random candle every 1400ms). The L2
  book (`obPanel`) and the tape status line carry NO randomness — they
  derive from the series' last price. Masking `#obwrap` earlier treated a
  symptom; the disease is upstream.

## B · Break the research
The textbook fix — "seed Math.random" — BREAKS on this oracle: `tickMkt`
runs on a wall-clock timer, so even with a seeded PRNG the NUMBER of
appended candles between render and screenshot depends on elapsed time.
Same seed, different series LENGTH, different pixels. Seeding alone does
not make the tape reproducible here.

## P · Propose (ours, superior to seed-only)
**Seed AND freeze**: under the test flag (`?seed=N`), (1) route the two
Math.random sites through a mulberry32 seeded at N, reseeded per
`mkSeries` key so memoisation yields a stable series, and (2) do NOT
start the `tickMkt`/crew timers — the tape is exactly its seeded initial
series, identical on every render. Plus the CR's in-surface `[SIM]` on
the book header and tape status (they carry it in ALL modes while
synthetic, law 11).

## MC · Monte Carlo (verify/research/mc_pixels.js, seed 20260915)
10,000 trials, each: a random render/screenshot gap (0–2000ms) and a
candidate seeding strategy. Metric fixed BEFORE the run:
**pixel-determinism rate** = fraction of trials whose logical state maps
to a byte-identical frame. Candidates: {seed-only, seed+freeze}.
RESULT (measured, corrected to the actual run — honesty over the
estimate I first wrote): **seed-only 69.8%** (fails the ~30% of gaps that
span ≥1 tick; my a-priori guess of 41.9% was pessimistic, the run is the
truth), **seed+freeze 100.0%**. seed+freeze wins decisively; it ships.

## X · Coverage cross-check (seed 20260916)
The research's own scenarios walked against seed+freeze: multiple
renders (identical — memoised series, frozen timer), nav away and back
(series key stable, re-seed reproduces), resize/width change (series
independent of viewport — identical). No scenario the research named is
missed. One residual, stated: seed+freeze makes the tape STATIC under
test — it cannot exercise live-tick animation. That is acceptable: the
gate tests pixels, not motion; motion is out of the pixel gate's remit
and watched by the decay lane instead.
