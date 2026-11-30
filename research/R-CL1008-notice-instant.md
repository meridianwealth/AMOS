# R-CL1008 — the notices record's `at`, never filled, and its `on`, read once at arming (F250, K16)

Session A1, worktree wt-A1, 2026-11-30. Cluster F250-IDLE-SESSION-WAKE (third hand, rows CL-926 and CL-940,
both built and FIXED; the hand's work was their fold). Found while measuring the two built mechanisms on the live
stores before folding them, and logged through the door as CL-1008 (K16 SLOT-NEVER-FILLED) into F250, whose
mechanism it is.

## Route (R4)

**The claim, with its file and quote.** `tools/hooks/notice_wait.py` `run`:
`SS.post_timer_if_due(live, last_turn_end=last_turn_end(), now_epoch=utc(), on=on)` and
`SS.mark_delivered(live, [n["id"] for n in got], by=session, on=on)` pass no `at`, so
`adaptive_apex/governance/session_state.py` `post_notice` and `mark_delivered` write their default `at: str = ""`.
`main` reads the date once, *"the date is read HERE, once (S8)"*, before a wait of up to 43,200 s.

1. **Our own cached data.** `data/governance/session_notices.jsonl` (live tree), 750 rows, 2026-11-20 to
   2026-11-30: `at` empty on 375 of 375 notices and 375 of 375 deliveries. `session_states.jsonl` beside it,
   written by `tools/hooks/turn_state.py`, carries `at` on 1,213 of 1,213 rows. The omission is this path alone.
2. **The failing thing's own docstring.** `post_timer_if_due`: *"The notice is the record of every timer wake, so
   the timer's spend can be counted from it."* `run`: *"`now` and `sleep` are injected (S8: the core reads no clock
   of its own)"*; and `utc` is already injected and read at every poll. The docstring does not declare `at` as
   deliberately empty; `post_notice`'s *"ids are unique within the record without a clock"* explains the ID, not
   the empty field.
3. **Provenance and its scope.** Addendum 1397 (parts 1, 2, 4) and 1406 (part 3) built the record; neither names
   `at` as a stated gap. Clause (c) does not arise: no gap is declared.
4. **Who consumes the value.** Grep of `adaptive_apex/`, `tools/`, `scripts/` for `session_notices`,
   `notices_path`, `SS.pending`, `post_notice(`: only `session_state.py` and `notice_wait.py`. Nothing reads `at`,
   so nothing computes a wrong answer today. What is lost is a measurement: CL-926's LEFTOVERS (addendum 1388)
   named *"how truly a session declares its state, and what it does on a blind wake"* as measurable only after a
   build, and a wake's answer time needs the instant of post and of delivery.
