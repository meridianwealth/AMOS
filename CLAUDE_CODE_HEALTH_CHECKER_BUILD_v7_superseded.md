# SUPERSEDED 2026-09-08 by the regenerated CLAUDE_CODE_HEALTH_CHECKER_BUILD.md (v8). Archived as evidence —
# the file below is the v7 build MD verbatim as it stood before the v8 fold-in landing act. Do not build from it.

# INSTRUCTION — Build the Health Checker v7 (2026-09-04) — consolidated single-file design

Ratified for build after the extensive Monte Carlo (design_sims/checker_v6_sim.py): detection 0.6 days,
100% of governance stalls surfaced without a query, earned+scoped freeze authority, locators, root-cause
grouping. Scope = DIAGNOSE AND REPORT everything; the checker never edits a loop.

Authoritative input (read before any act):
- amos_health_checker_v7.yaml — ONE consolidated file, no overlay, no merge: structure, seven checkers,
  rulings H1–H33 + S-R5, the 50-component question bank (each question becomes a named test/monitor with
  an id), the 18 runbooks, simulation provenance, and build order 1–14. Commit it as the spec.
- design_sims/* (standing planted worlds; reproduce first — CLAUDE_CODE_OWN_THE_EDGES.md applies)
- governance/ruling_register.py (binding), the glossary (canonical labels first)

Work the way the design was reached: read the source before reasoning; grep for existing machinery
(monte_carlo, hansen_spa, deflated_sharpe, walk_forward, holdout, regime_filter, kill_criteria,
detectability, defect pins, sectiongraph.py, latency ledger) and wire it — no fourth copy; grade every
number you introduce; try to break each checker before trusting it; one act per change; full suite after
every file; raw `git status --short` and `git diff --numstat` per act.

Build order — **SUPERSEDED 2026-09-04**: the ratified order is `amos_health_checker_v7.yaml` → `build_order`
(rev 3, 14 steps, dependency-derived by Claude Code on operator instruction). The 10-step list below is the
bundle's original, kept for the record only — do not build from it:
1. Harness ledger + per-component result schema: what, when, seed, inputs, outcome; work-order record per
   H27 (component, lens, symptom, evidence, locator, cause, fix class, safe-change envelope, verification
   required, do-nots) with root-cause grouping and locator freshness per H28.
   DoD: a synthetic finding produces a complete work order whose locator resolves to real files at HEAD.
2. CORRECT checker: light nightly probes (invariants, cheap metamorphic, smoke planted cases) + heavy
   weekly suites (design_sims worlds, mutation drills) for all 50 components.
   DoD: every planted break in a mutation drill goes RED and is attributed to its component.
3. ALIVE checker: heartbeats, time-in-stage and queue-age deadlines from measured first-phase
   distributions (unmeasured until then), repeat-action detector.
   DoD: a planted stalled queue is reported within one nightly run.
4. GROUNDED checker: deterministic record checks (id exists, field matches, timestamp order) on every
   money-moving or ruling-changing output; sampled elsewhere; LLM extraction amber-only.
   DoD: a planted output citing a non-existent record halts its emitter and files a work order.
5. PRODUCTIVE checker: control charts per stage from the latency ledger; constraint finder.
   DoD: the phase's binding constraint is named with days lost.
6. ARCHITECTURE checker: traceability matrix (spec node → module → tests → register rows), reflexion drift
   on every commit, governance conformance table (enforcement points, orphan citations, append-only,
   two-lane, single-writer, mandate refusals, KC4 completeness), weakness checks, lexicographic benchmark
   (H19) with the ambiguity test, blockers register.
   DoD: the v21→v23 skew class and the R-EST-3 collision class are both caught on a planted case;
   the crypto-screening governance stall is surfaced unasked as a G-class work order.
7. DOUBLE-LOOP checker: goal contract object, attribution of work to goal lines, compounding check,
   vision drift, owner asks (one plain question with evidence and recommendation).
   DoD: a planted ambiguous goal raises the ambiguity flag and a desk question.
8. HARMONY checker: the four joints, ledger reconciliation, weekly harmony re-run against live parameters.
   DoD: a planted desync at one joint freezes only that joint's downstream hand-off.
9. Crew page surface: one word per component, failing lens on hover, runbook line, Check / Try /
   Experiment (H14 constraints enforced in code), gap register as work orders, inbox lessons.
10. Harness self-test: mutation recall, false-alarm ledger, quarantine after two false alarms (H10),
    earned freeze authority (H12).

Also build (from the extensive MC): H29 nightly heavy rotation (random 1/7), H30 origin-keyed work orders with auto-close of dependents, H31 storm mode with an estate-wide false-alarm budget.

Standing: freeze authority is earned and scoped; the checker writes only its own ledger; evidence
parameters are never sweepable; every finding is a work order the agent can act on inside its envelope.
