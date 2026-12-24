# R-CL1235 — a drawdown reader that dropped the worst case

F290-DRAWDOWN-NONPOSITIVE-EQUITY / CL-1235 (dispatched 2026-12-24 from batch B-2026-12-24a). Session
A15, worktree wt-A15, 2026-12-24, base 31d034ffb. Build: `adaptive_apex/testing/forward_intake.py`
`max_drawdown`; tests `tests/test_cl1235_drawdown_nonpositive_equity.py`.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md` row CL-1235:
*"`forward_intake.max_drawdown` drops every equity point at or below zero before it measures, so a
path that reaches zero reads no drawdown at all and a total loss reads as a partial one"*. Code at
base: `adaptive_apex/testing/forward_intake.py` `max_drawdown`,
`pts = [float(e) for e in equity if _num(e) is not None and e > 0]`.

1. **Our own cached data.** `data/tester/t1_state.jsonl` (live tree, 2026-12-24): 31,714 rows, 49
   strategy keys, 0 rows with equity at or below zero, 0 non-numeric
   (`research/data/R-CL1235/measure_on_head.json`). The store does not answer whether the reader is
   right; it says no recorded reading has been moved by the defect yet.
2. **The failing thing's own docstring.** *"Peak-to-trough fraction over an equity path; None below
   2 points."* It promises peak-to-trough over the path; it does not declare that non-positive points
   are excluded. The module docstring says a declared absence is *"never read as a score of zero, a
   fee of zero or a drawdown of zero"* — the filter does exactly that to a wiped-out path.
3. **Provenance and its scope.** Built as item 14 S2 (addendum 301 cut 1, 2026-09-18). No record
   states why `e > 0` was added; read as a divide-by-zero guard on `peak`, which it over-reaches: the
   guard needed is on the PEAK, not on every point.
4. **Who consumes the value.** One caller: `derive_intake_rows` writes it as `observed_drawdown`;
   `adaptive_apex/research/decay_monitor.py` carries it into `forward_feedback.Telemetry`, and
   `forward_feedback.attribute` reads `envelope_breached = (telemetry.observed_drawdown >=
   profile.bad_luck_dial_drawdown)`, routing a breach with no dial crossed to ROUTE_DECAY. The
   envelope is `monte_carlo._max_drawdown` (a fraction in [0, 1)), so a reading of 1.0 or above
   breaches any envelope, which is the right answer for a wiped-out path.
5. **The store.** As step 1: no non-positive equity today.
6. **The ledger.** No disposition on CL-1235.

**The claim survives**, reproduced on HEAD 31d034ffb by the plants: [100, 0, 100] → 0.0,
[100, 50, 0, 0] → 0.5, [100, -5, 100] → 0.0, and through the consumer, [100, 90, 0] → 0.1, inside a
0.30 envelope (`research/data/R-CL1235/plants_on_head_31d034ff.txt`). **A second defect of the same
reader found by the plants:** an infinite point makes the peak infinite and every later fraction NaN,
which `max(0.0, nan)` reads as 0.0 — [100, inf, 50] → 0.0.

## Differential

1. **Chosen — the reader's point filter conflates a missing value with a non-positive one.** Evidence:
   the filter is `e > 0`; every plant moves when the filter keeps finite numbers and the peak guard
   moves to the peak.
2. **Rejected — the consumer's envelope test is wrong.** `observed >= p95` is correct for any honest
   reading; the plant through `attribute` turns GREEN with the reader fixed and the consumer untouched.
3. **Rejected — a harmless guard because the store never holds non-positive equity.** The filter
   lives in the reader, not in a store invariant; the tester can record a wiped-out or levered path.
   Zero such rows today means only that no reading has moved yet (R4 (b): silence is not an answer).

## Gap (R3)

**Missing:** a drawdown reading that treats a zero or negative equity point as the loss it is and
drops only a missing value. **Today, in its absence:** the worst outcome a path can have is removed
as if missing; a total loss reads as no drawdown or a partial one, and `forward_feedback` cannot route
a wiped-out paper strategy to decay through the envelope arm.

## Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite;
no external send; **no new number** in the decision path. It corrects a reading that feeds a routing
decision (forward feedback), and changes no threshold. Engineering, no ruling.

## Pre-mortem

Assume this failed in a month. (a) A consumer assumed drawdown in [0, 1] and breaks on 1.05 —
checked: the only consumer is a `>=` comparison; `decay_monitor` carries the value through. (b) A
path that starts at zero (a strategy recorded before funding) reads None and the bad-luck arm is
skipped as "no telemetry" — deliberate: no positive peak means no fraction; pinned by
`test_a_path_with_no_positive_equity_reads_none`, and 0 such paths exist today. (c) NaN or inf in
the store now reads differently — they were already dropped (NaN) or read as 0.0 (inf, a defect);
both are now missing. (d) A multi-leg path from `forward_exposure.bar_path` reads differently — it
goes through the same reader; 0 readings move on the live store
(`research/data/R-CL1235/measure_on_build.json`).

## Research (graded)

| Grade | Source | Read | Used for |
|---|---|---|---|
| A | (lineage: J. Appl. Prob. 41(1), 2004) Magdon-Ismail, M. & Atiya, A. (2004), "An Analysis of the Maximum Drawdown Risk Measure", Risk 17(10); author preprint cs.rpi.edu/~magdon/ps/journal/drawdown_RISK04.pdf (not checked against the paywalled print) | full text, 10 pp. | **decides the definition**: p.1, *"The maximum cumulative loss from a peak to a following bottom, commonly denoted the maximum drawdown MDD"*; p.2, under reinvestment *"(The MDD in this case is defined with respect to the percentage drawdown rather than absolute drawdown.)"* Silent on zero or negative wealth. |
| A | (argues the other way; lineage: IJTAF 2005) Chekhlov, A., Uryasev, S. & Zabarankin, M., "Portfolio Optimization with Drawdown Constraints", working paper 13 Jan 2003, cis.upenn.edu/~mkearns/finread/drawdown.pdf (Chekhlov at Thor Asset Management, a fund manager) | full text, 17 pp. | **shapes**: p.2, *"We can define drawdown in absolute or relative (percentage) terms ... in absolute terms equals $1M and in relative terms equals 10%"*; §2 eq. (1) defines it in ABSOLUTE units on uncompounded return, p.8 because *"the risk was taken based always on the original $20M"*. The absolute form never needs a positive peak; the relative form does. Silent on non-positive wealth. |
| NOT USED | Magdon-Ismail, Atiya, Pratap & Abu-Mostafa (2004), J. Appl. Prob. 41(1); Grossman & Zhou (1993), Math. Finance 3(3); the IJTAF 2005 final text | not read (unrendered / paywalled) | — |
| D | Own: the estate's four other drawdown readers, and `research/data/R-CL1235/` | — | every other reader keeps every point and guards the peak only |

Decided on A: drawdown is the loss from a peak to a following bottom, and the relative form is a
fraction of the peak. That a path to zero reads 1.0 and a path below zero reads above 1.0 is the
definition's own arithmetic; neither source states it, and neither excludes non-positive points.
The relative form is kept (not switched to absolute, as CUZ would) because the envelope it is
compared against (`monte_carlo._max_drawdown`) is a relative fraction; changing units would be a
change to the check, which R3 forbids in the same act.

## Reconciliation

Code: four other drawdown readers in the estate (`compliance/shortlist.py` `max_drawdown`,
`strategy_testing/kill_criteria.py` `_max_drawdown`, `research/monte_carlo.py` `_max_drawdown`,
`runtime/capital_state.py` `drawdown`) all keep every point and guard only the PEAK (`if peak > 0`);
`forward_intake` alone filtered the points. Vault: the row names the defect and its consumer.
Research: see the table. **Why they disagree:** an unbuilt intent's shortcut — a divide-by-zero guard
written on the points instead of the peak. Reconciled picture: guard the peak, keep every finite point.

**A sibling checked, not changed:** `runtime/capital_state.py` `drawdown` reads 0.0 where its peak
is at or below zero (`0.0 if grant_peak <= 0`). Its peak is the grant or inception equity, positive
by construction for a funded account, and a current equity at or below zero against a positive peak
reads 1.0 or more there already, so the total-loss case this row is about reads correctly in it.

## Measured on our stores

"derived from data", live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`,
`data/tester/t1_state.jsonl`, 2026-12-24, by `research/data/R-CL1235/measure_nonpositive.py`
(shipped reader reimplemented inline, fixed reader imported): 31,714 rows, 49 keys, 0 equity at or
below zero, 0 non-numeric; 0 readings moved (`measure_on_head.json`, `measure_on_build.json`).

