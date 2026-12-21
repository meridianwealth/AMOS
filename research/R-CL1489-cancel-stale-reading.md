# R-CL1489: a stale close's cancel reads "open" differently from the runner

Cluster F265-QUEUED-CLOSE-REOPEN-ROUTE, row CL-1489. Session A2, 2026-12-21. The row was logged by session A12 from
F20's cancel (F20-20261221T173036Z-567) and joined F265.

## Route (R4)

**The claim, with its file and quote:**
* `tools/close_queue.py` `_cancel_reading` returns
  `list(fc.open_in(c, rows | set(copies.open_committed)))`. That is the raw register, and nothing is subtracted.
* The runner's reading in the same file, `stale_reader`, subtracts the rows the committed fold note disposes:
  `return None if done is None else [r for r in rows if r not in done]`, where `done` is
  `memo["noted"](cluster, set(rows))` (CL-1019).

**How each step of R4 answered:**
* **Step 1, our cached data:** A12's measurement on the row. For F20, `_register_open()` read 14 rows and
  `stale_reader` read 1 (CL-1488). `fold_note.check` had no refusals and recorded 13 rows DONE (addendum 1796).
* **Step 2, the failing thing's own docstring:** `_cancel_reading` describes itself as reading the register "as the
  dispatcher reads it". Since CL-1019, the dispatcher subtracts noted rows, so the docstring describes a reader the
  code no longer matches.
* **Step 6, the ledger:** CL-1019 (addendum under F265, `research/R-CL1019-stale-reader-noted-rows.md`) aligned the
  runner and the dispatcher, but not the cancel, which was written for CL-1001 R4 before that.

By clause (a), the two owners disagree, and that disagreement IS the finding.

## Differential

1. **The cancel does not subtract fold-noted rows.** The evidence that separates this: for one register and one
   note, the plant `test_the_cancel_and_the_runner_read_the_same_rows` gives a different set from each reader on
   HEAD.
2. **The 13 rows are genuinely open, and the runner is the reader that is wrong.** Ruled out. Check R itself reads
   them as folded (`handoff_check.noted_rows`), and the runner reads R's reading on purpose (CL-1019).
3. **`CQ.cancel` turns an empty `open_now` into something wrong.** Ruled out by reading `cancel_refusal`: `[]`
   with a staled job is refused with "starts in its turn", which is the runner's own `unstaled` reading.

## Gap

The cancel has no reading of the committed fold note.

What happens today in its absence:
* A stale close's cancel records and prints every raw open row, folded ones included, as `stale`.
* The reader is then sent after a fold that has landed, as A12 was on F20 and A5 on F104. The row that really
  reopened the cluster is hidden among the rest.
* A close the runner reads as unstale (all its rows noted) can still be cancelled as stale.

## Classification

Not a parked class. This is a reader fix in governance tooling. It changes no figure, money, order, universe or
compliance, and it is not an amendment.

## Pre-mortem

Assume the fix failed within a month. Why?
1. **The fold note cannot be read, and the cancel reads every row as folded.** Prevented: an unread note subtracts
   nothing and prints that it could not be read. This is the dispatcher's choice in CL-1019, and twin
   `test_twin_an_unread_fold_note_subtracts_nothing_and_says_so` pins it.
2. **A noted row really reopened after the note was written.** `noted_rows` refuses a row whose Status cell reads
   OPEN (CL-770), so that row stays open in both readers.
3. **The note read is slow.** One register index per cancel, the same cost as one runner refresh; a cancel is a
   person's act, not a loop.

## Research

This is the same two-readers-one-question defect as CL-1019, and the sources are re-graded for that scope: a
queue's decision to drop an entry, and the reason it records, must rest on the state the gate decides on.

