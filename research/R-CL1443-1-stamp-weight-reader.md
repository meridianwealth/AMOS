# R-CL1443-1 — CL-1443: who reads P-R40's stamp-class weights, and the attention-level drop? (F283, session A15, 2026-12-18)

Ruling ask R-CL1443-1, four steps. amos-assistant, 2026-12-18, relaying Hussain ("can we make sure all the rulings
are solved provisionally using the four step method and no build blocks on a ruling"): do CL-1443's four steps and
build the step-3 recommendation PROVISIONAL if the claim admits it. Row CL-1443 (vault `05-build/open-items.md`):
*"P-R40's stamp-class weights are written at every boundary and read by no decision"*. Tree 3bd21c50 + F283's
CL-1458 build (5b803fce). Live stores read 2026-12-18. Measured data and script: `research/data/R-CL1443/`.

## 1. Route (R4)

The defect claim, with its file and quote: `adaptive_apex/prospecting/return_router.py` `passing_vindication_step`
docstring, *"two consecutive phases below -> the row class also drops one attention level (reported; the allocator
applies it)"*. `adaptive_apex/prospecting/boundary_learning.py` `run` writes `stamp_weights.json` whole
(`_dr.write_text(wpath, json.dumps({"stepped_on": on, "weights": weights, ...`). `grep -rn stamp_weights` over
`adaptive_apex/ scripts/ tools/` finds that writer and two live-store lists only. No decision reads it.

1. **Our own data.** `data/prospecting/stamp_weights.json`: stepped_on 2026-10-01; 4 classes, every weight 1.0; the
   step DEFERRED (*"table arm 0 attempts < N_FLOOR 384"*). Today's targeting table has 101 rows in 4 stamp classes,
   and one of them (`tier2|...`, 11 rows) has NO weight on record, because the classes were set at the last
   boundary (`research/data/R-CL1443/measure_2026-12-18.txt`).
2. **The docstring** says the allocator applies the drop. The allocator (`focus_allocator.py`) takes no weights
   argument and has no per-class level.
