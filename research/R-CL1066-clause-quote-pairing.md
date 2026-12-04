# R-CL1066 — each row of a many-row RULINGS line binds its OWN clause's quote (F35, CL-1066)

Session A2, worktree wt-A2, 2026-12-04. Base `890d20ab`. The cluster F35-SITTING-RULING-ROUTE was
handed to A2 by amos-assistant on Hussain's word *"yes for f35 to A2"* (batch B-2026-12-04d), and
CL-1066 was named to go first because it holds CL-616's cell unwritten.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-1066: *"`tools/record_ruling.py`
writes the WRONG verbatim quote into a row's ruling cell when the addendum's RULINGS line rules several
rows, each with its own quote"*. The code is `adaptive_apex/governance/ruling_record.py`, `segment_quote`:
*"A segment carrying its own \*"..."\* binds THAT quote."*

- Step 1, our own cached data: the live `MILESTONE_LEDGER.md`. Addendum 1609's RULINGS line rules ten
  rows in ten sentences, each with his own words, and has one `;` only (after CL-616's clause).
  `ruled_segments` splits on `;` alone, so the first nine rulings form one segment.
- Step 2, the failing thing's own docstring: `segment_quote` binds *"THAT quote"*, which means the
  segment's FIRST `*"..."*`. CL-382 (the docstring's own measurement) considered a segment WITHOUT a
  quote among several, never a segment WITH several. **The docstring states the defect as its design.**
  Step 2 answered.
- Reproduced on this tree (`research/measure_cl1066_pairing.py`, and by hand at 890d20ab). Against
  1609 as it stood before 675ca109, the whole reading gives: CL-695 "yes", CL-1057 "yes", CL-616 "yes",
  CL-781 "yes", CL-989 "keep it same as night", CL-1021 "keep it same as night". **Six rows are wrong,
  not the three the row names.** CL-1057, CL-781 and CL-1021 were never checked by the assistant's dry
  runs. CL-748 reads "yes", right by position alone.

## Differential

1. **The segment is the binding unit.** One `;`-segment holding several rulings binds its first quote
   to every row it names. Separated by the reproduction above, where every row of the first segment
   reads its first quote and every row of the second reads "keep it same as night".
2. **"In part" is not a partial word.** CL-616's sentence reads *"RULED in part by Hussain"*. `_PARTIAL`
   has no `in part`, and "still open" sits in the next `;`-segment. So the WHOLE reading admits
   CL-616, a row ruled only in part. This is a second defect the row does not name. It is separated by
   reading CL-616 whole on 890d20ab, which returns a ruling.
3. **The one-row note reads whole.** The assistant's NOTE3 under 1609 says in its body *"R-CL616-4,
   R-CL616-5 and R-CL616-6 stay open"*. `_BODY_PARTIAL` reads only "question N of", so the note reads
   as ruling CL-616 WHOLE. `newest_ruling` then picks it, and `plan` run WITHOUT `--still-open` would
   close the row. That is the row's *"the same row without `--still-open` read the note's quote"*. It
   is not just a quote mismatch: the writer would retire an open row. Separated by
   `newest_ruling(1609, CL-616)` returning NOTE3 at 890d20ab.
4. **`--still-open` ignores the note.** CL-384's note precedence fires only when the RULINGS reading
   FELL BACK to the block's quote. A reading that bound the wrong quote of its OWN segment never fell
   back, so no note can correct it in either mode. This is the row's `--still-open` observation, and
   it is a consequence of 1: once 1 is fixed, the part path binds CL-616's own sentence.
5. Rejected: **the sentence splitter**. `sentences` already never splits inside a quotation or
   parentheses (CL-413), and on 1609 it yields one sentence per ruling (measured).

## Gap (R3)

**Missing:** a binding from each row to the quote in ITS OWN ruled clause when one segment carries
several of his quotes. Also missing: a partial reading of "in part" and "stay(s) open", in the
RULINGS line and in a one-row note's body.

**Today, in its absence:** the writer puts a neighbour's words into the row's cell as Hussain's ruling.
The sitting's `ruled_rows` retires rows on the wrong quote. And the writer would close CL-616 WHOLE
from a note that says three of its parts stay open. The assistant has worked around this by hand, with
one-row notes and by leaving CL-616's cell unwritten.

**What the mechanism does that the check does not require:**
- It REFUSES rather than guessing when a sentence carries two quotes for two rows. That is 1609's
  "CL-748 and CL-781 ... *"yes"* and *"recommendation taken"*", where only order pairs them.
- It refuses when a row is named by no ruled sentence of a many-quote segment.
- It lets a same-addendum note supply the quote wherever the RULINGS reading refused, not only where
  it fell back.
- It makes the writer's newest-pick test closure on the row's OWN sentence, so a partial word about
  another row's ruling no longer blocks CL-955's closing.

## Classification

