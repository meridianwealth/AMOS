# R-VERIFY-DESIGN-2026-12-10 — verifying every build without the builder checking its own code

**Four-step: step 4 of 4** (complete: pre-registration 70bbe8bf, gate fa93046c, results below)

Session live-review, 2026-12-10, at repo 075fd234. Asked by Hussain (verbatim, abridged): "how can we do it so that
after every build it gets tested, so that no gaps are left ... not the builder who's coded is checking his own code.
We need to have like a two-way ratchet ... [idea 1] breadth and depth ... in a systematic manner ... automatically ...
by governance ... [idea 2] testing things the way Python executes code ... line by line ... [idea 3] each cluster, once
solved, gets tested by the other builder ... or ... first we build and then we launch an audit session ... double down
on my proposal, see if there are any better ideas ... break test it and then add it onto the simulation".

Governing record, read first: **addendum 775 (R-F21-1, ratified 2026-10-17)**: "the same-model review is declared NOT
independent in SR 11-7's sense; method diversity by planted faults is the in-interval substitute; a different model
family (HALT class 6) or a human reader stays his to grant". `research/R-F21-commit-route.md` lines 179-189 lists unit
tests, mc_ gates, the health checker and a peer session's review as **not independent**. Every option below is graded
against that ruling; none of them reopens it.

Inputs (all measured 2026-12-10, read-only):
- **D1** wave dataset, `scratchpad/verif_sim/wave_dataset.json` (each figure carries its source and method): the
  2026-12-09/10 audit waves, the close queue, the mutation harness, the benchmark, builder transcripts.
- **D2** the estate's existing post-build verification, by positive search (capability inventory, greps, caller traces).
- **D3** literature read in full text where possible (step 2).

## 1. Step 1 — each option broken alone, on our stores

The options: Hussain's four (O1-O4), and seven candidates from doubling down on them (A1-A7). Each is broken on what our
own records show, before any research or simulation.

| Option | What it is | Measured on our stores | Breaks |
|---|---|---|---|
| **O1** systematic breadth-then-depth audit after builds, governed | every build's scope gets a breadth pass, then depth where breadth is thin, as the 12-09/10 waves did by hand | breadth: 73 rows, 7.5 rows per active hour, median 25 active min a session; depth: 44 rows, 3.5 rows/hour, 29 min; on 21 contracts where breadth found no new fault, depth found new faults in **12 (57%)**; 14 breadth sightings were logged only in a later wave | (a) breadth alone misses most of what depth finds; (b) depth was DIRECTED by challengers' "depth owed" lists, so the measured depth yield is not that of an undirected depth pass; (c) same model throughout: not independent (775); (d) per-build, it costs about 54 active min against a build's median 70 |
| **O2** interpreter-order, line-by-line verification | a reader walks the changed code in execution order, statement by statement | no session has done it; the nearest is depth (3.5 rows/hour, 50k output tokens a row, the costliest yield measured); 19 depth contracts were left with a blocked residue | (a) no measured yield; (b) it is coverage by hand, and the mechanical form (a tracer listing which changed lines ran) does not exist: no coverage tool is installed (CL-1317); (c) the reader is the same model that must LOCATE the error, the step LLMs do worst (step 2) |
| **O3** dynamic team: a finished cluster is tested by another builder | builders cross-verify each other's closed clusters with spare context | the challenge wave is the nearest measurement: two same-model reviewers over the same pool caught 22 and 36 of the missed findings with 6 in common, detection about **0.17 and 0.27** each (Lincoln-Petersen N ≈ 132, Chapman 120.6, SE 32.3); peer challenge narrowed **46 of 93** rows and refuted 0, so it corrects scope more than it finds | (a) same model: not independent (775); (b) per-reviewer recall about a fifth; (c) the close route already cannot finish its work (next row), and a peer pass adds a hand per close; (d) the board allows one hand per session (CL-692), so a builder reviewing cannot build |
| **O4** build phase, then a separate audit session | waves, as run 12-09/10 | 177 audit rows in two days from about 70 sessions; 8.5% (15) of them are defects left in or returned to code a builder had marked fixed; depth found an independent post-build check for **0 of 10** FIXED rows | (a) latency: a defect lives until the next wave; (b) same model; (c) waves are run by hand and depend on someone launching them |
| **A1** blind spec-tests: a different session writes the acceptance tests from the row's named gap, BEFORE the build, without seeing the code | the builder must pass tests it did not write | not done in the estate; FIX_DRILL step 12's plant-first is written by the builder | (a) the test author shares the model, so a shared misreading of the gap's words survives; (b) costs a session per row; (c) needs the row to name its gap well (R3 already requires it) |
| **A2** mutation gate on changed lines at close | the close mutates the changed functions and needs a test that fails | the nightly harness exists for ruled sites only: 226 of 343 plants survive (66%); all 25 hand-declared edit plants are killed | (a) at today's survival rate a hard gate would refuse most closes; (b) mutants couple to most but not all real faults (step 2: 73%); (c) runtime on the close route, already the bottleneck |
| **A3** reach / wiring gate at close | a new public function or store nothing running reaches refuses the close | `HC.reach` runs nightly: 123 of 855 modules and 318 of 6,343 public functions unreached; K03 (built-not-called) is 11 of 177 audit rows and recurs across waves (CL-1294) | (a) parked-by-ruling code must be declared, or the gate refuses it; (b) catches one class only |
| **A4** different-model reviewer | a reviewer from another model family reads or tests each build | the Codex adapter exists (`role_adapters.VENDORS`), no role is qualified on it (CL-1274), and `codex-f10-20261106` built without folding | (a) **HALT class 6: Hussain's grant** (775); (b) correlation falls but does not vanish across models (step 2) |
| **A5** planted-fault calibration | plant known faults in a build's scope; a verifier's recall is measured on them; disagreement between two verifiers decides extra depth | the fault-class benchmark is run by hand, last full run 2026-10-03 (24 of 32), and is on 17-of-19-stale plants (CL-1214, CL-1273) | (a) plants test what we thought of planting; (b) a calibration is only as current as its plants |
| **A6** changed-line trace shown to the reviewer | the mechanical form of O2: record which changed lines the tests executed and show the un-run ones | absent (no coverage tool) | (a) coverage predicts detection only weakly (step 2); (b) information, not a gate |
| **A7** risk-weighted depth | spend depth where consequence is highest | the judge graded the 125 upheld rows: blocks the exit 7, risks capital when live 31, degrades the evidence 45, hygiene 42 | (a) a risk label is itself a judgement that can be wrong |

