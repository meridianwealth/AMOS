# R-CL911-CL897 four-step redo — the pooling's form and writer, who it refuses, and what the start lines say (R-CL911-1, R-CL911-2, R-CL897-1), SENT BACK

Session A5, worktree wt-A5, 2026-11-20. F160-LIVE-DISPATCHER, rows CL-911 and CL-897. Build aa236f89, addendum
1383, first note `research/R-CL911-CL897-pooled-and-stale-holds.md` (da081ba3). Hussain sent the three
self-resolved provisionals back for the four steps (ledger note 6d451fde, verbatim *"ones which are not please
send them back to finish the four step method."*); they stay in force as built meanwhile (addendum 718).

The three asks, as addendum 1383 put them:

- **R-CL911-1** the pooling's form and writer: a board event citing `addendum N` or a ledger-note commit, with his
  word quoted, written by amos-assistant or his terminal only.
- **R-CL911-2** the hand writer refuses a pooled cluster to EVERYONE, the assistant's typed hand included, so ending
  a pooling always takes an `unpool` that cites his word. The dispatcher never hands a pooled cluster on its own
  reading, even when it is the only work left: it names it.
- **R-CL897-1** a hand whose close is submitted is no longer printed as a cluster to begin, and a hold is printed as
  released on the board's own record (`ruled` events, the holder's state), with the claim at build start still
  deciding.

