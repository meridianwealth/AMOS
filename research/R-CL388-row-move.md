# R-CL388: moving ONE row's accountability between clusters

F91-SESSION-ACCOUNTABILITY, row CL-388. Session adaptive-apex-oneclick-prod-18,
2026-10-26. Pre-registration: `artifacts/mc_f91_session_accountability/`
`preregistration_addendum13.md` (sha1 dac900d8), written before any code, and
`preregistration_addendum14.md` (sha1 d4e0cf15), written after the trial runs
and before the registered run. The gate is `scripts/mc_cl388_row_move.py`, and
its record is `run_gate_cl388.json` beside the pre-registrations.

## Gap (R3, named before the build)

**What is missing.** The assignments ledger has no event that moves one ROW out
of a cluster. `fold` builds `all_rows` as the handed rows plus every
`row_added`. No event removes a row. `withdrawn` retires a whole KEY.

**What the system does today without it.** A row re-clustered by ruling stays
in its old assignment forever. Check R reads it open, so the assignment can
never close, and the nightly would read a finished build as owed.

**Measured on the live estate, 2026-10-26, HEAD b1557241.** Running
`tools/handoff_check.py F35-SITTING-RULING-ROUTE --no-tests` printed
`BAD R  open row(s) ['CL-384']` beside `ok  B  board DONE`. The assignments
ledger carries the F35 `row_added` of CL-384 (2026-10-23) and the F111
`handed` row for CL-384 (moved by Hussain's ruling, ledger addendum 873,
option a). This reproduces prod-07's measurement of 2026-10-23.

**What the mechanism does that the check does not require.** It credits the
successor in the same fold. It names the disagreement from both ends. It
refuses a move the board does not show. It names a moved row that nobody
holds (MOVED_UNHELD). It keeps the door event's logger evidence intact. A
build scoped to the check would only drop CL-384 from F35's R.

## Sources, graded

| Grade | Source | What it says, verbatim where quoted | Used for |
|---|---|---|---|
| A | Overeem, Spoor, Jansen, Brinkkemper, "An empirical characterization of event sourced systems and their schema evolution — Lessons from industry", *J. Systems and Software* 178 (2021) 110970; grounded theory over 19 systems, 25 engineers, transcripts on Mendeley Data (doi 10.17632/dgbxyn7yw3.1) | In-place transformation "updates events to resemble the new schema, and thus forces ESSs to forgo of immutability"; "In-place transformation should only be used by those systems that do not require immutability or an audit log." Liabilities named: "Mutability of events (E22)", "Risk of data-loss (E8)". Rebuilding projections "can become a bottleneck". New event versions carry "Application logic pollution (E7, E9, E16)". | The decision: never edit the `row_added` in place. Add one event type and absorb it in the ONE fold, so no reader branches on it. |
| A | Helland, "Immutability Changes Everything", CIDR 2015; CACM 59(1), Jan 2016 (peer-reviewed position paper; the principle is centuries of accounting practice) | "Accountants don't use erasers; otherwise they may go to jail. All entries in a ledger remain in the ledger. Corrections can be made but only by making new entries in the ledger." "Observations are recorded forever (or for a long time). Derived results are calculated on demand." | The correction is a NEW entry (`row_moved`), and the state stays a fold, never stored. |
| B | Young, *Versioning in an Event Sourced System* (Leanpub, self-published; the author founded EventStore and sells consulting and training). Chapters "Why can't I update an event?" and "Whoops, I Did It Again" ("Accountants Use Pens", "Types of Compensating Actions") | The table of contents and the publisher's description were read; the chapter text was not. Grade B, used to shape the decision only. | The compensating-action shape: the move compensates the earlier add and never deletes it. |
| B | Fowler, "Retroactive Event" (martinfowler.com/eaaDev, 2005, with Cartwright; the author sells books and consulting). Read through InfoQ's summary only, not the page itself | A correction is applied by "rewinding and replaying corrected events" or "a parallel model". | Considered and not adopted: there is nothing to replay, because a fold of the whole ledger is cheap here (hundreds of rows), which is Overeem's projection cost at its smallest. |

**Argues the other way.** Overeem et al. record practitioners who chose
in-place transformation for its simplicity and who found new event types
pollute application logic. The estate's own R-002 argues against a second
record of membership: the board already moved CL-384, and an event is a
second owner that can drift from it. Both are answered under Reconciliation.
Neither was dismissed.

## Differential

There are three candidate designs, each measured on the same 2,000 seeded worlds.

- **D0, HEAD.** Unchanged code. It reads the same ledger with `row_moved` ignored.
- **D1, board-derived.** No event. An assignment holds exactly what the board
  places in its cluster. This is R-002's single source taken literally.
- **D2, the build.** One event, folded once, credited to the successor. Both
  ends name a board/ledger disagreement. MOVED_UNHELD covers a moved row with
  no holder.

Registered run (seed 20261026, N = 2,000; fresh seed 777 agrees):

| design | U (unclosable, unnamed) | L_held (silent leak) | M_silent (silent mis-attribution) | M_agree (LIMIT) |
|---|---|---|---|---|
| D0 | 205 | 0 | 0 | 4 |
| D1 | 13 | 111 | 31 | 87 |
| D2 | 0 | 0 | 0 | 1 |

