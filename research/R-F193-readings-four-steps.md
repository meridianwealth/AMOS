# R-F193-1 and R-F193-2 — the four steps behind H45's two plant readings

Session A11, worktree wt-A11, 2026-12-03. F193-GATE-MEASUREMENT-UNCALLED, rows CL-748 and CL-781.

**Four-step: step 1 of 4**

**Why this note exists.** Ledger addendum 1342 (build 006f0e88, 2026-11-19) built two readings
provisionally and listed them as self-resolved:
- **R-F193-1:** H45's plant truth label counts TREND as owed a pass by the trend families only.
- **R-F193-2:** H45's window is the fewest newest sound seeds that reach the floor.

No note the build cites carried either id, so their four steps were not shown. Close
F193-20261119T145927Z-283 run 1 failed check A on exactly that (F272 / CL-1043; relayed by
amos-assistant 2026-12-03, output `data/governance/close_runs/F193-20261119T145927Z-283-run1.txt`).
This note runs the four steps now, each step in its own commit. The built code stays as it is,
and step 4 decides whether it changes.

The consumer of both readings is `adaptive_apex/health/gate_measurement.py`:
- `_owed` (R-F193-1);
- `plant_window` (R-F193-2).

Both feed the nightly `H45.<gate>` receipts at step 6zl of `scripts/run_health_checker.py`. Those
receipts are information and never alarm (H45, ratified addendum 222).

## 1. Step 1 — break EVERY option alone, on our stores

**The store.** The live tree's `data/plants/`, read-only. There are seven sound sealed seeds, newest
first: 20261108, 20261101, 20261025, 20261018, 20261011, 20261006 and 20260930. Seed 20261004 raised on
every cell and is not sound. Each seed holds:
- 24 TREND cells (6 symbols x 4 families);
- 24 NULL cells.

The families are `scripts/plant_strategies.py` `DEFAULT_FAMILIES`: ts_momentum, breakout,
stretch_reversion and rsi_reversion.

**Method.** The script is `research/R-F193-readings-step1.py`, committed with this step. It reads every
seed through the shipped seal (`plant_weekly.sealed_truth`, `verdict_rows`) and the shipped gate reader
(`gate_measurement._gate_passed`). Measured 2026-12-03 (derived from data). Rates are given with Wilson
95% intervals.

**One store fact first.** No seed has landed since 20261108:
- `run_20261122.log` and `run_20261129.log` are 0 bytes;
- neither run has a manifest.

So every option below reads a window that is at least 25 days old. That is fault CL-1028 (logged,
F-cluster of its own). It bears on R-F193-2 and is not fixed here.

### 1.1 R-F193-1 — which TREND cells are owed a pass

The options:
- **A (as built):** a hard-coded `TREND_FAMILIES = ("breakout", "ts_momentum")`. A test pins it to
  `DEFAULT_FAMILIES` minus every name containing "reversion".
- **B:** every family is owed a pass on TREND.
- **C:** A's semantics, with the bias read from the RATIFIED shape map (`shape_family_map.bias_of`,
  map version 2). This is the reading `plant_weekly.owed_to` adopted for the power line under F20 /
  CL-879 on 2026-11-20, the day after this build. A family is owed iff its bias is "continuation". A
  family the map does not know is left out.
- **D:** as C, but a reversion family's TREND cell is owed a FAIL. It is counted as a truth-negative.

| Option | final FN, seed 20261108 | final FP, seed 20261108 | KC4 FN / FP, seeds 20261108 + 20261101 | final FN, all 7 seeds |
|---|---|---|---|---|
| A | 11/12 = 0.92 | 2/24 = 0.08 | 13/24 / 13/48 | 83/84 |
| B | 23/24 = 0.96 | 2/24 = 0.08 | 35/48 / 13/48 | 167/168 |
| C | identical to A on every gate and every seed: the map's biases are ts_momentum and breakout continuation, both reversions reversion | | | |
| D | 11/12 = 0.92 | 2/36 = 0.06 | 13/24 / 15/72 | 83/84 |

**Each option, broken alone.**

**A breaks on its source, not on today's figures.**
- The list is a second copy of a fact the estate already owns in a ratified, versioned module (the
  shape map). It is pinned by a NAME heuristic ("reversion" in the name), not by the rule.
- Map version 2 exists because version 1 filed families by shape and not by rule (CL-30).
- Planted break: add a continuation family whose name does not say so, or a reversion family named
  otherwise, to `DEFAULT_FAMILIES`. A's list then silently mislabels its cells, and its pin test
  passes or fails for the wrong reason.
- Today A and C agree on all 336 plant cells.

