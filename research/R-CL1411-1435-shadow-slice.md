# R-CL1411-1 — how large is the shadow slice, and how is the rotation seeded? and CL-1435 — who re-derives the exploration slice? (F330 / CL-1411, CL-1435, PROVISIONAL)

Session A14, worktree wt-A14, 2026-12-11. Cluster F330-SHADOW-SLICE-OFF-PREREG, handed by amos-assistant 2026-12-11.
Contract Q7 (Hussain, "yes for q7", `research/R-FABRIC-CONTRACT-2026-12-10.md` row Q7) made
`data/prospecting/shadow_preregistration.md` the ruled pass condition for C-D7. `fix_loop.py take` refused both rows
("not a live row in the queue"): they are door rows, not checker rows, so the claim on the hub is the record.

**Simulation leg:** scripts/mc_cl1411_shadow_slice.py

## Route (R4)

**CL-1411, the claim.** The shadow challenge runs off its own pre-registration. FILE
`adaptive_apex/prospecting/focus_allocator.py`, QUOTE `n_shadow = max(1, int(SHADOW_SLICE * len(focus)))` and
`offset = rotation_seed % len(rest_sorted)`; FILE `scripts/run_prospecting.py`, QUOTE
`rotation_seed=sum(ord(c) for c in tick),`; against FILE `data/prospecting/shadow_preregistration.md`, QUOTE
`| shadow slice | 10% of L0/L1 looks per tick |` and `seed = tick ordinal`.
- Step 1 (our cached data): the step-1 replay below reproduces A6's figures exactly on the live ledger.
- Step 2 (the docstring): the code's comment says *"Pre-registered shadow parameters — mirrors of
  data/prospecting/shadow_preregistration.md"*. It claims to mirror the pre-registration and does not: 10% is applied to
  the COUNT OF FOCUSED PATCHES (8, floored to 1), and the seed is a character sum. **Clause (a): a contradiction between
  two owners is the finding.** Step 2 answered.

**CL-1435, the claim.** The exploration slice is sized once and never recomputed. FILE
`adaptive_apex/prospecting/exploration_slice.py`, QUOTE *"Frozen within a phase, re-derived at each boundary."*; no
caller of `build_slice` anywhere in `adaptive_apex/`, `scripts/` or `tools/` (grep, 2026-12-11).
- Step 2 (the docstring) states the intent: re-derive at each boundary. Unbuilt intent.
- Step 4 (who CONSUMES the value) changes the claim's weight: **nothing reads `slice_fraction` or `instruments`**. The
  only readers of `exploration_slice.json` are `boundary_learning.step_weights` / `_step_by_class` (keys `arms` and
  `n_floor`, the latter defaulting to the ruled 384 anyway) and A13's `vindication_arms.write_arms`. So "every tick
  since sizes the challenger slice from September's activity" is not what happens: no tick sizes anything from it.
  The fraction is a report with no reader. That is recorded, not explained away (clause b): the docstring's *"the
  slice file the daemon consumes"* has no consumer, a second unbuilt intent.
- Step 1 (our data), on the re-derivation itself: run as shipped against the live stores (scratchpad probe,
  2026-12-11), `build_slice` writes `visits_per_day` **52,517.4** and `screen_reach` **0.037**. FILE
  `exploration_slice.py` `measured_throughput`, QUOTE `if "|" in cell and cell.count("|") >= 3:` and
  `n_days = max(1, len(days)) if days else 8  # measured span fallback`. A 1d cell today is
  `INSTRUMENT|family|YYYY-MM-DD` (two pipes), and that date is the DATA window's date (2022-02-04 to 2026-12-11), not
  the visit day; the three-pipe cells are all intraday (`|@`) and are skipped first. So **no day is ever counted and
  the divisor is the constant 8**: 420,139 1d visits / 8. **Clause (c)**: "measured" on the record says a
  measurement exists; this one is a constant. Wiring the caller alone would write a figure 13x too high.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

Script `research/measure_cl1411_shadow_slice.py` (read-only), record `artifacts/cl1411_shadow_slice/step1_run1.json`,
over the live `data/prospecting/fabric_ledger.jsonl` (the release r20261207-0ba5bb7 writes it): 122 allocating ticks,
86 since 2026-09-18. Every tick: 43 patches indexed, 8 focused, 35 passive; **941 sentinel (L0) looks a tick, one per
cached node, every node every tick; no L1 look has ever been written** (LOOK stages on the ledger: sentinel 94,779,
hand_off 9,712). A passive patch's looks run from 1 to 331 (2026-12-11), skew heavy: two patches carry 576 of 941.

