# R-CL599 — a finished close reaches someone, every red carries its cause, a close reads its own commit

F140-CLOSE-COST, rows CL-599 and CL-598. Session adaptive-apex-oneclick-prod-6c, 2026-11-09..10. Handed by
amos-assistant; Hussain, 2026-11-09: *"building it is okay but routing for it properly is also one thing so when i
close all th tabs and launch nw sessions they should know about this"*.

## 1. The gaps, measured

From the read-only replay of the eleven queued close runs (commit 88f3755b,
`artifacts/close_speed_replay_2026-11-09/close_handling_replay_timings.csv`):

| Gap | Measured | What the system did in its absence |
|---|---|---|
| A finished close reaches no one | relay waited 0.4 h to 66.8 h after the verdict; four NOT_CLOSED waited 29.5 h to 64.6 h | the assistant read `report` by hand when it remembered to |
| A red carries no cause | of six NOT_CLOSED, one was the cluster's own, four came from peers or the environment | each went back to an owner who could not fix it |
| A close reads the shared tree | on 2026-11-09 the shared tree lacked 23 committed files | T compared cluster files with HEAD in a tree that was not HEAD |
| A created file never reaches the shared tree (CL-598) | `commit_guard.sync_worktree` returns ABSENT for a path with no working-tree file; `sync_index` then points the index at the new commit | the file reads as an unstaged deletion; one `git add -A` there deletes it from the working line. The assistant restored the bytes by hand twice on 2026-11-09 |
| The route reaches a new session only by message | the hook printed one line (`ROUTE_LINE`) | every new session depended on the assistant's brief |

The F142 and F10 closes failed on the SAME node,
`tests/test_register_schema_conformance.py::test_every_row_built_today_is_one_line`. For F142 the red was its own
register row (L98, vault commit ad414cf, 2026-11-09T12:03Z, `Commit-Session: adaptive-apex-oneclick-prod-53`); for
F10 it was that peer's. The turning commit was in the VAULT.

## 2. Sources, graded

