# R-CL498-500: three shapes the rulings sitting could not see

*2026-11-03, session adaptive-apex-oneclick-prod-e0, cluster F35-SITTING-RULING-ROUTE (faults CL-498,
CL-499, CL-500). All three were found by CL-460's blind label set LS2
(`research/R-CL460-gate-label-drift.md` section 4), where the labeller's reading of a row's MEANING
differed from what the convention routes. The ledger addendum is the record; this note is the reasoning.*

## 1. The faults, re-verified (station 1)

| Fault | Claim | Measured 2026-11-03 | Verdict |
|---|---|---|---|
| CL-498 | the sitting asks CL-62 though the ledger says it stands ruled | `RL.queue()` holds CL-62. Addendum 768's RULINGS line, verbatim: *"CL-62's clock question stands as ruled on 2026-08-14."* `RL.ledger_contradictions` lists CL-322, 341, 423, 425 and 482, but not CL-62 | HOLDS |
| CL-498 | (why the CL-307 list misses it) | `ruled_rows` binds a row only through `whole_reading`, and only with a verbatim quote (CL-382: *"a refused quote retires nothing"*). A sentence saying a question *stands* ruled carries no quote | HOLDS |
| CL-499 | the door tells writers to omit yes, and the reader needs yes to watch | `fault_intake.py:328-332`, verbatim: *"say a conditional ruling without the word"*. `ruling_cell` reads a `no` cell CONDITIONAL only when a clause holds yes. The door also refuses a cell that LEADS with a condition. So **no conditional ruling written through the door could be watched**: the watch read 0 rows | HOLDS, wider than stated |
| CL-500 | CL-246 recorded RULED whole from a ruling that defers part of the decision | addendum 1006's RULINGS line, verbatim: *"CL-246 RULED by Hussain, \*"yes"\* (measure first with the refined scope; the fake and catch bars set by him after reading it)"*. `ruling_cell` on the live cell returns RULED. No `_PARTIAL` word matches | HOLDS |

Who consumes the routing (R4 step 4): the bot's sitting (`queue`), the governance-interval receipt,
`tools/fold_clusters.py` (the queue, plus the CL-307 contradictions), and `tools/rulings_tickets.py`, which
prints the conditional watch and is the first command a resuming session runs.

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Harkema, Dowling, Thornblade & Chapman, *ConText: an algorithm for determining negation, experiencer, and temporal status from clinical reports*, J Biomed Inform 42(5), 2009, pp. 839-851. **CITED AND NOT QUOTED** in this note; the estate's own CL-394 reader ports its triggers (`ruling_record.py`'s `_NEG_TRIGGER` comment names ConText's hypothetical triggers) | a mention under a hypothetical trigger such as *if* is a different status from a current one | **SHAPES CL-499.** A ruling named under a condition is a HYPOTHETICAL obligation: watched, not asked. This is the same classing the reader already applies to `no ...; YES later, if` |
| A | Chapman et al., *A simple algorithm for identifying negated findings and diseases in discharge summaries* (NegEx), J Biomed Inform 34(5), 2001. **CITED AND NOT QUOTED** here, as already ported by CL-394 (`verb_negated`) | pre-negation triggers (*not, no, without*) scope over the following words of the clause | **SHAPES** CL-499's guard ("not a ruling", "no ruling is needed if") and CL-498's (a standing sentence the clause negates lists nothing). `verb_negated` is reused, not re-implemented |
| B | Kiyavitskaya, Zeni, Mich & Berry, Requirements Engineering 13(3), 2008, as quoted in `research/R-CL132-sitting-ruling-route.md` section 2 | a tool for a natural-language task *"must find every instance of p ... It is acceptable that the tool report false positive instances ... so long as [they do] not overwhelm the user"* | **THE SOURCE THAT ARGUES THE OTHER WAY, and here it argues FOR the build.** The two new lists are recall-first and REPORT-ONLY. Neither one asks Hussain anything, so a false positive costs a session one reading, never his decision |
| B | Mavin, Wilkinson, Harwood & Novak, *EARS*, IEEE RE'09. **CITED AND NOT QUOTED** (as in R-CL132) | a conditional requirement is written *IF <trigger>, THEN ...* and is not active until its trigger holds | the door's corrected guidance names that form: `no — ...; a ruling only if <trigger>` |

