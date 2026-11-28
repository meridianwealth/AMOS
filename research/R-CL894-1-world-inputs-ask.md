# R-CL894-1 — may the loop no-op gate's world hold planted inputs? The four steps

Session A3, worktree wt-A3, F239-LOOP-NOOP-GATE-LEAK / CL-894, 2026-11-20. **Sent back** by Hussain's word of
2026-11-20, *"ones which are not please send them back to finish the four step method"* (ledger 6d451fde):
R-CL894-1 was a self-resolved provisional that never ran the four steps. It stays in force as built (addendum 718)
while this runs. Nothing is built or changed by this note; it ends in one ask.

**The question.** CL-894's build (3d7fcd36, addendum 1391) gave the gate `scripts/mc_loop_stage_noop.py` a world
with inputs: ten planted daily cache pairs and `market_data.CACHE` re-pointed into the world for each drive, so the
regime-proposal stage runs on planted series. Is that harness isolation (eng, as CL-551 and CL-218 were), or is the
gate's world part of the check, so that a planted input is a change to the check under R3, which needs its own
route and ruling? The build's own reasoning is in `research/R-CL894-noop-gate-data-layer.md` (read in full first).

## 1. Step 1 — each option broken alone, on our own records (2026-11-20)

### 1.1 The options

- **(P)** as built: planted synthetic series (drawn from the gate's own seed by `series_for`), the cache re-pointed,
  the network tripwire armed.
- **(S)** the rejected alternative: pin `regime_proposals.sweep_once` as a recorded call; no plant, no re-point;
  the tripwire kept.
- **(E)** a defined EMPTY input: re-point the cache into the world and plant nothing; the tripwire kept.
- **(L)** a live snapshot: copy the live tree's own ten daily pairs into the world at build time; re-point and
  tripwire kept.
- **(D)** as before the build (base a319bb65): no world cache.

### 1.2 How each was measured

Each of (S), (E) and (L) is the committed gate with one edit, kept as a unified diff against
`scripts/mc_loop_stage_noop.py` at HEAD in `research/cl894_1/variant_*.diff` (applied to a temporary copy beside
the gate, run, and removed). (P) is the gate at HEAD. All four were run on 2026-11-20 in wt-A3
with `--seed 20261007 --twice`, the seed of the build's own record; (D) is the build note's measurement on
a319bb65 (its "Route" and "Measured" sections), not re-run, because re-running it fetches from the vendor.

| Option | Verdict | Calls, ledgers compared | I5 | B3 digest, twice | The regime stage, in its own log line |
|---|---|---|---|---|---|
| (P) planted | GREEN | 228, 62 | HOLDS | ece8a4f88e81ecec, STABLE | "series missing []", considered 1 |
| (S) pinned | GREEN | 228, 40 | HOLDS | 2b225a00b5483ff4, STABLE | "regime proposals sweep-end record failed: KeyError: 'skipped'" |
| (E) empty | **RED** | 228, 42 | **BROKEN**: "[one] before reached for the network (refused): eodhd.com", and the same in all four drives | ce6c737d2bc93561, STABLE | "series missing" all ten |
| (L) live snapshot | GREEN | 228, 62 | HOLDS | 9fdad23f47dfff78, STABLE | "series missing []", considered 1 |
| (D) before the build | RED | (252, 40 in the row) | ten vendor fetches a drive in a worktree; READ_FAILED in the live tree | — | fetched or failed |

With `--all-plants` (one run each, seed 20261007): (P) 6 of 6 plants caught (the build's own record, 3d7fcd36);
(L) 6 of 6; (S) 6 of 6. (E) and (D) are RED before any plant runs. The one-line summaries of every run are kept in
`research/cl894_1/run_*.txt`.

**What none of the six plants touches:** the regime stage itself. All six edit the loop's own stages (run_on
threading, an exit, the cell order, a shared list) or reach the live folder. So "6 of 6" says nothing about whether
an option would see a change in or around the regime stage, which is the stage CL-894 brought into the world.

### 1.3 Each option, broken

**(P) planted synthetic series, as built.**
- *Holds:* GREEN, STABLE, 6 of 6, the stage's real code runs ("series missing []"), and the network is refused.
- *Break P1, the double can drift.* The planted pair is written by hand in the shape `_publish` writes; if that
  shape changes, the stage reads a degraded series identically in both arms and the proof covers less with no RED.
  The only guard is `test_plant_the_regime_stage_stays_inside_the_world`'s `missing == []` (build note,
  pre-mortem 4).
