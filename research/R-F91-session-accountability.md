# R-F91 — A handed build is FINISHED by its session: ownership, a mechanical DONE, a nightly that watches

Cluster **F91-SESSION-ACCOUNTABILITY**, fault CL-305. Session
adaptive-apex-oneclick-prod-18, 2026-10-17. Brief: ledger addendum 773
(2ee24d6), Hussain's ruling, verbatim there:
- *"I need to hold each session, accountable for its action and its tests and
  its responsibility, I dont want sessions to finish the job half done"*
- *"i dont mind if it gets closed by the session as well. / what i dont want is
  for it to not leave any build unfinished for the next session to pick it
  up"*

Handed by amos-assistant and confirmed by Hussain in this session ("resume").

## §0 Pre-registration

`artifacts/mc_f91_session_accountability/preregistration.md`, SHA-1
`a8d32750b653eb185dbc1e44275324a4e86d44b2`, hashed before any of the code
existed.

## §1 The gap (R3), and what the build does that no check requires

| | |
|---|---|
| **Missing** | a record of who owns a cluster, a mechanical DONE, and a watch on rows that land with no owner |
| **What happened in its absence** | F10 was reported DONE (addendum 753); CL-284 then landed in it at about 16:00 on 2026-10-16 with no owner, was ruled at about 18:00, and sat overnight. Eight hand-offs that day were accepted on the session's word |
| **Beyond the checks** | every row is attributed at the moment it is logged; a closed assignment is re-verified every night; sessions are scored over time |

Inventory before building (`tools/capability_inventory.py --check` for
assignment, handoff, hand_off and accountab):
- `fix_loop` closes ROWS;
- `fold_claims` records who EDITS a file;
- `done_index` grades one row's BUILT claim.

Nothing owns a cluster. F21 (governance tooling) was declined: its validator
grades a single row against git, and it was held by prod-49 at the time. Under
the very rule built here, a row logged into F21 would have belonged to that
assignment.

## §2 Measured on our own stores

- **The stall threshold N.** Derived from data: `git log` since 2026-10-01
  holds 156 gaps between consecutive commits naming the same cluster (74
  clusters). Median 0.6 h, p90 68.2 h, p95 93.4 h, p99 186.2 h, max 210.4 h.
  N = 3 run days sits at about the p90 and equals
  `receipt_findings.AMBER_PERSISTENCE_DAYS`. The gaps include ones between
  separate assignments of one cluster, so within one assignment a 3-day
  silence is rarer still. The expected false-stall rate per gap is therefore
  at most about 10%, before claims and ledger events, which are also
  progress.
