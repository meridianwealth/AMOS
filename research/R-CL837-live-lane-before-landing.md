# R-CL837 — no check before landing ran a live-lane test a change touches (F234 / CL-837)

Session A12, worktree wt-A12, 2026-11-20. Handed as F234-LIVE-LANE-UNCHECKED#1 by amos-assistant (batch B-8, Hussain: "b-8 is approved").

## Route (R4)

The claim (register row CL-837, vault `05-build/open-items.md`): *"No check before landing runs a LIVE-LANE test whose code a change touches: a builder's worktree defaults to the hermetic lane, so `tools/suite_time.py` `focused` and `select --run` there deselect every test in `tests/live_state_tests.json` by name, and a change that moves a live-lane pin lands it red"*.

The file and the quote, `conftest.py`: *"if _MAIN_TREE is not None and not os.environ.get(_lanes.ENV_LANE, "").strip(): os.environ[_lanes.ENV_LANE] = _lanes.HERMETIC"*, under the comment *"the suite defaults to its hermetic lane — the live lane runs only through the sealed suite's export"*.

1. **Our own cached data.** Answered here. A7's sealed live lane at ca956e2c read `assert 50 == 18` on `tests/test_cost_coverage.py::test_the_targeted_and_registered_universes_are_DISJOINT` (CL-823), and A4 read the same file in wt-A4 as *"15 collected, 12 passed, 3 deselected"*. Re-measured in wt-A12 today: `focused --paths tests/test_cost_coverage.py --run` on HEAD's code deselects the three.
2. **The failing thing's own docstring.** `suite_lanes.py`: *"`hermetic`: the declared live-state tests are DESELECTED BY NAME — never a silent skip"*. So the deselection is the design. What is missing is anything that then runs them for a builder.
3. **Provenance and its scope.** §28.F (addendum 932) rules a worktree carries no link onto the live stores, measured in R-GIT-4 E1. The scope of that ruling is the worktree's own folders. It does not say the live-state tests go unrun before landing.
4. **Who consumes the value.** The hand-off's SUITE line ("focused: N collected, M passed") and, after it, the close. Both read the count as covering the set.
5. **The store that records what happened.** The promotion's live lane: CL-819 and CL-823 were each first seen there or in a hand-run live lane, after landing.
6. **The ledger.** Addendum 1299 logs this row. `R-CL587-live-lane-tree.md` ends: *"a live-lane-only test never runs in a hermetic focused set. A change to CLAUDE.md or to the registry owes a sealed live-lane run on its commit."* That is a duty written down, with no tool behind it.
7. External research: below.

## Differential

| Candidate gap | Evidence that separates it | Verdict |
|---|---|---|
| G1 — the builder's selection never held the live-state test (a selector gap) | measured: both nodes that landed red ARE in the focused set of their commit's paths (`research/measure_cl837_live_lane_reach.py`) | rejected |
| G2 — the selection holds it, the lane drops it, and nothing runs what was dropped | the lane report of a focused run names the node under `deselected_names`; no tool reads it for a builder | **the gap** |
| G3 — the tests are wrongly declared live-state and should run hermetically | `tests/live_state_tests.json` entry: *"without live content it reads SKIPPED: no targeting table on this machine"*; measured, not assumed (CL-378) | rejected |
| G4 — the worktree should run lane `all` | it has no live stores (§28.F, E1), so the tests would skip or fail for want of content, which is the state CL-378 fixed | rejected |

What separates G1 from G2 is one measurement, and it was run before the build.

## Gap (R3)

**Missing:** a run, before landing, of the live-state tests in the builder's own selection, on the bytes that will land.

**Today, in its absence:** the focused run deselects them by name and prints a count that reads clean. The pin lands red. The first reader is the nightly promotion's live lane or a hand-run one. The red is then carried by whoever is next, and it hides whatever the same test checks after its first failing assert (CL-823's meeting set did not run while its count was red).

**What the mechanism does that the check does not require:**
- it labels a red as this change's or as carried, by reading it once more at the unchanged commit, so a peer's red is not read as the builder's;
- it names a skip with its reason and never counts it as a pass;
- it reads INCOMPLETE, never green, when the lane did not finish or a declared node did not run;
- it reads uncommitted bytes, so the reading is of what will land;
- it covers `select --run` as well as `focused --run`, and the listing without `--run` names the live-state nodes of the set;
- where the run's lane report cannot be read it runs every declared node of the set, so an unknown is not read as nothing dropped.

## Classification

Tooling and tests. No money, venue order, universe or compliance change; no §51 or §46.3 amendment; no append-only rewrite; no external send; no new number in a decision path. Inside the delegation interval.

One act touches a ruled text: `FIX_DRILL.md`'s focused-set rule (2026-11-13, "RECOMMENDATION TAKEN", and 2026-11-16, "okay approve as recommended"). The ruled SET is not changed, no test is added to it. What changes is that the part of the set the lane dropped is now run and reported under its own label. This is self-resolved as **PROVISIONAL R-CL837-1** and routed to amos-assistant with its break-test (addendum 718).

## Pre-mortem — "this failed in a month: why?"

