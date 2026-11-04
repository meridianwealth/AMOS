# R-F118: why the release gate could not reach PASS on code alone, gate by gate

*2026-11-04, session adaptive-apex-oneclick-prod-f7, cluster F118-RELEASE-GATE-CLEARING, re-handed from prod-07 by Hussain at this
session's terminal. The ledger addendum is the record; this note is the reasoning. prod-07's `research/R-CL421-fold-close-gates.md`
carries the fold-close half and is not repeated here.*

## 1. The question, and the gap named before any build (R3)

Six promotion attempts, 2026-10-29 to 2026-11-03, read 62 to 68 failing gates each, and the record kept only their names. **What is missing:** a way to read
why a gate failed, and a promotion that runs its gates where they can give a verdict. **What the system does in its absence:** it reads a missing `.git`, a
live ledger's growth, a machine's load and a usage message as code verdicts, so nothing has ever been promoted and the live-ready line of section 28 is empty.

## 2. The measurement (station 1, derived from data)

The 2026-11-03 attempt's 65 failing gates, re-run in hermetic exports of HEAD with the commit's history carried. Export 1b1ddb4e for the first pass and 78e15506 for the second,
each gate's whole output kept (`C:/t/f118`, scratch, summarised here).

| What the gate read | Gates | Cause, read from its output | Route |
|---|---|---|---|
| GREEN once history is carried | 24 | the promotion's export had no `.git` | CL-425's promotion half |
| RED on a pinned-judged text now moved | mc_f46, mc_shadow, mc_f50, mc_cl313, mc_cl382, mc_f109 | an oracle fed a live input it was not written against | repairs, each predicted first |
| RED on a before-arm that became the build | mc_cl265, mc_cl240 | `git show HEAD:` after landing | CL-461 |
| crash on a new family, or on its own import | mc_bar_latency, mc_two_log | `KeyError: 'buy_and_hold'`; `ModuleNotFoundError` after a passing run | CL-468; fixed under the leftovers rule |
| a tool shape, no verdict at all | mc_cl172_frozen_stop, mc_cl199, mc_f100 | argparse usage exit 2; pytest walking the temp folder | CL-543; CL-508's bare mode stays F74's; repair |
| a simulator limit | mc_orchestration | a 500-round guard against 131 clusters | CL-549 |
| live state the copy lacks | mc_joint_signal_replay, its v2, mc_cost_corrections | two FX 15-minute files | CL-424's first filling (and CL-513's cause) |
| TIMEOUT at 900 s | mc_cl416, mc_f36, mc_f100, mc_f109, mc_f66b | measured past it | CL-423's rule |
| TIMEOUT at 900 s, under it when timed | mc_f50 (811 s, 875 s), mc_f98 (597 s) | load | keep the default, named |
| a broken HEAD, since fixed by a peer | mc_cl307's first crash, mc_cl313, mc_cl400, mc_orchestration, mc_cl452 | `Cluster(founded_on=...)`, CL-505 | none |
| spends money | mc_ask_dialogue | USD 5.12 on one bare run | CL-542 |
| a harness crash, cause not located | mc_cl368, mc_f66 | git `Permission denied` and exit 128 in their own temp repositories | CL-550, OPEN |
| a real question | mc_cl404 H1, mc_cl351 J5, mc_size_verdict, mc_spawn_provenance, mc_f86 x2, mc_loop_stage_noop | see section 6 | rulings and rows |

**The finding the rows did not have.** The funnel reader's 4 MB cap (`creation_funnel._tail_rows`) means an as-of read drifts, so ruling 1013's *"read as of the pin"* cannot return the matrix the ruling quotes,
and on the uncapped true series the shipped window is beaten. `artifacts/f118_shadow_repair_prediction_2026-11-04.md` carries the three readings; CL-547 logs the cap.

## 3. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz & Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015, section 5.3 (quoted in `research/R-CL460-gate-label-drift.md`) | regression testing *"rests on the implicit assumption that the previous version can serve as an oracle"* | **DECIDES.** An oracle belongs to the inputs it judged, so a gate's oracle is run on those inputs |
| A | Luo, Hariri, Eloussi & Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014, read from the authors' PDF: 201 fixing commits over 51 Apache projects; *"Relying on the system time introduces non-deterministic failures"*; 19 of the 201 are order dependence on shared state | a test that flips with no code change has a cause in time or shared state, and is fixed by removing that dependence | **DECIDES** that these REDs are a class with a fix, never noise to re-run |
| A | Gruber, Lukasczyk, Kroiß & Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021, abstract read: *"Another 28% were caused by test infrastructure problems, which represent a previously undocumented cause of flakiness"*; *"A 95% confidence that a passing test case is not flaky on average would require 170 reruns"* | replicates the method on Python, and adds the class found here: the harness itself | why CL-550 and the F100 repair are named as infrastructure, and why a single GREEN re-run is not treated as proof that a flake is gone |
| B | Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015 (quoted in R-CL460): a versioned copy of a live signal, with *"potential staleness"* | shapes the pin and names its cost. Grade B: practitioners at a firm selling ML infrastructure | every pin lists what moved since, and never scores it |
| B | Winters, Manshreck & Wright, *Software Engineering at Google*, ch. 14, read at abseil.io: *"If a large test is nonhermetic, it is almost impossible to guarantee determinism"*, and **the other way**: *"Moreover, mocks become stale"*, *"there is no signal that the test ... should be updated to keep up with the changes"*, and test data *"copied from production is much more faithful to reality"* | **THE SOURCE THAT ARGUES THE OTHER WAY.** Pinned inputs go stale silently, and live data is the more faithful. Grade B: a practitioner's book from a firm with its own tooling to sell | see below |