- *Break P2, the input is synthetic.* The series are drawn by the gate's own `series_for` from the seed, not
  vendor data. With "considered: 1" and "raised 0", the stage ran but proposed nothing, in every drive. A change
  that alters only what the stage proposes on real data could pass.
- *Break P3, it changed the compared counts* (40 to 62 ledgers). That is what R-CL894-1 asks about: is that a
  change to the check?

**(S) pin `sweep_once`.**
- *Holds:* GREEN, STABLE, 6 of 6, no network, no new input.
- *Break S1, measured: the pin's shape is wrong the moment it is written.* The loop reads the sweep's return:
  every drive logged "regime proposals sweep-end record failed: KeyError: 'skipped'". The stub had to know the
  return's keys, and did not; the loop's own fail-safe swallowed it, so the gate read GREEN over a stage that failed
  in both arms. That is Spadini et al.'s coupling, measured on this gate.
- *Break S2:* the stage's real code is out of the proof (40 ledgers, as before the build), and it is the fourth
  hand-kept pin where three were missed (CL-215, CL-551, CL-894).

**(E) defined empty input.**
- *Break E1, measured: RED on no change.* An empty cache is a miss, a miss is a fetch, and the tripwire refuses
  it: "reached for the network (refused): eodhd.com" in all four drives. So an empty world is not a defined input
  for this layer; it is the vendor. To make (E) green the layer would need an offline mode the gate does not have.

**(L) a snapshot of the live cache.**
- *Holds:* GREEN, STABLE within a run, 6 of 6, the stage's real code runs on real series.
- *Break L1, the input is not in the tree.* The live files are rewritten daily: the three read today were written
  at 07:43Z to 07:50Z on 2026-11-20. Two runs on two days compare two different inputs, the gate's record cannot be
  reproduced from a commit, and the build note's B3 digest (stable across runs of one seed) holds only within a day.
- *Break L2, it reads the live tree from a harness.* The variant copies by an absolute path to the live tree before
  the drive; in a release, an estate copy or a clean clone, the files may be absent and (L) falls back to (E):
  RED. And copying from the live tree is the class of reach CL-551 and the live-read plant exist to refuse.

**(D) as before the build.** RED on no change: ten vendor fetches a drive in a worktree, READ_FAILED in the live
tree (build note, "Route"). F19's refactor has no proof behind it.

### 1.4 What step 1 hands to step 2

1. Only (P) and (L) give the stage a defined input and run its code; (S) runs a stub whose shape was wrong at once;
   (E) and (D) read RED on no change.
2. (L)'s input moves every day and lives outside the tree; (P)'s is in the tree and fixed by the seed.
3. None of the six plants exercises the regime stage, so no option has yet been shown to catch a change there.
   Step 4 needs a plant that does.
4. Step 2 must read what the literature and our own rulings say about whether a test's FIXTURE (its world and
   inputs) is part of the test's oracle, and whether changing it is a change to the check (R3, ARCH-06 46.3).

## 2. Step 2 — research at each break, graded, quoted (2026-11-20)


**How it was read.** Our own rules were read directly: R3 in `CLAUDE.md`, ARCH-06 46.3 in the vault
(`01-architecture/S46-probability-and-stress-assessment.md`), and the commits of the two precedents. The outside
sources were read by one research leg of this session through a fetch tool on 2026-11-20; it reports each quote as
read in the page's full text unless marked. Grades: A peer-reviewed; B practitioner text by someone selling something
(named); C anecdote; spec a maintainer documenting its own tool.

