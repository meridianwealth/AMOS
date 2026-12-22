# R-CL1521 — when did a claim's holder or waiter last act? (F247, session A14, 2026-12-22)

Row: CL-1521 (vault row 530aba6, logged through the door 2026-12-22; door lines 920599e9). Owner eng, needs
ruling no, K00:design.

## Route (R4)

**Claim, with its file and quote.** `adaptive_apex/governance/fold_claims.py`, `claim`: the row written is
`{"verb": d.verb, "session": session, "cluster": cluster, "units": d.units, "on": on}` plus context/holders;
`on` is `_dt.date.today().isoformat()` (`tools/fold_claim.py`, "THE ONE CLOCK READ"). No time of day, and
`tools/fold_claim.py status` printed HELD/WAITING with no reading of when either last acted.

1. Own cached data: the live claims ledger (6,054 rows at the build read, sha256 prefix c41b9f8d388466e5):
   0 rows carry a time of day; 2,363 carry `context` (the Claude Code window, F172 / CL-692). **Step 1
   answered part of the claim and corrected the row:** the estate already RECORDS that a session acted, in
   two stores the claims board never read: `data/governance/hook_heartbeat.jsonl` (5,446 rows from
   2026-11-11, one per window per UTC hour, `hook_liveness.py`) and `data/governance/session_states.jsonl`
   (7,185 rows from 2026-11-20, one per named turn end, `session_state.py`). The fault's "nothing records ...
   when its session last acted" is too strong: nothing READ it for claims. The gap is the reader plus the
   row's own missing time.
2. Docstring: `fold_claims.py` says "No wall clock is read here ... the date on a row is passed in from the
   CLI edge" — determinism, not a decision against recording a time.
3-6. No provenance, consumer, store or ledger entry rules liveness out of the board. The defect claim survives
   as narrowed in 1.

## Check what exists (S3)

`capability_inventory.py --check`: heartbeat (25 modules), liveness (30), "last acted" (none), stale_claim
(citation_check only, unrelated). Read: `governance/hook_liveness.py` (the heartbeat and its reader, F151 /
CL-633), `governance/session_state.py` (declared states, F250 / CL-926), `reporting/crew_activity.py`
(activity per crew, not per claim). None reads the claims fold. Built: a reader over the two existing stores,
not a third liveness record.

**Found at step 14, after the first draft of this section:** `scripts/fix_loop.py dead-holders` (F148 /
CL-615, `build_progress.dead_holders`) already reads the claims fold against the Claude Code session
registry, asking the operating system whether each HOLDER's process still runs. It is not duplicated: it says
DEAD only when the process is gone, reads a live-but-silent process LIVE (the assistant's 10-hour idle holder
of 2026-12-22 is that case), and reads no waiter. The two answer different questions; `status` now points at
it, and neither releases anything. The inventory checks on "heartbeat", "liveness" and "last acted" did not
surface it (its docstring says "dead holders"); recorded as the step-3 miss.

## Differential

- **G1 the row lacks a time** (the fault as logged): fix by writing `at` on every row. Evidence against it as
  the whole gap: a holder BUILDING writes nothing to the claims ledger between claim and release (it does not
  re-claim), so a row time says when it CLAIMED, not when it last acted. On the live board 2026-12-22 every
  holder's claim row was hours old while its window beat within the hour.
- **G2 the board reads no liveness record** that exists: heartbeat by window and turn ends by name. Evidence
  for: both stores cover every estate session since 2026-11-20; the live status, read through them, puts all
  8 holders ACTING at 19:15Z (0.0-0.1h).
- Separating evidence: the live A14 row itself. Its claim row (19:0x) and its last declaration (18:17Z,
  WAITING-CLEAR, the PREVIOUS window) disagree; the heartbeat of the NEW window says acting. Both G1 and G2
  are real; G2 is the larger. Built both, with G2 reading G1's `at` as one of its three times.

## Gap (R3)

Missing: a reading, per held or waiting key, of when its session last acted. Today: the board shows HELD/
WAITING with a date-only record, and a dead holder or waiter reads exactly like a live one until a person
releases it by hand.

## Classification

Not money, a venue order, the universe, compliance, a §51/§46.3 amendment, an append-only rewrite or an
external send. **No new number in a decision path:** the reader decides nothing (`decide` does not read it)
and releases nothing. Its one boundary, ACTING = the newest evidence in `now`'s UTC hour or the one before, is
derived from the heartbeat's own resolution (one row per window per UTC hour; `hook_liveness.judge_session`
covers a call by a beat in its hour or the next), not chosen. A stale-claim rule that ACTS on silence would
need a bound and is a ruling; not built.

## Pre-mortem

