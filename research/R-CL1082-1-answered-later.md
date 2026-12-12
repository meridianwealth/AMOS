# R-CL1082-1 — the sitting re-asks a raise whose question a LATER addendum ruled (F35, CL-1082)

Session A2, worktree wt-A2, 2026-12-07. CL-1082 was logged by A2 through the door (vault 9c616329). amos-assistant
asked for its four steps in F35, PROVISIONAL, so the cluster can close.


## 1. The question

`adaptive_apex/alerts/rulings.py` `_ledger_items` retires a raise only by:
- a dated item disposition (`_item_retired`: *"This is how a session that READ both records retires an item;
  nothing is inferred."*);
- a note that it was taken in place;
- a blanket ratification of provisionals.

Nothing reads a LATER addendum that rules the raise's own question. ADD-1529 (R-CL994-1) is on the sitting today
though 1542 *"RATIFIED by Hussain as recommended"* R-CL994-1. That is an R2 re-ask.

**The decision:** how such a raise leaves the sitting. It changes what reaches his sitting, so it is his. Options:
- **A.** A reader retires a raise automatically when a later ruled CLAUSE names every one of its question ids.
- **B.** Written dispositions only, one per answered raise, after a session reads both records (the module's own
  rule), with nothing inferred.
- **C.** A REPORT: the reader names each such raise as "answered later?" with the ruling it found, and retires
  nothing. A session reads both records and writes the disposition (B's act, found by C's reader).

## 2. Step 1 — each option broken alone on the stores

Measured on the live ledger at afed88d4 with `research/measure_cl1082_clause_reader.py`, `_ledger_items('.')` at
**181** items:

| reader | rule | raises it would retire |
|---|---|---|
| segment-level (measured under CL-1007) | any id of the raise named anywhere in a later ruled segment | 89 of 183 |
| clause-level | an id named in a later ruled SENTENCE (affirmed verb, no partial or deferral word) | 25 |
| clause-level, ALL ids | every question id of the raise ruled in such a sentence later | **19** |

**Broken cases seen in the measurement:**
- ADD-789 and ADD-790 ask R-CL244-9 and -10; 791 rules only -10.
- ADD-1541 asks R-LAW-2 and R-LAW-4; 1567 rules R-LAW-4 for A8 alone.
- ADD-1624 asks R-CL695-1 and -3; -1 was ruled BEFORE the raise.

The ALL-ids rule refuses these. Two of the 19 need a hand reading:
- ADD-760: R-CL224-1, "amended in its liquid case" at 765;
- ADD-1054: R-CL203-1, inside 1058's R-CL203-2 sentence.

The rest each name the raise's own id in a sentence that RULES or RATIFIES it (for example ADD-1529 /
R-CL994-1 at 1542, and ADD-1634 / R-CL1073-1 and -2 at 1642).

- **A, broken.** An automatic retirement whose matches include amendments (760) and cross-references (1054) retires
  on inference. The module's own rule (*"nothing is inferred"*) and CL-1007's measured 89 say why that is unsafe. A
  wrong retirement silently hides an owed question, the failure the sitting route exists to prevent.
- **B, broken alone.** It has no finder. 19 answered raises sat unfound until this measurement, and a session must
  read the whole ledger to find the next one.
- **C, not broken on the record.** It retires nothing by inference: the fail-closed direction. Its cost is a
  written act per item, which is B's. It is the finder B lacks.

**Agreement:** A breaks on the module's own rule and on 760 and 1054. B breaks on discovery. C survives as B's finder.

## 3. Step 2 — graded sources, full text, at each break

Read by a research leg on 2026-12-07. The fetch tool returned longer sentences in consecutive pieces, joined here
as the tool gave them.

| Grade | Source | Depth, and use |
|---|---|---|
| A | Parasuraman, Sheridan, Wickens, *A model for types and levels of human interaction with automation*, IEEE Trans. SMC-A 30(3):286-297, 2000, DOI 10.1109/3468.844354, read at https://www.slideshare.net/slideshow/psw-67316430/67316430 | full text (an unofficial upload, not checked against the IEEE copy; the first 100,000 of 180,956 characters read): A's and C's break |
| A | Parasuraman & Manzey, *Complacency and Bias in Human Use of Automation: An Attentional Integration*, Human Factors 52(3):381-410, 2010, DOI 10.1177/0018720810376055 | abstract-only, NOT USED for the decision: quoted as the argument the other way |

