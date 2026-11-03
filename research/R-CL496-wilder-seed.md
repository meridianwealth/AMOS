# R-CL496 — Wilder's seed is counted in bars that move the averages (CL-496)

*Session prod-c5, 2026-11-03. Cluster F124-RSI-FORM (F124#2, handed by Hussain, "give it", relayed by amos-assistant),
fault CL-496 (logged by prod-c5 in the CL-485 research, K05, "Needs a ruling: no"). Module
`scripts/run_specifications.py` `_wilder_rsi`; gate `scripts/mc_cl496_wilder_seed.py`; tests
`tests/test_cl496_wilder_seed.py`.*

## §0 — Pre-registration (written 2026-11-03 by prod-c5, BEFORE the gate first ran)

**The gap (R3).** `WILDER_SEED_BARS`'s comment: *"seeding it WILDER_SEED_BARS x n bars back leaves a truncation of
at most ((n-1)/n)^(50n) < e^-49 of the seed's weight. That is exact to float precision for any n"*. It is not, when
the 50n bars before `i` contain a run of unchanged closes: the window's seed is taken inside the run, both averages
seed at 0, and the function returns 100 (`if al == 0: return 100.0`) where full-history Wilder holds the ratio it had
before the run. **What the system does today in its absence:** measured in the CL-485 research, AUDZAR.FOREX and
CADZAR.FOREX (a 144-day run of unchanged closes ending 2006-12-25) differ from full-history Wilder by up to 41.9 and
29.1 RSI points on 69 and 68 bars. No current cell is touched (`rsi2_trend` is equity-only).

**The proposal, and why it is exact rather than tuned.** ~~In Wilder's recursion a bar whose change is zero multiplies
the average gain and the average loss by the same factor, (n-1)/n, so their RATIO — the only thing the RSI reads — is
unchanged. Wilder's RSI is therefore invariant to deleting zero-change bars, and the 50n truncation bound holds over
the bars that MOVE an average.~~ *Struck 2026-11-03 by prod-c5: the first run of the gate REFUTED the middle sentence
through its own proof check W6 (a variant that deletes zero-change bars differs from full-history Wilder by up to 84
RSI points). A zero bar keeps the ratio at that bar, but it shrinks the old mass relative to the changes that come
after the run, so deleting zero bars does change the RSI. The corrected argument, which W1 then measured exact:* every
bar multiplies everything the averages hold by (n-1)/n and a zero bar adds nothing, so across zero bars the part the
window keeps and the part it truncates shrink TOGETHER, and the seed's share is bounded by the decay across the
window's NONZERO changes — the 50n bound, counted in bars that move an average. The fix steps every bar; it changes
only where the window starts. The seed is counted back over those bars: `start` is the earliest bar such that
`[start, i]` holds `WILDER_SEED_BARS * n` nonzero changes (or the series start). The recursion still steps every bar
from `start`, zero bars included, so nothing else changes.

**Worlds.** (a) Every daily cache file the creation loop's `rsi_reversion` / `rsi2_trend` judged rows name (the
CL-485 set, 212 instruments), every bar from WARMUP, at n = 2, 7, 14, 21; (b) planted series with runs of unchanged
closes of length 0 to 5x the seed, at random positions, 200 a seed.

**Oracle.** Full-history Wilder (the CL-485 research's `wilder_array`, re-written in the gate, never imported from
the shipped module): seed on the first n changes of the series, recurse every bar.

**Adoption rule (fixed now):** the fix is adopted only if ALL hold —
- **W1 exact** — the fixed `_wilder_rsi` equals the oracle within 1e-9 RSI points at every bar of every world, on both
  fixed seeds and the fresh one, and on every live cache.
- **W2 the gap is real** — the status quo differs from the oracle by more than 1 RSI point on AUDZAR.FOREX and
  CADZAR.FOREX, and on at least one planted world a seed.
- **W3 no current decision moves** — every `rsi2_trend` judged equity cell's position path through `single_returns`
  is identical before and after; any difference is named, never averaged.
- **W4 determinism**, **W5 hermetic**.
**Plants that MUST read RED:** V1 the status quo (W1); V2 the seed counted in all bars but doubled, 100n (W1 on a
planted run longer than 100n).
**Proof check (reported, not a plant):** W6 — a variant that SKIPS zero-change bars in the recursion entirely must
equal the oracle within 1e-9 too. That is the invariance argument tested from the other side: skipping them changes
the averages' size but not their ratio.

