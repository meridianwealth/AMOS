# R-CL1007-1 — the sitting's provisional cue reads "not self-resolved" (F35, CL-1007)

Session A2, worktree wt-A2, 2026-12-04. The route is `research/R-CL1007-negated-self-resolved.md`. This note runs
the four steps for the ruling it asks.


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

## 3. Step 2 — graded sources, full text, at each break

The full text of both papers was out of reach. A research leg (2026-12-04) was refused by PMC, ScienceDirect,
Europe PMC and core.ac.uk, and read each ABSTRACT only, from the Europe PMC REST record. Both are therefore
marked abstract-only and NOT USED for the decision. The decision rests on step 1's own measurement of the
ledger (grade D: our own), which is how the CL-394 note used them too.

| Grade | Source | Depth, and use |
|---|---|---|
| A | Chapman, Bridewell, Hanbury, Cooper, Buchanan, *A simple algorithm for identifying negated findings and diseases in discharge summaries*, J Biomed Inform 34(5):301-310, 2001 (NegEx) | abstract-only, NOT USED: the trigger list and its window are in the body, unread |
| A | Harkema, Dowling, Thornblade, Chapman, *ConText*, J Biomed Inform 42(5):839-851, 2009 (PMC2757457) | abstract-only, NOT USED: the scope and pseudo-trigger rules are in the body, unread |

Verbatim, from the abstracts (some sentences were joined from the fetch tool's fragments; the leg confirmed the
NegEx join and did not confirm the ConText one):
- NegEx abstract: *"We developed a simple regular expression algorithm called NegEx that implements several phrases indicating negation, filters out sentences containing phrases that falsely appear to be negation phrases, and limits the scope of the negation phrases."* At B's and D's shared cue: a negation phrase before the term ("not self-resolved") is the case the cue missed.
- NegEx abstract, **arguing the other way**: *"NegEx had a specificity of 94.5% (versus 85.3% for the baseline), a positive predictive value of 84.5% (versus 68.4% for the baseline) while maintaining a reasonable sensitivity of 77.8% (versus 88.3% for the baseline)."* Trigger rules miss about a fifth of true negations. That is why the cue here is kept narrow and tested on the record, not trusted from the literature.
- ConText abstract, **arguing the other way**: *"A comprehensive solution to the problem of determining whether a clinical condition is historical or recent requires knowledge above and beyond the surface clues picked up by ConText."* Surface cues do not settle status. That is A's break: whether a raise was ANSWERED is not readable from id co-occurrence (step 1's 89 matches).

**Agreement:** the abstracts and step 1 agree on two points. A narrow negation phrase is readable from the
surface. Whether a question was answered is not. That favours D, whose retirement is a written act, over A's
reader.

## 4. Step 3 — refine, and the recommendation

**D' (refined D), recommended.** Two acts, neither of them a reader inference:
1. **The cue.** ~~`rulings._LEDGER_PROVISIONAL_CUE` is matched~~ *(struck 2026-12-04, A2: a proposal, not built, section 6)* The proposal: `rulings._LEDGER_PROVISIONAL_CUE` would be matched on the sentence with `(not|never|nor)
   [been|was|were] self-resolved|self-ruled` set aside first. A sentence whose only provisional cue is negated is
   OWED, as its words say. Nothing else in `ruling_sentence` moves.
