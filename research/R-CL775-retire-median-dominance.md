# R-CL775 — retire `PBOResult.stochastic_dominance` with a before-and-after

Session A2, worktree wt-A2, 2026-11-18. Cluster F01-JUDGE-VALIDATION-SET; row
CL-775 (carries register L32 (b), `CR-HOLDOUT-DISCIPLINE`); no ruling needed
(the row's ruling cell reads "no"). CL-774, the other open F01 row, was split
into F217-TIMING-LEAK-AND-ROLLING-HOLDOUT under the standing split rule
(ledger note 2e335c1a; commit 09227420), which freed this build.

## Route (R4)

**The claim:** `adaptive_apex/research/pbo.py` reports a field named for the
paper's fourth CSCV statistic that is not that statistic.
**File and quote:** `pbo.py` (at 09227420) `compute`:
`stochastic_dominance=_median(winner_oos) > _median(median_oos),` beside
`performance_degradation=_median(winner_oos) - _median(median_oos),`.

1. Our own cached data: done at step 5 (the store), below.
2. **The failing thing's own docstring ANSWERED, and it confirms the defect
   rather than explaining it away.** `PBOResult`'s own note: *"The shipped
   field compares two MEDIANS, so it is algebraically the sign of
   `performance_degradation`: measured identical in 200 of 200 random trial
   sets"* and *"The shipped field is LEFT EXACTLY AS IT IS ... and R3 forbids
   moving a check to suit a build"*. The 2026-10-09 reopening (addendum 665)
   names the retirement as owed: register L32 *"(b) retire
   `PBOResult.stochastic_dominance` with a before-and-after
   (`adaptive_apex/research/pbo.py:248`; CL-193)"*.
3. Provenance and scope: CL-141's correction (the paper's SD1/SD2 over the
   distributions) shipped 2026-10-08 beside the field; the retirement was left
   for "its own act" (pbo.py, the `dominance_fraction` note).
4. Consumers: `selection_overfit.pbo_block` (writes it into the judge's shadow
   block), `PBOResult.summary` (the "dominates" word), the two tests
   `test_backtest_measures.py` :203 and :241, the pin
   `test_f01_selection_overfit.py::test_stochastic_dominance_is_the_sign_of_degradation_and_this_is_pinned`,
   and two research scripts (`scripts/mc_f01_selection_overfit.py` builds a
   `PBOResult`; `scripts/measure_f01_validators.py` M1 and M4 read it).
   `adaptive_apex/health/benchmark.py:463` is a FAULT_CLASS comment, not a
   reader. No decision path reads it: the block's `gates` is False (R-CL-23).
5. The store: see Measurement.
6. The ledger: addendum 665 (reopen), addendum 672 (residue verification:
   *"Retiring the old field is n[ot done]"*), CL-193 folded onto the reopened
   row, CL-775 given by F202 / CL-771 (A1, 2026-11-17).

Answered at step 2: a confirmed defect, with its owed act named in the record.

## Check what exists

`tools/capability_inventory.py --check` was run on 2026-11-18 for
`retired_field`, `reserved` and `stochastic_dominance`. It matched only on the
docstrings of unrelated research modules (R-CL-23's ruled figures, the CL-57..59
station-1 re-measurement, and F01 station 5/6), with no retired-field registry
among them. `RETIRED_FIELDS` /
`retired_reading`: grep of `adaptive_apex/`, `scripts/`, `tools/` for
`RETIRED_FIELDS`, `retired_reading`, `reserved` field names found
`fold_clusters.RETIRED_REGISTERS` (registers, a different object) and nothing
for retired result fields. Nothing duplicated.

## Differential

- **G1 — a mislabelled field (the claim).** The field restates the
  degradation's sign under the name of a different statistic. Evidence for:
  algebra (strict `>` on the same two medians) and 1,138 of 1,138 stored
  blocks. Evidence that would separate it from G2: a stored block whose value
  differs from the sign; none exists.
