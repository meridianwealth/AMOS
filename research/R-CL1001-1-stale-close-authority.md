# R-CL1001-1: who ends a stale queued close, and where its hand goes

F265-QUEUED-CLOSE-REOPEN-ROUTE, row CL-1001. Session A2, worktree wt-A2, 2026-11-30.

The build is 967b1dfe (ledger addendum 1455). It skips a stale close and never cancels one, PROVISIONALLY. The
assistant relayed that Hussain's cancel of the 26 stale closes today was *"a one-time act on that batch. It is not a
standing rule"*. So both questions are open, and this note runs the four steps on them before the ask. The build's
own note is `research/R-CL1001-queued-close-reopen.md`.

## 1. The question

**The row, with file and quote.**
* A row that joins a cluster whose close is QUEUED leaves that close certain to fail R. Since 967b1dfe,
  `close_queue.tick` *"SKIPPED, not started and not canceled"* such a close.
* The hand stays OPEN, so `assignments.hand` refuses anyone else: *"is OPEN to {cur.session} ...; close it first,
  with a reason"*.
* The owner reads FREE, because `dispatcher.hand_busy` returns None while a close of its own is active.
* So the reopened rows are visible (`held_reading` says REOPENED), but nobody is handed them until someone cancels
  the close AND releases or keeps the hand.

**The questions.**
- **(a)** Whose act is the cancel of a stale queued close?
- **(b)** After the cancel, does the hand go back to the pool (any free session, via the batch) or stay with its
  owner?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The stores.** All three are live and read-only, as of 2026-11-30 about 17:10Z:
- `data/governance/close_queue.jsonl` (`close_queue.fold`);
- the board (`assignments.fold`);
- the ledger.

**Measured (derived from data):**
- **Queue wait.** For closes submitted since 2026-11-16, the time from submit to first start is: n = 61, median
  **84.0 h**, p90 267.8 h, max 296.6 h. Finished runs per day over 11-21..11-30: 5, 4, 4, 3, 1, 4, 1, 1, 2, 4.
- **Outcomes since 11-16.** 49 NOT_CLOSED, 24 DIED, 11 CLOSED. **7** of the 49 NOT_CLOSED carried `BAD R`, and
  those runs used 7.4 slot-hours.
- **Stale closes.** 16 of 99 active before the cancel (addendum 1455), 0 of 83 after.
- **Today's 26 cancels.** All 26 were by amos-assistant, with the reason *"stale: rows reopened after submit; cancel
  approved by Hussain 2026-11-30"*.
  - All 26 hands were then RELEASED (`closed` with `release`).
  - **10** were handed again the same day: **4 to the same owner, 6 to another session** (F10 A8→A3, F43 A1→A8,
    F235 A12→A11, F91 A2→A14, F204 A9→A6, F46 A4→A11). **16** are still released.
- **OPEN hands per session now.** A4 15, A3 10, A5 10, A6 10, A10 8, A2 8, A8 7, A7 6, A14 6, A1 5, and 1-3 for the
  others. Most are hands with a close submitted. The vault row records 15 builders idle against 9 offered
  clusters on 2026-11-30.
- **Precedent.** F160's queued close -77 was cancelled by its OWNER's session when new rows were logged into F160
  with Hussain's go (ledger, addendum 1169: *"F160's queued close F160-20261112T130054Z-77 was cancelled with its
  reason, because it would have read the new rows unfolded"*).

### (a) Whose act is the cancel?

**A0. Nobody: the skip stands forever (as built).**
- *Breaks:* the rows stay unbuildable. The hand is OPEN, so no one else can be handed it, and the owner reads free
  and is handed other work.
- Measured: before the 26 cancels, 16 clusters were in this state. The skip saves the 7.4 slot-hours, but not the
  rows.
- **Fails alone.**

