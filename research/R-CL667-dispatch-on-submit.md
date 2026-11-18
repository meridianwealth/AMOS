# R-CL667 — the dispatcher hands at the moment a session submits its close (F160, CL-667)

Session A10, worktree wt-A10, 2026-11-12. Handed by Hussain in the assistant session: *"hand it to A10 to fix it as i
need to test the dispatcher"* (board row F160-LIVE-DISPATCHER#2). The sibling note is `research/R-CL658-live-dispatcher.md`;
this one adds a trigger to that note's mechanism. It does not restate the mechanism.

## Pre-registration (written 2026-11-12T11:24Z, before any code or plant)

The build passes when every clause holds on the shipped code. Each clause has a RED plant that must fail it:

* **H1 hand at submit.** A submit the queue accepts, from the owner, while no other open hand of the session lacks a
  submitted close, and with a batch cluster left: the board gains exactly ONE `handed` row for that session in the
  same act. Its `why` cites the batch, its `tree` is the session's own tree, and submit prints
  `NEXT: /clear, your next cluster is <key>`. *Plant:* a submit with no dispatch step.
* **H2 refused submit hands nothing.** A submit the queue refuses (not the owner, cluster CLOSED, preflight red,
  already queued) writes no board row and no tree. *Plant:* a dispatch placed before the queue's refusal.
* **H3 two hands.** A session holding another OPEN hand with no submitted close gets no new hand, and the reason names
  that hand. A session whose other hand also has a close QUEUED or RUNNING is free and is handed. This is the ruled
  `freedom` reading, not a new rule. *Plant:* a dispatch that skips the freedom read.
* **H4 empty batch.** No standing batch, or nothing left in it: no board row, submit still exits 0, and the words name
  why and say the assistant hands further work. *Plant:* none (the pick is already pinned by CL-658's plants);
  asserted directly.
* **H5 no double hand.** N processes submit-dispatch at once against one board and one batch of M clusters. Every
  cluster is handed at most once, every session at most once, and the hands total exactly min(N, M). Pre-registered at
  N=6, M=3 and N=4, M=6, with real processes and the real `pair_lock`. *Plant:* the same run with the hand lock removed
  must produce a double hand or a lost hand in at least one of 20 repetitions. If the unlocked plant cannot be made to
  fire, H5 is reported UNMEASURED and not passed.
* **H6 the red comes back.** A dispatched session whose earlier close comes back NOT CLOSED: (a) its start text
  carries a `RED BACK` line naming the red cluster, the job, and that the red is the owner's to read before the new
  cluster; (b) the dispatcher hands it nothing more while the red stands. This holds even after the assistant has
  relayed the red (`reported`). *Plant:* a start text built only from `session_lines`, which drops a relayed red.
* **H7 never fails the submit.** Any exception in the dispatch step (a lock timeout, a worktree refusal, a sanction
  refusal, an unreadable sitting) leaves the submit QUEUED with exit 0 and prints `NEXT: nothing handed - <why>`.
* **H8 kept rulings.** Nothing is handed outside the current batch (R-CL658-1). A generated or namesake session is
  refused before the queue row (CL-643/656, `route_refusal`, unchanged). A non-owner submit (the assistant submitting
  for an owner) hands nothing to the submitter.

## Route (R4)

The claim is an ABSENCE: nothing hands when a session submits. Step 2, the failing thing's own docstring.
`tools/dispatch.py`: *"`hand` hands ONLY the cluster `next` names ... after the hand, the session is cleared"*. The
only caller of `dispatcher.dispatch` is that tool's `hand` verb. Step 4, the consumer: `tools/close_queue.py`
`cmd_submit` prints `QUEUED ... This session may clear its context` and calls nothing in `dispatcher`. Measured by
search on this tree: `grep -rn "dispatcher" tools/close_queue.py adaptive_apex/governance/close_queue.py` returns
nothing. The absence holds. No step explains it away. CL-658's note lists the trigger as its open stage.

## Differential

1. **The trigger is missing.** The hand exists and works, but only the assistant runs it. Evidence for this: the
   board's batch-B-1 dispatched hands (the hand rows are tagged `dispatched from batch`) all carry `by: amos-assistant`.
2. **Freedom is wrong at submit time.** Freedom is the rule that a session with a submitted close is free. If it read
   the submit as not yet free, a trigger would hand nothing. This was ruled out by reading `freedom`: an ACTIVE job
   (QUEUED, RUNNING) makes its hand count free. `CQ.submit` writes the queue row before any read that follows it.

(1) is the gap. (2) is checked by H1 on the real `freedom`.

## Gap (R3)

**Missing:** a trigger that runs the one-act hand at the moment its precondition becomes true, which is the owner's
accepted submit. **Today:** a session that submits and clears reads no next cluster. The approved batch waits until
the assistant runs `tools/dispatch.py hand`, which is the latency CL-658's measurement priced (D, -8.5% to -11.6%
makespan at 0.75 to 1.0 h hand latency).