- **G2 — a legitimate summary statistic merely named loosely.** If the median
  comparison carried information the degradation does not, renaming would be
  the fix, not retirement. Rejected: the value is a function of
  `performance_degradation` alone, stored beside it in every block.
- **G3 — the readers depend on it.** If a decision path or a stored-row
  reader needed the key, retiring it would break them. Rejected by step 4: no
  decision path, no store reader; old rows keep the key and now have a
  defined reading.

## Gap (R3)

**Missing:** a reported CSCV output set in which every statistic is the one
its name says, plus a way to read a retired field in rows already written.
**What the system does today without it:** every judged shadow block reports
`stochastic_dominance` — the degradation's sign under the paper's dominance
name — and `summary()` prints "dominates"/"DOES NOT dominate" from it, beside
the paper's real SD1/SD2, so a reader sees two "dominance" readings that
disagree on about half the worlds (124 of 240, I9) and cannot tell which is
the paper's.

**What the mechanism does that the check does not require:** `RETIRED_FIELDS`
reserves the name so a later field cannot reuse it for a different quantity
while 1,138 old blocks still carry it, and `retired_reading` reads an old
block's value against its recomputation and reports a disagreement rather than
trusting it. The plant only requires the field to be gone.

## Classification

Not in the delegation interval: no money, order, universe or compliance act;
no §51 / §46.3 amendment; no append-only rewrite (stored rows are untouched);
no external send; no new number in a decision path (the block gates nothing,
R-CL-23). Engineering's, no ruling (the row's ruling cell: "no").

## Pre-mortem

Assume it failed in a month: (1) a reader somewhere read `["stochastic_dominance"]`
from a NEW block and got KeyError — guarded by the consumer census above and the
focused run, and new blocks are shadow-only; (2) a later session re-adds a
field with that name meaning true dominance and old rows read as the new
quantity — guarded by `test_the_retired_name_is_reserved_and_never_reported`;
(3) a research script constructing `PBOResult` with the keyword breaks at run
time — the two scripts are updated and the F01 gate was re-run (7/7, artifact
byte-identical).

## Research (graded)