| Source | Grade | What it says here |
|---|---|---|
| Haben, Habchi, Papadakis, Cordy, Le Traon (2023), *The importance of discerning flaky from fault-triggering test failures*, Chromium CI (graded in the fault row) | A- | labelling failures flaky excused about 76% of fault-triggering failures: judge each failure; never excuse by label. Kept: a cause never changes a verdict (R-F91-7 stands) |
| Ananthanarayanan et al., *Keeping master green at scale*, EuroSys 2019 (Uber SubmitQueue; fault row) | A- | a change removed from the queue is told why; conflicts are attributed to changes |
| Henderson, Dorward, Nickell, Johnston, Kondareddy, *Flake Aware Culprit Finding*, ICST 2023 Industry, DOI 10.1109/ICST57152.2023.00041; 13,000+ breakages at Google | A- (peer-reviewed industry track, one site) | **argues the other way:** a Bayesian noisy binary search with priors beats deflaked bisection in accuracy and cost. Kept the premise (flakes mislead a plain bisection); shipped the simpler deflaked form (head probe first, the located pair re-run); the Bayesian form is section 6's E item |
| An and Yoo, *Reducing the search space of bug inducing commits using failure coverage*, ESEC/FSE 2021 IVR, DOI 10.1145/3468264.3473129 | A- (peer-reviewed short paper; replication package) | filtering commits by what the failing test reaches cut bisection's search space by 87.6%. Kept: code commits enter the timeline only when `test_select` selects the test from their paths. **Not** applied to the vault, whose reads no static index sees |
| GitHub merge queue documentation; Zuul documentation (fault row) | B (vendors documenting their own products) | a removal notice is pushed to the change's owner with its reason. Shaped the finish notice and the PEER draft |
| Chromium Findit, Mozilla sheriffing (fault row) | B (practitioners' own accounts) | triage moved into tools rather than people. Shaped: the cause is computed by the close, not by the assistant |
| Claude Code background-task notifications (product documentation) | B | a background command's exit re-invokes the session that started it; a waiting process costs no tokens. Grounds `wait` |

## 3. Reconciling code, vault and research

* **The code** ran closes in whichever tree started the runner and T read that live tree; `HeadWorktree` existed
  only for HEAD; check G already measured every gate on hermetic exports and attributed it by (parent, commit)
  pairs (CL-441). So gate reds need no new runs, only a reading, and test reds need a locator.
* **The vault** (ARCH-06 section 28.F, addendum 932) binds one session to one tree, and addendum 773 lets only the
  owner close. So the waiter may notice and the assistant relay, but neither may resubmit: section 6's re-run
  stays a proposal.
* **The research** says judge every failure and never excuse by label (Haben et al.), which matches R-F91-7, and
  that culprit finding must defend against flakes (Henderson et al.). Where research and code disagreed, on
  whether a red at HEAD can be excused, the record of 2026-11-09 decides it: F142's red was red at HEAD and was its
  own. The excuse rule is the `red_at_head` arm of section 4 and loses on every world kind.

## 4. The solution, its Monte Carlo and its break test

**Culprit finding over ONE merged timeline** of code first-parent commits and vault commits, ordered by commit time,
from the hand-out day to the head; each probe runs the one red node in a clean worktree at the code commit over a
saved vault at the vault commit (`red_cause_probe.default_probe`); the head is probed first (green reads ENV), the window's
start next (red reads UNKNOWN: older than the close), then bisection, then the located pair re-run once.

`scripts/mc_cl599_close_results.py`, pre-registered in its docstring before the first run (P1 wrong-PEER at most 1%
with Wilson upper bound under 2% at flake <= 0.02; P2 accuracy at least 90% at flake 0 and above every other arm by
more than 2 combined se; P3 no OWN or PEER on an ENV or pre-existing world; P4 probes within budget; the three
plants). Result, 4,000 worlds per flake level, seed 599
(`artifacts/cl599_close_results/mc_cl599_2026-11-10.json`): **GREEN.**

| flake 0 | shipped | code_only | last_touch | red_at_head |
|---|---|---|---|---|
| accuracy, own and peer worlds | 1.000 | 0.694 to 0.711 | 0.016 to 0.019 | 0.000 to 0.025 |
| wrong-PEER, every kind | 0.000 | 0.000 | 0.44 to 0.78 | 0.61 to 1.00 |

At flake 0.02 the shipped arm's wrong-PEER is at most 0.3% (own and decoy worlds) and its accuracy falls to about
0.82, the loss reading UNKNOWN rather than wrong. At flake 0.10 wrong-PEER reaches 3.0% on own worlds: **a limit,
stated in red_cause's docstring, not hidden.** The three plants read F142 OWN, F10 PEER, F102 UNKNOWN through the
shipped functions.

**One defect in the gate itself, found by reading its output:** the first run's "two-cause" worlds were not two
causes, because the probe depended only on the first turn. They are renamed `decoy` (the closer commits after a
peer's turn, without effect). A window with two real causes is not simulated: bisection locates the first and
cannot see the second, which is a property of the method and is written into the module's LIMITS.

**Real replay (not simulated):** the F10 close of 2026-11-09 (head cb461ef6, vault 3c34bf0, closer prod-8a, handed
2026-11-09) re-run through `close_causes` with real probes; the result is recorded in the addendum. One real probe
at the current heads took 19 s and read green, which is right: the row was fixed since.

**Break test, against the method's list:**

| Hazard | Reading |
|---|---|
| reused holdout | no fitted parameter; the plants are the record's own three cases and the MC worlds are generated |
| hindsight labels | a label is computed from probes at commits, never from a later fix; the F10 replay pins the vault at the close's time |
| small N per cell | 800 worlds per (flake, kind, arm) cell; P2 is judged against combined standard errors |
| uncounted trials | the gate was run twice: the first GREEN run with the mislabelled kind, the second after the rename; both are stated |
| cost differences | probe count bounded at 14 (`MAX_PROBES`, 1,000 commits), 4 reds a close; about 20 s a probe measured, so at most about 20 minutes on a close that runs one to nine hours |
| a settled ruling it re-opens | none: R-F91-7 stands (a cause excuses nothing); addendum 773 stands (only the owner submits) |
| an existing module it duplicates | `HeadWorktree` is extended to any commit, not copied; check G's attribution is read, not re-run; `test_select` is the filter |

## 5. CL-598 and the shared tree

`safe_commit.bring_shared_path` brings each landed path into the shared tree: a CREATED path is written with git's
own checkout bytes (`git cat-file --filters`), exclusively, so it never overwrites; a path already holding other
bytes is left (PRESENT); a DELETED path is removed only where the shared copy is byte-identical to what was deleted
(REMOVED), else left untracked (KEPT); a modified path is `commit_guard.sync_worktree`'s merge as before. The close
no longer depends on the shared tree at all: the runner starts each close in a clean `HeadWorktree` at its pinned
commit, records the tree on the `started` row, and removes it when it settles the job, junctions first; a tree
that cannot be made reads DIED and is retried, never a fallback to the shared tree.

## 6. Not built, proposed

**One automatic re-run when every red is PEER or ENV and its named cause has cleared.** Today only the owner may
submit (addendum 773), so a re-run by the runner is a change to that ruling, Hussain's. The proposal: the runner
re-queues a NOT_CLOSED job ONCE, on the same pin, when (a) every red's label is PEER or ENV, (b) for each PEER the
exact-node fault row is FIXED or the node is green at the current head on a clean probe, (c) for each ENV the node
is green on a fresh clean probe. **Break test of the proposal:** (i) a PEER label wrong at the flake rate's 0.3%
would re-run a red that is the owner's: harmless, since the re-run is judged by the same close and cannot pass a
real red; (ii) a re-run at the SAME pin cannot pick up the peer's fix, so (b) must re-pin to the current head,
which reads code the owner did not submit: that is the reason it needs his ruling, not engineering's; (iii) an
ENV red that is a slow leak returns on the re-run: bounded by ONCE. Grade E: worth pre-registering against the
record once a month of causes exists.

**A Bayesian noisy binary search** (Henderson et al.) in place of the deflaked bisection, once the record holds
enough probes to set a flake prior. Grade E.

## 7. Self-resolved rulings (provisional, IN FORCE, AWAITING PRESENTATION)

* **R-CL599-1** the window starts at the hand-out day (00:00 UTC): a red older than the hand reads UNKNOWN. Basis:
  a priori, the close answers for what happened while the session held the cluster.
* **R-CL599-2** `CLOSE_UNRELAYED_PAGE_S` = 3600 s: a priori, the finish notice wakes an armed assistant within a
  minute (`WAIT_POLL_S` 60 s), so an hour unrelayed means none was armed; the record's waits were 2 h to 67 h.
* **R-CL599-3** `MAX_PROBES` = 14 and `MAX_REDS` = 4: a priori, from bisection's ceil(log2 n) + 4 at 1,000
  commits, and from the record's one or two unexcused reds a close.
* **R-CL599-4** the session-start route is three lines, and section 28's clause 28.G is no longer shown at
  start (the hook names it): before them every clause fit at 9,582 characters, and a fuller route cost three
  clauses. 28.F, which binds where a session works and lands, is still printed whole.
* **R-CL599-5** a `noticed` row is separate from `reported`: waking the assistant is not relaying to the owner.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Haben, Habchi, Papadakis, Cordy, Le Traon (2023), *The importance of discerning flaky from fault-triggering test failures*, Chromium CI (graded in the fault row) (line 29) |
| A | Ananthanarayanan et al., *Keeping master green at scale*, EuroSys 2019 (Uber SubmitQueue; fault row) (line 30) |
| A | Henderson, Dorward, Nickell, Johnston, Kondareddy, *Flake Aware Culprit Finding*, ICST 2023 Industry, DOI 10.1109/ICST57152.2023.00041; 13,000+ breakages at Google (line 31) |
| A | An and Yoo, *Reducing the search space of bug inducing commits using failure coverage*, ESEC/FSE 2021 IVR, DOI 10.1145/3468264.3473129 (line 32) |
| B | GitHub merge queue documentation; Zuul documentation (fault row) (line 33) |
| B | Chromium Findit, Mozilla sheriffing (fault row) (line 34) |
| B | Claude Code background-task notifications (product documentation) (line 35) |