**The binding constraint every option meets: the close route.** Since 2026-11-25, 52 closes finished: **2 CLOSED**,
41 NOT_CLOSED, 8 DIED, 1 REFUSED; reds UNKNOWN 413, ENV 87, PEER 6, OWN 3; median queue wait **317 hours**; 118 queued.
CL-1329: check T left reachable tests unrun in 28 of 39 closes. Any verification put ON the close route inherits a
route that does not deliver verdicts; any put OFF it must not depend on a close finishing.

**What exists today (D2), by who performs it:** every FIX_DRILL verification step (differential, pre-mortem, measure,
plant-first, simulate, break test, triangulate, prove, citations) is the builder's own; the close's checks run in a
separate process on the builder's tests; the blind read at close is a separate session of the same model, advisory,
and its disagreement is dropped (CL-1215); the reviewer role `reviewer_at_submit` is defined and unqualified; the
adversarial judge is unreached; break tests are prescribed and performed by the builder (25 of 25). **No step in the
build route is independent in 775's sense.**

## 2. Step 2 — research at each break (full text; graded A peer-reviewed / B practitioner, seller named / C / E)

Read 2026-12-10 by a research leg; PDFs read through a text extractor, so quotes are verbatim fragments with section
numbers where pages were not recoverable. Sources read only as abstracts are listed NOT USED at the end.

