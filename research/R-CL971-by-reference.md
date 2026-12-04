# R-CL971 — a RULINGS segment that ratifies BY REFERENCE is read (F35, CL-971)

Session A2, worktree wt-A2, 2026-12-04. Base `bc581667`.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-971: *"`ruling_record.ruled_rows`
cannot read a RULINGS segment that ratifies rows BY REFERENCE"*. The code is `ruling_record.py`
`is_ruled_segment`: *"return bool(_RULED_BY.search(seg)) and ..."*, where `_RULED_BY` is `(ruled|ratified)
\s+by\s+Hussain`.

- Step 2, the docstring: the module's step (a) reads *"One of its `RULINGS:` segments ... reads 'ruled|ratified
  by Hussain'"*. The reference form is outside the stated design. Step 2 answered.
- Step 1, our data, measured on the live ledger at bc581667: exactly **two** RULINGS segments carry a
  ruled verb with "the same words|answer|reply" and fail `is_ruled_segment`:
  - 1095's *"CL-59, CL-76 and CL-97's built provisionals RATIFIED on the same words"*;
  - 1116's *"CL-560 RULED by the same words (no thinning)"*.
  Both sit right after a ruled segment carrying ONE quote.

## Differential

1. **The attribution test is per segment.** A reference to the previous segment's attribution is
   lost at the `;` split. Separated: `ruled_segments(1095)` returns one segment.
2. **The rows are already ruled elsewhere** (rejected for CL-97). `ruled_rows` gives CL-59 at 1316 and
   CL-76 at 1581, both re-ruled later, but CL-97 at none. CL-560 reads from 1116's dated note (NOTE1),
   so 1116's case was masked by a note.
3. **The sitting reads cells, not the ledger** (consequence, not cause). The rows stayed ruling-blocked
   because `record_ruling` refused to write the cells (the row's measurement).

## Gap (R3)

**Missing:** a reading of a segment that rules by reference to the ruled segment before it. **Today:**
such rows are refused by the writer, absent from `ruled_rows` and held in the sitting. CL-76 and CL-97
sat ruling-blocked from 2026-11-06 until CL-76 was re-ruled at 1581. CL-97 is still unread.

**What the mechanism does that the check does not require:** it refuses the reference in three cases:
- when the segment before carries no quote or two (which words are "the same" cannot be read);
- when the segment before is not itself ruled (a HELD line);
- when the reference verb is negated.

It writes the inherited quote INTO the segment, so `ledger_rules` and `ruled_rows` read it through their one path. The adopt authority does not read
it (see Break-test).

## Classification

Engineering. The row reads `Needs a ruling: no`. It moves no money, venue, universe, compliance or
amendment, rewrites nothing append-only, sends nothing external, and adds no number. It ADDS
retirements (CL-97 newly in `ruled_rows`), on Hussain's recorded ratification of 2026-11-06 (1095).
That is the fail-open direction, so the adoption rests on the measured two-segment scope below.

## Pre-mortem

Assume this failed within a month. The likely causes:
- A future line saying "on the same words" that refers to a segment OTHER than the one before it. Then
  the wrong words are inherited. Only the adjacent segment is read, and both ledger instances are
  adjacent.
- A reference across RULINGS lines or into a dated note. It is not read: fail-closed, and the row is
  refused as today.
- The CL-394 gate, which freezes `ruled_segments` on the ledger, turns RED. Checked: see Measured.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Halliday & Hasan, *Cohesion in English* (Longman, 1976), ch. 2-3 on reference and substitution | A phrase like "the same" is an anaphoric substitute whose meaning is retrieved from the IMMEDIATELY preceding text. The adjacent segment is its antecedent. |
| A | Lee, Peirsman, Chang, Chambers, Surdeanu, Jurafsky, *Deterministic coreference resolution based on entity-centric, precision-ranked rules*, Computational Linguistics 2013 | Precision-first sieves resolve the most constrained anaphora first and leave ambiguous mentions unresolved. **It argues the other way** on recall: many resolvable cases are left out. Here, two antecedent quotes means left unresolved. |
| B | The assistant's sitting form (1095, 1116), written by the practitioner of record, nothing sold | It shaped the pattern's vocabulary (words, answer, reply), and decides nothing. |

Decided on A: adjacent antecedent, precision-first, ambiguity refused.

## Reconciliation

- **Code** (what runs): the attribution must be in the segment.
- **Vault** (what was ruled): Hussain RATIFIED CL-59, CL-76 and CL-97's provisionals on 2026-11-06
  (1095), and the record says so.
- **Research**: "the same" resolves to its adjacent antecedent.

They disagree because of a **stale assumption**: that every ruled segment names Hussain itself. The
reconciled reading makes the reference explicit at the one reader.

## Measured on this tree

Derived from data: the live `MILESTONE_LEDGER.md`, with `research/measure_cl1066_pairing.py --old bc581667`
(the module at bc581667 vs the change, which also carries CL-945 and CL-968). 424 pairs, 11 readings
differ, all on the two segments:
- 1095 CL-59, CL-76 and CL-97 whole, part and newest now read *"accepting all the provisionals as
  built."*;
- 1116 CL-560 now binds on the RULINGS line, where it bound NOTE1. The quote is the same.

`ruled_rows` reads 250 old and 251 new. CL-97 is added at 1095, CL-560's source moves, and nothing is
removed.

**Simulation leg (planted run):** `tests/test_cl971_by_reference_ratification.py` holds 3 plants (RED on
bc581667) and 4 twins (GREEN on both), with 1095's and 1116's lines verbatim under fixture numbers. No
figure, threshold or policy moves, so no Monte Carlo is owed.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N, uncounted trials:** nothing is fitted. The pattern is
  the record's own words. There are N=2 instances on the record: that is the scope, and it is stated.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-394's negation and none-lead tests run on the reference
  segment too (`verb_negated`, and the segment before must pass `is_ruled_segment`). CL-1066's pairing
  reads the inherited quote as the segment's own.
- **An existing module it duplicates:** none. `reference_segments` sits beside `ruled_segments` and uses
  the same splitter (`split_top`, `rulings_body`).
- **Not breakable here:** a reference whose antecedent is a note, or another line. It is refused.
- **Broke, then fixed:** the first build read the reference INSIDE `ruled_segments`. CL-394's pinned
  invariant, `tests/test_ruled_negation.py::test_the_fix_only_removes_acceptances_on_the_whole_ledger`,
  then went RED on 1095 (CL-59, CL-76 and CL-97 newly accepted). The invariant says the NEGATION reader
  only removes acceptances, and that is still true. CL-971 is a different mechanism that adds them.
  - By R4 clause (a), the contradiction is the finding. By R3, the check is not changed.
  - The reference reading now lives in its own `reference_segments`. `ledger_rules` and `ruled_rows`
    read it beside `ruled_segments`, whose contract stays "segments that themselves say ruled by
    Hussain".
  - The limit: `adaptive_apex/governance/adopt_authority.py` reads `ruled_segments` only, so a
    by-reference ratification authorises no adopt. That is fail-closed, and right for an authority that
    must name his words. Recorded, not changed.
  - Re-measured: the same 11 readings against bc581667.

## Agreement

**Agreement:** code, vault and research agree on the adjacent-antecedent reading. They DISAGREE on scope:
the research would resolve more anaphora shapes than "the same words/answer/reply". The two instances
on the record do not justify a wider pattern, so it is kept narrow and fail-closed.
