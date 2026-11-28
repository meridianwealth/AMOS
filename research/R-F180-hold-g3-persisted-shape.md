# R-F180 — the hold route's g3 in the one persisted shape (CL-710)

Session A4, worktree wt-A4, 2026-11-13. Base f5568309.

## 1. Route (R4)

**The claim (the row):** `adaptive_apex/research/hold_route.py` `judge_hold`
writes *"\"g3_predicted_retention\": g3.predicted_retention"*, while
`adaptive_apex/research/judge.py` `g3_persisted_fields` says *"ONE place defines
the persisted shape so the two writers (loop_background, calibration_run)
cannot drift"*, and `adaptive_apex/testing/g3_resolution.py` `registers` reads
*"_num(row.get(\"g3\")) is not None"*.

- Step 1 (our own data) and step 5 (the store of what happened) answered:
  `data/loop_state/bg_passes.jsonl` holds 34 `buy_and_hold` pass rows, all
  `run_on` 2026-10-29, all `final_pass` True, all carrying
  `g3_predicted_retention` (0.461 to 2.160, median 1.428) and none carrying `g3`
  or `g3_in_sample`. `bg_failures.jsonl` holds 170 hold rows, all 2026-10-29.
- Step 2 (the docstring): `g3_persisted_fields` names two writers. The pass
  ledger has two other writers: `loop_background` (the sweep) and `judge_hold`
  (the premium stage, `premium_stage._judge_nominated` spreads `**judged` into
  the row). **Clause (a): the docstring and the code disagree, and that is the
  finding.** `calibration_run` writes a report store and keeps the ratio under
  `g3_predicted_retention` plus both inputs from the shape.
- Step 4 (who consumes): `g3_resolution.build_ledger` / `resolve_due` /
  `step` (tester cycle, `scripts/loop_tester.py`), `health.milestone_score
  .read_prl_trail` (through `registers`), `creation_feedback.min_trades_for`
  (through `shortfalls_by_family`, a provenance NOTE, *"recorded for the
  g3/pilot-sizing ruling, not applied"*; the number returned is `base`
  unchanged), and the offline audit `scripts/mc_learning_loop_decision.py`.
  Nobody reads `g3_predicted_retention` from the pass ledger.

## 2. Differential

1. **The writer is outside the shape** (K05): fix the writer; every later hold
   registers. Evidence for: the shape function exists and the sweep uses it.