**The options for the slice (CL-1411).**
- **O1** shipped: one patch per tick, seed = character sum of the tick id.
- **O2** one patch per tick, seed = tick ordinal (the count of allocating ticks before this one).
- **O3** seed = tick ordinal; walk the rotation from the offset, take the first patch always, then every patch whose
  L0 looks still fit inside 10% of the tick's L0 looks.
- **O4** seed = tick ordinal; walk the rotation until the taken L0 looks reach 10%.

| rule | share of the tick's L0 looks (median, min, max) | ticks >= 10% | challengers a tick (median, max) | always-passive patches never challenged (of 25) |
|---|---|---|---|---|
| O1 | 0.0181, 0.0010, 0.3609 | 15 of 86 | 1, 1 | **10** |
| O2 | 0.0042, 0.0010, 0.4492 | 6 | 1, 1 | 0 |
| O3 | 0.0994, 0.0972, 0.4492 | 17 | **19, 26** | 0 |
| O4 | 0.3771, 0.1000, 0.4603 | 86 | 12.5, 24 | 0 |

O1 reproduces A6's measurement exactly (median 0.0181; the same ten patches: equity/IN/tech, JP/discretionary,
TW/semis, UK/health, UK/staples, UK/unclassified, US/discretionary, US/energy, US/industrials, US/materials).

**Each option, broken alone.**
- **O1 breaks** coverage: the character sum of a date string mod 35 visits a narrow band of residues (consecutive
  dates differ by one character), so ten patches were never challenged in 86 ticks. It also measures the slice in
  patches, not looks.
- **O2 breaks** the slice's size: one patch is a median 0.4% of the looks, not 10%. It mends coverage only: every
  passive patch is first in the rotation once every 35 ticks.
