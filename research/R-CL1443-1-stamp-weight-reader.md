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
