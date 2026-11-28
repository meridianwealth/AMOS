# F118 / CL-421 — `scripts/mc_f10_cost_knowledge_and_bounds.py` I1: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-07, 2026-10-28, measured on HEAD 0e2b34a8
in a throwaway worktree on the release gate's estate copy. The copy lacked the
four US 15-minute cache files I5 reads (AMD, CHRW, AIQUY, ATEYY; CL-424's file
class), so they were copied into the COPY only. **This file is the
prediction.** ARCH-06 §46.3: *"Repair is permitted only where the verdict is
PREDICTED BEFORE the change and is UNCHANGED after it. The prediction is
recorded before the repair is made."* It lands in a commit strictly earlier
than the builder change. The reading of §46.3 is R-F118-1, RATIFIED by Hussain
(ledger addendum 939): four measured clauses, all required.

## The defect (§46.3 case (a), in the builder)

`inv_corrections` asks what a backtest knew on 2026-10-15 (`known_by`) and
requires every restated bar to be priced at the corrected figure. Its world is
`build_default_registry()`, the registry as known TODAY. F82 (db4617f9,
addendum 811) registered the fx crosses' v3 correction, recorded 2026-10-19,
which restates v2's range. Those bars are restated in the world but cannot be
corrected under a knowledge date before the correction was recorded, so I1
reads mismatches `('CHFZAR.FOREX', 35, 18), ('CHFSGD.FOREX', 35, 20),
('MXNZAR.FOREX', 35, 13)`. Every bar's PRICE still equals the registry's own
resolution under that `known_by`: no per-bar mismatch is listed.

## Measured before the change

- First RED commit for I1, on the same state with the cost paths swapped
  (`cost_registry.py`, `backtest_costs.py`, `cell_cost.py`): db4617f9. At its
  parent I1 reads OK, 64 restated bars, no mismatch.
- At the parent, the whole gate: 9 of 10 invariants (I9 FAILS, see below),
  sha1 `ea293c253ffb`; with `--all-plants`, 6 of 7 plants RED of 7 run, sha1
  `ac4591b04f21`.
- At HEAD: 8 of 10 (I1 and I9 FAIL), sha1 `3fcb760b936e`.

## The repair, exactly (builder only)

`inv_corrections` builds its registry from `build_default_registry()`'s rows
whose `recorded_at` is on or before 2026-10-15, the knowledge date the world
asks about. Nothing else changes. **The oracle is not touched:** the two
`price_window` calls, the `known_by` date, every comparison, I2's
point-in-time check and the verdict rule are byte-identical.

## THE PREDICTION

| reading | at db4617f9^ (before the first RED) | at HEAD | predicted after the repair |
|---|---|---|---|
| I1 | OK, 64 restated, no mismatch | FAIL, three mismatches | **OK, 64 restated, no mismatch** |
| invariants | 9 of 10, sha1 ea293c253ffb | 8 of 10 | **9 of 10, sha1 ea293c253ffb** — UNCHANGED from the last GREEN of I1 |
| plants | 6 of 7 RED, sha1 ac4591b04f21 | — | **6 of 7 RED, sha1 ac4591b04f21** |

## Measured, not only predicted

The patched gate on HEAD's code, same copy: 9 of 10, sha1 `ea293c253ffb`;
`--all-plants` 6 of 7 RED, sha1 `ac4591b04f21`, both identical to the parent.

## Clauses (R-F118-1)

1. GREEN on the same state at the commit immediately before the first RED —
   for I1, yes (db4617f9^, OK).
2. The first RED commit removed the stressor from the builder's world — it put
   into the world a correction recorded after the world's knowledge date, the
   cl207 shape (a registration after the world's date).
3. The oracle is byte-identical — yes.
4. Every plant still RED — the plants read IDENTICALLY to the last GREEN
   (6 of 7, same sha1). The one missed plant, `clean-emptied`, is missed at
   the parent as well, on the same state: I9 already FAILS on the live kappa
   record (fault CL-433, pooled lower bound 0.8814 against the rule's 0.5), so
   a plant that breaks I9 cannot change the verdict. That is CL-433's, not this
   repair's, and the gate stays RED on I9 after it.
