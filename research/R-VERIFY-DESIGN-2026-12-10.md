# R-VERIFY-DESIGN-2026-12-10 — verifying every build without the builder checking its own code

**Four-step: step 1 of 4**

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