**What the mechanism does that no check requires:** it serialises every dispatcher hand (the assistant's verb and the
submit trigger) under one lock, so the read and the hand form one act. It also keeps a red that comes back on the
session's start text after the relay, until the close is resubmitted.

## Classification

None of the stop classes: no money, no venue order, no universe or compliance change, no §51 or §46.3 amendment, no
append-only rewrite and no external send. One new number, `HAND_LOCK_TIMEOUT_S`, is not in a decision path. It is
chosen a priori: 300 s, ten times a measured worktree add (see the measured section). On a timeout, the submit stands
and nothing is handed (H7).

## Pre-mortem

Assume this failed in a month. Why?
(a) Two sessions got the same cluster: H5. (b) A session's submit died because a worktree add failed: H7. (c) A
session was handed new work while its red sat unread after the relay: H6. (d) The hand happened, but the session's
tree was dirty, so it could not sync. That prints `NOT synced`, the same as the assistant's verb, and the session's
first act is the build-method skill, which reads the tree. (e) The assistant handed the same session by hand at the
same moment. The board's own refusal (`is already OPEN`) and the shared lock cover it.

## Research, graded

| Source | Grade | Finding | Bearing |
|---|---|---|---|
| `research/R-CL658-live-dispatcher.md` §Simulation | D | hand latency is the term the dispatcher removes | the value of this trigger |
| Herlihy and Shavit, *The Art of Multiprocessor Programming* (2nd ed., 2020), ch. 2 (mutual exclusion) | A | a check-then-act across processes is a race unless the check and the act hold one lock | H5's lock around the read and the hand |
| Kleppmann, *Designing Data-Intensive Applications* (2017), ch. 7, "write skew" | A | two transactions reading the same premise ("cluster C is free") and each writing produce a double booking; the cure is to lock the premise | the plant H5 must fire |
| Against: Kleppmann, "How to do distributed locking" (2016, blog) | B (sells the book and its consulting, named) | an advisory lock without fencing can be outlived by a paused holder | a hand written after the lock timed out. Answered: `AS.hand` re-checks OPEN under the board's own lock, so the board is the fence and a late writer is refused, never doubled |

## Reconciliation

The code runs the hand only from the assistant's verb. The vault and the ruling R-CL658-2(b) intend `/clear` to be
Hussain's whole part. The research says a check-then-act needs one lock. They disagree in one place: the code's
`read_world` and `dispatch` are two calls with no lock between them. The cause is unbuilt intent, since the assistant
was the only caller and so the only serialiser. With a second caller it is a race, and this build closes it.

## Classification, correction to the a-priori figure (written after measuring)

The pre-registration called 300 s "ten times a measured worktree add". That figure was not measured before it was
written. What was measured: one complete hand into a scratch repository, worktree add and board row included, took
0.57 s (`test_h1_the_real_one_act_adds_the_sessions_own_tree_and_hands_with_it`, `--durations`). The estate's own
checkout is larger and NOT measured, because a measurement would add a real worktree to the live repository. 300 s
is therefore **chosen a priori**: it covers a slow checkout behind a slow sync, and its failure mode is harmless
(H7). The constant's comment says so.

## Measured on this tree

