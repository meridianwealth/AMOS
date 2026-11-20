# R-CL911-CL897 — a pooling the dispatcher cannot read, and start lines that replay the hand (F160, CL-911, CL-897)

Session A5, worktree wt-A5, 2026-11-20. Rows CL-911 and CL-897 of F160-LIVE-DISPATCHER (vault
`05-build/open-items.md`, logged by A14). Both are faults of one thing: a fact about a hand that lives only in
the words written at one moment, and is never read against the record again.

## Route (R4)

**CL-911, the claim, with its file and its quote.** `adaptive_apex/governance/dispatcher.py` `pick_next` hands
*"The first cluster of `batch` in build-wave order that is on the board, not finished, not OPEN to any session
(`held`: key -> session) and READY"*, and `read_world` builds `held` as
*"held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == \"OPEN\"}"*. A cluster Hussain pulled
back to the pool is recorded as a release, a release leaves the cluster in nobody's `held`, so it is handed
again.

1. **Our own data.** The live board, `data/governance/assignments/assignments.jsonl`, read by
   `research/measure_cl911_897_board.py` on 2026-11-20: F19-LOOP-MAIN-REFACTOR was handed by the dispatcher five
   more times after its first release whose why says *"POOLED by Hussain"* (A12 on 2026-11-19; A14, A5, A13 and A6
   on 2026-11-20), each at another session's close submit, each released by hand by amos-assistant.
2. **The failing thing's own docstring.** `assignments.release`: *"The cluster returns to the pool, held by
   nobody, for the dispatcher to offer"*. **This step answers.** The code does what it declares: a release IS an
   offer. Nothing in the module is broken; what is missing is a record that says "not this one".
3. **The provenance and its scope.** Ledger note 60393503 (amos-assistant, 2026-11-19): *"F19-LOOP-MAIN-REFACTOR
   POOLED by Hussain in the assistant session, verbatim \"yes\", to the question \"Pull F19 back to the pool?\"
   ... Released to the pool; it keeps its ALONE property and runs later (overnight, or when it is the only work
   left)."* His word exists and is dated. Its scope is one cluster and it names the occasion that ends it.
4. **Who consumes the value.** `held` is read by `pick_next` alone, at every `hand_on_submit` (each owner's close
   submit) and at the assistant's `tools/dispatch.py hand`.
5. **The store.** The five re-hands and five releases above, with the releases' own words *"the dispatcher
   re-handed it to A6 at close submit -314 (CL-911); released again"*.
6. **The ledger.** 60393503 is the only record of the pooling. No addendum or note makes the dispatcher read it.
7. External research: below.

**CL-897, the claim, with its file and its quote.** `dispatcher.py` `start_lines` prints the hold with
*"next((f\"; {w}; {CARRY_WORDS}\" for w in (ORDER_HOLD, RESEARCH_ONLY) if w in why), \"\")"*, where `why` is the
stored `handed` row's text, and `dispatched_hands` returns *"The `handed` rows of `session`'s OPEN hands that the
dispatcher wrote"* with no reading of the close queue.

1. **Our own data.** Same script, same day: 15 sessions are printed 71 YOUR NEXT CLUSTER lines. 14 lines carry
   hold words. Read against the board now, 13 of the 14 holds no longer stand (6 build-order holds whose named
   ALONE cluster is not building, 3 tier-gate holds, 4 ruling holds whose every named row has a `ruled` event
   since the hand) and 1 stands. 51 of the 71 lines are for a hand whose own close is QUEUED, RUNNING or CLOSED
   and which no row has joined since.
2. **The docstring.** `start_lines`: *"`YOUR NEXT CLUSTER` lines for every dispatched OPEN hand of `session`"*.
   **This step answers for the queued hands**: listing them is declared. What is wrong is the sentence each line
   ends with, *"It begins with the /build-method skill"*, said of work whose close is already submitted. For the
   hold words no docstring claims they are current; clause (b), silence is not an explanation, so that claim
   survives the routing.
3. **Provenance and scope.** CL-681 gave the build-order hold its own words; CL-822 made the hold name its ALONE
   cluster. Both are scoped to the moment of the hand.
4. **Consumer.** The SessionStart hook (`tools/hooks/session_start.py` `dispatch_lines`) and
   `tools/build_method.py` `dispatch_block`: the first thing a cleared session reads.