| Break | Source (depth, grade) | What the full text says |
|---|---|---|
| same-model reviewers share blind spots (O1, O3, O4) | Knight & Leveson 1986, IEEE TSE 12(1) (PRIMARY, A) | 27 versions from one specification, 1M tests: coincident failures "substantially more than expected" (z = 100.55) |
| same, for coding agents | N-Version Programming with Coding Agents, arXiv 2606.20158 (PRIMARY, E: preprint replicating Knight & Leveson) | 48 agent-written versions: coincident failures 429 against an expected 115.36 (z = 29.20); "Crossing an agent boundary therefore does not eliminate highly correlated failure profiles" (IV-C); yet 3-version voting cut mean failures 387.44 to 130.99 (IV-E); ~~the shared root cause was a misreading of the specification~~ *(corrected 2026-12-11 after the re-fetch read this row PARTIAL; full text re-read, section 8):* the dominant co-failure cluster was a shared algorithmic mistake, "many implementations compute the circumcircle of the selected triple instead of the minimum enclosing circle" (IV-D), and "the dominant mechanisms are concrete implementation errors rather than specification mistakes" (IV-D); a specification ambiguity explains LICs #3 and #10 only; the abstract and conclusion still trace co-failures to "a small set of specification weaknesses" (VII) |
| same, across models | Kim et al., arXiv 2506.07962 (PRIMARY, E) | "models agree 60% of the time when both models err" against ~~about 33% by chance~~ *(corrected 2026-12-11 after the re-fetch read this row PARTIAL, section 8):* on the Helm leaderboard (MMLU), against 1/3 by chance there ("3 incorrect answer choices", 3.2); on HuggingFace the mean is 0.423 against a chance rate of about 0.12 (3.2); same provider and architecture raise it |
| a reviewer favours its own model's work | Panickssery et al., NeurIPS 2024 (PRIMARY, A) | GPT-4 recognised its own output 73.5% of the time; "Self-preference strength is linearly correlated with self-recognition" |
| self-checking without an oracle (O1-O4 as readings) | Huang et al., ICLR 2024 (PRIMARY, A) | intrinsic self-correction LOWERED accuracy (GPT-4 GSM8K 95.5 to 89.0); "the improvements vanish when oracle labels are not available"; debate no better than self-consistency |
| locating the error is the weak step (O2) | Tyen et al., arXiv 2311.08516 (PRIMARY, E) | best mistake-location accuracy 52.87 (GPT-4); ~~given the location, correction gains +18 to +44 points~~ *(corrected 2026-12-11 after the re-fetch read this row PARTIAL, section 8):* given the mistake location, backtracking raised accuracy by +18.04 to +43.92 points per task on traces whose answer was wrong (Table 6), and lowered it by up to 11.43 points on traces whose answer was right but held a mistaken step ("we take losses here", 4.1) |
| review finds few defects (O3) | Bacchelli & Bird, ICSE 2013 (PRIMARY, A); Czerwonka et al., ICSE 2015 (PRIMARY, A-weak) | defect comments 14% of 570; "Only about 15% of comments provided by reviewers indicate a possible defect"; usefulness falls with review size; median sign-off about 24 hours |
| perspective-based reading for teams (O3 variant) | UMD report T136, PBR replications (PRIMARY, unreviewed) | the original team gain did not replicate (p = 0.33 and 0.14) |
| verifier agents skim (O1, O3) | Cemri et al., arXiv 2503.13657 (PRIMARY, E) | 1,642 traces: "many existing verifiers perform only superficial checks, despite being prompted to perform thorough verification" |
| coverage, statement vs branch (O2, A6) | Inozemtseva & Holmes, ICSE 2014 (PRIMARY, A) | with suite size controlled, "low to moderate correlation" between coverage and effectiveness; statement, decision and MC/DC correlate at tau 0.91-0.92; coverage "should not be used as a quality target" |
| changed-line coverage in practice (A6) | Ivankovic et al., FSE 2019 (PRIMARY, A) | Google shows delta coverage of "only the lines that were modified or added" in review and enforces no threshold |
| mutants vs real faults (A2) | Just et al., FSE 2014 (PRIMARY, A) | "73% of real faults are coupled to the mutants"; mutation score predicts real-fault detection better than coverage |
| mutation on changed lines at scale (A2) | Petrovic et al., ICSE 2021 (PRIMARY, A) | 14.7M mutants over 662,584 changes, mutants only on changed covered lines; fault-coupled mutants in the bug-introducing change for 1,043 of 1,502 high-priority bugs (70%). Our stores grade this source both E (R-CL616-4:127) and A (R-CL616-6:390); this note uses A on the full text |
| tests by an author blind to the code (A1) | AgentCoder, arXiv 2312.13010 (PRIMARY, E) | the test designer works "without seeing the whole code snippet"; test accuracy 51.8 to 89.9 (MBPP) and pass@1 79.4 to 89.9 against one agent |
| separate certification team (A1, O4) | Linger 1993, Cleanroom (PRIMARY, B: the method's promoter, IBM/SEI) | certification by a separate team with "no private debugging permitted"; 3.3 errors/KLOC against a stated 30-50; no control group |
| executable feedback in agent teams | MetaGPT, ICLR 2024 (PRIMARY, A); ChatDev (PRIMARY, A) | executable feedback +4.2/+5.4 pass@1; adding testing raised executability 0.81 to 0.88 |
| seeded bugs measure critics (A5) | CriticGPT, arXiv 2407.00215 (PRIMARY, B: OpenAI sells models) | LLM critics "catch substantially more inserted bugs than human contractors"; nitpick rate "still quite high" |
| a deployment needs a second check (O4) | SEC Knight order, Rel. 34-70694 (PRIMARY, A: binding order) | "a written procedure requiring a simple double-check of the deployment ... could have ... averted the events" (p12) |

**What the research adds to step 1's breaks.** (i) Every same-model reading (O1-O4, A5's verifier) shares a measured
share of the author's blind spots; the literature puts the agreement on shared errors near 60% against 33% by chance.
(ii) What catches the author's misses without an independent mind is an EXECUTABLE oracle the author did not write:
blind tests (A1), mutation on the changed lines (A2), execution (A3's reach is one). (iii) The residue no same-model
check reaches is a shared misreading of the specification; a different model reduces it by about two-thirds in voting
(2606.20158) and a ruled or analytical oracle reaches it. (iv) O2 as written has no measured yield and rests on the
step LLMs do worst; its mechanical form is A6, information rather than a gate.

NOT USED (abstract or snippet only): Basili et al. 1996; Eick et al. 1992; Briand, El Emam et al. 2000 (snippet:
capture-recapture "underestimation may be substantial" with few inspectors); El Emam & Laitenberger 2001; Fagan 1976;
Porter, Votta & Basili; Gopinath et al. 2014; Eckhardt & Lee; NASA IV&V; ATDD; Mills error seeding.

## 3. Step 3 — refine, and the recommendation

Refined designs are COMPOSITIONS of the options step 1 broke; none adds an unbroken component, so each inherits its
parts' breaks. Hussain's ideas are kept and doubled down on: each is given the executable or structural support step 2
says it lacks.

| Design | Parts | Inherits |
|---|---|---|
| **H1 Hussain's pipeline** | per build: O1 breadth then depth by a session other than the builder (O3), reading in execution order (O2) | O1 b-d, O2 a-c, O3 a-d |
| **H2 Hussain's pipeline, doubled down** | H1, with the reading ORDERED by the changed-line trace (A6: un-run changed lines first), depth weighted by risk (A7), and the verifier's recall calibrated by faults planted in its scope (A5): a "clean" verdict counts only when the verifier found its plants | H1's, plus A5 a-b, A6 a-b, A7 a |
| **H3 executable ratchet** | before the build, blind spec-tests by a session that will not build it (A1); at close, the reach gate (A3) and mutation on the changed lines (A2, reported first, gated later) | A1 a-c, A2 a-c, A3 a-b |
| **H4 two-way ratchet (recommended)** | H3 + H2, with a periodic wave (O4) sized by capture-recapture between two verifiers | all of the above |
| **H5 H4 with a different-model verifier** | H4, the H2 verifier from another model family (A4) | A4 a-b: **Hussain's grant (HALT class 6)** |

**THE RECOMMENDATION, H4, and why (from steps 1 and 2).**
1. *The builder never grades its own work, twice over.* Before the build, a session that will not build the row writes
   tests from the row's named gap without seeing the code (A1; AgentCoder 51.8 to 89.9). After the build, a different
   session verifies (O3). These are the two directions of the ratchet Hussain asked for.
2. *Executable checks carry the weight; readings carry the scope.* Step 2: a reading without an oracle can lower
   accuracy (Huang), and same-model readers share about 60% of errors. So the hard gates are executable (A1's tests, A3
   reach). Mutation on the changed lines (A2) starts as information, because 66% of today's plants survive and a hard
   gate would refuse most closes; it becomes a gate when the survival rate on new code falls (that threshold is a
   governance figure, raised for Hussain, not chosen here).
3. *Hussain's breadth-then-depth and line-by-line ideas are kept as the verifier's method*, made mechanical: breadth
   over the cluster's scope first, then depth in execution order, starting from the changed lines no test ran (A6) and
   weighted to money-path and gate code (A7). The verifier's recall is measured on planted faults (A5) so a verifier
   that skims is caught (Cemri: verifiers "perform only superficial checks").
4. *The team works as a team without double hands.* The verifier and spec-test roles are short jobs (step 1: about 25
   active minutes against a 70-minute build) taken from a pool by any builder between hands, so one cluster no longer
   holds a session's whole context window; the board's one-hand rule (CL-692) must allow a short verification job
   beside a hand, which is a change to that rule and is raised, not assumed.
5. *The residue: a shared misreading of the gap.* No same-model design reaches it (2606.20158). H5 (a different model
   family as verifier) reduces it and is Hussain's grant under 775; a ruled oracle reaches it per row.
6. *Precondition.* The close route delivered 2 verdicts in 52 since 2026-11-25. H4 must not wait on it: the spec-tests
   and the verification run at SUBMIT and record their own verdicts; the close reads them. Fixing the close route is
   its own work (CL-1223, CL-1329) and is named, not built here.
7. *The backstop.* A wave (O4) still runs, sized by capture-recapture between two verifiers (step 1: one reviewer finds
   about a fifth; N ~ 106-132 against 52 reported), so the size of what remains is estimated, not assumed.

**What the simulation must show for H4 to stand** (pre-registered in step 4): fewer escaped faults per build than every
single option and than H1, at a verifier cost per build at or below one build's median, and with H2's planted-fault
calibration catching a skimming verifier. If H4 does not beat H2 or H3 alone, the extra layer is not worth its cost,
and the simulation says so.

## 4. Step 4 — pre-registration (committed before the gate script is written or run)

**Question.** Of the designs in steps 1 and 3, which lets the fewest faults escape after a build, at what verifier cost,
and does the recommendation H4 beat every single option and Hussain's pipeline H1?

**Model (one build at a time; the builder's own checks have already run).** Each build leaves `n ~ Poisson(LAMBDA)`
residual faults. Each fault has a kind: WIRING (built, not reached), SPEC (a misreading of the row's gap) or SLIP (any
other logic, data or units fault). Each design is a set of layers; a layer catches a fault of a kind with that layer's
probability, independently across faults; a SPEC fault is invisible to every same-model layer with probability RHO
(shared blindness) before that probability applies. A fault no build-time layer catches escapes until the next wave
(O4, when the design has one) or for good. A verifier skims with probability SKIM; under a planted-fault calibration
(A5) a skim is caught and the verification re-run once.

**Deciding inputs** (each with its basis, R1):
- LAMBDA in {1, 2, 4} residual faults per build: chosen a priori; only relative results are read
- SHARE_WIRING = 0.06: derived from data, 11 of 177 audit rows are K03 (D1 section G)
- SHARE_SPEC in {0.15, 0.30, 0.45}: chosen a priori; spec misreading is the residue 2606.20158 names, unmeasured here
- RHO in {0.5, 0.8}: chosen a priori around Kim et al.'s 60% agreement on shared errors
- P_READ = 0.22 per same-model reading pass: derived from data, the capture-recapture detection 0.17 and 0.27 (D1 section B)
- P_DEPTH = 0.35 for a depth pass after breadth: derived from data, depth found new faults in 12 of 21 breadth-clear contracts (D1 section C), discounted for direction
- P_O2 = P_DEPTH: chosen a priori, no measured yield exists for line-by-line reading
- TRACE in {1.0, 1.3}, a multiplier on reading detection of SLIP faults when the reading is ordered by the changed-line trace (A6): chosen a priori; Inozemtseva finds coverage a weak predictor
- P_A1 in {0.4, 0.6} for blind spec-tests on SLIP and WIRING faults: chosen a priori below AgentCoder's 0.9 test accuracy
- P_MUT = 0.73 x 0.7 as a gate and 0.73 x 0.3 as information, on SLIP faults: Just et al. 73% coupling; 0.3 action rate chosen a priori from the 70% of survivors developers did not act on
- P_REACH = 0.95 on WIRING faults: chosen a priori; HC.reach exists and reads reach mechanically
- RHO_A4 = RHO / 3 for a different-model verifier: derived from 2606.20158's 3-version voting cutting failures by two-thirds
- SKIM in {0, 0.2}: chosen a priori around Cemri et al.'s 8.2% + 9.1% verification failures
- WAVE_EVERY = 20 builds, wave detection 1 - (1 - P_READ)^3 (three reading roles): chosen a priori from the 12-09/10 wave shape
- COST in active session minutes: breadth 25, depth 29, a reading pass 23.5, line-by-line 58 (depth x 2 by output tokens per row, D1 section F), blind spec-tests 25, calibration plants 10, mutation and reach 0 (machine), a wave 5,400 minutes amortised over WAVE_EVERY builds: derived from data (D1 section F) except blind spec-tests and plants, chosen a priori
- BUILDS = 2,000 per world; worlds = the full grid of LAMBDA, SHARE_SPEC, RHO, TRACE, P_A1, SKIM (144 worlds)
- SEEDS: fixed 20261210 and 7; fresh, the run day's ordinal

**Designs simulated:** O1, O2, O3, O4, A1, A2 (information), A3, H1, H2, H3, H4, H5.

**Metrics:** escaped faults per 100 builds (never caught, or caught only by a wave); mean builds a fault lives before
it is caught; verifier minutes per build.

**Decision rule, fixed now.** H4 STANDS if, in at least 90% of worlds: (i) its escapes are below each of O1, O2, O3, O4,
A1, A2, A3 and H1 by a material margin; and (ii) its verifier minutes per build are at or below 70, the median build
(D1 section F). H2's calibration is shown to WORK if, in the SKIM = 0.2 worlds, H2's escapes are below H1's by the
material margin in at least 90% of them. H5's gain over H4 is reported, not decided (it is Hussain's grant).
**Materiality:** a difference counts only if it is at least 10% relative AND at least 0.5 escaped faults per 100 builds;
chosen a priori, below this a design change is not worth its operational cost. Every outcome is recorded whichever
way it goes; a failed rule means the recommendation is withdrawn or narrowed in the results section, never re-scored.

**Plants (the gate's own RED and GREEN):** RED, a placebo layer with detection 0 added to H1 must NOT reduce escapes
beyond the materiality margin, and a same-model reading with RHO = 1 must catch NO SPEC fault; GREEN twins, H1 itself
and a reading with RHO = 0, through the same simulation path.

## 5. Results (scored run, gate fa93046c, `--run-on 2026-12-10`, BUILDS 2,000, seeds 7, 20261210 and fresh 739960)

**Simulation leg:** scripts/mc_verify_design.py

Run from the landed bytes (the working-tree blob equals `fa93046c:scripts/mc_verify_design.py`). Output kept at the
session scratchpad, `verif_sim/scored_run_2026-12-10.txt`. Verdict line, verbatim: "GREEN: plants behave; H4 DOES NOT
STAND under the pre-registered rule; H2 calibration DOES NOT WORK".

**Plants (gate validity):** on every seed, placebo_red 0, blind_red 0, blind_twin_catches 144 of 144. The gate is valid.

**Medians over the 144 worlds (seed 7; seeds 20261210 and 739960 agree in every ordering):**

| Design | escapes / 100 builds | never caught / 100 | builds a caught fault lived | verifier minutes / build |
|---|---|---|---|---|
| O1 | 127.0 | 127.0 | 0.00 | 54.0 |
| O2 | 150.4 | 150.4 | 0.00 | 58.0 |
| O3 | 168.6 | 168.6 | 0.00 | 23.5 |
| O4 | 199.8 | 113.5 | 10.48 | 270.0 |
| A1 | 132.4 | 132.4 | 0.00 | 25.0 |
| A2 | 171.4 | 171.4 | 0.00 | 0.0 |
| A3 | 188.8 | 188.8 | 0.00 | 0.0 |
| H1 | 126.2 | 126.2 | 0.00 | 83.0 |
| H2 | 116.9 | 116.9 | 0.00 | 110.7 |
| H3 | 112.6 | 112.6 | 0.00 | 25.0 |
| H4 | 73.7 | 48.8 | 1.52 | 405.5 |
| H5 | 60.6 | 41.3 | 1.26 | 405.9 |

**The pre-registered rule, scored as written:**
- (i) H4's escapes below each of O1-O4, A1-A3 and H1 by the material margin: **144 of 144 worlds on every seed** (each
  single comparison also 144 of 144). MET.
- (ii) H4's verifier minutes per build at or below 70: **0 of 144 worlds on every seed** (405.5 minutes, of which 270 is
  the amortised wave). NOT MET.
