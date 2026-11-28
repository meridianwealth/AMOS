# R-CL735: mc_f93's I8 reads one shape of a declared fix as a change (a section 46.3 gate repair, SELF-RESOLVED, PROVISIONAL)

*Session A7, worktree wt-A7, cluster F118-RELEASE-GATE-CLEARING, 2026-11-16. CL-735 was logged through the door by
this session (vault 501ba58, repo 3673ed71), after the CL-586 repair (084b0b47) removed the crash that hid it. Taken
under R-F118-1's four-clause test (ledger addendum 939, RATIFIED) as a self-resolved repair. It is PROVISIONAL and
goes to amos-assistant with its break test. The prediction below was committed before the code changed.*

## Prediction (committed before any change to the gate)

After the repair: I8 GREEN; I8's plant (valid time alone) RED; I1 to I7 and I9 to I11 unchanged (GREEN, plants RED);
the decision unchanged; and a planted one-character change to a gap's TEXT reads I8 RED.

## Route

The claim: `mc_f93` reads RED on I8 with no cost figure changed. File and quote: `scripts/mc_f93_fx_conversion.py`
`if _joined(a.stated_gaps) != _joined(b.stated_gaps): return False`, where `_joined` re-joins only runs of
one-character entries. R4 step 2, the pre-registration's own words (amendment 1): *"the leftover's shape is read as
the sentence it always was and ANY other gap change still reads RED"*; amendment 3: the re-join *"keeps a later fix
of that shape from reading as this build's"*. Step 6, the ledger: CL-399's build (e57bf3be) says the six sentences
*"join back to the old text byte for byte (sha256 pinned)"*.

## Differential

(a) A gap's content changed: refuted. Measured on this tree, `" ".join` of the built six sentences equals
`" ".join(_joined(...))` of the pre-fold 1,025 characters, exactly, on all three affected rows (ISUS on 2026-09-22,
2026-10-05 and 2026-10-09). Totals are equal on every row.
(b) The oracle normalises one shape of the declared fix and not the shape the fix took: supported.

## Gap

I8 had no reading of "the same sentences, split differently". The pre-registration asked for that reading in words
(amendment 1), and it was built for one shape only. Today a declared, content-preserving fix reads as a regression,
and a real gap change would read as the same standing RED.

## Classification

A change to how a pre-registered check is read: section 46.3. It is taken under R-F118-1's ratified test as a
self-resolved repair and is PROVISIONAL until Hussain sees it.
- Clause 1: GREEN on the same state at the commit before the first RED. The r928 records are GREEN at 4791ffc8.
- Clause 2: the first-RED commit (e57bf3be) changed no gap content, measured above.
- Clause 3: the oracle is unchanged. The pre-fold registry is still the expectation, and the comparison is still
  exact on the characters.
- Clause 4: the prediction above was committed first.

## Pre-mortem

Assume this failed in a month. Why?
1. A later edit changes a gap only by adding or removing whitespace at a sentence boundary. It would read as equal.
   That is accepted: whitespace at a boundary is not a gap's content. A change inside a sentence still reads RED.
2. A fix merges two old sentences into one. Then `" ".join` on both sides is still exact, so it is equal, which is
   right, and the totals check still runs.
3. The repair is mistaken for accommodating CL-399's build (R3). It is not: CL-399's build changed no figure, and
   the pre-registration declared this reading before CL-399 existed (2026-10-26 against 2026-11-13).

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz & Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5) | An oracle compares the property it judges; incidental representation differences produce false failures | The property is the gap text, not its tuple split |
| A (the other way) | Kerr (1998), "HARKing", Personality and Social Psychology Review 2(3) | Changing a criterion after a failure biases toward passing | Mitigated: the reading was pre-registered in words (amendment 1) before this RED existed, the comparison stays exact on the characters, and a text plant must still read RED |

## Reconciliation

The code (the one-shape re-join), the pre-registration (any split of the same sentence is the same sentence) and
CL-399's record (byte for byte) disagree only in the code. The cause is an unbuilt intent: the pre-registration's
words were built for the shape known on 2026-10-26.

## Measured

Measured on this tree (084b0b47, `scripts/mc_f93_fx_conversion.py --out`): RED, 10 of 11, I8 failing. 24 lookups
differ, all ISUS/ibkr gaps; the built gaps are 6 entries and the pre-fold 1,025; `" ".join` equality on all three
rows. Derived from data: the r928 record (GREEN, 4791ffc8).

## Simulation

`scripts/mc_f93_fx_conversion.py` is re-run after the change on seed 20261026, plus a fresh seed. Its eleven plants
are re-run inside the gate. The result is appended below, after the run.

**Agreement:** the pre-registration, the measurement and CL-399's record agree that no gap's content changed. They
disagree with the gate's code, which is the one thing this repair changes. Kerr argues against post-hoc criteria,
and the answer is that this reading was pre-registered first.

## Result (written after the runs, 2026-11-16)

Measured after the change: `scripts/mc_f93_fx_conversion.py --seed 20261026` and `--seed 20261116` both read
**GREEN: invariants 11 of 11 GREEN; plants RAN 11, RED 11**, with the decision adopting D_AUTO, as the record builds.
The decision on seed 20261026 is identical to the pre-change run. `tests/test_cl735_f93_i8_gap_shape.py`: a
one-character text plant reads as a change, and the sentence and character splits read as unchanged. Every
prediction held. The gate leaves `config/promotion_carried.json`.
