# R-CL648 — the close read a test its LANE deselected as a failure (F155, CL-648)

Session A10, worktree wt-A10, 2026-11-11. Handed by amos-assistant on Hussain's
word at A10's terminal ("Take cluster F155-CLOSE-SERIAL-LANE").

## Route (R4)

**The claim, with its file and quote.** Close F131-20261111T112249Z-38 read T
BAD in a run where every test passed:
`data/governance/close_runs/F131-20261111T112249Z-38-run1.txt` line 4, *"BAD T
383 file(s): 6181 passed, 2 skipped, 1 warning in 1239.12s (0:20:39); then
serially: 1 deselected in 0.21s"*.

1. **Our own cached data.** The 41 close-run records under
   `data/governance/close_runs/` (measured below) answered *when* it began.
2. **The failing thing's own docstring.** `handoff_check.run_pytest`: *"then
   any SERIAL_ONLY test it deselected, serially, on the same verdict"* — it
   assumes the tail node RUNS.
3. **Provenance and its scope.** `SERIAL_ONLY` (`handoff_check.py`, F139 /
   CL-554) is *"what `tools/release.py` SUITE_ARGV deselects"*; the manifest
   entry (`tests/live_state_tests.json`, CL-411) declares the same node
   live-state, *"without live content it reads FAILED: `build_l` returns
   None"*. Both are correct for what each was written for.
4. **Who consumes the value.** `verify`'s T check reads `run_pytest`'s `ok`;
   `rerun_at_head` reads its `failed`.
5. **The store of what happened.** The run record above: pytest exit 5 on the
   tail, so `ok2` False, so T BAD.