"In a month this failed because...": (a) the reader showed a dead session ACTING because a different session
reused the name's window ids — guarded: windows join only through the claims ledger's `context` and the
declarations' `session_id` for that name; (b) it showed a stale declared state (seen live: A14's pre-clear
WAITING-CLEAR) — fixed and pinned, a declaration from an earlier window than the newest beat is not shown;
(c) a session without the hook wired reads UNMEASURED and someone reads that as dead — the words say
UNMEASURED, never live or dead; (d) the extra `at` key broke a reader of claim rows — no reader enumerates the
row's keys (grep), fold of rows without `at` pinned by a twin.

## Research (graded; research-leg, full text where reached)

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | Burrows 2006, The Chubby lock service, OSDI, §2.8, §2.4 (full text, usenix.org html) | Liveness is the SESSION's, not the lock record's: "the client's handles, locks, and cached data all remain valid ... provided its session remains valid" (§2.8, KeepAlives). Silence frees a lock after a lock-delay, "an imperfect but easier mechanism" than sequencers (§2.4) | advisory coarse locks held hours or days, automatic clients |
| B (the PostgreSQL project sells nothing; vendors build on it) | PostgreSQL docs, current: pg_locks `waitstart`, pg_stat_activity `state_change`, `lock_timeout`, `idle_in_transaction_session_timeout` (full pages) | The lock row times only a WAIT ("null if the lock is held"); a holder's liveness is read from its session's activity row. Every timeout is off by default ("A value of zero (the default) disables"); setting `lock_timeout` globally "is not recommended" | one server; a dropped connection is a strong death signal |
| B (self-published; sells a book, DDIA) | Kleppmann 2016, "How to do distributed locking" (blog, full text) — **argues the other way on expiry** | "timeouts are just a guess that something is wrong"; expiry without a fencing check at the resource is unsafe, since a paused holder keeps acting | locks for correctness; pausable processes |
| NOT USED | Gray & Cheriton 1989, Leases, SOSP, DOI 10.1145/74850.74870 | full text not reached (scans without text, refused hosts) | |
| NOT USED | Chandra & Toueg 1996, JACM 43(2), DOI 10.1145/226643.226647 | full text not reached | |

Burrows graded A: peer-reviewed at OSDI and replicated in practice by ZooKeeper (not replicated in this
run). Decide on A, let B shape: liveness read from the session's own activity (Chubby, PostgreSQL), not stamped on
the lock row alone; silence REPORTED, not acted on (PostgreSQL's default; Kleppmann's warning that a timeout
is a guess, and our holders are sessions that pause for hours waiting on a person and then resume).

## Reconciliation

Code (what runs): claims rows date-only, status reads no liveness; heartbeat and declarations recorded and read
only by their own health readers. Vault (what was ruled): CL-926 / R-CL926-* ruled declared states and wakes;
nothing ruled a claims liveness reader or a stale-claim release. Research: session-level liveness, expiry only
deliberately. They disagree only on the fault row's wording ("nothing records"): a stale reading of the
estate, the stores postdate the claims ledger's design (2026-10) and were never wired to it — an unbuilt
intent, not an overturned assumption.

## Measured on this tree

Live root stores, read 2026-12-22 19:15Z, read-only (`scratchpad cl1521/measure.py`; status through the
built code): 8 held, 0 waiting; all 8 ACTING (newest evidence 19:07-19:12Z); 5 by heartbeat, 1 by turn end;
3 (A10, A11, A14) carried a declaration from an earlier window, now suppressed. The earlier wait-episode
measure in the door row (568 episodes, 13 spanning a day or more) stands as the row's evidence.

## Simulation

**Simulation leg (planted run):** tests/test_cl1521_claim_liveness.py

None: no figure, threshold or policy moves. The reader is advisory; the one boundary is the record's own
resolution (Classification).

## Break-test before adopting

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: n/a (no fitted figure).
A settled ruling it re-opens: none — CL-926's states are read, not changed; CL-1466's queue is untouched
(`decide` unchanged, twin pinned). An existing module it duplicates: no — it reads `hook_liveness` and
`session_state` records rather than adding a third; it does not reimplement their judgements.

**Agreement:** code, vault and research agree the board should read the session's own activity and decide
nothing on it; they disagree only with the logged row's "nothing records", which the store read corrects.

## Plants and twins

`tests/test_cl1521_claim_liveness.py`: plants (RED on HEAD 3d00e78cd, 5 of 6 tests red at that commit):
`test_plant_claim_and_release_rows_carry_their_time`, `test_plant_silent_holder_and_dead_waiter_read_silent`,
`test_plant_status_prints_each_keys_last_act`; twins: `test_twin_rows_without_at_fold_and_decide_as_before`
(green on HEAD), `test_twin_acting_session_reads_acting`, `test_reader_reads_no_clock`,
`test_a_declaration_from_an_earlier_window_is_not_the_sessions_state` (added after the live read).