Measured in worktree wt-A10 at base eaaaec2d, 2026-11-12. The stores are scratch boards built by the tests from the
real `assignments` ledger code. The race runs real processes and the real `pair_lock`:

| Run | Reps | Violations | Doubled hands | Lost hands |
|---|---|---|---|---|
| N=6, M=3, lock removed (the plant) | 20 | 20 | 0 | 40 |
| N=6, M=3, shipped | 10 | 0 | 0 | 0 |
| N=4, M=6, lock removed (the plant) | 20 | 20 | 0 | 60 |
| N=4, M=6, shipped | 10 | 0 | 0 | 0 |

**What the plant shows, and the research did not predict:** without the hand lock, there is never a double hand.
`assignments.hand` re-checks OPEN under its own lock, so the board fences doubles, as the "against" row answered.
But every losing session gets nothing, although the batch had a cluster for it. That is the lost-hand half of write
skew: the fence refuses the second writer and does not re-pick. The hand lock makes the read and the hand one act,
so each session reads the board after the previous hand.

Against HEAD's code (a `git archive` of eaaaec2d with the new test file), 30 of 32 tests fail. The 2 that pass are
the H1 and H6 plants, which reproduce HEAD's behaviour: no hand at submit, and a relayed red that drops out of the
start text.

## Simulation

No figure, threshold or policy in a decision path moves, so no `mc_` gate is owed. The process race above is the
simulation for H5. The twin and the plant run on the same path: a 0.3 s read-to-act window and a start barrier, so
all N processes read at once. They differ in one thing, the lock. "Fixed and fresh seed" here means repetitions,
since the race is timing and not a seeded draw. The shipped code was clean on 2 repetitions per shape in the suite
and on 10 more per shape in the measurement. Every scenario the research covered is checked: the double booking
(H5, doubles 0), the lost update (H5, lost 0), and the late writer past a lock timeout. For the last: a late writer
reaches `assignments.hand`, which refuses an OPEN cluster, and H7 turns that refusal into one line.

## Break-test before adopting (addendum 411's seven)

1. **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** not applicable. No
   statistic is estimated and nothing is selected on data.
2. **A settled ruling it re-opens:**
   * R-CL658-1 is kept. The pick is the unchanged `pick_next` over the current batch, and `dispatch`'s
     belt-and-braces refusal stands (H8 test).
   * R-CL658-2(b) is kept and strengthened. `/clear` shows the hand, and the submit prints the same words.
   * 28.F is kept. The tree is the bound one, or one added through `worktrees.add`.
   * CL-643/656 are kept. `route_refusal` still runs first in `submit`, and a refused identity never writes a queue
     row (H2).
   * Addendum 1134 is kept. The NEXT lines are clauses, and no ask is made of Hussain.
   * One reading is made here and not ruled. The brief's "holds no other open hand" is read as the ruled `freedom`:
     an open hand whose close is QUEUED or RUNNING counts as handed back. This is stated, and asserted by
     `test_h3_a_session_whose_other_hand_is_also_queued_is_free_and_handed`. A stricter reading would need a
     ruling, and none is asked, because this reading is the one CL-658 already ruled for the assistant's verb.
     Two triggers reading freedom differently would be the defect.
3. **An existing module it duplicates:** none. `capability_inventory --check dispatch` lists `governance/dispatcher.py`,
   and the trigger lives in it. The hand is the existing `dispatch`, the lock is the existing `pair_lock`, and the red
   reading folds the existing `close_queue` jobs.

Break-tested end to end:
* A refused submit (H2).
* Two hands (H3, both directions).
* An empty or missing batch (H4).
* Concurrency (H5).
* A red that comes back after the owner moved on (H6). This covers relayed and unrelayed reds, the CL-611 re-run
  (a newer ACTIVE job clears the line), and DIED.
* Every failure inside the hand (H7: a refusal, a sanction rung, an unreadable sitting, a lock timeout, an
  unimportable dispatcher).
* A non-owner submit (H8).

## Agreement