- **H4 DOES NOT STAND.** The recommendation of step 3 is WITHDRAWN as stated: it catches materially more than every
  alternative, and costs about six times the median build in verifier time.
- H2's planted-fault calibration beat H1 by the material margin in **43, 46 and 46 of 72** skim worlds (60-64%), below
  the 90% rule. **The calibration DOES NOT WORK** to the pre-registered standard.
- H5 over H4 (reported, not decided): median gain 11.2, 12.3 and 10.1 escapes per 100 builds by seed.

**What the run shows that the rule did not decide (exploratory; each needs its own pre-registration before it is
recommended).**
- H3, the executable ratchet alone (blind spec-tests + reach + mutation reported), escapes 112.6 per 100 builds at 25
  verifier minutes: fewer escapes than H1 (126.2 at 83 minutes) and H2 (116.9 at 110.7 minutes) at under a third of
  their cost. Hussain's reading-based pipeline is dominated on both axes by the executable layers in this model.
- Most of H4's cost is the wave (270 of 405.5 minutes); its build-time layers cost about 135 minutes. The registered
  metric counts a wave catch as an escape, so the wave buys latency (a caught fault lives 1.5 builds, not forever),
  not fewer escapes.
- The different-model verifier (H5) is the largest single gain left (about 11 escapes per 100), which the model
  attributes to the shared-misreading residue no same-model layer reaches.

