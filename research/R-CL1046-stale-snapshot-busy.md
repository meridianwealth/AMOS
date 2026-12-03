# R-CL1046 — the dispatcher read a queued close's stale snapshot as live

F160-LIVE-DISPATCHER, row CL-1046 (eng, needs_ruling no; vault 3c874edf, door 78c2374d). Session A5, worktree wt-A5,
2026-12-03. Handed by amos-assistant: *"read the hand's current open rows, not the job's snapshot; plant your -269
case; twin a genuinely reopened close"*.

## Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/dispatcher.py` `hand_busy` (at 78c2374d):

    stale = sorted((j for j in mine if j.state in CQ.ACTIVE and j.stale), key=lambda j: j.submitted or "")
    if stale:
        ... return (f" ({REOPENED}: its close {j.id} is {j.state} while {named} ...

The steps, in order:

1. **Cached data.** The close queue, live (`close_queue.jsonl` under the live root): `-269` carries
   `{"event": "staled", "rows": ["1025", "1035"], "t": "2026-12-02T20:29:51Z"}`, and `-274` carries `["996"]`
   (21:49:32Z). Neither has an `unstaled` row since.
2. **The failing thing's own docstring.** `hand_busy` says *"an active close the runner found STALE (its `staled`
   rows, `Job.stale`) does not hand the work back. Its rows are open, so the close is certain to fail R"*. That
   reasoning rests on the rows being open. `Job.stale` is not a reading of whether they are open.
3. **The provenance and its scope.** `close_queue.Job.stale` is documented as *"the cluster's rows the runner last
   found OPEN while this close waited (its `staled` event), [] when none or after an `unstaled` event"*. `tick`
   writes `unstaled` only inside its start loop, when that close's turn comes (`close_queue.tick`). Its scope is
   therefore "open at the close's last turn". It is not "open now".
4. **Who consumes the value.** `busy_hands` -> `freedom` (the dispatcher's free reading), `assignments.hand` (the
   one writer's one-hand refusal), `building` (the ALONE hold), and `extra_hands` (the nightly's EXTRA_HANDS).
   Every one of them reads "is this session's hand still its work NOW".
5. **The store of what happened.** The register: CL-1025 and CL-1035 are folded (c5fc8087, e223c3f9) and CL-996
   is folded (529c640f). `close_queue.cancel_refusal`, reading the register now, refused both cancels with *"its
   rows are folded now, so it is no longer stale"*.
6. **The ledger.** CL-1001's R1 (R-CL1001-1 option A, PROVISIONAL) rules that the owner of a close whose rows are
   open is busy. It does not rule that a snapshot governs.

Answered at step 5, under clause (a). Two owners of one fact contradict each other: `cancel_refusal` reads the
register now, and `hand_busy` reads the runner's last snapshot. That contradiction is the finding. The ruling
(step 6) is about rows that are open, so the register read now is the owner of record.

## Differential

- **G1, the reader (chosen).** `hand_busy` decides from `Job.stale`, a snapshot whose scope is "the last turn".
  Evidence: the live reading at 78c2374d. A5's `busy_hands` named CL-1025 and CL-1035, both folded. A3's named
  CL-996, folded. The same reader given the rows now read F142 free.
