# R-CL1448: a cluster that owes only its close could not be parked

F160-LIVE-DISPATCHER / CL-1448, session A5, worktree wt-A5, 2026-12-11. Claim at 99f690ad (synced to 22f45334).
Every figure below is "measured on this tree" (the store named) or names its source; no new number enters a
decision path.

## Route

The defect claim, with its file and quote. Vault `05-build/open-items.md` row CL-1448 (logged by amos-assistant):
*"The dispatcher re-hands a cluster that has no open rows and only a close owed, and that cluster cannot be
parked"*. The refusal: `adaptive_apex/governance/assignments.py` `release`, *"if not open_rows:"* /
*"release refused: a park records the cluster's open rows at the release, so a row joining or folding lifts it
(CL-1035)"*.

R4's steps, in order:
1. **Our own data.** The live board (`data/governance/assignments/assignments.jsonl`, lines 2744 to 2747):
   F330-SHADOW-SLICE-OFF-PREREG released by amos-assistant with *"close held until Hussain's R1+V1 spend yes
   for R-CL1411-1"*, then *"handed"* to A14 by A14's own `dispatch.py hand`, then released again with *"a
   no-open-row cluster cannot be parked and a pool release is re-hand[ed]"*, then held by amos-assistant itself.
   The live tree carries `adaptive_apex/governance/fold_notes/F330-SHADOW-SLICE-OFF-PREREG.json`, so the
   dispatcher's reading of F330's open rows is empty (CL-1439's `_park_rows`, the dispatcher's own reader).
   The defect is real.
2. **The failing thing's own docstring.** `release`: a park records *"`open_rows`, the cluster's open rows at
   this moment"*. An empty set IS the cluster's open rows at that moment. The guard `if not open_rows` reads
   "empty" as "absent". The docstring and the guard disagree: by clause (a) that is the finding.