### 2.1 Our own rules: what is "the check"?

| Source | Verbatim | What it settles |
|---|---|---|
| R3, `CLAUDE.md` (Hussain, 2026-08-11) | "Nothing about the check may be changed to accommodate the build. Not the scenario, not the threshold, not the criterion." and "never taken in the same act as a build." | The check is named by its parts: scenario, threshold, criterion. A world's input is not named; the timing rule is: never in the same act as a build. CL-894's build changed no threshold or criterion, and there was no build of F19 in that act (F19 is pooled, not started) |
| ARCH-06 46.3, REGISTRATION | "S1 Stressor \| Condition injected, parameterisation, timing distribution" ... "S4 Detection oracle \| How an assessor determines from the run record alone whether S2 occurred" | **Argues the other way, for a scenario:** a registered scenario's injected condition and its parameterisation are FROZEN fields beside its oracle, so for a scenario the inputs are part of what may not change |
| ARCH-06 46.3, the same | "A registered scenario may not be replaced, re-parameterised or reclassified to make a result more favourable." | The test of a forbidden change is its MOTIVE and effect: "to make a result more favourable". CL-894's plant did turn RED to GREEN; whether that is more favourable or more true is the question |
| ARCH-06 46.3, REMOVAL (c) | "its oracle reads a field the scenario builder supplies rather than one the system produces, so the verdict measures the harness." | A scenario whose verdict measures the harness is defective. The old gate's verdict on the regime stage measured the harness: what the vendor sent that day, or a lock refusal (step 1, (D)) |
| Precedent CL-218, commit b56f1720 (F22) | "the L13 no-op gate normalises each version's own source digest (a CHECK repair, its own commit)" | This same gate was repaired before as "a CHECK repair, its own commit", eng, no ruling |
| Precedent CL-551, commit cc1d7a1f (F118) | "the loop no-op gate's world is re-isolated. GREEN on 246 recorded calls and 36 ledgers" | The gate's world was changed before, in its own act, eng, no ruling, and its counts moved (to 246 / 36) |

**Scope of the precedents.** The gate is an MC harness under `scripts/`; it is not a scenario registered in vault
`02-scenarios/`, so 46.3 does not govern it by its own words. 46.3 is quoted here because it is the estate's one
written rule on whether a check's inputs are part of the check, and it says they are, for scenarios.

### 2.2 Outside sources: fixture and oracle