**Agreement:** the code, the ruling and the research agree on three points. The trigger is the accepted submit. The
pick and freedom are CL-658's, unchanged. Two hands need one lock.
**They disagree once, and the measurement settles it.** The board's own lock looked sufficient, because it does
refuse doubles. But it loses every concurrent hand but one, in 40 of 40 unlocked runs, so the lock is built and not
argued. The red's return path is new in code. The close queue already said "hand this back to the owner". What it
lacked was a reading that stays visible after the relay. `red_back_lines` is that reading, and freedom already
withholds further hands while the red stands.

## Limits

* The estate's real worktree add time is not measured (see the correction above).
* A session whose close comes back NOT CLOSED now holds two OPEN hands: the red one and its new cluster. The start
  text orders them, red first. Nothing PREVENTS the session from working the new cluster before fixing the red.
  That is a clause, not a refusal, as R-LAW-1's start text is throughout.
* A hand's `by` reads `dispatcher at <session>'s close submit <job>`, not `amos-assistant`. A reader that expects
  every hand to be by the assistant would mis-attribute it. None was found by search: an equality or membership test on a row's
  `by` across `adaptive_apex/`, `tools/` and `scripts/`. The search returned only `scripts/mc_f70_data_acts.py`'s
  split records, which are another record. That absence is recorded here as a search, not a guarantee.

## Dated addition, 2026-11-12 — CL-668: freedom read a re-handed cluster's earlier close as the new hand's

**What happened.** A10 resubmitted F155 on amos-assistant's word. Its submit made the dispatcher's first live hand,
F98-IN-PLACE-STORE-WRITES#6, while A10 held F160-LIVE-DISPATCHER#2 with no close submitted. amos-assistant released
the hand. The cause is quoted from `freedom`: `mine = [j for j in jobs.values() if j.cluster == key]`. F160#1's close
F160-20261111T201130Z-62 (CLOSED, 2026-11-11) was read as #2's. The defect is CL-658's rule, which this build reused
unchanged, and so `tools/dispatch.py hand` carried it too. `red_back_lines` repeated it.

**The drill step that was skipped:** 14, small N per cell. H3's worlds held one hand per cluster, so a re-handed
cluster never occurred in them. Pre-registration H3 claimed "the ruled `freedom` reading" without testing the rule's
own premise, that one cluster has one hand. That is the CL-358 lesson again: test the gate's own claimed invariant.

**What the board can and cannot tell apart (measured on the live board, 2026-11-12).** All 261 of 261 `handed`
rows carry a date (`on`) and no time. A close's `submitted` time cannot be ordered against a hand on the same day:
"hand #1 closed in the morning and #2 was handed in the afternoon" reads the same as "#2 was handed in the morning
and closed in the afternoon".

### Pre-registration H9 (written before the fix, 2026-11-12T12:26Z)

* **H9 a close belongs to ONE hand.** A queue row submitted from now on records the hand it closes (`hand`, the
  board's `cluster#number`, the owner's current assignment at submit; a CL-611 re-run carries its original's).
  `freedom` and `red_back_lines` count a close for a hand only when:
  (a) it names that hand; or
  (b) it names no hand (an older row) and its submit date is AFTER the hand's date; or it names no hand, is dated
      the SAME day, and the hand is the cluster's FIRST (nothing earlier can own it). An older re-run is placed as
      its original is.
  A close dated the same day as a later hand, naming no hand, CANNOT BE PLACED: it counts for no hand, and freedom
  says so. That is fail-closed: a session it touches reads busy and the assistant hands by the verb.
* *Plant (RED):* the cluster-key match, run through the same assertion on the exact live world (a re-handed
  cluster, an older CLOSED close, no new close) reads FREE. *Twin (GREEN):* the shipped rule reads NOT FREE and
  names the hand.
* Also asserted: a hand-named close of the right hand frees (QUEUED, RUNNING, CLOSED); one naming another hand of
  the same cluster does not; a same-day unnamed close is placed on a first hand and refused on a re-hand; a red from
  the earlier hand is no RED BACK on the re-hand; `submit` writes `hand` and a re-run carries it.