- **Builders pass `--no-live` to save the minute.** Then the state is today's, except that the nodes are named in the output. Mitigation: the flag prints every node as NOT RUN, and the drill says to name them in the hand-off.
- **A live store moved between the two readings, so a red is labelled this change's when the store did it.** The label is a reading and clears nothing; the builder reads the message. Stated as a limit. The research found no measurement of this error rate (grade E below).
- **The live lane is flaky and builders learn to ignore it.** The contrary sources' main argument. Measured exposure: 33% of landings hold a live-state node. If it happens, the count of labelled-carried reds in hand-offs is the signal, and the answer is to fix the test, not to drop the leg.
- **A killed run leaves an export with junctions in the temp folder.** They are links. `remove_work` never deletes while one is left, and the sealed runner unlinks its own in a `finally`. A kill between the two leaves them, as it does for `tools/sealed_suite.py` today.
- **The manifest gains a node the selection does not hold.** Not this build's reach: the selection is the caller's, and the nightly's whole live lane stays the backstop.
- **Ten sessions export at once.** Each export is about 770 MB of archive read and a minute of disk. Not measured under contention.

## Research (graded)

Read by a research leg on 2026-11-20 through a fetch tool that returns extracts. Every row was opened as full-text HTML. A quote marked (trunc.) is verbatim but cut by the tool mid-sentence, and should be re-read whole before it is relied on for more than its plain sense.

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | Google practitioners; O'Reilly sells the book, Google's interest is reputation | Winters, Manshreck, Wright, *Software Engineering at Google* (2020), ch. 14 "Large Tests and the Developer Workflow", abseil.io/resources/swe-book/html/ch14.html | *"We also encourage running these tests presubmit, because that provides feedback directly to the author."* | Argued, not measured. A monorepo with thousands of engineers |
| B | same | same section | *"The drawback to not running these presubmit is that the taint makes it into the monorepo"* (trunc.) | Argued. No cost figure |
| B | same | ch. 23 "Presubmit optimization", abseil.io/resources/swe-book/html/ch23.html | *"a change that passes the presubmit has a very high likelihood (95%+) of passing the rest of the tests"* (trunc.) | Presubmit limited to the changed project. The chapter says "Empirically" and shows no data. Not about live tests |
| B | Facebook authors, ICSE-SEIP 2019, peer-reviewed, one company, no replication found; interest is reputation | Machalica et al., "Predictive Test Selection", ar5iv.labs.arxiv.org/html/1810.05286 | *"over 95% of individual test failures and over 99.9% of faulty changes are still reported back to developers."* | A learned selector with a full run after. Ours is one import step, so the figures do not carry. The shape does: a limited run before landing and a whole run after |
| C | a tool's own specification, no measurement | Chromium commit queue, "What exactly does the CQ run?", chromium.googlesource.com/chromium/src/+/main/docs/infra/cq.md | *"If the retry fails, then the fail is ignored, as it's assumed that the test is broken/flaky on tip of tree."* | The closest precedent to reading a red again without the patch. It also warns: *"Attempting to retry the failing test in isolation often produces different behavior."* No false-attribution rate is given |
| C | specification | pytest docs, "How to use skip and xfail" | *"Detailed information about skipped/xfailed tests is not shown by default to avoid cluttering the output."* | A tool default. Why a skip must be named by us |
| E | none: our own proposal | our own: read a red again at the unchanged commit, against a store that moves between the two readings | none found | No source measured it. Worth pre-registering if the labels are ever used to decide anything |

**The sources that argue the other way.**

| Grade | What the author sells, or their interest | Source | Argument, verbatim |
|---|---|---|---|
| B | same book, same interest | ch. 23 "Presubmit versus post-submit" | *"Our general rule of thumb is: only fast, reliable ones."* and *"On post-submit, you can accept longer times and some instability, as long as you have proper mechanisms to deal with it."* |
| B | same | ch. 23 "Hermetic Testing" | *"Because talking to a live backend is unreliable, we often use hermetic backends for larger-scoped tests."* Its remedy is to make the test hermetic, not to run a live one earlier |
| B | same | ch. 11 "Flaky Tests Are Expensive" | *"Our experience suggests that as you approach 1% flakiness, the tests begin to lose value."* and *"rerunning a test is only delaying the need to address the root cause of flakiness."* |
| C | consultancy author, anecdote | Fowler, "Eradicating Non-Determinism in Tests" (2011), martinfowler.com/articles/nonDeterminism.html | *"Place any non-deterministic test in a quarantined area."* with *"it's worthwhile to have a mechanism that ensures that tests don't stay in quarantine too long."* |