**Limits of this run.** The spec-test and plant costs, LAMBDA, SHARE_SPEC, RHO, TRACE, P_A1, the mutation action rate,
P_REACH and SKIM are a priori (section 4); P_READ and P_DEPTH are derived from one audit wave whose reviewers were not
independent of each other (the capture-recapture estimate is a floor). The cost threshold of 70 minutes is the median
build; a design that costs more per build but runs only on a share of builds was not in the registered set.

**Graded sources the results stand on (R-24 (c)), restated from step 2's full-text reading, grade first; no new
source is read here:**

| Grade | Source | What it carries into the results |
|---|---|---|
| A | Knight & Leveson 1986, IEEE TSE 12(1) | same-specification versions fail together far above independence: the shared-blindness term RHO |
| A | Huang et al., ICLR 2024 | self-correction without an oracle does not improve, and can lower, accuracy: readings rank below executable layers |
| A | Just et al., FSE 2014 | 73% of real faults coupled to mutants: P_MUT |
| A | Inozemtseva & Holmes, ICSE 2014 | coverage correlates only low to moderately with effectiveness: TRACE kept near 1 |
| A | Petrovic et al., ICSE 2021 | mutants on changed lines coupled to 70% of high-priority bugs: A2 on changed lines |
| A | Bacchelli & Bird, ICSE 2013 | about 15% of review comments indicate a possible defect: peer review (O3) finds few defects |