Engineering. The register cell reads `Needs a ruling: no`. This changes no money, venue order,
universe or compliance setting, and makes no §51 or §46.3 amendment. It rewrites nothing append-only,
sends nothing externally, and puts no new number into a decision path. The fix ONLY removes or
corrects bindings: no row is newly retired by `ruled_rows`, and two are no longer retired (CL-748 and
CL-781, refused). That is the fail-closed direction. The rows stay on the board's
"ledger says ruled" view until a one-row note gives each its quote.

## Pre-mortem

Assume this failed within a month. The likely causes:
- A future many-row line puts the verb in one sentence and the quote in the next (*"CL-1 RULED by
  Hussain. His words: \*"a"\*."*). It is refused. That is fail-closed, and the refusal names CL-1066.
  The assistant restates the clause or writes a one-row note. Measured: no such shape on the ledger
  today (see Measured).
- A sentence the splitter cuts inside his words, because a plain `"` is unbalanced in the prose. The
  row is then named by no ruled sentence and refused. Again fail-closed.
- "stays open" in a one-row note's body names ANOTHER row's part. That note is then read as partial,
  and its own row is not closed by the writer. Fail-closed: the row stays on his queue. Measured: no
  whole note on the ledger changes reading (see Measured).
- The adopt authority (`adaptive_apex/governance/adopt_authority.py` `addendum_rulings`) still gives
  each id of a segment the segment's first quote. **Not changed here** (outside the claim). It reads
  the quote as display text only, and authority there rests on the id being ruled. It is carried as a
  LEFTOVER, not silently.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | O'Keefe, Pareti, Curran, Koprinska, Honnibal, *A Sequence Labelling Approach to Quote Attribution*, EMNLP 2012 | Quote attribution is resolved within the quote's own sentence or paragraph: the attributed span is local. **It also argues the other way.** Simple nearest-mention and positional baselines score high on news text, so binding by order would often be right. |
| A | Pareti, *PARC 3.0: A Corpus of Attribution Relations*, LREC 2016 | An attribution relation is SOURCE, CUE (the verb) and CONTENT, annotated within one relation span. The cue verb and its content are paired by the clause, not by the document. Here: "RULED by Hussain" is the cue, and the quote in the same sentence is its content. |
| A | Elson & McKeown, *Automatic Attribution of Quoted Speech in Literary Narrative*, AAAI 2010 | The hardest and most error-prone cases are quotes with no speaker in their own clause, attributed from context. That is the case the fix REFUSES rather than resolves. |
| A | Gawron & Kehler, *The Semantics of Respective Readings, Conjunction, and Filler-Gap Dependencies*, Linguistics and Philosophy 2004 | "A and B ... x and y" admits a collective or a respective reading, and the respective one is licensed by context or an explicit "respectively". 1609's CL-748/CL-781 clause has neither, so pairing it by order is a reading, not the record. |
| B | Hussain's own one-row notes under 1609 (amos-assistant, 675ca109), the estate's practitioner workaround | One row per note binds correctly. That shaped the note-precedence extension and decides nothing. |

Decided on A: attribution is clause-local (PARC, O'Keefe), and an ambiguous respective reading is
refused (Gawron & Kehler, Elson & McKeown). The source that argues the other way (O'Keefe's positional
baselines) is right that order usually pairs correctly. But a cell attributes words to Hussain, and a
misattribution is the exact harm the row names. So the fix takes the clause where it is unambiguous
and refuses where it is not.

## Reconciliation

- **Code** (what runs): the segment's first quote binds every row the segment names. CL-384's note
  precedence applies only on fallback.
- **Vault** (what was ruled): CL-382, ruled in ledger addendum 870, says a row binds the quote of ITS
  segment and refuses when it cannot be read. CL-1066's own Status cell asks for the same thing one
  level down, at the clause.
- **Research**: attribution is local to the clause, and an ambiguous pairing is refused.

They disagree because of a **stale assumption**, not an overturned one. CL-382 assumed one ruling per
`;`-segment, which held for the ledger it measured (2026-10-23). The assistant's sitting form since
then writes one ruling per SENTENCE, with `;` only where a clause holds a list. The reconciled reading
binds at the clause when a segment carries two or more distinct quotes, and leaves every segment with
one quote exactly as CL-382 reads it.

## Measured on this tree

Derived from data: the live `MILESTONE_LEDGER.md` at `890d20ab`, every addendum. The script is
`research/measure_cl1066_pairing.py` (OLD is the module at `HEAD`, NEW is the candidate). It compared
**421** (addendum, row) pairs on three readers (whole, part, newest) and the whole-ledger
`ruled_rows`.
- **26 readings differ. 24 are in 1609 and every one is a correction:**
  - CL-1057, CL-989 and CL-1021 now read their own quotes.
  - CL-780 reads *"yes."* verbatim.
  - CL-695 takes its one-row note.
  - CL-748 and CL-781 are refused.
  - CL-616 whole is refused, and CL-616 part binds "D with a fix ...".
  - CL-22 part, which was "keep it same as night" for a ruling 1609 says is *"HELD ... NOT ruled"*, is
    refused.
  - CL-616 newest is None, where it was NOTE3, which would have closed the row whole.
  - CL-935 newest now finds its closing ruling, where it found none, because the segment's "still
    open" belongs to CL-616.
- **The two outside 1609 are corrections too.** 856 CL-351 part read "a is approved", the first of
  three quotes bound by position, for R-CL351-1/-2, whose quotes are "yes". 1612 CL-286 part read
  CL-797's "recommendation taken for 1" for *"R-CL286-3 NOT ruled"*. Both are refused now.
- `ruled_rows` reads 252 rows old and 250 new. Eight differ, all of them 1609's rows: six re-quoted,
  and two (CL-748, CL-781) no longer retired.
- Of the ledger's **208** structured dated notes, exactly **one** changes its partial reading: 1609's
  NOTE3 (CL-616), now partial. Measured with the two modules side by side, comparing `note_rulings`
  ids and partial flag per note.

**Simulation leg (planted run):** `tests/test_cl1066_clause_quote_pairing.py` holds 11 plants (RED on
890d20ab) and 4 twins (GREEN on both), over 1609's RULINGS line copied verbatim under a fixture
number. No figure, threshold or policy value moves, so no Monte Carlo is owed by drill step 13. The
whole-ledger replay above is the scenario check: every past reading either stays or is corrected.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** nothing is fitted. The
  rule (pair by the ruled sentence, refuse on 0 or 2 or more) was fixed from the attribution literature
  before the ledger was measured. The measurement then counted what it changes. A count of 26 out of
  421 describes the record and tunes nothing.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-382 (addendum 870) is extended within its own principle,
  and every one-quote segment reads exactly as before. CL-384's precedence keeps its fallback case and
  adds the refused case. CL-394's `ruled_segments` is untouched: "in part by" is read only on the part
  path, by `_RULED_PART_BY`. CL-413's scoping is untouched. CL-638's newest-pick keeps its rule and
  reads the row's own clause.
- **An existing module it duplicates:** none. The pairing lives in `ruling_record`, the one reader,
  beside `segment_quote` (`tools/capability_inventory.py --check "ruling quote"` and `"quote pairing"`
  match no other module).
- **Broke, then fixed:** (1) The first candidate read "stays open" only on the RULINGS line. 1609's
  NOTE3 still closed CL-616 whole through `newest_ruling`. `_BODY_PARTIAL` now reads it, pinned by
  `test_plant_the_writer_never_closes_a_part_ruled_row_from_such_a_note`. (2) With "in part" partial,
  `newest_ruling` tested closure on the WHOLE segment, so CL-955's closing ruling failed on CL-616's
  words. Closure is now tested on the row's own clause (`LedgerRuling.clause`), which the 1609
  measurement shows for CL-935. (3) The focused set caught the first `_BODY_PARTIAL` widening reading
  HIS quoted words ("a, the rest is still open to debate") as the record's partial claim, which
  CL-638's `test_break_his_quoted_words_are_not_the_records_partial_claim` forbids. The open words
  (`_BODY_OPEN`) are now read with his quotes set aside. The old "question N of" pattern is kept as
  it was. Re-measured after the fix: the same 26 readings and the same one note.

## Proof (focused set, drill step 18)

Before, on 890d20ab's bytes: 693 collected, 690 passed, 3 errors. All three are
`tests/test_adopt_authority.py` fixture `git commit` / `git add` calls exiting 128 (ENV, under
`-n 6`). The ruling gates, run through `release_gates._default_runner`:
- GREEN on HEAD and on the change: cl382, cl394, cl498_500, cl703.
- RED on HEAD and unchanged by the change: cl307 and cl313 (`ValueError: Sample larger than
  population`), cl406, cl413, and cl132 (that last one is CL-995 in this cluster).
- cl242 (CL-1007) TIMED OUT at 900 s on HEAD.

No gate changed its exit code.

After, on the change: **708 collected, 708 passed** (the same files plus the 15 tests of
`tests/test_cl1066_clause_quote_pairing.py`; the three ENV errors did not recur).
- **Not breakable here:** the respective reading of "CL-748 and CL-781 ... x and y" is refused, not
  guessed. Pinned by `test_plant_two_rows_with_two_quotes_in_one_sentence_are_refused_not_paired_by_order`.

## Agreement

**Agreement:** code, vault and research agree once the binding unit is the ruled clause. CL-382 already
said "the row's own segment, else refuse", and the literature says attribution is clause-local. They
DISAGREE on one point, and this note records it rather than smoothing it over. The research's own
baselines say positional pairing is usually right, and the fix refuses it anyway, because the record
here is a statement of HIS words and the cost of a wrong attribution outweighs a refusal the assistant
cures with a one-row note. The second finding, beyond what the row reported: three more rows read
wrong (CL-1057, CL-781, CL-1021). CL-22's held ruling was read as ruled. And the writer would have
closed CL-616 whole from the assistant's own note.
