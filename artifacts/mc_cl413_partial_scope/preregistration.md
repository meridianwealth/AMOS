# CL-413 pre-registration: the scope of a PARTIAL word in a ruled RULINGS segment

*2026-10-28, session adaptive-apex-oneclick-prod-e0, handed F35-SITTING-RULING-ROUTE (CL-413 its one open row).
Written BEFORE the reader and before the gate. Pre-fold commit: `cf60a200c8bea3f94b0074a1d4301b4177f47e5a`.
Its sha1 is in `prereg_sha1.txt` beside it; an amendment is appended below, dated, never edited in.*

## 1. The defect, with its file and quote

`adaptive_apex/governance/ruling_record.py`: `is_partial(seg)` is `bool(_PARTIAL.search(seg))` over the WHOLE
segment `split_top` returns, which splits on `;` only. A partial word in ANOTHER sentence of the segment ("None
self-resolved.", "R-ECON-2 still owed") refuses a ruling that is whole. Consumers: `ledger_rules` (the cell
writer), `ruled_rows` (the sitting's report-only contradiction list), `adopt_authority.addendum_rulings` (the adopt
authority, which REQUIRES a quote).

## 2. Hand labels, written from the sentences before any reader code (the committed ledger at the pre-fold commit)

Station 1 reproduced the row: **156 ruled segments, 10 refused by `is_partial`.** Labels (what the segment rules
WHOLE; the quote that is Hussain's words for it):

| Add. | rules whole | NOT ruled whole (must never be read) | own quote of the ruled sentence |
|---|---|---|---|
| 619 a | R-ECON-1 | R-ECON-2, CL-115 (its second half still owed) | plain "adopt that line" |
| 619 b | R-ECON-2 | — | plain "adopt your recommendation" |
| 620 | CL-26 | — | plain "adopt it" |
| 622 | CL-02, R-CL-15 (amended) | **CL-15** (read today from inside `R-CL-15`; 622 rules no fault row CL-15) | plain "remove it as a check but make sure it gets bought up when we set the real limit" |
| 623 | CL-03 | — | plain "adopt it." |
| 722 | (no id) | — | none in the sentence; the partial word is the ruled CONTENT ("every self-resolved provisional ... ratified") — RESIDUAL |
| 776 | R-F21-1 (a citation of 775) | R-F21-2..6 (self-resolved, PROVISIONAL) | **none** ("verbatim there"): the block's first quote is "Take cluster F21-GOVERNANCE-TOOLING." — not the ruling |
| 800 | R-F14-2 (a citation of 798) | — | none starred; the partial words share its sentence — RESIDUAL |
| 820 | CL-335 (a citation of 819) | R-F91-8 (PROVISIONAL), CL-342 (Needs a ruling YES) | starred "adopt e." |
| 850 | R-SP-2 | — | starred; "(... replay owed)" in the same sentence qualifies the WORK — RESIDUAL |

Found by reading, not by the row: un-refusing these segments with today's `segment_quote` binds the block's FIRST
starred quote to 619, 620, 622, 623 and 776 ("in non technical line", "Hussain rules whether it becomes a door",
"Recommendation to Hussain: (a)", ...). That fallback is CL-384's (F111, Needs a ruling YES, unruled) and this fold
must neither decide it nor widen its reach.

## 3. The readers (arms)

- **OLD** — today: segment-level `_PARTIAL`, ids from the whole segment, `segment_quote`.
- **IDSEG** — sentence-scoped partial, ids from the WHOLE segment (the obvious one-line fix).
- **CLAUSE** — ConText's clause boundaries: partial checked per clause, ids from partial-free clauses.
- **SENT** — sentence units; ids only from ruled, partial-free sentences, minus any id a partial sentence names; the
  quote is the ruled sentences' OWN (starred, else plain); no own quote, not admitted.
- **SENT_A (proposed)** — SENT plus the anaphor guard (Vincze 2013's leg): an id-less sentence carrying a partial word
  that is not the closing formula ("None self-resolved.") qualifies the ruling before it, and refuses the segment.

A segment WITHOUT a partial word reads exactly as OLD under every arm (the unchanged path).
The `CL-` id is never read inside a ruling id (`R-CL-15`), under every non-OLD arm.

## 4. Classes (two template sets, T for writing the reader, H written now and read only at the final run)

Positive (expected ids, expected quote): P_NONE_SR, P_OTHER_OWED, P_OTHER_PROV, P_PLAIN, P_CITE_NEEDS, P_ABBREV
(a sentence-internal "e.g.", "§51.", "v1.7", "0.25", a quoted "adopt it.").
Negative (expected: nothing admitted): N_SAME_PAREN, N_SAME_COLON, N_ANAPHOR, N_ANAPHOR_PROV, N_BACKREF, N_NOQUOTE
(a citation without its own quote, whose block's first quote is another), N_RCL (an `R-CL-n` amended, row CL-n
never ruled), N_ABBREV_SPLIT (a partial qualifier after "e.g." that a naive splitter cuts away).
Residual, fail-closed, counted apart: R_TRAILING_PAREN (850's shape), R_CONTENT (722's shape).
300 worlds a class a seed, seeds 20261028 and 413; seeds vary ids, fillers and order only.

## 5. Adoption rule, fixed now

1. **Admissible** only with: zero false ids (an id admitted that the class's expected set lacks) on every class of
   T and H; zero admitted readings without the ruled sentence's own quote; on the ledger, exactly the hand labels of
   §2 newly admitted and nothing else; MONOTONE — every (addendum, id) OLD admits is admitted with the same quote.
2. Among admissible arms, the fewest held-out false refusals on positive classes.
3. **Materiality:** an arm displaces OLD only if it regains at least one whole positive class on H (300 worlds);
   ties go to the arm admitting less. The templates are deterministic, so a count is exact and carries no sampling
   noise to test against.

## 6. Gate invariants (`scripts/mc_cl413_partial_scope.py`)

- S1 LABELS: on the pre-fold ledger NEW newly admits exactly: 619 R-ECON-1 and R-ECON-2, 620 CL-26, 622 CL-02 and
  R-CL-15, 623 CL-03, 820 CL-335; and none of CL-15, CL-115, CL-342, R-F21-2..6, R-F91-8; 722, 776, 800, 850 stay
  refused.
- S2 MONOTONE: every reading OLD admits, NEW admits identically (ids, quote).
- S3 QUOTES: every newly admitted reading's quote is the §2 label.
- S4 SYNTH: no false id on any class of T or H; positives refused only in the residual classes.
- S5 ADOPTION: no other arm satisfies rule 1 with fewer held-out false refusals.
- S6 SITTING: `ruled_rows` gains exactly CL-26, CL-02, CL-03 and moves CL-335 from 819 to 820; the sitting's
  `queue` and `ledger_contradictions` are unchanged on the live vault (the regained rows are closed).
- S7 ADOPT: `ruled_index` gains exactly R-ECON-1, R-ECON-2, R-CL-15 by id and addenda 619, 620, 622, 623, 820 by
  number; no id loses its quote (no shadowing: R-F21-1 stays 775's).
- Plants, each MUST read RED: `--plant-old`, `--plant-idseg`, `--plant-no-anaphor`, `--plant-fallback-quote`,
  `--plant-rcl` (the `CL-` id read inside `R-CL-n`). The twin (NEW) GREEN.

## Amendment 1 — 2026-10-28, same day, after the first run (30 worlds), BEFORE any change to the reader

What the first run showed (RED 5 of 8):

- **BUILD defect (S4), found on T:** N_BACKREF ("R-X-1 RULED ... Part b of R-X-1 is still owed.") — masking removes
  the qualified id, and the segment is still ADMITTED with no id, which the adopt authority reads as a whole
  `ADD-N` ruling. Fix to be made: a scoped reading whose ruled sentences named ids, every one of them named again by
  a partial sentence, is not admitted.
- **GATE defect (S7), mine:** R-ECON-2 already resolves in the pre-fold index, to 716 ("recommendation accepted"),
  a later ruling, and the index keeps the NEWEST; 619 cannot and should not displace it. S7 is restated as the same
  claim derived from the record instead of predicted: by id, the index gains exactly the labelled R ids it did not
  already hold (R-CL-15, R-ECON-1), and no id the pre-fold index holds changes.
- **H is SEEN.** The gate printed H's tallies at the first run, so H can no longer hold out the amendment. H stays in
  the gate and counts in S4. A fresh held-out set **H2** is written below, now, before the fix, and is read only at
  the final run; S5's adoption rule reads H2 in place of H.

H2 classes (same class names and expectations as section 4):
- P_NONE_SR `{r1} RATIFIED by Hussain in session, *"{q}"*. Nothing self-resolved.`
- P_OTHER_OWED `{c1} RULED by Hussain, *"{q}"*. {c2} remains owed (its option b).`
- P_OTHER_PROV `{r1} RULED by Hussain (*"{q}"*). {r2}, self-resolved, stays PROVISIONAL.`
- P_PLAIN `one ruled by Hussain in session — {c1}, as recommended ("{q}"). None provisional.`
- P_CITE_NEEDS `{c1} RULED by Hussain in addendum {n}, *"{q}"*, built here. {c2} still open (raised to amos-assistant).`
- P_ABBREV `{c1} RULED by Hussain, *"{q}"* (approx. 3 a.m. run, n = 4.5). None self-resolved.`
- P_RCL `{c1} RATIFIED by Hussain, *"{q}"*, under R-CL-{k}. None owed.`
- N_SAME_PAREN `{r1} RULED by Hussain, *"{q}"* (leg 1 only)`
- N_SAME_COLON `{c1} RULED by Hussain, *"{q}"*: provisional until his confirm`
- N_ANAPHOR `{c1} RULED by Hussain, *"{q}"*. Its second leg is still owed.`
- N_ANAPHOR_PROV `{r1} RATIFIED by Hussain, *"{q}"*. That stays provisional.`
- N_BACKREF `{c1} RATIFIED by Hussain, *"{q}"*. Option b of {c1} remains open.`
- N_NOQUOTE `{r1} RULED by Hussain (addendum {n}). {r2} still owed.`
- N_ABBREV_SPLIT `{c1} RULED by Hussain, *"{q}"*, cf. The rest is owed.`
- R_TRAILING_PAREN `{r1} RULED by Hussain, *"{q}"* (the measurement still owed)`
- R_CONTENT `{c1} RULED by Hussain, *"{q}"*: every provisional ratified`