2. **The reader is too narrow**: teach `registers` the second key. Evidence
   against: the legacy rows carry no denominator, so a registered legacy hold
   could only resolve unscored (`resolve_due`: *"denominator g3_in_sample not
   persisted on the pass row"*), and a second key is a second shape reader.
3. **Holds should not carry a resolvable g3 at all**: a zero-parameter hold has
   no fitted edge to decay. Evidence against: `judge_hold` already computes and
   judges on g3 (`judge(g1, g2, g3=g3, ...)`), so the prediction exists and is
   used in the verdict; a prediction made and never checked is the defect §25
   names. Section 7 weighs how much a hold's resolution can tell.

Separated by the store (1 is the only reading under which a resolution can be
scored like-for-like) and by the consumer audit (no reader takes the old key).

## 3. Gap (R3)

**Missing:** a hold prediction in the shape the resolution ledger reads, with
its denominator. **Today:** each hold's g3 is written, judged on, and never
registered or resolved; the milestone reading names the 34 as left out.

**What the mechanism does that the check does not require:** the row carries
`g3_in_sample`, `g3_out_of_sample` and `g3_reason`, so a resolution is formed
over the SAME denominator (13B) and a non-positive development mean is
recorded with its reason rather than as a bare None; the one shape is the only
shape on a new pass row (no second key); and the shape owner's docstring now
names its real writers.

## 4. Classification

Engineering. No figure, threshold or window moves. The new registrations feed
`min_trades_for`'s provenance text only, which returns `base` unchanged. No
money, order, universe or compliance path. No append-only store is rewritten:
the 34 legacy rows stay as written.

## 5. Pre-mortem

- *A month on, holds still never resolve.* Holds are judged once per trial id
  (`register_nomination` returns None on a duplicate), so the fix reaches only
  NEW hold nominations; none has been judged since 2026-10-29. Stated, not
  hidden: the 34 stay left out and the milestone keeps naming them.
- *A hold resolution reads as edge decay.* Section 7: a hold's ratio is mostly
  the noise of a quarter's mean, and holds judged together share one quarter.
  Report-only today; a LIMIT is carried for the pilot-sizing ruling.
- *A reader of the old key loses data.* Audited: none on the pass ledger.

## 6. Pre-registration

Plants RED on HEAD f5568309 and twins GREEN, in
`tests/test_cl710_hold_g3_persisted_shape.py`; no reader's output on the live
stores moves today (no new hold row exists).

## 7. Research (graded)

| Source | Grade | Bearing |
|---|---|---|
| Gneiting (2011), *Making and evaluating point forecasts*, JASA 106(494) | A | A point forecast is evaluable only against a stated functional and its realisation; an unscored prediction teaches nothing |
| Murphy (1993), *What is a good forecast?*, Weather and Forecasting 8(2) | A | Quality is measured by forecast-observation pairs; a forecast without its verification cannot be judged for consistency or quality |
| McLean & Pontiff (2016), *Does academic research destroy stock return predictability?*, J. Finance 71(1) | A | OOS retention of selected predictors is below 1 (~26% decay OOS); the estate's own cited prior (0.74) for the timing route |
| **Merton (1980), *On estimating the expected return on the market*, JFE 8(4)** | **A — argues the other way** | The precision of an expected-return estimate depends on the SPAN, not the sampling frequency; a quarter's mean return is nearly uninformative, so a hold's OOS/IS ratio over one quarter is mostly noise |
| Lo (2002), *The statistics of Sharpe ratios*, FAJ 58(4) | A | Serial and cross dependence change the standard error; correlated estimates are not independent evidence |
| Item 13B, ledger addendum 304 | D (our record) | The ratio without its denominator cannot be checked (75 values from -9.08 to 221.82) |

**Reconciling the other way:** Merton is right that one hold's resolution says
little about its decay, and Lo that 34 holds judged on one quarter are not 34
draws. Neither argues for leaving the prediction unverified; both argue against
APPLYING a hold family's shortfall as if it were measured decay. The build
registers and resolves (Gneiting, Murphy), and applies nothing (the shortfall is
a note in `min_trades_for`).

## 8. Reconciliation

- Code: `judge_hold` computes g3, judges on it, persists it under a key no
  reader takes. The sweep persists the shape.
- Vault: CL-710 names the disagreement; addendum 304 (13B) rules the ratio is
  persisted WITH its inputs; §25 requires a prediction registered and resolved.
- Research: verify every prediction; weigh the verdict by its noise.
- **Why they disagree:** an unbuilt intent. 13B's shape function predates the
  hold route (F15); the hold route was written beside it, and the docstring was
  never told of the third writer.

## 9. Measured on this tree

Read-only, live stores at `Adaptive_Apex_OneClick_Prod/data/`, 2026-11-13:
34 hold passes (g3 absent, `g3_predicted_retention` 0.461..2.160, median 1.428);
23 sweep passes carry `g3` (0.566..5.609, median 2.012), 11 of them with
`g3_in_sample`; 170 hold failures, all 2026-10-29; no hold judged since.

## 10. Simulation

Scratchpad script (not a gate: no figure moves), `sim710.py`, fixed seed 710
and fresh seed 20261113, 2,000 worlds of 34 holds. Parameters chosen a priori:
drift 0.0004/day (about 10%/yr), market sd 0.010/day, idiosyncratic sd
0.015/day, development 1,000 bars, holdout 63 (the hold route's last quarter),
no decay (true retention 1).

| Arm | one hold's g3, 5/25/50/75/95% | family median across worlds, 5-95% |
|---|---|---|
| independent, seed 710 | -11.83 / -1.92 / 0.64 / 3.54 / 17.60 | -0.82 .. 2.23 |
| common market factor, seed 710 | -11.22 / -1.89 / 0.68 / 3.65 / 17.66 | -3.73 .. 5.72 |
| independent, seed 20261113 | -11.83 / -1.95 / 0.61 / 3.59 / 17.34 | -0.94 .. 2.27 |
| common market factor, seed 20261113 | -11.14 / -1.83 / 0.69 / 3.59 / 17.35 | -3.44 .. 5.74 |

With no decay at all, one hold's g3 has an interquartile range of about 5,
and a common quarter widens the family's spread about 2.5x. The live 34 sit in
0.46..2.16, all positive, which is what one shared quarter looks like after
the pass filter. **Scenario the research covers that the build does not:** a
family shortfall over holds is roughly one effective draw; that is a LIMIT for
the pilot-sizing ruling, recorded in the addendum, not built here.

## 11. Break test (step 14)

- Reused holdout: none; the build re-reads nothing and judges nothing anew.
- Hindsight labels: none; the shape is written at judgement.
- Small N per cell: holds share a holdout quarter (section 10). Carried as a LIMIT.
- Uncounted trials: none; no new trial, nomination or screen.
- Cost differences: none; g3 is computed exactly as before.
- A settled ruling it re-opens: none; 13B is applied, not changed.
- An existing module it duplicates: none; it calls `g3_persisted_fields`, and
  `registers` stays the one predicate (CL-495).

**Agreement:** code, vault and research agree the prediction must be written in
the shape that is resolved, with its denominator; they disagree on what a
hold's resolution is worth — the research says little, per hold and per
family — so the build registers and applies nothing, and the LIMIT goes to
whoever rules on pilot sizing.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Gneiting (2011), *Making and evaluating point forecasts*, JASA 106(494) (line 91) |
| A | Murphy (1993), *What is a good forecast?*, Weather and Forecasting 8(2) (line 92) |
| A | McLean & Pontiff (2016), *Does academic research destroy stock return predictability?*, J. Finance 71(1) (line 93) |
| A | Lo (2002), *The statistics of Sharpe ratios*, FAJ 58(4) (line 95) |