| Source | Grade | What it says here |
|---|---|---|
| Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*, §3.3-3.4 (quoted in full text in `pbo.py`'s `PBOResult` notes, read 2026-10-08) | A | Stochastic dominance is over DISTRIBUTIONS: *"whether the distribution of Rn* across all c∈CS stochastically dominates over the distribution of all R"*. The median comparison is not it. |
| Linton, Maasoumi & Whang, *Consistent Testing for Stochastic Dominance under General Sampling Schemes* (quoted in `pbo.py`) | A | The OPPOSING reading for SD1/SD2 as inference: naive critical values need i.i.d. data, so the kept fields are descriptive. It argues against over-reading the replacement, not for keeping the median field. |
| Protocol Buffers language guide (proto3), "Deleting fields", protobuf.dev, fetched 2026-11-18 | B (Google documenting its own serialisation format; it sells adoption of that format) | *"Deleting fields can cause serious problems if not done properly"*; *"you must reserve the deleted field number"*; *"Reusing a field number makes decoding wire-format messages ambiguous"*; *"You should also reserve the field name to allow JSON and TextFormat encodings of your message to continue to parse."* The same page argues the other way for binary encodings: *"Reusing an old field name later is generally safe, except when using TextProto or JSON encodings"* — our stores are JSON, the exception, so the name is reserved. |

Decide on A (the field is not the statistic); let B shape (reserve the name).

## Reconciliation

- Code (what runs): the field is computed and written into every shadow block.
- Vault (what was ruled): L32 (b) and addendum 665 owe its retirement with a
  before-and-after; the done-when says *"CSCV's fourth statistic is the paper's
  own criterion and not a restatement of its second"*.
- Research: A-grade source says the median comparison is not dominance.
- Disagreement and WHY: the code lags the vault — an **unbuilt intent**,
  deliberately left by the 2026-10-08 build because R3 forbade moving the
  pinning test in the same act. This is that separate act.

## Measurement (own, on our stores)

Derived from data: `research/measure_cl775_stored_dominance.py` on the live
tree's `data/loop_state/bg_failures.jsonl` (6,736 lines, all parsed), the only
`data/` store a grep found carrying the key (the judged-row slim store keeps
`selection_overfit.max_hold_bars_raw` only, `scripts/loop_background.py`):
**1,138 blocks carry the field, all MEASURED; 1,138 equal
`performance_degradation > 0`, 0 differ; 21 have a degradation of exactly 0
and read False.** Retirement loses no fact. Before: 1,138 stored blocks plus
every new block carry it. After: new blocks carry none; the 1,138 keep it and
read back through `pbo.retired_reading`.

## Simulation leg

No figure, threshold or policy moves: a field that was a deterministic
function of another stored field is removed, and nothing gates on either. So
no `mc_` gate is owed. The existing F01 gate `scripts/mc_f01_selection_overfit.py`
was re-run on the change: GREEN 7/7, its artifact byte-identical. The paper's
scenarios (SD1, SD2, both comparison distributions) are all still reported.

## Break-test before adopting

Reused holdout: none read. Hindsight labels: none. Small N per cell: the
measurement is a census (1,138 of 1,138), not a sample. Uncounted trials: none.
Cost differences: none. A settled ruling it re-opens: none; it carries out
addendum 665's reopening. An existing module it duplicates:
`fold_clusters.RETIRED_REGISTERS` retires registers, not result fields; no
duplicate.

## Plants

RED plant `tests/test_cl775_dominance_retired.py::test_no_reported_dominance_restates_the_degradation`
failed on 09227420 with *"restates the degradation: ['stochastic_dominance']"*.
GREEN twin `::test_the_papers_dominance_is_not_the_sign_of_degradation`
passed on both heads.

**Agreement:** all three legs agree. The code computes the sign of the
degradation, the stores hold exactly that (1,138 of 1,138), the A-grade source
says it is not dominance, and the vault owes its retirement. The one
disagreement is the B source, which says names are safe to reuse in binary
encodings; our stores are JSON, its own exception.

## Tests

The pins were changed by function identity, and the counts were recorded
before and after. `tests/test_backtest_measures.py`: 39 collected, 39 passed
before and after (in `test_pbo_reports_four_statistics_not_one` and
`test_a_genuinely_dominant_configuration_is_not_reported_as_overfit`, the
asserts on the retired field are replaced by SD1/SD2 and
`performance_degradation > 0`, its exact meaning).
`tests/test_f01_selection_overfit.py`: 24 collected, 24 passed before and
after. Its pin is kept under its name, with a dated note, and now pins the
retirement. New: `tests/test_cl775_dominance_retired.py`, 5 collected (on
09227420: 4 failed and the twin passed; after: 5 passed). Focused
(`tools/suite_time.py focused --scanners --run`): 988 collected, 988 passed.

*Dated note, 2026-11-19 (A2, at CL-863's request; R-24 (c)):* this note's source
table (§ graded sources above) puts the grade in its SECOND column, and the R-24
(c) reader (`tools/r24_conformance.py`, `_GRADE_ROW`) reads it from the FIRST.
The same rows, restated grade-first, with nothing added or changed:

| Grade | Source | Bears on |
|---|---|---|
| A | Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*, §3.3-3.4 | stochastic dominance is over distributions |
| A | Linton, Maasoumi & Whang, *Consistent Testing for Stochastic Dominance under General Sampling Schemes* | AGAINST: SD as inference needs its own critical values |
| B | Protocol Buffers language guide (proto3), "Deleting fields" (Google, selling adoption of its format) | retiring a field without reusing its name |