- Parasuraman et al. 2000, s IV.C: *"For decision and action automation, however, high levels should be implemented only for low-risk situations (indicated by the upper arrow in the middle scale in Fig. 4)."* That is A's break. Retiring a raise from his sitting is decision automation over an owed ruling, which is not low-risk: a wrong retirement hides his question.
- Parasuraman et al. 2000, s IV.C: *"High levels of information acquisition and analysis automation can be pursued and implemented if the resulting system can be shown to be reliable."* That is C: a reader that FINDS and REPORTS candidates is information automation.
- Parasuraman & Manzey 2010, abstract, **arguing the other way**: *"Automation bias results in making both omission and commission errors when decision aids are imperfect."* A report-only aid is still over-trusted. C's reader is imperfect (ADD-760 is a false match), so the session that writes the disposition must read both records, not the report.

**Agreement:** the two sources agree that automating the DECISION is the risk, and that even an information aid
is over-trusted. Step 1's measurement shows the aid IS imperfect (760). That points to C with a required reading
step, never to A.

## 4. Step 3 — refine, and the recommendation

**C' (refined C), recommended.** Information automation only, never decision automation (Parasuraman et al.,
s IV.C):
1. **The finder:** `rulings.answered_later(ledger_text)`. For each live ledger raise it returns the raise's question
   ids that a LATER addendum rules in a SENTENCE with an affirmed ruled-by-Hussain verb and no partial or deferral
   word. It reports only when EVERY question id the raise names is so ruled (step 1's ALL-ids rule, ~~19 today~~ *(dated correction, 2026-12-12, A2: 19 was run 1's count on 2026-12-07; the shipped finder reports 24 on the live queue, research/f35_runs/rescore2/queue_membership_final.txt)*).
2. **The report:** each such sitting item's `waits_on` is prefixed `ANSWERED LATER? <ids> at <addendum>: read both
   records and write the disposition, or say why it stands`. The item **stays on the queue**. Nothing is retired by
   the finder.
3. **The act:** a session reads both records and writes the one-line item disposition `_item_retired` already reads,
   or leaves the item where the reading refutes the match.

**The reading step is required, not optional.** It is the measured answer to Parasuraman & Manzey's automation
bias: ADD-760 is a false match, which the report would surface and a reading must refuse.

**What C' does that the check does not require.** CL-1082 asks only that ADD-1529 stop being re-asked. C' finds
every such raise (~~19~~ *(dated correction, 2026-12-12, A2: 24 on the shipped finder, as above)*), tells the reader WHY each is suspected, and leaves the decision with a reading session, so a
wrong match costs a line of text, never a hidden owed question.

**Break-test, to pre-register:**
- a raise with ONE id, ruled cleanly later, is reported;
- one with two ids, only one ruled later, is not;
- a later sentence that is partial, deferred, negated or HELD is not a ruling;
- the queue's membership is unchanged by the finder;
- ADD-760, the measured false match, is REPORTED (the finder is imperfect by design) and is not retired.

**Recommendation: C'.** A breaks on inference and B on discovery (step 1). It is built PROVISIONAL under the
standing rule; overturn = revert. The dispositions for the reported items are written in the same act only where a
session has read both records, and none of them is written by the finder.

## 5. Step 4 — pre-registration

**Simulation leg:** scripts/mc_r_cl1082_1_answered_later.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1082_1_answered_later.py`, which is committed alone after
this section. The gate implements C''s finder exactly as step 3 states it, over synthetic plant ledgers and the live
ledger. It prints to stdout and writes nothing. R24 seed 1082 is fixed, declared and unused: nothing is sampled.

**Plants**, each a fixture ledger of two addenda, a raise at N and a later ruling at N+5:
- P1: one id, ruled cleanly later. MUST be reported.
- P2: two ids, only one ruled later. MUST NOT be reported.
- P3: the later sentence says the ruling is partial ("R-X-1 RULED by Hussain, *"yes"*; part 2 still open"). MUST NOT
  be reported.
- P4: the later sentence negates the verb ("R-X-1 NOT ruled by Hussain"). MUST NOT be reported.
- P5: the later sentence holds it ("R-X-1 HELD by Hussain"). MUST NOT be reported.

**Live, on the ledger as read at the run.** The finder reports ADD-1529 and ADD-1634, and reports ADD-760 (the
measured false match: the finder is imperfect by design). It does not report ADD-789, ADD-790, ADD-1541 or ADD-1624
(the measured multi-id breaks). The sitting's item membership is identical with and without the report prefix.