Clause (a) applies: a contradiction between two owners IS the finding. Neither
owner is wrong; the defect is the close reading the interaction (a node one
ruling runs only serially, which another ruling's lane deselects) as a failure.
Step 2 answered.

## Differential

- **G1 — the close cannot tell a lane-deselected node from a failed one.**
  Evidence for: pytest's exit 5 means only *"No tests were collected"*; the
  close keeps no record of which lane ran or what it dropped.
- **G2 — the manifest entry is wrong** (the node is not live-state). Evidence
  against: the entry is measured (two sealed hermetic samples FAILED with
  `build_l` None) and the cluster's intake declined this reading.
- **G3 — SERIAL_ONLY is wrong** (the node is parallel-safe). Evidence against:
  `tools/release.py` deselects it from the parallel run for the same reason;
  untouched here.

What separates them: removing the manifest entry (G2) would turn the close's
hermetic tail into a real FAILED (the measured `build_l` None), not a pass. G1
alone explains a BAD with zero failures. **G1 is the gap.**

## Gap (R3)

**Missing:** the close has no account of what its lane DID NOT RUN. Today a
run whose lane deselected every collected test exits 5 and reads exactly like
a broken run. Two forms were measured on HEAD 7680094e in wt-A10:
the serial tail, `(False, '7 passed in 7.36s; then serially: 1 deselected in 3.75s')`,
and a selection of the one all-live file, `(False, '3 deselected in 2.99s')`.
A third form follows from the same absence: `rerun_at_head` clears a red that
does not appear in `failed`, so a live-state red re-run in a hermetic worktree
alongside other reds is deselected and counted cleared.

**What the mechanism does that the check does not require:** it records
`not_run` (the lane's deselections, read from the conftest's own lane report)
on every result, so the re-run path never clears an unrun red; it names the
lane and the manifest when a run is empty; and it keeps R-F91-3's failure for
a selection in which nothing ran, now with its reason.

## Classification

No money, venue order, universe, compliance, §51/§46.3 amendment, append-only
rewrite, external send, or new number in a decision path. A governance tool's
reading of a test exit code. In delegation.

## Pre-mortem

*Assume this failed in a month — why?* (1) The conftest's lane report changed
shape and every lane-explained run silently fell back to BAD — guarded: the
plants run the REAL conftest, so a shape change fails them. (2) A run collected
nothing for another reason while the lane also dropped something, and was
excused — guarded: only `collected ⊆ deselected` explains, and an empty
collection never does (twin). (3) A red was cleared because its lane did not run
it — guarded: `not_run` reaches `rerun_at_head` (twin). (4) The tail is excused
while the parallel run itself was empty — not possible: the tail is excused,
the main run's own verdict is unchanged.

## Research, graded

| # | Source | Finding | Grade |
|---|---|---|---|
| 1 | pytest documentation, *Exit codes* (docs.pytest.org/en/stable/reference/exit-codes.html), read 2026-11-11 | code 5: *"No tests were collected"*; customising it is left to a plugin | A for what runs (the specification of the tool, confirmed by our own two reproductions) |
| 2 | Pants build system, `pytest` subsystem reference (pantsbuild.org/stable/reference/subsystems/pytest), `allow_empty_test_collection` | *"By default, Pants treats this as a test failure. Enable this option to instead treat it as "no tests found""* — the empty run is excused only by an explicit, deliberate opt-in | B — a practitioner tool; its maintainers sell a hosted build service (Toolchain Labs) |
| 3 | **Contrary:** the ordinary CI view (e.g. a practitioner Q&A, *"Should CI fail when pytest collects no tests?"*, yomotherboard.com) | treat exit 5 as a failure everywhere: a run that ran nothing proves nothing, and a wrapper that reads "no tests ran" as a pass hides broken selection | C — anecdote; it argues the other way and shaped the twin |
| 4 | Gruber et al., ICST 2021 (already cited in `suite_lanes.py`) | a "brittle" test fails in isolation from the state that sets it up — why the lane exists | A |
| 5 | ARCH-06 §28.F (v1.7, addendum 932) | *"The suite in a worktree runs its hermetic lane; the live lane runs only through the sealed suite's own export."* | ruling |

**Decided on A and the ruling; B shaped it; C was used only as the case to
refute.** The reconciled rule is Pants' shape narrowed further: an empty run is
excused only where the run's OWN lane report shows a deliberate deselection of
every collected test, and only where other tests already verified the
selection (the serial tail). A whole selection the lane empties still fails.

## Reconciliation

- **Code** (what runs): the close runs in a clean linked worktree (CL-599), so
  `conftest.py` defaults `AMOS_SUITE_LANE` to hermetic; the tail then collects
  nothing.
- **Vault / ledger** (what was ruled): §28.F rules hermetic-in-worktree;
  R-F91-3 rules an empty selection a failure.
- **Research**: exit 5 is a failure by default; excusing it needs a deliberate,
  explicit reason.

**Why they disagreed: an unbuilt intent meeting a later ruling.** `SERIAL_ONLY`
was written (CL-554, 2026-11-04) when closes ran in the live tree in lane all,
where the tail ran and passed (two records, 17–18 s). CL-599 and §28.F later
moved closes into a hermetic worktree; nothing re-read SERIAL_ONLY against it.
No source was stale; the interaction was never built.

## Measured on this tree

Derived from data, `data/governance/close_runs/*.txt`, 2026-11-11: 41 run
records, 18 with a BAD T. Exactly three ran the serial tail: two read *"then
serially: 1 passed in 17.00s / 18.02s"* (lane all, before CL-599) and one read
*"1 deselected"* (F131, after). Over the manifest's 146 entries in 68 files,
exactly one file is ENTIRELY live-state: `tests/test_l_metamorphic.py`, 3 of 3.
The node is reached by no automated gate at all: `tools/release.py` line 83
deselects it in both sealed lanes and nothing runs it after — logged as
CL-653 (F157-SERIAL-TEST-UNGATED), not built here.

## Simulation

No figure, threshold or policy NUMBER moves, so no `mc_` gate is owed (drill
step 13). The policy that moves — how exit 5 is read — is tested on the real
estate rather than a model of it: the two plants run the real conftest in the
hermetic lane and reproduce both measured forms; the twins hold the unchanged
cases (an empty run with no lane report stays BAD; a lane that dropped only some
tests explains nothing; a lane-unrun red is not cleared). Replay of the 41
records: under the new reading only F131's run1 T changes, BAD to ok; no other
record's T rests on an exit 5.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout / hindsight labels / small N / uncounted trials / cost
  differences:** not applicable — no estimate, label or cost is fitted.
- **A settled ruling it re-opens:** the first design excused EVERY lane-empty
  run, which would have passed a close in which no test ran — re-opening
  R-F91-3 ("a cluster no test reaches has nothing verified"). **Broken and
  fixed:** only the serial tail is excused (`empty_ok`); a lane-empty whole
  selection still fails, now naming R-F91-3 and the lane.
- **An existing module it duplicates:** the first instinct was to recompute the
  lane in the close from `suite_lanes.requested_lane` — a second copy of the
  conftest's worktree default. **Avoided:** the close reads the conftest's own
  lane report (`AMOS_SUITE_LANE_REPORT`, `suite_lanes.write_report`), the record
  the sealed suite already reads.
- **Also found by the break test:** with the tail excused, `rerun_at_head` would
  have counted a lane-deselected red as cleared (today it is kept only by the
  accident of exit 5). `not_run` closes it, and a twin pins it.

- **Found by RUNNING, not reading:** the plants passed alone and FAILED when
  the closure set ran them under `-n 8`. Each child pytest inherited the outer
  worker's `PYTEST_XDIST_WORKER=gwN`, and the conftest writes its lane report
  only for gw0, so the child wrote none and the lane went unexplained. The child
  environment (`_child_env`) now drops xdist's worker identity; a test pins it,
  and the plants pass under xdist. A close called from inside any xdist worker
  would otherwise have lost the reading silently.

## Suite (closure set, `test-select-4`, 55 files reached by the change)

Before, on the base bytes of `handoff_check.py` (a258f856): 836 collected, 834
passed, 2 failed — `test_f91_session_accountability` (a `git add` database
insert failure under load, not reproduced after) and
`test_health_nightly_smoke::test_the_real_nightly_runs_clean_in_an_estate_copy`
(a timeout, owned by open fault CL-597). After, with the new file: 843
collected, 843 passed.

## Agreement

**Agreement:** code, ruling and research agree that a lane-deselected test is
neither passed nor failed, and that a run proving nothing must not read as a
pass; they DISAGREED only on when the close runs which lane, and that
disagreement was a ruling (§28.F) the older SERIAL_ONLY never met. The
remaining disagreement is real and is logged, not built: the node that motivated
SERIAL_ONLY is now graded by no gate (CL-653).

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Gruber et al., ICST 2021 (already cited in `suite_lanes.py`) (line 92) |
