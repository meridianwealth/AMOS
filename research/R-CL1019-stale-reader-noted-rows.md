# R-CL1019: the stale reader counts fold-noted rows as open

Cluster F265-QUEUED-CLOSE-REOPEN-ROUTE, row CL-1019. Session A2, 2026-12-01. The row was reported by amos-assistant and
logged through the door (vault a1950527, door e5e6e103).

## Route (R4)

**The claim, with its file and quote:**
* `tools/close_queue.py` `_register_open` returns the open rows of each cluster from `dispatcher.open_rows_now()`
  through `fold_clusters.open_in`.
* `adaptive_apex/governance/dispatcher.py` `read_world` builds `open_of` from the same `fc.open_in(table[k],
  live_rows)`.
* Neither subtracts the rows that `handoff_check.noted_rows` disposes: *"the open rows of `live` that the cluster's
  committed fold note disposes, with no refusal, and whose register Status cell no longer reads OPEN. The close
  counts them as folded"*.

**How each step of R4 answered:**
* **Step 1, our cached data:** the live close queue and register, measured below.
* **Step 2, the failing thing's own docstring:** `stale_rows` reasons that *"A close passes R only with every row
  folded … so a row open here joined (or was reopened) after the submit"*. That is false for a row disposed by a
  fold note, which R counts as folded and `open_rows_now` does not. The two owners contradict each other, and by
  clause (a) the contradiction IS the finding.
* **Step 6, the ledger:** CL-1002 (F91, A14, 2026-11-30) fixed the same mismatch in the nightly
  (`assignment_health.assess(noted_f=...)`). F265's readers were written without it.

## Differential

1. **The reader does not subtract fold-noted rows.** Separated by `handoff_check.noted_rows` on the same rows. It
   returns each cluster's rows: F232 {991}, F27 {834, 939, 942, 986}, F91 {908, 982, 983, 985, 1000, 1002}.
2. **The rows are genuinely open, and R would fail.** Ruled out: `noted_rows` disposes them and their Status cells
   no longer read OPEN. The assistant reports `handoff_check` R reading ok for each.

## Gap

The runner's stale test and the dispatcher's REOPENED reading have no reading of a committed fold note.

What happens today in its absence:
* A cluster that is built, fold-noted and submitted reads stale.
* At its turn, the runner writes `staled` and skips its close on every pass. The close never runs, the hand never
  frees, and the REOPENED words ask the assistant to cancel a close that would pass.

## Classification

Not a parked class. It is a reader fix in governance tooling. It changes no figure, money, order, universe or
compliance, and it is not an amendment.

## Pre-mortem

Assume the fix failed within a month. Why?
1. The fold-note reader is slow (one register index) and the runner's pass stalls. Mitigation: one index per 30-minute
   refresh, and a note read only for a cluster with a QUEUED close and open rows.
2. A fold note disposes a row that is REALLY reopened since, and the close runs and fails R. That costs one run
   slot, which is today's behaviour before F265, not a lost close. `noted_rows` already refuses a row whose Status
   cell reads OPEN (CL-770).
3. The note cannot be read, and the reader treats that as "all folded". Prevented: an unread note answers None in
   the runner (never stale, so the close runs and R decides) and subtracts nothing in the dispatcher (the rows read
   as before, named in `unread`).

## Research

This is a two-readers-one-question defect, and the estate's own precedent (CL-1002) is the reconciliation. The
sources below were read for `research/R-CL1001-queued-close-reopen.md` and are quoted there in full. They are
re-graded here only for the scope this row needs: a queue that drops or holds an entry must decide on the same
state the gate decides on.

| Grade | Source | Quote | Scope |
|---|---|---|---|
| B | GitHub, `merge_group` webhook (GitHub sells the merge queue in paid plans). docs.github.com/en/webhooks/webhook-events-and-payloads#merge_group | *"invalidated by an earlier queue entry being dequeued (invalidated)"* | The queue invalidates an entry on its OWN state change, the state the merge reads; no second reader decides it. |
| B | Zuul, "Project Gating" (the Zuul project describing its own free tool, promoted by the OpenInfra Foundation). zuul-ci.org/docs/zuul/latest/gating.html | *"Zuul will report its failure and drop C from the queue, keeping D and E"* | An entry is dropped on the gate's own verdict, not on a separate prediction of it. |
| B, **argues the other way** | Juloori et al., "CI at Scale: Lean, Green, and Fast", arXiv 2501.03440v2 (Uber describing its own SubmitQueue; sells nothing) | *"A significant number of builds are prematurely aborted, with an estimated 40-65% of builds being affected"* | Predicting a failure and skipping saves slots. That argues for the skip, which this row keeps, and against a prediction that reads differently from the gate: a wrong prediction loses the entry. |

**Simulation leg (planted run):** tests/test_cl1001_stale_close.py

## Reconciliation

* **Code:** the close's R reads fold-noted rows as folded; the runner and the dispatcher do not.
* **Vault:** CL-1001's mechanism intends "certain to fail R", so it must read what R reads.
* **Research:** the merge queues (B) decide on the gate's own state, and Uber (B, against) shows the skip pays only
  while its prediction holds.

**Agreement:** the skip's intent and check R agree once the runner reads R's reading. The disagreement was a reader
written before CL-1002's lesson reached it.

## Measured on this tree's stores

`research/measure_cl1019_noted_rows.py`, reads only, 2026-12-01, the live close queue and register:
* **The runner:** of 92 QUEUED closes, 14 read stale BEFORE the fix and 1 AFTER.
* **The dispatcher:** REOPENED went from 14 to 1. F142-RULE-BREADTH (CL-996) is the one genuinely stale.
* **The 13 false readings:** F235 -367, F204 -368, F43 -370, F94 -371, F234 -372, F91 -373, F46 -379, F104 -380,
  F119 -381, F241 -382, F232 -383, F27 -384 and F253 -385.
* **None of the 13 has been staled on the record yet.** The only `staled` row is F22-262, at 06:45Z.

## Build

* `adaptive_apex/governance/handoff_check.py` `noted_reader`: `noted_rows` with one register index, as the nightly
  reads it.
* `tools/close_queue.py` `stale_reader(noted=...)`: it subtracts the noted rows, defaulting to `_fold_noted`. An
  unread note returns None. The submit's hand passes `noted`.
* `adaptive_apex/governance/dispatcher.py` `open_rows_reader(..., noted=...)`: `read_world(noted=)` and
  `hand_on_submit(noted=)`, passed by `tools/dispatch.py`. The reader stays a parameter because of CL-731.

**What the mechanism does that the check does not require:**
* the dispatcher's proposal and REOPENED words read the same rows the runner skips on;
* the note is read once per cluster per refresh, never per pass.

**Simulation:** no Monte Carlo is owed, because no figure, threshold or policy moves; the reader is aligned to
check R's. The leg is the planted run declared above.

**Focused** (`tools/suite_time.py focused --paths` over the 5 changed files `--run -n 6`, test-select-4 direct, 62
files): 1,144 collected, 1,144 passed.

**Plants:** `tests/test_cl1001_stale_close.py`, the four `cl1019` tests.
* On HEAD e5e6e103, all 4 are RED: the seams are absent, so the twins fail on the missing parameter too.
* With the fix, 27 passed.