| Grade | Source | Verbatim | What it settles |
|---|---|---|---|
| spec (the pytest maintainers) | pytest docs, "About fixtures", docs.pytest.org/en/stable/explanation/fixtures.html | "In testing, a fixture provides a defined, reliable and consistent context for the tests." | A fixture's job is a DEFINED context. The old gate's regime input was not defined (step 1, (D)) |
| B (Fowler, author and Thoughtworks consultancy; relays Meszaros second-hand) | "TestDouble", martinfowler.com/bliki/TestDouble.html | "Fake objects actually have working implementations, but usually take some shortcut"; "Stubs provide canned answers to calls made during the test," | (P) and (L) are FAKES behind the data layer; (S) is a STUB of the stage. Different doubles |
| B (Google engineers; the book is sold by O'Reilly) | *Software Engineering at Google*, ch. 13, abseil.io/resources/swe-book/html/ch13.html | "With stubbing, there is no way to ensure the function being stubbed behaves like the real implementation"; "A fake must have its own tests to ensure that it conforms to the API of its corresponding real implementation." | Against (S), measured in step 1 (KeyError 'skipped'). And the duty (P) carries: the planted pair must be tested against the real layer's shape (step 1, P1) |
| spec (the Jest maintainers) | Jest docs, "Snapshot Testing", jestjs.io/docs/snapshot-testing | "They should be considered part of a test, similar to the value of any other assertion in Jest."; "In this case we can mock the Date.now() method to return a consistent value every time the test is run" | **Both ways.** The stored output is an assertion; and controlling an input to make the run deterministic is presented as making the test deterministic, not as changing the assertion. Our gate compares two versions on one world, so a planted input changes no stored expectation: both arms see it |
| spec (the Cucumber maintainers) | Gherkin reference, cucumber.io/docs/gherkin/reference/ | "Given steps are used to describe the initial context of the system - the scene of the scenario."; "As a whole, your examples are an executable specification of the system." | **Argues the other way:** in this tradition the Given, the world, is part of the specification |
| B (Industrial Logic, sells coaching and training) | "Characterization Testing in Nuclear Power and Software", industriallogic.com, 2020-01-28 | "apply known inputs to a process to verify the output against a known result."; "The inputs will exercise all parts of the code" | A characterization test's power is a property of its inputs. Bears on step 1's finding that no plant touches the regime stage |
| preprint, venue not verified | "Topological Differential Testing", arXiv 2003.00976, section 1 (cites McKeeman second-hand) | "TDT assumes the existence of an appropriate reference corpus" | What a two-version comparison can detect is bounded by its input corpus |
| NOT USED | Barr et al. 2015 (IEEE TSE, the oracle survey); McKeeman 1998; Meszaros's own pages; Staats et al. 2011; Gulzar et al. 2019 | — | Full text could not be read in this run (PDF not decodable, 403 or 404); left out |
| C, NOT LEANED ON | Iglesias, "Golden Master" cookbook (personal blog, 2025) | — | Anecdote; agrees with Industrial Logic |

### 2.3 What step 2 changes against step 1

1. **The sources split, and say so.** The xUnit tradition (pytest, Fowler, Jest) separates the world (arrange,
   setup) from the oracle (assert, verify). The specification tradition (Gherkin) and our own 46.3, for registered
   scenarios, put the world inside the specification. No source rules on our exact case: a harness comparing two
   versions on one shared world.
2. **What does not split:** a two-version comparison detects only what its inputs exercise (Industrial Logic, TDT).
   So the world decides the gate's POWER even where it is not its criterion. That is why step 1's finding matters:
   none of the six plants exercises the regime stage.
3. **Stubbing (S) is argued against by the source that argues most for doubles** (Google ch. 13), and step 1
   measured the reason: the stub's shape was wrong at once.
4. **The estate's own precedents** (CL-218, CL-551) treated this gate's world and normalisation as a check repair,
   eng, in its own act. R3's own words name scenario, threshold and criterion, and the act rule; a world input is
   not named. 46.3's removal case (c) calls a verdict that "measures the harness" defective, which is what the old
   gate's regime leg did.
5. **The literature leaves one duty on (P):** a fake must be tested against the real thing's shape (Google ch. 13),
   which today is one assertion (`missing == []`).

## 3. Step 1 again — the refined option, broken on our records (2026-11-20)

Step 2 refines (P) into **(P+)**: as built, plus the two things the sources say it owes. (i) A fidelity test: the
planted pair is compared, key by key and type by type, with a pair the real layer published, so a change of the
layer's shape reads RED (Google ch. 13; step 1, P1). (ii) A regime-stage plant among the gate's plants, a version of
the loop that changes what it passes to the stage, which the gate must catch (step 2.3, point 2; step 1, point 3).
Nothing else moves: the same planted series, the same re-point, the same tripwire, no threshold or criterion.

**Measured, for (i), on this tree, 2026-11-20:** the gate's own `plant_data_cache` (seed 20261007) against the live
tree's `BTC-USD_CC_daily` pair. Sidecar keys: none planted-only, none live-only; no key whose value type differs;
CSV header `date,value` in both; 3,000 planted rows against 5,975 live. So the fake matches the real shape today,
and the test (i) would pin it. Derived from data: the live pair read at 2026-11-20.

**(P+), broken.**
- *Break P+1, (ii) is unmeasured.* Whether the gate catches a change around the regime stage under (P), and not
  under (S) or (E), is the open question of step 1; it is what step 4 measures. If (P) misses it too, the world's
  inputs bought no power on that stage, only an end to the vendor reach.
- *Break P+2, the series are short and quiet.* 3,000 planted rows against 5,975 live, and the stage raised nothing
  in any drive ("raised 0"). A plant that changes only what a raised proposal does would pass. (ii) must therefore
  change what the loop PASSES to the stage (its instruments or its run date), which the stage records whether or
  not it raises.
- *Break P+3, two more things to keep.* A fidelity test and a plant are two more pinned facts in a harness that has
  missed three callers. Each is a test that reads RED when it drifts, not a list kept by hand, so it fails loud.

The options (S), (E), (L) and (D) are not changed by the refinement; their breaks stand as in section 1.

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-11-20)

