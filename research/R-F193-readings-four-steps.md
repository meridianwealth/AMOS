# R-F193-1 and R-F193-2 — the four steps behind H45's two plant readings

Session A11, worktree wt-A11, 2026-12-03. F193-GATE-MEASUREMENT-UNCALLED, rows CL-748 and CL-781.


**Simulation leg:** scripts/mc_rf193_readings_v2.py (section 5; scripts/mc_rf193_readings.py, section 4, is superseded and read by no verdict)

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

## 2. Step 2 — the sources, fetched, quoted from full text, and graded

Gathered 2026-12-03 by a research leg. Every quote below was then re-checked against the page itself, not
against the fetch tool's summary, which twice wrongly reported a present sentence as absent. Grades are on
addendum 411's scale: A peer-reviewed and replicated, B practitioner self-published, C marketing or
anecdote, E worth pre-registering. A source read as abstract only cannot carry a quote here; it is listed
and marked NOT USED.

| # | Source | Read | Grade | Used |
|---|---|---|---|---|
| 1 | Sepp & Lucic (2026), "The Science and Practice of Trend-Following Systems", arXiv:2607.19497v1 | full text (HTML), sections 1-6 | E-shaping: unrefereed preprint by practitioners; what they sell not verified, so not graded B | USED |
| 2 | Bouchaud et al. (2017), "Black was right: Price is within a factor 2 of Value", arXiv:1711.04717 | full text (ar5iv) | unrefereed preprint; authors' employer not verified, so not graded B | USED (argues the other way, by horizon) |
| 3 | Hornung et al. (2023), "Evaluating machine learning models in non-standard settings", arXiv:2310.15108v1 | full text, section 3.4.2 | unrefereed preprint, academic authors | USED (argues against both ends of the window) |
| 4 | Thulin (2013), "The cost of using exact confidence intervals for a binomial proportion", arXiv:1303.1288 | full text (ar5iv), section 2.3 | preprint (journal version not verified) | USED |
| 5 | Moskowitz, Ooi & Pedersen (2012), "Time series momentum", JFE 104(2) | abstract-only (PDF unreadable in this run) | A by venue | NOT USED |
| 6 | Lo & MacKinlay (1990), "When are contrarian profits due to stock market overreaction?", RFS 3(2) | abstract-only (scanned PDF) | A by venue | NOT USED |
| 7 | Brown, Cai & DasGupta (2001), "Interval estimation for a binomial proportion", Stat. Sci. 16(2) | abstract-only (full text empty) | A by venue | NOT USED (its recommendation reaches us second-hand through #4's citation) |
| 8 | Gama et al. (2014), "A survey on concept drift adaptation", ACM CSUR 46(4) | not read (403) | A by venue | NOT USED |

**The quotes (full text, verified verbatim).**

- **#1, abstract:** *"We analyze the expected return under fractional ARFIMA processes and show that TF systems are
  profitable when the long-term autocorrelation is positive, even under short-term mean reversion."*
- **#1, section 6.1 "White Noise":** *"Thus, a TF system under white noise can be profitable only if the mean μ
  is not zero."*
- **#2, abstract:** *"We provide further evidence that markets trend on the medium term (months) and
  mean-revert on the long term (several years)."*
- **#3, section 3.4.2, "(Adaptive) windowing":** *"If the window size is too small, the training data will have
  too few observations, resulting in unstable ML models."* and *"In contrast, if the window size is too large,
  the training data will include observations too disparate in distribution from the current
  observations."*
- **#4, section 2.3:** *"The Wilson score interval has favourable coverage and length properties and is often
  recommended for general use (Brown et al., 2001; Newcombe, 2012)."*

### What the full texts change against step 1

**R-F193-1.**
- #1 says a trend follower's edge on a planted trend is the plant's drift or long-lag positive
  autocorrelation. Our TREND plant is *"a block drift that flips sign with persistence ~120 bars"*
  (`scripts/plant_strategies.py`), so it is exactly what a continuation family is FOR. That supports owing it
  a pass. It confirms A and C's semantics and is the full-text ground under the plant author's sentence.
- #2 argues the other way, by horizon: trend and reversion coexist at different horizons. So nothing in
  the literature makes a reversion rule's TREND cell a FAIL. A reversion rule whose horizon is longer than the
  planted persistence could still earn something. That is the full-text reason D (owed a fail) has no truth
  to stand on: the honest label for a reversion family on TREND is "no truth", left out. This is
  A's and C's treatment.
- No source bears on A against C. They differ in where the bias is read, not in what it is. That is the
  estate's own rule (one copy; the ratified map, version 2), and step 3 decides it on that ground.

**R-F193-2.**
- #3 states both breaks step 1 measured, in general form. Too small a window is unstable (option C: here, not
  even quotable under the floor). Too large mixes in a distribution that no longer applies (option B: the
  KC4 shift hidden by the 7-seed pool). The trade-off it names is the one A strikes.
