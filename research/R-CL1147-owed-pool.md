# CL-1147 — two gates' verdicts followed the length of Hussain's queue

F35-SITTING-RULING-ROUTE / CL-1147, session A2, worktree wt-A2, 2026-12-11. Eng row, no ruling.

**Simulation leg (planted run):** tests/test_cl1147_owed_pool.py

## Route

The claim is the row's: `scripts/mc_cl307_ruling_record.py` (`owed_rows`, `return rng.sample(sorted(pool), k)`, with
k up to 6) and `scripts/mc_cl313_ruling_anchor.py` (`rows = owed_rows(register(v), rng, 6)`) crash with *"ValueError:
Sample larger than population or is negative"* whenever the cloned register holds fewer owed rows than they draw.
Step 5 (the store) answered it. A9 counted the pool at each vault commit: 5, 4, 3, then 11 and 15. The gates were
GREEN at 15 and RED at 3, on the same code.

## Differential

1. **The draw has no guard** (this row). Separated by the store counts above: the verdict follows the pool alone.
2. **The writer or reader regressed.** Refuted: A9's run at pool 15 reads every world GREEN. Today's pool, measured
   with the gates' own filter at vault HEAD, is 50.

## Gap

What is missing is a world-drawing step that never depends on how many rulings he owes. Today, when he owes fewer
than six, both gates fail every close and promotion that selects them, with no row naming them.

## Classification

Eng. A harness repair of two gates. No criterion, plant or threshold moves, and no decision path is touched.

## Pre-mortem

A month on, this fix has failed if:
- the synthetic rows differ in shape from real owed rows, so the writer reads them differently. The template is
  copied from a real open row, with only the id and the needs cell replaced;
- a topped-up clone leaks into the live vault. It is committed in the clone only, under a temp directory.

## Sources

| Grade | Source | Where the estate quotes it | Bears on |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz and Yoo 2015, IEEE TSE 41(5), s2.3 | `research/R-CL995-1-misshaped-at-pin.md` line 71 | a partial oracle stated and used: the synthetic rows test the mechanics, not the queue |

## Reconciliation

The code runs a draw with no guard. The vault, read through the row, records the pool falling as he rules. The
literature accepts a stated partial oracle. They agree once the gate states the top-up.

## Measurement

Measured on this tree, derived from data (vault HEAD at 2026-12-11, the gates' own filter): 50 owed rows. A clone
holding 6 or more is untouched (`tests/test_cl1147_owed_pool.py` twin); a clone holding 2 gets 4 synthetic rows,
committed in the clone (plant). The full gate runs on today's vault are in `research/f35_runs/rescore3/`.

**Agreement:** the store counts, the plant and the twin agree. The verdict now follows the writer and reader, never
the queue. Nothing disagrees.
