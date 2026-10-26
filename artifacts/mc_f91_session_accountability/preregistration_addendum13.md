# F91 / CL-388 — pre-registration addendum 13, written before its code

Written 2026-10-26 by adaptive-apex-oneclick-prod-18, before any code below.
The code at the time of writing is HEAD b1557241. This file's SHA-1 goes
into `prereg_addendum13_sha1.txt` beside it.

## The defect (CL-388, measured 2026-10-23 by prod-07, reproduced 2026-10-26)

The assignments ledger has no event that moves one ROW from one cluster to
another. `fold` builds an assignment's `all_rows` from its handed rows plus
every `row_added` event, and no event takes a row away. `withdrawn` retires a
whole KEY.

CL-384 was logged into F35-SITTING-RULING-ROUTE (`row_added`, 2026-10-23).
Hussain's ruling (ledger addendum 873, option a) then moved it to its own
cluster, F111. The board already places it in F111, and F111 was handed with
it. Reproduced on 2026-10-26 at HEAD b1557241, running
`tools/handoff_check.py F35-SITTING-RULING-ROUTE --no-tests` printed
`BAD R  open row(s) ['CL-384']` beside `ok  B  board DONE`. As a result, F35's
assignment can never close.

## The rule (design D2)

1. A new event, `row_moved`, carries: cluster (the source), row, moved_to,
   session (the source assignment's), by, on, why. The library refuses the
   event when any of the following holds:
   - a field is blank;
   - moved_to is the source cluster;
   - the source has no assignment, or its current assignment is WITHDRAWN;
   - the row is not among the current assignment's rows.

   The CLI (`tools/assignments.py move`) also refuses when the board does not
   place the row in moved_to. The board is the owner of MEMBERSHIP, and the
   event records only where ACCOUNTABILITY moved.
2. In `fold`, a `row_moved` takes the row out of the current assignment's
   `all_rows` and records it in `moved_out` (row -> {moved_to, on, by}). A
   later `row_added` of the same row into the same cluster puts it back.
   Nothing is ever deleted from the ledger, so every reader of `all_rows`
   inherits the move.
3. Check R in the verifier keeps the same formula: board rows plus
   `all_rows`, intersected with the live open rows. When it fails, each open
   row's detail names one of two things:
   - (a) the board places the row in another cluster and no move is
     recorded. The detail names that cluster and the `move` command.
   - (b) a move to Y is recorded but the board still places the row here.
     This is a contradiction between two owners (R4(a)), and the detail
     names it as one.

   R never passes on either. A named block is not a pass.
4. The nightly (`assignment_health.assess`) gains MOVED_UNHELD. It fires on
   a row that was moved out of a cluster's current assignment, is still
   open, and is held by neither the successor's board rows nor the
   successor's current (non-withdrawn) assignment. This has the same shape as
   WITHDRAWN_UNHELD.
5. In `ruled_unheld`, a cluster no longer covers a row that its assignment
   moved out.
6. In `_row_home`, a recorded move overrides the door event's cluster.

## Alternatives, measured against D2 in the gate

- D0 is HEAD's code. It reads the same ledger with `row_moved` ignored and
  has no naming.
- D1 derives membership from the board with no event. An assignment holds a
  row only while the board places the row in that assignment's cluster.

## The Monte Carlo (scripts/mc_cl388_row_move.py)

Seeded random worlds, N = 2000, seed 20261026. Each world has:
- 3 to 6 clusters and 2 to 5 rows each;
- clusters handed with probability 0.8, rows added through the door;
- RULED moves, where the board is updated and the event is recorded with
  probability 0.5;
- the successor holds the row with probability 0.5;
- MISTAKEN board moves (no ruling, truth unchanged) with probability 0.15
  per world;
- rows folded with probability 0.6.

Ground truth is each open row's accountable cluster. Three metrics are
computed per design:

- **U, unclosable and unnamed.** A cluster whose own true rows are all
  folded, but which check R fails without naming any remedy.
- **L, silent leak.** A truly open row that no OPEN, non-withdrawn
  assignment holds, and that no reading names. Readings are R's detail,
  ORPHAN, WITHDRAWN_UNHELD and MOVED_UNHELD.
- **M, silent mis-attribution.** A mistaken board move after which the
  source assignment no longer counts the row, and nothing names the
  disagreement.

**Pre-registered predictions.**
- D2 reads U = L = M = 0 over all worlds.
- D0 reads U > 0.
- D1 reads L > 0 and M > 0.

The gate is GREEN only if all three predictions hold. The D0 and D1
predictions are the power check: they show the metric can see the defect it
exists for.

**Twin plants** (in tests/test_f91_session_accountability.py, Q15-Q20):
- Q15: the live F35 shape. A row is added and then moved; R holds. Twin: no
  move recorded, R BAD naming the board cluster and `move`.
- Q16: the move is refused when the row is not held, when moved_to equals
  the source, when the source is WITHDRAWN, and when `why` is blank.
- Q17: a recorded move with the board still placing the row in the source.
  R BAD naming the contradiction.
- Q18: MOVED_UNHELD fires when the successor holds nothing. Twin: the
  successor is handed, and the finding is silent.
- Q19: a row re-added after a move is held again.
- Q20: the live-ledger break test on a COPY. Planting the CL-384 move makes
  F35's R hold. The live ledger is never written.

On HEAD's code, Q15, Q17 and Q18 must be RED. Their twins must hold on both.
