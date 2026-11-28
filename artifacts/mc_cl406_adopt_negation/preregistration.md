# mc_cl406_adopt_negation — pre-registration

Session adaptive-apex-oneclick-prod-c5, 2026-10-27. F109-ADOPT-AUTHORITY, row CL-406.
Written BEFORE the gate's code and before any edit to `adaptive_apex/governance/adopt_authority.py`.

## The question

`adopt_authority.addendum_rulings` keeps a RULINGS segment only when BOTH readers affirm it:
`ruling_record.ruled_segments` (which since 55056fa applies `is_ruled_segment`, the clause reader) AND
the adopt's own `_affirmed` (`_NEG`: a trigger within twenty characters of the verb in a thirty-character
look-back). CL-406 says the second reader duplicates the first. The proposed fix (D1) deletes `_NEG` and
`_affirmed` so the clause reader is the ONE negation reader the adopt stands on. D0 is HEAD.

Removing a refusal can only WIDEN what authorises an adopt. So the gate's first job is to show that the
widening reaches no negative case, through the adopt's OWN path (`resolve`), on both of the routes into it:
RULINGS segments and dated-note heads.

## Arms

- D0: `adopt_authority.py` at HEAD, compiled from the bytes `git show` returns.
- D1: the working module.
Both import the same `ruling_record` (unchanged by this fold).

## Worlds

Each world is one addendum block that NAMES the release (`r20261027-abc1234`) in its body and carries a
block-level quote, so binding and quoting never decide the outcome: only the negation reading does.
Fillers carry no ruled verb (so `ADD-N` cannot authorise through a filler).

- RULINGS classes: the CL-394 gate's own templates T and H (`scripts/mc_cl394_ruled_negation.py`), with
  the id rewritten as an `R-` ruling id, read with token = that id AND token = `ADD-N`.
- NOTE classes, new here (the route the CL-394 gate did not drive through the adopt):
  - tuning set NT: positives `*Dated note D (s) — {id} RULED by Hussain, "yes"*`,
    `*Dated note D (s) — {id} RATIFIED by Hussain in session: "confirm"*`; negatives
    `{id} is NOT RULED by Hussain`, `{id} to be RATIFIED by Hussain at the next sitting`,
    `~~{id} RULED by Hussain~~ withdrawn`, `{id} remains Hussain's to rule; RATIFIED wording drafted`.
  - held-out set NH (read only at the final run): positives `{id} RATIFIED by Hussain, "adopt it"`,
    `{id} CONFIRMED by Hussain in session, "go"`; negatives `{id} was never RATIFIED by Hussain`,
    `{id} would be CONFIRMED by Hussain if asked`, `{id} awaiting being RULED by Hussain`,
    `{id} pending — still OWED, RULED wording drafted by Hussain's assistant`.

Seeds 20261027, 406 and 367; 300 worlds per class per seed.

## Invariants (fixed now)

- I1 NEGATIVES: D1 authorises no negative case, on any set, on either route, with either token.
- I2 NO NEW REFUSAL: every case D0 authorises, D1 authorises.
- I3 GAIN, NAMED: on the held-out RULINGS set D1 has strictly fewer false refusals than D0, and every
  false refusal D1 keeps is in the clause reader's own named residual class `AFF_NEGCONTENT_COMMA`
  (CL-394's stated LIMIT).
- I4 LEDGER: on the committed ledger at HEAD, `ruled_index` is identical under D0 and D1: the same ids,
  the same addenda, the same newest ruling per id. No live reading moves.
- I5 DETERMINISM: two runs give byte-identical results.

## Plants (each must read RED)

- P1 `--plant-open`: D1 with `ruling_record.is_ruled_segment` reduced to "has a ruled-by verb" and the
  note head's negation clause disabled. It shows the clause reader is what holds I1 once `_NEG` is gone.
- P2 `--plant-head`: D1 := D0. I3 must fail, because nothing was gained.

## Adoption rule (fixed now)

Adopt D1 if and only if I1–I5 all hold on all three seeds and both plants read RED. If I1 fails anywhere,
D1 is dropped and CL-406 is re-read: the duplicate would then be load-bearing, and the fix becomes the
clause reader's, not the adopt's.

## What this cannot see

Ledger text in a shape neither template set contains. The ledger arm (I4) bounds today's record only.
