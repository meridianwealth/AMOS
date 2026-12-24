# R-CL1683 — a built, fold-noted cluster whose close was cancelled reads `done` and is never closed

Session A8, F238-WC-HEAD-DISAGREE, 2026-12-24. Row CL-1683 (vault f9e6382d, door lines 7d367c08, draft and
evidence under `research/data/R-SWEEPSETTLE/`). Asked for by amos-assistant, who measured the pattern with A8
(F27's hand #8 was the instance found). Owner eng, `needs_ruling: no`. The form (name, never hand) was agreed with
amos-assistant on 2026-12-24 (its message: "Build the naming-only form: it matches addendum 7, and a dispatcher
that writes hands by itself would be a routing change to ask Hussain about separately"). Its one requirement,
built here: "when any CLOSE OWED cluster exists, the nightly or the coordinator's start text must surface it with
its age, so it can't sit unnamed."

## Route (R4, in order; the claim with its FILE and QUOTE)

The claim: `adaptive_apex/governance/dispatcher.py` `pick_next` at 7d367c08 reads
`elif key in finished: skipped.append((key, "done"))`, and `read_world` takes `finished = fc.done_keys()`;
`tools/fold_clusters.py` `done_keys` counts a row folded when `open_rows` does not hold it, and since CL-1626
`open_rows` leaves out a row its committed fold note disposes (`i.local not in CL_DISPOSITION and i.local not in
noted`). So a cluster built and noted, its close cancelled, reads `done` to the dispatcher and is never offered.

1. **Our own cached data.** Answered here. `research/data/R-SWEEPSETTLE/measure.py` over the live board (re-run
   2026-12-24 05:20Z on 09615b45, record `measure_2026-12-24.json`): of 112 clusters with a hand released on or
   after 2026-12-22, 38 have a row noted (or Status not OPEN) with no `CL_DISPOSITION`, no OPEN hand and no close
   QUEUED or RUNNING. 9 are PARKED at their release; 29 are plain releases, 28 by the 2026-12-22 stale sweep, and
   F332.
2. **The failing thing's own docstring.** `noted_folded` says *"the close runner writes their `CL_DISPOSITION`
   line only after the close passes, so until then they are not open work"*. That holds while a close is to come.
   Nothing in it covers a close that will never come (clause (b): silence is not an explanation).
3. **The provenance and its scope.** CL-1626 (addendum 1979) scoped the reading to "built, noted,
   close-queued" rows and named the red-close case as a LIMIT. The cancelled-close case is outside that scope.
4. **Who consumes the value.** `dispatcher.pick_next` (skips as `done`), `propose_batch` (counts as finished, not
   listed), `fold_clusters --status` (DONE list). Clause (a): two owners of one fact disagree. The register says
   the cluster is finished; the board and the queue say nothing will finish it.

## The second gap, found in the build (amos-assistant, 2026-12-24, F22 hand #15)

`tools/assignments.py` `_open_rows` at 7d367c08 wrote a new hand's rows as `[f"CL-{r}" for r in c.rows if r in
live]`, and `dispatcher.dispatch` wrote `out.rows = [f"CL-{r}" for r in fc.open_in(c, live_rows)]`. Since CL-1626
a row its committed note disposes is not in `live`, so it was left out. `adaptive_apex/governance/fold_note.py`
`refusals` then refuses the note WHOLE: *"CL-{n} is not a row of {filed_as}'s current hand"*. Check R and the
board then read every noted row open, and no note can pass both. Live instance: F22 hand #15 (A5), CL-1669 DONE
in the note at 8259e3c87, read `BAD R open row(s) ['CL-1669']`. It is the same defect as the first, at hand
time: a close-only hand of any of the 29 CLOSE OWED clusters would have carried NO rows (F101 on the live board:
`open_in` () against the note's CL-1039, CL-1183, CL-1384), so every one of their closes would have failed R.
Clause (a): two owners, the hand reader and the note check, disagreed on one row.

**Built:** `fold_clusters.hand_rows(c)` is the open rows plus the rows the note alone disposes, in `c.rows`
order. Both hand writers use it. `open_in` is unchanged, so noted rows are still not open WORK.

## Differential

- **G1 — the register's `done` is too strong.** `done_keys` should leave noted-only clusters out. Separated by:
  check R and `handoff_check` read the same rows folded (CL-676), and CL-1626 made the board agree on purpose.
  Undoing that re-opens CL-1626's own defect (98 clusters' "to do" over-read). **Rejected.**
- **G2 — the dispatcher has no state between "to build" and "done".** A cluster whose build is finished and whose
  close is positioned nowhere has no reading. Separated by: the dispatcher already has exactly this reading for an
  OPEN hand (`held_reading`'s `CLOSE_OWED`: "every row folded and no close of its own active: the close is
  owed"), and lacks it only once the hand is released. **This is the gap.**
- **G3 — the sweep should not have cancelled closes.** Separated by: R-CL1001-1 option A (PROVISIONAL) ruled the
  sweep. A hand released without a close strands its cluster the same way (F332 is one), so this would not be the
  whole cause even if the sweep were changed. **Not the gap.** Re-opening it is not this build's to do.

## Gap (R3)

Missing: a reading, for a RELEASED cluster, of "built and fold-noted, no hand OPEN, no close QUEUED or RUNNING".
In its absence the dispatcher prints `skipped KEY: done`, `propose_batch` counts it finished, and the
coordinator's start text says nothing. The cluster is never closed: its `CL_DISPOSITION` is never written, and
the close's T and A checks never run on the build.

## Classification (drill step 6)

Engineering. No money, venue order, universe or compliance act. No §51 or §46.3 amendment, no append-only
rewrite, no external send, no new number in a decision path: the age is a count of days, printed and never
compared. The dispatcher writes NO hand: a close-only hand stays the coordinator's act (addendum 7). Making the
dispatcher write close-only hands itself would be a routing change. That was put to amos-assistant, which said to
ask Hussain separately, so it is not built here. Not parked.

## Pre-mortem — "this was built and failed within a month: why?"

- The reader stays silent because the hook's budget cuts the line. Answer: the line is one entry per cluster in
  short form (29 clusters read 2,057 characters on the live board), and it sits with the experiment-exit lines
  ahead of the rules block that `fit` trims first.
- A cluster reads CLOSE OWED while its close is in fact queued. Answer: `owed_closes` drops a cluster with any
  QUEUED or RUNNING close (plant `test_twin_an_active_close_is_positioned_to_settle_it`), and also one with an OPEN
  hand, which `held_reading` owns.
- A close-only hand is refused because no builder's report is on record. Answer: the words say so ("NO BUILDER
  ON RECORD") and the coordinator routes it. On the live board, 0 of 29 lack a builder.
- The reader raises on an unreadable record and the hook dies. Answer: `compose` catches it and names it in its
  unread list, like every other start line. `read_world` names it the same way and reads the cluster `done`, as
  before.
- A cluster parked at its release still has open rows, so it is not finished and not named here. That is
  deliberate: it is handed again when the record moves, and its close then covers its noted rows. Carried as a
  LIMIT.

## Measured on our stores (derived from data, live estate, read-only, 2026-12-24)

- Before (`research/data/R-SWEEPSETTLE/measure_2026-12-24.json`): 38 stranded (9 parked, 29 plain).
- After, the built reader on the live board (`research/data/R-CL1683/live_close_owed_2026-12-24.json`, line
  `live_close_owed_line_2026-12-24.txt`): **29** CLOSE OWED, exactly the 29 plain releases. All 29 have a builder
  on record, and all are 1 to 2 days old.
- `tools/dispatch.py next --session A8` on the fix (`research/data/R-CL1683/dispatch_next_A8_fix.txt`): those 29
  are skipped as CLOSE OWED and named in the why; 61 others still read `done`.
- `tools/dispatch.py batch propose` on the fix (`research/data/R-CL1683/batch_propose_fix.txt`): 219 finished
  (was 248), and the 29 are excluded with their words.
- `tools/fold_clusters.py --status`: 96 of 248 DONE clusters rest on note-only rows and have a close to land. The
  dispatcher's 29 are the ones nothing is positioned for; the other 67 have a hand OPEN or a close queued.

## Research, graded

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| A | Mohan, Lindsay and Obermarck 1986, *Transaction Management in the R\* DDBMS*, ACM TODS 11(4) 373-396 (peer-reviewed; sells nothing) | *"it cannot unilaterally commit or abort the transaction"* (s2.1); it *"periodically tries to contact the coordinator site"* (s2.2) | "prepared, not committed" is a distinct, durable state that is never dropped, and the coordinator (s5) resolves it: a reading of its own, named where the coordinator reads it |
| A | Russell, van der Aalst and ter Hofstede 2006, *Workflow Exception Patterns*, CAiSE, LNCS 4001 (peer-reviewed; sells nothing) | CWC: *"the workflow case can be continued, with no intervention"* (s3.3) | HEAD's behaviour is continue-case with no recovery (CWC + NIL). Reoffer and compensate are listed as alternatives, unranked. |
| C | PostgreSQL, PREPARE TRANSACTION (vendor documentation of its own product) | *"might then be forgotten and eventually cause problems"*; finishable *"from any session, not only the one that executed the original transaction"* | an orphan needs a tracker; a coordinator may close what another built (addendum 7) |
| C | **Argues the other way:** Kubernetes controllers and API conventions (project doctrine; sells nothing, measures nothing) | *"The pattern of using `phase` is deprecated. Newer API types should use conditions instead."*; *"level-based rather than edge-based"* | do not store a state; derive it from observation. Met: `close_owed` is DERIVED at every read from the register, the board and the queue, and nothing is stored |
| D | our own measurement above | 38 stranded; 29 CLOSE OWED on the fix, the same 29 | exposure, and that the reader explains the whole stranded set less the parked |

Full texts read by the research leg, `research/data/R-CL1683/research_leg_2026-12-24.md`. Russell et al.'s
*Workflow Resource Patterns* was read only in part, from a copy that names no venue: not graded A, and it decides
nothing here.

NOT USED, no full text read: BPM-06-04, the Springer chapters, Gray and Reuter 1993, WCP-19/20.

## Reconciliation

- Code: the dispatcher already reads CLOSE_OWED for an OPEN hand, and loses it at release.
- Vault: addendum 7 makes the close-only hand the coordinator's act. CL-1626 made the register read a noted row
  folded. R-CL1001-1 option A swept the closes.
- Research: a pending commit is a state of its own, and the coordinator must be told of it (R\*). It should be
  derived, not stored (Kubernetes).
- Why they disagreed: an unbuilt intent. CL-1001 built the reading for held hands only, and CL-1626's scope
  assumed a close was always to come. The reconciled build derives the reading, extends it to released hands, and
  names it to the coordinator without writing a hand.

## Simulation leg and agreement

No figure, threshold or policy moves: a reading is extended over records that already exist. The planted run and
the live census stand in for a Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1683_close_owed.py

Plants on HEAD 7d367c08: 18 of 18 fail (`research/data/R-CL1683/plants_on_head_7d367c08.txt`). The twins fail on
HEAD only because the seams do not exist (`close_owed`, `owed_closes`, `close_owed_line`, `owed=`,
`close_owed_lines`, `hand_rows`). After the fix, 18 of 18 pass (`research/data/R-CL1683/plants_on_fix.txt`).

**Agreement:** All three legs agree that "built, close owed, nothing positioned" is a state that must be named to
the coordinator. The planted run and the live board agree on the count (29 = the measured plain releases). Where
they differ: R\* has the participant keep asking, while here the coordinator is told at each session start. The
estate has no autonomous re-ask (no hand is written by the dispatcher). That is a routing change for Hussain,
which amos-assistant said to ask about separately.

**What the mechanism does that the check does not require:** it is derived at every read, never stored, from the
same register view as `done`. It drops a cluster whose close is queued or whose hand is OPEN, names each one's
builder, so a refused close-only hand is visible in advance, and carries the age from a threaded date (S8). It
reaches all three readers: the dispatcher's pick, its batch draft, and the coordinator's start text. `--status`
counts the wider set with a close to land.

## Break-test before adopting (drill step 14)

- **Reused holdout / hindsight labels / small N / uncounted trials:** no statistic is fitted; n/a.
- **Cost differences:** none.
- **A settled ruling it re-opens:**
  - CL-1626: kept, `done_keys` unchanged (plant asserts it).
  - Addendum 7: kept, no hand is written.
  - R-CL1001-1 option A: untouched.
  - CL-1491: kept, the coordinator is handed no build.
- **An existing module it duplicates:** none. It reuses `held_reading`'s word, `assignments.builder_from`
  (addendum 8), `close_queue.ACTIVE`, and `fold_clusters.noted_folded`.
  - The loops' import closure (CL-731) is unchanged: `read_close_owed` loads `fold_clusters` through
    `_tools_module`, lazily, as `read_world` does. `session_start` imports the dispatcher inside the function.
- **What broke and was fixed in the build:** the first line repeated the long words per cluster (about 9,000
  characters for 29). It now prints `OwedClose.brief`. The `--status` DONE list first said "CLOSE OWED" for the
  wider register-side set, which clashed with the dispatcher's meaning. It now says "its close to land".

## Contract (drill step 11)

Quiet: `skipped KEY: done` for a cluster built and never closed (29 at 7d367c08 -> 0 named `done`).
Unmoved: `done_keys`, check R and B verdicts, the close runner's folds, every hand on the board.
By: the next nightly after the close of F238.

## LIMITS

- A hand already written without its noted rows (F22 hand #15) is not rewritten. Its note stays refused, so the
  rows read open, and any re-hand now carries them: release it and hand it again.

- A cluster PARKED at its release with open rows is not named here. Its noted rows wait for the close of its
  re-hand.
- The dispatcher writes no close-only hand. That is the coordinator's act until Hussain rules a routing change.
- The age counts days since the cluster's newest board event, not since its close was cancelled. A queue cancel
  writes no board event.