3. **Provenance and scope.** The guard came with CL-1035 (96f4f700, this session's own build). Its research
   (`research/R-CL1035-parked-release.md`) parked clusters whose open rows wait on a ruling; a cluster with no
   open rows and a close owed was out of its scope. Until CL-1439 the writer read the register's rows, so a
   fold-noted cluster still showed rows and the case could not arise. CL-1439 made the writer read the
   dispatcher's rows, which made the case reachable and visible.

## Differential

- **G1. The guard confuses an empty reading with a missing one.** Separating evidence: `test_a_park_without_its_open_rows_is_refused`
  (CL-1035) is about a CALLER that passes no rows (`open_rows` None). F330's release passed a reading, and it was empty.
- **G2. The dispatcher should never hand a cluster with no open rows.** Separating evidence: such a cluster is not
  `finished` (`fold_clusters.done_keys` needs every row's CL_DISPOSITION, written only by the close runner), and
  a close owed IS work a session can do (submit the close). Handing it is right when the close can run; the gap is
  only when the close waits on Hussain. Skipping all of them would strand closes nobody submits.
- **G3. Hold by the assistant is the mechanism.** That is the workaround the row names; it takes a hand away from
  the board's own reading and needs a person to remember to let it go.

G1 is the gap. G2 would change the pick for every close-owed cluster, a larger change than the row needs.

## Gap

Missing: a way to park a cluster whose only owed act is a close that waits on something. Without it, a
plain release is handed straight back by the pick, and the only stop is amos-assistant holding the hand itself.

What the mechanism does that the check does not require: the park keeps CL-1035's lifting rules whole, so a
close-only park lifts when any row joins the cluster (its reading goes from empty to not), when a waited ruling's
row is `ruled` or folded, and when a named cluster finishes. And a park with no reading at all (a caller that
passes no rows) is still refused, so the guard keeps the job it was written for.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an append-only
rewrite, not an external send. No new number in a decision path. Not ruling-held (claim at 99f690ad ran the
ruling check).

## Pre-mortem

Assume this fix failed in a month. Why?
1. **A close-only cluster parked on an `act:` wait never lifts when his act happens.** An `act:` wait lifts only by
   the record moving (CL-1035, as ruled). His act on a close-owed cluster shows on the record as a `ruled` event or
   the row's fold; the waiter should name `R-CLn-k`, not `act:`, when a ruling exists. Stated limit, as CL-1035's.
2. **A park is written on an empty reading that was really unread.** Refused upstream: `_park_rows` (CL-1439)
   raises when the dispatcher's reader answers None; only a read empty set reaches `release`.
3. **A cluster parked with no rows hides a close that could now pass.** The park lifts on any board event; the
   close runner's fold finishes the cluster. A close that becomes possible without a record move stays parked:
   the same limit as every park.

## Research

The question: is an empty result a value, or the absence of one?

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | ISO/IEC 9075 (SQL), NULL versus the empty set | a query returning no rows is a result (the empty table); NULL marks a value that is unknown or absent | the distinction the guard collapsed: `[]` is a reading, `None` is no reading |
| A | Python Language Reference, truth value testing | empty sequences are false, as is `None` | why `if not open_rows` cannot tell the two apart |
| B | Hoare, "Null References: The Billion Dollar Mistake", QCon 2009 (talk, sells nothing directly) | conflating "no value" with a value is a lasting source of defects | the class of mistake |
| B | **DISSENT** Google Python Style Guide (Google's own code base) | prefer implicit false (`if not seq`) for sequences | argues for the guard's idiom; it also says to use `is None` when `None` must be told apart, which is this case |
| E | re-hand count of close-only clusters after the build | worth pre-registering only if a close-only cluster is re-handed again | not run: the plants pin the mechanism |

Sources quoted from their published text as previously read; not refetched in this session. Decide on A: the
reading is empty, not absent, and the guard tests `is None`. The dissent agrees once read whole.

## Reconciliation

- **Code** (what runs): `release` refuses any falsy `open_rows`; the pick hands a close-only cluster as available.
- **Vault** (what was ruled): CL-1035 ruled a park stands until the record moves; nothing restricts it to
  clusters with rows. CL-1439 (addendum 1734) made the writer read the dispatcher's rows and named this case as a
  stated limit ("4 of the 8 are that case today").
- **Research**: empty is a value.

Where they disagree, why: an unbuilt intent. CL-1035's guard was written for a caller that forgot the rows, and
its idiom also caught a reading that was empty. The reconciled picture: refuse `None`, record `[]`.

## Measured on this tree

Derived from data: the live board lines 2744 to 2747 (above) and, from addendum 1734's measurement
(`research/data/R-CL1439/measure_parks.py`), 4 of 60 parked clusters on 2026-12-11 read no open rows under the
dispatcher's reader (F115, F246, F281, F320) and so could not be re-parked before this build. F330 is a fifth,
since its fold note.

## Simulation

No figure, threshold or policy moves. The simulation leg is the planted run on the shipped path (the store's
`release`, the CLI's `_park_rows`, `parked_reading` and `pick_next`).

**Simulation leg (planted run):** tests/test_cl1448_close_only_park.py: on HEAD 22f45334, 8 collected, 6 failed
(the 3 plants, and 3 twins that need a close-only park to exist before they can test its lifting), 2 passed (a park
with no reading is refused; a plain release is handed again). After the fix: 8 of 8 pass; with
test_cl1439_park_open_rows.py and test_cl1035_parked_release.py, 38 passed.

## Break-test before adopting

1. Reused holdout: none. 2. Hindsight labels: none; the plant is F330's recorded shape. 3. Small N per cell: one
structural case, pinned by plants. 4. Uncounted trials: one design, HEAD run saved (scratchpad `cl1448_head.txt`).
5. Cost differences: none. 6. A settled ruling it re-opens: none; CL-1035's lifting rules stand unchanged.
7. An existing module it duplicates: none; one guard changed in the existing store.

**Agreement:** all three legs agree that an empty reading of open rows is a reading and a close-only cluster
should park on what its close waits for. They disagreed only in the code's guard, whose idiom caught an empty
list along with a missing one; the cause was CL-1035's scope, which did not reach close-only clusters.
