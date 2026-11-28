# R-CL413: the scope of a PARTIAL word in a ruled RULINGS segment (F35, CL-413)

Session adaptive-apex-oneclick-prod-e0, 2026-10-28. F35-SITTING-RULING-ROUTE, handed by Hussain in session; CL-413 its
one open row. Pre-registration `artifacts/mc_cl413_partial_scope/preregistration.md` (sha1 in `prereg_sha1.txt`,
written before the reader; one dated amendment). Gate `scripts/mc_cl413_partial_scope.py`. Tests
`tests/test_cl413_partial_scope.py`.

**Unlike CL-394, this fix WIDENS what is accepted**, so it is the direction R-CL406-1 took (removing a refusal widens
what authorises an adopt), and it is carried as one self-resolved provisional, **R-CL413-1** (section 7).

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/ruling_record.py`: `def is_partial(seg): return
bool(_PARTIAL.search(seg))`, over the segment `split_top` returns, which splits on `;` only; read by `ledger_rules`
(`... and (allow_partial or not is_partial(seg))`), `ruled_rows` (`if is_partial(seg): continue`) and
`adopt_authority.addendum_rulings` (`if RR.is_partial(seg): continue`).

- **Step 1, our own data.** Committed ledger at cf60a200: 156 ruled RULINGS segments, **10 refused** by `is_partial`
  — the row's figure, reproduced. Hand-labelled in the pre-registration §2 before any code.
- **Step 2, the docstring.** `_PARTIAL`'s own comment: *"a segment that rules only PART of a row, or says part is
  still open, retires nothing"*. It means the ROW's part; nothing in it intends another ruling's sentence.
- **Step 3, provenance and scope.** CL-382 / CL-313 wrote it for segments that rule one row; the multi-sentence,
  multi-ruling segment (619, 776, 820) is outside the scope it was written for.
- **Step 4, consumers.** The cell writer (`ledger_rules`), the sitting's report-only contradiction list
  (`rulings.ledger_contradictions` via `ruled_rows`), and the adopt authority, which REQUIRES a quote.
- **Step 5, what happened.** None of the five fault rows the refused segments rule (CL-26, CL-02, CL-03, CL-115,
  CL-335) is OPEN today; every one is disposed in its cell. **The row's "Not measured" clause, measured: 0 rows wait
  on the sitting because of it.** None of the refused rulings names a release, so none could authorise an adopt
  either. The harm is prospective: every future ruling written in the "... . None self-resolved." form.
- **Clause (a), two findings the row does not state, both found by reading the 10:**
  1. The refusal was accidentally SHIELDING two defects. Un-refusing naively reads **CL-15** as ruled by 622 (the `CL-`
     id regex matches inside `R-CL-15`), and binds the block's FIRST starred quote to five readings — "Recommendation
     to Hussain: (a)" as Hussain's word on CL-02, "Take cluster F21-GOVERNANCE-TOOLING." on R-F21-1. That fallback is
     **CL-384** (F111, Needs a ruling YES, unruled); this fold must not decide it and must not widen its reach.
  2. The adopt authority reads ids from the WHOLE segment, so un-refusing 776 and 820 would credit **R-F21-2..6,
     R-F91-8** (self-resolved PROVISIONALS) and **CL-342** (Needs a ruling YES) as ruled.

## 2. Gap (R3)

**Missing:** a reading of WHICH ruling a partial word qualifies. **Today:** one partial word anywhere refuses every
ruling in the segment.

What the mechanism does that the check does not require:
1. ids come only from ruled, partial-free sentences, and an id a partial sentence names is never read (619's CL-115);
2. an id-less qualifier sentence refuses the ruling before it — the anaphor guard;
3. a scoped reading binds only its OWN quote, so a citation ("verbatim there") cannot shadow the quoted ruling it
   cites (776's R-F21-1 stays 775's);
4. a reading whose every id is qualified again rules nothing, not even its addendum as `ADD-N`;
5. the `CL-` id is never read inside a ruling id, on every path.

## 3. Sources, graded

| Grade | Source | What it says (read from source) | Used for |
|---|---|---|---|
| A | Farkas, Vincze, Móra, Csirik & Szarvas 2010, CoNLL-2010 shared task (ACL W10-3001) | *"Uncertainty detection has two levels"*: sentences or *"in-sentence spans which are speculative"*; the in-sentence task *"has benefits ... there may be spans containing useful factual information in a sentence that otherwise contains uncertain parts"*. For verbal cues the scope *"ends at the end of the clause or sentence"*; scope resolution is defined *in-sentence*. Best Task 1 F1 about 60 (Wikipedia) and 86 (biology) | the unit: a qualifier's scope does not cross its sentence; a whole-segment test is the coarse level the task rejects |
| A | Harkema et al. 2009, *J Biomed Inform* 42(5) (ConText) — **CITED AND NOT QUOTED here**, as quoted in `research/R-CL394-ruled-negation.md` §3 | scope runs to the end of the sentence or a termination term | the CLAUSE arm, which the simulation rejects |
| A | Vincze 2013, IJCNLP, "Weasels, Hedges and Peacocks: Discourse-level Uncertainty" — **argues the other way** | uncertainty that *"depends on the context, the speaker and the discourse and it cannot be determined out of context"*; annotator agreement only κ 0.46 for hedges, *"identifying discourse-level phenomena is not straightforward"* | the anaphor guard: a qualifier need not name what it qualifies, so an id-less partial sentence refuses |
| A | Read, Dridan, Oepen & Solberg 2012, COLING, "Sentence Boundary Detection: A Long Solved Problem?" | prior work read SBD *"too narrowly, leading to overly optimistic estimates"*; *"performance levels upwards of 99% ... are not generally available"*; genre variation matters | the splitter is measured on our own ledger and gated (P_ABBREV, N_ABBREV_SPLIT), never assumed; the guard backstops a wrong split |
| C | none leaned on | | |

**Reconciliation, not ranking.** CoNLL-2010 says scope is in-sentence; Vincze says some uncertainty is discourse-level.
They are about different cues: a cue sentence that names its own subject ("R-ECON-2 still owed") is in-sentence; one
that does not ("The second half is still owed.") reaches back. The built rule follows both: sentence scope for an
id-bearing qualifier, a refusal for an id-less one, with one exception, the estate's closing formula "None
self-resolved.", which qualifies nothing. Read et al.'s caution is why the guard exists at all: a split in the wrong
place leaves an id-less qualifier, which then refuses.

## 4. Measured on our own record (pre-fold ledger, cf60a200)

The reader newly admits exactly the hand labels: 619 R-ECON-1 and R-ECON-2, 620 CL-26, 622 CL-02 and R-CL-15, 623
CL-03, 820 CL-335, each with its own quote. Refused, as labelled: 722, 776 (no own quote), 800, 850. Never read:
CL-15, CL-115, CL-342, R-F21-2..6, R-F91-8. Every reading the pre-fold rule admits is admitted identically (146 of
146). The sitting: `ruled_rows` gains CL-26, CL-02, CL-03 and moves CL-335 from 819 to 820 (the same quote); the
open-row contradictions on the live vault are unchanged (CL-322, CL-341, CL-384, CL-421 before and after). The adopt
index gains R-CL-15 and R-ECON-1 (R-ECON-2 already resolves to its newer ruling, 716) and addenda 619, 620, 622,
623, 820; no held id changes.

## 5. Simulated: pre-registered, with held-out sets

Five arms (OLD; IDSEG, ids from the whole segment; CLAUSE, ConText's clause; SENT, sentence scope without the
guard; NEW). Sixteen classes (seven positive, eight negative, two residual), 300 worlds a class a seed, seeds 20261028
and 413. T for writing; H written at the same time; **H was seen at the first run** (the gate prints it), so a fresh
**H2** was written before the reader fix (amendment 1) and S5 reads it.

| Arm | false ids (T+H+H2) | H2 positives refused | ledger labels | admissible |
|---|---|---|---|---|
| OLD | 0 | 4,200 | no | no |
| IDSEG | 5,400 | 0 | no | no |
| CLAUSE | 13,200 | 0 | no | no |
| SENT | 5,400 | 0 | yes | no |
| **NEW** | **0** | **0** | **yes** | **yes, adopted** |

GREEN 8 of 8 on the fixed seeds, on a fresh seed and twice byte-identically (run records under the gate's artifacts
folder); five plants, each RED (section 6 of the pre-registration).

## 6. Break test

| Hazard | Finding |
|---|---|
| Reused holdout | H was seen at the first run; it is not used for adoption. H2 was written after the first run and before the fix, and read once, at the final run. |
| Hindsight labels | The 10 ledger labels were written before the reader, by the rule's author — a LIMIT, not blind. |
| Small N per cell | the ledger has 10 refused segments; the planted classes carry the rates; labels are deterministic by construction. |
| Uncounted trials | two gate runs before the final: one at 30 worlds (RED, amendment 1), then the fixed build. |
| Cost differences | none: governance text, no money path. |
| A settled ruling it re-opens | none. CL-382's quote rule is untouched for every unpartial segment; CL-384's fallback is neither applied to nor removed from the old path; CL-394's clause reader decides every verb. |
| An existing module it duplicates | the sitting's own prose sentence splitter (`rulings._sentences`) splits narrative paragraphs for another question (raises); one of the five readers of RULINGS segments was not duplicated — `whole_reading` is the one owner, and all three consumers call it. |
| A false invariant of the gate's own | S7 predicted R-ECON-2 newly indexed; the index keeps the NEWEST ruling and R-ECON-2's is 716. Restated from the record in amendment 1; not loosened. |
| A defect of the build's own | N_BACKREF: a reading whose ids were all masked was admitted with no id, i.e. as a whole `ADD-N` ruling. Fixed before the final run. |

**The residual, chosen fail-closed.** A partial word in the ruled sentence itself refuses it, even where it qualifies
the WORK ("(N = 10, A = 72 h, replay owed)", 850) or is the ruled CONTENT ("every self-resolved provisional ...
ratified", 722): 600 of 600 per set in each residual class. A refusal leaves a ruling visibly unread; telling "replay
owed" from "the second half still owed" needs semantics this reader does not have. Pinned by
`tests/test_cl413_partial_scope.py` `test_the_residual_is_refused_and_named_fail_closed`.

## 7. R-CL413-1, self-resolved, PROVISIONAL, IN FORCE AWAITING PRESENTATION

**Plain terms.** A RULINGS segment whose ruled sentence is whole is read as a ruling even when another sentence of it
says something is self-resolved, provisional or owed; the other sentence's ids are never read; a qualifier that names
nothing refuses; the reading binds only its own quote.
**Options.** (1) as built; (2) keep the whole-segment refusal (no change; future "... . None self-resolved." rulings
stay unread by the writer, the sitting and the adopt); (3) the naive sentence fix (IDSEG), which credits provisionals
as ruled. **Recommendation: (1).** Break test: section 6 and the gate. Its widening on the record is exactly the seven
labelled readings, all of rows already disposed.

**Agreement:** the three legs agree on the mechanism. The literature puts a qualifier's scope inside its sentence and
warns that some qualifiers reach back; the ledger shows both shapes (619, 820 and the anaphor plants); the simulation
shows that only the sentence reader with the guard and own-quote binding is admissible. **They disagree** on reach:
Vincze's discourse-level uncertainty is broader than an id-less sentence, and the guard catches only the one shape the
estate writes; that is the LIMIT.