**Recommended: confirm R-CL894-1 as built, (P), and complete it as (P+)**: a fidelity test of the planted pair
against a real published pair, and a regime-stage plant, `regime-drop-instrument`, that drops one instrument from
what the loop passes to `sweep_once`, which the gate must catch. Both are built as a CHECK repair in their own act,
eng, after the ruling. **The reading to rule:** a no-op gate's world is its fixture, not its criterion; but the world
decides the gate's power, so a change to it is made only in its own act, never with a build the gate proves (R3's
act rule), and its record states the counts before and after, as CL-218 and CL-551 did.

**The reasons, each from a step above.**
1. **(P) is the only option that is GREEN on no change, runs the stage's real code on an input fixed in the tree,
   and keeps the vendor out** (step 1). (L) runs real code on an input that moves daily and lives outside the tree;
   (S) ran a stub whose shape was wrong at once; (E) and (D) read RED on no change.
2. **R3 names scenario, threshold and criterion; none moved** (step 2.1). The act rule held: CL-894 was its own act,
   and no build of F19 rode with it.
3. **46.3 argues the other way for registered scenarios** (their stressor is frozen), and Gherkin for specification
   by example (step 2.1, 2.2). The gate is not a registered scenario, and the old world's regime leg was a verdict
   that "measures the harness", which 46.3 itself calls defective (removal case (c)). So (P) repaired a defect of
   that kind rather than making a result more favourable.
4. **The sources agree the world bounds what a two-version comparison can catch** (Industrial Logic; the TDT
   preprint), and step 1 found that no plant touches the regime stage. Without (ii), (P) ended the vendor reach and
   bought no measured power on the stage it brought in. (P+) is what makes the input change earn its place.
5. **A fake owes a fidelity test** (Google ch. 13); today the planted pair matches the real shape (step 3), and (i)
   pins it.

**What it changes, exactly.** Nothing in R3, 46.3 or any threshold. In the gate: one test and one plant, later, by
build. In the record: a stated reading that a gate's world is its fixture, changed only in its own act.