## Simulation

No figure, threshold or policy moves: the fix changes which points a reader keeps, not any number a
decision compares against. No `mc_` gate is owed.

**Simulation leg (planted run):** tests/test_cl1235_drawdown_nonpositive_equity.py

The planted worlds are the plants: four non-positive paths and an infinite point RED on 31d034ffb, the
positive, missing-value and too-short twins GREEN before and after; 11/11 on the build.
Scenario check against the research: every case the definition covers — a path to zero, through
zero, a loss beyond capital, a path never positive — has a test.

## Break-test before adopting

Reused holdout: none, no score is read. Hindsight labels: none. Small N per cell: not a statistic.
Uncounted trials: none registered or run. Cost differences: none. A settled ruling it re-opens:
none — the envelope (R-CL-12 routing, `monte_carlo_learning`) stands unchanged. An existing module
it duplicates: none added; the four sibling readers are the pattern followed, not a replacement
(`capability_inventory --check drawdown`: 62 modules, none a shared equity-path drawdown reader with
`forward_intake`'s None-below-two contract; unifying them is a refactor this row does not need).

**Agreement:** the three legs agree that a drawdown is the loss from a peak to a following
bottom and that nothing in the definition removes a bottom at or below zero (code: four sibling
readers keep every point and guard the peak; research: Magdon-Ismail & Atiya p.1, CUZ p.2; data: the
plants). **They disagree** on units: CUZ measure in absolute units on uncompounded return, which never
needs a positive peak, while our envelope and this reader are relative fractions; the build keeps
the relative form to match the envelope it is compared to, and reads None, never 0.0, where no
positive peak exists. 0 readings move on today's store, so the fix is preventive.