**Predictions (before the run):** W1 holds everywhere (the argument is exact); the status quo fails only where a run
longer than 50n sits inside the window, the two crosses on the live caches; W3 reads identical everywhere.

## Route (R4)

The defect claim, file and quote: **`scripts/run_specifications.py` — `WILDER_SEED_BARS`'s *"That is exact to float
precision for any n"* — is false on a series with a run of unchanged closes longer than 50n.** Step 1 (our own
caches) answered it: the CL-485 research measured AUDZAR.FOREX and CADZAR.FOREX off by up to 41.9 and 29.1 RSI points.
Step 3, clause (c): a declared bound explains the absence of a measurement, never the value of one.

## Sources, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| B | StockCharts ChartSchool (a charting vendor; quoted in `artifacts/cl485_rsi_form_2026-11-02/cl485_literature.md`) | a Wilder formula *"will need at least 250 data points to replicate our RSI numbers"* | Wilder's form is start-point dependent, which is the property a truncated seed must bound |
| B | Wilder 1978 as reported by Connors Research (selling the indicator; same note) | the smoothing: replace the previous average's weight with n-1 | the recursion the oracle implements |
| C — ARGUES THE OTHER WAY | the WILDER_SEED_BARS comment itself, and the common practice of a fixed-length warm-up | a fixed window of bars is enough for any n | true when the window holds moving bars; false across a long flat run, measured |

## Simulation and measurement — `scripts/mc_cl496_wilder_seed.py`

Record `artifacts/mc_cl496_wilder_seed_2026-11-03.json`. **GREEN — 3 seeds, 2 plants.**
- **W1, planted:** 200 worlds a seed with runs up to 5x the seed; the fixed `_wilder_rsi` against full-history Wilder,
  worst difference **0.0** on every seed. **W1, live:** 213 daily caches measured (every bar at n = 2 and on the two
  crosses, every 13th bar at n = 7, 14, 21): worst **0**.
- **W2:** the status quo, on the live crosses, off by 41.88 (AUDZAR.FOREX) and 29.13 (CADZAR.FOREX) RSI points at
  n = 2 — the CL-485 research's figures reproduced.
- **W3:** every `rsi2_trend` grid point's position path on the equities, before and after: **0 moved.**
- Plants: V1 (the status quo) off in 154 of 200 planted worlds; V2 (100n) in 129. Both RED. W4 deterministic; W5
  hermetic.
- **W6, the proof check, REFUTED the original argument** (above): deleting zero-change bars differs from full-history
  Wilder by up to 84 points in 19-23 of 50 worlds a seed. Recorded; it is what corrected the docstring.

**Predictions, against the run:** W1 holds everywhere — HELD; the status quo fails only on the two crosses among the
live caches — HELD; W3 identical everywhere — HELD.

**Agreement:** the legs agree that a fixed count of bars cannot bound Wilder's seed across a flat run and a count of
moving bars can: the vendor documents the start-point dependence, the live caches measured the failure on exactly the
two crosses with a 144-day flat run, and the planted worlds measured the fix exact. The simulation DISAGREED with the
first form of this note's own argument, and the argument was corrected, not the check.

## Break-test before adopting

| check | result |
|---|---|
| reused holdout | none: indicator values and positions only; no return is read |
| hindsight labels | none: the oracle is the definition, written in the gate |
| small N per cell | 600 planted worlds, 213 live caches, every bar where it matters |
| uncounted trials | none |
| cost differences | none |
| a settled ruling it re-opens | none: R-CL485-1 keeps Wilder's form in `rsi2_trend`; this makes the shipped value equal that form |
| an existing module it duplicates | none: `_wilder_rsi` is the one Wilder RSI; the gate's oracle is a test fixture |
| a decision path it moves | W3: no `rsi2_trend` position moves on any equity; the change is visible only where a flat run exceeds the seed |

## Limits, stated

- a walk back through a very long flat run costs time in proportion to the run — LIMIT — bounded by the series; the 144-day runs measured cost nothing visible
- W6's refutation of the deletion argument is recorded, not repaired — LIMIT — the fix never deletes a bar
