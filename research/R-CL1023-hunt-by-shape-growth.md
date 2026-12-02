# R-CL1023 — why mc_hunt_by_shape outgrew its 984 budget (route, differential, gap)

F118 / CL-1023, session A7, worktree wt-A7, 2026-12-02. The row is in the vault's `05-build/open-items.md`. It
says: *"run alone it slowed 2.2x on an unchanged gate file (its inputs grew); 5,780 s solo against a 5,170 s
budget"*.

## Route (R4, in order)

1. **Our own cached data.** The verdict store `data/governance/gate_verdicts.jsonl` gives hunt's GREEN durations
   by day, all on one gate digest (c48d0c56). They step between 11-18 and 11-21:

   | Days | GREEN durations (s) |
   |---|---|
   | 11-09 to 11-13 | 2,079 to 3,217 (one outlier, 4,972) |
   | 11-17 and 11-18 | 2,361, 3,064, 3,140 |
   | 11-21 | 4,474, 4,709 |
   | 12-01, solo (R-CL990-1 section 3.1) | 5,780 |

2. **The gate's own docstring** (`scripts/mc_hunt_by_shape.py`) names five invariants. Each stage was timed
   alone on the live inputs (derived from data, wt-A7 at c43f4339, 2026-12-02):
   - **I1:** one pass took 1,785.1 s. It used 103 of 112 sampled series (every 12th of 1,339 `*_daily.csv`).
     `main` runs I1 **twice**: once rule-keyed (the twin) and once shape-keyed (the plant).
   - **I2:** 0.0 s at m 330 and at m 420.
   - **I3:** 0.4 s per call at m 330, 0.5 s at m 420, and `main` makes three calls.
   - **I4:** 0.0 s, with 50 registry keys (10 on 10-22).
   - **I5:** 0.0 s.
   - So **I1 is the gate's whole cost**: about 2 × 1,785 = 3,570 s of today's run.

3. **The provenance and its scope.** The budget is 5,170 s: three times 1,723.3 s, recorded 2026-10-28. The
   recorded artifact at dd25f057 (2026-10-22) shows I1 then *"series_used": 85, "series_sampled": 89"* with 16
   effects. Today it uses 103 series with 30 effects.

4. **Who consumes the value.** Every close, promotion and attribution run that selects the gate (CL-990's
   reader).

## Differential (at least two candidate gaps, and what separates them)

- **H-CODE: the code I1 calls got slower.**
  - Between 10-28 and today, `scripts/run_specifications.py` (the `SINGLE` and `GRIDS` that I1 runs) changed
    in many commits.
  - The loop's EFFECTS grew from 22 to 30.
- **H-COUNT: the inputs grew.** There are more cached daily series (85 used, now 103) and more effects per
  series.
- **H-LOAD: the machine got busier.** The step from 11-21 coincides with the period CL-946 measured the gate
  slots oversubscribed.

**What separates them.** The same 6 series (`every_k` 12, the first 6) were timed through the gate's own `i1`.
Each run imported one of four code versions, exported with `git archive` into the scratchpad: 10-28
(ab9a913c), 11-17 (299cb845), 11-21 (be4a4175) and HEAD. There were three interleaved rounds (derived from
data, 2026-12-02):

| Round | 10-28 (22 effects) | 11-17 (27) | 11-21 (30) | HEAD (30) |
|---|---|---|---|---|
| 1 | 124.7 s | 122.0 | 140.4 | 119.2 |
| 2 | 97.6 | 100.2 | 99.5 | 89.5 |
| 3 | 87.3 | 90.4 | 86.0 | 82.8 |

**The reading:**
- **H-CODE is refuted.**
  - Within each round, the four versions sit within about 15% of each other, and HEAD is the fastest in every
    round, despite 36% more effects than 10-28.
  - The code got no slower per series: more effects, but cheaper per effect.
- **H-LOAD is strong.**
  - The same code moved 30 to 45% between rounds, minutes apart.
- **H-COUNT is real but moderate.**
  - The series used went from 85 to 103: 1.21x the I1 work at a fixed cost per series.
  - The record's step from about 2,200 s to 4,474 s (2x) and the solo 5,780 s (12-01, nightly gates holding
    every slot) are more than 1.21x explains, so the rest is load.

**Agreement:** the store and the A/B agree that the code is not the growth. They disagree on how much is load,
because no record before 12-02 carries the machine's load.

## Gap (R3)

