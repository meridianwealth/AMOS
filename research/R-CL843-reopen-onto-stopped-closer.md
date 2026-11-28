# R-CL843 — who receives a reopen when the closer no longer runs (the four steps)

F91-SESSION-ACCOUNTABILITY, row CL-843. Session A2, worktree wt-A2, opened 2026-11-18.
Base: `research/R-CL818-826-843-dead-holders-and-move-correction.md` (124010c6): its Route,
Differential 2, Gap, Classification and Pre-mortem for CL-843 stand and are not repeated here.
CL-818's reading (`health/assignment_health.stopped_holder_findings`, 6163cc29, addendum 1312) is
built and folded, so every option below can rest on a reading that already runs.

The four steps, in strict order, one commit each (Hussain via amos-assistant, 2026-11-18):
(1) break EVERY option alone, measured on our stores; (2) graded sources, quoted from full text;
(3) refine and recommend; (4) pre-register, then simulate.

## STEP 1 — each option broken alone, on our stores

Measured by `research/measure_cl843_reopen_options.py` (read-only), run 2026-11-18 at about ~~17:45Z~~
17:24Z (dated correction 2026-11-18, step 2: the builder log's progress row for step 1 reads
17:26:32Z, so the run cannot have been later; the time was written without checking the clock)
on the live board (`data/governance/assignments/assignments.jsonl`, 1,459 events), the activity
records `stall_reader.load` reads (commits since 2026-10-01, builder progress, close queue), and the
session registry folder as it is now. Derived from data, those stores named.

### The options

- **(i) Status quo.** The nightly reopens onto the closer whatever the closer's state;
  CL-818 names it STOPPED_HOLDER in shadow, nothing acts.
- **(ii) Reopen, then release.** In the same nightly run, when CL-818's guarded reading says the
  closer is not running, the reopen is followed by `assignments.release` (CL-756), its `why` naming
  the reading. Two existing verbs, composed.
- **(iii) Reopen onto nobody.** A new `reopened` shape with no session.
- **(E) Leases** (Gray and Cheriton 1989, held as E in the base note). Every hand expires unless
  the holder's activity renews it.

### What the stores show (shared by every option)

**A. The 63 reopens on the board, 2026-10-03 to 2026-11-18**, by whether the session reopened onto
acted anywhere after the reopen's date, and what happened next on the cluster:

| landed on | acted after | next event | n |
|---|---|---|---|
| current name (A1-A10, amos-assistant) | yes | closed by it | 3 |
| current name | yes | closed by another | 1 |
| current name | yes | released by it | 2 |
| current name | yes | released by another | 12 |
| current name | yes | still OPEN | 7 |
| retired `prod-*` name | yes | closed by it | 2 |
| retired `prod-*` name | yes | closed by another | 7 |
| retired `prod-*` name | yes | released by another | 11 |
| retired `prod-*` name | **no** | closed by another | 5 |
| retired `prod-*` name | **no** | released by another | 8 |
| retired `prod-*` name | **no** | **still OPEN** | **5** |

- **18 of 63 reopens (29%) landed on a session that never acted again.** All 18 are retired names.
  13 were cleared by another hand after **0, 0, 2, 5, 6, 6, 7, 7, 7, 7, 7, 10 and 11 days**
  (median 7). The other 5 are OPEN now: F05, F139, F147, F148 and F89, on prod-2f, 0d, 3c, 6c and
  55, the same five CL-818 names STOPPED_HOLDER.
- All 25 reopens onto a current name landed on a session that acted again. 12 of those were
  released by another session on 2026-11-17: the CL-756 repair, where the nightly reopened a
  release onto its releaser. Those 12 say nothing about who should receive a reopen.

**B. The pool a release goes to.** 96 releases on the board; 29 re-handed (all within a day);
67 never re-handed. **45 clusters are released now, never re-handed, and still hold open rows**,
which equals the nightly's ORPHAN 45 of 2026-11-18 (`data/health/harness_ledger.jsonl`). The
dispatcher hands only inside an approved batch (`governance/dispatcher.py` docstring, R-CL658-1)
and never picks a cluster OPEN to anyone (`dispatcher.py` `held = {k: ... if h[-1].state ==
"OPEN"}`). So a pooled cluster waits for the assistant to batch it; an OPEN one can never be picked.