5. **The store.** The F82 hand row's why, 2026-11-19: *"F19-LOOP-MAIN-REFACTOR is ALONE and building: a wave to
   itself"*, printed to A14 on 2026-11-20 after F19's last event was a release.
6. **The ledger.** The tier gate's hold was ended by ruling on 2026-11-12 (dated note under addendum 1169, *"it
   shouldnt block tier 3 till tier 1 and 2 are built"*); three OPEN hands still print it.

## Differential

CL-911, four candidate gaps and what separates them:

- **G1 no record of a pooling that the dispatcher reads** (the row's reading).
- **G2 a release should not make a cluster offerable at all.** Separated by the board: 84 dispatcher hands follow
  an ordinary release of the same cluster (69 clusters), which is CL-756's designed route (a hand given back is
  offered again). Closing that route to fix five re-hands would strand 69 clusters. Refuted.
- **G3 the batch should lose the cluster.** The batch store (`dispatcher.write_batch`, `withdraw_batch`) holds
  his approval verbatim and is *"never rewritten"*; only a whole batch is withdrawn. And the pooling does not say
  "not approved": the note keeps F19 in the order, to run later. A pooling must also outlive the next batch that
  lists the cluster again. Refuted as the place.
- **G4 the ALONE hold is the fault** (a pooled cluster would do no harm if its hand held nobody). The note keeps
  the ALONE property by his word. Not ours to change; but it names a real second effect, taken into the build:
  between the pooling and the release, the still-OPEN hand of a pooled ALONE cluster reads as building.

Separating evidence for G1 against "the deferred seam already covers it" (CL-703, `deferred_clusters`): that seam
is keyed on ROWS he ruled with their question held to an occasion (`rulings.deferred_ids`), and F19's row CL-19
carries no ruling at all. A pooling is a fact about the cluster's place in the hand, not about a row's question.

CL-897, three candidate gaps:

- **H1 the hold words are replayed, not read** (the row's reading).
- **H2 the hand row should be corrected when the hold ends** (a write-side fix: an event at the release).
  Separated by the board: the 13 stale holds ended by four different routes (a release, a close, a close submit
  that makes `building` false, a ruling recorded by `ruled`), and the tier gate ended by a ruling that touched
  no hand at all. A write-side fix must hook every route, including ones not yet written. The read side uses
  the same records the pick itself reads. H2 refuted as the place.
- **H3 the lines for hands with a submitted close are declared behaviour, not a fault.** Step 2 of the route
  agrees the listing is declared. The measurement decides it: 51 of 71 lines tell a session to begin work that
  is finished and queued, so the declared behaviour is what misleads. It is changed, and the docstring with it.

## Gap (R3)

**CL-911. Missing:** a record, read by the dispatcher and by the board's one hand writer, that Hussain took a
cluster out of the hand. **Today in its absence:** his word is a sentence in a release row; the dispatcher hands
the cluster at the next close submit; an ALONE cluster so handed holds every other build to research only; the
assistant releases it by hand each time and each session that receives it must know not to start.

**CL-897. Missing:** a reading of each start line against the board, the close queue and the ruled record at the
moment it is printed. **Today in its absence:** a session is told RESEARCH ONLY on a hold that ended, asks the
assistant whether it is live, and is told to begin clusters whose closes are queued.

**What the mechanism does that the check does not require** (the check: F19 is not handed again, and F82's line
loses its hold words):

- the pooling is an event of its own with his word quoted and the place it is on the record, refused without
  either, refused from any session but the assistant (or his terminal); the tool refuses a ruling reference that
  is not in the repository;
- the board's one hand writer refuses a pooled cluster to EVERYONE, so the assistant's typed hand, the fault
  door and `ruling_record.assign` cannot hand around it either; only `unpool`, which cites his word again, ends it;
- a pooled ALONE cluster whose hand is still OPEN no longer holds the batch;
- a pooled cluster is not offered for research and is not named READY OUTSIDE the batch;
- when nothing is left to hand, the why names the pooled clusters, so the occasion in his word (*"when it is the
  only work left"*) is put in front of the coordinator at exactly that moment;
- every hold is re-read, not only the build-order one: tier-gate holds and ruling holds too;
- a hand whose close is submitted comes back onto the lines when a row joins it afterwards (F160 itself and F21
  on 2026-11-20), with the rows that joined.

## Classification

Inside the delegation interval. No money, no venue order, no universe or compliance change, no amendment of
ARCH-06, no append-only file rewritten (the board gains two event kinds; no row is rewritten), no external send,
and **no new number in a decision path**: the only comparisons are date order (a `ruled` event on or after the
hand; a row added after the submit day). The pooling's form and who may write it are a design choice that
touches how his word is recorded, so they are built as stated defaults and surfaced as PROVISIONAL (R-CL911-1,
R-CL911-2, R-CL897-1 below), in force, for his confirm through amos-assistant.

## Pre-mortem

Assume this failed in a month. Why?

1. **The assistant forgets to write `pool` and releases as before.** Then nothing changes. Mitigation in the
   build: `tools/assignments.py release` still prints *"it is pooled and may now be handed again"*, which now
   says the opposite of what a pooling needs; the tool's help names `pool` beside `release`. Left open: no
   check reads a release's free text for "POOLED" (a regex over free text is the fault, not a fix).
2. **A pooled cluster is forgotten.** It is never offered, so its rows rot. Mitigation: the nothing-left-to-hand
   why names every pooled batch cluster; `status` prints POOLED; the nightly's ORPHAN finding still names its
   open rows (unchanged).
3. **A hold read as released is still live.** A ruling recorded by `ruled` may answer one of two questions on a
   row. Mitigation: the line says what was read and that the claim at build start decides; `fold_claim` reads
   the rulings queue itself and refuses a ruling-blocked build. A wrong "released" costs one refused claim.
4. **A hold read as standing has ended** by a route the reader does not know. Then the line is as wrong as
   today, never worse, and says what it read.
5. **A row added on the submit's own day** is read as before the submit when it was after. The board carries a
   date and no time; the line prints such rows apart and says the board cannot order them.
6. **Code that does not know the events** (the adopted release, a worktree not yet synced) reads the board.
   Checked: `assignments.fold` ignores an event kind it has no branch for, and a `pooled` row before any hand is
   skipped by its `cur is None` branch. Pinned by a test that folds a board with and without the rows.

## Research, graded

| grade | source | finding | bearing |
|---|---|---|---|
| A | Shapiro, Preguica, Baquero and Zawirski 2011, *Conflict-free Replicated Data Types*, SSS 2011, LNCS 6976 (peer-reviewed; the tombstone result is reproduced across the CRDT literature) | a removal that is recorded only as the element's absence is undone by any later add; a set that must keep a removal records it as an element of its own (the two-phase set's tombstone) | CL-911 is this exactly: the pooling was an absence (no holder), and the next add (a hand) undid it. The fix is the tombstone, with an explicit un-remove |
| A | Harchol-Balter 2013, *Performance Modeling and Design of Computer Systems*, Cambridge UP (textbook result, replicated across queueing theory) | a work-conserving policy never leaves a server idle while work it could do waits; a non-idling policy is never worse for throughput | **argues the other way**: a pooling withholds a READY cluster from free sessions. Answer below |
| A | Graber, Franklin and Gordon 2005, *Arch. Intern. Med.* 165(13), 1493-1499 | premature closure is the commonest cognitive error in diagnosis | why G2 to G4 and H2, H3 are kept with their evidence |
| B | Kleppmann 2017, *Designing Data-Intensive Applications*, O'Reilly, ch. 11-12 (a practitioner's book; he sells the book and training on it) | derived data goes stale unless it is recomputed from the system of record; a copy made at write time is a cache with no invalidation | shapes CL-897: the hold words in a hand row are a write-time copy of `pick_next`'s reading. Read side, not write side |

Sources are cited from knowledge of the works, not re-fetched in this session, and no sentence above is offered
as a verbatim quote. Nothing is decided on B.

## Reconciliation

- **Code** (what runs): a release offers; the start lines replay.
- **Vault** (what was ruled): R-CL658-1 (ratified), *"the dispatcher never hands outside"* the batch; the pooling
  of 60393503; CL-681's own words for a hold that is not a ruling; the tier order made a priority (addendum
  1169).
- **Research**: a removal needs its own record (A); stored derivations go stale (B); and the opposing result,
  work conservation (A).

Where they disagree, and why. The code and the vault disagree on F19 because the pooling is an **unbuilt
intent**: ruled in a note, built nowhere. The opposing source disagrees with the pooling itself: withholding a
READY cluster idles capacity. The reconciled picture: the pooling was made because the ALONE cluster, once
handed, idles MORE capacity than it uses (every other build goes to research only: five hands on 2026-11-19),
so withholding it is the work-conserving choice for the estate as a whole; and work conservation still binds at
the edge his word names, *"when it is the only work left"*, which is why the pick names pooled clusters when
nothing else is left to hand, and does not hand them itself (that occasion is his to call).