**What is missing.** The gate has no bound on its own input growth, and it does I1's work twice.
- I1's sample is every 12th cached daily series, so it grows with the cache, which the catalogue keeps filling
  (`adaptive_apex/prospecting/catalogue_discovery.py`).
- The twin and the plant compute IDENTICAL per-series verdicts, `verdict[eff]` for every effect. Only the
  final keying differs (`(shape, eff)` against `shape`). Yet `main` calls `i1_inherited_verdicts` twice, and
  each call recomputes every position on every series.

**What the system does today in its absence.** Every selection pays I1 twice. Its time grows with the cache,
and under load it overruns the 984 budget, as CL-990's reader showed.

**The cure proposed (not yet built):** compute each series' `verdict` map once and derive BOTH readings from
it.
- The check is unchanged: the same series, the same verdicts, the same two keyings, and the same printed
  readings.
- The saving: about half of I1, roughly 1,800 s at today's load.
- **What it does that the check does not require (R3):** it removes the duplicated work at its source for
  every future growth of the cache, rather than widening a budget to fit one run.
- **Breaks on:**
  - (a) a plant that SHARES the twin's computation could hide a plant that no longer runs. The R-24 rule wants
    the plant to turn RED on the same path. Answer: the shared part is the per-series verdict, which the plant
    never varied. The plant's own act, the shape keying, still runs separately and must still read RED.
    Proved by a planted test: the old and the new gate print identical I1 readings on a fixed slice.
  - (b) growth goes on. Halving buys headroom, not a bound. A bound on the sample (a fixed count, not every
    12th) would change what the check measures, and that is §46.3's route, not this build's. It is
    reported, not taken.
- **Classification:** a gate's internal efficiency, with no figure, threshold or ruled number moved. Inside the
  delegation interval.

## Sources (graded; carried from R-CL990-1 step 2, where each quote was confirmed in full text)

| Grade | Source | What it says | Scope | Used for |
|---|---|---|---|---|
| A | Eck, Palomba, Castelluccio, Bacchelli, ESEC/FSE 2019, ar5iv 1907.01466 | *"the size of a single test grew over time without adjusting the max runtime value"*; the fixes include *"the addition of code that make the test faster"* | What developers did, not whether it worked. The "made faster" share rests on 4 cases | the growth class (H-COUNT), and that "make it faster" is a recognised cure |

**Against:**
- Eck's most frequent fix is raising the timeout (85%).
- Here that is CL-990's O2, which R-CL990-1 section 3.1 measured infeasible on cost. So the sources' majority
  cure does not apply, for a reason measured on our stores.

**Simulation leg:** scripts/mc_hunt_by_shape.py

- The A/B above is the gate's OWN `i1_inherited_verdicts`, run on four exported code versions over one fixed
  slice.
- The build's planted run will be `tests/test_cl1023_hunt_i1_once.py`. It shows the old and the new gate print
  identical I1 readings, twin and plant, on a fixed slice, and the plant still RED.

## Build and proof (2026-12-02, session A7)

**The change, in `scripts/mc_hunt_by_shape.py`:**
- `_i1_series_verdicts` computes each sampled series' verdicts once.
- `_i1_reading` derives the twin's (rule-keyed) reading or the plant's (shape-keyed) reading from them.
- `i1_both` returns both readings from one pass, and `main` calls it.
- `i1_inherited_verdicts` keeps its signature and output.
- The R24 literal, the plants, the readings and the verdict are unchanged.

**The plant (FIX_DRILL step 12):** `tests/test_cl1023_hunt_i1_once.py`, with two tests on a synthetic cache of
4 series.
- **On HEAD 8c38c1f1 (before the change):** 2 FAILED. There was no `i1_both`, and the twice-run path read every
  series twice.
- **After the change:** 2 passed. The readings are equal field for field, the plant's disagreement is non-zero
  (it still turns RED), and each series is read once.

**On the shipped path (derived from data):** the committed HEAD gate's I1 run twice, against the new
`i1_both`, on 12 real live-cache series (`every_k` 12):
- equal twin readings, and equal plant readings;
- plant disagreement 120;
- **245.6 s old, against 130.3 s new (0.53x).**

**Tests:**
- focused: 16 collected, 16 passed (`tools/suite_time.py focused` on both paths);
- `tests/test_artifact_records.py` and `tests/test_r24_two_way.py`: 28 collected, 28 passed.

**What this does NOT do:** bound the growth. The sample is still every 12th cached series, so a cache that
keeps growing will regrow the run. That bound would change what the check measures, which is §46.3's route.
CL-1023 stays the record of it, and the budget is left as ruled.
