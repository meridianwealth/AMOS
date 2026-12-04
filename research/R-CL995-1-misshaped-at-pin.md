# R-CL995-1 — how the CL-132 gate scores a row the shipped reader asks as a REPAIR (F35, CL-995)

Session A2, worktree wt-A2, 2026-12-04. Base `29d9bce9`.

**Four-step: step 1 of 4** The route and the cause are in
`research/R-CL995-cl132-gate-red.md`. This note runs the four steps for the ruling it asks.

## 1. The question

`scripts/mc_cl132_sitting_route.py` reads RED in every nightly promotion. The cause is its L2 leg on label set
LS1 alone, where CL-76 scores HIDDEN. Since CL-788 (eb369cb2, PROVISIONAL R-F46-1), `rulings._fault_rows` splits
a row with the register's own parser, and a row that does not split to the header's width is asked as ONE item,
`UNREADABLE-fault-log`, whose text names each such row. LS1's pinned bytes (vault 599d6ce) hold CL-76 at 14
cells. The gate scores by item id, so it finds no item `CL-76`.

**The decision:** how the gate scores a labelled row that the shipped reader asks as a repair, by name, rather
than under its own id. It is a change to a CHECK, so it is his (R3). Options:
- **A.** Such a row is listed as `MISSHAPED-AT-PIN`, never scored.
- **B.** A new label set, LS3.
- **C.** An `accepted_reds` entry for the LS1 clause, with the gate unchanged.

## 2. Step 1 — each option broken alone on the stores

Measured at 29d9bce9 on each label set's own pinned inputs (`pinned_sets`), through the shipped reader:

| set | misshaped rows (the reader's own names) | their labels | named in `UNREADABLE-fault-log` |
|---|---|---|---|
| LS1 (vault 599d6ce, ledger to 642) | CL-15, CL-76, CL-77 | none, **queued**, none | all three |
| LS2 (vault a4c5979, ledger to 1031) | none | — | — |

The live log has 1073 rows, and the reader names none of them misshaped.

- **A, broken.** A rule that drops "rows `_fault_rows` names misshaped" from scoring trusts the reader under
  test to say which rows to excuse. A reader that named a row misshaped and then dropped it, with no
  `UNREADABLE-fault-log` item, would hide a queued row while the gate read GREEN. The existing plant
  `unreadable_dropped` drops UNREADABLE-CLASS cells, which is a different path, so it would not catch this.
  **A, as first stated, is breakable.**
- **B, broken.** LS3 at a repaired commit is a recorded act (CL-460 allows it), but LS1 still scores CL-76
  HIDDEN, because sets are append-only and LS1 is never re-labelled. The gate stays RED. It fixes nothing alone.
- **C, broken.** An accepted red for "LS1 CL-76 hidden" quiets the promotion. But the gate's verdict line keeps
  claiming *"shipped reader MISROUTES"*, which is false on the live log. Every future reader of the gate pays
  for that. And `accepted_reds` reads the gate's words, so a REAL LS1 hide of another row would be excused only
  if its clause differed, which is fragile on a one-row set.

**Agreement:** every option breaks alone. A breaks on trusting the reader under test, B on the append-only
labels, and C on a false verdict line.
