# F118 / CL-477 — `scripts/mc_cl313_ruling_anchor.py` N3 and D1: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04. **This file is the prediction**; it lands strictly before the builder
change. Reading of §46.3: R-F118-1 (RATIFIED, ledger addendum 939). The row's cell reads `Needs a ruling: no`.

## N3 — the defect

N3 grades the LIVE ledger's structured ruling notes against hand labels frozen on 2026-10-19, so every note written since reads
`unlabelled_read`, and N3 goes RED on the record's growth with no reader defect. Measured today: read 25, labelled whole 14, recall
1.0, no false positive, no wrong row, 11 unlabelled: 1007.n1, 1034.n1, 1035.n1, 533.n1, 621.n1, 624.n2, 633.n1, 643.n1, 780.n1, 805.n8,
812.n3. It is the shape CL-460 repaired in `mc_cl132_sitting_route.py`, where a labelled set is pinned to the text it judged, on
Barr et al. (IEEE TSE 2015, grade A): an oracle belongs to the inputs it was built on. R-CL460 names this gate as the next taker.

## N3 — the repair

`LABELS_LEDGER_AT = d86eb2c6`, the commit that landed the labels. N3 reads the ledger at that commit through the commit's history,
which CL-425 carries into the gate's export. The live ledger's unlabelled reads are LISTED as `live_unlabelled`, never scored, so
Sculley et al.'s staleness cost (NeurIPS 2015, grade B) stays visible. A new label set is an append, under CL-460's rule.
The expression `prec == 1.0 and not unlabelled` is byte-identical.

Measured before this change, the shipped reader over d86eb2c6's ledger: read 14, want 14, unlabelled none, missed none, wrong none,
false positive none. The parent d86eb2c6~1 reads the same.

## D1 — the row left it undiagnosed; located

The door refuses the FILLED draft on `OWNER_CONFLICT`: the draft names `cluster="F22-HARNESS-HYGIENE"` with `assign_to`, and F22 is OPEN on the
live board, so the row must inherit. Today's door tail: *"F22-HARNESS-HYGIENE is OPEN to adaptive-apex-oneclick-prod-7a: the row INHERITS that
session — drop `assign_to`"*. So D1's RED is a live board state, not the check. **Repair, builder only:** the filled draft drops `assign_to`
when the door names `OWNER_CONFLICT` and retries, because the door's own rule says the row inherits. The oracle, `rc1 == 1 and
"WHERE_NO_PATH" in codes1 and rc2 == 0`, is byte-identical.

## The clauses

1. GREEN before the first RED: the committed record of 2026-10-19. 2. The stressors left through state: ledger growth, and a hand on the board.
3. The N3 and D1 expressions are byte-identical. 4. Every plant keeps its path: each still removes a clause of the same reader.

## THE PREDICTION

| reading | now | predicted after |
|---|---|---|
| N3 | RED, 11 unlabelled | GREEN, read 14, precision 1.0, recall 1.0, the 11 listed under `live_unlabelled` |
| D1 | RED, conforms_filled false | GREEN, refused as composed on WHERE_NO_PATH, conforms once filled |
| A1, A2, N1, N2, W6, W7, L1 | GREEN | GREEN |
| verdict | RED | GREEN on the clean run |