**Criteria, fixed now.** GREEN iff P1 is reported, P2 to P5 are not, and every live condition holds. One run, no
re-runs, no amendments. On any miss, C' is not built.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1082_1_answered_later.py` (301a2e1f), committed alone after the pre-registration
(b08f6df0). It was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1082_1_run.txt`: **RED, on P3 alone.**

- P1, P2, P4 and P5 hold.
- Live: 19 reported, including ADD-1529, ADD-1634 and ADD-760. None of ADD-789, ADD-790, ADD-1541 or ADD-1624 is
  reported. Membership is unchanged.
- **P3 fails.** In `X1 RULED by Hussain, *"yes"*; part 2 still open.` the partial clause sits in its own `;`
  segment and names no id, so the finder reads the first sentence as a clean ruling. That is CL-413's anaphor
  case: an id-less partial sentence qualifies the ruling before it, which `whole_reading` refuses and the finder
  does not. 1609's real line has the same shape (CL-616's "still open" in the next segment).

**By the pre-registration, C' is NOT built.** Nothing was re-run or amended.

**Run 2 needs**, as a new pre-registration: the finder reads a ruled sentence through `ruling_record.whole_reading`
over the whole RULINGS line (CL-413's anaphor guard). It must also refuse a ruling followed in the same line by an
id-less partial sentence.

**Agreement:** the live leg and four plants agree with step 3. P3 refutes the finder's reading of partial words. It
is the same lesson CL-413 learned, and the build must reuse that reader instead of its own sentence filter.

## 7. Step 4 — pre-registration, run 2

**Simulation leg:** scripts/mc_r_cl1082_1_run2.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1082_1_run2.py`, which is committed alone after this
section. Run 1's gate and record are kept exactly as they are; nothing in them is amended. Run 2 changes only how
the finder decides that a later addendum RULES a question id. The ALL-ids rule, the report and the
retire-nothing contract of step 3 are unchanged.

**The finder, run 2.** A question id counts as ruled at a later addendum N only when one of these holds:
1. **A RULINGS segment of N.** The line's body is split at top-level `;` (`ruling_record.split_top` over
   `rulings_body`, the shipped readers). For a segment that `is_ruled_segment`, the id must be in the text that
   `ruling_record.whole_reading(seg, block)` returns, with its `quote` set. That brings CL-413's partial scope and
   its in-segment anaphor guard.
2. **The anaphor guard, carried across `;`.** This is run 1's P3 miss. The ruled segment is refused when a later
   segment on the same line, before the next ruled segment, is id-less and carries a partial word, unless it is
   the closing formula `None self-resolved.` that CL-413 already exempts (`_NOTHING_PARTIAL`).
3. **A dated note of N.** The note must be one that `ruling_record.note_rulings(block, N)` returns, with `partial`
   False and no sitting-item subject. The id must be in its head's ruled clauses (`_ruled_clauses` of
   `_note_subject`). `note_rulings` reads only CL ids as rows, so the finder reads question ids from that same
   head text.

**Plant shapes, checked before writing this** against the shipped readers, not the finder (scratch check, today's
HEAD af91a9f2 after sync):
- P3's line splits into a ruled segment and the id-less partial segment ` part 2 still open.`;
- P7's line splits the same way, with ` None self-resolved.`, which `_NOTHING_PARTIAL` matches;
- P6's note is returned by `note_rulings` with `partial` False, no item, and ruled clauses `R-PLT-1 RULED by Hussain.`.

**Plants**, each a fixture ledger of two addenda: a raise at 9001, and a later ruling at 9006:
- **P1 to P5** are run 1's, unchanged (section 5). P1 MUST be reported, and P2 to P5 MUST NOT.
- **P6:** RULINGS `none.`, plus a dated note `*Dated note, 2026-12-10: X1 RULED by Hussain.* His answer, verbatim:
  "yes, take it".`. MUST be reported.
- **P7, P3's green twin:** `X1 RULED by Hussain, *"yes"*; None self-resolved.`. MUST be reported, so that the
  guard does not refuse the one partial-word sentence that qualifies nothing.

**Live, on the ledger as read at the run.** The finder reports ADD-1529 and ADD-1634. It does not report ADD-789,
ADD-790, ADD-1541 or ADD-1624. The sitting's item membership is identical with and without the finder. ADD-760 is
not a criterion: it is run 1's known false match, and whichever way it reads is printed and recorded.

**Deciding inputs:**
- `MILESTONE_LEDGER.md`
- `adaptive_apex/governance/ruling_record.py`
- `adaptive_apex/alerts/rulings.py`

**Criteria, fixed now.** GREEN iff P1, P6 and P7 are reported, P2 to P5 are not, and every live condition holds.
Fixed seed 1082, declared and unused: nothing is sampled. One run, no re-runs, no amendments. On any miss, C' is
not built.