**A1. Hussain, each time (the state before today, and today's act).**
- *Breaks:* each stale close is an ask of his. About 16-26 arose over about 13 days (closes pinned 11-17..11-29),
  which is 1-2 a day.
- His word today was one act on 26.
- It does not fail on correctness. It fails on his attention, the estate's scarcest input (addendum 1134).

**A2. The owner cancels its own stale close.**
- *Breaks:* the owner may be gone, cleared, or deep in another hand. A close is submitted so that the session can
  clear (ROUTE_LINE: *"It returns at once, and the session may clear"*). Measured: 16 of today's 26 hands have no
  one on them yet.
- It works where the owner is live, which is the F160 precedent.

**A3. The assistant cancels on the `staled` row.**
- *Breaks:* it cancels another session's standing act. Is that reversible? Yes, the owner can resubmit. But the
  close loses its place, and the median wait is 84 h.
- It acts on one register reading. A row open only in the working copy (CL-890's disputed cells) could cancel a
  sound close.

**A4. The runner cancels automatically.**
- *Breaks:* all of A3's, with no one looking.
- It also writes a cancel inside a pass that must never stop a close (`run_runner`: *"never stops a close"*).

### (b) Where does the hand go?

**B1. Back to the pool (release).**
- *Breaks:* the new holder lacks the owner's context. The research record carries some of it (CL-682), but not
  all.
- It is the act the assistant chose today (26 of 26 released), and when re-handed, 6 of 10 went elsewhere.

**B2. Kept by the owner.**
- *Breaks:* one hand per context (CL-692) puts the reopened rows behind whatever the owner holds.
- Measured: owners hold up to 15 OPEN hands. Today the assistant gave 6 of 10 re-hands to someone else.

**B3. Kept while the owner is free, else to the pool** (a step-3 candidate).
- Not broken alone yet. It needs a reading of "free" that `dispatcher.freedom` already provides.

**Step 1 finding.** No single (a) option is clean.
- A0 strands the rows.
- A1 spends his attention.
- A2 fails when the owner is gone.
- A3 and A4 cost the close's place in an 84-hour queue on one register reading.

For (b), the record already shows B1 in use (26 of 26) and the pool picking another session more often than not
(6 of 10).

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

Sources were read on 2026-11-30, through the research leg and a page fetch, as full text. Where a sentence runs
on, it is quoted up to the cut and the rest is given in the scope column.

| Grade | Source | Quote | Scope, and the break it bears on |
|---|---|---|---|
| B | Slurm, `scancel` manual (SchedMD sells Slurm support). slurm.schedmd.com/scancel.html | DESCRIPTION: *"A job or job step can only be signaled by the owner of that job or user root."* AUTHORIZATION: *"When using SlurmDBD, users who have an AdminLevel defined (Operator or Admin) and users who are account coordinators are given the authority"* (to invoke scancel on other users' jobs). | **(a):** cancelling another's queued job is the OWNER's act or a named administrator's, never a peer's. This supports A2 (owner) and A1 (an administrator), and argues against A3 unless the assistant is named an operator. |
| B | HTCondor, `condor_rm` manual (the HTCondor project, University of Wisconsin; free, with paid support through partners). htcondor.readthedocs.io/en/latest/man-pages/condor_rm.html | Description: *"For any given job, only the owner of the job or one of the queue super users"* (defined by QUEUE_SUPER_USERS) *"can remove the job."* | **(a):** the same split. A super user is a role named in configuration, which is the shape of a standing rule letting a named session cancel. |
| B | Zuul, pipeline configuration (the Zuul project describing its own free tool, promoted by the OpenInfra Foundation). zuul-ci.org/docs/zuul/latest/config/pipeline.html | `dequeue-on-new-patchset` (default true): *"if a new patchset is uploaded to a change that is in a pipeline,"* ... *"the existing entry in the pipeline will be removed (with jobs canceled,"* ... *"To suppress this behavior (and allow jobs to continue running), set this to `false`."* | **(a), against A0:** the system itself removes a queue entry whose input changed, as a CONFIGURED default (A4's shape, set by the operator, not decided per case). The trigger is the owner's own new upload, not someone else's row. |
| B | GitHub, "Managing a merge queue" (GitHub sells the merge queue in paid plans). docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue | *"the pull request will be removed from the queue."* *"The pull request timeline will display the reason why the pull request was removed from the queue."* | **(b):** removed work goes back to its OWNER with a reason (B2's shape). There is no shared pool in this model: one author owns a pull request. |
| B, **argues the other way** | Juloori et al., "CI at Scale: Lean, Green, and Fast", arXiv 2501.03440v2 (Uber describing its own SubmitQueue). arxiv.org/html/2501.03440v2 | *"A significant number of builds are prematurely aborted, with an estimated 40-65% of builds being affected"* ... *"which in turn leads to the need for scheduling additional builds"* | **(a), against A3 and A4:** an abort costs a rescheduled run. Ours costs the close's place in an 84-hour median queue (step 1). Its aborts are priority-driven, not stale-input ones. |
| — | Ananthanarayanan et al., EuroSys 2019; Memon et al., ICSE-SEIP 2017 | not read: one copy refused (403), one link was dead (404), and the text could not be extracted | **NOT USED.** |

**What the sources settle and what they do not.**
- **(a)** Every scheduler names the OWNER or a NAMED administrator role as who may cancel another's queued job. Zuul
  shows an operator-configured automatic cancel, but only on the owner's own new input. None lets an unnamed peer
  cancel.
- **(b)** The only source with an owner model (GitHub) returns the work to its owner. No source has a shared pool,
  because none has our one-hand-per-context limit. The pool is our own shape, so the sources neither support nor
  refute it.
- There is no grade A. Nothing is decided on these sources; they shape step 3.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**One more measurement, taken for this step** (derived from data, the live board and close queue, `dispatcher.busy_hands`, 2026-11-30 about 17:20Z): **14 of the 15** A-sessions holding an OPEN hand are BUSY, meaning they hold a hand that is still their work.

So "kept by its owner" (B2) almost always means *behind the owner's current build*. Where the owner is free, B2 costs nothing and keeps the context.

**The refinements, each answering a step 1 break:**

1. **R1, no cancel when the owner can build at once.**
   - The skip (967b1dfe) already keeps the close's place.
   - If the owner is FREE when its close goes stale, the owner keeps the hand and builds the rows. The close stays queued and starts in its place once they fold. No cancel, so no authority is needed and no place is lost (A0's break is gone, because someone builds).
   - Build owed: `hand_busy` reads a REOPENED hand as the owner's work, so the dispatcher does not hand that owner another cluster meanwhile.
2. **R2, a named role for the other case, as in Slurm and HTCondor.**
   - Where the owner is busy, the stale close is cancelled and the hand released to the pool by a NAMED operator: amos-assistant, as Hussain names it, never a peer. The assistant already writes the batches (R-CL658-1).
   - The cancel's reason names the `staled` rows.
3. **R3, the place is kept across the hand-over.**
   - The successor hand's close is ordered by the cancelled close's submit time, not its own. That makes the cancel cost no queue place.
   - Today the 26 lost a median of 84 h each in queue terms.
   - Build owed: `submit` records `place_of` (the cancelled close's id), and `tick` orders by the inherited time.
4. **R4, a register disagreement never triggers R2.** A `staled` row whose rows read open in only ONE of the register's two copies (CL-890) is named and skipped, never cancelled. The same rule as the dispatcher's DISPUTED.

**The options put to Hussain:**

| | (a) who ends the stale close | (b) where the hand goes | what it costs |
|---|---|---|---|
| **A (recommended)** | the owner, by building, when free (no cancel); else amos-assistant as the NAMED operator cancels, with R3 and R4 | owner if free, else the pool | two builds (the REOPENED hand_busy reading, and R3's kept place); one standing naming of the assistant |
| B | amos-assistant always cancels on `staled` (today's act made standing) | the pool | the owner's context is lost even when it is free; the place is lost unless R3 is built too |
| C | Hussain each time (no standing rule; the skip stands meanwhile) | as he says each time | his attention, 1-2 asks a day at the recent rate |
| D | the runner cancels automatically | the pool | all of B's costs, unseen, and a cancel on one register reading |

**Recommendation: A.**
- It is the only option where nobody's standing act is ended while its owner could finish it (Slurm, HTCondor: owner first).
- Where a cancel is needed, it is done by one named role (their administrator or super-user shape).
- It loses no queue place.
- It never cancels on a disputed register.

B is the closest alternative, and it is A without the owner-first branch and without R3. Step 4 tests whether A beats B on the stores' own figures.

**Four-step: step 4 of 4**

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be `scripts/mc_cl1001_stale_close_policy.py`, committed
alone after this section. It is pure simulation: it reads no store, prints to stdout only and writes no file.

**Simulation leg:** scripts/mc_cl1001_stale_close_policy.py

**THE WORLD.** Each figure's grade is given: D = derived from our stores (step 1 and step 3), E = chosen a priori,
with the reason.

* **Stale events.** They arrive as a Poisson process at **1.5 a day**, over **60 days** per world.
  - D: 16 to 26 arose over the 13 days of pins, 2026-11-17 to 11-29.
* **Owner availability.** The owner is FREE at the stale moment with probability **1/15**. Otherwise it is busy for
  a further Exp(mean **48 h**).
  - D for the 1/15 (step 3: 14 of 15 busy).
  - E for the 48 h: about two working sessions. Swept over {24, 48, 96}.
* **Pool pickup.** A released cluster is handed after Exp(mean **12 h**).
  - E: the batch is re-drafted daily, now by `batch propose`, and 15 builders were idle on 11-30. Swept over
    {6, 12, 48}.
* **Reaction times.**
  - amos-assistant: Exp(mean **2 h**). E: it is woken by the close queue.
  - Hussain: Exp(mean **24 h**). E: one sitting a day. Swept over {8, 24, 72}.
  - The runner: **0.5 h**. That is `STALE_CHECK_S`.
* **Building the reopened rows: 8 h.** E: one build.
* **Queue place.**
  - The original close would start at T0 = stale time + Wq. Wq is lognormal with median **84 h** and p90
    **268 h**, so sigma = ln(268/84) / 1.2816. D: step 1, n = 61.
  - A close that KEEPS its place starts at max(ready, T0).
  - A close that is cancelled and resubmitted WITHOUT R3 starts at ready + a fresh Wq.
* **Disputed readings.** A fraction **δ = 0.05** of stale readings are register disagreements: the rows are
  really folded (CL-890).
  - E: the dispatcher names such rows as they arise. Swept over {0, 0.05, 0.2}.
  - A disputed close that is cancelled is a **WRONG CANCEL**. It loses its place, and its hand goes to the pool for
    nothing.

**THE POLICIES (step 3):**
* **S**, the skip alone: the owner builds when its busy time ends, and the close keeps its place.
* **A**:
  - owner free: it builds now and the close keeps its place;
  - owner busy, not disputed: the assistant cancels and releases, pool pickup, build, and the close keeps its
    place (R3);
  - disputed: never cancelled; the close starts at T0 (R4).
* **B**: the assistant always cancels and releases, then pool pickup and build, with a fresh Wq.
* **B+R3**: B with the place kept, which isolates R1 and R4.
* **C**: Hussain cancels and releases, then pool and build, with a fresh Wq. Every event is one ask.
* **D**: the runner cancels at 0.5 h and releases, then pool and build, with a fresh Wq.

**METRICS, per stale event:**
* **M1:** hours from stale to the start of building the rows (non-disputed events only).
* **M2:** hours by which the cluster's close starts later than T0.
* **M3:** wrong cancels.
* **M4:** asks of Hussain.

**CRITERIA**, fixed now. Each must hold at EVERY sweep point (each swept figure varied alone, the others at base)
and on BOTH seeds. The 2 h tolerance is E: a quarter of one build, so anything smaller is immaterial against a
day-scale queue.
* **C1:** A's median M1 is at most B's median M1 + 2 h. Owner-first must not slow the rows.
* **C2:** A's mean M2 is below B's mean M2. A must cost the queue less than B.
* **C3:** A's mean M2 is at most (B+R3)'s mean M2 + 2 h. The owner-first branch must not cost the close.
* **C4:** A's M3 is 0. B's and D's M3 are above 0 wherever δ > 0.
* **C5:** A's M4 is 0. C's M4 equals the number of its events.

**The recommendation stands if C1-C5 all hold.** If C1 or C3 fails, the owner-first branch is dropped and the ask
becomes B+R3 (a fourth option, recommended in its place). If C2 fails, R3 does not pay, and the ask says so.

**PLANTS (must hold before scoring):**
* **P1, twin:** δ = 0 and every owner free (p = 1). A and S give identical M1 and M2, and A's M3 is 0.
* **P2:** δ = 1. A's M3 is 0, and B's M3 equals B's event count.
* **P3:** Wq = 0 (no queue). B+R3 and B give identical M2.

**SEEDS:** fixed 1001 and 20261130, 200 worlds each. A fresh seed can be given with `--seed`.

## 6. Step 4 — results

The gate is `scripts/mc_cl1001_stale_close_policy.py` (4e872366), committed alone after the pre-registration
(7faaf406). It was compiled, never run, before commit. Run once at the fixed seeds 1001 and 20261130, 200 worlds
each: **GREEN**.
* Plants P1, P2 and P3 hold on both seeds.
* C1-C5 hold at every sweep point on both seeds.
* Nothing was re-run or amended.

**Base point, seed 1001.** M1 is the median hours to start building the rows. M2 is the mean hours the close
starts later than its place. M3 is wrong cancels. M4 is asks of Hussain. Out of 18,087 events:

| policy | M1 | M2 | M3 | M4 |
|---|---|---|---|---|
| S, skip alone | 29.3 | 11.6 | 0 | 0 |
| **A, recommended** | **9.6** | **0.8** | **0** | **0** |
| B | 10.5 | 22.9 | 889 | 0 |
| B+R3 | 10.5 | 0.9 | 889 | 0 |
| C, Hussain each time | 29.1 | 44.4 | 889 | 18,087 |
| D, the runner | 8.8 | 21.4 | 889 | 0 |

**Read against the criteria.**
* **C1 (A's M1 within 2 h of B's) holds everywhere.** A is faster than B, because a free owner starts at once.
* **C2 (A's M2 below B's) holds everywhere.** At base, 0.8 h against 22.9 h: R3's kept place is what pays.
* **C3 (A within 2 h of B+R3) holds.** The owner-first branch costs the close nothing: 0.8 against 0.9.
* **C4 holds.** A makes 0 wrong cancels at every point. B and D make 889 at δ 0.05, and 3,572 at δ 0.2.
* **C5 holds.** A asks him nothing, and C asks him once per stale event.

**Where the record must not overclaim.**
1. **D's M1 is the lowest** (8.8 against A's 9.6). D reacts in 0.5 h, where the assistant takes about 2 h. That gap
   is under the 2 h tolerance and is immaterial. D pays for it with every wrong cancel and every lost place.
2. **At a slow pool (pool = 48 h), S's M1 beats A's** (29.3 against 32.0). When handing out from the pool is slower
   than the owner's own remaining build, waiting for the owner is quicker. No criterion covered this, and it is
   recorded, not scored. It argues for keeping the batch re-drafted promptly (`batch propose` now exists).
3. **Every figure in the world except the queue wait and the owner-free share is grade E** (a priori). The sweeps
   bound them, but measure none of them.
4. **A's advantage over B rests mostly on R3 (the kept place) and R4 (no cancel on a disputed register).** Both
   are builds owed, so A's numbers hold only once they are built.

**The ask, as it goes to Hussain (R-CL1001-1).**

The options:
* **A (recommended):**
  - when a queued close goes stale and its owner is free, the owner keeps the hand and builds the rows, and the
    close keeps its place with no cancel;
  - when the owner is busy, amos-assistant, NAMED by him as the close queue's operator, cancels the close and
    releases the hand to the pool, citing the `staled` rows;
  - the successor's close keeps the cancelled close's queue place (R3);
  - a reading the register's two copies disagree on is never cancelled (R4).
* **B:** the assistant always cancels and releases (today's act, made standing).
* **C:** he decides each time.
* **D:** the runner cancels automatically.

The build owed under A has three parts:
* `hand_busy` reads a REOPENED hand as the owner's work;
* R3's kept place in `submit` and `tick`;
* R4's disputed check before any cancel.

Until he rules, the skip stands PROVISIONALLY (967b1dfe), and a cancel or release stays an act done by hand.

## 7. Option A built PROVISIONAL (2026-12-01, A2)

*Dated addition, 2026-12-01.* R-CL1001-1 is still unruled. On Hussain's new standing rule, relayed by amos-assistant
("a ruling never parks a build; build the recommendation PROVISIONAL"), option A's three owed pieces are built
PROVISIONAL under F265, on base 37bac51b.

**What was built.**
* **R1, owner-first.** `dispatcher.hand_busy` reads an OPEN hand whose own active close the runner STALED
  (`Job.stale`) as still the owner's work, with words naming the close and its rows. `freedom`, `busy_hands`,
  `assignments.hand`'s one-hand refusal and `extra_hands` all read it. `close_standing` reads the old close-state
  reading (`_hand_busy_by_closes`), so the start lines still name the joined rows.
* **R3, the kept place.** `close_queue.kept_place`: a submit for a cluster whose NEWEST close was CANCELED while
  stale records `place_of`, once. `place_t` follows the chain, and `tick` orders QUEUED closes by it.
* **R4, no cancel on a disputed register.** `close_queue.cancel` and `cancel_refusal`: a stale cancel (staled by the
  runner, or with rows open now) is refused when the register's two copies could not be read, when they disagree on
  the cluster's rows (CL-890's `by_cluster`), or when the rows have since been folded. The cancel row carries
  `stale`, which is what R3 reads. `tools/close_queue.py cancel` reads both copies once (`_cancel_reading`).

**What the mechanism does that the checks do not require (R3 of CLAUDE.md).** The plants check one stale close.
The build also covers:
* a chain of kept places (`place_t`);
* a cancel the runner never staled, when the cancel's own reading finds the rows open;
* a place passed on once only;
* the reworded route (`REOPEN_ROUTE`) that every REOPENED skip and proposal line carries.

**Plants** (`tests/test_cl1001_stale_close.py`, 14 before, 23 after):
* On HEAD 37bac51b, the 6 plants were RED and the twins GREEN.
* One twin, `close_standing`, first failed on HEAD on a test stand-in that lacked `all_rows`. The stand-in was
  fixed, not the code.
* With the build: 23 passed.

**Measured on the live stores** (`research/measure_cl1001_1_option_a.py`, reads only, 2026-12-01 about 12:00Z):
* The close queue holds 379 closes, 88 active, and **0 active closes are staled**. So R1 flips no session from
  free to busy today, and `extra_hands` is unchanged (A5, A8 before and after).
* **1** close on record was cancelled while stale: F22-20261118T182311Z-262 (A5). amos-assistant cancelled it on
  2026-12-01 on Hussain's "cancel the stale closes", because CL-1010 joined F22 after the close was queued.
* Under R3, A5's resubmit of F22 keeps that close's place of 2026-11-18. This is option A's owner-first case, and
  it is exercised on the record.

**Break-test, the seven items.**
* **Reused holdout, hindsight labels, small N per cell:** not applicable to a queue policy. The MC world's grades
  stand as stated in section 6 (all E except the queue wait and the owner-free share).
* **Uncounted trials:** one pre-registered gate run, nothing re-run.
* **Cost differences:** none; no money or venue is touched.
* **A settled ruling it re-opens:**
  - R1 tightens CL-730 / R-CL667-1 (one hand per session) rather than re-opening it.
  - R4 reuses CL-890's DISPUTED rule.
  - Addendum 773's owner-only submit is unchanged: the successor submits its own close.
  - **Queue order is no longer pure submit order.** No ruling sets that order. It is R3's own content, so it is
    PROVISIONAL with A.
* **An existing module it duplicates:** none. The cancel extends `cmd_cancel`. The reading reuses `copies_view`,
  `open_rows` and `open_in`. No new store is added.

**Breaks found, and kept as stated limits:**
1. **A kept place has no expiry.** A successor submitted weeks after the cancel still jumps every close queued
   since. That is R3's intent (the MC's M2), but it is unbounded. Bounding it would be a NEW NUMBER in a decision
   path, so it is left for the ruling.
2. **A cancel of a staled close whose rows were folded within the runner's 30-minute window is refused.** The
   operator waits for `unstaled`. This is a deliberate fail-safe.
3. **Nothing enforces who cancels.** Option A names amos-assistant as the operator. The tool records `--by` and
   does not check it, as before: the naming is a standing act of Hussain's, not code.
4. **`propose_batch` still offers a REOPENED cluster as AVAILABLE.** Under A, it goes to the pool only after the
   cancel and release. Its words now say so, and the offer itself is unchanged.
5. **None of this is live until a release is adopted (CL-244).** The runner and the dispatcher run from
   `releases\current`.

**Agreement:**
* The code, the vault and the research agree that a stale close is skipped, never started.
* They disagree only on who ends it, which is the open ruling. The build takes A and marks it PROVISIONAL.
* If Hussain rules B, C or D, R1 and R3 come out, and R4 stays as the cancel's safety under any option.
