# R-CL1348 — a red in a test added after the hand-out day reads UNKNOWN, never located (F233 / CL-1348)

Session A11, worktree wt-A11, 2026-12-21. Drill: FIX_DRILL.md. Hand F233-CLOSE-LOCALISATION-COST#4 (batch
B-2026-12-18, Hussain "approved"), rows CL-878 (FIXED 2026-11-19, A13, addendum 1353, its founding row) and
CL-1348 (OPEN, built here). Claim taken at 26d5ab34 (`red_cause.py`, `red_cause_probe.py`).
`scripts/fix_loop.py take CL-1348` REFUSED ("not a live row in the queue (state absent); only the checker opens
rows"): a door-logged row is taken by its hand, as A13 took CL-878.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/red_cause.py` `find_turn` at 26d5ab34:
`start = probe(0)` / `if start is None: return {"label": UNKNOWN, "why": "the probe at the window's start could not
run", ...}`. And `red_cause_probe.default_probe`: `return True if any(x == node or x == f for x in failed) else None`.
A node missing from the commit makes pytest fail without a FAILED line for it, so the probe returns None. The
vault row CL-1348 (`05-build/open-items.md`) says *"state 0 of the window is the hand-out day; a node that is
absent there makes the probe return None, which reads UNKNOWN before any bisection"*.

1. **Own cached data.** The live close record answers it (Measured, below). The claim holds.
2. **The failing thing's own docstring.** `red_cause.py`: UNKNOWN covers *"a probe could not run"*, and *"The
   window starts at the hand-out day; a red already there is older than this close and reads UNKNOWN"*. Neither
   case is an absent node. A node that does not exist is not red at state 0, and it did not fail to run either.
   The docstring is silent on absence. Silence is not an explanation (R4 (b)).
3. **Provenance and its scope.** CL-599's design (`research/R-CL599-close-results-reach.md`) scoped the window to
   tests that exist across it. A census test added mid-window is outside that scope. It is a scope gap, not a
   ruling.
4. **Consumer.** `close_queue` routes a cause by its label: PEER drafts a fault row for a named session (F140 /
   CL-599). UNKNOWN routes to nobody.
5. **Store.** As in step 1.
6. **Ledger.** No disposition for CL-1348 (logged 2026-12-10 by A10 as depth-audit role R01).

The step that answered is **1**: the measured record.

## Measured (own stores, read-only, re-runnable)

Measured on this tree on 2026-12-21 from the live `data/governance/close_queue.jsonl` (2,277 rows) and
`git log --diff-filter=A`:

- Of 247 finished runs that carry causes, 157 are NOT_CLOSED. Their test causes are 353 UNKNOWN, 225 ENV, 60
  PEER and 3 OWN.
- **19 causes in 17 runs** read *"the probe at the window's start could not run"*. Each one's probes are exactly
  `['<n>:red', '<n>:unlinked red', '0:no run']`: red at the head on both layouts, then no run at state 0. One is
  since 2026-12-10 (F199-499, 2026-12-21). A10's census counted 18 in 16 on 2026-12-10, so this run has one more.
- They cover 8 nodes. Every one is a census test whose FILE was first committed after the earliest such run
  opened its window: test_f199_stepping_view.py (5842831b, 11-18), test_cl699_hermetic_aux.py (b23b1235, 11-13),
  test_cl853_tool_console_utf8.py (1490f7b5, 11-18), test_f200_append_census.py (afb6ac14, 11-19),
  test_cl981_script_console_utf8.py (9c06f151, 11-29), test_r24_landing_check.py (34284754, 11-18),
  test_cl875_gics_vintage.py (1c9c9874, 12-03), test_cl1104_scheduled_store_writes.py (4d7bf9fb, 12-11).
- A10 confirmed one turn by execution in that row: test_cl853 passed at 2584d3e1 and failed at 6c153f5f (A10,
  F177). The record reads all three of those runs UNKNOWN.

Grade D (own measurement). n = 19 causes. The file add dates are exact. Each run's window-start state is not
recomputed here: the hand-out day is not on the run row. So "absent at state 0" is shown by the add dates against
the submit days, plus the probe pattern, and is not re-executed per run.

## Differential

1. **The probe cannot tell an ABSENT node from one that could not run** (the build's reading). Evidence: the probe
   pattern `0:no run` with red at the head on both layouts, and all 8 files added after the window opened.
2. **A worktree or vault failure at old commits** (HeadWorktree returns None, or the vault copy fails at an old
   vault sha). It would hit nodes regardless of their add date, and mid-window probes too. The record shows
   `no run` ONLY at state 0, and only for late-added files. Rejected.
3. **The window is too wide** (start at the hand-out day). That was CL-878's cost concern, not this. A narrower
   window still starts before a census test added later. Rejected as the cause. It is a cost issue, owned by CL-878.

## Gap (R3)

**Missing:** the close has no outcome for "the failing node does not exist at this state". **Today:** such a state
reads `no run`. At state 0 that stops the search with UNKNOWN, so a red a peer turned in a test added mid-window
reaches no session: no PEER draft, no named owner, and a resubmit after the peer fixes it.

**What the mechanism does that the check does not require:** it reads absence from the commit's own blob BEFORE
any worktree is built, which saves a worktree per absent state (about 35 s each, R-CL878). It also reads absence
at EVERY state, mid-bisection and in CL-609's refinement, not only at state 0. And it says on the cause when a node
*arrived* red, so a reader can see that the named commit added the test rather than changed what it checks.

## Classification

Governance tooling. No money, venue order, universe, compliance, append-only rewrite or external send. **No new
number:** ABSENT is an outcome, not a threshold. The labels keep their meaning (PEER = the commit that turned it
red, proved by a confirming pair). More reds reach a label, exactly as CL-878's hint did. R-F91-7 stands: a cause
excuses nothing. Not ruling-held, so it is built, not PROVISIONAL.

## Pre-mortem: "this failed in a month: why?"

1. **A present node was read as absent**, so the search moved past the true turn and named a later commit. Guarded
   by the conservative reader: absent only when the file is missing, or when a name the node id needs appears
   nowhere in the file's text. A def-only reader would miss assigned or inherited tests. The gate's plant PL is
   exactly that over-eager reader, and it must read RED.
2. **A git failure was read as absent.** Guarded: only git's own two messages for a missing path ("does not exist
   in", "exists on disk, but not in") mean absent. Any other failure returns None and the probe runs as before.
3. **"Arrived red" named the wrong owner.** That would happen if the new test was right and an OLDER commit broke
   what it checks (the counter-source, Maes-Bermejo et al.). The cause's evidence says *"it arrived red"*, so the
   reader can see it. The owner who landed a red test is still the one whose landing made the suite red, which is
   PEER's definition. Stated as a limit, with a grade-E follow-on below.
4. **A renamed test file** reads absent before the rename, so a red older than the rename is named on the rename.
   Stated as a limit in the docstring. Renames of census test files are rare in the record.
5. **The result's shape changed for every reader.** Guarded: "arrived" is added only when true, so a window with
   the node present throughout returns the byte-identical dict (twin test and gate H3).

## Research (graded)

| Grade | Source | What it says here |
|---|---|---|
| B | git-bisect documentation, git-scm.com/docs/git-bisect (the tool's maintainers documenting their own tool: they sell nothing, and their interest is the tool's use; practitioner text, not peer-reviewed) | exit 125 / `skip` is for "the current source code cannot be tested", and "if you skip a commit adjacent to the one you are looking for, Git will be unable to tell exactly which of those commits was the first bad one". Skip is the costly reading of absence. It is today's `no run`, and at the boundary it is exactly CL-1348's UNKNOWN |
| A- | Henderson, Dorward, Nickell, Johnston, Kondareddy, *Flake Aware Culprit Finding*, ICST 2023, doi:10.1109/ICST57152.2023.00041 | Google's culprit finder maps every execution to PASS or FAIL, two states, and starts the range at a known pass. Shaped: an absent node cannot fail, so it sits on the PASS side of the search. The flake guard (the confirming pair) is kept unchanged. The paper does not discuss absent tests (scope) |
| A- | Ziftci and Reardon, *Who broke the build?*, ICSE-SEIP 2017, doi:10.1109/ICSE-SEIP.2017.13 (abstract read only) | culprit finding at Google scale over thousands of candidates. Nothing on new tests was read. Listed for scope, and not leaned on |
| A- | Maes-Bermejo et al., *Hunting bugs*, Empirical Software Engineering 2024, doi:10.1007/s10664-024-10479-z (abstract and tool README; full text paywalled): **argues the other way** | it transplants a regression test into PAST snapshots to find the change that introduced the bug, rather than blaming the commit that added the test, and gives unbuildable snapshots their own outcome. Applied: the cause SAYS "arrived red" so the label is not read as "this commit broke the behaviour". Not built: the transplant (grade E below) |
| C | git mailing-list fragments, lore.kernel.org (search snippets, not opened) | "a commit without the feature ... you can simply use the 'good' state". Second-hand. Not leaned on |
| E | worth pre-registering | for "arrived red" causes, transplant the new test to the parent states and compare the turn it finds with the adding commit. Proposed as a follow-on, not built |

## Reconciliation

- **Code:** absent reads None, so UNKNOWN at state 0. No outcome for absence exists.
- **Vault/record:** CL-1348 measured the loss. CL-599 scoped the window to tests that exist. CL-611's re-run reads
  labels, so a located PEER now routes where UNKNOWN routed nowhere.
- **Research:** two-state culprit finding (Henderson) puts a state that cannot fail on the pass side. git's skip is
  the cost of the other reading. The transplant paper warns that the adding commit is not necessarily the behaviour
  change.
- **Why they disagree:** the code's None is an **unbuilt intent**. CL-599 never had a case for absence, so absence
  fell into "could not run". The transplant paper's warning is a scope difference: it finds the bug-introducing
  change for a test written AFTER a bug. A close routes a red to the session whose landing made the suite red. Both
  hold, so the cause names the adding commit and says it arrived red.

## Pre-registration (committed with `scripts/mc_cl1348_absent_node.py` before its fixed seeds run)

**Order, stated honestly:** the build code (`red_cause.py`, `red_cause_probe.py`) and the plants were written in
the working tree BEFORE this pre-registration. Neither is committed. The gate ran ONE exploratory seed (1, not a
pre-registered seed) to crash-check it. That run is counted below as trial 1. Its plant was then re-specified
(the gate docstring strikes the first plant and says why), and seed 1 re-run is trial 2. The fixed seeds 1348
and 20261221 and the fresh seed have NOT run. They run only after this note and the gate are committed alone.

The gate's docstring carries H1 to H4 verbatim. The build is adopted only if H1 to H3 pass on the shipped
`find_turn` with seeds 1348, 20261221 and a fresh day seed, and PL reads RED on H4.

**Simulation leg:** scripts/mc_cl1348_absent_node.py (R24 literal; arms OLD, NEW and plant PL on one world per draw; 2,000 worlds per cell over 12 cells).

## Break-test (seven items)

| Hazard | Reading |
|---|---|
| reused holdout | no fitted parameter. The worlds are generated, and the measurement is the record's own |
| hindsight labels | absence is read from each commit's own blob at probe time, never from a later state |
| small N per cell | 2,000 worlds per cell, 12 cells. H2 is judged on combined standard errors. The record's own n = 19 is stated as small and graded D |
| uncounted trials | two exploratory runs on seed 1 are counted above (one with a plant that could not fail). Every scored run is in the results |
| cost differences | an absent state costs one `git show` and no worktree, so it is cheaper than today's failed probe. The twin path is unchanged (H3) |
| a settled ruling it re-opens | none. R-F91-7 (a cause excuses nothing) and CL-611's eligibility rule are untouched, and PEER keeps its meaning. No time budget is added (CL-878's proposal stays Hussain's) |
| an existing module it duplicates | none. `tools/capability_inventory.py --check` was run on absent (230 modules, none a probe outcome), bisect (11), culprit (6) and node_absent (only this build). The one other caller of `find_turn`, `batch_close.bisect` (F257, gates), never returns ABSENT, so its path is the twin path (H3). The probe is `default_probe`, and the reader is git's own blob |

**Agreement:** see the section of that name, appended after the gate's scored runs.

## Results after the build (2026-12-21, appended; nothing above is changed)

**Trials, all counted.** Trial 1: seed 1, exploratory, first plant (absence read as RED). H1 to H3 passed and H4
failed in all 4 flake-0 cells, because that plant reproduces OLD's UNKNOWN and cannot name a wrong commit (struck in
the gate's docstring). Trial 2: seed 1, the re-specified plant, PASS. Both ran before the pre-registration commit
87b8201c. **Scored, after 87b8201c:** seeds 1348 and 20261221 (fixed), and the fresh seed. The pre-registered
fresh seed, "the run day as YYYYMMDD", is 20261221, which collides with a fixed seed. So the fresh seed was taken
from the pre-registration commit's own sha, 0x87b8201c = 2276991004, which could not be known when the gate was
written. All three read **PASS**, with no fails in any of the 12 cells.

- **H1:** at flake 0, NEW located the true turn in 2,000 of 2,000 worlds in every n (50, 200, 600, 972), and the
  "arrived" flag was exact in all of them. OLD located 0 of every cell, today's UNKNOWN.
- **H2:** at flake 0.10, NEW's wrong-turn rate ran 0.0205 to 0.0425, under its bounds of 0.0468 to 0.075 (the
  twin bisection's own rate + 2 combined standard errors + 0.005). At flake 0 and 0.02 it was 0 to 0.0025.
- **H3:** twin worlds (the node present throughout): NEW equals OLD, probes included, in 2,000 of 2,000 in every
  cell.
- **H4:** the plant PL (the over-eager absence reader) named a wrong commit in 1.0 of the k < n worlds at flake 0
  in every cell. RED as required.

**Plants on HEAD before the build** (26d5ab34, `tests/test_cl1348_absent_node_window.py`): 18 of 21 failed, and
the 3 twins (start probe cannot run, present throughout, red at the start) passed. After the build, 21 of 21 pass.
Focused set with the touched modules' tests (cl1348, cl1015, cl878, cl599): 72 collected, 72 passed.

**Agreement:** the three legs agree. The record (D, n = 19) shows absence read as "could not run". The code shows
no outcome for absence existed. Two-state culprit finding (Henderson, A-) puts a state that cannot fail on the pass
side, and git's own text (B) prices skip at exactly the ambiguity CL-1348 measured. **Where they disagree:** the
transplant paper (Maes-Bermejo et al., A-) would not stop at the adding commit for an "arrived red" node. The build
names the adding commit, because a close routes to the landing that made the suite red. It says "arrived red" on the
cause rather than presenting that commit as the behaviour change. The transplant comparison stays a grade-E
follow-on, proposed and not built. The simulation shows the gain only where absence is read conservatively. The
plant shows an over-eager reader would name a later commit every time, which is why `node_absent_in` reads a node
absent only when a name it needs appears nowhere in the file.

### Break test F233-CLOSE-LOCALISATION-COST#1
- attack the check's own claim :: `py -3.14 research/data/R-CL1348/breaktest.py` B2: every node id pytest collects at HEAD must read PRESENT. Run 1 (`research/data/R-CL1348/breaktest_2026-12-21_run1.txt`) found 9 of 19,656 read ABSENT: a `::` inside a parameter id was split as a path separator. CAUGHT, fixed, run 2 (`research/data/R-CL1348/breaktest_2026-12-21_run2.txt`) 0 of 19,657
- include files I did not write :: `research/data/R-CL1348/breaktest_2026-12-21_run2.txt` B1: the 8 real census nodes of the 19 causes read absent at the parent of the commit that added them and present at it (5842831b, b23b1235, 1490f7b5, afb6ac14, 9c06f151, 34284754, 1c9c9874, 4d7bf9fb)
- vary the world size :: `scripts/mc_cl1348_absent_node.py` (n = 50, 200, 600, 972) and `research/data/R-CL1348/breaktest.py` B3 (every add point and turn for n = 1, 2, 3)
- try the obvious fix and show it is wrong :: `research/data/R-CL1348/breaktest.py` B4: reading a start probe that cannot run as green names state 40 for a red older than 40; the shipped code keeps UNKNOWN there
- run it where I did not write the tests :: `tests/test_cl599_close_results.py`, `tests/test_cl878_close_localisation_cost.py`, `tests/test_cl1015_record_stale_hint.py` in the focused set (`py -3.14 tools/suite_time.py focused --paths adaptive_apex/governance/red_cause.py adaptive_apex/governance/red_cause_probe.py tests/test_cl1348_absent_node_window.py --run`, 172 of 172)
- reproduce on the unchanged code first :: `tests/test_cl1348_absent_node_window.py` on 26d5ab34, 18 of 21 RED; the B2 plant `test_plant_a_parametrised_id_holding_a_double_colon_is_not_absent` RED on 71f47511
- walk it on the AST, not on a string :: NOT PERFORMED. `node_absent_in` reads names as text on purpose, so that an assigned or inherited test is never absent. B2 checks it against pytest's own collection, which is the real authority on node ids, rather than an AST walk

**Correction after the break test (2026-12-21, appended).** B2 caught a defect in the build at 71f47511.
`node_absent_in` split the node id on `::` before cutting the `[...]` parameter, so
`tests/test_cl1204_credential_law.py`'s PowerShell-parametrised ids read ABSENT at HEAD. The search would then have
run past their true turn. The fix cuts the parameter id first. Plant
`test_plant_a_parametrised_id_holding_a_double_colon_is_not_absent` is RED on 71f47511 and GREEN after. The gate's
worlds never exercise id parsing, so its results stand.
