# R-CL1007 — the sitting reads "not self-resolved" as PROVISIONAL (F35, CL-1007)

Session A2, worktree wt-A2, 2026-12-04. Base `f6fbd2ca`.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-1007. The row says the shipped
reader *"no longer queues ADD-612, ADD-664, ADD-766 and ADD-945"* and *"classes all four as
PROVISIONAL"*. It closes: *"Either the reader hides owed rulings, or the gate's oracle is stale."*

- Step 2, the failing thing's own code: `adaptive_apex/alerts/rulings.py` `ruling_sentence` returns
  PROVISIONAL when `_LEDGER_PROVISIONAL_CUE.search(flat)` matches. The cue is
  `self[- ](?:resolved|ruled)|...`, and it is not negation-aware. 664's sentence reads *"ONE raised for
  Hussain, HALT class 7 ... so not self-resolved"*, and 945's *"One raised for Hussain, not
  self-resolved: CL-416"*. The cue matches inside "not self-resolved". Step 2 answered: **the reader
  misclassifies a raise its own words say is owed.**
- Step 6, the ledger, for whether each question was answered elsewhere:
  - **664, R-F57-1:** never ruled. 1095's bulk ratification places it outside its acceptance. It was
    re-raised as a provisional build at addendum 1562 (F57 / CL-813, option (H)), which the sitting now
    holds. The question is not lost, but only because a session re-raised it by hand.
  - **945, CL-416:** RULED at addendum 972 (`ruled_rows`: "yes").
  - **766, R-F86-A:** ratified later by Hussain ("accept"), per the row.
  - **612:** not traced here. A negation-aware cue does NOT restore it (measured below), so its loss
    has another cause.

## Differential

1. **The cue reads a negated self-resolution** (664, 945, 766). Confirmed by the measurement below:
   these three return to the queue.
2. **The gate's oracle is stale** (the `RULED_HELD` excuse list). It is partly true. Restored, 945 and
   766 would RE-ASK questions already ruled (972, "accept"), which R2 forbids. The oracle's "no item
   lost" does not know that a question the reader hides can be answered elsewhere.
3. **612** is a separate cause, not separated here.

By R4 clause (a), the contradiction is the finding. The reader is wrong about the CLASS of 664, 945
and 766. The gate is wrong that all four must be queued today.

## Gap (R3)

**Missing:**
- a negation-aware provisional cue;
- a retirement of a raise whose named question (a row or ruling id) is RULED in a later addendum.

**Today, in its absence:** an owed HALT-class question leaves the sitting through the blanket
ratification of provisionals, which it never was. 664 survived only by a hand re-raise.

## Measured on this tree

Live ledger, `rulings._ledger_items('.')` at f6fbd2ca, in-process, with the cue patched to set aside
`(not|never|nor) [been|was|were] self-resolved|ruled` before matching:
- **175 items before, 179 after.**
- Added: ADD-1515, ADD-664, ADD-766, ADD-945.
- Removed: none.

ADD-1515 is new to this question and not yet read.

## Classification and recommendation (R-CL1007-1)

This changes what reaches Hussain's sitting, which is the CL-105 / CL-132 route, his. It asks
**R-CL1007-1**:

**Option A (recommended).** Two halves, both required:
1. The negation-aware cue.
2. A raise whose named question is ruled later (`ruling_record.ruled_rows` for a CL id, or a later
   RULINGS sentence ratifying its R-id) is retired with that disposition named, never re-asked.

Expected on the live sitting, to be confirmed by a pre-registered run:
- +1 (ADD-664, owed, until 1562's provisional is confirmed);
- 945 retired by 972, and 766 by its "accept";
- 1515 read and classed.

Break-test: the four rows above as plants, and a negated cue inside his quoted words (his, never the
record's claim).

**Option B.** The cue alone. It re-asks 945 and 766, so R2 is breached. Rejected.

**Option C.** An accepted_reds entry for the gate's L3 (a) clause naming these four. It leaves the
misclassification live. Interim only.

**Not built in this context.** Option A's provisional build is OWED under the standing rule. It needs a
claim on `adaptive_apex/alerts/rulings.py` and its own four-step note. It is carried as STILL OPEN in
F35's hand-off. The gate is unchanged and the row stays OPEN.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Chapman, Bridewell, Hanbury, Cooper, Buchanan, *A Simple Algorithm for Identifying Negated Findings and Diseases in Discharge Summaries*, J. Biomed. Inform. 2001 (NegEx; already this estate's basis for CL-394) | A pre-negation trigger ("not", "no", "never") within a short window before a term negates it. "not self-resolved" is the term negated. |
| A | Harkema, Dowling, Thornblade, Chapman, *ConText*, J. Biomed. Inform. 2009 | A negated finding is excluded, not reclassified. **It argues the other way** on recall: some pseudo-negations ("not only") must not negate, so the pattern stays narrow. |

**Simulation leg:** scripts/mc_cl242_sitting_reach.py, its L3 (a) leg, as A6 measured it (rc 1, `/green/L3/lost` [ADD-1060, ADD-612, ADD-664, ADD-766, ADD-945]), with the in-process cue measurement above. No new plant: this note asks a ruling and builds nothing.

## Agreement

**Agreement:** the code (the cue reads "not self-resolved" as provisional), the research (NegEx: a negated term is excluded) and the ledger (664 and 945 say outright that they are not self-resolved) agree that the CLASS is wrong. They DISAGREE with the gate on what follows: the gate wants all four queued, while the ledger shows 945 ruled at 972 and 766 ratified later, so queueing them would re-ask answered questions (R2). Hence the two-half recommendation.
