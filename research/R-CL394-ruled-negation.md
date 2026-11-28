# R-CL394: a ruled-by verb that its own clause negates (F35, CL-394)

Session adaptive-apex-oneclick-prod-8a, 2026-10-26. F35-SITTING-RULING-ROUTE, re-handed from prod-07 by
amos-assistant (F35#5) on the operator's instruction. **Not a HALT class**: the fix only ever REMOVES an acceptance
(section 6, N6). It cannot retire a row, move a number in a decision path, or re-open a ruling. No provisional is
self-resolved. One design choice is stated as chosen a priori: the six-word window (NegEx's own).

## 1. Route (R4)

The claim, with its file and quote. In `adaptive_apex/governance/ruling_record.py`, `ruled_segments` kept a segment when
`_RULED_BY.search(seg) and not _NONE_LEAD.match(seg)`, with `_NONE_LEAD = re.compile(r"^\s*none\b", re.I)`. A negation
that does not START the segment passes.

- **Step 1, our own data, answered.** On the committed ledger at 4ea05819, 140 RULINGS segments are accepted. Hand
  labels of every ruled-by verb with a trigger before it in its sentence (13 of 345 verb hits):
  - 644 and 793 are accepted and NEGATED ("None ruled by Hussain" after a sentence end).
  - 799's struck half is accepted and WITHDRAWN. Its `~~...~~` spans a `;`, and `split_top` cuts it.
  - 624, 633, 642, 665 and 781 are AFFIRMED. In each, the negation belongs to the ruled CONTENT ("the census is NOT
    widened — ruled by Hussain").
  - 832 and 847 are negated and already excluded by the leading-none rule. 843 and 888 are affirmed back-references,
    which the same rule refuses.
- **Step 2, the docstring.** "One of its `RULINGS:` segments ... reads 'ruled|ratified by Hussain'". It has no clause
  for negation.
- **Step 4, the consumers.** `names_row`, `ruled_rows` (the sitting, the board's "LEDGER SAYS RULED"), `ledger_rules`
  (the writer), `anchors` (the unanchored list) and `adopt_authority` (which carries its own `_NEG` guard since F109).
- **Clause (a).** Two owners disagree. `adopt_authority._NEG` refuses 644. `ruling_record` accepts it. The
  disagreement is the finding, and so is the second guard: it is a duplicate reader of the same question.

## 2. Gap (R3)

**Missing:** a reading of whether the verb HAPPENED, scoped to its own clause.
**Today:** a segment that says nothing was ruled, or that a ruling was withdrawn, reads as a ruling.

What the mechanism does that the check does not require:
1. It reads hypotheticals ("to be ratified", "until ratified"). ConText's third feature reads them too.
2. It reads strikes. The repo's own retraction convention is a negation.
3. It applies to note heads ("CL-n NOT RULED"), the other route into `ruled_rows`.

Not built, by measurement (section 4): the same rule in the sitting's prose audit (`_PROSE_GIVEN`).

## 3. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Chapman et al. 2001, *J Biomed Inform* 34:301-310 (NegEx; replicated and re-implemented widely, e.g. in MetaMap) | Pre-negation triggers, pseudo-negation phrases, a scope of about five to six words. 94.5% specificity and 77.8% sensitivity on 1,235 findings | the trigger list, the pseudo-triggers, the window |
| A | Harkema et al. 2009, *J Biomed Inform* 42(5):839-851 (ConText) | Scope runs to the end of the sentence or to a termination term ("but"). Pseudo-triggers take precedence. Hypothetical is its own feature | the clause boundary, the hypothetical triggers |
| A | van Es et al. 2022, arXiv 2209.00470 (Dutch clinical corpus, ContextD against biLSTM and RoBERTa) | **Argues the other way.** ML models beat the rule-based method on F1. 41% of the rule-based false positives are SCOPE errors, 36% are NEGATION OF A DIFFERENT TERM, 15% are speculation | the classes the simulation must contain. Why a fixed window fails |
| A | Mehrabi et al. 2015 (DEEPEN, dependency relations on top of NegEx) | A dependency parse cuts NegEx's false positives, at a marginal cost in F1 | why a clause, not a raw window |
| C | none leaned on | | |

**Reconciliation, not ranking.** The ML result (van Es) is real for clinical corpora. It does not transfer here, for
four reasons:
- this reader must be DETERMINISTIC and auditable (CLAUDE.md, Determinism), and a model is neither;
- there is no labelled training set: 13 candidate sentences in 345;
- the error that matters is one-directional (a false "ruled" retires a row; a false refusal leaves it visibly
  blocked);
- the estate's text is formulaic.

The literature's ERROR TAXONOMY transfers whole, and the simulation is built on it.

## 4. Measured on our own record

- **Ledger-wide:** NEW negates 7 of 348 ruled-by verbs on any line: 533 (struck duplicate of the unstruck note above
  it), 644, 793, 799 (struck), 832, 847, and 888 (a QUOTATION of "None ruled by Hussain"). All 7 match the hand labels.
  No affirmed verb is negated.
- **Monotone:** no addendum gains an accepted id. 644 loses R-F42-3, never ruled. 793 loses R-F86-1 to R-F86-8, which
  are self-resolved PROVISIONALS ("IN FORCE AWAITING PRESENTATION"), never ruled.
- **The sitting:** `ruled_rows` retires the same 64 rows. No CL row ever sat in a negated segment (the row's "not
  measured" clause, now measured). `anchors` loses ADD-644 and ADD-793, both false ruled records.
- **Note heads:** 0 of 44 structured note rulings carry a negated head. The guard closes the route and changes no
  reading.
- **The prose audit, NOT built.** The rule marks 6 prose sentences negated, and 3 of them are misreads:
  - "moves from IN FORCE, AWAITING PRESENTATION to RATIFIED" (798, 802);
  - "no implementation, K09 RULED-NOT-BUILT" (808).

  None of the 6 would change the audit's output. Narrative prose is another genre, so the rule stays where it was
  measured.

## 5. Simulated: pre-registered, with a held-out set (`scripts/mc_cl394_ruled_negation.py`)

The pre-registration was written before the first run. Five readers were compared: OLD, F109's `_NEG`, a NegEx
six-word window, CLAUSE (built as NEW), and UNION (NEW or F109).

There are 11 planted classes:
- six positive: plain; content negation behind a dash; content negation behind a comma; after a negated sentence;
  pseudo-trigger; code span;
- five negative: subject negation; negated auxiliary; "None of" a list; hypothetical; struck.

There were two template sets. T was used while writing CLAUSE. H was written at the same time and read only at the
final run. Each set ran 300 worlds per class per seed, on seeds 20261026 and 394.

**Adoption rule, fixed beforehand:**
1. A reader is admissible only with zero false-RULED on every negative class of T and H, and a subset of OLD on the
   ledger.
2. Among admissible readers, the fewest held-out false refusals wins.

| Reader | false RULED, T | false RULED, H | false refused, H | admissible |
|---|---|---|---|---|
| OLD | 2,400 | 2,400 | 0 | no |
| F109 `_NEG` | 1,200 | 1,507 | 923 | no |
| NegEx 6-word | 916 | 785 | 2,400 | no |
| **CLAUSE (NEW)** | **0** | **0** | **600** | **yes, adopted** |
| UNION | 0 | 0 | 1,523 | yes |

- **GREEN, 7 of 7 invariants**, on the fixed seeds and on a fresh 715.
- **The plant on the gate:** `--plant-old` (NEW := OLD) reads RED, 3 of 7 (N1, N2, N5, N7 fail).

## 6. Break test

| Hazard | Finding |
|---|---|
| Reused holdout | H was not read while CLAUSE was written. Its one failure was NOT tuned away: that would spend H. |
| Hindsight labels | The 13 ledger labels were written from the sentences before the gate's N5 was coded. The labeller is the rule's author, which is a LIMIT, not blind. |
| Small N per cell | The ledger has 3 live negatives, so the planted classes carry the rates. Labels are deterministic by construction, and seeds vary only ids, filler and order. |
| Uncounted trials | One prototype run on T, one on H, then the gate. The gate's first form crashed under `--plant-old` (OLD has no `_STRUCK`) and was fixed before its first record. |
| Cost differences | none: governance text, no money path |
| A settled ruling it re-opens | none. The leading-none exclusion (843, 888) is kept, though it refuses two affirmed back-references: loosening it would re-date CL-45/51/326 and CL-367 to the wrong addendum. CL-382's quote rule and CL-313's note shape are untouched. |
| An existing module it duplicates | `adopt_authority._NEG` is a second negation reader. Measured on H it misses "Nothing / Neither ruled", every hypothetical and every strike. It is not rewired here (another fold's gate pins it), and it is logged as a LEFTOVER. |

**The residual, chosen fail-closed.** A content negation within six words of the verb, joined to it only by a comma
("the loop does not restart onto uncommitted code, as ruled by Hussain"), is refused: 600 of 600 in H's comma class.
There are none on the record. A refusal leaves a row visibly blocked, and the writer says why. Pinned by
`tests/test_ruled_negation.py` `test_the_comma_residual_is_refused_and_named`.

**Agreement:** the three legs agree on the mechanism.
- The literature says scope, not trigger presence, decides negation.
- Our ledger shows the shape at 644, 793 and 799.
- The simulation shows that only the clause-scoped reader is admissible, and that a fixed window refuses real rulings.

**They disagree** on the remedy's reach. The literature's ML result beats any rule. The prose measurement shows the
rule misreads narrative. Both are recorded, and neither is built.

*Dated correction, 2026-10-26, same day (prod-8a):* the gate's N5 first read the LIVE ledger and went RED (6 of 7) at
HEAD the moment addendum 919 quoted "None ruled by Hussain" twice. The reader was right (a quotation of a negation, the
same class as 888), and the gate's oracle was wrong: the hand labels were written on the ledger AT 4ea05819 (345 verb
hits), and a closed list cannot pin a growing record. N5 now reads that commit's ledger. Verbs the live ledger gains are
reported under `since_pre_fold` and never asserted. The criterion is unchanged. Re-run: GREEN 7 of 7 on seeds
20261026, 394 and 4242; `--plant-old` RED 3 of 7. The "348" in section 4 was the live count on the day; the labelled
record holds 345.