**What is his to rule.** (1) The reading: the world is the fixture, changed in its own act (recommended), or the
world is part of the check, so each change to it needs his ruling first (then the plant and re-point come out by
dated edit and `sweep_once` is pinned, as the provisional said, and step 1's S1 applies). (2) Whether (P+)'s two
additions are built.

**Why not the others.** (S): its stub failed in every drive and the gate read GREEN over it (step 1, S1). (E): RED
on no change. (L): an input outside the tree that moves daily. (D): the RED that started CL-894.

**What step 4 will test, so this can fail.** That (P) is GREEN on no change and catches `regime-drop-instrument` on
every seed; whether (S) catches it (predicted: no, its stub ignores what it is passed); that (E) reads RED on no
change; and that (L) behaves as (P). If (P) misses the regime plant, the recommendation falls back to confirming (P)
for the vendor reach alone and reports that its inputs bought no power on the stage.

## 5. Step 4 — pre-registration (2026-11-20; committed before any gate code is written or run)

(Until the results landed, this section carried the line "Four-step: step 3 of 4", as the commit route admits a
note before its step-4 legs exist; the results below add its simulation-leg line.)

**What is run.** The estate's own no-op gate, `scripts/mc_loop_stage_noop.py` at the commit this pre-registration
lands on, under four options, each materialised by the new gate as a temporary copy beside it (removed after):
(P) the gate unchanged; (S) `sweep_once` pinned to a stub, no plant, no re-point; (E) the re-point kept, nothing
planted; (L) the live tree's ten daily pairs copied into the world. Each option's edit is the one in
`research/cl894_1/variant_*.diff` (committed at e1f398b2), re-made in the new gate as literal find-and-replace so
it refuses to run if the anchor has moved. Every copy also gains one entry in its `PLANTS` table:

- **`regime-drop-instrument`**: in the AFTER source of `scripts/loop_background.py`, replace
  `instruments=sorted(set(_RL_PAIRS.values())))` with `instruments=sorted(set(_RL_PAIRS.values()))[:-1])`. It drops
  one instrument from what the loop passes to the regime stage. Chosen in step 3 (break P+2): it changes what the
  stage is given whether or not the stage raises anything.

**The gate.** `scripts/mc_cl894_world_inputs.py`, with an `R24` literal, committed ALONE after this section and
before any scored run. Results are committed separately and cite this pre-registration's commit.

**Seeds.** Fixed: 20261007 (the build's record seed) and 894. Fresh: one drawn at run time from the operating system,
never run before, printed with the results. The no-op gate takes the seed by `--seed`.

**Runs per seed.** (P) with `--all-plants` (the unplanted comparison, then the six existing plants and the new one);
(S) with `--plant-regime-drop-instrument`; (E) unplanted; (L) with `--plant-regime-drop-instrument`.

**Invariants, each with what a failure changes.**

| | Invariant | Bar | If it fails |
|---|---|---|---|
| J1 | (P)'s unplanted comparison reads GREEN with I5 HOLDS | every seed | (P) is not a no-op world: R-CL894-1 cannot be confirmed; it goes to him as broken |
| J2 | (P) catches `regime-drop-instrument` (its PLANT line reads RED (caught)) | every seed | the planted inputs bought no measured power on the stage: the recommendation falls back to confirming (P) for the vendor reach alone, and (P+)'s plant is not offered |
| J3 | (P) catches the six existing plants | every seed | the change to the world cost power elsewhere: R-CL894-1 cannot be confirmed |
| J4 | (E)'s unplanted comparison reads RED with a refused network reach | every seed | step 1's (E) finding does not reproduce: section 1.3 is corrected before the ask |
| J5 | reported, NOT a bar: whether (S) catches the regime plant (predicted: no); whether (L) catches it (predicted: yes); (L)'s and (P)'s unplanted counts | none | none: it is the comparison the ask carries |

**Plants of this gate (each must make it FAIL).** `--plant-null-regime`: the regime plant's replacement equals its
anchor, so it changes nothing; J2 must fail. `--plant-no-repoint`: (P)'s copy loses the line that re-points
`market_data.CACHE`; J1 must fail.

**What is not tested, stated before the run.** Changes inside the regime stage's own module (the gate compares two
versions of the loop, not of the stage). Native code and child processes outside the audit hook (the build note's
stated limit). Whether the reading "a world is its fixture" is right: that is his ruling, not a measurement.

**Break-test of this pre-registration (drill step 14).**
- *Reused holdout:* step 1's runs used seed 20261007; it is kept as a fixed seed because it is the build's own record
  seed, and seed 894 and a fresh seed carry the bars too.
- *Hindsight labels:* none; the bars are verdict words the no-op gate prints.
- *Small N per cell:* one run per option per seed; the gate is deterministic for a seed (B3 STABLE in step 1), so a
  repeat adds nothing; three seeds vary the world.
- *Uncounted trials:* step 1's runs were exploratory and are counted as such; the regime plant was chosen in step 3
  before this section. A bar changed after a run is a new trial.
- *Cost differences:* none.
- *A settled ruling it re-opens:* none; CL-204 (a run never rewrites the committed artifact) is kept: no option run
  passes `--record`.
- *An existing module it duplicates:* none; it drives the existing gate and adds one plant to temporary copies.


**The legs as declared before the run.** Sources by letter grade (restating step 2's grades, none regraded):

| Grade | Source | What it carries here |
|---|---|---|
| B | Fowler, "TestDouble" (sells consulting and books) | a planted store is a fake, a pinned stage is a stub |
| B | *Software Engineering at Google*, ch. 13 (book sold by O'Reilly) | stubs leak; a fake owes a fidelity test |
| B | Industrial Logic, "Characterization Testing" (sells coaching) | a characterization test's power is a property of its inputs |
| spec | pytest, Jest and Gherkin documentation | fixture apart from oracle (pytest, Jest); the Given inside the specification (Gherkin, the other way) |

**Agreement:** before the run, the code (the gate as built is GREEN, I5 HOLDS, 6 of 6), the record (R3 names
scenario, threshold and criterion; the precedents CL-218 and CL-551 made this gate's world a check repair in its own
act) and the research (fixture apart from oracle in the xUnit tradition) agree that (P) changed the gate's fixture
and not its criterion. They DISAGREE in two places: 46.3 and Gherkin put a scenario's inputs inside its
specification; and the research says the inputs bound the gate's power, which no plant has yet measured on the
regime stage. The run is for the second.

## 6. Step 4 results (2026-11-20; these results answer the pre-registration committed at 826c3c68)

Order: pre-registration 826c3c68, gate alone d8509846, these results. Gate `scripts/mc_cl894_world_inputs.py`, blob
`cfd5635d04d444879c9388d710d22c89890c0a0c`, unchanged since its commit; compiled and not run before it. Run by A3 on
2026-11-20 in wt-A3. Fixed seeds 20261007 and 894; fresh seed 1374758382, drawn at run time from the operating
system and never run before. No bar was changed. Records: `research/cl894_1/gate_*.json`.

**Simulation leg:** scripts/mc_cl894_world_inputs.py

**One difference from the pre-registration's wording, stated:** section 5 says each option is "a temporary copy
beside it (removed after)". Writing such a copy is refused by the commit route's record-writers census, so the gate
as committed runs each option's edited source from memory under the gate's own path; nothing is written. The edits,
the plant, the runs and the bars are as pre-registered.

| | Invariant | Bar | seed 20261007 | seed 894 | fresh 1374758382 | Holds |
|---|---|---|---|---|---|---|
| J1 | (P) unplanted GREEN, I5 HOLDS | every seed | IDENTICAL, 228 calls / 62 ledgers | IDENTICAL, 234 / 60 | IDENTICAL, 230 / 58 | yes |
| J2 | (P) catches `regime-drop-instrument` | every seed | RED (caught) | RED (caught) | RED (caught) | yes |
| J3 | (P) catches the six existing plants | every seed | 6 of 6 | 6 of 6 | 6 of 6 | yes |
| J4 | (E) unplanted RED with a refused network reach | every seed | RED, refused | RED, refused | RED, refused | yes |

**Verdict: PASS on all three seeds.**

**J5, reported, not a bar** (the same on all three seeds):

| Option | Unplanted | Catches `regime-drop-instrument` | Ledgers compared (seed 20261007 / 894 / fresh) |
|---|---|---|---|
| (P) planted | GREEN | **yes** | 62 / 60 / 58 |
| (S) pinned | GREEN | **no** (predicted no) | 40 / 38 / 36 |
| (E) empty | RED (vendor reached, refused) | — | 42 / 40 / 38 |
| (L) live snapshot | GREEN | yes (predicted yes) | 62 / 60 / 58 |

**The plants of this gate.**
- `--plant-no-repoint`, both fixed seeds: **J1 FAILS** on both ((P) reads RED with a refused network reach), as
  required. On seed 894 J3 also fails, which was not named in advance: with no re-point the planted (P) run stops at
  its RED baseline and reports one plant line, not seven.
- `--plant-null-regime`: **the scored run CRASHED and recorded no verdict.** The no-op gate printed its plant line
  "GREEN — NOT CAUGHT", whose dash reached the pipe as byte 0x97, and this gate's text decoding raised
  (`research/cl894_1/gate_plant_null_regime_crash.txt`). That is a defect of this gate, found by its own plant, and
  NOT fixed here (a fix would be a new trial). A diagnostic run, NOT scored (the same `materialise`, seed
  20261007, output decoded with replacement; `research/cl894_1/diagnostic_null_regime.txt`), reads "PLANT
  regime-drop-instrument GREEN — NOT CAUGHT" and "RED ... 0 of 1 plants RAN and were caught": under the null
  plant J2 would fail, as required. One seed only, and by a diagnostic, not the gate.

### 6.1 What the results say

1. **The planted world buys power on the regime stage.** (P) catches a loop that drops one instrument from what it
   passes to the stage, on every seed; (S) does not, on any. The stub ignores what it is passed, so a change there is
   invisible to it. This is the measurement step 1 lacked: (P) did not only end a vendor reach.
2. **(P) keeps everything else.** No-op on no change, I5 holds, the six existing plants caught, on three seeds.
3. **(L) does what (P) does here, on today's live files**, and its breaks of step 1 stand (an input outside the tree,
   rewritten daily).
4. **(E) is RED on no change on every seed**, as step 1 found.

### 6.2 What the results do NOT show

- Changes inside the regime stage's own module: the gate compares two versions of the loop, not of the stage.
- Whether "a world is its fixture" is the right reading: that is his ruling, not a measurement.
- One plant of this gate was read only by a diagnostic (above).

### 6.3 Sources by letter grade, and where the three legs agree

| Grade | Source | What it carries here |
|---|---|---|
| B | Fowler, "TestDouble" (sells consulting and books) | a planted store is a fake; a pinned stage is a stub |
| B | *Software Engineering at Google*, ch. 13 (O'Reilly) | a stub cannot be shown to behave like the real thing; a fake owes a fidelity test |
| B | Industrial Logic, "Characterization Testing" (sells coaching) | the inputs decide what a comparison exercises |
| spec | pytest, Jest; Gherkin the other way | fixture apart from oracle; or the Given inside the specification |

**Agreement:** the code (the gate's runs), the record (R3's named parts; CL-218 and CL-551 as check repairs in their
own act) and the research (fixture apart from oracle; inputs bound power) agree that (P) changed the gate's fixture,
not its criterion, and the run adds what the research predicted: the planted inputs give the gate power on the
regime stage that the stub has not. **They disagree in one place:** ARCH-06 46.3 and the Gherkin tradition put a
scenario's inputs inside its specification. The gate is not a registered scenario, so the reading is put to him.

### 6.4 The ask (for the assistant to present; nothing is built)

**R-CL894-1. May the loop no-op gate's world hold planted inputs?** Plain terms: to stop the gate reaching the
market-data vendor, CL-894 gave its sandbox ten synthetic price series. The gate now runs the regime stage on them
and catches a change around that stage that a stub misses. The question is whether giving a test new inputs is a
change to the test.

- **(P+), recommended:** confirm it as built. Rule that a gate's world is its fixture, not its criterion, so it is
  changed only in its own act with its counts before and after, as CL-218 and CL-551 were. Later, as a check repair
  in its own act: add the regime-stage plant and a test that the planted series keep the real files' shape.
  Measured: GREEN on no change and the regime plant caught, on three seeds; the stub misses it on all three.
- **(S):** treat the world as part of the check; take the planted inputs out and pin the stage instead. Measured: the
  stub failed inside the loop in every drive (KeyError 'skipped') while the gate read GREEN, and it misses the
  regime plant.
- **(L):** copy the live tree's files in. Same result today, but the input is outside the tree and changes every day.
- **Not offered:** an empty world, or the gate as it was. Both read RED on no change.

Break-test: each option broken alone on the record, twice (sections 1 and 3); sources graded and quoted, five
outside sources dropped as unreadable in full; gate PASS on three seeds; one of its two plants failed as required,
the other crashed the gate and was read by a stated diagnostic.