- **The existing DONE definition** (FIX_DRILL.md 2026-10-15) has four
  conditions. The verifier adds two the drill already requires elsewhere: the
  addendum and its commits, and the LEFTOVERS tags (addendum 700). Running the
  LEFTOVERS check on this session's own addendum 766 FAILS it, because two
  lines ("The wrong 2026-10-03 supersede ..." and "The unfolded-CL ratchet
  ...") carry no tag. Measured by running `check_leftovers` on HEAD's ledger.
  The check finds real untagged lines, including mine.

## §3 The simulation leg

`scripts/mc_f91_session_accountability.py`: nine plants, each with a twin,
over planted ledgers, registers, hand-off records, a commit oracle and a test
run. All 18 readings come out as pre-registered. One mutant per verifier check
(R, B, T, A, L, H), each forcing its check to pass, is caught by its plant
(P1 catches R and B, P3 T, P8 A, P7 L, P9 H).

The first run found a defect in the verifier itself, before any plant was
scored: the LEFTOVERS marker pattern's `\s*` crossed the line break and
swallowed the first bullet into the marker line, so a correctly tagged block
read untagged. It now matches only spaces and tabs.

## §4 Sources, graded

| Grade | Source | What it establishes here | Read from source? |
|---|---|---|---|
| A | Reiter, R. (1978), "On Closed World Databases", in Gallaire & Minker (eds.), *Logic and Data Bases*, Plenum, 55–76 | An absent record reads as a negative fact only for a complete record. So a report with a missing section is NOT a report (`none` must be written), and a test selection that is empty verifies nothing rather than passing | **CITED AND NOT QUOTED**; quoted at one remove from `adaptive_apex/health/fix_loop.py`'s ROSTERS comment |
| B | Schwaber, K. & Sutherland, J. (2020), *The Scrum Guide* | A Definition of Done is a formal description that work is checked against before it counts as done; ownership of meeting it sits with those who did the work. This is the shape of a session-run verifier that closes its own assignment | **CITED AND NOT QUOTED**. Graded B: a practitioner guide, not research |

The estate's own precedent is addendum 665, ruling 2: the builder marks done,
the checker verifies afterwards and reopens. The nightly here is that shape
lifted from rows to clusters.

**Agreement:** the legs agree on the design and disagree on nothing.
- The measurement says a 3-day silence is unusual for a working cluster, and
  that LEFTOVERS lines do go untagged in practice.
- The simulation says each of the six checks is necessary and visible, and
  that the nightly reopens exactly what stops verifying.
- The sources say an omission is not a pass, and that DONE is a formal state
  checked against, not a word.

What no leg can show yet is a real hand-out stalling or closing, because the
ledger began on the build's day (§6).

## §5 Rulings and provisionals

Every number and choice below was self-resolved and break-tested, and stands
under addendum 718 as IN FORCE, AWAITING PRESENTATION:
- **R-F91-1** N = 3 run days, derived (§2).
- **R-F91-2** PROGRESS is any of: an assignments event, a commit naming the
  key or a CL id of the cluster, or a claims row by the owner on the cluster.
  Chosen a priori: the three records a working session leaves.
- **R-F91-3** TEST SELECTION covers:
  - tests naming a cluster file, as a path or dotted module, or importing a
    tools/scripts stem;
  - the closing addendum's FILES-line tests;
  - the report's declared tests.

  An empty selection fails, and so does a cluster file off HEAD. Chosen a
  priori.
- **R-F91-4** A cluster whose every open row waits in the rulings queue reads
  WAITING_ON_RULING, never STALL (Hussain: "if they have any decisions we need
  to take, then we take them").
- **R-F91-5** The ledger is coordination state like the claims ledger: it is
  git-ignored, with no snapshot branch yet. Its loss is a stated gap.
- **R-F91-6** The P1 alert reads the nightly's record and is silent while the
  question is in shadow. The reopen is the ruled act and runs in shadow too.

- **R-F91-7** (pre-registration addendum 1, SHA-1 4a7a9e61, written before its
  code): a failing test is EXCLUDED from T only when its exact pytest node id
  appears verbatim in an OPEN fault row of another cluster. Every exclusion is
  named. A red that no row names, one named by a folded row, one named by this
  cluster's own row, or a file name alone still fails.
  - Plants Q3, Q3b and Q3c, with twins.
  - First live reading: F21's T isolates exactly one red,
    `test_ruling_register_conformance.py::test_a_pending_ruling_that_is_already_recorded_is_a_failure`
    (R-COV-18). It is NOT excused, because CL-239's row describes the defect
    without the node id. Under R-F91-7, F21 closes once that row names it.
  - PROVISIONAL, for Hussain.
- **Two defects found in use and fixed (addendum 1):**
  - A declared test file that does not exist now FAILS T and is NAMED, never
    read as 'no tests ran'. Found by amos-assistant on F21's receipt; plant Q1.
  - A selected TEST file carrying another session's uncommitted lines is run
    at its HEAD version, from a temporary copy that default collection never
    matches and that is removed afterwards. A CLUSTER file off HEAD still
    fails. Found by prod-07 on F10's close; plant Q2, on a real git repository
    and a real pytest run.

- **CL-314, RULED by Hussain (addendum 792):** "okay fix accepted. apply and
  have the engineer break test it once done." Built 2026-10-19 under
  pre-registration addendum 2 (SHA-1 5ee559d8, written before its code).
  - The `ruled` event is written by `assignments.record_ruled`, through
    `tools/assignments.py ruled`, which is the assistant's act.
  - The fold field is `fold_ruled` / `load_ruled`.
  - The nightly condition is RULED_UNHELD in `assignment_health.ruled_unheld`,
    after `RULED_UNHELD_DAYS = 1`. That bound is prod-18's proposal, accepted
    as stated.
  - Plants U1 to U7 and L1 pass, with twins. Mutant U is caught by U1 and U5.
  - The break-test ran on a COPY of the live assignments ledger. Its readings:
    - with a planted ruling of CL-314 on F91, F91 OPEN: silent;
    - the same copy with F91 closed before the ruling: RULED_UNHELD on F91.

    The live ledger's hash was unchanged before and after.
  - HELD is coverage while open, or a close on or after the ruling day. A row
    held and closed while still open is ORPHAN's, so it is never named twice.
- **A defect found while building CL-314, fixed in its diff:**
  `assignments_receipts` rebound its own `live` parameter to the open-row set.
  So an estate copy (`live=False`) with any open row still reopened assignments
  and wrote the record. Plant L1 with its twin. Logged FIXED through the door.
- **A regression of this build's own, found by the CL-314 test run:**
  b282d31's `open_fault_rows` imported the fault door to read the log's path.
  That turned `tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door`
  (HC-39d) red from that commit on, which was confirmed red at 97c67b5 with
  the same reason. The verifier now spells the path itself as
  `FAULT_LOG_REL`, and a test pins it equal to the door's `VAULT_LOG_REL`.
  Logged FIXED through the door.

## §6 Known gaps

- Forward-only: the ledger starts with the backfill (F10 to prod-07, F91 to
  prod-18). Other hand-outs arrive as the assistant makes them.
- A wrong repo commit cited in an addendum that resolves to no commit at all
  is not seen (A reads only tokens that resolve).
- A LIMIT tag is checked for a reason, never for its truth (FIX_DRILL's own
  gap).
- The nightly runs each closed cluster's selected tests, so its cost grows
  with the closed set.
- CL-314's gaps:
  - Only rulings recorded with `tools/assignments.py ruled` are seen. A ruling
    nobody records stays invisible, which is the routing rule's job (addendum
    718).
  - `tools/record_ruling.py` (F35's) does not emit the event yet.
  - The P1 pages only once the detector gate adopts HC.governance.assignments.
    Until then the condition reads SKIPPED ("would read AMBER") and shows on
    the digest line marked shadow.
  - A non-CL ruled id (an R-id) has no record that settles it, so it stays
    unsettled until an assignment holds it.

## LEFTOVERS

- LIMIT — the four gaps in §6 are by design or measured prices, carried here.
- CL-305 — this build's own row, folded by this act.