**Agreement:** the three legs agree on the direction and disagree on the recommendation's cost. Our stores (step 1)
showed same-model readings find about a fifth each and the close route cannot carry more load; the literature (step 2)
said executable oracles the author did not write beat readings; the simulation ranks the executable ratchet H3 above
the reading pipelines H1 and H2 at a third of their cost, and H4 first on escapes but unaffordable under the 70-minute
rule. The recommendation is therefore NARROWED: no design is recommended under this pre-registration; H3 (and a cheaper
H4 without the wave, or with reading on a share of builds) is the candidate for a next pre-registration.

## 6. Step 4 (replication) — pre-registration, curing G1 and F2 of 70bbe8bf

**Why a replication.** Read 2026-12-10 by `ask_readiness` on a dry commit of section 5 (throwaway clone, nothing
landed): the pre-registration 70bbe8bf (i) names no gate script (G1), and (ii) opens its input list with the words
"Deciding inputs", which the feasibility reader parses as two inputs, "(each with its basis" and "R1):" (F2). Both are
read AT that commit, so no edit cures them. Section 5's results stand as recorded; this section re-registers the SAME
question, model, inputs, decision rule, materiality and plants, unchanged, and fixes only what the reader needs. A
replication that disagrees with section 5 is recorded as disagreeing; neither run is re-scored.

