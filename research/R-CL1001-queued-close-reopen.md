# R-CL1001 — a row that joins a cluster with a QUEUED close: the stale close, and the dispatch that cannot see it

F265-QUEUED-CLOSE-REOPEN-ROUTE / CL-1001. Session A2, worktree wt-A2. The hand came from amos-assistant on
2026-11-30, at Hussain's word to attack the root. Vault row: `05-build/open-items.md`, CL-1001 (fc692209).
Door lines: fe071ea5.

## Route (R4)

**The claim, with its file and quote.** There are three owners, and each is silent where the others act.

- **The close queue never re-reads a queued close against the rows open now.**
  `adaptive_apex/governance/close_queue.py`, `tick`: *"then start the oldest QUEUED ones up to `cap`"*. Nothing
  between submit and start reads the register.
- **The dispatcher reads an OPEN hand as held, whatever its close and rows say.**
  `adaptive_apex/governance/dispatcher.py`, `pick_next`: `skipped.append((key, f"OPEN to {held[key]}"))`. Here
  `held` is every cluster whose last hand reads OPEN (`read_world`:
  `held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}`).
- **A batch is drafted by hand.** `dispatcher.write_batch` takes `clusters: Sequence[str]` as given. No tool
  proposes the list or names what it leaves out.

**The steps that answered.**

- **Step 2, the docstrings.** `hand_busy` reads an ACTIVE close as freeing the session: *"None when OPEN hand `a`
  has a close of its own QUEUED, RUNNING or CLOSED"*. The session is free, and the cluster stays held.
- **Step 4, who consumes.** `assignments.hand` refuses a second hand: *"is OPEN to {cur.session} ...; close it
  first, with a reason"*. So the reopened rows can be handed to nobody until the hand is released or closed.
- **Step 5, the store.** See "Measured on this tree" below.
- **Clause (a).** The close record says "waiting to verify a finished build". The register says "rows open on this
  cluster". Both are right about their own facts. That contradiction is the finding.

## Differential

1. **G1, a close-queue gap only.** The close runs and fails R. The cost is the run slot, and the owner learns it
   from the red. *Separating evidence:* the hand stays OPEN until the red comes back, which takes days at about 2
   closes a day (vault CL-1001). Meanwhile no one is handed the rows. So the runner check alone leaves the dispatch
   half open.
2. **G2, a dispatch gap only.** The cluster is invisible to dispatch. *Separating evidence:* if dispatch alone
   were fixed, the stale close would still burn a slot on a certain R failure. Measured: 16 of 99 active closes
   (below).
3. **G3, a register gap.** The door should refuse to join a row to a cluster with a queued close. *Separating
   evidence:* the door is the ONE intake (W5), and a fault belongs where its mechanism is. Refusing it there would
   misfile faults to dodge a queue state, so this is not the gap.

The gap is **G1 and G2 together**: one fact, that a cluster is reopened while its close waits, has two consumers
(the runner and the dispatcher), and neither reads it.

## Gap (R3)

**What is missing:**

- a reading of an OPEN hand against its OWN closes AND the cluster's open rows now;
- the runner acting on that reading;
- a draft batch built from the register that names every exclusion.

**What the system does today in its absence:**

- the stale close runs and fails R;
- the cluster is skipped as "OPEN to X" while its owner reads free;
- the coordinator's hand-made batch drops it.

On 2026-11-30 the assistant's draft offered 9 clusters to 15 free builders (vault CL-1001).

**What the mechanism does that the check does not require.** No check exists, so there is nothing to scope to.
The build reads every OPEN hand into one of five states (REOPENED, CLOSING, IN_PROGRESS, CLOSE_OWED, UNREAD), not
just the reopened one. It also tells a "close owed" hand (every row folded, no close) apart from "in progress",
which the bare OPEN never could.

## Classification

No money, no venue order, no universe or compliance change, and no §51/§46.3 amendment. No append-only file is
rewritten: the close record gains two new event kinds, appended. Nothing is sent outside.

One new number is in the runner's path: `STALE_CHECK_S`, chosen a priori with the reasoning at its definition.
It paces a re-read and decides no verdict.

**Not mine to decide:** cancelling a queued close and releasing a hand both end another session's standing act.
Whose act that is, and whether the runner may do it, is the open choice **R-CL1001-1** (below). The build
**skips** a stale close and never cancels one, which is reversible and needs no authority.

## Pre-mortem (of the proposed fix)

Assume it failed within a month. Why?

1. **The skip starves a close forever.** That happens if a row is open on the cluster for reasons the owner will
   never fold, for example a ruling-held row. *Guard:* the `staled` row names the rows on the record. The
   dispatcher's REOPENED words name the close and the route back. The close is not lost, only parked.