**C. The registry now.** 12 names, all LIVE: A1-A10, amos-assistant and live-review. All 13 live
processes started after the 15:46Z machine stop, **first 15:50Z (amos-assistant), last 15:54Z
(A8, A9, A10, live-review): a 4-minute window**. 16 OPEN-hand holders; 11 read running; the five
`prod-*` read not running. **The registry keeps no history**: the folder holds only current
entries, so no store records what it read at a past nightly.

**D. Leases renewed by any activity of the holder**, over the board's 419 hands:

| lease L | hands of a holder who acted again later, expired anyway | hands of a holder who never acted again, expired |
|---|---|---|
| 24 h | 257 | 17 |
| 48 h | 205 | 24 |
| 72 h | 66 | 35 |
| 120 h | 12 | 59 |
| 168 h | 0 | 52 |

(The never-acted column is not monotone in L because a hand closed by another before the lease
ran out is not counted as expiring.)

### The breaks, option by option

**(i) Status quo.**
- **B1 — strands the work on a name nobody runs.** 18 of 63 reopens (29%). 13 were cleared by
  hand after a median of 7 days; 5 are stranded now. Measured (A).
- **B2 — the dispatcher cannot reach it.** An OPEN hand is never picked (`dispatcher.py` `held`),
  so the work moves only when a person notices. Read from code.
- **B3 — the board misreports.** It shows the cluster in progress under a name that is not
  running. CL-818 now names it, in shadow, so the misreport is visible, but nothing moves.
- Holds: it never takes work from a live session, and it makes no new act.

**(ii) Reopen, then release.**
- **B4 — the guard is one LIVE entry.** After a machine stop, sessions restart one by one. On
  2026-11-18 amos-assistant was up at 15:50Z and the A-sessions at 15:52-15:54Z. A nightly inside
  that window reads the registry as MEASURED (one LIVE entry) and every A-session as not running,
  so it would pool every reopen of the night onto nobody. The window is short (4 minutes measured,
  once), but the error is a burst, not a single item. Measured (C).
- **B5 — no history, so no false-pool rate.** The registry keeps no history (C), so the rate at
  which (ii) would have pooled a live session's reopen cannot be measured on our stores. On the
  board, every one of the 25 reopens onto a current name went to a session that acted again (A).
  None of them should have been pooled, and whether (ii) would have pooled any depends on a
  reading nobody kept.
- **B6 — the pool is deep.** A pooled reopen joins 45 released clusters with open rows (B). It
  becomes visible as ORPHAN and pickable by a batch, but nothing hands it sooner than the
  assistant's next batch.
- **B7 — a closed-then-reopened session loses context.** A session that is closed for the
  evening and resumes under the same name finds its reopened cluster pooled. Its research notes
  and progress rows survive (the builder log, `research/`); only the hand moves.
- Holds: accountability survives. The `reopened` event still lands on the closer, and the
  scoreboard (`assignments.scoreboard`, `s["reopened"] += a.reopened`) still charges it. A
  release is never reopened onto its releaser (`assignments.reopen`, CL-756), so the nightly
  cannot loop. It adds no number and no event shape.

**(iii) Reopen onto nobody.**
- **B8 — duplicates an existing module.** "Held by nobody" already exists as a release
  (CL-756). A second shape for the same state is the checklist's "an existing module it
  duplicates". Read from code.
- **B9 — loses the charge.** The scoreboard charges a reopen to `a.session`, the assignment's
  holder. A reopen with no session either charges nobody, which loses F91's own measure
  (accountability), or needs a new field carried into the fold and the scoreboard. Read from code
  (`assignments.fold`, the `reopened` branch; `scoreboard`).
- **B10 — every reader changes.** `fold`, `scoreboard`, `dispatcher` (`held`), `stall_reader`
  (`board_hands`) and `assignment_health` all read `session` off the current assignment. Read
  from code.
- **B11 — it would take reopens from live closers too, unless it is gated.** As an
  unconditional rule, it would take all 25 current-name reopens from sessions that acted again,
  including the 3 they closed themselves within 0-4 days. Gated on the CL-818 reading, it is (ii)
  with a new shape, and it carries B4 and B5 as well.

**(E) Leases.**
- **B12 — no safe lease is fast.** The first lease with no false expiry on the board is 168 h.
  At 120 h, 12 hands of returning sessions expire. At 72 h, 66 do. At 168 h a dead holder's hand
  expires 7 days after its last act, which is **no faster than the status quo's hand-pooling
  (median 7 days, A)**. Measured (D). This agrees with the base note's silence measurement
  (resumed gaps up to 164 h).
