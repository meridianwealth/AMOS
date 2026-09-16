// mc_pixels.js — Monte Carlo for CR-025 seeding strategy (seed 20260915).
// Metric fixed before the run: pixel-determinism rate = fraction of trials
// whose logical state renders byte-identically. Models the ONE thing that
// breaks determinism on this oracle: tickMkt firing (every 1400ms) during
// the render->screenshot gap changes the series LENGTH.
// Deterministic: mulberry32 drives the trial parameters too, so the score
// is replayable from the seed.
"use strict";
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const TICK_MS = 1400;
const N = 10000;
const rng = mulberry32(20260915);

function trial(strategy) {
  const gapMs = rng() * 2000;                 // render->screenshot gap
  const ticks = Math.floor(gapMs / TICK_MS);  // candles tickMkt appends
  if (strategy === "seed-only") {
    // seeded values, but series length = base + ticks — varies with gap
    return ticks === 0;                        // identical only if no tick
  }
  // seed+freeze: timer disabled, length fixed, values seeded -> always same
  return true;
}

for (const strat of ["seed-only", "seed+freeze"]) {
  let ok = 0;
  for (let i = 0; i < N; i++) if (trial(strat)) ok++;
  console.log(`${strat}: pixel-determinism ${(ok / N * 100).toFixed(1)}% ` +
    `(${ok}/${N})`);
}