- **O3 breaks** on the comparator, not the slice. Comparator d was ruled (13089836) for the challenge as it ran:
  ONE challenger a tick against the weakest focused patch. Live, with one challenger, d promoted on 5 of the 25
  challenge days since 2026-11-17 (31 promotions on 27 of 101 challenge days in all). O3 puts a median 19 challengers
  against the same opponent at the same 0.80 bar and keeps the first that clears it: the chance that SOME challenger
  clears the bar grows with the count while the cap holds the promotions at one, so the cap binds on most ticks and
  the slot changes hands nearly every tick (F170's one-tick tenure). Step 4 measures by how much.
- **O4 breaks** the same way and also overshoots: a median 37.7% of the looks, because the walk stops only after the
  patch that crosses 10%, and two patches hold 61% of all looks.

**The deeper finding the table shows.** The pre-registration's unit, "L0/L1 looks", has no lever in the code that
runs. L0 is exhaustive: `emission.run_tick` looks at every cached node of every patch every tick BEFORE the
allocator runs, so the shadow patch's L0 looks are spent whether it is challenged or not. L1 does not exist: the
attention ladder above L0 is never called (CL-1407, F327, held by A15). So "10% of L0/L1 looks per tick" can be read
only as "the challenged patches carry 10% of the tick's L0 looks": a statement about how many patches are re-read,
not about what is spent. The pre-registration was written (2026-09-02) for a fabric where the slice spends looks.

**The options for the re-derivation (CL-1435).**
- **P1** leave it: the file says 2026-09-04 for good.
- **P2** call `build_slice` at each boundary as shipped: it writes 52,517 visits a day (the constant-8 divisor above)
  and `slice_fraction` 0.0094. P2 replaces a stale figure with a wrong one, labelled "measured".
- **P3** call it at each boundary with the visit day read from the row's own run stamp `t` (rows with no `t` are
  counted and left out of the rate, said on the record), keeping every key it does not own (`arms`,
  `arms_measured_on`, A13's F331). Measured 2026-12-11: 234,840 rows carry `t` over 60 days (2026-10-13 to
  2026-12-11), **3,914.0 visits a day**, screen reach **0.0237** (the ratified prefixes `screen:`, `judged:`,
  `pilot:`; today's outcomes are mostly `gate:` and `no data:`), so `slice_fraction` **0.1975** against September's
  0.0404. 185,299 older rows have no `t`.
- **P3 breaks** only in what it cannot do: the fraction still has no reader. P3 makes the boundary's report true;
  it does not make the daemon draw a table sample. That half is a consumer that would change what the creation loop
  spends its visits on: the universe and spend, so the sitting's (step 6 below), logged as a leftover, not built.

## 2. Step 2: the sources, graded and quoted

**Four-step: step 2 of 4**

One research leg (a research-leg agent of session A14, 2026-12-11) read these. Grades by addendum 411's scale. Not
retrieved, so NOT cited: Auer et al. 2002, Sutton & Barto, Lattimore & Szepesvari, Lee & Shen 2018 (login, decode or
certificate failures). The question: how large should a fixed exploration share be, and what happens when many
challengers meet one incumbent at a fixed per-comparison bar?

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | S1 Chou, Gray, Bibaut, Ejdemyr, Kallus, "Evaluating Decision Rules Across Many Weak Experiments", KDD 2025, https://arxiv.org/html/2502.08763v2 (Netflix and Cornell authors; peer-reviewed venue) | *"since winning arms are sometimes chosen due to noise, the underlying treatment effects of winning arms are likely smaller than the raw historical lifts suggest"* | A challenger promoted for clearing a bar overstates its rate; more challengers, more chances to be chosen by noise. The paper does not measure how the bias scales with the count of arms |
| A | S2 NIST/SEMATECH e-Handbook, Bonferroni, https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm | *"the Bonferroni inequality insures that the overall confidence coefficient is at least \(1 - \alpha\)."* | A per-comparison threshold held fixed does not hold the family's error; frequentist, not a posterior bar |
| A (argues the other way) | S3 Gelman, Hill & Yajima 2012, "Why we (usually) don't have to worry about multiple comparisons", https://arxiv.org/abs/0907.2478 | *"the problem of multiple comparisons can disappear entirely when viewed from a hierarchical Bayesian perspective"* | d's prior (strength 500, centred on the class's pooled rate) is partial pooling, so d may need no correction. Its scope: the pooling must do the work; it does not speak to keeping the first of k that clears an unshrunk bar |
| B | S4 Kuleshov & Precup 2014, "Algorithms for multi-armed bandit problems", https://arxiv.org/abs/1402.6028 (preprint; sells nothing; one study) | *"the performance of most algorithms varies dramatically with the parameters of the bandit problem."* | Any exploration share is tuned to the problem, not universal; 10% is an a-priori figure (the pre-registration already says grade E) |
| C | S5 Wikipedia, "Multi-armed bandit", https://en.wikipedia.org/wiki/Multi-armed_bandit | *"A typical parameter value might be ϵ=0.1"* | 10% is a conventional default, unsourced on the page. Never leaned on |
| C | S6 Wikipedia, "Dunnett's test", https://en.wikipedia.org/wiki/Dunnett%27s_test | *"designed to hold the family-wise error rate at or below α"* | Many-to-one is its own design (k treatments, one control); the shared opponent makes the comparisons correlated. Never leaned on |

**What the sources settle, and what they do not.** None measures our case. S1 and S2 (A) say a fixed per-comparison
bar does not hold across many comparisons and that the chosen winner is biased upward; S3 (A, the other way) says a
pooled Bayesian comparator may not need a correction. They disagree on whether O3 breaks d, and the disagreement is
exactly what our prior's strength decides. So it is grade E: **simulate the false-promotion rate at one challenger
against O3's count, under a null of equal rates, with d's ruled prior in place** (step 4). Decide on A: the
direction of the risk. Let B shape: 10% is a tuning figure. Never lean on C.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Reconciliation (code, vault, research).** The code runs one patch and a character-sum seed. The vault (Q7, the
pre-registration) rules 10% of L0/L1 looks and seed = tick ordinal. The research says a fixed bar weakens as
challengers multiply unless pooling holds it. They disagree for two named causes: **an unbuilt intent** (the seed;
the ladder that would give the slice looks to spend, CL-1407) and **a document written for a fabric that does not
exist yet** (the slice's unit is looks, and no look is allocated by the allocator today).

**The seed is not a question.** The pre-registration says seed = tick ordinal, Q7 ruled it governs, and O2 closes
the coverage defect (0 of 25 never challenged, from 10). Built as the pre-registration states: the ordinal is the
number of distinct allocating ticks before this one in the fabric ledger, so a missed day skips no residue and a
re-run keeps its ordinal. Not KC4-countable: the value is the pre-registered one; the code had departed from it.

**The size is the question, R-CL1411-1.**
- **S1 (recommended, PROVISIONAL).** One challenger a tick, as d was ruled and measured, until the attention ladder
  (CL-1407, F327) gives the slice looks to spend. Every SHADOW_CHALLENGE row records the challenged patch's share of
  the tick's L0 looks beside the pre-registered 10%, so the departure is on the record every tick and the size moves
  only by Hussain's word (a phase re-ruling, KC4-countable, as the pre-registration says).
- **S2.** O3 now: challengers fill 10% of the tick's L0 looks, d's bar unchanged. Conforms to the letter; step 4
  measures the churn it brings.
- **S3.** O3 with a corrected bar: a NEW NUMBER in a decision path. Not offered: step 6's interval, a re-ruling of d.

**Why S1.** It changes nothing d was ruled on. S2 multiplies d's comparisons by about 19 on a ruling made for one,
and spends nothing in return, because L0 looks are spent on every patch already: re-reading 19 patches buys no
evidence one patch does not, it only buys more draws at the bar. The pre-registration's own basis line ("sized small
enough not to starve focus") is about spend, which the ladder will create. **What S1 does not do**: meet the letter of
Q7. That is why it is a ruling ask and PROVISIONAL, not a disposition.

**CL-1435 is not a question.** P3 is the docstring's ratified intent ("re-derived at each boundary") with its
measurement repaired: a visit's day is its run stamp `t`, rows without one are counted and left out of the rate. No
ruled figure moves (N_FLOOR, the 0.25 cap, phase days untouched). The report gains `consumer`: none of
`slice_fraction` or `instruments` is read; the daemon draws no table sample. That missing consumer is a leftover for
the sitting (it changes what the creation loop spends visits on), logged through the door, not built here.

## 4. Step 4a: pre-registration (fixed before the gate is written)

**Four-step: step 4 of 4**

Written 2026-12-11 before `scripts/mc_cl1411_shadow_slice.py` exists; the gate is committed ALONE after this section.
Nothing below has been run. Seeds: **1411** and **20261211** (fixed) and **14351211** (fresh, never used before).

**Arm N, the null churn of the slice size (decides S1 against S2).** The opponent's and the challengers' evidence comes
from the live ledger's SHADOW_CHALLENGE rows since 2026-11-17 (comparator d's ruling): every row whose findings carry
both sides' pass counts gives one (passes, attempts) pair per side. In a world, one class rate r is drawn from those
rows' pooled rates; every patch's TRUE rate is r (the null: no challenger is better); attempts are drawn from the
rows' attempt counts; passes ~ Binomial(attempts, r); each challenger meets the weakest with
`focus_allocator.d_probability` at `D_PROB`, class rates = r. A tick promotes when ANY challenger clears the bar (the cap
keeps one). k = 1 (S1) against k drawn from step 1's O3 per-tick counts (S2). 2,000 worlds per seed.
- **P1.** In every seed, S2's null promotion rate is at least **3x** S1's, or S1's is 0 and S2's is above 0.05.
- **P2.** In every seed, S1's null promotion rate is at most **0.25** (live, one challenger promoted on 5 of 25 days,
  but live is not the null).

