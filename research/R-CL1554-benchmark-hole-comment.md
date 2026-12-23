# R-CL1554 — the runner's comment on a benchmark hole contradicts its owner

Session A7, 2026-12-23, F284-EDGE-AGAINST-ZERO / CL-1554 ([DOC], logged by A8 under F03 / CL-1506).
Base 2ee0c3099.

## Route (R4)

Claim: `scripts/t2_live_run.py` `_budget_for`, the F284 comment above `_timing = ...`, at 2ee0c3099:
"A hole in any leg's closes leaves the benchmark UNMEASURED, which `evidence_sizing` sizes zero on a timing
route: no number stands in."

- Step 1 (own cached data): not needed; the claim is about words against code.
- Step 2 (the owner's own docstring) ANSWERED. `adaptive_apex/testing/evidence_sizing.py`, the docstring of
  `evidence_sizing`: "A timing route with NO benchmark (the instrument's series is not cached over every step)
  keeps today's record and says in its basis that the timing edge is UNMEASURED". The code, `_against_the_hold`:
  `if benchmark is None: return replace(out, basis=("timing edge UNMEASURED: no instrument-held series over these
  steps, so the record stands as sized against cash (R-CL1135-1, addendum 1834); " + out.basis))`.
- Step 6 (ledger) agrees with the owner: addendum 1844 (my own F284 build record): "A timing route whose
  instrument series is not cached over every step KEEPS today's record, with "timing edge UNMEASURED" in its
  basis. Zeroing it reddened `tests/test_evidence_sizing.py`'s planted runner". Ruling 1834 item (4) is silent on
  a hole; the build chose and recorded the direction.

Clause (a): two owners of one rule disagree. The finding is the contradiction; the code and its record win, the
comment is wrong. It was written in my own build f787926b, before the keep-the-record choice settled.

## Differential (FIX_DRILL step 4)

- G1, the comment is stale (the code is right): separated by the owner's docstring, the code, addendum 1844 and
  the planted test `test_plant_timing_route_without_a_benchmark_says_the_edge_is_unmeasured` all reading "keep".
- G2, the code is wrong and a hole should size zero: would need a ruling saying so. Ruling 1834 does not; addendum
  1844 records the opposite choice with its reason. Rejected: reopening it is not a DOC row's business.

## Gap (FIX_DRILL step 5, R3)

Missing: agreement between the runner's comment and the sizing owner on which way a benchmark hole moves a size,
and anything that notices when they part. Today a session reading the runner first reasons that a hole zeroes the
size, which is how a sizing defect is invented or argued away.

## Classification (FIX_DRILL step 6)

A comment and a test. No money, order, universe, compliance, amendment, append-only rewrite, external send or new
number. Within the delegation interval.

## Pre-mortem (FIX_DRILL step 7)

Assume it failed in a month: someone edits the comment back, or the owner's behaviour changes and the comment is
left. The pin reads the comment block above `_timing =` and requires the owner's own phrase "timing edge
UNMEASURED" and "sized against cash"; the owner's behaviour is pinned separately (the twin). If the ruled
direction ever changes, both tests move together, deliberately.

## Research (FIX_DRILL step 8)

| Source | Grade | Finding |
|---|---|---|
| Owner's docstring and code, `evidence_sizing.py` | own code | a hole keeps the cash-sized record |
| Ledger addendum 1844 | own record | the keep choice and its reason |
| Ruling 1834 item (4) | ruling | silent on a hole |
| A | Tan, Yuan, Krishna, Zhou, "/* iComment: Bugs or Bad Comments? */", SOSP 2007. NOT USED: not read in full | would bear on whether a comment that contradicts its code causes later defects; nothing here rests on it |
| A | Wen, Nagy, Bavota, Lanza, "A Large-Scale Empirical Study on Code-Comment Inconsistencies", ICPC 2019. NOT USED: not read in full | would bear on how often comments go stale when code changes; nothing here rests on it |

No external literature bears on a comment matching its code; none sought, none read, none leaned on (addendum
1833). Arguing the other way: G2 above.

**Graded leg: none read in full** (no external source bears on a comment agreeing with its own code).

**Simulation leg (planted run):** tests/test_cl1135_edge_benchmark.py

## Reconciliation (FIX_DRILL step 9)

Code (keep) and record (keep) agree; the vault row CL-1554 states the same; the runner comment was the one
disagreeing voice, a stale document of my own build.

## Measured on this tree (FIX_DRILL step 10)

Measured on this tree at 2ee0c3099: the planted test's text extraction on the HEAD bytes of the runner reads
"sizes zero on a timing route" (RED); on the edited bytes it reads the owner's phrases (GREEN).

## Contract (FIX_DRILL step 11)

Quiet: the CL-1554 contradiction. Unmoved: every sizing figure (a comment changes no behaviour); fix_blast.

## Plants (FIX_DRILL step 12)

RED plant: `tests/test_cl1135_edge_benchmark.py::test_cl1554_runner_comment_says_a_benchmark_hole_keeps_the_cash_sized_record`
(RED on the HEAD bytes of the runner). GREEN twin:
`tests/test_cl1135_edge_benchmark.py::test_plant_timing_route_without_a_benchmark_says_the_edge_is_unmeasured`.
File 10 collected, 10 passed before; 11 collected, 11 passed after.

## Simulation (FIX_DRILL step 13)

None: no figure, threshold or policy moves.

## Break-test before adopting (FIX_DRILL step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no figure). Settled
ruling re-opened: none, it states addendum 1844's choice. Module duplicated: none.

## Triangulation (FIX_DRILL step 15)

**Agreement:** code, record and vault row all say a hole keeps the cash-sized record; only the comment disagreed,
and it now says the same.