**Gate under test:** `scripts/mc_verify_design.py` at blob c28fd61a (as committed in fa93046c, run by section 5),
unchanged.

**Gate of this test:** `scripts/mc_verify_design_rep.py`, committed alone after this section and before any scored
run. It imports the gate under test, runs it on this section's seeds, and writes the record
`artifacts/mc_verify_design/rep_<run-on>.json`, whose `feasibility` block is computed by
`prereg_feasibility.require_inputs` BEFORE any world is scored.

**Deciding inputs:** worlds

The rule decides on the share of WORLDS in which a comparison holds (section 4's 90%); the count is the world grid's
size, read from the grid with no outcome scored (144, floor 1, `times_entry`). Builds per world, seeds and every
parameter of section 4 are unchanged and are not deciding inputs.

**Seeds:** fixed 11 and 20261211; fresh, the run day's ordinal (S8). None was used by section 5 (7, 20261210, 739960).

**Decision rule, materiality, metrics, plants:** section 4's, verbatim by reference, unchanged. H4 STANDS, H2's
calibration WORKS, and H5's gain is reported, exactly as section 4 defines them.

## 7. Step 4 (replication) — results against pre-registration 615f153e

**Simulation leg:** scripts/mc_verify_design_rep.py

Scored run 2026-12-11 (`--run-on 2026-12-11`, BUILDS 2,000), gate of this test 30484411 (landed alone after the
pre-registration 615f153e), gate under test `scripts/mc_verify_design.py` at blob c28fd61a, imported unchanged.
Record: artifacts/mc_verify_design/rep_2026-12-11.json. Seeds 11, 20261211 and fresh 739961; none was used by
section 5. Verdict line, verbatim: "GREEN: plants behave; H4 DOES NOT STAND under the pre-registered rule; H2
calibration DOES NOT WORK".

**Feasibility, read before scoring:** worlds 144, floor 1, FEASIBLE (the record's `feasibility` block).

**Plants (gate validity):** on every seed, placebo_red 0, blind_red 0, blind_twin_catches 144 of 144. Valid.

**Medians over the 144 worlds (seed 11; seeds 20261211 and 739961 agree in every ordering):**

| Design | escapes / 100 builds | never caught / 100 | builds a caught fault lived | verifier minutes / build |
|---|---|---|---|---|
| O1 | 126.8 | 126.8 | 0.00 | 54.0 |
| O2 | 150.8 | 150.8 | 0.00 | 58.0 |
| O3 | 169.7 | 169.7 | 0.00 | 23.5 |
| O4 | 199.8 | 114.6 | 10.52 | 270.0 |
| A1 | 133.0 | 133.0 | 0.00 | 25.0 |
| A2 | 172.2 | 172.2 | 0.00 | 0.0 |
| A3 | 189.1 | 189.1 | 0.00 | 0.0 |
| H1 | 127.9 | 127.9 | 0.00 | 83.0 |
| H2 | 115.3 | 115.3 | 0.00 | 110.7 |
| H3 | 112.9 | 112.9 | 0.00 | 25.0 |
| H4 | 73.3 | 51.2 | 1.47 | 405.4 |
| H5 | 60.2 | 41.1 | 1.26 | 405.6 |

**Section 4's rule, scored as written on the replication seeds:**
- (i) H4's escapes below each of O1-O4, A1-A3 and H1 by the material margin: **144 of 144 worlds on every seed**. MET.
- (ii) H4's verifier minutes per build at or below 70: **0 of 144 worlds on every seed**. NOT MET.
- **H4 DOES NOT STAND**, as in section 5.
- H2's calibration beat H1 by the material margin in **42, 47 and 50 of 72** skim worlds, below the 90% rule (65 of 72).
  **The calibration DOES NOT WORK**, as in section 5.
- H5 over H4 (reported, not decided): median gain 11.7, 11.0 and 10.9 escapes per 100 builds by seed.

**Replication against section 5:** every registered outcome agrees (H4 does not stand; calibration does not work;
plants valid), and every median in the table is within 2.5 escapes per 100 builds of section 5's. Section 5's
conclusion stands unchanged: no design is recommended under this pre-registration; H3 (the executable ratchet) and a
cheaper H4 (no wave, or reading on a share of builds weighted by risk) are the candidates for a next
pre-registration, which is not made here.

## 8. Dated correction, 2026-12-11: three step-2 source rows read PARTIAL by the re-fetch

**What was checked and how.** `tools/refetch_check.py run` (record `research/R-VERIFY-DESIGN-2026-12-10.refetch.json`,
run 93c92e9f) read six external source rows: three VERIFIED (2503.13657, 2312.13010, 2407.00215) and three PARTIAL
(2606.20158, 2506.07962, 2311.08516). The three PARTIAL papers were then re-read in full HTML (2606.20158 whole;
2506.07962 sections 1-3.2; 2311.08516 sections 1-4.2 with Tables 4 and 6). Each row is struck and restated in place in
step 2 with verbatim quotes. The figures the rows carry (429 against 115.36, z = 29.20; 387.44 to 130.99; 60%; 52.87)
were all confirmed. The errors were in scope and attribution.

**What each correction reaches, read line by line through the note:**
- *2606.20158, "the shared root cause was a misreading of the specification".* The paper's dominant co-failure cluster
  is a shared algorithmic mistake (IV-D); specification ambiguity explains two of its LICs; its abstract and section VII
  still trace co-failures to specification weaknesses. Step 2's summary (iii), step 3 item 5 ("a shared misreading of
  the gap") and section 4's SHARE_SPEC basis ("spec misreading is the residue 2606.20158 names") rest on the struck
  reading and are narrowed by this note: the residue the paper shows is a SHARED BLIND SPOT, of which a misreading of
  the specification is one kind and a shared implementation mistake is another. Section 4's model applies RHO to the
  SPEC kind only, so it treats same-model readings as independent on SLIP faults, which this paper shows they are not.
  That error favours the same-model reading designs (O1-O3, H1, H2), not the executable ones. It does not reverse any
  ordering reported in sections 5 and 7. Its size is UNMEASURED. Section 4 is not edited: it is the pre-registration as
  committed.
- *2506.07962, "about 33% by chance".* The 60% against 1/3 is Helm's; on HuggingFace the mean is 0.423 against about
  0.12. The ratio to chance is larger, so the direction of step 2's summary (i) stands. Section 4's RHO in {0.5, 0.8}
  was chosen a priori "around Kim et al.'s 60%"; HuggingFace's 0.423 lies below that range. A lower RHO would help the
  same-model reading designs and shrink H5's gain over H4. Rule (ii), the cost rule H4 fails in every world, does not
  depend on RHO, so H4's verdict cannot change through it. H2's calibration verdict is driven by SKIM, not RHO; whether
  a lower RHO moves it is UNMEASURED.
- *2311.08516, "+18 to +44 points".* The figures are per-task gains on traces whose answer was wrong, with losses of up
  to 11.43 points on traces whose answer was right but carried a mistaken step. No input of section 4 uses this
  figure. O2's break (c) rests on the 52.87 location accuracy, which is confirmed, and stands.

**Net effect on the verdicts.** None. H4 DOES NOT STAND and H2's calibration DOES NOT WORK, in sections 5 and 7, by the
pre-registered rule. The corrections widen two stated limits: the model's same-model correlation applies to one fault
kind only, and its RHO range sits above one of the two datasets in its own source. A next pre-registration should
model shared blindness on SLIP faults and carry RHO down to about 0.4. Both points are recorded here and are not built
here.