* Live check after the build: the three OPEN hands that read closed today (F10, F152, F160) are re-read by the
  shipped rule, and each reading is reported, not chosen.

### H9 amended, 2026-11-12, after the pre-registered live check and before any further code

The live check refuted the date-only rule's cost. Of 20 sessions holding an open hand, three moved from FREE to
busy: A10 (right) and A2 and A5 (wrong). A2's F22#7 has a close QUEUED and A5's F133#2 has one RUNNING, but both
closes are dated the same day as their re-hand, or are re-runs of one, so the date rule could not place them.
Fail-closed made two working sessions false-busy.

The record holds two more facts, and both are now used:
1. `close_queue.submit` refuses anyone but the hand's owner, so a close's SESSION owned the hand it closes.
2. A close is submitted while its hand is OPEN, so its date falls in that hand's window: from its hand date to its
   close (or withdrawal) date. The board's close is written when the close FINISHES. F160#1 reads closed_on
   2026-11-12 for a close submitted 2026-11-11.

**Rule (b) is replaced:** an unnamed close (a re-run placed as its original) belongs to the ONE hand of its cluster
that was held by its own session and whose window contains its submit date. Two such hands = unplaced
(fail-closed). None = it is no hand's. Re-read on the live board: F22#7's three closes (#6 was prod-7a's) and
F133#2's two (#1 was amos-assistant's) are placed, and F160#2's two are not (they fall in #1's window). The same
assertions as H9 stand, with the same-day tie built as a real tie: one session, two windows sharing the day.

### CL-668 measured on this tree (live board and queue, read-only, 2026-11-12)

| Rule | Sessions with an open hand | Freedom moved against the cluster-key rule | Unplaced closes on the live board |
|---|---|---|---|
| cluster key (CL-658, the plant) | 20 | — | — |
| date only (H9 as first pre-registered) | 20 | A10 (right), A2 and A5 (wrong: each has a live close) | F10#8: 2, F22#7: 3, F133#2: 2 |
| session and window (H9 amended, shipped) | 20 | A10 only | none |

Under the shipped rule, F160#2 holds no placed close: its two closes fall in F160#1's window, from 2026-11-11 to
the board's close on 2026-11-12. So A10 reads busy until this cluster's own close is submitted, which is the
reading that would have prevented the F98 hand.

**Agreement (CL-668).** The code and the record now agree that a close belongs to one hand. The record supplies
two facts the first draft ignored: the owner-only submit and the close written at the finish. The pre-registered
rule disagreed with the live board on two sessions. Running it found that, and the amendment is dated before the
code that implements it. **What the board still cannot tell apart:** two hands of one cluster held by ONE session
whose windows share a day. Such a close is read UNPLACED and busy. None exists on the live board today, and every
close submitted from now on names its hand, so the case cannot arise for new closes.

## Dated addition, 2026-11-12 — CL-669 (tier gate) and CL-670 (ALONE): the pick drops two gates `--waves` prints

Reported by amos-assistant after it handed six sessions from batch B-1. F141, F84 and F126 (tier 3, printed with
`[tier gate: after tiers 1-2]`) were handed while F98, F58 and F21 were in flight, and F21 (`[ALONE]`) was handed
beside five other builds.

**Route.**
- The tier gate is Hussain's ruling, quoted at `tools/fold_clusters.py` `TIER_GATE`: *"yes so we do tier 1 and 2
  first then tier 3s"*. Its docstring: *"Tier 3 is held back until no tier-1 or tier-2 cluster is left"*. Nothing
  enforces it after a hand: `tools/fold_claim.py` reads no tier. `pick_next` flattens `build_waves`, which ORDERS the
  gated tier later, so once tiers 1-2 are merely held, tier 3 is picked. Two owners of one ruling disagree (R4(a)).
- ALONE is held for safety at claim time: `fold_claim.py` passes `alone` from the cluster, and `fold_claims.decide`
  waits on every holder. But `decide` reads `st.active` only, so a WAITING claim holds no claimant back. An alone
  claim is granted only at a moment no claim is held, and continuous dispatch may never leave one. That is a
  liveness gap, not a safety gap.

**Measured on the live board, 2026-11-12.** B-1's unfinished clusters:
- tier 1: F21 (ALONE);
- tier 2: F98, F138, F58;
- tier 3: 23 clusters.

Outside the batch, the READY tier-1/2 clusters are F160, F125 and F149, all three in flight. So the whole-board
reading of the gate (the one `--waves` prints, which R-CL658-1 ratified the dispatcher to follow) deadlocks nothing
today.

### Pre-registration H10 and H11 (written before the code)

* **H10 the tier gate.** A cluster of a gated tier (`TIER_GATE`) is never handed for BUILD while any READY cluster
  of a tier it waits on is unfinished on the board, held or not. "Ready" means in the build waves: not done, not
  ruling-blocked. Such a cluster is offered RESEARCH ONLY instead, naming the gate and the unfinished clusters. That
  follows `build_waves`' own provisional reading, *"The tier gate gates BUILDS only"*. Ruling-blocked clusters are
  offered first, as before. *Plant:* the shipped pick before this fix hands a tier-3 cluster while a tier-2 cluster
  is held. *Twin:* the fixed pick offers it research only, and hands it for build once the tier-2 cluster is
  finished.
* **H11 ALONE, a wave to itself.** Let BUILDING be the clusters whose OPEN hand has no active or closed close of its
  own (`closes_of`).
  - An ALONE cluster is handed for build only when no other cluster is BUILDING.
  - While an ALONE cluster is BUILDING, nothing else is handed for build; the next is offered research only.
  - When the pick reaches an ALONE cluster that cannot yet be handed, nothing LATER in build order is handed for
    build either (a barrier, so it cannot starve). Earlier clusters are handed as before.
  *Plant:* the pre-fix pick hands an ALONE cluster beside a building one, and hands past it. *Twin:* the fixed pick
  does neither.
* **Kept:** never outside the batch (H8), never a cluster OPEN to anyone, wave order otherwise. A test pins that
  `read_world` passes the tiers, the ALONE set, the ready set and BUILDING to the pick, so production cannot drop
  the gate by default.
* **Live check after the build (read-only):** what `next` would hand each free session now, reported.

### H11 amended, 2026-11-12, after the pre-registered live check and before any commit

**Live check (read-only).** The shipped pick reads research only, F110, *"by the tier gate ... tier 3 waits on
F125, F138, F149, F160, ..."*. That is H10 working. But BUILDING, as H11 defined it (an OPEN hand with no close of
its own), covers **55 clusters**, many of them stale hands of sessions long gone, while the claims ledger shows
**2 claims held**. Under H11's first clause, "an ALONE cluster is handed only when nothing else is BUILDING", F21
would never be handed. That clause measured the wrong thing.