- **G2, the record.** The runner should write `unstaled` as soon as a stale close's rows fold, at every tick and
  not only at the close's turn, so `Job.stale` would be live. Evidence against G2 as the whole gap: (i) a runner
  holding only stale closes stops (`tick`'s docstring), and nothing restarts it until the next command, so the
  record can lag without bound; (ii) a row that joins AFTER the snapshot (CL-1046 into F160 while -269 waits; CL-1040
  into F22 while -420 waits) is in no snapshot at all, so a live snapshot still misreads it as free; (iii)
  `held_reading` (REOPENED for the batch proposal) already reads the rows now, so the dispatcher held two
  definitions of REOPENED. G2 would make the snapshot fresher, but not right. It stays a LEFTOVER: `close_queue
  status`'s `held_stale` count reads the same snapshot.

## Gap (R3)

**Missing:** a way for the one-hand reading to see which of a hand's rows are open NOW. **Today without it:** a
session whose rows folded after its close was staled reads busy until that close's turn comes, which can be days
with 35 closes queued. `assignments.hand` refuses it every hand (A5 and A3 on 2026-12-03, with batch B-2026-12-03's
11 clusters waiting). In the other direction, a row that joined after the snapshot reads free, and its owner can be
handed a second cluster while an unbuilt row sits behind a close that is certain to fail R.

## Classification

Not money, not a venue order, not the universe or compliance. No §51 or §46.3 amendment, no append-only rewrite, no
external send, and NO NEW NUMBER in a decision path. A reading is moved onto the store the ruling already names.
Engineering, needs_ruling no. CL-1001's R1 stays PROVISIONAL as ruled, and this build does not touch its status.

## Pre-mortem

Assume the fix failed in a month. Why?
1. **The register read is slow or unreadable** (6-12 s, `open_rows_now`). Mitigation: it is read once, lazily, only
   when a hand has an active close. Unread answers None, and the snapshot then stands (fail-closed, as before).
2. **A fold note disposes a row the register still shows open**, so a hand that check R would pass reads busy.
   Mitigation: the CLI passes `handoff_check.noted_reader()`, the reader the runner's stale test and `read_world`
   use (CL-1019).
3. **One caller left on the snapshot**, so two readers disagree again. Mitigation: `read_world` passes one
   `open_of` to `freedom`, `building` and `held_readings`, and keeps it on the `Reading` for `dispatch`'s re-check
   and `assignments.hand`. The CLI's hand passes `live_open_of`. The callers left without one are pure ones and the
   nightly's EXTRA_HANDS, which read as before (a LEFTOVER, named).
4. **The wider reading makes sessions busy that read free before**: an active close with a row joined after the
   snapshot. That is intended (CL-1001 R1's own reason). It surfaced CL-1040 in A5's F22 (-420) on the first live
   read.

## Research

No external research bears on it. This is a reading moved onto the store of record (R4 step 5), the same class as
CL-1025 (addendum 1553). One general A-grade principle is cited for the shape, not to decide it: a cached
derivation must not be read past its scope (time-of-check versus time-of-use, CWE-367). It is the same rule the
estate already applies to the cancel (`cancel_refusal`, R-CL1001-1 R4).

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | MITRE CWE-367, Time-of-check Time-of-use race (standard taxonomy, widely replicated) | a state checked at one time and used later can have changed | general; motivates reading at use |
| D (our own code, R-CL1001-1 R4) | `close_queue.cancel_refusal` (this repo) | the cancel already reads the register now and refuses on unread | same fact, other reader |

Source arguing the other way: G2 above (fix the record, not the reader). It holds for `close_queue status`, and it
fails for rows that join after the snapshot.

## Reconciliation

- **Code:** two readers of one fact. `cancel_refusal` and `held_reading` read the rows now. `hand_busy` read the
  snapshot.
- **Vault:** CL-1001 R1 rules busy-while-rows-open. The CL-1046 row names the snapshot as the defect.
- **Research:** read at use.
- **Where they disagreed, and why:** an unbuilt intent. `hand_busy` was written before `open_rows_reader` existed
  (CL-1019 added it for `held_reading`), so it took the only reading at hand.

## Measured on this tree

Live board and queue (read-only, `assignments.load()`, `close_jobs()`, 2026-12-03 ~01:00Z,
scratchpad `live1046b.py`):

- A5, snapshot: `F160#6 REOPENED ... CL-1025, CL-1035 are open`, rows the register shows folded.
- A5, rows now: `F160#6 REOPENED ... CL-1046 is open` (true: this build's row) and `F22#9 REOPENED ... CL-1040 is
  open` (true: CL-1040 OPEN in the register under F22, never staled).
- A3, snapshot: `F142#4 REOPENED ... CL-996`. Rows now: F142 not busy. F72#8 (no close submitted) stands.

## Simulation

**Simulation leg (planted run):** tests/test_cl1046_stale_snapshot_busy.py

No Monte Carlo: no figure, threshold or policy moves. The busy predicate keeps its rule (busy while an active close's rows
are open). Only the source of "open" changes.

## Break-test (seven items)

Reused holdout: n/a, no fit. Hindsight labels: n/a. Small N per cell: n/a. Uncounted trials: none run. Cost
differences: one register read per hand CLI call, only when the session has an active close. Settled ruling
re-opened: none. CL-1001 R1 is applied as ruled, and its PROVISIONAL status is untouched. Existing module
duplicated: none. `live_open_of` wraps `open_rows_now` (CL-952). It reads the same both-copies register as the
runner's `stale_reader` (tools/close_queue.py), which is a tool module the library cannot import (CL-731).

**Agreement:** code, ruling and live measurement agree. The snapshot misread two free owners, and the rows now
read them right and found one real unbuilt row (CL-1040). The legs disagree only on G2, which is kept as a
LEFTOVER.