**Agreement:** the three legs agree that a decision to take a cluster out of the hand must be a record of its
own, read by the hand writer, and that a line printed at start must be derived at print time. They disagree only
on whether withholding ready work is ever right; the estate's own measurement (an ALONE hand holds every other
build) settles that for this case and no further.

## Measured on our stores (derived from data, the stores named)

Measured on this tree at 31d02c64 against the live root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`,
2026-11-20, by `research/measure_cl911_897_board.py` (read-only): the board
`data/governance/assignments/assignments.jsonl` (1,639 rows, 194 clusters) and the close queue (323 jobs).

- Dispatcher hands that follow a release of the same cluster: 93. By the release's free text, 9 follow words of
  a pooling ("POOLED by" or "back to the pool") across 5 clusters, and 84 follow an ordinary release across 69
  clusters. F19 alone accounts for 5. The other four clusters matched on "back to the pool" and were not read
  one by one: the regex cannot tell his word from a figure of speech, which is the fault.
- Start lines: 71 at HEAD's reading for 15 sessions; with the close queue, 20 YOUR NEXT CLUSTER lines and 14
  closing lines (one per session that has a submitted close).
- Holds on OPEN dispatched hands, read now by `hold_reading`: build-order 6 RELEASED, 0 standing; tier gate 3
  RELEASED; ruling 4 RELEASED, 1 STANDS. Lines carrying hold words: 14 at HEAD's reading, 0 standing among the
  20 lines printed now (the one standing hold is on a hand whose close is submitted).

## Pre-registration (`scripts/mc_cl911_897_pool_and_holds.py`)

Written and committed with this note BEFORE the gate script exists. The build's code and its tests were written
before this section; the gate was not, and no world of it has been drawn. Stated so the order is on the record.

World, per seed: a board of 6 to 14 batch clusters and 2 to 5 sessions, advanced for 30 steps. At each step one
of: a free session submits a close and the dispatcher hands by the shipped `pick_next` through the real board
writer; a row joins an open hand; a ruling is recorded for a blocked row; the coordinator POOLS a cluster
(releasing its hand if open) or UNPOOLS one. One cluster in three worlds is ALONE. All probabilities are chosen
a priori (E) and stated in the script; none is fitted. The stores give the shape only: hands are made at close
submits, an ALONE cluster holds the batch, holds are written into the hand row.

Policies: NEW, the shipped path. OLD, HEAD's shape reproduced as the plant: a pooling is a release and nothing
more; start lines are printed with no close queue.

- **I1** (CL-911) under NEW, no hand of a cluster is written while it is pooled, by any route: 0 over all
  worlds. Under OLD the count is above 0 (the plant is RED).
- **I2** under NEW, a pooled ALONE cluster with an OPEN hand never makes another pick research-only: 0. OLD above
  0.
- **I3** (nothing else moved) in every world step where no cluster is pooled, NEW's pick equals OLD's.
- **I4** after an unpool, the cluster is handed again within the world whenever it is first in order and a
  session is free: a pooling that never ends is a failure. Count of unpooled-then-never-offered: 0.
- **I5** (CL-897) under NEW, no YOUR NEXT CLUSTER line carries hold words for a build-order hold whose named
  holder is not building at that step: 0. OLD above 0.
- **I6** under NEW, no YOUR NEXT CLUSTER line is printed for a hand whose close is QUEUED and which no row joined
  on or after the submit day: 0. OLD above 0.
- **I7** (no hold dropped) under NEW, every hand whose named ALONE holder IS still building keeps the hold words
  and the carry words: missing count 0.
- **I8** (no work hidden) under NEW, every OPEN dispatched hand of a session appears either as a YOUR NEXT
  CLUSTER line or on the closing line: missing count 0.
- **I9** the policies call the shipped functions (`D.pick_next`, `D.start_lines`, `AS.hand`, `AS.pool`).

Seeds: fixed 20261120 + range(40), 25 worlds each, and one fresh seed per run, both reported. Materiality: these
are counts of a forbidden event, so any non-zero count on I1, I2, I4, I5, I6, I7 or I8 under NEW, any difference
on I3, or a zero where OLD must be above zero, is a failure. The research's scenarios the gate must not miss: a
re-add after a removal (I1), an explicit un-remove that works (I4), and a stale derived copy (I5, I6).
