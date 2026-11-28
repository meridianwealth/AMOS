# R-CL382 — which quote is a row's ruling (F35, CL-382)

Session adaptive-apex-oneclick-prod-07, 2026-10-23. **Ruled: option (2), the narrow fix, built by prod-07, ledger
addendum 870, *"prod 07's"*.** It is the precondition of F104 (CL-368): the writer records CL-368 from addendum 864
by its own route once this lands. No register cell is hand-written.

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/ruling_record.py`, `ledger_rules`:
`q = verbatim_quote(block)`, where `verbatim_quote` is `m = _QUOTE.search(block)`. Every RULINGS-line hit took the
FIRST `*"…"*` of the whole addendum block.

- **Step 1, our data, answered.** MEASURED by a dry run of the writer and by `plan()` on a clone of the vault at
  c2198c1:
  - 863 would write `RULED (ledger addendum 863): "leave it"` (the credentials answer) into CL-368;
  - 864 would write the italicised question;
  - in both cases the sitting would release the row. It does not refuse.
- **Step 2, the docstring.** The module's own docstring says the RULINGS segment rules the row. Its quote did not
  follow the segment. The dated-note path already binds per segment (`note_rulings`, CL-313); it is never reached
  when the RULINGS line names the row first.
- **Clause (a).** The RULINGS segment and the quote binding disagree about which ruling a row carries. The
  disagreement IS the finding.

## 2. Differential

- **(a) The binding is positional (block-first), not per segment.** This is the row's reading.
- **(b) The second behaviour first reported**, `--still-open` refusing on a YES-led cell.

MEASURED to separate them:
- (b) is NOT a defect. The sitting's classifier reads "still OWED: x" and "part still open: x" as OWED and accepts
  them. "the build is ruled" reads RULED, because it is. The refusal came from my phrasing. CL-368's ruling is
  whole, so it needs no `--still-open`.
- (a) stands alone, and CL-382's evidence cell is corrected by a dated note.

## 3. Gap (R3)

**Missing:** a quote bound to the row's own ruling.
**Today:** the writer stamps whichever answer comes first in the addendum, silently. The sitting retires the row.

**What the mechanism does that the check does not require:**
1. The sitting's one pass (`ruled_rows`) binds the same way, so the queue and the cell can never read two
   answers for one row.
2. A quote that cannot be read is REFUSED and named (`quote_refused`), never guessed.

## 4. Classification

None of the step-6 classes, by ruling (870). The sitting's retirement set is pinned unchanged (§6, Q4). The
refusal was built as ruled, not wider: a wider rule would move Hussain's queue (§5).

## 5. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Python `re` documentation (`re.search`, the language's normative reference; reproduced here) | `search` returns the FIRST location where the pattern matches | why a block-wide `search` binds by position |
| B | the estate's own CL-313 fold (`note_rulings`, addendum of 2026-10-19; practitioner, this codebase) | a dated note's quote is read from its own segment | the per-segment binding already ruled for notes, extended to RULINGS segments |
| B | Hunt & Thomas, *The Pragmatic Programmer* ("crash early"; practitioner book, the publisher sells it) | a program that cannot tell what is right should stop, not carry on with a guess | refuse, never guess |
| C | none leaned on | | |

**Argues the other way:** the CL-313 fold's own choice to keep a block-level quote as the fallback for a
quote-less segment. It holds when the block carries one answer. Measured below, it binds non-answers in old,
multi-quote addenda. Kept as ruled, logged as the residual.

## 6. Measured, and simulated — `scripts/mc_cl382_ruling_quote.py`

GREEN, 4 of 4, on fixed seeds 20261023 and 382 and a fresh 4242. OLD is the module at 93c9d82.

- **Q1, plants.** OLD binds the wrong quote on all three real addenda: 863 "leave it", 864 the question, and 851
  CL-322 "yes" (R-SP-3's). NEW binds "yes", "yes" and "A' abd s1 approved".
- **Q2, synthetic: 2,000 worlds per seed.** One to four rulings per line, decoy questions and answers in the prose.
  - NEW binds 100% of own-quote segments (3,013, 3,027 and 3,132); OLD got 2,572, 2,612 and 2,710 of those wrong.
  - Every quote-less segment among two or more distinct segment quotes is refused (670, 675, 713).
  - Every other quote-less segment binds what OLD bound.
- **Q3, history.** 52 whole-row pairs on the ledger. 46 are unchanged; the 6 that change (810, 813, 834, 851,
  863, 864) each bind their segment's own quote, verified against each RULINGS line.
- **Q4, sitting.** `ruled_rows` retires the same 56 rows under OLD and NEW. Only the quotes of CL-301, CL-322
  and CL-328 change.
- **The plant on the gate itself.** With the fix reverted the gate reads RED, 2 of 4 (Q1, Q2).

**The residual, MEASURED.**
- A quote-less segment still falls back to the block's first quote when the SECOND quote is in the prose only.
- 20 of 25 past quote-less pairs sit in such addenda. In 5 of them (621 CL-01, 624 CL-65, 633 CL-131, 642 and
  643 CL-140) the fallback binds text that is not an answer, such as a question or "partly researched".
- A wider refusal ("two or more distinct quotes anywhere in the block") would refuse 20 of 25. Because the
  sitting skips a refused segment, it would re-queue those rows. That is beyond 870, so it is logged as a fault
  for a ruling (CL-384), not built.

## 7. Break test

| Hazard | Finding |
|---|---|
| Reused holdout | Nothing is fitted. The history arm was read after the rule was fixed by the ruling. |
| Hindsight labels | The six changed pairs are each judged against their own RULINGS segment text, quoted. |
| Small N | Three real plants; the synthetic worlds carry the rate. |
| Uncounted trials | The gate's first run failed on a mistyped commit id. One fixture expected the wider refusal and was corrected to the ruled semantics, measured before changing it. |
| A settled ruling it re-opens | None. CL-313's note path is untouched; the fallback is kept as ruled. |
| An existing module it duplicates | No. One function, `segment_quote`, is used by both readers. |

**Agreement:** the three legs agree. The `re` documentation says `search` returns the first match. The real
ledger shows that first match is another ruling's answer in 6 of 52 whole-row pairs. The simulation shows
per-segment binding is right on every own-quote segment and refuses every ambiguous one. **They disagree** on
the fallback: kept as ruled, it still binds a non-answer in 5 old addenda, logged as CL-384 for Hussain.