2. **The register read is wrong.** The working copy and HEAD disagree, or the read fails, and a close is skipped
   for a row that is really folded. *Guard:* the read is the dispatcher's own (`open_rows_now`, both copies
   unioned, None when either is unread), and unread is never stale.
3. **The runner stops with stale closes still queued and nobody restarts it.** *Guard:* every `close_queue.py`
   command but `cancel` starts a runner when work waits (module docstring), and the start hook prints the close
   queue each session.
4. **The read slows the runner.** Each read takes 6-12 s (measured). *Guard:* it is cached for `STALE_CHECK_S` and
   asked only when a slot is free and a close's turn comes.
5. **The draft is read as an approval.** *Guard:* it prints "DRAFT BATCH (not approved ...)". `write_batch` still
   takes Hussain's quote, and the dispatcher still hands only inside an approved batch (R-CL658-1).

## Research (graded)

Question: what does a queue do with a queued verification job whose input changed? And does the work go back to
its owner or to a pool? The sources were read through the research leg, 2026-11-30, full text as extracted.

| Grade | Source | Quote | Scope |
|---|---|---|---|
| B | Zuul, pipeline configuration (the Zuul project describing its own free tool, promoted by the OpenInfra Foundation). zuul-ci.org/docs/zuul/latest/config/pipeline.html | `dequeue-on-new-patchset` (default true): *"if a new patchset is uploaded to a change that is in a pipeline,"* ... *"the existing entry in the pipeline will be removed (with jobs canceled,"* ... *"To suppress this behavior (and allow jobs to continue running), set this to `false`."* | Changed input: the default is CANCEL, and running stale is an opt-out. No figures, and no reason given. |
| B | Zuul, "Project Gating". zuul-ci.org/docs/zuul/latest/gating.html | *"Any changes beyond this number are held in the queue without running jobs."* and *"Zuul will report its failure and drop C from the queue, keeping D and E"* | Holding is done for CAPACITY, not consistency. A dropped change is reported to its author. |
| B | GitHub, "Managing a merge queue" (GitHub sells the merge queue in paid plans). docs.github.com/.../managing-a-merge-queue | *"the pull request will be removed from the queue."* *"The pull request timeline will display the reason why the pull request was removed from the queue."* | Work goes back to its OWNER's timeline with a reason. No shared pool. |
| B | GitHub, `merge_group` webhook. docs.github.com/en/webhooks/webhook-events-and-payloads#merge_group | *"any group containing that pull request is also destroyed."* ... *"invalidated by an earlier queue entry being dequeued (invalidated)."* You *"may want to cancel any checks that are running on the head SHA"* | An invalidated group is destroyed. Cancelling the CI run is left to the CI owner. |
| B, **argues the other way** | Juloori et al., "CI at Scale: Lean, Green, and Fast", arXiv 2501.03440v2 (Uber describing its own SubmitQueue; sells nothing). arxiv.org/html/2501.03440v2 | *"A significant number of builds are prematurely aborted, with an estimated 40-65% of builds being affected"* ... *"which in turn leads to the need for scheduling additional builds"* | Aborts are WASTE that has to be rescheduled. These are priority-driven aborts, not stale-input ones. |
| — | Ananthanarayanan et al., "Keeping Master Green at Scale", EuroSys 2019 | the ACM copy returned 403, the blog link 404, and the PDF exceeds the fetch limit | **NOT USED** (not read). |
| — | Memon et al., "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017 | the PDFs' text could not be extracted | **NOT USED** (not read). |

There is no grade-A source; both peer-reviewed papers went unread. Nothing is decided on these sources. They shape
the open choice:

- every source runs NO stale job;
- the two queue systems cancel it (Zuul by default) or destroy its group (GitHub), and send the work back to its
  OWNER with a reason;
- none describes a shared pool;
- none holds a stale job queued until its input is consistent again.

The build's skip is that last, unsourced option. It was chosen because it is the one act that needs no authority,
not because the literature favours it.

## Reconciliation

- **Code.** It runs the stale close and reads the hand as held. Above.
- **Vault.** The vault intended a queued close to free the SESSION (CL-572, the queue event frees a session). It
  never said what frees the CLUSTER's new rows. That is an unbuilt intent, not a stale document.
- **Ledger.** It records a cancel of a queued close whose cluster gained rows: F160's -77, *"cancelled with its
  reason, because it would have read the new rows unfolded"* (MILESTONE_LEDGER.md, line 99111). And Hussain
  approved cancelling the 26 stale closes on 2026-11-30 (relayed by amos-assistant). Both are ONE-TIME acts with
  his word, not a standing rule letting the runner cancel.
