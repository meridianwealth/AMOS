# R-CL1520 — the F70 gate's S9 plant cannot red once `LOCATED_STEP` is on

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. Found while landing the ruled switch (R-CL1114-1 and
S4-B', ledger addendum 1845, "YES FOR 8"). This note is step 1 of four for R-CL1520-1, a §46.3 re-plant.
It changes no check. The switch is parked unlanded at `research/data/R-CL1520/switch_unlanded.patch`
(it applies on 2ab99502).*

## Route (R4)

Claim: with the switch on, `tests/test_cl243_split_window.py`
`test_the_other_side_and_witness_parts_are_green_and_their_plants_red` fails, because
`scripts/mc_f70_data_acts.py --seed 20261013 --plant trust_witness` reads
*"VERDICT GREEN (11 of 11 invariants; seed 20261013; plant trust_witness"*. The plant is
`sa.witness_unrescaled = lambda witness, effective_date, e: False` (`_apply_plant`), described in R24 as
*"a witness the vendor has not rescaled reads a raw split ALREADY_ADJUSTED (S9)"*.

Step 2 (the failing thing's own docstring) answers: `research/R-CL1114-1-located-witness.md`, the young
hold, item 3: *"where the primary witness cannot read yet (`_primary_waits`) and the step does not read
RAW, the record is HELD (PENDING)"*, consulted on a young-seam read (`_young_seam`). That is the same
read CL-261's `witness_unrescaled` guards. Two defences now cover one fault, so a plant that removes one
is an equivalent mutant for S9. Not a code defect: the invariant holds. A gate-power defect: the gate
keeps no planted proof that S9 can see what it exists to catch (R24's RED requirement).

## Measured on the gate's own worlds (2ab99502 plus the switch; `part_s9`, young discernible raw rows)

| Plant | Step | Seed 20261013 | Seed 71 | S9 |
|---|---|---|---|---|
| none | off | 224 PENDING by witness_unrescaled | not run | True |
| none | on | 224 PENDING by witness_unrescaled, 7 by witness_step | not run | True |
| trust_witness | off | 224 ALREADY_ADJUSTED by witness_seam | not run | False |
| trust_witness | on | 231 PENDING by witness_step | not run | **True** |
| young hold dropped (`_young_seam` False) | on | 231 held | 231 held | True |
| both removed | on | 224 read ALREADY_ADJUSTED, 224 raw jumps served | 231 and 231 | False |

The gate with the switch on, no plant: VERDICT GREEN 11/11 on seeds 20261013, 71 and fresh 739972
(the run day's ordinal); `guess_small` RED on S4 at 739972. Records:
`artifacts/f70_located_step_2026-12-22/`.

## Step 1: every option broken alone

- **O1 — `trust_witness` removes both defences** (`witness_unrescaled` False AND the step's young hold
  off). Reds S9 on both seeds measured. Break: it is a two-fault plant; it shows S9 sees the failure
  when no defence stands, not that each defence is needed. Each defence's own unit plants
  (`tests/test_cl243_split_window.py` for CL-261, `tests/test_cl1114_located_step.py` and
  `tests/test_cl1437_young_seam.py` for the step) already show that.
- **O2 — the plant turns the step off** as well. Reds S9 (the HEAD row). Break: it plants a
  configuration the live code no longer runs.
- **O3 — keep `trust_witness`, report its GREEN as measured redundancy, add a single-defence plant.**
  Break: no single plant reds (measured: the young-hold plant alone is GREEN), so S9 has no RED plant
  and R24's requirement fails.
- **O4 — split S9 by which defence held.** Break: it would RED a correct series held by the other
  defence; it judges mechanism, not outcome.

Leaning, not a recommendation until steps 2 to 4: O1. Owed: step 2 (mutation-testing sources on
equivalent mutants and redundant defences, full text only, addendum 1833), step 3, step 4
(pre-registration and the run).

**Four-step: step 1 of 4**


## 2. Step 2: sources, fetched and quoted

Each source was read in full (addendum 1833). A research-leg agent fetched each one, and this session then
re-checked every quote below verbatim against the PDF text, by sha256 prefix and byte count. One caution
applies to all of them: this literature scores how adequate a TEST SUITE is against PROGRAM mutants.
None of it studies a planted gate that guards a single invariant. Mapping it onto O1 to O4 is our
analogy, not a finding of any paper.

| Grade | Source | Read | Says | Bearing |
|---|---|---|---|---|
| A | Jia & Harman (2011), "An Analysis and Survey of the Development of Mutation Testing", IEEE TSE 37(5), doi 10.1109/TSE.2010.62 | full text, https://web.eecs.umich.edu/~weimerw/2020-481F/readings/mutation-testing.pdf (a course-site copy in journal layout), sha256 056ac9b99410321c, 1,181,976 bytes, 31 pp. | II-B: *"The mutation score (MS) is the ratio of the number of killed mutants over the total number of non-equivalent mutants."* III-A-4: a strongly subsuming HOM is *"only killed by a subset of the intersection of test cases that kill each FOM from which it is constructed."* IX-A: *"we seek to retain the highly valuable, so-called stubborn mutants, while filtering out those that are equivalent. However, behaviourally these two classes of mutants are highly similar."* | Excluding the equivalent plant from the score is standard (O3). A plant that is killed only when its parts are combined has a name and a definition (the shape of O1). Before excluding a plant, show it is equivalent and not merely stubborn. |
| A | Papadakis, Kintis, Zhang, Jia, Le Traon & Harman (2019), "Mutation Testing Advances: An Analysis and Survey", Advances in Computers | full text, the authors' preprint https://mutationtesting.uni.lu/survey.pdf, sha256 63b7bfca877cd466, 1,129,278 bytes, 153 pp. | s.5: *"remove some problematic mutants, such as equivalent ... and redundant mutants, i.e., mutants that are semantically different to the original program but are subsumed by others"*. s.4: test cases kill *"a much larger ratio of complex (higher order) mutants than simple ones ... indicating that higher order mutants are of relatively lower strength than the first order ones."* s.2: *"there is no formal subsumption relation between any of the variants"* (weak, firm, strong). | ARGUES AGAINST O1 as a stronger check, and for removing redundant plants (O3). It gives O4, which judges internal state, no ordering above outcome judging. |
| A | Madeyski, Orzeszyna, Torkar & Józala (2014), "Overcoming the Equivalent Mutant Problem", IEEE TSE 40(1), doi 10.1109/TSE.2013.44 | full text, the authors' preprint https://madeyski.e-informatyka.pl/download/Madeyski14TSE.pdf, sha256 bad1b681b1d6d6ce, 1,126,684 bytes, 22 pp. | s.8: *"the SOM approach hides some of the equivalent mutants behind killable mutants."* s.6.5: *"our second order mutants appear to be easier to kill then first order mutants."* s.9: second-order techniques improve efficiency *"at a cost in the testing strength."* Scope: *"our SOM strategies do not search for subsuming HOMs"*. | ARGUES AGAINST O1. A both-off plant that reds shows that the pair matters, and can hide whether either defence alone does. |
| NOT USED | Jia & Harman (2009), "Higher Order Mutation Testing", IST 51(10), doi 10.1016/j.infsof.2009.04.016 | no full text reachable | Its definitions are reached second-hand, through the two rows above. | none |
| NOT USED | Harman, Jia, Mateo & Polo (2014), "Angels and Monsters", ASE, doi 10.1145/2642937.2643008 | HTTP 403 | none | none |

Nothing on our stores is a step-2 input: the plant is synthetic, and step 1's table is the measurement.


## 3. Step 3: the options refined, and the recommendation

**Reconciliation.**
- *The code* (what runs): two defences, CL-261's `witness_unrescaled` and the step's young hold. Each has
  its own single-fault unit plants: `tests/test_cl243_split_window.py` for CL-261, and
  `tests/test_cl1114_located_step.py` with `tests/test_cl1437_young_seam.py` for the step.
- *The vault and record* (what was ruled): R24, under which every invariant keeps a RED plant, and
  addendum 1845, which turns the step on.
- *The sources* (what is known): exclude an equivalent plant from the score, but prove that it is
  equivalent and not stubborn. A combined plant is weaker and can hide its parts.

Where they disagree, and why. The sources' O3 assumes a suite scored by a ratio, where dropping one mutant
costs nothing. Our gate is per-invariant: dropping S9's only plant leaves S9 with no RED plant at all,
which R24 forbids. So pure O3 does not carry over. The objection to O1 (it hides its parts) is answered
here by the code, not the gate: each defence's own unit plants already show it is needed, and the gate's
plant only has to show that S9 sees the outcome.

**Stubborn or equivalent, measured.** The single plant reads GREEN on 231 of 231 young rows on both seeds
(step 1). The step's young hold holds every row that CL-261's check would have held. Within the gate's
worlds, it is equivalent with respect to S9, not stubborn.

**Recommendation: O1 with O3's reporting.**
- `trust_witness` plants BOTH defences off: `witness_unrescaled` False and the step's young-seam
  consult off. R24's text becomes *"neither the witness's rescale check nor the step's young hold stands:
  a young raw split reads ALREADY_ADJUSTED (S9)"*.
- The single-defence result is REPORTED, deciding nothing: S9 stays GREEN with either defence removed.
  This is the gate's own record that the series is doubly defended.
- No invariant, threshold or scope moves. Only the plant and its R24 line change.

The alternative is O2: keep the plant and turn the step off inside it. It is rejected because it plants
a configuration the live code no longer runs.

**Four-step: step 3 of 4**


## 4. Step 4a: pre-registration (fixed before the gate runs on its seeds)

**Simulation leg:** scripts/mc_cl1520_s9_replant.py

- *Gate:* `scripts/mc_cl1520_s9_replant.py` (committed with this section). It loads
  `scripts/mc_f70_data_acts.py` as it is in this tree (blob recorded) and applies the gate's own `main()`
  pin (`NON_US_ADJUSTED_DEFAULT` False). It turns `LOCATED_STEP` on in-process, because the switch is
  parked. Each arm runs in its own process.
- *Arms:* `none`; `both` (O1: `witness_unrescaled` False AND `split_adjust._young_seam` False);
  `single_cl261` (today's `trust_witness`); `single_hold` (the young-seam consult off only).
- *Seeds:* fresh, chosen a priori: 20270301 and 20270302. Neither has been run before this commit.
  Seed 20261013 was used in step 1 and for one smoke run of this script. That smoke run first showed
  S5 False on every arm, because the harness lacked the gate's `main()` pin; it was fixed before this
  section, and is disclosed here.
- *Criteria, each on both seeds:*
  - **C1:** `none` reads S9 True.
  - **C2:** `both` reads S9 False with `s9a_young_read_already_adjusted` > 0, so it is red by the fault,
    not by starvation.
  - **C4:** the whole gate under `both` reads S9 False.
- *Reported, deciding nothing:*
  - the single-defence arms (predicted S9 True: the series is doubly defended);
  - the other invariants under `both` (predicted all True).
- *Outcome rule:* GREEN if C1, C2 and C4 hold on both seeds. Otherwise RED, and O1 is not recommended.
- *Materiality:* any arm that misses its criterion on either seed decides the outcome. There is no
  tolerance, because every criterion is a boolean.

**Four-step: step 4 of 4 (pre-registered; results to follow)**


## 5. Step 4b: results against the pre-registration at 57793e8a

Records: `artifacts/mc_cl1520_s9/run1.json` (seed 20270301) and `artifacts/mc_cl1520_s9/run2.json`
(seed 20270302). Each carries the gate and split_adjust blobs it read.

| Criterion | Seed 20270301 | Seed 20270302 |
|---|---|---|
| C1 `none` S9 True | PASS (238 young rows, all held) | PASS (217, all held) |
| C2 `both` S9 False, red by the fault | PASS (238 read ALREADY_ADJUSTED, 238 raw jumps served) | PASS (210 and 210) |
| C4 whole gate under `both`, S9 False | PASS | PASS |

Outcome, by the pre-registered rule: **GREEN**.

**Reported, deciding nothing.**
- The single-defence arms read S9 True on both seeds, as predicted: the series is doubly defended.
- One prediction MISSED. Under `both`, S7 also reads False on both fresh seeds; it read True on 20261013.
  Turning off the young-seam consult removes the step's CL-1437 cure, so S7's young-seam rows read
  ALREADY_ADJUSTED again. Seed 20261013 holds no such rows (`tests/test_cl1437_young_seam.py`'s header).
  So the O1 plant is not S9-specific: it also reds S7 wherever young-seam rows exist. C2 shows S9 is red
  by its own fault. The extra red is the CL-1437 regression showing, and S7 is the invariant that should
  see it.
- No other invariant moves.

**Recommendation, unchanged from step 3:** adopt O1 as a §46.3 repair to the plant.
- `trust_witness` plants both defences off.
- Its R24 line is reworded to match.
- The single-defence GREEN is reported.
- It lands as its own commit, then the parked switch, which turns the plant test green again.

**Agreement:** the store leg (steps 1 and 4: only both defences off reds S9, on four seeds) and the
planted runs agree on O1. The sources disagree. Papadakis et al. and Madeyski et al. call higher-order
plants weaker and able to hide their parts, and Jia & Harman's score would simply exclude the equivalent
plant. We do not follow the sources there, because our gate is scored per invariant: excluding the plant
leaves S9 with none. The hiding concern is answered by each defence's own unit plants, not by this gate.

**Four-step: READY**


## 6. Step 2, re-landed: the re-fetch record

*Why re-landed:* ask_readiness read the first round NOT READY on order. Steps 2 and 3 shared one commit
(5148a902), and the gate was committed with its pre-registration (57793e8a). That round's results stay on
the record (sections 4 and 5) and are not the ones this ask rests on. The round is re-run in order from
here: step 2 alone, step 3 restated alone, pre-registration 2 alone, then the gate alone.

`tools/refetch_check.py run` read all three rows UNFETCHABLE: *"PDF returned as compressed binary,
truncated; no verbatim text readable"*. The record is `research/R-CL1520-s9-plant-two-defences.refetch.json`.
Each source was read in full by this session from the bytes fetched on 2026-12-22, and every quote in
section 2 was found verbatim in the extracted text (pypdf; one Madeyski quote is broken by hyphenation,
*"mu- tants"*):
- Jia & Harman (2011): sha256 056ac9b99410321c, 1,181,976 bytes, 31 pp.
- Papadakis et al. (2019): sha256 63b7bfca877cd466, 1,129,278 bytes, 153 pp.
- Madeyski et al. (2014): sha256 bad1b681b1d6d6ce, 1,126,684 bytes, 22 pp.

The copies are copyrighted and are not committed. No source row changes, and no quote moves.


## 7. Step 3, restated: the recommendation

Steps 1 and 2 are unchanged since section 3, so the recommendation is restated after them, not changed.

**Recommendation: O1 with O3's reporting.**
- `trust_witness` plants BOTH defences off: `witness_unrescaled` False and `split_adjust._young_seam`
  False. Its R24 line reads *"neither the witness's rescale check nor the step's young hold stands: a
  young raw split reads ALREADY_ADJUSTED (S9)"*.
- The single-defence result is reported, deciding nothing.
- No invariant, threshold or scope moves.

**Reason.** The gate is scored per invariant, so excluding the equivalent plant (the sources' O3) would
leave S9 with no RED plant, which R24 forbids. The sources' objection to combined plants (they are weaker,
and they hide their parts) is answered by each defence's own unit plants, which stay in the suite. O2 is
rejected because it plants a configuration the live code no longer runs. O4 is rejected because it would
judge mechanism, not outcome.

**What the first round showed, carried as design evidence only:** both off reds S9 on seeds 20270301 and
20270302, and also reds S7 wherever young-seam rows exist (the CL-1437 cure removed). Pre-registration 2
predicts this, and scores S9 only.

**Four-step: step 3 of 4**


## 8. Step 4c: pre-registration 2 (fixed before the gate runs on its seeds)

*Why a second one:* see section 6. No seed below has been run.

**Gate:** scripts/mc_cl1520_s9_replant_2.py (the wrapper, committed alone after this section)
**Gate under test:** scripts/mc_cl1520_s9_replant.py
at blob b239255dfbc3798d2d6be625c2e89fd38e19df96
**Gate under test:** scripts/mc_f70_data_acts.py
at blob e519b48d3641437e1926a034ce700c529d68f70d
**Seeds:** 20270303 and 20270304, one run each, records artifacts/mc_cl1520_s9/prereg2_run1.json and
prereg2_run2.json. Neither seed was run before.
**Seeds already seen (design only, never scored here):** 20261013, 20270301, 20270302.

**Deciding inputs:** C1, C2, C4

**Criteria, restated verbatim from pre-registration 1 (57793e8a), nothing moved:**
- **C1:** `none` reads S9 True.
- **C2:** `both` reads S9 False with `s9a_young_read_already_adjusted` > 0, so it is red by the fault,
  not by starvation.
- **C4:** the whole gate under `both` reads S9 False.

**Outcome rule:** GREEN if C1, C2 and C4 hold on both seeds. Otherwise RED, and O1 is not recommended.

**Reported, deciding nothing, with predictions:**
- `single_cl261` and `single_hold` read S9 True.
- Under `both`, S7 may also read False where the seed's worlds hold young-seam rows. The first round saw
  this on 20270301 and 20270302.
- Every other invariant reads True.

**Feasibility:** each seed's S9 worlds held 217 to 238 young discernible rows in the first round. A
seed with zero young rows would starve C1 and C2, and the wrapper reports the run RED if `none` has no
young rows.

The wrapper's one addition: it refuses to run unless both gates under test are at their pinned blobs,
and the record carries both blobs.


## 9. Step 4d: results against pre-registration 2 at 1901d786

Gate 492d9414 (the wrapper, committed alone). Records: `artifacts/mc_cl1520_s9/prereg2_run1.json` (seed
20270303) and `artifacts/mc_cl1520_s9/prereg2_run2.json` (seed 20270304), each with both pinned blobs.
Starved: no.

| Criterion | Seed 20270303 | Seed 20270304 |
|---|---|---|
| C1 `none` S9 True | PASS (224 young rows, all held) | PASS (231, all held) |
| C2 `both` S9 False, red by the fault | PASS (224 read ALREADY_ADJUSTED, 224 raw jumps served) | PASS (231 and 231) |
| C4 whole gate under `both`, S9 False | PASS | PASS |

Outcome, by the pre-registered rule: **GREEN**.

**Reported, deciding nothing.**
- The single-defence arms read S9 True on both seeds, as predicted.
- Under `both`, S7 reads False on both seeds, as predicted.
- One prediction MISSED: under `both`, S4 also reads False on 20270303. This is not the plant's doing.
  With LOCATED_STEP on and NOTHING planted, the whole F70 gate on 20270303 reads *"VERDICT RED (10 of 11
  invariants; seed 20270303; plant none"*, with S4 False. With the step off it reads GREEN 11/11.
  - The one failing row is world k=377: intraday, ratio 1.1, sigma 0.02, nominal z 1.59, event
    2000-03-06 13:30, APPLIED by `witness_step` at its own bar.
  - Measured BY DATE, the application is exact (max |log diff| 2.2e-16). But the reading dropped two
    genuine bars (2000-03-07 18:30 and 19:30, a clean +8.7% move about the split's size, read as
    misplaced prints).
  - The gate's `exact` pairs the adjusted series with the clean walk BY POSITION
    (`zip(a.series, clean)` in `part_s`). After a drop, every later bar is compared with the wrong one:
    1,031 bars "off" by up to 0.343.
  - So S4-B' reads RED on a measuring defect in the gate. It is logged as its own row, and it too must
    be repaired before the switch lands.
  - The drop of two real bars is the misplaced-print rule's known cost (S8's domain). It is reported
    here, not judged.

**Recommendation for R-CL1520-1, unchanged:** O1, as in section 7.

**Agreement:** the store leg (both defences off reds S9 on six seeds: 20261013, 20270301 to 20270304),
the planted runs and the reconciliation agree on O1. The sources disagree, for the reason section 3 gives
(our gate is scored per invariant). The miss above does not bear on S9's plant. It bears on the switch,
and is carried to its own row.

**Four-step: READY**


## 10. Step 4e: pre-registration 3 (fixed before the gate runs on its seeds)

*Why a third one, and why its seeds are new:* ask_readiness read pre-registration 2 NOT READY on form,
not on outcome. Its blob pins split the path and the blob over two lines, so neither gate under test
read as pinned (G1). Its records carried no feasibility block (F2, o4e, addendum 1542). Pre-registration
2's GREEN stays on the record and is not the result this ask rests on. Criteria and outcome rule are
unchanged. The new wrapper adds only the block, declared before scoring.

**Gate:** scripts/mc_cl1520_s9_replant_3.py (the wrapper, committed alone after this section)
**Gate under test:** `scripts/mc_cl1520_s9_replant.py` at blob `b239255dfbc3798d2d6be625c2e89fd38e19df96`
**Gate under test:** `scripts/mc_f70_data_acts.py` at blob `e519b48d3641437e1926a034ce700c529d68f70d`
**Seeds:** 20270305 and 20270306, one run each, records artifacts/mc_cl1520_s9/prereg3_run1.json and
prereg3_run2.json. Neither seed was run before.
**Seeds already seen (never scored here):** 20261013, 20270301, 20270302, 20270303, 20270304.

**Deciding inputs:** C1, C2, C4

**Feasibility, declared before scoring.** Each deciding input is counted from its decision times: the
young, discernible, unrescaled raw S9 worlds the seed builds, with the step on and nothing planted. The
gate's `ref` and `n` decide which worlds qualify, not the code under test. The floor is 1 (FLOOR).

**Criteria, restated verbatim from pre-registration 1 (57793e8a), nothing moved:**
- **C1:** `none` reads S9 True.
- **C2:** `both` reads S9 False with `s9a_young_read_already_adjusted` > 0, so it is red by the fault,
  not by starvation.
- **C4:** the whole gate under `both` reads S9 False.

**Outcome rule:** GREEN if C1, C2 and C4 hold on both seeds. Otherwise RED, and O1 is not recommended.

**Reported, deciding nothing, with predictions:**
- the single-defence arms read S9 True;
- under `both`, S7 may read False where young-seam rows exist;
- under `both`, S4 may read False where a step application drops bars (CL-1522, the gate's positional
  exactness);
- every other invariant reads True.


## 11. Step 4f: results against pre-registration 3 at b7b066d3

Gate 156f5ff9 (the wrapper, committed alone). Records: `artifacts/mc_cl1520_s9/prereg3_run1.json` (seed
20270305) and `artifacts/mc_cl1520_s9/prereg3_run2.json` (seed 20270306). Each carries both pinned blobs and
a feasibility block declared before scoring: 231 and 238 decision times per input, against a floor of 1,
feasible.

| Criterion | Seed 20270305 | Seed 20270306 |
|---|---|---|
| C1 `none` S9 True | PASS (231 young rows, all held) | PASS (238, all held) |
| C2 `both` S9 False, red by the fault | PASS (231 read ALREADY_ADJUSTED, 231 raw jumps served) | PASS (238 and 238) |
| C4 whole gate under `both`, S9 False | PASS | PASS |

Outcome, by the pre-registered rule: **GREEN**.

**Reported, deciding nothing, all as predicted:**
- the single-defence arms read S9 True on both seeds;
- under `both`, S7 reads False on 20270306 (young-seam rows) and True on 20270305;
- S4 reads True on both seeds (no dropping application on these worlds);
- every other invariant reads True.

**Recommendation, unchanged:** O1, as in section 7. `trust_witness` plants both defences off; its R24 line
is reworded; the single-defence GREEN is reported. It lands as its own §46.3 commit. The parked switch then
waits on CL-1522 as well (section 9).

**Agreement:** the store leg (both defences off reds S9 on eight seeds: 20261013 and 20270301 to 20270306),
the planted runs and the reconciliation agree on O1. The sources disagree (section 3): their exclusion
rule assumes a suite scored by a ratio, and our gate is scored per invariant. The hiding concern is
answered by each defence's own unit plants.

**Four-step: READY**
