# CL-1216 — an addendum was aged from the first date its title quotes

F35-SITTING-RULING-ROUTE / CL-1216, session A2, worktree wt-A2, 2026-12-11. Logged by A10 (audit R01, W10.05).
Eng row, no ruling.

**Simulation leg (planted run):** tests/test_cl1216_addendum_date.py

## Route

The claim: `adaptive_apex/health/governance_interval.py`, `_addendum_date`, reads `_ISO.search(head)` over the first
three lines of the addendum body, and the first match wins. ADD-1573's title quotes 2012-03-19 and ends
`(session A3, worktree wt-A3, 2026-12-03)`, so its provisional read age 5,378. Step 2 (the docstring) answered it:
`presentation_list` puts the oldest first, so the false ages head the list the assistant presents from.

## Differential

1. **The date is read from the wrong place** (this row). Separated by the measurement below: the title's trailing
   date ends 55 of 59 date inversions between consecutive addenda.
2. **The titles are malformed.** Refuted: the estate's convention puts the addendum's own date last, `(session X,
   worktree Y, DATE)`, and S6 forbids rewriting past titles.

## Gap

What is missing is the addendum's OWN date, the one its title ends with. Today a quoted date can stand in for it.

## Classification

Eng. A reader's date source. It changes what a provisional is aged from, but no decision rule or threshold.

## Pre-mortem

A month on, this fix has failed if a title ends with a quoted date that is not its own. The four titles the
measurement dates earlier were each checked: 412's 2026-09-25 sits between 411 and 413, and 1633's 2026-12-04 is the
row's own evidence. A title with no trailing date keeps the old reading.

## Sources

| Grade | Source | Where | Bears on |
|---|---|---|---|
| B | the estate's ledger title convention, `MILESTONE_LEDGER.md` (a practitioner record; nothing sold) | e.g. addendum 1754's title, `(session A2, worktree wt-A2, 2026-12-11)` | the own date is the trailing one |

## Reconciliation

The code reads the first date. The record writes its own date last. No outside source governs which date a title
carries. The cause is an assumption: that the first date is the own one. The titles that quote other dates overturn
it.

## Measurement

Measured on this tree, derived from data (`research/measure_cl1216_addendum_date.py`, output
`research/f35_runs/measure_cl1216_addendum_date.txt`, `MILESTONE_LEDGER.md` at the synced HEAD):
- 1,689 addenda; 61 re-dated (57 later, 4 earlier);
- date inversions between consecutive addenda fall from 59 to 4.

After the fix, `presentation_list(run_on='2026-12-11')` reads 116 provisionals, max age 35, headed by ADD-1100 (made
2026-11-06).

**Agreement:** the measurement, the plant and the record's own convention agree. The four remaining inversions are
titles with no trailing date, read as before. Nothing disagrees.