**No A source decides whether a stale cell should be retired**, and none was looked for. That question is
the estate's: R2 (*"Check the record for an existing disposition before raising a ruling; if one exists,
do not re-ask"*), set against CLAUDE.md's rule that the dated ledger entry, never a vault note, is the
record of a ruling. A RULINGS sentence that says a question "stands as ruled" IS a ledger entry. But it
carries none of his words, and CL-382 ruled that an unquoted segment retires nothing. Hence REPORT-ONLY:
the list names both owners, and the record route (the one writer, `tools/record_ruling.py`) does the rest.

## 3. Reconciled, and what was built

**The code** routed by structure (CL-132) and bound rulings by quote (CL-382). **The vault**'s door,
written before CL-132's reader, still told writers to avoid the one word the reader needed. **The
research** says a conditional mention is a status of its own, and that recall comes first where the
cost of a false positive is small. Where they disagree, the reason is a stale document: the door's comment
still cited the 2026-10-05 substring reader, which R-CL132 section 6 had flagged for the door's owner
three weeks earlier, and nobody acted on it.

* **CL-499.** In a `no` cell, a clause naming a ruling (or his call, or a decision) under a condition word
  reads CONDITIONAL, so it is WATCHED and never asked. Its negation guard excludes "not a ruling", "no
  ruling ... if" and "needs none". The door keeps refusing yes in a `no` cell (no check is changed), and its
  refusal message now names the form the sitting watches. The struck comment says why.
* **CL-498.** `ruling_record.standing_rulings` reads every RULINGS sentence that says a row's question
  stands as ruled, already ruled, or was ruled on an earlier date, unless the sentence's own clause
  negates it (`verb_negated`). `rulings.record_gaps` lists each OPEN row still ASKED under such a sentence:
  STANDING_RULED, report-only. The queue is unchanged.
* **CL-500.** `ruling_record.deferred_rulings` reads every RULINGS sentence that rules a row while leaving
  part of the decision to him ("set by him after", "his to set once"). The writer's `plan` now REFUSES to
  record such a ruling whole and asks for `--still-open`. `record_gaps` lists a cell that was recorded
  whole before: DEFERRED_RECORDED_WHOLE, and only when the cell cites that very addendum.
  `tools/rulings_tickets.py` prints both lists.

**A design that was built, measured, and withdrawn in this session.** The first build added the deferral
form to `_PARTIAL`. That is the most direct fix, but it changes what `ruled_rows` retires (CL-246 leaves
the set). `scripts/mc_cl394_ruled_negation.py` N7 freezes that set, so it went RED (rows_only_old CL-246).
Re-pointing a frozen check in the same act as the build that moves it is what R3 forbids. The
deferral was therefore taken OUT of `_PARTIAL` and placed at the two points where it does harm: the writer
(prevention) and the gap list (detection). `ruled_rows` is byte-for-byte unchanged in behaviour.

**What the mechanism does that the check does not require (R3).** The rows ask for CL-62, CL-423 and
CL-246 to be visible. The mechanism also:

* (a) makes every FUTURE conditional ruling written the door's way watchable, and tells the writer how;
* (b) stops the writer recording any future deferral whole;
* (c) lists stale standing rulings by a rule, not by id, so the next one is caught on the day it is
  written.

**What was deliberately NOT changed.** The queue: no row enters or leaves it (OWED 30, UNREADABLE 4 and
PROVISIONAL 1 are the same before and after, measured). Also not changed: `ruled_rows`, the door's refusal
criterion, and any vault cell. CL-62's and CL-246's cells are the record route's to write, and the
hand-off names both.

## 4. The measurement (station 6)