**NOT USED** (the leg could not read the full text): Memon et al. 2017, Luo et al. 2014, Parry et al. 2021, Micco 2016. Not attempted: Gligoric et al. 2015, Breck et al. 2017 (both already graded A in this estate's notes, `test_select.py` and `suite_lanes.py`, and not re-read here).

**No A-grade source decides this.** B shapes it in both directions. The contrary argument is about UNRELIABLE tests blocking many engineers, and it is taken in three ways: the leg blocks nothing (no tool refuses a landing on it); a red is labelled, so a carried one is not the builder's to chase; and the ch. 11 warning against re-running is respected, since the second reading is at a DIFFERENT commit to attribute, never the same commit again to clear.

## Reconciliation

- **Code (what runs):** a worktree is hermetic by default (`conftest.py`); `focused` and `select --run` run there; the sealed live lane exists and ran only whole, from a commit, at the promotion.
- **Vault and ledger (what was ruled):** §28.F, no link onto the live stores from a worktree; CL-706's rulings, a builder runs the focused set and the close stays the full gate; CL-378, the live-state tests are kept and run in their own lane, never deleted or rewritten onto fixtures.
- **Research (what is known):** feedback to the author before landing is worth having; only fast and reliable tests belong there; a limited run before and a whole run after is the common shape.

**Why they disagreed: an unbuilt intent meeting a later ruling.** CL-378 (2026-10-23) made the two lanes when every session ran in the live tree in lane `all`, where a focused run executed the live-state tests too. §28.F (2026-10-28) moved every session into a hermetic worktree. Nothing re-read the builder's run against that move. No document is stale. R-CL587 named the duty on 2026-11-17 and no tool carried it.

## Measured (own stores, this tree)

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at 92ffe36a.

- **Reach** (`research/measure_cl837_live_lane_reach.py`, today's index and manifest applied to past changes): the manifest declares 137 live-state nodes in 67 files. For d6118f40 the focused set is 59 files holding 33 live-state nodes, and for 243d1fb3 it is 92 files holding 9. **In both, the node that landed red is in the focused set.** Of the last 300 commits with a changed path, the focused set holds a live-state node in 99 (33%), median 1 node, most 82. The closure set does in 180 (60%), median 12, most 137.
- **Cost** (a prototype, then the built tool): a snapshot of the tree 9.5 s; one sealed live lane limited to one file 81 s in all, of which pytest 2.4 s and the rest the export. The built `focused --paths tests/test_cost_coverage.py --run` took 4 min 5 s in all, about a minute of it the loop-reach measurement the verb already made.
- **Replay** (`research/replay_cl837_live_lane.py`, expectation written in its docstring before the first run):

| Commit, read as its builder's tree | Selection | Result | The pin |
|---|---|---|---|
| d6118f40 against its parent | 59 files, 33 nodes | RED: 33 collected, 32 passed, 1 failed; 207 s with the second reading | failed, RED WITH THIS CHANGE (passed at the parent), *"assert 50 == 18"* |
| c4767934 | 1 file, 3 nodes | GREEN: 3 collected, 3 passed; 95 s | passed |

Both as expected. **Limit:** the stores are today's, not those of 2026-11-17. Only the named pin is the claim. 243d1fb3 was not replayed: its red (CL-819) needed five command tokens CLAUDE.md no longer carries in that form, and the reach measurement already shows the node was selected.

## Simulation

None owed, and none run. No figure, threshold or policy in a decision path moves. The proof is the replay above on the real commits and the real stores, with the plant and its twin. `POOL_ABOVE_FILES` = 8 and `POOL_WORKERS` = 8 are tooling constants chosen a priori (one process starts in about 2 s, so a pool pays only past a handful of files), and neither changes a verdict.

Scenarios the research covers, checked against the build: a red already at head (labelled carried); a flaky re-read (a label, never a clearance); a skipped test (named); a test not run (named, INCOMPLETE). One it covers that the build does not: a measured false-attribution rate. That is the E row.

## Break-test (seven items)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** no statistic is estimated. The replay's expectation was written before its first run. N is two commits, stated.
- **A settled ruling it re-opens:** CL-706's focused set. Not re-opened: the set is the same files. §28.F: kept, the worktree gains no link, and the run is the sealed export the clause itself names. CL-648's reading of a deselected test as not run: kept at the close, unchanged.
- **An existing module it duplicates:** none. It calls `gate_copy.snapshot` and `sealed_suite.run`, and adds one parameter to the latter (`select`). `tools/worktree.py gate` runs gates in an estate copy, not tests in the live lane.
- **What broke while building:** the selection is handed to pytest by file (`pytest_launch.selection_args`), since 137 node ids would not be a safe command line (F241 / CL-899). A selection is refused for two lanes at once, because the partition check reads two whole lanes.

## Left open, stated

- The close's check T still records these tests as not run. Nothing between a builder who skips the focused run and the nightly reads them. That is the close's design since CL-648, and `handoff_check.verify` is under another session's claim.
- No tool checks that a hand-off's SUITE line carries the live-lane count when its set holds a live-state node.

**Agreement:** the three legs agree on the gap (the selection holds the test, the lane drops it, nothing runs what was dropped) and on the remedy's shape (a limited run before landing, the whole lane after). They DISAGREE on one point: the research's contrary sources would keep live-dependent tests out of the pre-landing run for unreliability, while the ledger's CL-378 keeps them as checks worth running. The reconciliation is that the leg runs them and blocks nothing, labels each red, and leaves the reliability question to be read from the labels. No A-grade source settles it, and the false-attribution rate is unmeasured (E).