| Grade | Source | Quote | Scope |
|---|---|---|---|
| B | GitHub, `merge_group` webhook (GitHub sells the merge queue in paid plans). docs.github.com/en/webhooks/webhook-events-and-payloads#merge_group | *"invalidated by an earlier queue entry being dequeued (invalidated)"* | The reason recorded for a dequeue is the queue's own state, the state the merge reads. |
| B | Zuul, "Project Gating" (the Zuul project describing its own free tool, promoted by the OpenInfra Foundation). zuul-ci.org/docs/zuul/latest/gating.html | *"Zuul will report its failure and drop C from the queue, keeping D and E"* | An entry is dropped, and the drop reported, on the gate's verdict, not on a second reading. |
| B, **argues the other way** | Juloori et al., "CI at Scale: Lean, Green, and Fast", arXiv 2501.03440v2 (Uber describing its own SubmitQueue; sells nothing) | *"A significant number of builds are prematurely aborted, with an estimated 40-65% of builds being affected"* | A predicted failure can justify acting early, which this row keeps (a stale cancel still stands), but only while the prediction holds. A cancel that names rows the gate reads as folded is a wrong prediction. |

These quotes were read for `research/R-CL1001-queued-close-reopen.md` and are kept there in full. No new external
claim is relied on.

**Simulation leg (planted run):** tests/test_cl1489_cancel_stale_reading.py

## Reconciliation

* **Code:** the runner and the dispatcher read fold-noted rows as folded (CL-1019). The cancel does not.
* **Vault:** CL-1001 R4 intends a cancel's `stale` to record "the rows read open now", the reason a successor keeps
  its place. A folded row is not open by check R.
* **Research:** the merge queues (B) record a dequeue's reason from the gate's own state.

**Agreement:** all three legs agree once the cancel reads R's reading. The disagreement was a reader written before
CL-1019 reached it, the same cause as CL-1019 itself.

## Measured on this tree's stores

`research/measure_cl1489_cancel_reading.py`, reads only, 2026-12-21, the live close queue and register. Run it with
`PYTHONPATH=.`. Results: see the section **Measurement result** below, appended when the run finished.

## Build

* `tools/close_queue.py` `_cancel_reading(cluster, read=None, noted=None)` subtracts `noted(cluster, rows)`, which
  defaults to `_fold_noted`, check R's own reader. An unread note subtracts nothing and says so.
* The raw read moves unchanged to `_cancel_register`.
* `cmd_cancel` is unchanged, and so is `CQ.cancel`, whose refusal already handles `[]` for a staled close.

**What the mechanism does that the check does not require:**
* a cancel of a close the runner reads as unstale is refused ("starts in its turn") instead of standing;
* an unread note is named at the cancel, not silently read as folded.

**Simulation:** no Monte Carlo is owed, because no figure, threshold or policy moves; the reader is aligned to check
R's. The leg is the planted run declared above.

**Focused** (`tools/suite_time.py focused --paths tools/close_queue.py tests/test_cl1489_cancel_stale_reading.py
--run -n 6`, test-select-4 direct, 19 files): 389 collected, 389 passed.

**Plants:** `tests/test_cl1489_cancel_stale_reading.py`, 6 tests (2 plants, 3 twins and the agreement test).
* On HEAD ac061e63, all 6 are RED: the seams are absent, so the twins fail on the missing parameter too.
* With the fix, 6 passed, and with `tests/test_cl1001_stale_close.py` alongside, 33 passed.

## Measurement result

`research/measure_cl1489_cancel_reading.py`, 2026-12-21 (about 21:40Z), run on the live close queue and register
at tree 698c4bc7 plus the fix. The full listing is in `research/cl1489_measurement_2026-12-21.txt`.

* **QUEUED closes:** 150.
* **A cancel would name rows stale:** 77 under the raw reading (before the fix), 1 under the fold-aware reading
  (after).
* **The cancel disagrees with the runner's `stale_reader`:** 76 before, 0 after.
* **The one genuinely stale close:** F249-20261203T124620Z-453, on CL-1079 and CL-1388. All three readers name those
  two rows.
* **F104-20261221T171142Z-558** (the case A5 was sent after) read 6 rows raw and none fold-aware.

The listing was first cut by a `tail` in an earlier run (149 closes, 76 / 1, 75 / 0). This full rerun is the one
recorded.