**Reconciling the other way.** Google's book is right that a frozen input gives no signal when reality moves, and that is exactly what a pin risks. It is also right that the live data is more faithful. Neither makes a live
input a good oracle input: the same chapter's probers survive only because their *"assertions hold even though the production data changes over time"*, and these gates' assertions do not (a fixed count of 6, a frozen label set). So the reconciled form keeps both: the
pinned text is scored, and the live input is read in the same run and LISTED (`live_unlabelled`, `live_not_own`, `skipped_not_timing`, the real funnel series). The staleness is visible on every run, which is the signal the book says a mock lacks. A label set or a re-fit is then a deliberate append.

## 4. Code, vault and research, reconciled

**The code** ran gates in an export with no history in one of its four callers, and dropped every gate's reason from the record. **The vault** read 26 of these as CL-425 and 11 as CL-424. **The research** says these are a class. They disagree on the counts, and the reason is found: the
vault's split was measured on 2026-10-27, and since then the same failures have changed cause. The manifest's first filling needed six entries for three gates this time, not the eleven gates the row expected, and several rows' causes were one layer deeper than their text (D1 on the live board; F46's 29 of 30 on a version with no stressor).
**The disagreement is the finding:** a cause written on a row decays like a pinned input, so the promotion record now keeps each gate's own run (CL-526).

## 5. The break test, and what would have refuted each repair

Each repair's prediction was committed before it landed, and git's order is the record: `artifacts/f118_f46_repair_prediction_2026-11-04.md`, `artifacts/f118_shadow_repair_prediction_2026-11-04.md`, `artifacts/f118_stale_gates_repair_prediction_2026-11-04.md`,
`artifacts/f118_cl313_repair_prediction_2026-11-04.md`, `artifacts/f118_cl382_orchestration_repair_prediction_2026-11-04.md`, `artifacts/f118_f100_f109_repair_prediction_2026-11-04.md`. Measured against each:

* **Predictions that held:** F46 GREEN, 15 plant runs, residue 30 of 30; CL-470 GREEN on 3 seeds; G6 and I6 GREEN; bar latency exit 0; F50 GREEN with six not askable; CL-478's census at 24 prefold findings; CL-382 4 of 4; I4 serial 131 of 131; F109 5 of 5.
* **A prediction that failed first:** D1. The patch tested the door's tail, cut at 400 characters, and missed the conflict line. It stayed RED, the prediction was wrong on that run, and the patch was corrected to read the code list from the whole output. Recorded because a repair that had simply passed would not have shown this.
* **The simulation behind the pin:** `scripts/mc_cl460_label_drift.py`, 100 worlds on three seeds evolving the fault log for 90 days (R-CL460 section 5): a live leg decays to n=4 and its power falls to 0.14-0.21, a drift rule keeps zero false RED and loses power, and a pinned set holds n=92 and power 1.00. These repairs apply that simulated result to the same shape; **no new simulation was written here**, and the limit is that those worlds model label drift only. The D3 result is carried by analogy to the other pins, and the per-gate plants on real code are what test each one.
* **Holdout reuse, hindsight, small N, uncounted trials:** no strategy is judged here. The hindsight risk is real for one choice: `FIT_AS_OF` was chosen as the last GREEN day, by ruling 1013, and section 2's B row says what that choice hides. F46's pin was chosen after seeing 29 of 30, and it is justified by the stressor's measured absence, never by the verdict. **Cost differences:** none on the money path; CL-542 stops a real one.
* **A settled ruling re-opened:** none. R-CL470-2 reads ruling 1013 where the store could no longer return its figure, and it goes to Hussain as a provisional. Budgets stand on addendum 984. **A module duplicated:** `git_env.archive_tree` is new because `R.export` needs a live root and a stamp, and the worktree tool writes the board.

## 6. What is left, and whose it is

* **CL-469** (J5): Hussain's, measured under addendum 1015, held by amos-assistant.
* **mc_cl404 H1:** addendum 927 keeps H1's wording *"until a section 46.3 repair rules otherwise"*, and the gate reads 0 dangling after the next sync. Raised for him with a recommendation.
* **The funnel finding:** raised for him; ruling 1013 returns it to him. CL-547 is the cap.
* **CL-508 to CL-513:** F74, this session's other hand, not built under a one-cluster brief. This build's reading of CL-508 (NEEDS_ARGS) stops the RED, and CL-513's cause is the manifest's two files.
* **CL-550:** the cause of the git failures is not located. **CL-551:** the no-op proof's arms are outside their world.
* **mc_size_verdict** is CL-467, F123, prod-e0's. **mc_f59** is ACCEPTED under R-CL203-2.
* **Whether a promotion now PASSES is not claimed.** The gates above read as they do in a hand-run export under load, and the next nightly attempt is the first real reading of this repair.

**Agreement:** the three legs agree on the mechanism and disagree on one point. The measurement shows the failures are a class with named causes, 24 of 59 clearing on one carry. The simulation (R-CL460's) shows a live oracle input decays and a pin holds. The graded sources say an oracle belongs to its inputs and that time and shared state are where such flips come from. The B source argues a pin goes stale silently; the reconciliation keeps the pin and lists the live input on every run.
