# F91 / CL-388: pre-registration addendum 14, written before the final registered run

Written 2026-10-26 by adaptive-apex-oneclick-prod-18. It comes after trial
runs of `scripts/mc_cl388_row_move.py` against addendum 13 (sha1 dac900d8)
and before the registered run whose record is kept. Addendum 13 is not edited,
and this file records what the trials changed and why. Its SHA-1 goes into
`prereg_addendum14_sha1.txt`.

## What the trials found, in the order found

1. **The move cannot be recorded for a board-only row, and needs none.** The
   first world attempted to move a row that the source cluster held only on
   the board. The library refused it, which is correct: check R reads the
   board, so moving the row on the board is enough. The world now records an
   event only where the source's assignment holds the row.
2. **A mistaken board edit left the RECEIVING cluster unclosable with nothing
   said (D2 U = 2 of 300 worlds).** Worlds 47 and 158 showed it. The source
   end named the disagreement and the receiving end did not. The design
   change is case (c) of check R: a board row here, held by another cluster's
   current assignment, with no move here recorded, is named as the same
   disagreement seen from the other end (R4(a)).
3. **A recorded move left the successor holding the row only on the board.**
   A later mistaken edit of that row out of the successor would go silent.
   The design change is `moved_in`: the same `row_moved` event credits the
   row to the successor's OPEN assignment. The fold does this, and no second
   event is written, because a `row_added` would replace the door event that
   `handoff_check._row_home` reads for the logger stamp.
4. **The registered L counts rows no design can hold.** These are the open
   rows of the clusters the world never hands (probability 0.2). D0 and D2
   read L identically (2153 of 2000 worlds), so L cannot discriminate.
   L is still REPORTED. The decision reads `L_held`, which counts the same
   leak restricted to rows some assignment held at any point (a hand-out's
   rows or a door add). That is the only domain a move can affect.
5. **One registered M remained in D2 at N = 2000 (world 973).** It is a
   double error. A ruled move was never recorded, and a later mistaken board
   edit put the row back where the old assignment holds it. The board and the
   ledger now AGREE on an OPEN holder, and they disagree only with a ruling
   that neither record carries. No design that reads those two records can
   see this, and the row is held, not leaked.

   M is split into `M_agree` (both records agree on an OPEN holder, a stated
   LIMIT, reported) and `M_silent` (everything else, which decides). The raw
   M is reported beside them.

## The decision, as now registered

GREEN iff all of the following hold:
- D2 reads U = L_held = M_silent = 0;
- D0 reads U > 0;
- D1 reads L_held > 0 and M_silent > 0;
- D2 passes every scripted scenario S1-S6;
- every mutant is caught.

The scripted scenarios are:
- S1: a recorded move releases the source;
- S2: an unrecorded move is named;
- S3: a second error after a recorded move is named;
- S4: a move to an unheld successor is named;
- S5: a move reversed restores the source;
- S6: the receiving end is named.

The mutants are no_move_event, no_moved_in, no_receiving_note and
no_moved_unheld. Each disables one part of D2. A mutant is caught when a
metric reads ABOVE D2's own reading, or when a scenario fails.

Addendum 13's verdict, computed exactly as registered, is printed and kept in
the record beside this one. It reads RED on L alone, for reason 4.