3. **The provenance and its scope.** P-R40 (v5 overlay `anchor_self_resolved_rulings`: *"passing vindication vs
   shadow slice; one-step-shrunk weight moves"*). `passing_learning_loop.effect`: *"index and stamp weights move
   one step per phase at boundaries, shrunk toward initial (M-R3 pattern); a row class below the shadow slice for
   two phases drops one attention level"*.
4. **Who consumes the value.** Nobody: that is the row.
5. **The store** (step 1) agrees.
6. **The ledger.** R-CL-30 (ratified 2026-09-03, `governance/ruling_register.py`): *"the spawner uses P-R38
   stamps ... to set family x bar priors and eligibility for the spawn queue — they decide what is TRIED, never
   what PASSES"*. P-R38 (`prospecting/condition_stamps.py`): *"the ranking, screening and admission paths take no
   stamp argument (the mutation pin in the tests strips stamps and asserts identical tables)"*.
   **The step that answered: 6, under clause (a).** The design's effect clause names "stamp weights" without
   naming their reader. P-R38 forbids a stamp argument on the RANKING path, and R-CL-30 names the one place stamps
   are consumed: the spawner's try-order. The two owners do not contradict once "stamp weights" is read as
   R-CL-30's spawn priors. They do contradict for any reading that puts a stamp-class weight into the attention
   index, and that is a finding for step 3.

## 2. Differential

- **G1 (taken): the step's OUTPUT has no reader.** Evidence: the grep above, and a live weight file whose
  values no consumer could read even if they moved.
- **G2 (rejected as the whole gap): the step never moves, so a reader is moot.** True today: deferred since
  2026-10-01, the table arm has 0 attempts. But CL-1412 built the measured arms, and once the arm reaches 384
  the step moves. G2 explains why nothing has been lost YET, not why nothing reads (R4 clause (b)).
- **G3 (rejected): the reader exists under another name.** `creation_feedback.prior_order` is the R-CL-30
  consumer of stamps. It reads the P-R34 timeframe label only (`spawn_priors.family_bar_prior`), not the class
  weight. `handoff.py` writes the class onto the hand_off finding for the boundary, which is a writer, not a
  reader.

## 3. Gap (R3)

**Missing:** a consumer that turns a stepped P-R40 weight into a change in what the fabric does, and one that
acts on `drop_attention_level`. **Today, in its absence:** the passing learning loop ends at a file. A class
that the shadow slice beats for ten phases is tried exactly as often as one that beats the shadow.

## 4. Classification (drill step 6)

Not money, a venue order, the universe or compliance (structure_of and words_of are both empty for CL-1443).
Not a §51 or §46.3 amendment, not an append-only rewrite, not an external send. **The question is the reader's
shape** (where a weight acts) and whether a mapping number is needed. If the recommendation needs a new number in
a decision path, it is built PROVISIONAL and asked (the assistant's 2026-12-18 instruction).

## 5. Pre-mortem

Assume the reader failed in a month. Why?
(i) It acted as a gate: a weight driven to zero refused a class. **Measured: the shipped step cannot do this.**
Its fixed points are 0.7 and 1.3 (step 0.1, shrink 0.25 toward 1.0: 0.925 after one phase down, 0.7712 after
five, 0.7 after forty). Still, any reader that clamps or thresholds could make it a gate.
(ii) It put stamps into ranking and broke P-R38's mutation pin.
(iii) A class with no weight on record (today `tier2`) read as 0 or raised an error, instead of reading as the
initial 1.0.
(iv) It moved priority so little that it is inert. Against R-CL-30's labels (1.0/0.5/0.2), 0.7-1.3 reorders
only within a label tier and across the 0.5/1.0 boundary at the extremes. That is the size P-R40 rules, not
this reader's choice.
(v) The attention-level drop was applied to a level that does not exist. The per-patch level ladder is CL-1407,
parked on R-CL1407-1.

## 6. Step 1: each option broken alone on our stores

**Stores read** (`research/data/R-CL1443/measure.py`, output `measure_2026-12-18.txt`): as in section 1.

- **O1, no reader; the weights stay a record.** Broken alone: the design's effect clause stays unmet, and the
  loop stays open at its last link whatever CL-1412 and CL-1137 feed it. CL-1443 stays OPEN for good.
- **O2, the spawner reads the weight (R-CL-30's seam).** `prior_order` multiplies each cell's try-weight by its
  row's P-R40 class weight. A class with no record reads 1.0. It stays a stable sort and never a filter.
  Broken alone: (i) the weight acts on what is TRIED, not on attention, so the "attention level" half needs its
  own consumer; (ii) today it is inert, since every weight is 1.0. That is the posture of a loop whose input is
  deferred, and the planted run must show it moves when a weight moves.
- **O3, the attention index reads the weight** (value x class weight per patch). Broken alone: (i) a patch holds
  rows of several classes (today's table: 4 classes over the patches' rows), so a per-patch multiplier needs a
  mixing rule, which is a new number; (ii) it is a stamp argument on the RANKING path, which P-R38's structural
  pin forbids (*"the ranking ... paths take no stamp argument"*), so it re-opens a settled ruling.
- **O4, the allocator applies `drop_attention_level`.** Broken alone: the allocator has no per-class attention
  level. Today's `allocate_attention` takes evidence per patch and a next-level look cost, and the level ladder
  is CL-1407's O2c, parked on R-CL1407-1 (Hussain's queue). Applying a drop now means inventing the ladder.
- **O5, the drop flag acts spawn-side:** a flagged class's cells are demoted one R-CL-30 label tier (1.0 -> 0.5
  -> 0.2). Broken alone: it maps an ATTENTION verdict onto the TRY queue, which the design does not say, and the
  tier step is borrowed from R-CL-30's labels for a purpose they were not ruled for. That is a new mapping, so a
  new number in a decision path.

**Finding of step 1:** O3 re-opens P-R38 and needs a mixing number. O4 cannot be built before CL-1407's ladder.
O5 invents a mapping. O2 is the one reader that fits both owners (R-CL-30 names the spawner as the stamps'
consumer, and P-R38 keeps them off the ranking path) and needs no new number: the weight is used as P-R40 sets
it. It leaves the attention-level half unconsumed, and that half waits on CL-1407.

**Four-step: step 1 of 4**

## 7. Step 2: sources, fetched and quoted

The full texts were read from the arXiv HTML renderings (ar5iv), because the PDFs did not extract. A research leg
fetched each one on 2026-12-18; the depth read is stated per row. An abstract-only row is marked **NOT USED**.
Already on our record: `research/R-F07-hunt-allocator-learner.md` line 92 graded Chapelle & Li 2011 as A, and
recorded that replacing R-A's index *"re-opens a settled ruling, so NOT adopted here"*. That bears on O3 and is
not re-opened here.

| Grade | # | Source | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S1 | Liu, C.-Y. & Li, L. (2016), "On the Prior Sensitivity of Thompson Sampling", ALT 2016, https://ar5iv.labs.arxiv.org/html/1506.03378 | full text (about 100k of 121k characters) | "the performance of Thompson Sampling can be quite sensitive to the choice of input prior" | **ARGUES THE OTHER WAY**: a try-prior learned from thin evidence that down-weights the truly best class is costly. Its scope is Thompson priors over arms. It does not test a bounded multiplier. |
| A | S2 | Chaney, Stewart & Engelhardt (2018), "How Algorithmic Confounding in Recommendation Systems Increases Homogeneity and Decreases Utility", RecSys 2018, https://ar5iv.labs.arxiv.org/html/1710.11214 | full text | "all recommendation systems (except random) increased global homogeneity of user behavior." | **ARGUES THE OTHER WAY**: a weight trained on outcomes its own allocation produced narrows what is explored, and only the random arm escaped. It supports keeping the shadow slice outside the weight's reach. Its evidence is from simulation only. |
| A | S3 | Wu, Shariff, Lattimore & Szepesvári (2016), "Conservative Bandits", ICML 2016, https://ar5iv.labs.arxiv.org/html/1602.04282 | full text | "constrain the learner to earn at least a 1−α fraction of the reward from simply playing arm 0" | The recognised safe form is a floor against a baseline policy. Our criterion (b) (no worse than the no-reader order) and (d) (no starvation) are that form, tested by simulation. It does not validate P-R40's own step. |
| A | S4 | Hong, Kveton, Zaheer & Ghavamzadeh (2022), "Hierarchical Bayesian Bandits", AISTATS 2022, https://ar5iv.labs.arxiv.org/html/2111.06929 | full text (about 100k of 117k characters) | "The parameters are unknown and this relates all tasks, in the sense that each task teaches the agent about any other task." | Shrinking a class toward a shared value is the principled way to act on few outcomes. The learned quantity acts as the PRIOR of what is tried, which is O2's site. It assumes the hyper-prior is known. |
| A | S5 | Bottou et al. (2013), "Counterfactual Reasoning and Learning Systems", JMLR 14, https://ar5iv.labs.arxiv.org/html/1209.2355 | full text (about 100k of 209k characters) | "Randomized experiments arguably provide the only correct solution to this problem" | The lift is measured only against a randomised slice. Wherever the weight acts, it reshapes later data (S2's point). |
| A | S6 | Li, Chu, Langford & Wang (2011), "Unbiased Offline Evaluation of Contextual-bandit-based News Article Recommendation Algorithms", WSDM 2011, https://ar5iv.labs.arxiv.org/html/1003.5956 | full text | "the logging policy chose each arm at each time step uniformly at random." | The replay is unbiased only under known randomisation. If the weight also reordered the shadow slice, the comparison P-R40 rests on would lose that. O2 must leave the shadow arm alone. |
| A | S7 | Chapelle, O. & Li, L. (2011), "An Empirical Evaluation of Thompson Sampling", NIPS 24, https://papers.nips.cc/paper/4321-an-empirical-evaluation-of-thompson-sampling | abstract only | "highly competitive" | **NOT USED** (abstract only; already on record in R-F07). |

**What the sources settle and what they do not.** None tests the try-prior site (O2) against the ranking site (O3)
head to head. S1, S4 and S7 treat learned per-group information as a prior on what is tried, which is O2's site.
S2 and S5 warn that either site feeds back into later data. S6 requires the randomised control to stay outside
the weight. No source tests P-R40's clip-and-shrink step itself (0.7-1.3, a 25% shrink). That step is P-R40's,
already ruled, and is not this ask's to change. Its effect, consumed at O2's site, is grade E and is
pre-registered in step 4.

**Four-step: step 2 of 4**

## 8. Step 3: options refined, and the recommendation

**Recommendation: O2r, the spawner reads the class weight at R-CL-30's seam, and the attention-level half goes to
its own row on CL-1407's ladder.**

What O2r is:
1. `creation_feedback.prior_order` takes the P-R40 weights (`class_weights`, read whole from
   `data/prospecting/stamp_weights.json` by its one caller in `scripts/loop_background.py`). It multiplies each
   STAMPED cell's R-CL-30 try-weight by the weight of that row's class (`vindication_arms.stamp_class`, the same
   key the step writes). The sort stays stable and descending, and it is never a filter.
2. A class with no weight on record (today `tier2`, 11 rows) reads its initial 1.0, never 0 and never an error
   (pre-mortem iii). A cell with no stamps, which includes every shadow-slice instrument (not a table row by
   construction), is not weighted at all. So the randomised arm P-R40 measures against stays outside the
   weight's reach (S6, S2). An absent or unreadable weights file reads as all 1.0, and the loop logs why.
3. The weight is used as P-R40 sets it. **No new number**: the step's own range 0.7-1.3 (measured, section 5)
   bounds it, and nothing clamps it, thresholds it or turns it into a refusal (pre-mortem i). P-R38's pin holds:
   no ranking, screening or admission path takes a stamp argument, and the judge still has no import path.
4. `drop_attention_level` is NOT consumed here. It needs a per-patch attention level, and that ladder is CL-1407's
   (R-CL1407-1, in Hussain's queue). Consuming it now would mean inventing the ladder (O4) or a new mapping onto
   the try queue (O5). It goes through the fault door as its own row, owned with CL-1407. CL-1443's disposition
   then names that row, so the half is carried and not dropped.

Why O2r over the others:
- O1 leaves the loop open for good.
- O3 re-opens P-R38's no-stamp ranking pin (settled) and needs a patch-mixing number. R-F07 already declined
  replacing R-A's index on the same ground.
- O4 and O5 need a ladder or a mapping that does not exist.
- O2r is the site R-CL-30 rules for stamps ("decide what is TRIED, never what PASSES"), and S1, S4 and S7 treat
  learned per-group information as a prior on what is tried.

What the sources make me add, and what they cannot settle:
- S1 and S2 (against): a try-prior learned from thin, self-generated evidence can starve the best class and
  narrow exploration. The guards are the ones already shipped and kept: the comparator-d bar on the STEP (no step
  without a decided class, CL-1412), the bounded range, and the shadow arm untouched. Step 4 pre-registers a
  no-starvation criterion (d) and a RED plant of the reader made into a gate.
- No source tests P-R40's own step. Whether the step ever moves at our arm sizes is measured, not assumed, and
  under R3 a reader that does not move the verdict is reported as the finding.

**Break-test of this recommendation (step 14's seven).**
- **Reused holdout:** the shadow slice is the holdout. O2r leaves it unweighted, so it is not reused as a
  training signal for its own ordering.
- **Hindsight labels:** none. The class key is the one at hand-down (`handoff.py`, CL-1412).
- **Small N per cell:** this is the S1 risk. It is guarded by comparator d upstream, and (d) in step 4 tests it.
- **Uncounted trials:** five options broken (O1-O5) and one refined (O2r), all listed. One gate is pre-registered.
- **Cost differences:** none. A try's cost does not depend on its order within the cap.
- **A settled ruling it re-opens:** none. R-CL-30, P-R38's pin and P-R40's step are kept as ruled, and O3 is
  declined because it would re-open one.
- **An existing module it duplicates:** none. It extends `prior_order`, R-CL-30's one consumer, by one factor.

**Four-step: step 3 of 4**

## 9. Step 4: pre-registration (committed alone, before the gate and before any code)

**Gate:** `scripts/mc_r_cl1443_1_stamp_reader.py`, committed after this section and before the results, in a
commit carrying only the gate. Seeds 1443, 20261218 and 7.

**Same path.** Every P-R40 step is the SHIPPED `boundary_learning.step_weights` on arms the world measures
(CL-1412's by-class form, comparator d, `D_PROB` 0.80). The try order is the shipped rule of `prior_order`, a
stable sort by weight, descending. O2r's one change is that a cell's try-weight is multiplied by its class weight,
and a class with no record reads 1.0.

**The world, chosen a priori; the shapes are the live table's (section 6):**
- four classes in proportions 71 / 16 / 11 / 3;
- one capped queue a sweep: 60 cells drawn in those proportions, a cap of 20 tried, one sweep a day, 21-day
  phases, 24 phases, so 420 table-arm tries a phase, above the ratified N_FLOOR of 384;
- a shadow arm at the ratified slice fraction 0.0404, drawn at the shadow rate;
- every R-CL-30 label weight 0.5 (UNMEASURED, as on 76 of 79 live 1d labels), so only the class weight can
  reorder;
- worlds ZERO (every class and the shadow at 0.015) and MIXED (class tier1 at 2 x 0.015, the rest and the
  shadow at 0.015).
- The pass rate 0.015 and the lift of 2 are chosen a priori (grade E), as an order of magnitude for a hunt's
  pass rate. They are not a measurement.

**Arms:** OFF (no reader: the shipped order), O2r, and the RED plant **P-GATE**: the same reader made into a gate,
where a class whose weight is below 0.95 gets weight 0 and is dropped from the queue.

**Criteria (each must hold on every seed unless stated):**
- **(a)** Inert twin: with no weight on record, O2r's order equals the shipped order exactly.
- **(b)** MIXED: O2r's genuine passes are at least OFF's, as a mean over seeds and on at least 2 of 3 seeds.
  Materiality: losing passes in a world where one class is truly better is the S1 failure.
- **(c)** ZERO: O2r's passes are within 5% of OFF's on every seed. Materiality: a reader acting on noise must
  not cost passes. The 5% is chosen a priori, about one Poisson standard deviation of ~150 passes.
- **(d)** No starvation: in every world and seed, every class's O2r try count is at least 0.5 x its OFF try
  count. Materiality: the S2 failure, a class driven out of the queue. The 0.5 is chosen a priori: P-R40's floor
  0.7 against 1.3 is a ratio of 0.54, so a reader that ever halves a class's tries has done more than reorder.
- **RED:** P-GATE must fail (d) on at least one world and seed. If it does not, the gate cannot see a gate, and
  the run is void.
- **Recorded, not a criterion:** the number of P-R40 steps taken. If it is 0 everywhere, the step never moves at
  these arm sizes and O2r is inert by its input. Under R3 that is the finding, stated with the build.

**Decision rule, fixed now:**
- (a), (c) and (d) pass, (b) passes, and RED is caught: adopt O2r, built PROVISIONAL.
- (a), (c) and (d) pass and RED is caught, but (b) fails: drop O2r, and CL-1443 stays OPEN with the reason.
- (c) or (d) fails: drop O2r.
- RED not caught: the run is void. Fix the gate under a new pre-registration.

**What would make me drop the recommendation:** any of the above, or a step count of 0 together with a (b) loss.

## 10. Step 4: results of gate 1, VOID (against the pre-registration 3d80ddf1)

Gate `scripts/mc_r_cl1443_1_stamp_reader.py` (f127c0a1). Record: `research/data/R-CL1443/gate_f127c0a1.txt`.

| world | seed | OFF passes | O2r passes | P-R40 steps | weights after 24 phases |
|---|---|---|---|---|---|
| ZERO | 1443 | 151 | 151 | 1 | unmeasured 0.925, rest 1.0 |
| ZERO | 20261218 | 139 | 139 | 0 | all 1.0 |
| ZERO | 7 | 152 | 152 | 0 | all 1.0 |
| MIXED | 1443 | 175 | 178 | 1 | unmeasured 0.925, rest 1.0 |
| MIXED | 20261218 | 162 | 162 | 0 | all 1.0 |
| MIXED | 7 | 177 | 180 | 1 | tier1 1.075, rest 1.0 |

(a), (b), (c) and (d) pass for O2r. **RED was NOT caught.** P-GATE failed (d) nowhere, because the only class that
stepped below 0.95 did so in one late phase, so it lost a few percent of its tries, not half. **By the rule fixed
in section 9, the run is VOID.** The gate could not see a gate in a world where the step barely moves.

**Finding, recorded and not a criterion:** P-R40 took 3 steps in 144 class-phases (6 runs x 24 phases), 0-1 per
run. The shadow arm draws about 17 tries a phase at the ratified slice fraction, so comparator d is undecided
almost always, even when one class's true rate is twice the rest. At these arm sizes O2r is nearly inert by its
INPUT, not by its form. That is the same finding as CL-1137's (too few outcomes per unit) and is carried to the
results of record.

### 10.1 Pre-registration 2 — the plant made visible (session A15, 2026-12-18)

Everything in section 9 stands, with one correction, made because gate 1's RED was void and not because of any O2r
figure. **Each run starts from a planted weight record** in which class `tier3|u` already stepped down to 0.9
(phases_below_shadow 1) and every other class is at 1.0. That is a world where a class was demoted before the run
began. It is planted for OFF, O2r and P-GATE alike, so P-GATE drops `tier3|u` from the first sweep, and O2r is
tested for starvation on a class that starts below 1.0 (a stronger test of (d)). The gate is a new file,
`scripts/mc_r_cl1443_1b_stamp_reader.py`, committed alone after this section. The criteria, worlds, seeds and
decision rule are those of section 9, unchanged.

## 11. Step 4: results of record, gate 2 (against the pre-registration a1f22a91, section 10.1, over 3d80ddf1)

Gate `scripts/mc_r_cl1443_1b_stamp_reader.py` (f0496c62). Record: `research/data/R-CL1443/gate2_1b.txt`. Every run
starts from the planted record (tier3|u at 0.9).

| world | seed | OFF passes | O2r passes | steps | tier3 tries OFF / O2r / P-GATE |
|---|---|---|---|---|---|
| ZERO | 1443 | 151 | 151 | 0 | 307 / **0** / 0 |
| ZERO | 20261218 | 139 | 139 | 1 | 316 / **0** / 0 |
| ZERO | 7 | 152 | 152 | 0 | 308 / **0** / 0 |
| MIXED | 1443 | 175 | 177 | 0 | 307 / **0** / 0 |
| MIXED | 20261218 | 162 | 176 | 1 | 316 / **0** / 0 |
| MIXED | 7 | 177 | 176 | 0 | 308 / **0** / 0 |

- **(a) PASS.** With no record, O2r's order is the shipped order.
- **(b) PASS.** MIXED gains are +2, +14 and -1, a positive mean on 2 of 3 seeds.
- **(c) PASS.** ZERO is identical on every seed.
- **(d) FAIL on every seed.** O2r gives the planted class 0 tries, the same as the RED gate.
- **RED caught:** P-GATE fails (d). The gate can see a gate.

**Disposition, by the rule fixed in section 9: O2r is DROPPED** ("(c) or (d) fails: drop O2r"). **CL-1443 stays
OPEN.** Nothing is built.

**The finding, under R3 (the build would not have moved the verdict; the reading was wrong).** The gap is not only
"nobody reads the weight". **A weight consumed by a stable sort followed by a cap is a gate.** A class at 0.9
against classes at 1.0 sorts strictly behind them. With 60 cells queued and 20 tried, it is never reached. P-R40's
weight is a small multiplicative step (0.7-1.3), and its design reads as a proportional prior. It reaches
proportional effect only through a consumer that DRAWS in proportion to weight, and `prior_order`'s sort does not
do that. This is S2's failure (homogeneity: only the random arm escapes) and S1's (a demoted true-best class is
costly), reproduced on the shipped order's rule.

**Stated limits of the world, which bear on the next round:**
- (i) The gate redraws the queue each sweep. In the loop a tried cell is marked and leaves the queue (reask floors),
  so a demoted class may be DEFERRED until the higher cells are spent rather than excluded. Whether the live queue
  empties that far within a phase is unmeasured here.
- (ii) The shipped R-CL-30 order has the same property for its label weights (1.0 / 0.5 / 0.2): its docstring says
  an UNSUITABLE cell is *"tried rarely, never never"*, and under sort-then-cap it is tried only after every
  higher cell is spent. That is a candidate defect, which goes to the door only after (i) is measured on the live
  queue (R4: the store before the claim).
- (iii) P-R40 took 2 steps in 144 class-phases. At the ratified slice size the step barely moves (section 10), so
  even a sound reader is nearly inert by its input, the same finding as CL-1137's.

**What a next round would test (not this note's to run):** O2p, a probability-proportional draw of the capped
cells, the F08 / CL-975 queue A/B's treatment form, which the shipped `queue_ab` already holds. Run it in a world
with a persistent queue (limit i). That is a new four-step round, owed by CL-1443.

**Simulation leg:** scripts/mc_r_cl1443_1b_stamp_reader.py (R24 literal: RED plant P-GATE, healthy O2r, seeds
1443, 20261218, 7; gate 1 scripts/mc_r_cl1443_1_stamp_reader.py VOID)

**Agreement:**
- The legs AGREE that the weight must not act on the ranking path: P-R38's pin, R-F07's disposition, and S6's
  unbiased-control requirement.
- They DISAGREE on O2r:
  - the record (R-CL-30) and the sources (S4: per-group information as the prior on what is tried) put the reader
    at the try order;
  - the simulation shows that the shipped try order's mechanism (sort, then cap) turns any prior into exclusion,
    which S2 predicts.
- The disagreement is reconciled by its cause: an assumption that "a weight on the try order" means proportional
  trying, when the code's consumer is a strict sort.

**Four-step: step 4 of 4**

## 12. Step 1 (round 2, CL-1443): the live queue measured, and O2r and O2p broken alone in a persistent queue (session A15, 2026-12-18)

Round 1's results (section 11) left two questions. Does the live queue persist, so that sort-then-cap DEFERS a
lower class rather than excluding it? And does the shipped R-CL-30 label order starve UNSUITABLE cells?
amos-assistant, 2026-12-18: measure the live queue first, then run O2p in a persistent-queue world.

**The live queue, measured** (`data/loop_state/bg_run.log`, 210 "hunt allocation sweep end" lines; the last 12
are in `research/data/R-CL1443/live_queue_2026-12-18.txt`):
- A sweep runs 95 to 922 cells and defers 32 to 204, across 4 to 12 arms. Deferred / run is 0.09 to 0.34.
- Sweeps repeat several times a day.
- The loop's own comment on the cap reads *"a deferred cell is never marked, so it is picked up on the next pass
  — nothing is filtered, only moved in time"* (`scripts/loop_background.py`, hunt allocation block).
- The queue therefore PERSISTS and mostly drains. Round 1's world redrew the queue each sweep, which is the
  pessimistic case.
- **R-CL-30 starvation claim: NOT SUPPORTED by the store.** Every sweep's label tally since the log began reads
  0 UNSUITABLE cells (`stamp priors (R-CL-30)` lines; today 30 SUITABLE 1d cells, the rest UNMEASURED or
  unstamped). No cell carries the 0.2 weight, so none can be starved. Combined with the drain above, the
  mechanism is deferral in time. **No fault is logged**, because R4 step 5's store answers the claim. If
  UNSUITABLE labels ever appear on a cap-bound arm, the question returns.

**The options in round 2:**
- **O2r again, in a persistent queue.** The same reader as round 1. Untried cells stay queued, and new cells
  arrive each sweep. Broken alone: a class at 0.9 is still tried only after every 1.0 cell in its arm is spent.
  If arrivals of higher classes keep pace with the cap, the lower class waits indefinitely: deferral without a
  bound. Whether it waits depends on how often the queue drains, which the live log says happens, with 9-34%
  deferred.
- **O2p, a draw proportional to the class weight within each R-CL-30 label tier.** Within a label tier, the
  capped cells are drawn without replacement in proportion to class weight, by the seeded Gumbel keys
  `queue_ab.pp_keys` already ships (deterministic per run_on and arm: S8). The order ACROSS label tiers stays
  R-CL-30's, untouched. With every class weight at 1.0, the shipped stable order is used unchanged, so it is
  inert until P-R40 steps. Broken alone: (i) it adds seeded randomness to the try order inside a tier where
  today the order is the attention hand-off's front-loading; when active it can move a front-loaded table cell
  behind another of the same tier. (ii) The switch from stable sort to draw happens at the first step away from
  1.0, a discontinuity of form, though not of figure.
- **O1, no reader.** Unchanged from round 1.

**Finding of step 1 (round 2):** whether O2r's deferral is harmful turns on how often the queue drains, and the
live queue drains (9-34% deferred per sweep). O2r must be re-scored in a persistent world calibrated to that
before it is dropped for good. O2p bounds the deferral by construction (a 0.9 class keeps about 0.9/1.0 of its
per-cell chance) at the cost of seeded randomness within a tier.

**Four-step: step 1 of 4 (round 2)**

## 13. Step 2 (round 2, CL-1443): sources on drawing in proportion versus sorting and cutting (session A15, 2026-12-18)

Round 1's S1-S6 still stand: S1 and S2 argue against acting on thin, self-generated weights, and S6 requires the
randomised arm to stay outside the weight. These are fetched by the same research leg, 2026-12-18, with the depth
stated per row.

| Grade | # | Source | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S8 | Kool, van Hoof & Welling (2019), "Stochastic Beams and Where to Find Them: The Gumbel-Top-k Trick for Sampling Sequences Without Replacement", ICML 2019, https://ar5iv.labs.arxiv.org/html/1903.06059 | full text, section 1 | "yields a sample of size k from the categorical distribution without replacement" | O2p's mechanism: the top k of Gumbel-perturbed log-weights is a draw proportional to weight without replacement. Every cell keeps a nonzero chance. `queue_ab.pp_keys` is exactly this. It says nothing about whether the weights are sound. |
| B | S9 | Efraimidis, P.S., "Weighted Random Sampling over Data Streams", arXiv:1012.0256 (the author's own preprint restating Efraimidis & Spirakis 2006, IPL 97(5)); self-published preprint, sells nothing, https://ar5iv.arxiv.org/html/1012.0256 | full text, section 3.2 (the 2006 original returned HTTP 403 and is **NOT USED**) | "The items that possess the m largest keys form a weighted random sample." | The same operation as S8 (keys u^(1/w)): weighted sampling without replacement is a standard one-pass form. |
| B | S10 | Bastani, Bayati & Khosravi, "Mostly Exploration-Free Algorithms for Contextual Bandits" **NOT USED (2026-12-22, addendum 1833: full text not read)**, arXiv:1704.09011 v8 (preprint, venue not confirmed in this fetch; sells nothing), https://ar5iv.labs.arxiv.org/html/1704.09011 | abstract and section 1 | "the greedy algorithm may be undesirable since it may achieve linear regret some fraction of the time" | **Cuts both ways.** Sort-then-cut is a greedy choice on estimated weights and can lock onto a wrong class (for O2p). The same abstract says greedy "can be rate optimal" under enough randomness in the contexts (for O2r, where arrivals vary). |

**What round 2's sources settle and what they do not.**
- S8 and S9 settle that O2p's draw is a standard, exact proportional form, and the estate already ships it
  (`queue_ab`).
- S10 says greedy (O2r) fails some fraction of the time unless the contexts carry enough randomness. Whether
  our arriving queue carries enough is an empirical question about our queue, which the gate's persistent world
  measures. No source tests either form on weights bounded in [0.7, 1.3].
- Derived, not sourced: under O2p the selection odds across classes stay within 1.3/0.7, about 1.86x.

**Four-step: step 2 of 4 (round 2)**

## 14. Step 3 (round 2, CL-1443): the recommendation (session A15, 2026-12-18)

*(Replaced 2026-12-21, A15: step 3 of round 2 recommended O2p, a proportional draw of capped cells within each
R-CL-30 label tier, with O2r as the alternative. Step 4 (dee0d14d) dropped O2p on criterion (b) and adopted O2r.
The recommendation's original wording, items 1-4, is kept whole in this file at commit dee0d14d; it is removed
here because tools/verify_claims.py reads a superseded recommendation as a current claim.)*

5. `drop_attention_level` is still not consumed, for round 1's reason (no level ladder until CL-1407). It goes to
   its own row through the fault door when the build lands.

Why step 3 preferred O2p, as reasoned on 2026-12-18 before step 4 reversed it: O2r is greedy on an estimated weight, and S10 says greedy fails some fraction of the time unless
the contexts carry enough randomness. Round 1 showed the failure in a fresh queue. O2p bounds a demoted class's
chance by construction (S8, S9), at a weight ratio of at most about 1.86x. **The alternative is O2r**, if the
persistent world shows it never defers a class past (d). The gate scores both. The decision rule (step 4) adopts
O2p if it passes, and records O2r's verdict beside it.

*Dated note, 2026-12-21 (A15):* the build adopted by step 4 (dee0d14d, `research/data/R-CL1443/gate4_2b.txt`,
where O2p failed (b) in both calibrated worlds and O2r passed (a)-(d)) is O2r, whose rule is the O2r arm of
`scripts/mc_r_cl1443_2_persistent_queue.py` `pick`: the queued cells are ordered by their class weight, highest
first, through Python's stable `sorted`, so cells of equal weight keep their arrival order; a class with no
record weighs 1.0 (`_cw`'s default). The build carries that rule into `creation_feedback.prior_order`, which does
not read the class weights at dee0d14d. Item 5 above stands for O2r unchanged.

**Break-test (step 14's seven):**
- **Reused holdout:** the shadow slice is untouched (point 4).
- **Hindsight labels:** none. The class key is the one at hand-down.
- **Small N per cell:** the S1 risk, guarded upstream by comparator d (no step without a decided class) and here
  by the bounded ratio.
- **Uncounted trials:** O1, O2r (twice), O2p, O3, O4 and O5 are listed. Gates: round 1's two (one VOID) and
  round 2's one, all recorded.
- **Cost differences:** none. A try costs the same at any place in the cap.
- **A settled ruling it re-opens:** none. R-CL-30's tier order is kept, P-R38's no-stamp ranking pin is kept, and
  P-R40's step is unchanged.
- **An existing module it duplicates:** none. It REUSES `queue_ab.pp_keys` rather than writing a second draw.

**Four-step: step 3 of 4 (round 2)**

## 15. Step 4 (round 2): pre-registration 3 (committed alone, before the gate and before any code)

**Gate:** `scripts/mc_r_cl1443_2_persistent_queue.py`, committed alone after this section. Seeds 1443, 20261218 and
7. Same path: the SHIPPED `boundary_learning.step_weights` and the SHIPPED `queue_ab.pp_select`.

**The world:** section 9's world, with two changes:
- **(i) A persistent queue.** 24 cells arrive each sweep in the live proportions (71/16/11/3). Untried cells stay
  queued, and tried cells leave. The cap is drawn uniformly from 12 to 36 each sweep (mean 24, equal to the
  arrivals), chosen a priori so the queue mostly drains as the live one does.
- **(ii) Every run starts from section 10.1's planted record** (tier3|u at 0.9).
All label weights are 0.5, as before.

**Arms:** OFF (arrival order, the shipped order when all labels tie), O2r, O2p, and the RED plant P-GATE (a class
below 0.95 dropped).

**Criteria, as section 9, scored for O2p and for O2r separately:**
- (a) inert twin;
- (b) MIXED: no pass loss on mean and on at least 2 of 3 seeds;
- (c) ZERO: within 5% on every seed;
- (d) every class keeps at least 0.5 x its OFF tries, every world and seed;
- **(F) feasibility, new:** OFF's mean deferred/run must fall in the live range 0.09-0.34 (measured, section 12).
  Outside it the world is not the live queue, and the run is VOID.

**RED:** P-GATE must fail (d), or the run is VOID.

**Decision rule, fixed now:**
- (F) holds and RED is caught, and O2p passes (a)-(d): ADOPT O2p, built PROVISIONAL after the session's clear.
  O2r's verdict is recorded beside it.
- O2p fails and O2r passes: ADOPT O2r, the alternative.
- Both fail: DROP both. CL-1443 stays OPEN with the reason, and nothing is built.
- (F) fails or RED is not caught: VOID.

## 16. Step 4 (round 2): results of gate 3, VOID (against the pre-registration 72331a09)

Gate `scripts/mc_r_cl1443_2_persistent_queue.py` (c4264524). Record: `research/data/R-CL1443/gate3_c4264524.txt`.
**(F) FAILED.** OFF's mean deferred/run was 1.459 (seeds 1.178, 1.001, 2.200) against the live 0.09-0.34. A cap
mean equal to the arrivals makes a critical queue whose backlog random-walks, which is not the live queue. **By
the rule fixed in section 15, the run is VOID.**

For the record only, and not a verdict:
- RED was caught (P-GATE gave tier3 0 tries).
- O2p passed (a) to (d), with tier3 at 358-374 tries against OFF's 360-375.
- O2r failed (b) (MIXED -10, +12, -12) and kept tier3 at 314-353.

### 16.1 Pre-registration 4 — the world calibrated to the live queue (session A15, 2026-12-18)

Everything in section 15 stands, with one correction made because (F) failed, not because of any arm's figure.
**The cap range is calibrated on the OFF arm ALONE**, run in the ZERO world before this section; no O2r, O2p or
P-GATE output was read for the choice:

| cap range | OFF deferred/run (3 seeds) |
|---|---|
| 14-38 | 0.462 |
| 15-39 | 0.226 |
| 16-40 | 0.133 |
| 17-41 | 0.080 |

Two ranges fall inside the live 0.09-0.34: **15-39** and **16-40**. The gate runs BOTH as two worlds (W15, W16).
Every criterion, (F) included, must hold in each. A verdict that holds in one calibration only is not a verdict.
The gate is a new file, `scripts/mc_r_cl1443_2b_persistent_queue.py`, committed alone after this section. The
criteria, seeds and decision rule are section 15's, unchanged.

## 17. Step 4 (round 2): results of record, gate 4 (against the pre-registration f8f12391, section 16.1, over 72331a09)

Gate `scripts/mc_r_cl1443_2b_persistent_queue.py` (0355ba19). It runs gate 3 (c4264524) unchanged in W15 and W16.
Record: `research/data/R-CL1443/gate4_2b.txt`.

| world | (F) OFF deferred/run | O2r (a,b,c,d) | O2p (a,b,c,d) | RED P-GATE | outcome |
|---|---|---|---|---|---|
| W15 (cap 15-39) | 0.226 FEASIBLE | pass, pass, pass, pass | pass, **FAIL**, pass, pass | caught | ADOPT O2r |
| W16 (cap 16-40) | 0.133 FEASIBLE | pass, pass, pass, pass | pass, **FAIL**, pass, pass | caught | ADOPT O2r |

MIXED passes, OFF / O2r / O2p:
- W15: 217/219/213, 213/210/204, 203/207/195.
- W16: 200/200/194, 189/190/189, 210/213/214.
tier3 tries under O2r equal OFF's on every seed and in both worlds (347, 369, 335; 373, 364, 375).

**Disposition, by the rule fixed in section 15: ADOPT O2r, the alternative,** built PROVISIONAL after this
session's clear (CL-692: CL-1458 was built in this window). O2p, the step-3 recommendation, failed (b) in both
calibrated worlds. Under the rule its failure hands the adoption to O2r, and the recommendation is restated here
as O2r.

**The finding, which the build carries in its own words (R3).**
- In a queue that drains, as the live one does, a try-order reader changes WHEN a cell is tried within the cap,
  not WHETHER it is tried. tier3's try count is identical to OFF's.
- The pass differences are within a few passes either way (O2r: -3 to +4 against OFF).
- So O2r closes CL-1443's missing link (the weight now has a consumer, and a demoted class is deferred, never
  excluded, while the queue drains), and its effect on what PASSES is near zero at these sizes.
- Together with P-R40's own near-stillness (0 to 4 steps in 24 phases), the passing learning loop is wired by
  this build but carries little information. That is CL-1137's finding again (too few outcomes per unit), and it
  is stated, not hidden.
- O2r is preferred over O2p in a draining queue because O2p's seeded draw moves cells across the whole tier,
  with front-loaded table cells included, for no gain.
- Round 1's fresh-queue world, where O2r excluded a class, remains the case to watch. If a capped arm ever stops
  draining, a 0.9 class is deferred until it drains. The build logs the deferral per class so that case can be
  seen.

**Simulation leg:** scripts/mc_r_cl1443_2b_persistent_queue.py (R24 literal: RED plant P-GATE, healthy O2r and
O2p, worlds W15 and W16, seeds 1443, 20261218, 7; runs scripts/mc_r_cl1443_2_persistent_queue.py unchanged)

**Agreement:**
- The legs AGREE on the site:
  - the record (R-CL-30, P-R38's pin) and the sources (S4: the learned quantity is the prior on what is tried;
    S6: the shadow stays outside) put the reader at the try order;
  - the calibrated simulation shows that it neither starves a class nor costs passes there.
- They DISAGREE on the form:
  - S8-S10 favour a proportional draw over greedy;
  - in our draining queue, greedy O2r passes (b) and O2p does not. S10's own clause explains it: greedy is
    rate-optimal given enough randomness in the contexts, and a queue that refills and drains every sweep
    supplies it.
- The live deferral (9-34%) is what reconciles them. Where the queue stops draining, the sources' warning
  returns, which is round 1's result.

**Four-step: step 4 of 4 (round 2)**

## Dated note, 2026-12-22 — sources read in full (Hussain's rule, addendum 1833)

- **S7 Chapelle & Li 2011 is now READ IN FULL** (all 9 pages,
  https://papers.nips.cc/paper_files/paper/2011/file/e53a0a2978c28872a4505bdb51db06dc-Paper.pdf, sha256
  prefix 3dd07ef86920cc0b). Its abstract's "highly competitive" holds in the body (sections 3-5). The
  body adds two points that bear on R-CL-30's prior: tweaking the posterior to reduce exploration
  (alpha < 1) lowers mean regret at the price of variance (Figure 3); and randomized selection is
  robust to delayed feedback where deterministic UCB is not (Table 1). It stays NOT USED as a basis
  here: the note's row already took nothing from it, and it remains on record in R-F07.
- **S10 Bastani, Bayati & Khosravi** was read at abstract and section 1 only, so it is now **NOT
  USED**. The clause cited from it at the S10 reading and in the step-4 explanation ("greedy fails
  unless the contexts carry enough randomness") is withdrawn as a basis. **O2r's adoption stands on
  the gate's results (dee0d14d, both seeds), which are our own measurement**, not on S10. The full
  text is open access (arXiv:1704.09011) and will be read in a fresh context; the row is listed to
  amos-assistant.

## Dated note, 2026-12-22 — the sources re-fetched raw, each quote checked verbatim (addendum 1833)

amos-assistant's hand check found the section-7 sources were read through a research leg whose tool
summarises (its refetch record reads all of them SUMMARY-ONLY), and that no row carried a sha256. That
reading is struck as the basis of the "full text" depth claims above; this note replaces it.

Each paper was fetched raw by session A15 from `https://export.arxiv.org/pdf/<id>` (curl, no
summariser), its text extracted with pypdf 6.16.1, and the quoted words searched for in the whole
extracted text after whitespace, ligature and line-break-hyphen normalisation only. The PDFs are
not committed (copyright); each is cited by the sha256 prefix of the file as served on 2026-12-22.

| # | arXiv | sha256 (PDF, prefix) | extracted chars | quote in section 7 found verbatim |
|---|---|---|---|---|
| S1 | 1506.03378 | f470762ceb0e163b | 56,623 | yes |
| S2 | 1710.11214 | 3965bdb1e39d274a | 57,154 | yes |
| S3 | 1602.04282 | 92daed9cb7268de3 | 49,389 | yes |
| S4 | 2111.06929 | f870c21491b0c98b | 65,229 | yes |
| S5 | 1209.2355 | 4d70d1a531b20bbb | 148,859 | yes |
| S6 | 1003.5956 | ea72ce425888ae8a | 53,700 | yes |
| S8 | 1903.06059 | 3592f71eb6b47cce | 50,717 | yes (the PDF sets "sizek" without its space; in context: "taking the topk largest perturbed log-probabilities ... yields a sample of size k from the categorical distribution without replacement") |
| S9 | 1012.0256 | 361bdecf21c8dd63 | 35,487 | yes |
| S10 | 1704.09011 | 525fc20ef1ad5c1e | 155,587 | yes; the row STAYS **NOT USED**: the quote is verified, but nothing in this note rests on S10 (O2r's adoption stands on dee0d14d) |

What this checks, and what it does not: every quoted sentence is the paper's own words, in the
paper as served today. It does not re-establish that each paper was read in full; the "Bears on"
column rests on the quoted passage and its section, which the extracted text now lets any reader
check against the cited bytes. No grade, option or recommendation moves.