## 8. Step 4 — results, run 2

The gate is `scripts/mc_r_cl1082_1_run2.py` (a9841c39), committed alone after the run-2 pre-registration
(51b16f0a). It was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1082_1_run2.txt`: **GREEN**.

| criterion | result |
|---|---|
| P1 | reported, as wanted |
| P2 to P5 | not reported, as wanted; P3, run 1's miss, now holds |
| P6 | reported: a note-head ruling is read |
| P7 | reported: `None self-resolved.` qualifies nothing |
| live must | ADD-1529 (R-CL994-1 at 1542) and ADD-1634 (R-CL1073-1 and -2 at 1642) are reported |
| live must not | none of ADD-789, ADD-790, ADD-1541 or ADD-1624 is reported |
| membership | unchanged by the finder |

On the live ledger 22 raises are reported, against 19 in run 1. ADD-760 is still reported. It is the known false
match, recorded and not a criterion; a reading refuses it. Every one of the 22 is a REPORT for a reading session.
None is retired by the finder.

Nothing was re-run or amended. **C' is adopted as the build, PROVISIONAL** under the standing rule, pending
Hussain's ruling on R-CL1082-1. The finder is the gate's `ruled_ids` and `find`, moved into
`adaptive_apex/alerts/rulings.py` unchanged in reading. Overturn = revert the build commit.

**Agreement:** step 1, run 1 and run 2 agree on the live leg: 1529 and 1634 are reported and the multi-id breaks
are not. Run 2 DISAGREES with run 1 on P3 only, and by design. The difference is CL-413's anaphor guard, now
carried across `;`. ADD-760 shows the finder's known limit, a reported false match. It is why C' reports and
never retires.

## 9. Step 4 — pre-registration of the replication that repairs F2 (session A2, 2026-12-10, before its wrapper exists)

**Simulation leg:** scripts/mc_r_cl1082_1_run2_rep.py

**Why.** Section 8 reads NOT READY on F2. In section 7 I declared the gate's inputs as a bulleted list under a
label the feasibility reader matches, so it read the list's first bullet as a declared input that no o4e block
carries. That was my error, and the estate's memory had already named that trap. This gate fits nothing to data
and samples nothing, so it has no input whose extent can be counted, and this section declares none, as section 5
did. The parse was checked before this commit: `prereg_feasibility.declared_inputs` on this section returns an
empty list. Sections 7 and 8 are not edited.

**Nothing about the test changes.** Section 7's finder, plants, live conditions and criteria apply, by reference.
The gate under test is pinned by its git blob:

- `scripts/mc_r_cl1082_1_run2.py` at blob 649e57451459533df3888f04a66cf584863ec369

This test's own gate, committed alone after this section: `scripts/mc_r_cl1082_1_run2_rep.py`. It runs the
pinned gate unchanged, captures its output, and compares it line by line with section 8's record,
`research/f35_runs/mc_r_cl1082_1_run2.txt`.

**Decision rule.** GREEN iff the pinned gate's blob matches, the gate's own verdict is GREEN, and its output
reproduces section 8's record exactly. The live ledger may have grown since section 8, so where only the live
report lines differ, each difference is printed, and the run is GREEN only if every section-7 criterion still
holds. Fixed seed 1082, declared and unused. One run, no re-runs, no amendments.

## 10. Step 4 — results of the F2-repair replication

The gate is `scripts/mc_r_cl1082_1_run2_rep.py` (849ea0f9), committed alone after section 9 (8bc03fe1). It was
compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1082_1_run2_rep.txt`: **GREEN**. The pinned blob matched, the gate under test read
GREEN, and its output reproduced section 8's record exactly (0 differing lines). Nothing was re-run or amended.
Section 8's result and C''s PROVISIONAL adoption stand.

**Agreement:** the replication and run 2 agree line for line. Nothing was learned about the finder; the record
now carries a pre-registration whose declared inputs parse.

*Dated note, 2026-12-11 (session A2, F35 / CL-1152):* run 1's gate, `scripts/mc_r_cl1082_1_answered_later.py`, read RED
on P3 on every close that selected it, with no row naming it, because its RED is its own recorded result (section 6).
CL-1082 is FIXED in addendum 1754 (C' built on run 2), so under R-CL958-1 the gate is now a class entry in
`adaptive_apex/governance/accepted_reds.py`. Its clauses are exactly {P3}, read from `research/f35_runs/mc_r_cl1082_1_run.txt` by the
reader `rcl1082_1_print`. Today's run (`research/f35_runs/rescore2/mc_r_cl1082_1_answered_later.txt`) reads {P3}.
