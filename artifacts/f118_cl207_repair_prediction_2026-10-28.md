# F118 / CL-421 — `scripts/mc_cl207_cost_block_unit.py`: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-07, 2026-10-28, measured on HEAD cd93f6e2
in a throwaway worktree, and on the gate's landing commit e5250932 in a
second one. **This file is the prediction.** ARCH-06 §46.3: *"Repair is
permitted only where the verdict is PREDICTED BEFORE the change and is
UNCHANGED after it. The prediction is recorded before the repair is made."*
It lands in a commit strictly earlier than the builder change. It is the
second of the six stale gates of the diagnostic release r20261027-21e165f
(cluster F118-RELEASE-GATE-CLEARING), handed by Hussain, relayed verbatim by
amos-assistant 2026-10-28: *"give the gate clearing work to prod 07"*.

## The defect (§46.3 case (a), in the builder)

The gate pins `AS_OF = 2026-10-12` and builds its cost-block rows from
EVERY (instrument, venue) pair in `build_default_registry()`. F12 (81d65f15,
addendum 772) registered EURUSD.FOREX, SPY.US and XAUUSD.FOREX, effective
2026-10-16. Their pairs now enter the rows, and resolving them as of
2026-10-12 raises `CostScheduleAbsent` (*"No cost schedule for
EURUSD.FOREX/ibkr/retail_spot as of 2026-10-12"*) before any invariant runs.
The registry is right to refuse: it has no default and no nearest match. What
is wrong is that the builder hands the world a pair no schedule covered on the
world's own date. This is the class memory records as "a registration breaks
an undated pin" (the fix: filter to covering schedules, never move the date or
the criterion).

## Measured before the change

- At its landing commit e5250932: GREEN, 8 of 8 invariants, 7 of 7 plants
  RED (re-run 2026-10-28 in the landing worktree; also GREEN on the release
  gate's estate copy 2026-10-27).
- First RED commit, by bisection on identical state: 81d65f15.
- At HEAD cd93f6e2: exit 1, `CostScheduleAbsent`, no invariant evaluated.

## The repair, exactly (builder only)

`_rows` keeps only the pairs a schedule COVERS at `AS_OF`
(`effective_from <= AS_OF` and `effective_to` open or after it). Measured:
the covering set at HEAD is exactly the landing commit's ten pairs (AIQUY.US,
AMD.US, ATEYY.US, BTC-USD, CHFSGD.FOREX, CHFZAR.FOREX, CHRW.US, ISUS,
MXNZAR.FOREX, XRP-USD); no landing schedule began after 2026-10-12.

**The oracle is not touched:** the eight invariants, the seven plants,
`AS_OF`, `SHARE_PRICES` and the verdict rule are byte-identical.

## THE PREDICTION

| reading | at landing e5250932 | at HEAD cd93f6e2 | predicted after the repair |
|---|---|---|---|
| verdict | GREEN | RED (raised before any invariant) | **GREEN** — the landing verdict, UNCHANGED |
| invariants | 8 of 8 | none run | 8 of 8 |
| plants | 7 of 7 RED | none run | **7 of 7 RED** |
| record `artifacts/cl207_cost_block_unit_2026-10-13/result.json` | as committed | not written | **byte-identical to the committed record** |

## Measured, not only predicted

The patched gate on HEAD's code: exit 0, the landing verdict, three runs
identical, and its stdout identical line for line to the landing commit's own
run apart from the worktree path; the record it writes is byte-identical to the
committed one, so git shows no change to it.

## The reading of §46.3 this rests on

R-F118-1, SELF-RESOLVED and PROVISIONAL, as stated in
`artifacts/f118_barclose_repair_prediction_2026-10-28.md` (f894a722). Its four
clauses, measured here:

1. GREEN at landing on the same state — yes.
2. The first RED commit removed the stressor from the builder's world — yes,
   in the form this gate takes: it put pairs outside the world's date into the
   world.
3. The oracle text is byte-identical — yes.
4. Every plant still RED — yes, 7 of 7.