- **Research.** It agrees with the ledger: cancel, back to the owner.
- **The disagreement and why.** The code's present default (run it anyway) is the one option every source
  rejects. The build moves to skip, and leaves cancel and the destination of the work to R-CL1001-1.

## Measured on this tree

Derived from data: the live close queue `data/governance/close_queue.jsonl` (`close_queue.fold`), the board
(`assignments.fold`), and the register's open rows (`fold_clusters.open_rows`, wt-A2's committed cluster table).
Script: `research/measure_cl1001_stale_closes.py` (reads only).

- **2026-11-30 ~13:50Z, before the cancels:** 99 active closes (97 QUEUED, 2 RUNNING). **16** were on clusters
  with open rows now (F35, F72, F140, F232, F74, F118, F241, F238, F235, F246, F230, F251, F94, F27, F244, and F32
  -255, whose hand reads CLOSED). The vault row's 26 of 28 counts rows CL-994 to CL-999, which were not yet
  committed in this tree. Same mechanism, read at a later register.
- **2026-11-30 15:42Z, after Hussain's cancel of the 26:** 83 active closes (81 QUEUED, 2 RUNNING), **0** stale.
- **`dispatcher.open_rows_now()`:** 5.8 s, then 12.2 s, on the live vault. This is the basis of `STALE_CHECK_S`'s
  caching.
- **`tools/dispatch.py batch propose`, live, after the cancels:** 44 available (22 BUILD, 22 RESEARCH, 0
  REOPENED), 26 excluded each with its reason, 169 finished. Released clusters such as F35, F140 and F118 now read
  BUILD. The exclusions distinguish "in progress" from "researched, waits only on" and "POOLED".

## Simulation

**Simulation leg (planted run):** tests/test_cl1001_stale_close.py

None is owed: no figure, threshold or policy that decides a verdict moves (drill step 13).

`STALE_CHECK_S` paces a re-read. A close skipped is started at the next read after its rows fold, at most 1,800 s
late against a wait measured in days. The plants and twins below are the mechanism's own proof.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable. No
  statistical claim.
- **A settled ruling it re-opens:**
  - CL-572: the queue event frees the session. Unchanged: `hand_busy` is untouched.
  - R-CL658-1: the dispatcher hands only inside an approved batch, and the batch is written by amos-assistant.
    Unchanged: the draft writes nothing, and `pick_next` still hands nothing REOPENED, because the board refuses a
    second hand.
  - Hussain's cancel of the 26: kept as a one-time act. The runner does not cancel.
- **An existing module it duplicates:** none.
  - `fold_clusters --status` lists open rows but reads no close.
  - `dispatcher.building` reads closes but no rows.
  - `held_reading` is built on `closes_of` (CL-668) and `hand_busy`, never a copy of them.
  - `propose_batch` reads `waves_view`'s output.

## Plants and twins

`tests/test_cl1001_stale_close.py`, 14 tests. On HEAD, before the build, 13 FAIL (the new seams are absent). The
one that passes on both is the twin "without a reading the tick is the tick it always was". On the build, all 14
pass.

**Plants:**
- a stale queued close is skipped, named by a `staled` row, never canceled;
- an OPEN hand with a queued close and open rows reads REOPENED;
- the draft offers a REOPENED cluster and names every exclusion.

**Twins:**
- no open row, the close starts;
- an unread register is never stale;
- CLOSING, IN_PROGRESS, CLOSE_OWED and UNREAD are told apart, and another hand's close is not this hand's;
- with no open hand, the draft is the waves alone;
- without `held_why`, `pick_next` reads "OPEN to X" as before.

## The open choice: R-CL1001-1 (to Hussain, through amos-assistant)

Three questions remain, and each is his to rule:

1. **Who may cancel a stale queued close?** The runner automatically, the assistant on the `staled` row, or only
   on his word each time (as on 2026-11-30)?
2. **When a close is cancelled, is the hand RELEASED to the pool, or kept by its owner?** The sources send the
   work back to its owner; the 2026-11-30 measurement had 15 builders idle against owners holding several clusters.
3. **Is skipping the standing default meanwhile?** As built, yes.

Until he rules, the build skips and names. A cancel or release stays an act by hand, as today.

**Agreement:** The code, the ledger and the research agree on two points: a queued close whose cluster has
reopened must not run stale, and the reopened rows must be visible to the dispatcher. The build does both by
skipping, reading each hand against its own closes and rows, and drafting the batch with its exclusions named.
They DISAGREE on the act that ends the stale close. The research and the ledger's two precedents cancel it, and the
research returns the work to its owner. The build does neither: it is not authorised, and the 15 idle builders
argue for a pool, which no source describes. That disagreement is R-CL1001-1.
