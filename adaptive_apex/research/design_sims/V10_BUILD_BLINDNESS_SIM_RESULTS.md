# v10_build_blindness_sim — RESULTS: what v9 was blind to, measured on the SHIPPED v10 modules

2026-09-11 · rev 1 · seeds 0–199 base 20260911, CRN, 24-week worlds,
6 configs (B1 lag 10/30/60 × migration 0.08/0.15) · grade D (own sim,
DRIVES THE BUILT CODE — observability, closure_migration,
decision_quality, prediction_pipeline imported and exercised; an
assertion failure in any shipped mechanism fails the sim). Authored and
run on the operator's machine (reproduction by construction). World
priors carried from checker_v10_vs_v9_sim for comparability, grade E.

## The blindness ledger — the question asked

Per 24-week world, mean episodes v9 had NO mechanism to flag before the
damage arrived:

| blind class | episodes/world | v9-blind damage-days (by B1 lag) | what blindness looked like |
|---|---|---|---|
| B1 unobservable state | 1.00 | 10 / 30 / 60 | a state degrades silently; v9's first signal IS the damage |
| B2 migrated fault | 0.10–0.18 | 1.2–2.3 | the fix closes clean; the fault lives on downstream as an "unrelated" future finding |
| B3 lucky-wrong decision | 3.94 | 17.6 | a wrong call with a good outcome is never flagged; ~half bite later |

v10's built mechanisms convert each: B1 → INSTRUMENTABLE classification
+ costed instrument (detection at ~5d instead of lag+3d); B2 → the
close-time path walk finds the new home immediately; B3 → the LUCK
quadrant flags at decision time (0.5 agent-days) instead of eating the
later bite.

## Totals (damage + agent-days, per world)

| config | V9 | V10_BUILD | advantage | blind-class share |
|---|---|---|---|---|
| lag 10, migr .08/.15 | 78.0 / 79.4 | 46.0 | 32–33 | **69–70% — R3 FAIL** |
| lag 30, migr .08/.15 | 98.0 / 99.4 | 46.0 | 52–53 | 81–82% |
| lag 60, migr .08/.15 | 128.0 / 129.4 | 46.0 | 82–83 | 88% |

Shared classes: V9 15.30 vs V10 16.98 (+11%) — the build PAYS its
disclosed overhead (closure argument lines, bounded probes, H68
false-rejection drag). R2's whole point.

## Pre-registered decision rule — outcome, stated exactly

1. DIRECTION (V10 < V9 everywhere): **PASS 6/6** (margins 41–64%).
2. HONESTY (V10 pays on shared classes): **PASS 6/6**.
3. BLINDNESS CONCENTRATION (>= 80% of advantage from blind classes):
   **MARGINAL FAIL at lag 10** (69–70%; passes 81–88% at lag 30/60).
   The rule stands as written. The CAUSE is legible and disclosed, not
   excused: when the hidden-state window is short, B1's blindness
   shrinks while the PREDICTION advantage (B5 admissible — not a blind
   class; v9 sees those events, merely reactively) stays constant at
   ~11.5/world, so the advantage shifts source from blindness-cured to
   reaction-upgraded. v10 is not weaker at lag 10 — its worth is
   differently composed.

## Verdict

On overlapping CRN worlds, the BUILT v10 beats the v9 build everywhere
while paying its costs, and wherever hidden states persist ≥30 days the
advantage is ≥80% concentrated exactly where v9 was structurally blind —
matching the design sim's shape (88%) on the real wiring. Directions
carry; absolute day-counts are world-priors. One pre-run correction on
record (D1: the free-lunch 0-day instrument landing, fixed before
results).