D1 leaks: 111 rows were truly open and held by nobody, and nothing named
them. That is exactly the failure F91 was built to end, which is why R-002
taken literally is refused here. D0 is the defect itself: 205 clusters were
finished and could not close.

## Pre-mortem

**"It goes wrong because ..."**

1. **A ruled move is never recorded.** D2 keeps the row on the source and
   names the board location and the `move` command in R. The block is named,
   never silent (scenario S2).
2. **The board is edited by mistake.** This is the F46 re-render class. Both
   ends name the disagreement (S6, and R case (c), which the Monte Carlo found
   missing at trial: U = 2 of 300 before the fix).
3. **A second error undoes the first** (an unrecorded move, then a board
   edit back). The board and the ledger then agree, so no two-record design
   can see it. This is the 1-in-2,000 M_agree, and it is stated as a LIMIT.
   The row is still HELD, never leaked.
4. **The excuse judge reads a moved row's logger from the wrong event.** A
   `row_added` on the successor would have replaced the door event. The
   credit is therefore folded from the move itself, and `_row_home` keeps the
   door event while naming the successor as home (pinned by a test).
5. **A new event type pollutes readers** (Overeem). There is one fold, and
   every reader reads `all_rows`. No reader outside `assignments.py` branches
   on `row_moved` except `_row_home`, which needs the home.

## Route (R4)

The steps were taken in this order:

1. **Cached data first.** The live ledger was read: the F35 `row_added` and
   the F111 `handed` rows for CL-384.
2. **The failing thing's own docstring.** `assignments.py` says `withdrawn`
   retires a KEY, never work. Nothing covers a row.
3. **The consumers of the value.** These are check R, the nightly's ORPHAN,
   WITHDRAWN_UNHELD and RULED_UNHELD, `_judge_reds`, `_row_home` and the
   scoreboard.
4. **The ledger.** Addendum 873 records the ruling that moved the row.

Only then was external research done. The defect claim survives every step,
with its file and its quote given in Gap above.

## Reconciliation

- **Code.** `fold` had no remove event. Check R reads the board plus
  `all_rows`.
- **Vault.** The board (fold_clusters) already moved CL-384 to F111 under
  addendum 873, so membership was right and only accountability lagged.
- **Research.** A correction is a new appended entry, the state is derived,
  and an edit in place forfeits the audit log (A, A).

**Why the code and the vault disagree.** The vault had a route for moving
membership (the board, ruled) and the ledger had none for moving
accountability. This is unbuilt intent, not a stale document.

**The reconciled picture.** The board stays the single owner of MEMBERSHIP,
which answers R-002. The assignments ledger owns ACCOUNTABILITY, and the
`row_moved` event records where it went. The CLI refuses a move the board
does not already show, so the event never asserts a membership the board
lacks. Where the two disagree, R names the disagreement (R4(a)) and never
picks a side.

Agreement: the graded sources (append a correction, derive the state), the
measurement on our own ledger (F35 unclosable on CL-384, HEAD b1557241) and
the simulation (scripts/mc_cl388_row_move.py, 2,000 worlds: D2 zero on
every deciding metric, D0 and D1 each failing) agree on D2. They disagree
only on what no record can see, the M_agree double error, which is a stated
limit.

## Classification

- **The fault.** It is a GOVERNANCE accountability-record gap: there was no
  compensating event for a row moved between clusters.
- **The fix class.** An engineering build. `Needs a ruling` reads no on the
  row.
- **R-F91-9, PROVISIONAL, self-resolved.** It sets the move's semantics: the
  event moves accountability only; the board must already show the move; the
  successor is credited in the fold; check R never passes on a
  disagreement; MOVED_UNHELD is AMBER under the same shadow as the rest of
  `HC.governance.assignments`. Break-tested above. It goes to amos-assistant
  for presentation.

## What the trials changed (R3: recorded, not rebuilt on the same reading)

There were four changes, all in pre-registration addendum 14.

1. A board-only row needs no event.
2. Case (c) of R was added.
3. `moved_in` was added.
4. The registered L counted never-handed rows that no design can hold, since
   D0 and D2 read it identically. L is still reported and its verdict is kept
   RED as registered. The decision reads `L_held`.

The registered M is split into M_agree and M_silent, for the reason in
Pre-mortem 3.

**Naming.** The pre-registration named the plants Q15-Q20. Those Q numbers
were already taken in `tests/test_f91_session_accountability.py`, so the
plants are named `test_cl388_*` (13 tests).

## Limits

- **M_agree.** A second error that undoes an unrecorded ruled move is
  invisible to any design reading the board and the ledger. One world in
  2,000 showed it. The row stays held.
- **The board check lives in the CLI, not the library.** `move_row` takes
  `board_rows` as an argument, because the assignments module does not read
  the board. A caller that omits it skips that refusal. The CLI always passes
  it.
- **`moved_in` credits only an OPEN successor at the moment of the move.** A
  successor handed later takes the row from the board at its hand-out, as
  before.
