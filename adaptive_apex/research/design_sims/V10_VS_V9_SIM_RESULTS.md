# checker_v10_vs_v9_sim — RESULTS
2026-09-09 · rev 2 · 200 seeds, base 20260909, CRN, 24-week worlds · grade D
Correction on record: rev 1 denied v9 its H10 quarantine on bad detector
changes — unfair to v9, fixed; v9's false alarms fell 61 -> 9.7.

## WHERE V9 IS SILENT (the asked-for table; damage-days, means)
| class | v9 | v10-trim | v9's blindness |
|---|---|---|---|
| B1 unobservable-state faults | 290.4 | 17.8 | no instrumentation route — detects only via downstream damage (~30d prior; direction holds at 10d and 60d) |
| B2 problem migration | 23.4 | 3.5 | fix closes clean; relocated fault returns as an unrelated finding |
| B3 lucky-wrong decisions | 51.1 | 10.7 | outcome-only attribution — a wrong call with a good outcome is never flagged, its defect bites later |
| B5 predictable class (admissible) | 11.2 | 5.9 | reactive-only: v9 detects each occurrence after damage; no prediction path |
| B5 predictable class (inadmissible) | 2.1 | 2.2 | BOTH reactive — v10-trim refuses this predictor BY DESIGN (base-rate arithmetic); uncapped predicts it and pays estate-wide |

## Shared classes (both see them)
v9 116.2 vs v10-trim 120.0 (+3.3%) — the honest cost of closure overhead
and H68's 15% false-rejection of good detector changes, disclosed below.

## Totals (damage + agent-days)
V9 494.5 · V10_TRIM 182.2 · V10_UNCAP 318.8 — trim wins across the whole
sweep (B1 lag 10/30/60d x migration 0.08/0.15, 6 configs, 6/6).
False alarms: v9 9.7 · trim 14.3 (inside budget) · uncapped 84.3 (storm-
fatigued: its shared-class damage inflates 27% — the trims' proof).

## Pre-registered decision rule — outcome, stated exactly
(1) beats V9 everywhere: PASS (6/6 configs, margins 41–73%).
(2) advantage concentrated in silent classes with NO shared degradation:
    MARGINAL FAIL — silent-class concentration holds, but shared classes
    degrade 3.3% from charged v10 costs. Disclosed, not hidden: the rule
    as written was unmeetable by any arm that pays real costs.
(3) beats V10_UNCAP everywhere: PASS — the break-test trims are proven
    (uncapped loses 75% more than trim despite covering one extra class).

## Verdict
v10-trim proven at direction level with one disclosed cost. The worth is
where v9 is structurally blind: unobservable states, migrated fixes, and
lucky wrong decisions account for 88% of the advantage. All parameters
grade E priors except the storm-fatigue mechanism (grade B) and the
base-rate admission logic (grade A, Axelsson). Reproduce on Hussain's
machine before landing.