- #3 cites adaptive windowing (ADWIN, Bifet & Gavaldà 2007, not fetched) as a way to choose the size from the
  data. That would be a new mechanism with its own threshold, a new number in a decision path, so it is
  recorded and not proposed.
- #4 grounds the intervals step 1 printed (Wilson) and notes that no interval reaches nominal coverage
  everywhere. At the floor of 20 a Wilson interval is still about ±0.1 to ±0.2 wide (derived, Wilson
  formula, z = 1.96). So the floor makes a rate quotable, not precise. Every receipt should carry its
  denominator, which `gate_receipt` already does.
- No source endorses 20 as such. The floor is the ratified H45 figure (addendum 222), not this note's choice,
  and it is not re-opened here.

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements considered

- **R-F193-1, C refined (C').** `_owed` reads the bias through `plant_weekly.owed_to`, the reading F20 / CL-879
  already uses for the power line. It maps:
  - owed_to True to owed a pass;
  - owed_to False (a family the map files as not continuation) to NO TRUTH, left out. This is not a fail;
    step 2's #2 is why;
  - owed_to None (a family the map does not know) to no truth, left out, and NAMED in the receipt's basis,
    so a new family can never be silently labelled.

  `TREND_FAMILIES` stays as a name, because its pinned test reads it (S2: no test edited by range). A new
  test pins it equal to the map's continuation set over the harness's `DEFAULT_FAMILIES`, so the copy can
  no longer drift unseen.
- **R-F193-2, A refined (A').** The window rule is unchanged. Each receipt's basis now also states the
  window's AGE: the newest seed's day against `run_on`, in days. A seed is its run day
  (`plant_weekly.fresh_seed`: *"the run day as an integer"*), so the age is derived from the record with no
  clock read (S8). The receipt also states whether the window holds more than one seed, so a reader sees
  when the rate blends weeks.

  There is no threshold on the age and no alarm. A threshold would be a new number in a decision path, and
  H45 never alarms. The alarm on a stale harness is CL-1028's, which is logged and owned elsewhere.
- **Considered and not taken:**
  - adaptive windowing (ADWIN, step 2 #3): a new mechanism with its own confidence parameter;
  - a fixed K-seed window: a new number that breaks if the harness is resized;
  - D's owed-a-fail label: it invents a truth (step 1.1, step 2).

### 3.2 The recommendation, each with its reason

- **R-F193-1: C'.** The reason: it measures exactly the cells the plant's truth speaks to (A's semantics,
  grounded in full text by step 2 #1 and #2). It reads that truth from the one ratified, versioned source
  the estate already uses for the same question (shape map v2, via `plant_weekly.owed_to`), and not from a
  name-pinned copy. Break-test item "an existing module it duplicates" fails A and passes C'. B and D are
  dropped: each measures a truth the plant did not plant.
- **R-F193-2: A'.** The reason: it is the only option that both quotes FN at the ratified floor and follows
  a measured change within two seeds (step 1.2: the KC4 shift that B hides). The refinement makes its one
  real break visible, the age that CL-1028 has made 25 days, without adding a number. C is dropped
  because it never quotes FN. B is dropped because it hides the change.

Both recommendations move no figure tonight. C' equals A on all 336 plant cells today (step 1.1). A' changes
only the receipt's words.

### 3.3 What step 4 must be able to overturn

- **R-F193-1.** On a planted world where the map files a family differently from its name, C' must label
  every cell by the map, and the name-pinned list must be the one that mislabels. If C' mislabels, or if both
  agree, the recommendation's reason is void.
- **R-F193-2.** On planted worlds where the judge's true FP rate changes between seeds, A's window must
  track the newest rate better than B and must quote FN where C cannot. If B tracks it as well, the reason
  is void. The age stated must equal the planted age in every world.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**The gate.** `scripts/mc_rf193_readings.py`, committed alone after this section. It has an R24 literal, a
fixed seed of 7 and a fresh seed (the run day as an integer). Every arm drives the SHIPPED functions:
`gate_measurement._owed`, `plant_window`, `measure_gate` and `measurement_receipts`. They run over sealed
seeds written to a scratch folder in the plant store's own file shapes. Each plant changes one function
on that path and nothing else.

**Deciding inputs:** mislabel_worlds, drift_worlds, multi_seed_worlds

Each is counted from the world generator BEFORE any outcome is scored, and carried in the record's
`feasibility` block through `prereg_feasibility.require_inputs` (`times_entry`, minimum 1, the logical
floor). A count of 0 refuses the run before scoring.

**ARM T: the truth label (R-F193-1).** 400 worlds.
- Each world has 4 to 6 families with neutral names (`fam_<i>`). Each family is given a shape-map bias,
  continuation or reversion, at random, and the world's map is installed as `shape_family_map.bias_of`
  for the drive.
- In a *mislabel world* (about half), at least one family's NAME says the opposite of its bias: a
  continuation family named `<x>_reversion`, or a reversion family named without it.
- One more family is unknown to the map in a third of worlds.
- TREND cells pass with probability p_c (continuation) or p_r (reversion), and NULL cells with p_n. These
  are drawn as in the CL-748 gate: p_c in U(0.02, 0.6), p_r and p_n in U(0, 0.1). Each world has 2 seeds
  of 6 TREND and 6 NULL symbols.

The invariants:
- **T1, ACCURATE:** where final's FN is quoted, it lies within 3 standard errors of the planted 1 - p_c in
  at least 95% of worlds, and the mean signed error over them is within 0.02. These are the CL-748 gate's
  I1 bounds, carried unchanged.
- **T2, MAP NOT NAME:** in every mislabel world, the set of families whose TREND cells the shipped reader
  counts as owed equals the map's continuation set exactly.
- **T3, UNKNOWN NAMED:** in every world with an unknown family, none of its cells is counted, and the
  family is named in the H45 receipts' basis.
- **Plant `--plant-name-rule`:** `_owed` uses the name rule (a family is a trend family iff "reversion" is
  not in its name). T2 goes RED.

**ARM W: the window (R-F193-2).** 400 worlds.
- Each world has k seeds, k in 1..6. Seed days are a run day minus 7j, and the run day sits 0 to 40 days
  after the newest seed.
- In a *drift world* (about half, k >= 3), the judge's true NULL false-pass rate steps from p_old in
  U(0, 0.05) to p_new = p_old + U(0.15, 0.35) at the newest one or two seeds. Otherwise it stays constant.
- TREND cells pass at p_c as in arm T, with the real four families and the real map.

The invariants:
- **W1, TRACKS CHANGE:** over drift worlds, the mean absolute error of the shipped window's final FP
  against the newest seed's true rate is smaller than the same error of the all-seed pool (option B),
  computed by the gate over every seed.
- **W2, QUOTES FN:** FN is quoted in every world with k >= 2 and in no world with k = 1. In every k >= 2
  world it is quoted where the newest-only option (C) does not quote it. This is the CL-748 gate's I2,
  restated.
- **W3, AGE STATED:** every H45 receipt's basis states the window's age in days. It equals the planted run
  day minus the newest window seed's day, in every world.
- **Plant `--plant-all-seeds`:** the window takes every sound seed. W1 goes RED.
- **Plant `--plant-no-age`:** the receipt omits the age. W3 goes RED.

**THE VERDICT.** GREEN iff T1 to T3 and W1 to W3 all hold, on seed 7 and on the fresh seed. Each plant
must turn its invariant RED.

**PREDICTIONS.**
- **On HEAD (ebda18d6), before the build:**
  - T2 RED: the shipped `_owed` reads the hard-coded list, so a neutral-named continuation family is never
    owed.
  - T3 RED: no unknown family is named.
  - W3 RED: no receipt states an age.
  - T1, W1 and W2 hold, so the verdict is RED.
- **After the build:** GREEN, with every plant RED on its own invariant.

**What decides.**
- If T2 or T3 is RED after the build, C' is not what was built, and R-F193-1's recommendation stands
  unproven.
- If W1 is RED after the build (the pool tracks change as well as the window), R-F193-2's reason is void.
  That is recorded, and the recommendation is withdrawn rather than re-argued.
- A RED on HEAD is the expected reading, not a finding.
- A plant that does not turn RED means the gate cannot see that break. The gate is then repaired by a new
  pre-registration, never in place.

**Materiality.**
- T1's 0.02 and the 3-SE / 95% bounds are the CL-748 gate's (addendum 1342), chosen a priori there and
  not re-chosen.
- W1 compares two errors on the same worlds, and the drift step of at least 0.15 is chosen a priori. It
  is the smallest step step 1 measured on the live store: KC4 FP from 2/48 to 13/48, about 0.23, rounded
  down to keep the test conservative.

## 5. Step 4a, amended pre-registration (the committed gate's T3 count is wrong; before the scored record)

*Dated amendment, 2026-12-03, session A11. Section 4 stands as committed (973dc2ee). This section amends ONE
clause of it and names a NEW gate file, so the gate first committed under section 4 (bef6f39b) is never
edited in place, as section 4 itself requires.*

**What was found, and how.**
- Smoke runs of 40 worlds were made: on HEAD after bef6f39b, then after the build in the working tree.
- After the build, T3 read RED while T1, T2, W1, W2 and W3 held.
- Traced to the gate, not the build. In a world with 4 or more continuation families, one seed already
  holds 24 owed TREND cells and at least 20 NULL cells. So the ratified window stops at ONE seed, as R-F193-2
  says it must. The gate's T3 expected the counts of TWO seeds, `2 * 6 * len(cont)`.
- Measured on seed-7 world 9 (4 continuation families of 5 known): the shipped window was one seed. Its
  24 owed and 30 truth-negative cells are exactly one seed's worth, the unknown family was named, and the
  gate's expectation was 48 and 60.

**Disclosure.** That smoke run was scored, so this amendment is made after seeing outcomes. It changes only
T3's expected count: from the counts of two seeds to the counts of the seeds the shipped window actually
read. No threshold, invariant, plant, world generator or deciding input changes. A reader may hold the
amendment to that.

**The amended clause.**
- **T3, UNKNOWN NAMED:** in every world with an unknown family, the window's final truth-positives equal
  `6 * |continuation set| * |window seeds|`, and its truth-negatives equal `6 * |known families| * |window
  seeds|`, so no unknown cell is counted. The family is also named in every H45 receipt's basis.

**The gate.** `scripts/mc_rf193_readings_v2.py`, committed alone after this section. It is
`scripts/mc_rf193_readings.py` with T3's two expected counts multiplied by the window's seed count in place of
2, and its docstring and R24 renamed. Everything else in section 4 governs it unchanged: the arms, the
other invariants, the plants, the seeds, the deciding inputs (mislabel_worlds, drift_worlds,
multi_seed_worlds) and the predictions. The superseded gate stays on record and is read by no verdict.

**Predictions for the v2 gate.**
- **On the pre-build code (bef6f39b, run from an exported copy):** RED. T2, T3 and W3 are RED, and T1 is
  RED too, which section 4 did NOT predict. With neutral family names the pre-build reader owes nothing on
  TREND, so FN is never quoted. That is the same fault as T2, seen from T1, and is recorded as a
  prediction miss of section 4.
- **After the build:** GREEN on seed 7 and on the fresh seed, with each plant RED on its own invariant.

## 6. Step 4c — results, against the pre-registration 973dc2ee as amended by 80caf2bf

**The gate.** `scripts/mc_rf193_readings_v2.py`, first committed at 9322c78b, alone, after the amendment, and
not edited since.

**The records.** All under `artifacts/mc_rf193_readings_v2/`. Each carries the o4e `feasibility` block,
read before scoring:

| Record | Run | Verdict | What read RED |
|---|---|---|---|
| `seed7_prebuild_bef6f39b.json` | seed 7 on the pre-build `gate_measurement.py` (bef6f39b, exported copy) | RED | T1, T2, T3, W3 |
| `seed7_built.json` | seed 7, built | **GREEN** | nothing |
| `seed20261203_built.json` | fresh seed 20261203, built | **GREEN** | nothing |
| `seed7_plant_name_rule.json` | `--plant-name-rule` | RED | T1, T2, T3: its own T2, and T1 is biased +0.142 |
| `seed7_plant_all_seeds.json` | `--plant-all-seeds` | RED | W1 only: window error 0.1655 = pool error 0.1655 |
| `seed7_plant_no_age.json` | `--plant-no-age` | RED | W3 only |

**Feasibility, read before scoring.** It was counted from the generated worlds, minimum 1 each:

| Seed | mislabel_worlds | drift_worlds | multi_seed_worlds |
|---|---|---|---|
| 7 | 198 | 129 | 342 |
| 20261203 | 212 | 117 | 337 |

No input was infeasible.

**The figures, built.**

| Figure | Seed 7 | Fresh seed 20261203 |
|---|---|---|
| T1: final's FN within 3 SE of the planted rate | in 100% of quoted worlds | in 100% of quoted worlds |
| T1: mean signed error | -0.0025 | +0.0007 |
| W1: mean absolute FP error, shipped window | 0.0964 | 0.0894 |
| W1: mean absolute FP error, all-seed pool | 0.1655 | 0.1561 |

The W1 errors are over the drift worlds, 129 and 117 respectively.

The other invariants:
- T2 held in every mislabel world.
- T3 held in every unknown-family world, under the amended count.
- W2 held in all 400 worlds.
- W3 held in all 400 worlds.

**Against the predictions.**
- Pre-build: RED as predicted on T2, T3 and W3. T1 was also RED, which section 4 did not predict and
  section 5 recorded before this run. With neutral names the pre-build reader owed nothing on TREND, so FN
  was never quoted.
- Built: GREEN on both seeds, as predicted.
- Every plant turned its own invariant RED, as predicted.
- `--plant-name-rule` also turned T1 and T3 RED. That is expected: a name rule mislabels the cells T1 counts,
  and its unknown family is owed by name. It is not a gate defect.

**What the results decide, by the pre-registration's own words.**
- **R-F193-1:** T2 and T3 hold after the build, so C' is what was built, and the recommendation's reason
  stands. The truth is read from the ratified map. A mislabelling name never moves it. A family the map
  does not know is left out and named.
- **R-F193-2:** W1 holds. The window tracks a planted judge change with about 58% of the pool's error on
  both seeds (0.0964 / 0.1655 and 0.0894 / 0.1561), and W3 holds. So the recommendation stands with its
  reason.
- Neither result moves a live figure. On the live store C' equals the pre-build labels on all 336 cells
  (step 1.1). The window is unchanged, and the receipts now carry its age: tonight it would read 25 days
  (seeds 20261108 and 20261101, a blend of weeks). That is CL-1028's harness stall made visible.

**The proof in code.** Build fc320f9d. `tests/test_rf193_readings.py`: 7 collected, 7 passed.
- On bef6f39b's `gate_measurement.py`, three plants are RED.
- The no-age twin errors for want of `window_age`.
- The map pin and two twins pass.
- Focused (test-select-4 direct, 17 files for the 5 changed paths): 276 collected, 276 passed.

**Agreement:** the three legs agree.
- Step 1 (the store) shows that B and D measure truths the plant did not plant, and that the pool hides a
  real KC4 shift.
- Step 2 (the literature) grounds both in full text: trend followers are owed a planted drift, no source
  makes reversion owed a fail, and both too small and too large a window fail.
- The simulation confirms C' and A' on the shipped path and turns every plant RED.

They disagree in one place, and it is stated rather than resolved. No leg endorses 20 as a floor. That is
~~H45's ratified figure (addendum 222)~~ the estate's matured-N floor of M-R2/M-R3, reused into the health
checker under addendum 199 (struck and corrected 2026-12-03, see the dated correction at the end), and it is
not re-opened here. At 20, a Wilson interval is still about
±0.1 to ±0.2 wide.

RULINGS: R-F193-1 (C') and R-F193-2 (A') stay PROVISIONAL, built, and go to amos-assistant with this note as
their four steps; nothing is ruled by this note.

*Dated correction, 2026-12-03 (session A11), found by `tools/verify_claims.py` on this note (verdict WRONG):* this
note says three times that the floor of 20 is *"ratified with H45, addendum 222"*: in step 1.2, in step 2 and in
step 4c. ~~That is wrong.~~ Addendum 222 ratifies H45 (measure-and-recommend) and never names 20. The floor's own
source is `adaptive_apex/health/gate_measurement.py` `MEASUREMENT_FLOOR`: *"the estate's matured-N floor (M-R2/M-R3's
20, nothing new chosen)"*, the same bar `adaptive_apex/health/allocator_learning.py` `MATURED_FLOOR` carries
(*"n below 20 is not matured"*). Its reuse into the health checker was recorded in ledger addendum 199. No
conclusion moves: the floor stays an existing figure that this note neither chose nor re-opened. Only its
citation is corrected. Nothing above is rewritten.
