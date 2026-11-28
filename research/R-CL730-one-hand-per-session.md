# R-CL730: one hand per session, enforced where every hand is written

F191 / CL-730, session A3, worktree wt-A3, 2026-11-16. Dispatched from batch B-3b (Hussain, 2026-11-16: "yes").
The rule built is Hussain's, not this note's: one cluster per context (CL-692 / R-CL667-1, ledger 1e4cc20b).

## Route (R4)

The defect claim, with its file and its quote:
`adaptive_apex/governance/assignments.py` `hand` (HEAD 977f2f47) refuses only *"while another session holds it
OPEN, and ... to a session on rung 2 of the sanction ladder"*. Nothing reads what else the receiving session holds.

1. Our cached data: the live board (`data/governance/assignments/assignments.jsonl`) and close queue. They show
   A10 holding 5 busy hands right now, and nine retired prod-* names holding 2 to 6 each (measured below).
2. The failing thing's own docstring says what it checks, and the one-hand rule is not among those checks.
3. Provenance and its scope: `dispatcher.freedom` carries the rule (*"A session is FREE when every OPEN hand it
   holds has its close submitted and not yet come back red"*). Its scope is the dispatcher's own act.
4. Consumers: four writers call `assignments.hand`. They are `dispatcher.dispatch`, `tools/assignments.py hand`,
   `tools/log_fault.py` (the door's `assign_to`) and `ruling_record.assign`. Only the first reads freedom.
5. The store that records what happened: the replay below (224 of 304 non-dispatcher hands went to a busy session).
6. Ledger: the rule is ruled (CL-692). The 2026-11-16 release of 14 extra hands into B-3 is recorded in the
   register row's evidence.

**Answered at step 4.** The rule's one owner sits behind one of the four routes to the writer.

## Differential

- **G1, the writer is unguarded** (chosen). The ruling is enforced only by the dispatcher, the other three routes
  hand around it, and nothing names the result. The replay shows the direct routes made 224 of the 225 busy hands
  that today's rule reads.
- **G2, the freedom reading is wrong**, so the dispatcher itself hands to busy sessions. Evidence against it:
  with the queue folded to each hand's moment, 2 of 37 dispatcher hands read busy. One was made at 12:22 on
  2026-11-12 by pre-CL-668 code (the fix landed at 12:52, 555209a5). The other carries a date only, so the
  day-end cutoff reads a later red close. Neither is a fault in the current reading.
- **G3, a red close re-busies a freed session.** The hand comes at submit (CL-667) and the verdict comes later.
  That is the ruled design, not a gap. The simulation shows it is the whole residual (below).

## Gap (R3)

**Missing:** a one-hand check in the one writer of hands, and a nightly line for a session holding more than one.
**Today, in their absence:** the CLI, the door and the ruling route write a second hand silently. The dispatcher
then reads the session as busy and the cluster as owned, and nobody builds it.
**What the mechanism does that the check does not require:** it reads the same per-hand reading as the
dispatcher (`hand_busy`, CL-668's placement of closes), so the two cannot disagree. It fails closed on an
unreadable queue. It refuses before the dispatcher adds a worktree, so no bound tree is left without a hand.
The door's `--draft` names a busy owner (`OWNER_BUSY`) before anything is written. The nightly names hands
written before the check, or around it through a red close.

## Classification

This builds a ruled rule; it is not a new one. It moves no money, places no venue order, and touches neither the
universe nor compliance. It is not a §51 or §46.3 amendment, not an append-only rewrite and not an external send.
There is no NEW NUMBER: the only threshold is "more than one", which is the ruling's own words. Delegated.

## Pre-mortem

Assume this failed within a month. The likely causes:
1. A legitimate hand is refused. Example: a session's previous close is QUEUED but the queue row is unreadable,
   which fails closed. Mitigation: the refusal says why and names `release`, and W2 = 0 false refusals.
2. A test harness or tool calls `hand` with a board root and no queue, and reads every prior hand as busy. Seen:
   the CL-667 harness. It is fixed by passing the reading's queue (`Reading.jobs`), never by a fail-open read.
3. The nightly floods. Today it would name 10 sessions, 9 of them retired prod-* names already read as
   STOPPED_HOLDER. That is true, not noise, and the coordinator's release clears it.
4. A red close re-busies a session, which the writer cannot prevent (the hand came first). The nightly names it.

## Research, graded

| Source | Grade | Finding used |
|---|---|---|
| Little, J.D.C. (1961), "A proof for the queuing formula L = λW", *Operations Research* 9(3) | A | At fixed throughput, more work held per worker means a proportionally longer time per item. An extra hand only lengthens every cluster's wait. |
| Rubinstein, Meyer & Evans (2001), "Executive control of cognitive processes in task switching", *JEP: Human Perception and Performance* 27(4); Monsell (2003), "Task switching", *Trends in Cognitive Sciences* 7(3) | A | Switching between tasks has a measurable cost, replicated across paradigms. Held hands invite interleaving. |
| Reinertsen (2009), *The Principles of Product Development Flow* | B, consultant selling training and advisory | Constrain WIP so that queues become visible. Shapes the decision to NAME extra hands nightly, not only refuse new ones. |
| Anderson (2010), *Kanban* | B, sells Kanban coaching and training | Pull work only when capacity frees. This matches the dispatcher handing at the close submit. |
| **Against:** Hopp & Spearman, *Factory Physics* (3rd ed. 2008), the critical-WIP result | A (analytic) | A WIP cap BELOW critical WIP starves the bottleneck and lowers throughput. A worker blocked on an outside dependency idles under a cap of one. |

**Reconciled with the source against:** the estate's sessions block on rulings. The ruled design keeps the cap
from starving them in two ways. A submitted close frees the session at once (CL-667, `freedom`). A session waiting
on a ruling releases its hand back to the pool (coordinator memory, 2026-11-16) and does not hold it. The cap
applies to work the session is actually doing. Grade E (worth pre-registering): whether the throughput of the A
sessions moves after the cap. That is the nightly's scoreboard to read and is not gated here.

## Reconciliation

- **Code** (what runs): the rule runs only in `dispatcher.freedom`. The writer has no rule.
- **Vault** (what was ruled): CL-692 / R-CL667-1, one cluster per context. The CL-730 row names the writer, the
  door, the dispatcher and the stall reader and nightly.
- **Research**: cap the work in progress, and keep blocked work from holding a slot.
- **Why the code and vault disagree:** an unbuilt intent. The ruling was enforced at the route that existed when
  it was made (the dispatcher, CL-658 and CL-667), and the writer predates it (F91).
- **Not built: the stall reader's line.** The nightly and `tools/dispatch.py next` (NOT FREE, naming the busy
  hands) already read the one reading. A third copy in the stall reader's own types would duplicate
  `closes_of`'s placement. That is the seventh break-test item.

## Measurement on our stores

Derived from data: the live board (341 hand rows, 87 OPEN) and close queue (608 rows, 172 jobs), read on
2026-11-16 at about 16:00Z.
- **Busy hands per session now:** A1 to A9 hold one each. A10 holds 5: F155#2, F160#2, F172#1, F45#2 and F49#2.
  Nine retired prod-* names hold 2 to 6 each.
- **Replay** (`scripts/mc_cl730_one_hand.py --replay`, the queue folded to each hand's moment): the shipped rule
  would have refused 224 of 304 non-dispatcher hands and 2 of 37 dispatcher hands. Both dispatcher cases are
  explained under Differential G2.

## Simulation (pre-registered in the script's docstring before the first run)

`scripts/mc_cl730_one_hand.py`, R24 literal: plant = `assignments.busy_hands -> []` (the HEAD writer); the GREEN
arm is shipped and unpatched; both run on the same path. Worlds: 100 per seed.

| Run | W1 violations shipped | W2 disagreements | W1 plant | W1 with no red close: shipped / plant |
|---|---|---|---|---|
| fixed seeds 730, 731 | 746 | 0 | 7,470 | 0 / 5,730 |
| fresh seed 90731 | 402 | 0 | 3,056 | 0 / 2,286 |

**W1, as pre-registered, reads RED** and is recorded RED. Its decomposition was added after run 1 and is
reported, not gated. Every shipped violation includes a hand whose close came back red. That is G3: a session
freed by a QUEUED close takes its next hand at submit (the ruled CL-667 design), and the close then fails. The
hand route makes **0** violations against the plant's 5,730. The build cut W1 by 90% (fixed seeds) and 87% (fresh
seed), and the residual is not reachable from the writer. Per R3 that is the finding: the residual belongs to the
red-close route. The nightly's EXTRA_HANDS names it, and the owner acts on the red (CL-667 H6). W2 = 0, so the
writer never refused a session `freedom` reads free. W3 fires.

Scenario coverage against the research: a blocked worker (Factory Physics) is covered, because a submitted close
frees the session (W2 = 0 over 3,286 + 1,549 direct hands). Interleaving (Rubinstein) is covered by W1's hand-route
component being 0.

## Break-test before adopting (the seven)

- **Reused holdout:** there is no fitted parameter. The replay reads the store once, read-only.
- **Hindsight labels:** the first replay folded today's outcomes into past hands (21 of 37 dispatcher hands read
  busy). This was fixed by folding the queue to each hand's moment, which leaves 2, both explained.
- **Small N per cell:** 341 real hands and roughly 9,600 simulated acts per arm.
- **Uncounted trials:** two replay forms (the first with hindsight, the second fixed) and three simulation runs,
  all reported here.
- **Cost differences:** none. No money path.
- **A settled ruling it re-opens:** none. It enforces CL-692 and keeps CL-667's hand-at-submit, and it does not
  alter `freedom`'s definition.
- **An existing module it duplicates:** none. `busy_hands` is lifted out of `freedom` (one reading, three
  readers). The stall reader line was dropped for this reason (see Reconciliation).

**Agreement:** code, vault and research agree that the cap belongs at the writer. They DISAGREE on one point,
named: the research's critical-WIP warning against a cap of one. The ruling answers it with release-on-wait and
free-on-submit, and the throughput effect stays unmeasured (E).

## Tests that changed (S2, by function identity)

- `tests/test_cl667_dispatch_on_submit.py` had 192 nodes with `test_f91_session_accountability.py` before the edit
  and 192 after. Two edits there:
  - The helpers `_reader` and `_board_act`, and the worker string `_WORKER`, now carry the reading's queue to the
    writer (`Reading.jobs`). They had modelled the writer as reading no queue.
  - `_hand_unchecked` is new. It writes a pre-CL-730 second hand straight to the board, for the H3 worlds that
    need one.
- `test_h3_plant_a_dispatch_that_skips_the_freedom_read_hands_it_anyway`: its name is kept so the node is not
  deleted. Its assertion inverts, because the gap it pinned (freedom was the only guard) is the one CL-730 closes.
- `tests/test_f91_session_accountability.py::test_the_scoreboard_counts_per_session`: F2-B is now handed before
  F1-A's reopen, which gives the same final board. The assertions are unchanged.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Little, J.D.C. (1961), "A proof for the queuing formula L = λW", *Operations Research* 9(3) (line 69) |
| A | Rubinstein, Meyer & Evans (2001), "Executive control of cognitive processes in task switching", *JEP: Human Perception and Performance* 27(4); Monsell (2003), "Task switching", *Trends in Cognitive Sc (line 70) |
| A | **Against:** Hopp & Spearman, *Factory Physics* (3rd ed. 2008), the critical-WIP result (line 73) |