- **B13 — scope.** A lease governs every hand, not reopens. That widens CL-843 to a change in
  what holding a hand means, which is the board's ruled shape (CL-756 release, the
  close-claims-a-finish rule). It is "a settled ruling it re-opens".
- **B14 — activity is not liveness.** A session waiting on a ruling is alive and silent. That is
  why the base note took the registry over silence (Differential 1b, rejected).

### Step 1 result

| option | breaks | survives as |
|---|---|---|
| (i) | B1 (29% stranded, 5 now), B2, B3 | the fallback: it never takes a live session's work |
| (ii) | B4 (the burst after a stop), B5 (unmeasurable false-pool rate), B6, B7 | the candidate, if B4 and B5 can be closed in step 3 |
| (iii) | B8, B9, B10, B11 | dropped: (ii)'s effect with a new shape and a lost charge |
| (E) | B12 (no faster than (i) at a safe lease), B13, B14 | dropped: it re-opens a ruled shape for no speed |

Step 2 researches at B4 and B5 (failure-detector completeness and accuracy, and a startup grace
period), and at B12 (leases), from full text.

## STEP 2 — graded sources at the breaks, quoted from full text

Every source was fetched on 2026-11-18 as a PDF and read from its own text layer, extracted with
pypdf in the session scratchpad. The quotes are copied from that text. Hyphenation from the
extraction is removed, and nothing else is changed. None is from an abstract only.