**Arm C, coverage (decides the seed).** Live replay (step 1's reader) and a plant: 35 passive patches in sorted
order, one PLANTED better patch at a seeded position, the tick ids being the real allocating tick ids since 2026-09-18
(86 ticks). A world counts the ticks until the planted patch is first challenged.
- **P3.** Live replay: O1 leaves **10** always-passive patches never challenged, O2 leaves **0** (a replication of
  step 1).
- **P4.** Plant: O2 challenges the planted patch within 35 ticks in **100%** of worlds; O1 never challenges it in
  the 86 ticks in at least **20%** of worlds (10 of 35 positions are never reached, about 29%).

**Arm B, the slice's re-derivation (decides P2 against P3 of CL-1435).** The live `data/loop_state/bg_progress.jsonl`
read twice: the shipped `measured_throughput`, and the run-stamp reading (a visit's day = its `t`, rows without `t`
counted and excluded), written inside the gate as the reference the build must match.
- **P5.** The shipped reading counts **0** days and divides by **8**; its visits a day are more than **10x** the
  run-stamp reading's.
- **P6.** The run-stamp reading counts at least **30** days, and `slice_fraction` from it differs from the frozen
  0.0404 by more than a factor of 2.

**Plants.** `--plant-charsum` (O2 replaced by O1 in Arm C: P4's O2 leg must fail), `--plant-fallback` (the
run-stamp reading replaced by the shipped one in Arm B: P6 must fail). Healthy runs must be green.

**What decides.** P1 holding is the measured reason S1 is recommended over S2; P1 failing withdraws the
recommendation (S2 is then offered as recommended, and the note says so). P3-P4 decide the seed is built as
pre-registered. P5-P6 decide P3 of CL-1435 is built. A failed prediction is recorded, never repaired after reading.