5. **The store that records what happened.** As in 1. The `on` defect cannot be shown from the store: the
   instant that would show it is the empty `at`. It is read from the code (step 2's quote) and planted.
6. **The ledger.** No disposition for an empty `at` exists (grep of `MILESTONE_LEDGER.md` for `session_notices`).
7. Not needed. **Answered at step 4** (consumer: none) and the claim **survives**: a field every row carries and
   no row fills, clause (b).

## Check what exists (S3)

`tools/capability_inventory.py --check notice` (27 modules, none an instant helper for this record) and
`--check utc_stamp` (only the new one). Grep for `def (utc_stamp|iso_z|utc_iso|now_iso|iso_utc)` in
`adaptive_apex/`: none before this build. `turn_state.py` formats its instant inline
(`isoformat(timespec="seconds").replace("+00:00", "Z")`); the new `session_state.utc_stamp` writes the same form.

## Own measurement (drill step 10) — measured on the live store, 2026-11-30 ~18:20Z

Derived from data, `data/governance/session_notices.jsonl`: 346 timer notices; their `ref` idle seconds put 343
at the ruled 30 minutes (240, in 1,800-1,900 s) or 55 minutes (103, in 3,300-3,400 s), and 3 elsewhere (2,132,
2,932, 3,001 s: day/night boundary crossings, the night's 30 minutes read at the moment of waking per
`timer_due`). About 37 a day on full days against a ruled maximum near 38 (13 night hours / 30 min + 11 day hours /
55 min). So the timer does what was ruled; only its record is incomplete. 29 claim_released notices.

## Differential (drill step 4)

- **G1, the waiter does not pass the instant it holds** (the fix's reading). Separating evidence: `utc` is
  injected and called at every poll in `run`; `turn_state.py` writes `at` on the same kind of event.
- **G2, `at` is deliberately clockless by S8.** Rejected: S8 governs decision paths and says *thread the clock as a
  parameter*, which `run` already does for `utc`; the hook's `main` reads the wall clock and passes it in.
- **G3, the record should not carry `at` at all** (drop the field). Rejected: CL-926's open measurement needs it,
  and the sister record carries it.

## Gap (R3)

**Missing:** the instant of each notice the waiter posts and each delivery it marks, and the date of that instant.
**Today:** the date the waiter was armed, and an empty `at`. **What the mechanism does that the check does not
require:** every delivery row, including deliveries of notices posted by others (claim releases), now carries the
instant it was delivered, so the wait of any notice the waiter delivers is readable against its post; the plants
only require the timer and one delivery.

## Classification (drill step 6)

None of the stop classes: no money, venue order, universe, compliance, §51/§46.3 amendment, append-only rewrite,
external send, or new number in a decision path. A record field filled on a governance hook. No ruling needed.

## Pre-mortem (drill step 7)

Assume this failed in a month: (a) the amos-assistant waiter runs from the main tree's
`${CLAUDE_PROJECT_DIR}`, so the fix lands only when master reaches that tree; until then rows stay blank (a
reader must not read old blank rows as a defect of the new code). (b) A claim_released notice's own post still
has no instant: `fold_claims.release` records only `on` (it reads no clock), so its post row stays date-only;
stated as a limit, not fixed here (the claims ledger is another owner and carries the same date-only form).
(c) `int(epoch)` truncation: tested.

## Research, graded (drill step 8)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | RFC 3339, *Date and Time on the Internet: Timestamps* (IETF, 2002; standards-track, not a seller) | `YYYY-MM-DDTHH:MM:SSZ` is the profile for UTC instants in records | the form only |
| A | Akidau et al., *The Dataflow Model*, VLDB 2015 (peer-reviewed, widely replicated in practice) | event time and processing time differ; a record should say which it holds | here the event IS the poll (a timer wake, a delivery), so processing time is the event time; a claim release's event time is not the waiter's to know, hence the limit in (b) |
| B | Kleppmann, *Designing Data-Intensive Applications*, ch. 8 (2017; practitioner book, sells the book) — **the other way** | wall-clock stamps mislead across machines (skew, jumps) | one machine, one clock, writer and reader on the same host: the objection does not bite; noted, not dismissed |

Decided on A; B shaped the scope (one host).

## Reconciliation (drill step 9)

Code: the timer runs as ruled; its record omits the instant and pins the date at arming. Vault: CL-940's Status
says the timer is *"delivered by its notice waiter ... which reads the latest turn end at every poll"*, true, and
says nothing of the record's instant; CL-926/CL-940 read *"NOT WIRED"*, which is **stale**: the hooks were wired at
66d48b6d (Hussain's "wire it", amos-assistant committing) and have written 1,213 state rows and 375 notices since.
Research: agrees with the code's own sister record (`turn_state.py`). The disagreement is an unbuilt intent (a
field declared and never written), not an overturned assumption.

## Simulation leg (drill step 13)

**Simulation leg (planted run):** tests/test_cl1008_notice_instant.py

No figure, threshold or policy moves, so no Monte Carlo gate. The fix writes two fields; the timer's schedule, the
re-prompt cap and the notices' delivery are unchanged (CL-940's 11 tests pass unchanged).

## Build and proof

`session_state.utc_stamp(epoch)` (the turn record's form); `notice_wait.run` stamps each poll with
`utc_stamp(utc())` and uses that instant's date for the timer notice and the delivery; without an injected `utc`
the core reads no clock and keeps the given date (S8). Plants `tests/test_cl1008_notice_instant.py`: on HEAD 3
failed, 2 passed (the twin and the S8 fallback green); with the fix 5 passed; with `tests/test_cl940_assistant_timer.py`
16 passed.

**Agreement:** the live store (375 of 375 blank), the code (the instant held and not passed) and the sister record
(1,213 of 1,213 stamped) agree on the gap; they DISAGREE only on what the vault says of wiring (NOT WIRED, stale
since 66d48b6d), corrected by dated notes in the two Status cells. Limit carried: a claim-release notice's own
post row stays date-only.