**B breaks on the plants' own author and on our own prior finding.**
- The plant's docstring: TREND is *"the edge the trend families are FOR; reversal families should not
  own it"* (`scripts/plant_strategies.py`).
- On seed 20261108 B reads final FN 0.96 where A reads 0.92. The 12 extra cells are reversion
  families correctly refusing a trend. Every one of the 24 reversion TREND cells over the two
  newest seeds was refused on final.
- That is the exact defect CL-879 fixed in the power line ("1/24 where the true figure is 1/12").
- B is therefore a measurement of something the plant did not plant.

**D breaks on what the truth actually says.**
- The author says a reversion family *"should not own"* TREND. That does not say it is owed a fail.
- No plant sets the reversion families' expected outcome on a trend, so D invents a truth.
- Measured effect: D dilutes the NULL false-positive rate with cells whose truth is unknown.
  - Final FP 2/24 becomes 2/36.
  - KC4 FP over the two newest seeds goes from 13/48 = 0.27 to 15/72 = 0.21.
  - On seed 20261101, KC4 passed 2 reversion cells on TREND. D counts both as false positives,
    although no NULL was planted on them.

**C breaks only where the map does.**
- A family the map does not know raises `KeyError`. C must leave that cell out (owed None) and name
  it, as `plant_weekly.owed_to` returns None and the power receipt names the family.
- Its figures equal A's today. So C changes no number tonight. It changes where the fact is read
  from.

### 1.2 R-F193-2 — the window

The options (floor `MEASUREMENT_FLOOR = 20` per rate, ratified with H45, addendum 222):
- **A (as built):** the newest sound seeds, as few as reach the floor on both of final's rates.
  Today that is 2 seeds.
- **B:** every sound seed (7).
- **C:** the newest seed only.

| Option | seeds | final FN | final FP | KC4 FN | KC4 FP |
|---|---|---|---|---|---|
| A | 20261108, 20261101 | 23/24 (0.80, 0.99) | 2/48 (0.01, 0.14) | 13/24 (0.35, 0.72) | 13/48 (0.17, 0.41) |
| B | all 7 | 83/84 (0.94, 1.00) | 2/168 (0.00, 0.04) | 61/84 (0.62, 0.81) | 17/168 (0.06, 0.16) |
| C | 20261108 | UNMEASURED (12 < 20) | 2/24 (0.02, 0.26) | UNMEASURED | 4/24 (0.07, 0.36) |

A, slid back over history, takes each pair of adjacent seeds as if it were the newest:

| Pair | KC4 FP |
|---|---|
| 20261108 + 20261101 | 13/48 (0.17, 0.41) |
| 20261101 + 20261025 | 9/48 |
| 20261025 + 20261018 | 0/48 (0.00, 0.07) |
| 20261018 + 20261011 | 2/48 |
| 20261011 + 20261006 | 2/48 |
| 20261006 + 20260930 | 2/48 |

**Each option, broken alone.**

**B breaks on a measured change in the thing measured.**
- KC4's false-pass rate on NULL was 0 to 2 in 48 over every pair to 20261025. It is 13 in 48 over
  the newest pair. The intervals (0.00, 0.07) and (0.17, 0.41) do not overlap.
- B pools all seven seeds and reads 17/168 = 0.10 with interval (0.06, 0.16). That excludes the
  newest pair's own point estimate of 0.27.
- So B reports a KC4 that no longer exists. It averages the judge across the weeks it changed in.
- B also never forgets: an eighth seed moves B by 1/8 of a seed.

**C breaks on the floor.**
- One seed holds 12 owed TREND cells under A's label. The ratified floor is 20.
- So under C, FN on every gate is UNMEASURED every night, for as long as the harness keeps its
  sizing. The ratified measurement's central rate would never be quoted.
- (The CL-748 gate's own plant `--plant-one-seed-window` turns I2 RED for this reason.)

**A breaks on two things.**
- **(i) Age.** Its window is "the newest", whatever its age. Today that is 25 days old, and the
  receipt names the seeds but not their age. This is CL-1028's surface, and A does not cure it.
- **(ii) Straddling.** A window of two seeds can straddle a judge change, as the newest pair may.
  The basis names both seeds, so a reader can see it, but the rate is still a blend.
- A is the only option that both quotes FN and follows a change within two weeks.

### 1.3 Step-1 summary (no recommendation yet; that is step 3)

- **R-F193-1:** B and D each measure a truth the plant did not plant. A and C agree today, and differ
  in source: a copy pinned by name, against the ratified map.
- **R-F193-2:** B hides a measured KC4 change. C never quotes FN. A follows change but carries no age
  and may straddle a change.