* **CL-499 lexicon**, derived from data, over all 493 fault rows: a ruling word and a condition word in
  one clause of a NOT_OWED cell flag exactly CL-49, CL-161 and CL-423 (two closed, one open). Clauses that
  name a ruling WITHOUT a condition (CL-69's *"a convention to fix, not a ruling"*, CL-123's *"operations,
  not a ruling"*) are not flagged. After the build, the conditional watch holds CL-423, and the class
  counts move only NOT_OWED 388 to 385 and CONDITIONAL 3 to 6.
* **CL-498 lexicon**, derived from data, over every RULINGS sentence on the ledger: six sentences match
  (addenda 497, 557, 651, 662, 687, 768). Only 768's names an OPEN row still asked (CL-62). The others name
  no row, or a row already closed or ruled.
* **CL-500 lexicon**, derived from data: exactly one RULINGS sentence on the ledger, 1006's (CL-246).
* **Live effect**, measured: `record_gaps` returns exactly CL-62 STANDING_RULED (addendum 768) and CL-246
  DEFERRED_RECORDED_WHOLE (addendum 1006).

## 5. The simulation

`scripts/mc_cl498_500_record_gaps.py`. L1 is a seeded grammar (seeds 7, 11 and the run day's ordinal) of
the shapes in section 3, with their negations and a RULED cell citing a different addendum. L2 is REAL,
pinned at LS2's vault commit a4c5979 with the ledger cut at addendum 1031. It is scored against the blind
labeller's recorded MEANING, never the readers' output: CL-62 must be listed STANDING, CL-246 DEFERRED,
CL-423 watched, and every other OPEN row must be on no list. Six plants must read RED: each new rule
removed, each negation guard removed, and the cited-addendum check dropped. The verdict and the counts
are in the addendum.

## 6. Before adopting it

* **Hindsight labels.** L2's truth is the blind labeller's, written before any of these readers existed.
  Two of its six meaning calls were NOT adopted (CL-463, CL-491; R-CL460 section 4 gives why), and the
  pinned leg treats those rows as on no list.
* **Small N per cell.** One live instance each for CL-498 and CL-500, and one open instance for CL-499.
  The lexicons are measured against the WHOLE record, not tuned to these instances. L1 covers the
  combinations the record does not hold.
* **Uncounted trials.** One withdrawn design (the `_PARTIAL` extension, section 3). One of the gate's own
  plants was UNFIREABLE on its first run: with the negation guard removed, the grammar's negated cells
  still read NOT_OWED, because "no ruling is needed if" never matches the ruling-mention pattern. So the
  guard had no case to guard. The grammar gained the guard's own shape ("not a ruling, even if ..."), and
  the plant then reads RED. The first draft of
  this note's test file also used the door's API by the wrong names; that was fixed before any run counted.
* **Cost differences.** None. Nothing on the money path reads the sitting.
* **A settled ruling re-opened.** None. CL-62's 2026-08-14 ruling and CL-246's addendum 1006 are read as
  given, and CL-382's quote rule is kept: nothing unquoted retires anything.
* **A module duplicated.** None. The ledger readers reuse `split_top`, `rulings_body`, `sentences` and
  `verb_negated`. The gap list sits beside `ledger_contradictions`, which reads the quoted form, and does
  not replace it.

## 7. What is left open

* CL-62's and CL-246's CELLS. The record route writes them: amos-assistant, with `tools/record_ruling.py`
  (CL-246 `--still-open`). CL-62's 2026-08-14 ruling carries no quote, so the writer will refuse it as it
  stands. Recording it is a question for Hussain's assistant, raised in the hand-off.
* E (pre-registered): over the next 30 days, count rows that `record_gaps` lists and the record route then
  confirms, against rows it lists wrongly. If wrong listings exceed confirmed ones, the lexicons are
  narrowed.

**Agreement:** the three legs agree. The measurement shows each defect is real and each lexicon is precise
on the whole record. The simulation shows each rule holds under order, negation and a mis-cited
addendum, and that removing any one of them is seen. The literature classes a conditional mention as its
own status and puts recall first where a false positive is cheap. That holds here because both new lists
are report-only. They disagree on one point, and it is recorded rather than resolved: the most direct fix
for CL-500 (a partial word) is the one the estate's own frozen gate forbids in this act, so it was not
taken.
