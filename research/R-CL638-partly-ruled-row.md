# R-CL638 — closing the open part of a partly ruled row (F35, CL-638)

Session A8, worktree wt-A8, 2026-11-11. Base `8dc7cfa0`. The row was handed by Hussain at this
terminal ("Take cluster F35-SITTING-RULING-ROUTE") and recorded to A8 by amos-assistant (F35#9).
A5 researched the same row independently, and its findings, relayed by amos-assistant, agree with
§1 on both writer-half causes and on the refutation.

## Route (R4)

The claim has two halves, both from the row (vault `05-build/open-items.md`, CL-638):
*"once a cell carries a still-open clause, a later ruling of that part cannot be written"*, and
*"striking the clause does not help because the sitting reader still reads the struck text"*.

- Step 2, the failing thing's own docstring: `adaptive_apex/governance/ruling_record.py` step (b)
  says *"A cell already carrying a dated RULED note citing N is left unchanged."* That is the first
  half's mechanism, stated as intent. The intent was written for idempotence, and nothing in it
  considers a second ruling under the same N.
- Step 5, the store that records what happened: the vault history of CL-616's cell. At 83c287a the
  cell reads OWED and `queued_ids` holds CL-616. At c2e3829, after the hand strike, `ruling_cell`
  reads RULED (it drops `~~...~~` first, `_STRUCK.sub`) and `queued_ids` does **not** hold CL-616.
  The second half is **refuted on the committed bytes**. Step 5 answered.

## Differential

1. **The writer's idempotence short-circuit.** `build_cell` returns the cell unchanged when
   `_cited(cell, N)`. Under that rule, a cell recorded `--still-open` under N can never take N's
   later ruling. Reproduced: on 83c287a's cell, `plan(..., 1122, ['CL-616'])` refuses with *"the
   cell would read OWED, not RULED"*, the row's own quoted refusal.
2. **First-binding.** `ledger_rules` takes the FIRST whole ruling in an addendum (`break`).
   Addendum 1122 holds three notes ruling CL-616 ("recommendation taken", "yes", "a"). The writer
   would bind "recommendation taken", which the cell already carries, even if (1) were lifted.
3. **The sitting reads struck text** (the row's second half). Rejected: see Route, step 5.
4. **Report blindness** (found while separating 1 from 2). `rulings.ledger_contradictions` skips
   every cell citing the ruled addendum (*"a step ruled and acknowledged is not a contradiction"*),
   so the stale OWED cell was on no list either.

What separates them is the 83c287a and c2e3829 replays, which isolate 1 + 2 and refute 3. The
plant `test_plant_the_contradiction_list_...` isolates 4.

## Gap (R3)

**Missing:** a way for the one writer to record that a LATER whole ruling under the same addendum
closed the part an earlier write left open, and a reader that knows which ruling under an addendum
is the newest. **Today, in its absence:** the writer refuses, the row stays on Hussain's queue after
he has ruled all of it, the cluster's claims stay blocked (F149 was), and the only way out is a hand
strike that bypasses the writer's proof.

**What the mechanism does that the check does not require:** it refuses to close on a later note
that defers or stays partial in its own words (the break in §Break-test), it never closes when no
closing ruling exists (the leak in §Measured), and it puts the stale cell on the sitting's
contradiction list. Without those, a newest-wins writer would have retired a row that still owes
him the bar.

## Classification

The fold touches the rulings sitting's routing. It moves no money, places no venue order, changes no
universe or compliance setting, makes no §51 or §46.3 amendment, rewrites nothing append-only, sends
nothing externally, and adds no number to a decision path. It changes **no queue membership on the
live record**: measured, `queue` holds the same rows before and after, and `ledger_contradictions`
returns the same (empty) list. Engineering's to build. The row reads `Needs a ruling: no`.

## Pre-mortem

Assume this fold failed within a month. The likely causes:
- a later note that rules "whole" in its head but defers in its body closes a row early. This one
  happened in the break test and is now refused, by `closes()` over the note's full text;
- a cell hand-written with a slightly different quote form fails `carries_quote`, so a re-run
  appends a duplicate note. The cost is a longer cell; the queue is unaffected;
- a long multi-ruling note (665's form) carries a partial word about another row, so a genuinely
  closing ruling cannot close by the writer. That is fail-closed and leaves the row on his queue; a
  session writes a separate dated note for the row.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Shapiro, Preguiça, Baquero, Zawirski, *Conflict-free Replicated Data Types*, SSS 2011; and Preguiça, Baquero, Shapiro, *CRDTs: an overview* (2018) | A last-writer-wins register keeps only the value no later write supersedes. It is correct **only under a total order of writes**, and it **discards concurrent updates**. That is the source arguing the other way: newest-wins silently loses information. |
| A | Snodgrass & Ahn, *A Taxonomy of Time in Databases*, SIGMOD 1985 | Under transaction time, a correction is appended and the past state is kept rather than overwritten. The cell keeps the earlier still-open disposition visible and appends the closing one. |
| A | Harkema, Dowling, Thornblade, Chapman, *ConText*, J. Biomed. Inform. 2009 (already the basis of CL-394 and CL-413 in this module) | A qualifier's scope is its own clause or sentence, and quoted speech is another speaker's. Applied here: a closing note's own words, with his quotes set aside, decide whether it closes. |
| B | Fowler, *Event Sourcing* (bliki), self-published by a practitioner selling consulting and books | The current state is the fold of the event log in order. It shaped the framing and decides nothing. |

Decided on A. The ledger is appended under one lock (`tools/fold_pending/append_addendum.py`), so
position in a block is a total order with no ties. LWW's precondition holds and its lost-update
failure cannot arise from concurrency. The lost-update risk that remains is **semantic**: a newer
note that rules less than the older one. The `closes()` guard answers that, and the cell appends
rather than replaces, per Snodgrass.

## Reconciliation

- **Code** (what runs): `build_cell` short-circuits on any citation of N, and `ledger_rules` binds
  first.
- **Vault** (what was ruled): CL-132's sitting rule, *"the newest such disposition governs"*
  (rulings.py, the reader block). The cell's own reader is already newest-wins.
- **Research**: newest-wins is right under a total order, and only if a newer entry does not
  silently discard more than it replaces.

The code and the vault disagree because of **unbuilt intent**. The writer's idempotence was written
for a re-run of the same ruling and never considered a second ruling under one addendum. The sitting
already reads newest-first, so the writer was the only owner out of step. The reconciled picture is
newest-wins within an addendum for the close only, guarded by the note's own words. `ledger_rules`
and `ruled_rows` keep their first binding: the CL-382, CL-394 and CL-413 gates and the adopt
authority read them, and moving them is not this row.

## Measured on this tree

Derived from data: the live `MILESTONE_LEDGER.md` at `8dc7cfa0` and the vault register at
`38cb820`.
- Addendum/row pairs with more than one distinct whole quote, across the whole ledger: **7** (621
  CL-01, 624 CL-65, 633 CL-131, 643 CL-140, 665 CL-40, 1007 CL-384, 1122 CL-616). Only CL-616 is
  OPEN.
- Over the 170 ruled pairs from addendum 500 on, `newest_ruling` differs from the first binding on
  **2** (1007 CL-384, 1122 CL-616). It finds no closing candidate on **16**, all multi-row notes or
  segments carrying a partial word. **Found by this measurement:** in those 16 cases `plan` fell
  back to the first binding and could still close. Closing is now gated on `closes_open`, which
  `plan` sets only when `newest_ruling` found a closer
  (`test_break_without_a_closing_ruling_the_writer_never_closes_a_cited_owed_cell`).
- Real replay: CL-616's cell at 83c287a with the real addendum 1122 closes on "a" (2026-11-10) and
  leaves the queue. The same with 1122's final note removed **refuses** and stays queued.
- Live readings old vs new: `queue` 44 vs 44, `ledger_contradictions` [] vs [].

**Simulation leg:** not applicable. No figure, threshold or policy value moves. The replay above and
the planted worlds are the evidence; no Monte Carlo is owed by drill step 13.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** no statistic is fitted.
  The close rule (block position, plus the note's own words) was fixed from the lock's total order
  before the ledger was measured. The 7 and 170 counts describe the record; nothing was tuned on
  them.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-382's quote binding, CL-384's note precedence and
  CL-413's scoping (R-CL413-1) are untouched. CL-500's deferral refusal still runs, and its pattern
  is reused inside `closes()`. CL-132's newest-governs rule is the one this aligns with.
- **An existing module it duplicates:** `ruled_rows` also picks newest, but across addenda and
  first within one. `newest_ruling` is the within-addendum reading, beside it, and named so.
- **Broke, then fixed:** (1) 1122's "RULED, amended" note defers the bar in its body, and the note
  reader passed it whole, so a newest-wins writer closed the row. Refused now by `closes()`, pinned
  by `test_break_a_later_note_that_defers_the_rest_closes_nothing`. (2) The fallback leak above.
- **Not breakable here:** his quoted words carrying a partial word (*"a, the rest is still open"*)
  do not make a ruling partial; pinned by `test_break_his_quoted_words_are_not_the_records_partial_claim`.

## Agreement

**Agreement:** code, vault and research agree once the writer reads newest-within-addendum. All three
already said the newest disposition governs. They DISAGREE in one place, recorded rather than
smoothed over. The research says newest-wins is safe only when the newer entry rules at least as
much as the older. Neither the ledger nor the vault guarantees that, so `closes()` stands in for
the guarantee, from the note's own words and fail-closed. And the row's second half is not true of
the committed bytes: the hand strike did retire CL-616. The real defect was that a strike, not the
writer, had to do it.
