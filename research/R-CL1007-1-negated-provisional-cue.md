# R-CL1007-1 — the sitting's provisional cue reads "not self-resolved" (F35, CL-1007)

Session A2, worktree wt-A2, 2026-12-04. The route is `research/R-CL1007-negated-self-resolved.md`. This note runs
the four steps for the ruling it asks.

**Four-step: step 1 of 4**

## 1. The question

`adaptive_apex/alerts/rulings.py` `ruling_sentence` classes a RULINGS sentence PROVISIONAL when
`_LEDGER_PROVISIONAL_CUE` matches. The cue matches inside "not self-resolved", so a raise its own words call owed
reads as a provisional, and the blanket ratifications of provisionals (722, 1096) retire it. `mc_cl242`'s L3 (a)
is RED on it. **The decision:** what the sitting does instead. It is his, because it changes what reaches his
sitting (CL-105 / CL-132's route). Options:
- **A.** A negation-aware cue, plus a reader that retires a raise whose question was ruled later.
- **B.** The negation-aware cue alone.
- **C.** An `accepted_reds` entry for the L3 (a) clause; the reader unchanged.
- **D.** The negation-aware cue, plus a written item disposition (`ADD-N RULED ...`, the form `_item_retired`
  already reads) for each restored raise the record shows answered.

## 2. Step 1 — each option broken alone on the stores

Measured on the live ledger at 12e5e42c, in-process, with `rulings._ledger_items('.')`. The script is
`research/measure_cl1007_cue.py`.

**The cue (common to A, B and D).** It sets aside `(not|never|nor) [been|was|were] self-resolved|ruled` before
matching. The sitting's ledger items go from 177 to 183, and **six are restored**:

| item | its raise | answered later? |
|---|---|---|
| ADD-664 | R-F57-1, HALT class 7 | **no**: never ruled; re-raised as 1562's provisional build |
| ADD-766 | R-F86-A | yes: RATIFIED, *"accept"*, 804 (dated note under 793) |
| ADD-945 | CL-416 | yes: RULED, 972 |
| ADD-1515 | R-CL825-2 | yes: RULED, *"yes"*, 1540 |
| ADD-1636, ADD-1636.s2 | R-CL995-1, R-CL1007-1 (this cluster's) | **no**: owed now, correctly |

- **B, broken.** It re-asks 766, 945 and 1515, three questions he has answered. R2 forbids that.
- **A, broken, measured twice.** The "ruled later" reader marks a raise answered when an id it names appears in a
  ruled RULINGS segment or a structured note of a LATER addendum.
  - Matching any id it names, it retires **99 of 183** live items.
  - Matching the raise's own R-id first, and its CL id only when it names none, it still retires **89 of 183**.
  - Among those are false matches. ADD-1597's R-CL22-1 reads as "ruled at 1609" only because it sits in a ruled
    segment that says it was *"HELD by Hussain, NOT ruled"*. Several CL-616 raises are marked answered by
    1609's ruling of a different part.
  - A segment-level id match is not a reading of which QUESTION was ruled. A would silently retire an unknown
    share of 89 live items. Not honest as built.
- **C, broken.** The gate is quieted while 664's owed HALT-class question, and any future negated raise, keeps
  leaving his queue unasked.
- **D, broken?** It leaves three dispositions to write by hand: an act, not a mechanism. A future negated raise
  answered later would surface again until disposed. That is the fail-closed direction (asked, not hidden), and
  it is what `_item_retired` exists for.

**Also found, and recorded:** whether the sitting's 89 matched items include questions he has ALREADY answered
(R2 re-asks today) is not separated here. It is its own row, to be logged through the door.

**Agreement:** A, B and C each break on the record. D survives step 1 with a cost (three written dispositions)
and no silent retirement.