The method, each step its own commit: (1) break EVERY option alone on our stores; (2) the sources, fetched and
quoted from full text, graded; (3) refine, and state the recommendation with its reason; (4) a pre-registration
committed before any gate code, the gate committed alone, then the results citing the pre-registration.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measured on this tree at 4ea93d67 against the live root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`,
2026-11-20 ~15:45Z, by `research/measure_cl911_897_options.py` (read-only, prints only): the board
(`assignments.LEDGER_NAME`, 1,706 rows, 207 clusters), the close queue (339 jobs), the batch store
(`dispatcher.BATCH_REL`, 14 rows) and `id_registry.CL_DISPOSITION` at HEAD. Sections M1 to M8 of that script are
cited below by name. The first note's measurements (da081ba3, its section "Measured on our stores") are carried by
section where used, not restated.

### 1.1 R-CL911-1 — the pooling's form and writer: the options

- **A1 (as built)** a `pooled` board event, refused without a ruling reference (`addendum N` or a ledger-note
  commit that exists and touches the ledger) and his word quoted, written only by amos-assistant or from his
  terminal (no observed Claude Code session); `unpooled` the same.
- **A2** no record of its own: the release's free text says it (the state before the build), read by a pattern.
- **A3** the batch store loses the cluster (a withdrawal of the cluster from its approved batch).
- **A4** the rulings seam: a ruling on the cluster's rows deferred to a named occasion (CL-703, `deferred_clusters`).
- **A5** A1's event, written by ANY session that cites the ruling.
- **A6** A1's event and writer, with no ruling reference and no quote required.

**A2 broken (M1).** Nine releases on the board match the pooling pattern ("POOLED by" or "back to the pool"),
across five clusters. Read one by one, only F19's are his pooling. The other four use the same words for the
opposite: F34 and F38 (A2, 2026-11-16) were given back under the one-cluster-per-session rule *"back to the pool per
amos-assistant"*, to be offered again; F183 (A8) *"back to the pool for whoever takes it after his ruling"*, to be
offered again; F195 (amos-assistant, 2026-11-19) *"F195 not started, back to the pool"*. And F19's FIRST release,
the one that carried his word, says *"back to the pool"* and not "POOLED by". So the pattern, made strict, misses
the pooling it was for; made loose, it pools four clusters that must be offered. Four false readings in five
clusters. **A2 cannot be made honest: the words do not carry the difference.**

**A6 broken (M1, M2).** With no reference, the event says only that someone said so. Every release above already
says "Hussain" or "per amos-assistant" in free text; what tells his ruling from a coordinator's give-back is the
place it is on the record. The live pooling (M2: one event, F19, by amos-assistant, ruling `60393503`) is
checkable only because the reference is there. Without it the event is A2 with a field name.

**A3 broken (M3).** A pooled cluster recurs across batches: F38 is listed in five approved batches (B-1 to B-3c),
F34 in three. A withdrawal from one batch is undone by the next batch that lists it, which is the re-add after a
removal. And the batch store is his approval verbatim and *"never rewritten"*: a cluster cannot leave a batch
without rewriting it or withdrawing the whole batch. His pooling of F19 also does not say "not approved": it keeps
F19 in the order *"to run later"*. A3 breaks on the store and on the meaning.

**A4 broken (M4).** The rulings seam is keyed on ROWS with a ruling. F19's one row, CL-19, carries no `ruled`
event; nor do F195's, F34's or F38's. The pooling is a fact about the cluster's place in the hand, given to a
question about the hand ("Pull F19 back to the pool?"), not about any row's question. To use A4 the assistant would
have to invent a ruling on CL-19 that he never gave. A4 cannot carry it without a false record.

**A5 broken (M2).** Releases are written mostly by amos-assistant (309), by Hussain twice, and by sessions about
thirty times (A9 14, A10 4, A2 3, A7 2, A6 2, A8 2, A1 1). Under A5 any of those sessions could take a cluster out
of the hand by citing a ruling it read, which is the reading a session makes for itself; R-CL658-1 (ratified)
kept the analogous act, writing a batch, to the assistant alone (`dispatcher.BATCH_WRITER`) for that reason. A
wrong pooling hides work silently, where a wrong release only offers it again. The break is the asymmetry: A5 makes
the costlier error writable by more hands.

**A1 broken alone.** Three breaks, measured or read in the code:

1. **The single writer can be absent.** amos-assistant was not in the agent list at 13:30Z on 2026-11-17 (this
   session's F182 hand-off failed on it). Under A1 a pooling Hussain gives while it is down is recorded only from
   his own terminal; until then the dispatcher hands the cluster as before. Bounded: the cost of that window is
   today's state, never worse.
2. **"His terminal" is read as "no observed Claude Code session"** (`tools/assignments.py` `_pool_actor`,
   `session_identity.live_reading`). Any process run outside a Claude Code session also reads as his terminal.
   `dispatch.py`'s batch writer has the same reading. No such process writes the board today (M2: every pooling
   writer is amos-assistant); it is a reading, not an observed fault.
3. **The reference must be on the ledger.** A word he gives by phone (`alerts/rulings.py`) or in a vault decision
   record is not citable until a session writes it into the ledger. That is S13's rule (the dated ledger entry is
   the record), so this is the cost of the rule, not a defect of A1; it is named so the step-3 choice carries it.

A1 survives step 1 with breaks 1 and 2 as stated limits; no option above it survives at all.

### 1.2 R-CL911-2 — whom the pooling refuses, and the only-work-left edge: the options

- **B1 (as built)** the board's one hand writer (`assignments.hand`) refuses a pooled cluster to everyone: the
  dispatcher, the assistant's typed hand, the fault door, `ruling_record.assign`, and Hussain's own terminal. Only
  an `unpooled` event, citing his word, ends it. When nothing else is left to hand, the dispatcher names the pooled
  clusters and hands none.
- **B2** only the dispatcher refuses (`pick_next` skips it); a typed hand passes.
- **B3** B1, but the dispatcher hands a pooled cluster itself when it is the only work left.
- **B4** a pooling that lapses after a fixed time.

**B2 broken (M5).** Every hand of a pooled-word cluster after its pooling words was the dispatcher's (F19 6, F195
2, F183 1, F38 1), except one typed hand of F34 by A2 (a give-back, not his pooling). So on the record B2 would
have stopped all six F19 re-hands, exactly as B1 does. The break is not in the past rows but in the routes: 400 of
518 hands on the board are NOT the dispatcher's (amos-assistant 237, Hussain 71, sessions and the fault door the
rest). Under B2 a pooled cluster is handed by the majority route the moment anyone types it, with nothing on the
board to say it was pooled. B2 holds for the route that failed and leaves the larger one open.

**B3 broken (M6).** Read now, the dispatcher's pick for a free session is F248 (tier 3, wave 8; *"no tier-1/2
cluster is left to hand, so tier 3 is handed to build"*): the batch is not empty, so the edge B3 acts on is not
reached today and B3 changes nothing measurable today. Its break is in the meaning: his word is *"it runs alone
later (overnight or when it is the only work left)"*. "Overnight" is not a state the dispatcher reads, and "the
only work left" is a reading of the batch, which is the dispatcher's, not his. And a pooled ALONE cluster handed
by the dispatcher puts every other build to research only at the next submit, which is the harm he pooled it to
stop. How often the batch has run dry is UNMEASURED: no store records a `NEXT: nothing handed` (it is printed by
`hand_on_submit` and not kept). Clause (b): that silence is a gap in the record, not evidence the edge is rare.

**B4 broken.** A lapse time is a new number in a decision path (drill step 6: STOP, his sitting), and it has no
basis: F19's pooling names its own end (an occasion), not a duration. Dropped at step 1; not carried to step 3.

**B1 broken alone.** Two breaks:

1. **It refuses Hussain himself.** He typed 71 hands on the board (M5). Under B1 a hand he types of a pooled
   cluster is refused until an `unpooled` event, citing his own word, is written first. That is one more command
   for him, and the refusal words say which (`assignments.pooled_words`). The cost is friction on the one person
   whose word the pooling is.
2. **The only-work-left edge is a stall, not an act.** When nothing else is left, B1 names the pooled clusters in
   the why and hands nothing; the free session idles until the assistant relays an `unpool`. Bounded by the
   assistant's response, unmeasured (as B3 above).

### 1.3 R-CL897-1 — what the start lines say about a submitted hand and a hold: the options

- **C1 (as built)** a hand whose close is QUEUED, RUNNING or CLOSED goes on one closing line, UNLESS a row joined
  it after (or on the day of) the submit, when it is printed as a cluster to begin with those rows; every hold is
  re-read (`hold_reading`): build-order against the holder's state, tier-gate never standing, ruling holds against
  the board's `ruled` events.
- **C2** replay the hand row's words (the state before the build).
- **C3** write-side: an event on the board when a hold ends.
- **C4** print no hold words at all; the claim at build start decides.
- **C5** re-read build-order holds only (CL-822's scope).
- **C6** never print a submitted hand as work, joined rows or not.

**C1 broken (M7) — a real break, found on the stores today.** Fourteen YOUR NEXT CLUSTER lines are printed for a
hand whose close is already submitted, because rows joined it. Of their 31 joined rows, 21 are folded DONE in
`id_registry.CL_DISPOSITION` at HEAD, and 4 more are folded into a row of another register (CL-864, CL-873 and CL-62
of F43; CL-114 of F201). Nine of the fourteen lines name ONLY rows that are built and folded (A10 F119, A12 F168,
A12 F72, A15 F192, A15 F200, A4 F205, A5 F160, A5 F21, A6 F184); this session's own start lines are two of them.
Each tells its session *"It begins with the /build-method skill"* for work that is done. Two lines are partly done
(A7 F118: CL-932 open; A8 F10: CL-913 open), and three name only open rows (A9 F204, and F43, F201 whose rows were
carried elsewhere). C1 replaced a write-time copy (the hold) with a read, and then made a new write-time copy: a
row that joined after the submit is read as work at the moment it joined, and never again.

**C2 broken (first note, section "Measured on our stores", carried).** 14 lines carry hold words; 13 of the 14
holds no longer stand (6 build-order, 3 tier gate, 4 ruling) and 1 stands. Re-run today (M8 and
`research/measure_cl911_897_board.py`): the same 13 released and 1 standing; 83 lines at HEAD's reading against 23
next and 15 closing lines now.

**C3 broken (first note, section "Differential", H2, carried).** The 13 stale holds ended by four routes (a
release, a close, a close submit that makes `building` false, a `ruled` event), and the tier gate ended by a ruling
that touched no hand. A write-side event must be hooked on every route, including routes not yet written; the
first route missed is today's stale line again.

**C4 broken (M8).** One hold stands today: A2's F183, *"RESEARCH ONLY to station 3 (ruling-blocked)"*, CL-729
with no ruling on the board. Under C4 its line loses the words, and a session that reads the line before claiming
plans a build. The claim would refuse it (`fold_claims.decide` reads the rulings queue), so the cost is one refused
claim; but the line would say less than the record knows. (F183's close is submitted, so today the line is on the
closing line under C1 and C4 alike; the break is the next standing hold on an open hand.)

**C5 broken (M8 with the first note).** Re-reading build-order holds alone leaves the 3 tier-gate and 4 ruling holds
printed as written: 7 of the 13 stale holds stay stale.

**C6 broken (M7).** Never printing a submitted hand as work hides the rows that really are open: CL-932 (F118),
CL-913 (F10), CL-885, CL-886, CL-887 and CL-889 (F204), and the rows F43 and F201 carry into other registers if
those are still open. Six rows at least would be on no session's YOUR NEXT CLUSTER line, and a joined row is how
the assistant hands a session new work in a hand it already holds (F160 and F21 on 2026-11-20).

### 1.4 Step-1 summary (no recommendation here; that is step 3)

| ask | option | survives step 1? | the break that decides |
|---|---|---|---|
| R-CL911-1 | A1 event, cited, one writer | yes, with limits | writer may be absent; "terminal" = no Claude session |
| R-CL911-1 | A2 free text | no | 4 false readings in 5 clusters; F19's own first release misses the strict form |
| R-CL911-1 | A3 batch store | no | re-listed across batches (F38 in 5); store never rewritten |
| R-CL911-1 | A4 rulings seam | no | F19's row has no ruling; would need a false record |
| R-CL911-1 | A5 any session writes | no | costlier error writable by ~30 more release writers |
| R-CL911-1 | A6 no reference | no | the event becomes A2 with a field name |
| R-CL911-2 | B1 refuse everyone | yes, with limits | refuses Hussain's own typed hand; dry batch stalls |
| R-CL911-2 | B2 dispatcher only | no | 400 of 518 hands are typed, not the dispatcher's |
| R-CL911-2 | B3 auto-hand at dry batch | no | the occasion is his; an ALONE hand re-creates the harm |
| R-CL911-2 | B4 lapse time | dropped | a new number with no basis (drill step 6) |
| R-CL897-1 | C1 as built | **no, a real break** | 9 of 14 joined-row lines name only folded rows |
| R-CL897-1 | C2 replay | no | 13 of 14 holds stale |
| R-CL897-1 | C3 write-side | no | four end routes, one never touches a hand |
| R-CL897-1 | C4 no hold words | no | the standing hold (CL-729) goes unsaid |
| R-CL897-1 | C5 build-order only | no | 7 of 13 stale holds stay |
| R-CL897-1 | C6 hide submitted | no | 6+ open joined rows on no line |

## 2. Step 1b — three more options, each broken alone, before any source is read

The breaks of section 1 point at three options that were not on the first list. By the method, an option is broken
on the stores before step 3 may weigh it, so they are broken here, in their own commit, before step 2. Measured by
the same script, sections M9 and M10, same tree and live root, 2026-11-20 ~16:00Z.

- **C7** C1, but a row that joined a submitted hand is printed as work only while it is OPEN in the register
  (`fold_clusters.open_rows()`, the reading `read_world` already takes for `finished`); a hand whose joined rows are
  all closed goes on the closing line.
- **B5** B1, but a hand typed from Hussain's own terminal of a pooled cluster also ends the pooling, recorded as
  his word.
- **B6** B1, but when the batch has nothing left but pooled clusters, the dispatcher also puts a line in front of
  the coordinator, not only in the submitting session's `NEXT: nothing handed`.

**C7 broken alone (M9).** On today's 14 lines, C7 keeps 3 as work (A7 F118: CL-932; A8 F10: CL-913; A9 F204: CL-885,
CL-886, CL-887, CL-889) and moves 11 to the closing line, which is exactly the split M7 found by
`CL_DISPOSITION`: it removes every line that names only finished rows and keeps every open row on a line. Three
breaks:

1. **The register is read at session start.** `open_rows` took 0.92 s on this machine with 116 open rows; the
   start hook would pay it on every start. Bounded and measured, not free.
2. **A row folded into ANOTHER register's row** (F43's CL-864, CL-873, CL-62; F201's CL-114) reads closed here,
   while the row that carries it may be open; C7 prints nothing for it. It is no worse than C1, which printed those
   rows as this cluster's work when they are not.
3. **The register's two copies may disagree** (CL-890): a row open at the vault's HEAD and closed in the working
   copy. `read_world` unions the two; a start-line reading must do the same, or a disputed row drops off the line.
   And `dispatcher.py` is in the loops' import closure (CL-731), so the open rows must come in as a parameter
   from the two callers, never by an import inside `start_lines`.

**B5 broken alone (M10).** Hussain typed 71 hands, the first on 2026-10-23 and the last on 2026-11-13; none since
(the ruling that every ask goes through amos-assistant, addendum 1134). So B5 removes friction from a route he has
not used for a week. Its break is the same reading as A1's second break, made worse: "his terminal" is "no
observed Claude Code session", and the board's writers include non-session processes (`tools/log_fault.py` 419
rows, the dispatcher 94, and old session names). Under A1 such a process can at worst WRITE a pooling, which is
cited and visible; under B5 a hand from such a process would END one silently, with no quote and no reference.
The refusal B1 gives him today names the one command (`unpool`) that ends it. **B5 trades a cited end for an
uncited one to save a command on a route idle since 2026-11-13: dropped.**

**B6 broken alone.** The frequency of a dry batch is unmeasured (section 1.2: `NEXT: nothing handed` is printed and
not kept), and today's batch is not dry (M6: F248 and F255 are READY). Sent to Hussain's phone, the line is an
external send, outside the delegation interval (drill step 6). Sent to amos-assistant, it duplicates what already
reaches it: the submitting session's `NEXT: nothing handed` names the pooled clusters, and every session reports its
hand-off to amos-assistant (W6). B6 adds a writer for a case whose rate is unknown and whose words already arrive.
Not dropped on harm, but nothing on the record says it is needed: carried to step 3 as a stated limit of B1, not
as an option.

| ask | option | survives? | the break that decides |
|---|---|---|---|
| R-CL897-1 | C7 C1 + joined rows read against the register | yes, with limits | 0.92 s at start; cross-register folds unshown; two copies must be unioned |
| R-CL911-2 | B5 his typed hand ends the pooling | no | an uncited end, by any non-session process; route idle since 11-13 |
| R-CL911-2 | B6 dry-batch line to the coordinator | not needed on the record | rate unmeasured; the words already reach the assistant |

What step 2 must look for: sources on recording a removal so a later add cannot undo it (A1 against A2, A3); on
who may write an exclusion (A1 against A5); on work-conserving dispatch and when withholding ready work is right
(B1 against B3); and on derived views that go stale unless recomputed from the system of record (C1's own new
copy, against C3).

## 3. Step 2 — the sources, read in full text, graded, quoted

Fetched 2026-11-20 by four research legs and one direct download. Nothing is carried from the first note
(da081ba3) unread: its Shapiro citation was from memory and its Harchol-Balter and Kleppmann rows are NOT USED here
(neither was fetched). Every quote below is verbatim from the text read; where the fetch tool split one sentence,
the two pieces are joined with "..." and the middle was not seen.

| grade | source, and how it was read | finding, quoted | bearing |
|---|---|---|---|
| A | Shapiro, Preguiça, Baquero, Zawirski, *A comprehensive study of Convergent and Commutative Replicated Data Types*, INRIA RR-7506, 2011; condensed and peer-reviewed as SSS 2011, LNCS 6976. FULL TEXT through an unofficial plain-text mirror (ondoc.logand.com/d/8218/txt, ~100k of 101k characters; the official HAL copies refused the fetch) | §3.3.2: *"Our second variant is a Set where an element may be added and removed, but never added again thereafter."* *"It combines a G-Set for adding with another for removing; the latter is colloquially known as the tombstone set."* *"Note that a tombstone is required to ensure that, if a removed element is received" ... "by a downstream replica before its added counterpart, the effect of the remove still takes precedence."* §3.3.5, the OR-Set: *"The intuition is to tag each added element uniquely, without exposing the unique tags in the interface."* *"When removing an element, all associated unique tags observed at the source replica are removed, and only those."* Cost, Introduction: *"Some of our designs suffer from unbounded growth; collecting the garbage requires a weak form of synchronisation [25]."* | A removal recorded only as an absence is undone by the next add (A2, A3: F19's six re-hands; F38 re-listed in five batches). A removal that must hold is an element of its own (A1's `pooled` event). And the 2P-Set's *"never added again"* is the trap A1 avoids: a pooling must end, so it needs an explicit un-remove (`unpooled`), which is the OR-Set's move: a new add is a new element. The cost (growth) is one board row per pooling: immaterial here |
| C | Preguiça, *Conflict-free Replicated Data Types: An Overview*, arXiv:1806.10254 (a survey), read through ar5iv, ~100k of 126k characters | the two-phase set *"does not allow re-adding an element that was removed"*; *"Modern designs avoid this overhead, but still typically store metadata that grows linearly with the number of replicas"* | argues the other way on tombstones: they can be avoided. Its own sentence says the cost moves, it does not vanish. Not decided on |
| — | Bieniusa et al., *An optimized conflict-free replicated set*, INRIA RR-8083, arXiv:1210.3368: abstract-only (the PDF came back unreadable) | — | NOT USED |
| A | Iyer and Druschel, *Anticipatory scheduling: A disk scheduling framework to overcome deceptive idleness in synchronous I/O*, SOSP 2001 (peer-reviewed; shepherded). FULL TEXT, all 14 pages of the authors' PDF (people.mpi-sws.org/~druschel/publications/nwcs.pdf). Replication not verified in this run (the Linux kernel shipped an anticipatory scheduler, per a C source) | the conventional view, §2: *"A work-conserving disk scheduler never keeps the disk idle when there are any requests pending for service."* When idling wins, §3: *"In practice, the framework waits for the shortest period of time over which it expects, in high probability, for the benefits of waiting to outweigh the costs of keeping the disk idle."* The bound, §3.2: *"If the timeout expires before the arrival of any new request, then the previously chosen request is dispatched without further ado."* and *"the original timeout remains in effect, thus preventing unbounded waiting by repeatedly retriggering the timeout."* Its scope, §6: CPU scheduling has *"no analog of deceptive idleness"* because it is preemptible | **The source that argues the other way, read in full.** Withholding ready work is right only where a switch is costly and cannot be undone, and only for a BOUNDED wait that ends by itself. The first condition holds for F19: an ALONE hand cannot be pre-empted and holds every other build (section 1.2). The second is where B1 is weak: B1's wait is unbounded by the code; it ends only by his word. That is B3's case, and the paper's answer is a timeout, i.e. B4, which section 1.2 dropped as a new number with no basis. Carried to step 3 |
| C | Wikipedia, *Anticipatory scheduling* (relayed by the fetch model) | the scheduler *"may reduce performance on disks using Tagged Command Queuing"*; removed from Linux at 2.6.33 | NOT USED to decide: an encyclopedia, second-hand |
| A | Saltzer and Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), 1975 (peer-reviewed; the design principles are the field's standard reference). FULL TEXT of section I.A.3, *Design Principles*, from web.mit.edu/Saltzer/www/publications/protection/Basic.html | (c) *"Every access to every object must be checked for authority."* (f) *"Every program and every user of the system should operate using the least set of privileges necessary to complete the job."* (h) *"It is essential that the human interface be designed for ease of use,"* (the sentence continues: so that users routinely and automatically apply the mechanisms correctly). And: *"As is apparent, these principles do not represent absolute rules--they serve best as warnings."* | Least privilege is A1 against A5: the act that hides work is given to the one writer whose job it is. Complete mediation is B1 against B2: the check is at the one writer every route goes through (`assignments.hand`), not at one of its callers; 400 of 518 hands use the routes B2 leaves unchecked. Psychological acceptability argues the other way, against B1's refusal of his own typed hand: the mechanism must be easy for the legitimate authority. The paper says these weigh against each other |
| B | Gupta and Mumick, *Maintenance of Materialized Views: Problems, Techniques, and Applications*, IEEE Data Engineering Bulletin 18(2), June 1995, pp. 3-18 (an invited survey in an editor-reviewed bulletin, not peer-reviewed; the authors sell nothing). FULL TEXT, downloaded directly from sites.computer.org/debull/95JUN-CD.pdf and read with pypdf | p. 3: *"A view is a derived relation defined in terms of base (stored) relations."* *"a materialized view gets dirty whenever the underlying base relations are modified. The process of updating a materialized view in response to changes to the underlying data is called view maintenance."* *"In most cases it is wasteful to maintain a view by recomputing it from scratch."* p. 13: materialized views serve *"where recomputing the view from base data may be expensive or infeasible."* | C1's joined-row reading is a materialized view: computed when the row joined, never maintained, dirty the moment the row was built (M7: 9 of 14 lines). C2 and C3 are the same view with no maintenance and with maintenance hooked on writes. C7 recomputes from the base (the register) at print time. The source argues the other way on cost (recompute is "wasteful" where maintenance is cheaper); here the recompute was measured at 0.92 s and the view is read once per session start, so the cost argument does not bite. Shapes, does not decide |

### What the full texts change against step 1

1. **The CRDT text sharpens A1 and adds nothing new to break.** A pooling recorded as an element of its own, with an
   explicit end that is itself a new element, is the OR-Set's shape; the first note's claim that this is *"the
   tombstone"* is corrected: the 2P-Set's tombstone is *"never added again"*, which a pooling must not be.
2. **Iyer and Druschel is the strongest source against B1.** Its condition for idling holds (a non-preemptible
   switch), but it bounds every wait by a timeout. B1's stall has no bound in code; its bound is the coordinator.
   The paper's remedy (a timeout) is a new number, out of the delegation interval; step 3 must either accept the
   unbounded stall as a stated limit or find a bound that is not a number.
3. **Saltzer and Schroeder put B1's two breaks on the scale.** Complete mediation supports refusing at the one
   writer; psychological acceptability supports making the end easy for him. A refusal that names the exact command
   is the usual reconciliation; whether that is enough is his.
4. **Gupta and Mumick names C1's break.** A view computed at one moment and never maintained is dirty from the next
   change of its base. C7 is recomputation at read time from the base, which the source calls wasteful only where
   maintenance is cheaper; the measured 0.92 s says it is not dear here.

## 4. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

**Four-step: step 3 of 4**

### 4.1 Refinements considered

- **A1, refined by nothing.** Its three breaks are bounded: the absent-writer window costs today's state and no
  worse; the terminal reading is the batch writer's, already in force under R-CL658-1; the ledger reference is
  S13's rule. The CRDT text confirms the shape (a removal that is an element of its own, ended by a new element)
  and corrects the first note's wording (it is the OR-Set's shape, not the 2P-Set's tombstone).
- **B1, refined by words, not code.** Saltzer and Schroeder weigh complete mediation (refuse at the one writer)
  against psychological acceptability (easy for the authority). The refusal already names the one command that
  ends a pooling (`assignments.pooled_words`). B5, the only code refinement that would ease it, was dropped in
  step 1b. Iyer and Druschel bound every wait by a timeout; the only bound available without a new number is the
  occasion his word names, which B1 already puts in front of the coordinator when nothing else is left. B1's stall
  is therefore stated as a LIMIT, unbounded in code and bounded by the coordinator, and the timeout is offered to
  him as a question he may answer, not as a recommendation (no basis exists for a figure; drill step 6).
- **C1 refined to C7.** Step 1 found C1 broken on the stores (9 of 14 joined-row lines name only finished rows);
  step 1b broke C7 alone (11 of 14 move to the closing line, all open rows stay); Gupta and Mumick name the cause
  (a view never maintained after its base changed). C7 carries its three limits: 0.92 s at start, a row folded
  into another register reads closed here, and the two register copies must be unioned as `read_world` does. Two
  design rules follow from the breaks: the open rows come in as a PARAMETER from the two callers (the hook and
  `build_method`), never an import in `start_lines` (CL-731); and an unreadable register leaves the line as C1
  prints it (unread is never read as closed, the rule `start_lines` already keeps for the close queue).

### 4.2 The recommendation, each with its reason

- **R-CL911-1: I recommend A1 as built, unchanged.** Reason: it is the only option that survives step 1 (A2 misreads
  4 of 5 clusters on the real release words; A3 is undone by re-listing, F38 in five batches; A4 needs a false
  ruling on CL-19; A5 makes the costlier error writable by ~30 more release writers; A6 is A2 with a field name),
  and the A-graded sources (Shapiro et al.; Saltzer and Schroeder, least privilege) support its shape and its single
  writer. Its limits are stated, not cured: the writer may be absent, "his terminal" is "no observed session", and
  a word he gives off the ledger must be written to it first.
- **R-CL911-2: I recommend B1 as built, unchanged in code, with the stall stated as a LIMIT.** Reason: B2 leaves 400
  of 518 hands on unchecked routes (complete mediation, A), B3 makes the dispatcher decide an occasion that is his
  and re-creates the ALONE harm, B4 is a number with no basis, B5 trades a cited end for an uncited one. Against it
  stands Iyer and Druschel (A): idling is right only with a bounded wait, and B1's is bounded only by the
  coordinator. Whether he wants a timeout is his to say; I do not recommend one, as no figure has a basis.
- **R-CL897-1: I recommend AMENDING the provisional to C7** (C1 as built, plus: a row that joined a submitted hand is
  printed as work only while it is open in the register, both copies unioned, read by the callers and passed in;
  an unreadable register prints as now). Reason: C1 as built is broken on today's stores (step 1, M7), C7 removes
  every false "begin" line and keeps every open row on a line (M9), and every other option breaks harder (C2 13 of
  14 holds stale, C3 four routes to hook, C4 the standing hold unsaid, C5 7 holds stale, C6 at least six open rows
  hidden). The defect in C1 is mine (build aa236f89) and is logged through the door as its own row; C7 is built
  under that row after step 4, not in this note.

### 4.3 What step 4 must be able to overturn

Step 4's gate runs each option on simulated boards through the SHIPPED functions (`assignments.hand`,
`assignments.pool`, `assignments.pool_refusal`, `dispatcher.pick_next`, `dispatcher.start_lines`), with the
unbuilt options (A2, A5, B2, B5, C2, C6, C7) as thin wrappers stated in the gate. It overturns:

- R-CL911-1 if A1 admits a pooling written by a session, or refuses one written by the assistant with a reference
  and a quote; or if A2, fed the board's nine real release texts, misreads none.
- R-CL911-2 if B1 lets any route hand a pooled cluster, or if B2 lets none through when typed routes are drawn.
- R-CL897-1 if C7 prints any line as work that names only closed rows, hides any open joined row, or differs from
  C1 in any world step where every joined row is open; or if C1 prints no false line (then C1's break was a
  reading of today's board and not of the mechanism).

Criteria are POOLED over all worlds of a policy (fixed here, before any prediction is written), and are counts of a
forbidden event: any non-zero count where zero is required, or zero where a plant must be above zero, fails.

## 5. Step 4a — pre-registration (committed before the gate script exists)

**Four-step: step 4 of 4**

Gate: `scripts/mc_cl911_897_redo.py`, written AFTER this commit and committed ALONE before any scored run. No
world of it has been drawn. It reuses the world of the first gate `scripts/mc_cl911_897_pool_and_holds.py`
(its docstring, da081ba3 and bd4ea649: 6 to 14 batch clusters, 2 to 5 sessions, one ALONE with p 1/3, 30 steps
three to a day, scratch boards through the shipped writers), and adds what that world lacked, which is why it could
not see C1's break: a ROW once joined is BUILT (closed in a simulated register) by a later act, and a hand may be
TYPED by a route other than the dispatcher.

**Acts and weights** (all E, chosen a priori, none fitted; the stores give the shape only): submit 0.38, finish
0.10, row (a row joins an open hand) 0.12, build (one open joined row closes in the register) 0.10, rule 0.06,
pool 0.10, unpool 0.06, typed (a hand attempt of a drawn unfinished cluster by a typed route) 0.08. A typed
route is drawn: the assistant 0.5, Hussain's terminal 0.3, a non-session process 0.2.

**Policies**, each run on the same drawn script:

- R-CL911-1. **A1** the shipped `assignments.pool` / `pool_refusal`: at every pool act it is also called with a
  session as actor and with the assistant but no ruling reference. **A5** a thin wrapper: a session's pooling is
  admitted when it cites a ruling. **A2** the regex `POOLED by|back to the pool` applied to the live board's real
  release texts (read-only through `live_root`; absent, the leg is UNMEASURED and the gate exits 2), the truth
  being the board's `pooled` events: a pooling is a release of a cluster that carries a standing `pooled` event.
- R-CL911-2. **B1** the shipped `assignments.hand` on a board carrying the `pooled` events, for every route.
  **B2** a wrapper: only the dispatcher's pick skips a pooled cluster; a typed hand is written. **B5** a wrapper:
  a typed hand with no observed session (his terminal or a non-session process) of a pooled cluster ends the
  pooling and is written.
- R-CL897-1. **C1** the shipped `dispatcher.start_lines` with the close queue. **C7** a wrapper over C1's lines: a
  YOUR NEXT CLUSTER line printed for a submitted hand whose named rows are ALL closed in the register goes to the
  closing line. **C6** a wrapper: every submitted hand goes to the closing line. (C7 is a wrapper because it is not
  built; the build under CL-952 must pass the same criteria through the shipped path.)

**Criteria**, POOLED over all worlds of a policy, as fixed in step 3 (4.3); each is a count of a forbidden event:

- **P1** A1 admits 0 poolings written by a session and 0 with no ruling reference, and refuses 0 written by the
  assistant with a reference and a quote. Plant: A5 admits > 0 session poolings.
- **P2** A2 on the real texts misreads > 0 (a pooling missed or a give-back read as a pooling). If it misreads 0,
  R-CL911-1's case against A2 is overturned.
- **Q1** B1 writes 0 hands of a pooled cluster, over all routes, with > 0 attempts refused. Plant: B2 writes > 0.
- **Q2** B5 ends > 0 poolings by a non-session process with no ruling reference (its break, shown); B1 ends 0.
- **Q3** reported, not a criterion: the number of free-session picks that hand nothing while a pooling stands (B1's
  stall), against the same count with no pooling.
- **K1** C7 prints 0 YOUR NEXT CLUSTER lines for a submitted hand whose named rows are all closed. Plant: C1 > 0.
  If C1 is 0, the step-1 break was a reading of today's board, not of the mechanism, and R-CL897-1 stands as built.
- **K2** C7 leaves 0 open joined rows off every YOUR NEXT CLUSTER line. Plant: C6 > 0.
- **K3** in every reading where every row joined after a submit is open, C7's lines equal C1's: 0 differences, > 0
  readings compared.
- **K4** under C7 every OPEN dispatched hand is on a YOUR NEXT CLUSTER line or the closing line: 0 missing.
- **K5** the policies call the shipped functions (`assignments.hand`, `assignments.pool`, `pool_refusal`,
  `dispatcher.pick_next`, `dispatcher.start_lines`).

**Seeds:** fixed 20261121 + range(20), 25 worlds each; one fresh seed per run, drawn and printed by the run, both
reported. **Materiality:** any non-zero count where zero is required, a zero where a plant must be above zero, or
a zero compared count, is a failure; there is no tolerance, because each count is an event the mechanism exists to
forbid. **Scenarios the research covered that the gate must not miss:** a re-add after a removal (Q1), an explicit
end that works and one that is uncited (Q2, and the first gate's I4), a bounded against an unbounded wait (Q3,
reported), and a derived view read after its base changed (K1, K3).

## 6. Step 4c — results, against the pre-registration at c1ef3e0f

Run of `scripts/mc_cl911_897_redo.py` as committed at 739a34a8 (alone, after the pre-registration c1ef3e0f),
2026-11-20, fixed seeds 20261121 + range(20) at 25 worlds each (500 worlds), and the fresh seed 132956016 drawn by
the run (25 worlds). Artifact `artifacts/mc_cl911_897_redo.json`. **Verdict GREEN on the fixed seeds and on the
fresh seed: all 13 checks pass.** Nothing was re-tuned; the gate ran once at full size.

| criterion | required | fixed seeds (500 worlds) | fresh seed |
|---|---|---|---|
| P1 A1: session poolings admitted / unreferenced admitted / valid refused | 0 / 0 / 0 | 0 / 0 / 0 of 1,508 attempts | 0 / 0 / 0 |
| P1 plant A5: session poolings admitted | > 0 | 1,508 | > 0 |
| P2 A2 on the live board's 339 real releases | misreads > 0 | 4 give-backs read as poolings, 0 missed (6 true) | (live, same) |
| Q1 B1: hands of a pooled cluster, all routes | 0, refusals > 0 | 0; 159 refused as POOLED | 0 |
| Q1 plant B2: typed hands of a pooled cluster written | > 0 | 156 | 10 |
| Q2 B5: poolings ended uncited by a non-session process | > 0 | 38 (74 by any unobserved route) | 2 |
| Q3 (reported) free picks handing nothing | — | 1,231 with a pooling standing, 1,214 of them handed only because of it; 375 with none | — |
| K1 C7: finished submitted hands printed as work | 0 | 0 of 4,248 readings | 0 |
| K1 plant C1 | > 0 | 978 | 55 |
| K2 C7: open joined rows on no line | 0 | 0 of 3,654 | 0 of 193 |
| K2 plant C6 | > 0 | 3,654 (every one) | 193 |
| K3 C7 differs from C1 where every joined row is open | 0, compared > 0 | 0 of 3,004 | 0 of 156 |
| K4 C7: open dispatched hands off every line | 0 | 0 of 58,576 readings | 0 |
| K5 shipped functions | true | true | true |

### What the results decide, by the pre-registration's own words

- **R-CL911-1 stands as recommended (A1 as built).** Nothing of 4.3 overturns it: A1 refused every session and
  every unreferenced pooling and admitted every valid one; A5 admitted every session pooling; A2 misread four of
  the board's real give-backs as poolings. The step-1 reading that A2's strict form would miss F19's first
  release is not what the pre-registered loose form did: it missed none and read four give-backs wrongly, the same
  verdict by the other error.
- **R-CL911-2 stands as recommended (B1 as built, stall stated).** B1 wrote no hand of a pooled cluster over 4,660
  hands by every route; B2 would have written 156; B5 would have let a non-session process end 38 poolings with no
  reference. Q3 is the cost Iyer and Druschel named, shown as a mechanism: where nothing was handed while a pooling
  stood, the pooling alone explained it in 1,214 of 1,231 picks. The worlds pool far more often than the estate
  does (E weights), so this is not a rate for the estate; it says the stall is real whenever the batch runs down
  to pooled clusters, and that it lasts until the coordinator acts. It goes to him as the stated limit, with the
  timeout question.
- **R-CL897-1 is AMENDED to C7, as recommended.** C1 printed finished submitted hands as work 978 times (the plant,
  so the step-1 break is the mechanism, not today's board); C7 printed none, hid no open joined row (C6 hid all
  3,654), equalled C1 in every one of 3,004 readings where every joined row was open, and left no open hand off the
  lines. C7 is built under CL-952 (logged through the door, vault row cafecaae) through the shipped path, and must
  pass K1 to K4 there.

**Agreement:** the three legs agree on all three asks. The stores (step 1) broke every option but A1, B1 and C7;
the A-graded sources (Shapiro et al.; Saltzer and Schroeder; Iyer and Druschel read against B1) support A1's shape
and single writer and B1's single check point; and the pre-registered simulation confirmed each survivor and every
plant. They disagree in one place, kept rather than resolved: Iyer and Druschel bound every wait, and B1's is
bounded only by the coordinator; the simulation shows that stall is real (Q3). Psychological acceptability argues
against refusing his own typed hand; the measured route he typed is idle since 2026-11-13.
