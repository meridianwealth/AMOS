# R-CL1591 — the falling-rule gate declares its plant and twin as R-24's dict

Session A13, 2026-12-24, F345 / CL-1591 (eng). Carrier of CL-835's leftover.

## 1. Route (R4)

**The claim, with its file and quote.** CL-835's settled Status cell: "the survey no longer crashes on
mc_f168_falling_rule (whose R24 A5 still owes as a dict)". `scripts/mc_f168_falling_rule.py` at 00174aed reads
`R24 = "pre-registered at 57fb886e; seeds 7, 11, 683 + fresh; 4000 runs per cell"` (a str). Answered at step 2,
the reader's own docstring (`tools/r24_conformance.py`): "THE DECLARATION a gate carries, as a module-level literal
... R24 = { "red": [...], "green": [...], "same_path": ..., "seeds": {"fixed": [...], "fresh": ...} }", and
`read_r24` returns `{"malformed": True, "not_a_dict": "str"}` for this gate. The defect claim survives.

## 2. Check what exists

The reader (`read_r24`, `conforms`, `r24_seeds.seeds_of`) and its ratchet exist and are unchanged here. The gate
already HAS a RED plant (F3 on flat noise; `verdict` returns `plant_red` and the run is VOID without it) and a
GREEN twin (R1d on the same noise, clause 1); only the declaration the census reads is missing. No duplicate.

## 3. Measure on our stores

Measured on this tree 2026-12-24 (`py -3.14 tools/r24_conformance.py`): other tracks 546/848 conforming before,
547/848 after; the one gate that moved is `mc_f168_falling_rule.py`. The gate is not executed by the build.

## 4. Differential

- **G1 (taken): the declaration is the wrong shape.** The code has plant and twin; the literal is a str.
- **G2: the gate has no honest plant or twin, and the string hid that.** Rejected by reading `verdict`: F3 must
  exceed FALSE_MAX on flat noise or the verdict reads VOID; R1d's clause 1 is the same noise, same scoring.
- **G3: the reader should accept a prose R24.** Rejected: CL-835 settled that a non-dict is malformed by design.

## 5. Gap (R3)

**Missing:** the dict R24 for this gate. **Today:** the census reads it "R24 is not a literal", so no ratchet sees
that its plant, twin or fixed seeds exist, and a later edit dropping F3 would pass unseen.

**What the mechanism does that the check does not require:** the test ties the declaration to the gate's own code
(the declared fixed seeds ARE `SEEDS`; the rules named as plant and twin are keys of `RULES`; the pre-registration
commit is carried), so the declaration cannot drift from what the gate runs without a test going red.

## 6. Classification

Engineering. A declaration only: no figure, threshold, seed, rule or verdict of the gate changes; no money, venue,
universe, compliance, amendment or append-only rewrite.

## 7. Pre-mortem

Assume it failed in a month: (a) someone edits `SEEDS` and not R24: the agreement test goes red, as intended.
(b) The artifact's `r24` field changes from a string to a dict; a reader of the old record parsing it as text
would differ: `grep -rn mc_f168 tests tools adaptive_apex` finds no reader of the artifact. (c) The census's
ratchet record still lists the gate as non-conforming until its next `--write`; the count can only fall, which
the two-way test permits.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | `tools/r24_conformance.py` census on this tree, 2026-12-24 | 546 -> 547 of 848; only this gate moved. |
| D | S2 (argues the other way) | CL-835's own build note: a non-dict R24 is named malformed, not read | the reader is not loosened to admit a prose R24; the gate is brought to the form. |
| A | S3 | Ioannidis, J. P. A. (2005), "Why most published research findings are false", PLoS Medicine 2(8): e124: pre-registered designs | NOT USED: not read in full here; nothing rests on it |

**Graded leg: none read in full**

A declaration brought to its reader's existing form; no external source bears on it.

## 9. Reconciliation

Code: the gate runs plant and twin; the literal is a string. Ledger/vault: CL-835 names the dict as owed by the
gate's owner (an unbuilt intent). Research: none. They agree once the literal is the dict.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1591_mc_f168_r24_dict.py

No figure, threshold or policy moves; the gate is not re-run (its verdict and its pre-registered record stand).

## 11. Break-test before adopting (addendum 411's seven items)

1. Reused holdout: none; nothing is fitted or re-judged.
2. Hindsight labels: none; the plant and twin are the ones pre-registered at 57fb886e, read off the code.
3. Small N per cell: not applicable; no measurement is made (4000 runs per cell stand as declared).
4. Uncounted trials: none; the gate is not re-run, so no look is added.
5. Cost differences: none; no cost figure is read or moved.
6. A settled ruling it re-opens: none; CL-835's "non-dict is malformed" stands, and the gate now meets it.
7. An existing module it duplicates: none; the census reader is reused unchanged.

## 12. Plants

On HEAD 00174aed (`research/cl1591/plants_on_head_00174aed.txt`): 3 collected, 2 failed (the dict conforms; the
declaration agrees with the code), 1 passed (the twin: `mc_metric_gate.py` conforms). Built: 3 passed; with
`tests/test_r24_landing_check.py` and `tests/test_r24_two_way.py`: 16 passed.

## 13. Agreement

**Agreement:** CL-835's leftover, the reader's docstring and the census agree on one missing literal, and the
build adds only that literal plus a test binding it to the code. Disagreement, stated: none found.
