# R-C9 — per-component grading (65 parts show "not graded")

Filed 2026-09-16. Proportionate one-pager.

## Gap
`L.components` reports graded=0, watch=0, notGraded=65 — no store grades individual parts.

## What exists (verified) — and why the easy path is DISHONEST
The capability matrix has per-row `status` (uniformly "current" — not a health signal),
`truth_level` (CONNECTED/IMPLEMENTED — a MATURITY claim, not pass/fail), and open work
orders that all dump onto one catch-all component (#50). So there is NO existing per-part
health measurement. Deriving a grade from `truth_level` would present a maturity level as a
health grade — "a number the store does not back", the exact review gap the current honest
"not graded" avoids. Rejected.

## Alternatives
- **A. truth_level as grade** — dishonest (above). Rejected.
- **B. Build a REAL grader** from measurable facts: each part's `implementation_refs` are
  files — do they all EXIST (present), and does any `tests/` file reference the part's
  module (tested)? present+tested → graded(ok); present+untested → watch; any ref missing →
  absent. A genuine, reproducible measurement of the filesystem + test suite. **Chosen.**
- **C. Leave "not graded"** — honest but no progress; B is honest AND informative.

## Break-test of B (lie/die/drift)
- **Lie**: a part "tested" by a test that only mentions its name in a comment. Guard: match
  an IMPORT of the module path (`from adaptive_apex... import` / `import adaptive_apex...`),
  not a bare mention — an import is a real dependency.
- **Die**: matrix absent → key omitted (existing gate). A part with no impl_refs → graded
  as "no refs to check" (watch), never silently ok.
- **Drift**: new parts/tests → the index is rebuilt each emit from the live tree, so it
  never goes stale.

## MC (scripts/mc_component_grade.py seed 20260916)
1. A part whose refs all exist and are imported by a test → "ok".
2. A part with a missing ref → "absent".
3. A part present but imported by NO test → "watch" (not ok).
4. Comment-only mention (no import) → NOT counted as tested (watch).

## Emit
`_components` returns real graded/watch/notGraded counts + a sample with each part's basis.
No contract change (shape unchanged: total/graded/watch/notGraded/sample).