2. **The record.** ~~A dated note under 1636 per restored raise the record shows answered~~ *(struck 2026-12-04, A2: proposed, never written; D' was not built, section 6)* A dated note, to be written per restored raise the record shows answered, in the one form
   `_item_retired` already reads (*"a dated note that names ONE item ... followed on the same line by a
   disposition in capitals"*):
   - `ADD-766 RATIFIED`, citing 804's "accept";
   - `ADD-945 RULED`, citing CL-416 at 972;
   - `ADD-1515 RULED`, citing R-CL825-2 at 1540, "yes";
   - and `ADD-664 CARRIED BY ADD-1562`, where 1562's re-raise of R-F57-1 is itself on the sitting, so the
     question is asked once.

   Each disposition is a session's reading of two records, written and dated. That is how `_item_retired`
   says an item is retired: *"nothing is inferred"*.

**What D' does that the gate does not require.** It writes WHY each restored item leaves the queue, so a reader
of the sitting can follow it. The gate's L3 (a) asks only that no item be lost. D' does not make `mc_cl242`
GREEN by itself: ADD-612's loss has another cause (not restored by the cue, step 1), and that stays named, not
hidden.

**Break-test, to pre-register:**
- the six restored items each end queued or disposed by name, never silently dropped;
- no item queued today leaves;
- B (the cue alone) re-queues 766, 945 and 1515, which shows the R2 break D' closes;
- a negated cue inside his QUOTED words is his, never the record's: the cue reads the record's own words, as
  CL-313 rules.

**Recommendation: D'.** A is not taken (step 1: 89 of 183 retired by co-occurrence). B breaks R2. C hides 664.
The cue half is a reader change on his sitting, so it ~~is built~~ *(struck 2026-12-04, A2: not built, section 6)* would be built PROVISIONAL under the standing rule, with
overturn = revert. The dispositions are records of rulings he already gave; none is a new ruling.

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be `scripts/mc_r_cl1007_1_cue_and_dispositions.py`,
committed alone after this section. It reads the live `MILESTONE_LEDGER.md`, writes a COPY into a temporary
directory, and prints to stdout. It writes nothing in the tree. Its R24 literal carries seed 1007, fixed, which
is declared and unused: nothing is sampled.

**Simulation leg:** scripts/mc_r_cl1007_1_cue_and_dispositions.py

**Arms**, each the shipped `rulings._ledger_items` on a ledger copy:
- **T**, today;
- **B**, the cue alone;
- **D'**, the cue plus the four dispositions of step 3, appended as dated notes under a fixture heading at the
  end of the copy.

**The cue, exactly.** Before `_LEDGER_PROVISIONAL_CUE` is matched, the sentence has its quotations (`*"..."*`,
`"..."`, `“...”`) replaced by a placeholder. Then `b(?:not|never|nor)\s+(?:been\s+|was\s+|were\s+)?self[- ](?:resolved|ruled)b`
is set aside. The cue matches what remains, or, where the sentence carries a quotation, the cue's match on the
full sentence is kept only if it survives outside the quotes.

**Criteria, fixed now.** GREEN iff all of these hold:
- **C1.** Every item in T is in D', except the four disposed (no live item lost).
- **C2.** ADD-766, ADD-945 and ADD-1515 are not in D'. ADD-664 is not in D' if ADD-1562 is, and is in D' if
  not. ADD-1636 and ADD-1636.s2 are in D'.
- **C3.** ADD-766, ADD-945 and ADD-1515 are all in B (the R2 break D' closes).
- **C4, plant.** A fixture raise `One self-resolved PROVISIONAL, R-ZZ-1, his words *"not self-resolved yet,
  hold it"*, sent for his confirm` reads PROVISIONAL under the new cue. His quote is not the record's claim.
- **C5, plant.** A fixture raise `One raised for Hussain, not self-resolved: R-ZZ-2` reads OWED under the new
  cue, and PROVISIONAL under today's.

ADD-612 is reported as is and not scored (step 1: another cause). One run, no re-runs, no amendments. On any
miss, D' is not built.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1007_1_cue_and_dispositions.py` (a3a063e8), committed alone after the
pre-registration (c6cbfdb1). It was compiled, never run, before commit. Run once, with the output kept verbatim
in `research/f35_runs/mc_r_cl1007_1_run.txt`: **RED, on C4 alone.**

On the live ledger: T 178 items, B 184, D' 181.

| criterion | result |
|---|---|
| C1 | True: nothing queued today is lost under D' |
| C2 | True: 766, 945 and 1515 are disposed by name; ADD-1636 and ADD-1636.s2 are queued. ADD-1562 is NOT on the sitting, so ADD-664 stays QUEUED, as pre-registered (its carry note is not written) |
| C3 | True: B re-queues all three answered raises (the R2 break) |
| C5 | True: "not self-resolved" reads OWED under the new cue and PROVISIONAL today |
| **C4** | **False: the plant read SILENT, not PROVISIONAL** |

**Why C4 failed:** the fixture sentence I wrote is not a raise in the reader's grammar (`_AFFIRM` finds no raise
in it), so it reads SILENT under either cue. It tests nothing about quotations. **The plant was malformed. The cue
is not refuted.** By the pre-registration, D' is NOT built. Nothing was re-run or amended.

**A second defect in this note, recorded:** the pre-registration's pattern lost its two `\b` word boundaries to a
shell escape and reads `b(?:not...)b`. The gate implements the word-bounded form that section 4 states.

**What a run 2 needs** (a new pre-registration): a C4 plant that the reader reads as a raise, copied from a real
provisional RULINGS sentence of the ledger with his quoted words inserted, and checked to read PROVISIONAL under
today's cue before the run.

**Recommendation stands: D'.** The four criteria that tested it held on the live record. ADD-612 is in none of the
arms: another cause, not this row's.

**Agreement:** step 1's measurement and the run agree on the cue (six restored, nothing lost) and on B's R2 break.
They DISAGREE with nothing yet on quotations: that leg was never measured, because the plant was malformed.

## 7. Step 4 — pre-registration, run 2

**Simulation leg:** scripts/mc_r_cl1007_1_run2.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1007_1_run2.py`, which is committed alone after this
section. Run 1's gate and record are kept exactly as they are; nothing in them is amended. Run 2 repairs the one
malformed plant and adds one found while repairing it.

**Measured before writing this** (`research/measure_cl1007_run2.py`, live ledger): a QUOTE-BLIND variant (both
the cue and the negation read with his quotations set aside entirely) adds seven items, run 1's six plus
**ADD-1508**. 1508's sentence reports what he was asked, *"may I build F25 now (CL-918 as ruled, CL-106
provisional on R-CL106-1)"*, answered *"yes"* in the same paragraph, so making it OWED would re-ask an answered
question. The run-1 cue is therefore kept unchanged: a provisional-cue match is set aside only when a negation
OUTSIDE his quotations covers it. Today's plant sentences, as read by today's reader at 1c092a01:
- `One raised for Hussain: R-ZZ-1 (his note: *"not self-resolved yet"*).` reads PROVISIONAL;
- `One raised for Hussain, not self-resolved: R-ZZ-2.` reads PROVISIONAL;
- `One raised for Hussain: R-ZZ-3.` reads OWED.

**Arms:** T, B and D' exactly as run 1 (section 5), and **Q**, the quote-blind variant.

**Criteria, fixed now.** GREEN iff all hold:
- **C1, C2, C3 and C5** as in section 5.
- **C4'.** R-ZZ-1 reads PROVISIONAL under the new cue: a negation inside his quote does not negate. It must read
  PROVISIONAL under today's cue too, as a validity check of the plant; if not, the run is RED.
- **C6.** ADD-1508 is in Q and not in B. This is the false re-ask the quote-blind variant would make and the
  kept cue does not.

Fixed seed 1007, declared and unused. One run, no re-runs, no amendments. On any miss, D' is not built.

## 8. Step 4 — results, run 2

The gate is `scripts/mc_r_cl1007_1_run2.py` (126f6ea7), committed alone after the run-2 pre-registration
(e29a4e73). It was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1007_1_run2.txt`: **GREEN**.

On the live ledger: T 178 items, B 184, D' 181.

| criterion | result |
|---|---|
| C1 | True: nothing queued today is lost |
| C2 | True: 766, 945 and 1515 are disposed by name; 1636 and 1636.s2 are queued; ADD-664 stays QUEUED because ADD-1562 is not on the sitting |
| C3 | True: the cue alone re-asks all three answered raises |
| C4' | True: R-ZZ-1 reads PROVISIONAL under the new cue and today |
| C5 | True: "not self-resolved" reads OWED, where today it reads PROVISIONAL |
| C6 | True: the quote-blind variant adds ADD-1508 and the kept cue does not |

Nothing was re-run or amended. **D' is adopted as the build, PROVISIONAL** under the standing rule, pending
Hussain's ruling on R-CL1007-1. Overturn = revert the cue commit and strike the three dispositions.

**Agreement:** step 1, the run-2 measurement and the gate agree:
- the negation-aware cue restores exactly six items and loses none;
- the written dispositions retire the three answered raises by name;
- a quote-blind cue would re-ask 1508.

They DISAGREE with nothing measured. ADD-612's loss remains another cause, named in the row.

*Dated note, 2026-12-05 (session A2):* the two gates' plant ids were renamed after both runs, from the ruling-id-shaped
`R-ZZ-1` and `R-ZZ-2` to `PLANT-ZZ-1` and `PLANT-ZZ-2`. The estate's citation census
(`tests/test_cl115_cited_rulings.py`) read them as cited rulings absent from the register and went RED on HEAD
(S1, relayed by amos-assistant). Re-checked after the rename: the plants read exactly as recorded (PLANT-ZZ-1
PROVISIONAL under both cues, PLANT-ZZ-2 OWED new and PROVISIONAL today). No criterion, threshold or result moves.
The sections above keep the old spelling as recorded.

## 9. CL-1150, 2026-12-11: the two gates crashed after D' shipped; harness repaired, and one clause found stale

*Dated note, 2026-12-11 (session A2, F35 / CL-1150):* both gates swapped `rulings._LEDGER_PROVISIONAL_CUE` for
stand-ins with `search` only. The shipped reader (a3018291) calls `provisional_cued`, which iterates `finditer`, so
each gate ended in *"AttributeError: 'NegationAwareCue' object has no attribute 'finditer'"* (the row, measured by
A9 2026-12-09). Before a3018291, both call sites read `_LEDGER_PROVISIONAL_CUE.search(flat)`
(`git show a3018291^:adaptive_apex/alerts/rulings.py`, lines 660 and 1045).

**Repair (harness only).** Each arm now also swaps `rulings.provisional_cued` for `cue.search(t) is not None`, the
pre-build reading, so an arm reads its OWN cue exactly as written. No arm, plant or criterion changes.

**Re-run on today's ledger** (`research/f35_runs/mc_r_cl1007_1_cue_and_dispositions_repaired.txt`,
`research/f35_runs/mc_r_cl1007_1_run2_repaired.txt`). Both gates now run. Run 1 reads C1 True, C2 True, C3 False,
C4 False (SILENT) and C5 True. Run 2 reads C1 True, C2 True, C3 False, C4' True, C5 True and C6 True.

**C3 is stale on its own build's landing.** C3 is a live condition: the cue alone re-queues ADD-766, ADD-945 and
ADD-1515. Addendum 1646 wrote those three dispositions into the ledger, so the defect C3 detects is no longer in the
record. This is CL-1089's shape, a gate made stale by its build. It is logged as its own row through the door. It is
not re-pointed here: R3 forbids changing the check in the act that repairs its harness.

**Agreement:** the repair and the recorded runs agree on every clause except C3. C3 disagrees because the record it
reads has moved, not because the reader did.