| Grade | Source, as fetched | Full text? | Bears on |
|---|---|---|---|
| A | Chandra and Toueg, "Unreliable Failure Detectors for Reliable Distributed Systems", Journal of the ACM 43(2), March 1996, pp. 225-267 (copy: cs.utexas.edu course mirror; the JACM line is printed in the copy) | yes, 43 pages | B4, B5: why any act on a suspicion must be conservative |
| A | Das, Gupta and Motivala, "SWIM: Scalable Weakly-consistent Infection-style Process Group Membership Protocol" (copy: cs.cornell.edu; the copy prints no venue line, so the venue is not asserted here) | yes, 10 pages | B4, B5: suspect, then confirm |
| A | Hayashibara, Défago, Yared and Katayama, "The φ accrual failure detector" (copy: JAIST research report IS-RR-2004-010, 17 pages; the SRDS 2004 version was not fetched, so the quotes are the report's) | yes (the report) | B4, B5: graded acts by confidence |
| A | Gray and Cheriton, "Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency", SOSP 1989 (copy: courses.cs.duke.edu; ACM 1989 line printed; the Stanford and Wisconsin copies failed, one on a certificate and one as a scan with no text) | yes, 9 pages | B12: leases |

Grade A is given for peer review. Replication is not checked in this note. Chandra-Toueg is a
proof, so the question does not arise for it. For the other three, a successor should treat each
as A for its argument, not for any measured figure. No figure from them enters a decision path.

### At B4 and B5: acting on a reading that can be wrong

**Chandra and Toueg 1996.** This is the source that argues against (ii).
- On why the reading can be wrong: *"the impossibility results for Consensus and Atomic Broadcast
  stem from the inherent difficulty of determining whether a process has actually crashed or is
  only 'very slow.'"*
- On mistakes being expected: *"We assume that each failure detector module can make mistakes by
  erroneously adding processes to its list of suspects: that is, it can suspect that a process p
  has crashed even though p is still running. If this module later believes that suspecting was a
  mistake, it can remove p from its list."*
- On acting on a suspicion, the passage describing the Isis approach, which is what (ii) is: *"In
  those cases in which a correct process p is falsely suspected by the failure detector, p is
  effectively forced 'to crash' (via a group membership protocol that removes p from all the groups
  that it belongs to). ... Essentially, the Isis failure detector forces the system to conform to
  its view."* And: *"For the Isis approach to work, the low-level time-outs used to detect crashes
  must be set very conservatively: Premature time-outs are costly (each results in the removal of a
  process), and too many of them can lead to system shutdown."*
- **Bearing.** (ii) as built in step 1 is Isis-style. A pooled hand forces a live session out of its
  work. The paper's condition is that the act may be taken only on a very conservative reading. One
  registry read, guarded by a single LIVE entry, is not conservative: B4 is exactly a premature
  reading.

**SWIM (Das, Gupta and Motivala).**
- *"The rate of false failure detections in the SWIM system is reduced by modifying the protocol
  to allow group members to suspect a process before declaring it as failed - this allows the
  system to discover and rectify false failure detections."*
- The penalty it removes: *"a perfectly healthy process ... suffers a very heavy penalty, by being
  forced to drop out of the group at the very first instance that it is mistakenly detected as
  failed in the group."*
- The mechanism: *"Suspected members stay on in the membership list and are treated similar to
  non-faulty members"*. Any sign of life clears the suspicion: *"Such an Alive message un-marks the
  suspected member"*. And: *"Suspected entries in membership lists expire after a prespecified
  time-out. If [the member] is suspected at some member ... and this entry times-out before receipt
  of an Alive message, [that member] declares [it] as faulty"*.
- The limit, stated by the authors: *"This mechanism reduces (but does not eliminate) the rate of
  failure detection false positives."*
- **Bearing.** This is the shape that answers B4. Suspect on the first reading (CL-818's
  STOPPED_HOLDER already is that suspicion, in shadow). Keep the hand where it is while suspected.
  Clear the suspicion on any act by the session. Act only when the suspicion survives a second
  reading. A restart burst of 4 minutes (step 1, C) cannot also cover the next nightly's reading a
  day later. SWIM's own limit carries over: confirmation lowers B5's unmeasured rate and does not
  make it zero.

**Hayashibara et al. (φ accrual).**
- *"It is then left to application processes to set an appropriate suspicion threshold according
  to their own quality-of-service requirements. A low threshold is prone to generate many wrong
  suspicions but ensures a quick detection in the event of a real crash. Conversely, a high
  threshold generates fewer mistakes but needs more time to detect actual crashes."*
- Its worked example is CL-843's own case, a master handing jobs to workers: *"When the confidence
  level reaches some low threshold, the master simply flags the worker process pw and temporarily
  stops sending new jobs to pw. Then, when reaching a moderate threshold, the master cancels all
  unfinished computations that were running on pw and resubmit them to some other worker processes.
  Finally, when reaching a high threshold, the confidence that pw has crashed is high, so the master
  removes pw from its list of available workers and releases all corresponding resources."*
- **Bearing.** Graded acts, each matched to its confidence. On the estate the grades already exist
  as separate verbs: flag (CL-818's finding), stop new work (the dispatcher hands nothing new to a
  STOPPED name), resubmit (release the reopened cluster to the pool), and remove (retire the name).
  Retiring a name is the sitting's act, not the nightly's, and is not proposed. The paper's own
  trade-off is B4 against B1: the higher the bar to act, the longer a dead closer's reopen waits.
  The φ computation itself needs a heartbeat history, and our sessions do not send one.
  Activity-based silence was rejected on our stores (base note, Differential 1b; B14), so only the
  grading is taken, not the estimator.

### At B12: leases

**Gray and Cheriton 1989.**
- The case for short terms: *"Short lease terms have several advantages. One is that they minimize
  the delay resulting from client and server failures (and partitioning communication failures).
  When the server cannot communicate with a client, the server must delay writes to a file for
  which the failed client holds a lease until that lease expires."*
- The trade-off: *"The choice of lease term is based on the trade-off between minimizing lease
  extension overhead versus minimizing"* the delay to writers that a long term causes.
- The claim: *"short-term leases provide near optimal efficiency for a large class of systems in
  spite of the fault-tolerance provisions."*
- **Bearing, and why it disagrees with our measurement.** The paper's leases are renewed by a
  client that is running and wants the datum. Renewal costs a message, so a short term is cheap.
  Our "renewal" would be a session's activity, and a session waiting on a ruling is running and
  silent for 43-68 h (base note). That is the overturned assumption: on our stores a short term
  does not cost overhead, it costs false expiries (step 1, D: 66 at 72 h). The paper's trade-off
  holds; its premise does not. **B12 stands, and (E) stays dropped.** One element carries over to
  step 3: a lease is an act that needs no detector at all, because expiry is the default. Applied
  to the reopen alone (not to every hand), that is a candidate for step 3, and it must be broken
  on the stores in its own commit before it is pre-registered.

### Agreement, at the end of step 2

- **Agreement:** all four sources and the step-1 measurement agree that one reading of "not
  running" is not enough to take a session's work. SWIM and φ agree that the remedy is to suspect
  first and act only on a reading that has survived a refutation window. Chandra-Toueg agrees that
  any act must be conservative and names its cost: a live process forced out.
- **Disagreement:** leases (Gray and Cheriton) say no detector is needed if expiry is the default.
  This holds only where renewal is cheap and automatic, and it is not here.
- **Carried to step 3:** (ii) refined to suspect-then-confirm, with the second reading on the next
  nightly and any act by the closer in between as the refutation. The flag-and-stop-new-work grade
  is checked against the dispatcher, which already never hands to an OPEN holder. A reopen-only
  lease is a step-3 option, and goes back to step 1 for its breaks.

## STEP 1, RETURNED TO — the two options step 3 adds, broken alone on the same stores

The rule (2026-11-18): an option that appears only in step 3 is broken on the stores in its own
commit before step 3 recommends. Section E of `research/measure_cl843_reopen_options.py` (added in
this commit) measures them on the same 63 reopens, run 2026-11-18 at about 17:33Z.

- **(ii-c) Suspect, then confirm.** The nightly reopens onto the closer as now, and records the
  closer's guarded registry reading in the `reopened` event. At a LATER nightly the cluster is
  released (CL-756's verb, its `why` naming both readings), but only when all of these hold: it is
  still OPEN to that closer since that reopen; both readings were MEASURED (at least one LIVE entry)
  and read the closer as not running; and the closer has made no act anywhere since the reopen's
  day (a commit, a progress row, a close). Activity can only PREVENT the release. Only two registry
  readings can cause it.
- **(L) Reopen-only lease.** Release the reopened cluster unless the closer acts within L hours.

Measured (E). The board dates a nightly by its day only, so the window between the two readings
is bracketed at 24 h and 48 h:

| | closers who acted again later (45): not refuted in the window | closers who never acted again (18): released |
|---|---|---|
| (ii-c), window 24 h | 10 | 18, one nightly after the reopen |
| (ii-c), window 48 h | 6 | 18, one nightly after the reopen |
| (L) 24 h | 10 released | 18 |
| (L) 72 h | 3 released | 18, three days after |
| (L) 120 h / 168 h | 1 released | 18, five or seven days after |

The 6 not refuted within 48 h are all October `prod-*` reopens (F05, F10, F105, F82, F93 and F15,
on prod-2f, 07, 8a, e0, 7a and f7). Those closers came back 59, 60, 108, 110 and 427 h later.
**Every one of the 25 reopens onto a current name was refuted within 48 h** by the closer's own
activity.

**Breaks of (ii-c):**
- **B15: the exposure is conditional and still unmeasurable.** 6 of 45 returning closers were not
  refuted within 48 h. Each would be released only if the registry also read it as not running at
  both nightlies, and no store recorded that (B5). Confirmation shrinks the exposure, as SWIM
  says. It does not make it zero.
- **B16: it needs the first reading kept.** The second nightly must know what the first one read.
  Today the reopen records only the verdict. Fixed by recording the reading as one more field on
  the existing `reopened` event, which keeps the event shape (B8 is not reintroduced). `fold`
  reads the event type only (`assignments.fold`, the `reopened` branch), so an added field moves
  no reader.
- **B17: a session not in this machine's registry always reads not running.** Exposure today is
  zero: all 12 registry names are local, and the 16 holders are those names or the five `prod-*`
  (step 1, C). It becomes real the day a hand goes to a session on another machine. Named so a
  successor finds it.
- **B18: one count enters a decision path.** "Two readings" is a number. Its basis is chosen a
  priori: the minimum that separates a suspicion from its confirmation, SWIM's shape (step 2), not
  tuned on the stores. Under drill step 6 a new number in a decision path goes to the sitting. It
  is going there anyway, as CL-843's one ask.
- Holds: B4's burst needs two restart windows on two nights. Releases to the pool, so B9 and B13
  do not arise. A dead closer's reopen is pooled one nightly after the reopen, against the status
  quo's median of 7 days (B1).

**Breaks of (L):**
- **B19: it is silence again.** Any (L) is the activity-silence rule the base note rejected
  (Differential 1b) and B14 names: a closer waiting on a ruling is alive and silent. At 72 h it
  releases 3 returning closers. At 120 h it releases 1, and the dead closer waits five days.
- **B20: a new number, L, with no basis but this table.** Choosing it from the table above is
  tuning on the data it would then be judged on.
- **B21: it ignores the registry, the one reading that knows a process is gone.** It is strictly
  less informed than (ii-c), for no gain in speed: (ii-c) pools the 18 one nightly after the
  reopen.

**Result:** (L) is dropped (B19-B21). (ii-c) goes to step 3 carrying B15-B18.

## STEP 3 — refine, and recommend

### The refined option, stated whole: (ii-c)

1. **Reopen as now.** The nightly's ruled reopen (addendum 675) still lands on the closer, and the
   scoreboard still charges the closer. The event gains one field: the closer's reading at that
   instant, `STOPPED`, `RUNNING` or `UNMEASURED`, from CL-818's guarded reader
   (`stopped_holder_findings` over `_session_registry()`).
2. **Flag.** While the reading is STOPPED, CL-818's STOPPED_HOLDER finding names the hand. It stays
   in shadow, so this is φ's lowest grade: flag. The dispatcher already hands nothing new into an
   OPEN cluster (step 1, B2).
3. **Confirm, then release.** At a later nightly the cluster is released with CL-756's verb, `by`
   the nightly, its `why` naming both readings, but only when all of these hold:
   - it is still OPEN to the same closer, held since that `reopened` event;
   - the reopen's recorded reading was STOPPED;
   - this nightly's reading is MEASURED and does not read the closer as running;
   - the closer has made no act since the reopen's day: no commit trailer, no progress row and no
     close job, read through `stall_reader.load`.

   **Any act refutes.** Only the two registry readings can cause a release. Activity can only
   prevent one, so B14's alive-and-silent session is never released by silence.
4. **Nothing else moves.** No name is retired, no claim is released, nothing is reopened onto
   anyone new, and a released cluster is never reopened onto its releaser (CL-756). The pooled
   cluster reads ORPHAN, where a batch can reach it.

### The seven-item check, before adopting

- **Reused holdout.** The 63 reopens shaped (ii-c), so they cannot also judge it. Step 4 judges
  it in simulated worlds, built before the code, with plants for each break. The stores are
  reported beside the simulation, not used as its pass mark.
- **Hindsight labels.** "Acted again later" uses the future. It is used only to score the
  options. The rule reads only the registry now, the reading recorded at the reopen, and acts up to
  now.
- **Small N per cell.** 18 dead closers, 45 returning, 6 not refuted at 48 h, and zero recorded
  registry readings. Each figure is printed with its N, and no rate is claimed from the 6.
- **Uncounted trials.** Six options were considered: (i), (ii), (iii), (E), (ii-c) and (L). Two
  windows (24 h and 48 h) and five lease terms were measured. All are reported above, none
  dropped.
- **Cost differences.** The costs are asymmetric and both are named. A false release costs a live
  session its hand. Its notes, progress rows and claims survive, so it costs a re-hand plus a
  context reload. A strand costs days: a median of 7, and 5 stranded now. Under (ii-c) a false
  release needs a missed refutation AND two STOPPED readings, which makes it the rarer of the two.
- **A settled ruling it re-opens.** None. Addendum 675's reopen happens unchanged. CL-756's release
  is reused as ruled. Hussain's own act of 2026-11-17 (pooling 33 dead hands by hand, a93b7980) is
  what (ii-c) would automate, and that is why it goes to him as an ask, not as a build.
- **An existing module it duplicates.** None. It composes `assignments.reopen`, `assignments.release`,
  `assignment_health.stopped_holder_findings`, `build_progress.registry_names` and
  `stall_reader.load`. The one change of shape is the added field (B16).

### RECOMMENDATION

**Adopt (ii-c).** Reasons, from steps 1 and 2:
- It ends B1: the 5 stranded reopens, and the median 7-day strand, become one nightly, and it does
  this without a time threshold (B12, B19).
- It answers B4 the way SWIM does. A suspicion becomes a release only after it survives a second
  reading and a refutation window, and a 4-minute restart burst cannot fill two nights.
- It meets Chandra-Toueg's condition for acting on a detector, a conservative reading. That is now
  two registry readings plus silence of the closer, and none of the three can cause a release on
  its own.
- It keeps F91's charge (the scoreboard) and adds no event shape (B8, B9).

**Fallback, if the sitting will not have the nightly act on any liveness reading: (i)**, the status
quo, with CL-818 naming the hand. It never takes a live session's work, and the strand stays a
person's to clear.

**What (ii-c) does that the check does not require (R3):** it frees the hand for the pool, where a
batch can reach it. Naming it is what the check needs; freeing it is the work.

**Open, for step 4:** B15's rate cannot be measured on our stores. Step 4 simulates it in worlds
where sessions close for the evening, the machine stops and restarts in a stagger, sessions wait
silently on rulings, and sessions retire. Each break has a plant, and the bars are fixed before
any code runs.

## STEP 4 — PRE-REGISTRATION (committed before any simulation code is written or run)

**Script, to be written after this commit:** `scripts/mc_cl843_reopen_release.py`, with an `R24`
literal. It writes `artifacts/mc_cl843_reopen_release.json` through `gate_report.write_record`.

**H1.** (ii-c) releases a dead closer's reopen within two nightlies, and releases a returning
closer's reopen at most a tenth as often as the single-read (ii).

**The simulated estate.** All three policies read the same pre-drawn worlds.
- 12 sessions (derived from data: 12 names in the registry, step 1 C) over 60 days (chosen a
  priori: about 60 reopens per world, near the board's 63).
- One nightly a day, at an hour drawn uniformly per day. Chosen a priori: the receipts carry no
  run time (step 1).
- Each nightly reopens each OPEN-capable closer's cluster with probability 0.08 per session per
  day. Derived from data: 63 reopens over 46 days across about 17 distinct closers is about 0.08.
- Activity while up and not waiting: exponential gaps, mean 1.0 h. Derived from data: the base
  note's resumed-gap p90 of 2.5 h implies a mean near 1.1 h for exponential gaps.
- The registry reads a session LIVE exactly while its process is up. The guard is as built: a
  reading is MEASURED only when some entry is LIVE.

**World kinds** (200 worlds each; each kind exists for one break):

| kind | what happens | break | what it must show |
|---|---|---|---|
| steady | everyone up, active | (twin) | GREEN twin: no policy releases a returning closer |
| evening | each session's process is down overnight with probability 0.5, for 8-14 h (a priori) | B5 | (ii) false releases; (ii-c) far fewer |
| stopburst | one day in ten, every process stops and restarts over 4 min, amos-assistant first (derived from data: step 1 C); on those days the nightly is forced inside the window | B4 | RED plant for (ii): it releases live closers |
| rulingwait | processes up, sessions silent 43-68 h, then active (derived from data: the base note) | B14 | (ii-c) never releases: the registry reads LIVE |
| away | with probability 0.04 per day (a priori) a session goes down and silent for 2-3 nightlies, then returns | B15 | RED plant for (ii-c): the residual is visible and its rate measured |
| retire | each session retires on a uniform day with probability 0.3 (a priori), and never returns | B1 | the strand |
| mixed | evening, stopburst, rulingwait, away and retire together | all | the judged world |

**Policies:** (i) never release. The strand is drawn from the 13 observed hand clear-up lags (step
1 A), derived from data. (ii) Release at the first nightly reading STOPPED. (ii-c) As step 3 states
it.

**Measures.**
- FR: false releases over reopens onto closers who act again before day 60.
- ST: nightlies from the reopen to the release, for closers who never act again.

**Bars, chosen a priori.** Materiality: one false release per 50 reopens is about one a month at
the board's rate. A context reload once a month is judged cheap against a 7-day strand.
- **PASS:** in mixed, on every seed, FR(ii-c) <= 0.02, FR(ii-c) <= 0.1 x FR(ii), and ST(ii-c)
  median <= 2. In steady and rulingwait, FR(ii-c) = 0. The stopburst plant reads RED for (ii)
  (FR > 0). The away plant reads RED for (ii-c) (FR > 0), which proves the simulation can see B15.
- **FAIL:** in mixed, on any seed, FR(ii-c) > 0.05, or FR(ii-c) > 0.5 x FR(ii), or ST(ii-c)
  median > 3. Also FAIL if either plant reads GREEN, because then the simulation cannot see the
  break.
- **INCONCLUSIVE:** anything else. It is never rounded to a pass, and there is no re-run to a pass.
- Seeds: 7 and 11 (fixed), and the run day's ordinal (fresh).

**Reported beside the result, not judged:** the away world's FR(ii-c) per seed, as B15's
simulated rate, and the scenario check: every break B1-B21 is either a world above or was dropped
with its option.

## STEP 4 — RESULT: **FAIL**, on every seed

`scripts/mc_cl843_reopen_release.py --run-on 2026-11-18`, 200 worlds per kind, seeds 7, 11 and
739938 (the run day's ordinal). Record: `artifacts/mc_cl843_reopen_release.json`. Written after
8cf6e5e0. Before the registered run, one code check ran on seed 1 with 3 worlds, written to the
scratchpad, not the artifact. It was a smoke test of the code, and it is disclosed here because its
mixed figure (0.068) already pointed to FAIL. Nothing was changed after it.

| seed | mixed FR(ii-c) | mixed FR(ii) | ratio | mixed ST(ii-c) median | ST(i) median | away FR(ii-c) (B15) | stopburst FR(ii) | steady / rulingwait FR(ii-c) |
|---|---|---|---|---|---|---|---|---|
| 7 | **0.0749** | 0.3308 | 0.23 | 1 | 6 | 0.0502 | 0.0576 | 0 / 0 |
| 11 | **0.0795** | 0.3401 | 0.23 | 1 | 6 | 0.0497 | 0.0573 | 0 / 0 |
| 739938 | **0.0793** | 0.3364 | 0.24 | 1 | 6 | 0.0467 | 0.0509 | 0 / 0 |

- **The FAIL clause met:** FR(ii-c) > 0.05 in mixed, on every seed. Every other bar holds. Both
  plants read RED and both twins read 0, so the simulation can see each break. The FAIL is the
  simulation measuring, not the simulation going blind.
- **What holds:** (ii-c) cuts single-read (ii)'s false releases to about a quarter, and to zero in
  the evening and stopburst worlds (B4 and B5 answered). It frees a dead closer's reopen one
  nightly after the reopen, against 6 nightlies for the hand-cleared status quo.
- **What fails it:** B15. A post-hoc decomposition on seed 7 (not judged, run after the result,
  scratchpad only) gives these FR(ii-c) values:

  | world | FR(ii-c) |
  |---|---|
  | mixed | 0.0749 |
  | mixed without away | 0.0139 |
  | mixed without rulingwait | 0.0562 |
  | evening and away | 0.0639 |
  | evening and rulingwait | 0.0120 |

  A session down and silent across two nightlies cannot be told from a retired one by the registry
  and silence. That is Chandra-Toueg's point, met exactly. The 0.04-per-day away rate was chosen a
  priori, but the stores show such sessions exist: six October closers came back 59-427 h later
  (step 1, E).

**R3: the finding is that the gap is larger than this build.** A detector made of the registry
and silence cannot separate "away for a weekend" from "retired" at a cost the bars accept. The
bars are not moved. By the pre-registration this is a FAIL, never rounded and not re-run.

### What goes to the sitting (the one ask)

- **Recommendation now: (i), the status quo, with CL-818 naming the hand.** This is step 3's
  stated fallback. (ii-c) failed its own pre-registered bar. (ii), (iii), (E) and (L) were broken
  in step 1.
- **What (i) leaves open, stated as a limit, not hidden:** a dead closer's reopen waits for a
  person. That is a median 6-7 days, and 5 such reopens are stranded today (F05, F139, F147, F148
  and F89, on prod-2f, 0d, 3c, 6c and 55). Their release is a person's act, as on 2026-11-17
  (a93b7980), and CL-818's finding names them each night.
- **Not proposed, named for a later four steps:** the one exact signal on the stores is the name's
  own retirement (base note, Differential 1c; addendum 1004 retired the `prod-*` scheme). Pooling
  a name's reopens when a person retires that name moves the act from a detector to a ruling.
  Chandra-Toueg's Isis passage says what that buys: the act is then never a mistake about
  liveness. It is a new option, so it would need its own step 1.

**Agreement:** code (the readers and verbs exist), vault (CL-843 asks who receives the reopen),
research (any act on a suspicion must be conservative, and confirmation reduces but does not
eliminate mistakes) and the simulation agree that no automatic release meets the bar. The status
quo plus a named finding is what the evidence supports.

**Disagreement:** none between the legs. The open question is the sitting's own: whether a
one-in-thirteen false pool of a returning session's reopen (mixed, about 0.077) is acceptable in
exchange for a 1-night strand instead of 6. The pre-registered materiality says no. Hussain may
rule otherwise, and that ruling would be a change to the bar, by §46.3 or §51, not an act of this
build.