What guards ALONE is the CLAIM: `fold_claims.decide` makes an alone claim wait on every ACTIVE holder, and a stale
hand holds no claim. The starvation came from one source only: NEW hands, whose new claims are granted while the
alone claim waits.

**H11 now reads:**
* an ALONE cluster is handed for build when its turn in build order comes, whatever else is open;
* while an ALONE cluster's hand is open and unfinished (`hand_busy`), nothing else is handed for build, only
  research.

The builds already in flight finish and release their claims, the alone claim is then granted, and the wait is
bounded by those builds. The pass-it barrier is dropped, because the alone cluster is never skipped. *Plant:* the
ungated pick hands a build while an ALONE cluster is building. *Twin:* the gated pick offers research only.

**The tier gate keeps the whole-board reading.** A stale tier-1/2 hand gates tier 3 until it is finished or
withdrawn. That is the ruling's own words ("until no tier-1 or tier-2 cluster is left"), and the research-only
reason NAMES each one, so the assistant can see which hands are stale.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Herlihy and Shavit, *The Art of Multiprocessor Programming* (2nd ed., 2020), ch. 2 (mutual exclusion) (line 89) |
| A | Kleppmann, *Designing Data-Intensive Applications* (2017), ch. 7, "write skew" (line 90) |
| B | Against: Kleppmann, "How to do distributed locking" (2016, blog) (line 91) |
