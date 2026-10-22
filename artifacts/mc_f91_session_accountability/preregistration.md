# F91 / CL-305 — session accountability (addendum 773): §0 pre-registration

Written 2026-10-17 by adaptive-apex-oneclick-prod-18, before any of the code
below exists. Its SHA-1 goes into `prereg_sha1.txt` before
`scripts/mc_f91_session_accountability.py` first runs. Any later change is an
addendum file with its own hash.

## The gap (R3)

**What is missing:**
- nothing records who OWNS a cluster;
- nothing VERIFIES a hand-off's DONE conditions;
- nothing notices a row that lands in a handed or finished cluster with no
  owner.

**What the system does today:** it accepts DONE on the session's word, and an
orphan row waits for someone to notice it. F10 / CL-284 sat overnight this way
(addendum 773).

**What the mechanism does that no check requires:**
- it attributes every row to a session at the moment the row is logged;
- it re-verifies a closed assignment every night;
- it scores sessions over time.

## The design under test

1. **The assignments ledger.** `data/governance/assignments/assignments.jsonl`,
   append-only through the locked append. Events: `handed`, `row_added`,
   `closed`, `reopened`. Each carries cluster, session, the date, who acted, and
   the rows at that moment.

   The assistant's hand-off record is
   `data/governance/assignments/handoffs.jsonl`: one row per received report,
   with the five FIX_DRILL sections as non-empty strings (`none` allowed).

   The state of a cluster is a fold of the ledger: OPEN or CLOSED, and its
   owning session.
2. **The door.** A fault drafted into a cluster with an OPEN assignment
   INHERITS that session, and the door appends `row_added`. With no OPEN
   assignment the draft must name `assign_to` {session, handed_by}, and the
   door appends `handed`. Otherwise the door REFUSES (`OWNER_UNNAMED`) and
   writes nothing. The event is written last in the door's own act, and a
   failure restores all three files.
3. **The verifier** (`adaptive_apex/governance/handoff_check.py`). For one
   cluster it checks:
   - R: every row of the cluster folded (`CL_DISPOSITION`);
   - B: `fold_clusters.done_keys()` holds the key;
   - T: the selected tests pass on a tree where the cluster's files equal
     HEAD;
   - A: an addendum dated on or after the hand-off names the key, and every
     commit it cites is an ancestor of HEAD;
   - L: that addendum has a LEFTOVERS block, every line carries one of
     addendum 700's tags, and every CL id in it resolves;
   - H: a hand-off record exists for (cluster, session) dated on or after the
     hand-off, with all five sections.

   PASS only if all six pass. A FAIL names each missing check.
   - `--close`, run by the owning session: writes `closed` on PASS, and on
     FAIL leaves the assignment OPEN.
   - The nightly: re-runs every CLOSED assignment and writes `reopened` on
     FAIL.
4. **The nightly question** `HC.governance.assignments`, born in SHADOW, asks
   four things:
   - STALL: an OPEN assignment with no progress for N run days;
   - ORPHAN: an open row in a cluster that has a CLOSED assignment and no OPEN
     one;
   - RELEASED_OPEN: the owning session released its claim on the cluster while
     the assignment is OPEN and rows are open;
   - REOPENED: a closed assignment that no longer verifies.

   Each condition carries the session name. A P1 rule and a digest line read
   the same record, and neither pages while the question is in shadow.
5. **The scoreboard.** Per session: handed, finished (CLOSED and still
   verifying), half-finished (OPEN and stalled, or OPEN with its claim
   released), reopened (ever). The sitting and the assistant read it from the
   same fold.

## Numbers, R1

- **N = 3 run days, derived from data** (git log since 2026-10-01: 156 gaps
  between consecutive commits naming the same cluster; median 0.6 h, p90
  68.2 h, p95 93.4 h). 3 days is about the p90, and it equals the estate's
  persistence figure (`receipt_findings.AMBER_PERSISTENCE_DAYS`). The gaps
  include ones between separate assignments of a cluster, so within one
  assignment a 3-day silence is rarer still. PROVISIONAL, R-F91-1.
- **PROGRESS** is any of:
  - an assignments event for the cluster;
  - a commit after the hand-off whose message names the cluster key or one of
    its CL ids;
  - a claims-ledger row by the owning session on the cluster.

  Chosen a priori: these are the three records a working session leaves.
  PROVISIONAL, R-F91-2.
- **TEST SELECTION**, chosen a priori: a `tests/test_*.py` file is selected
  when its text names any path in the cluster's `files`, either as a path or
  as a dotted module. Tests the closing addendum's FILES line names, and tests
  the hand-off record declares, are added. An EMPTY selection FAILS T. A
  cluster file that differs from HEAD FAILS T: the reading is not at HEAD.
  PROVISIONAL, R-F91-3.
- **A row held for a ruling** keeps the assignment OPEN and reads
  WAITING_ON_RULING, never a STALL against the session, under Hussain's "if
  they have any decisions we need to take, then we take them". PROVISIONAL,
  R-F91-4.

## Plants (each with a twin), in `scripts/mc_f91_session_accountability.py`

| Plant | Must read | Twin must read |
|---|---|---|
| P1 half-finished reported DONE: one row unfolded, report received | FAIL naming R and B; the assignment stays OPEN | all six hold: PASS and closed |
| P2 orphan: a row added to a cluster whose assignment is CLOSED, no owner | ORPHAN | the same row through the door with `assign_to` reads no ORPHAN |
| P3 closed, then a selected test fails | the nightly REOPENS | the test passes: stays CLOSED |
| P4 the door, no OPEN assignment and no `assign_to` | REFUSED, nothing written | an OPEN assignment: the row INHERITS its session |
| P5 stall: OPEN, last progress N+1 run days ago | STALL | last progress N-1 days ago: none |
| P6 claim released with rows open | RELEASED_OPEN | released after the close: none |
| P7 LEFTOVERS line untagged | FAIL naming L | every line tagged: L holds |
| P8 cited commit not in HEAD's history | FAIL naming A | cited commit an ancestor: A holds |
| P9 a session-closed cluster with no hand-off record | FAIL naming H | the record present: H holds |

Mutants, one per check (R, B, T, A, L, H), each disabling it: every one must
be caught by some plant. The plants PLANT every state they read (a temporary
ledger, a planted register map, a planted cluster table, a planted test run);
none is read from the live estate.

## Refutation

Any plant or twin not reading as stated, or any mutant not caught. On the
real record, the backfill (F10 to prod-07, F91 to prod-18) must fold to two
OPEN assignments. Neither may verify, because both still have open rows.
