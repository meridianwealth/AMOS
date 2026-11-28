# Health checker v10 — design vs code vs live run (audit, 2026-10-01)

Read-only audit. Spec: `amos_health_checker_v10.yaml` (2,394 lines, read in full).
Code: `adaptive_apex/health/` (~18.8k lines), `scripts/run_health_checker.py`,
`scripts/run_full_assurance.py`, `scripts/run_health_watcher.py`.
Live evidence: `data/health/` as of the 2026-10-01 02:30 nightly
(`harness_ledger.jsonl`: 17,703 receipts, 27 run days 2026-09-04..10-01).
Tests: `tests/test_health_*.py` + `test_component_health.py` + `test_source_health.py`
— 523 collected, 523 passed, exit 0.

Method: every item is graded on four separate questions — BUILT (a function
does it), PINNED (a planted-case test), WIRED (reachable from a live entry
point, with real inputs), PRODUCING (evidence on disk). Six parallel readers
took one block of build steps each; the claims marked [V] below were then
re-read or re-measured directly.

## Verdict

Not confirmed. The nightly and the watcher run reliably and a real core of
measurement works. But most of what v8, v9 and v10 added exists as tested
library code that nothing live calls, and several live paths are fed
hardcoded, empty or toy inputs. The tests pass because they test the library.

## Per build step

| Step | What | Built | Wired live | Producing |
|---|---|---|---|---|
| 1 | Ledger + finding record | yes | yes | yes — 17,703 receipts, 791 findings (701 with no locator) |
| 2 | Two graphs | partial | partial | matrix stamped the literal "full-assurance", never per commit; "measured" graph = hand-declared tuples from 3 loops, 2 edges |
| 3 | Work orders + change template | partial | partial | no grouping ever (795/795 single-finding); freshness inverted; WIP cap on tonight's new orders only; hook not installed |
| 4 | GROUNDED | partial | one hardcoded citation | 41/41 identical GREEN; halt board has no reader |
| 5 | ALIVE | partial | yes (file age vs measured deadline) | yes — but 3-amber->RED never fires; sample recorded before judged |
| 6 | PRODUCTIVE | partial | charts yes; constraint finder fed `[]` | SYS.P7 SKIPPED 41/41 nights; none of the nine spec metrics |
| 7 | CORRECT | partial/no | drill runs against `_toy_gate` in the runner | 41/41 identical GREEN; planted-truth, SBC, replication, adversarial worlds absent |
| 8 | Self-test, authority, cadence | library | recall recorded; ladder never consulted | nothing freezes; rotation receipted, not executed |
| 9 | Crew page, lab, runbooks | partial | page yes; `experiment_gate` no | page scores all history, 4 of 8 checkers, `[]` work orders |
| 10 | Tester scoring | partial | no importer | nothing |
| 11 | ARCHITECTURE | partial | append-only + orphan scan (health pkg) nightly; gap scan weekly | reflexion model never run; conformance table absent |
| 12 | S-R5 + HARMONY | functions | weekly sim only | 4 receipts ever, byte-identical inputs |
| 13 | DOUBLE_LOOP checker | partial | no importer | nothing (lens graded from loop_stages instead) |
| 14 | H32 + H33 | 4 of 9 learners | weekly | 9 of 45 cells measured; H41 escalations dropped |
| 15 | CAPABILITY | partial | yes | 79-row matrix; 2 of 6 questions asked; hand requirement list |
| 16 | Opportunity replay | partial | yes | 6 of 10 stages never probed in 921 traces |
| 17 | Controller + shadow ledger | chain yes | yes | 1 close ever of 745 orders; `shadow_ledger.jsonl` absent |
| 18 | Interface questions (H40) | partial | no importer | 0 receipts ever |
| 19 | Escalation L3/L4 (H41) | receipts only | weekly, exceptions swallowed | one day (09-27), reaches no work order |
| 20 | Predictive signals (H42) | yes | 2 of 4 inputs hardcoded | two series constant by construction |
| 21 | Necessity + taxonomy (H43) | hardcoded dicts | receipts yes | not in the report |
| 22 | One-touch + acceptance (H44/H45) | partial | report yes; `gate_measurement` no | standalone command runs no checker; no stored acceptance result |
| 23 | Claim vocabulary (H46-49) | yes | truth level on inventory only | capped at CONNECTED (declared) |
| 24 | Materiality + quorum (H50-51) | partial | no caller | 0 of 791 findings carry materiality |
| 25 | Diagnostics (H52-53) | partial | sim only | nothing |
| 26 | Adversarial judge (H54-55a) | partial | sim only | no vindication ledger |
| 27 | Remediation upgrades (H56-59) | partial | certificate on close only | 1 certificate, 0 counterfactuals |
| 28 | Temporal (H60) | library | read-only, no writer | store files absent, n=0 |
| 29 | Honesty (H61-63) | library | read-only, no writer | 1 seeded row |
| 30 | Coverage closure (H64-65) | partial | layer map only | layer map only |
| 31 | Observability (H66-67) | partial | one read-only call | vacuous sufficiency line |
| 32 | Detector gate + decision quality (H68, H71) | partial | no | nothing |
| 33 | Closure migration (H70) | partial | no (not on the close path) | nothing |
| 34 | Prediction pipeline (H69) | partial | no | nothing |
| 35 | Maturity, traversal, compounding (H72-75) | partial | no | H74 fields null on every finding |
| H76 | Watcher data freshness | yes | yes, every 5 min | yes — 13 legs evaluated per cycle |

## Findings, most consequential first

### 1. A RED changes a word on a report and nothing else  [V]
- Spec 163-170: red freezes spawn and judge / fabric level-moves / promotions, scoped per loop; only suites at 100% recall under the false-alarm floor may raise RED.
- `authority.py` `effective_outcome`, `estate_outcome`, `step_at_boundary`, `record_week_false_alarm` have no caller outside the module and tests. RED is emitted raw (`monitors.py`, `watcher.py`, the runner).
- None of the three loops reads any health store. All four ladder suites sit at AMBER_ONLY while three raw REDs were written on 10-01.
- The only `record_run` call passes `false_alarm=False` (`run_health_checker.py:225`); quarantine, storm mode and promotion to RED-trigger are unreachable.

### 2. Modules imported by nothing that runs  [V — AST import map over adaptive_apex/, scripts/, tools/, lazy imports included]
No importer at all: `checkers/double_loop.py`, `tester_scoring.py`, `experiment_gate.py`, `interface_questions.py`, `gate_measurement.py`, `detector_gate.py`, `class_maturity.py`, plus the post-v10 `deferral.py`, `milestone_relevance.py`, `opportunity_disposition.py`, `register_rows.py`, `struck_ratchet.py`.
Imported only by design sims: `diagnostics.py`, `adversarial_judge.py`, `decision_quality.py`, `closure_migration.py`, `prediction_pipeline.py`.
- Ledger addendum 252 records "READY - v10 built"; its live footprint is six requirement-term strings and the sufficiency line. No declaration that the modules are library-only; no register row to wire them.
- The capability matrix grades all of them `current` / IMPLEMENTED because the requirement list matches a term in each module's docstring.
- `command_executor.py:127` (CMD-004 "Grade matured verdicts") says "tester_scoring is imported by full_assurance and by nothing else". False: `full_assurance.py:255` is a string in a tuple. The command grades no verdicts.

### 3. CORRECT drills a toy  [V]
- Spec 196, 2208-2212: planted-truth suites run the ENTIRE loop; eight metamorphic relations; SBC n=1000; replication tier; adversarial worlds; per-station mutation drills.
- `run_health_checker.py:63-84` defines `_toy_gate`, which recognises the planter's own marker keys; `:264` drills it; the receipt is filed against component 17 "Data gate". `monitors.py` c17 then reads that receipt back as the data gate's CORRECT verdict.
- Generators and the 3 implemented relations have no non-test caller. Planted-truth suites, SBC, replication, adversarial worlds, station requirements: no implementation. H1/H2/H3/H7 values have no consumer.

### 4. The question bank asks far less than the spec, and mostly by proxy  [V for counts and the pass-on-absence code]
- Spec: 331 questions across 50 components x 4 lenses. Wired: 201 monitors, one per component-lens. The nightly's "bank 201/201 evaluated" is true of the code and says nothing about the 331.
- 53 spec sub-questions are mutation / planted / replay questions. 0 are answered by performing the mutation against estate code.
- Fidelity sample of 40 monitors: SAME 5 (all partial), PROXY 24, DIFFERENT 11. Money path examples: Q43.C1 (deployment scheduler) and Q45.C1 (netting) are GREEN on "correctly absent"; Q47.C1 (real-money gate) checks three fields of a sign-off record; Q46.A1 (kill path drilled each phase) is GREEN on a file 112 days old.
- 65 of the 179 GREENs on 10-01 examine no content: 35 "correctly absent", 4 "module present", 25 "snapshot store present", 1 "workbook present".
- 145 of 201 monitors have never returned AMBER or RED since first receipt; no G-lens monitor has rejected since 09-05.
- 196 of 201 had the identical outcome on all seven nights 09-25..10-01.

### 5. Read caps make several monitors grade only old rows  [V]
- `monitors.py:101-113`: `ctx.jsonl` reads the FIRST `limit` lines (default 20,000; KC4 60,000).
- `kc4_pool.jsonl` 153,485 rows -> monitors read to ~09-09; Q20.P1/Q23.P1 chart a constant 60,000 and read GREEN.
- `fabric_ledger.jsonl` 49,589 rows -> monitors read 09-01..09-13 only.
- `harness_ledger.jsonl` is at 17,703 rows growing ~930/night: in about three nights Q17.C1 ("last drill") and Q50.G1 stop seeing new receipts.

### 6. A RED-grade result is swallowed  [V]
- `full_assurance.py:632` computes RED when `kc4_pool.untouched` is false; `capability.py:191` refuses RED under CAPABILITY; `guarded` reports it as "could not run". No receipt, no finding, no order. Three nights (09-22, 09-23, 10-01).
- The same trap waits at `:594` (shadow proposal applied — a Class-1 breach) and `:691` (2x-Kelly bound broken).
- Underneath: the check hashes the whole 92 MB pool before and after (`cost_sensitivity_weekly.py:95,148`) while the creation loop appends to it, so it cannot attribute a change. Whether a counted trial was consumed is not determinable from what is recorded.

### 7. Work-order machine  [V for freshness logic and the dropped escalations]
- 745 distinct orders: 654 OPEN, 90 BLOCKED_STALE_LOCATOR, 1 CLOSED. The WIP cap of 8 applies only to tonight's freshly cut orders (`full_assurance.py:480-483`).
- Freshness is inverted: `head_commit` is the literal "full-assurance"; an order with no locator inherits it and reads FRESH, an order with a real locator commit never equals it and is BLOCKED. The 90 blocked orders are exactly the 90 findings that have a locator.
- No origin grouping has ever occurred (`component_tasks={}`); dependents' auto-close has no implementation.
- 357 of the open orders are 22 replay conditions re-filed nightly 09-10..09-26 under dated ids.
- H41 escalations ride CAPABILITY (`learning_health.py:669`) and `receipt_findings.py:173` drops CAPABILITY receipts: 7 L3/L4 escalations on 09-27 reached no finding and no order.
- The one close ever (WO-2026-09-05-0004) was filed at materiality M1 by default; the estate's own `materiality_of` returns M2 for it. Quorum, the adversarial judge, tested rollback and migration re-search are not on the close path. `quorum_met` ignores rollback at M2/M3.

### 8. Stores the spec calls living, with no writer  [V — files absent]
Absent from `data/health/`: `ttc_ledger.jsonl`, `calibration_ledger.jsonl`, `blind_spot_register.jsonl`, `observability_ledger.jsonl`, `complexity_debt.jsonl`, `judge_vindication.jsonl`, `shadow_ledger.jsonl`, `halt_board.json`. `external_discoveries.jsonl` holds the one seeded row against the spec's own "5-7 external catches" (line 2386).
- "TTC n=0" and "open_predictions: []" are reads of files that do not exist.
- "no critical observability debt open" is true only because nothing can write debt; the `allowed` flag is discarded (`full_assurance.py:428`).
- The discovery ratio divides one night's AMBER count (50) by a lifetime external count (1).

### 9. Lenses that are not what their name says  [V for HARMONY receipts and the hook]
- HARMONY: 4 receipts ever, all `SYS.harmony_rerun` GREEN with identical inputs (fixed seeds 9000+i, sim defaults, a different sim from the one the spec names). Spec 137: "no lens is ever entirely weekly". Joint watch, reconciliation and S-R5 have no caller.
- DOUBLE_LOOP: graded from `loop_stages.py`, not from goal-line attribution; "vision gaps" on the page counts unratified contract lines.
- GROUNDED (runner): `[Citation("BTC-USD", "bucket", "approved", output_ts=1)]`; the runner docstring claims a full pass over the screening register and the KC4 pool; `kc4_pool_resolver` is imported and never called.
- PRODUCTIVE: `constraint_receipt(run_on, [])`.
- H29: `rotated` is computed and put in a GREEN receipt's detail; no heavy suite exists to run on it. The four mechanical checkers have no heavy tier at all.
- H42: `compute_signals(graph, components_with_receipts=[], inventory_missing=0, open_boundary_findings=0)` — `unverified_components` is 50.0 on all 51 points.
- Pre-commit refusal: `.git/hooks` holds only samples, `core.hooksPath` unset; `tools/unified_change_check.py` is imported only by a test.
- One process, sequential: receipts are appended at `run_health_checker.py:351` after everything; `monitors.run_all` is unguarded, so one monitor exception loses the night. Spec 128-130: each checker its own process.

### 10. The checker's own stores are written by tests and drills  [V]
- `tests/test_health_third_sweep.py:186` opens `health_root="data/health"` with a 2027 epoch and calls Q48.A1: the live truth-layer liveness baseline alternates ~0.02 and ~95-117 days, and its deadline is 321.66 days.
- `run_self_test(ladder, HEALTH_DATA_DIR, ...)` writes drill samples into the live baseline store (`drill.stage` n=661).
- `alive.py:143-144` records the observation before judging it: Q30.A1's baseline is its own stall (… 31.64, 32.64, 33.64).

### 11. What runs has grown past the YAML
- Every report line from "SPEC REQUIREMENTS" to "PERSISTENCE (HC-39b)" is post-v10 (items 3/4/5/7/10/11/14, HC-39a-e, HC-DQ-6, F4/F6/F17, R-HC-VIS, cost drift), governed by ledger addenda 287-465, none in the v10 master. H76 has a ruling and no build step.
- `scripts/run_full_assurance.py` says the kill drill and drift survey "ride the nightly"; the scheduled nightly runs `run_health_checker.py`, which bypasses that script. Last drift survey 09-18; one kill drill, 09-16.
- YAML duplicate key: `posture_decisions_v9.h38b_authority_class_mapping` has two `text:` keys (2166, 2174); a loader keeps the second and drops the A3-mapping text.

## What does work, verifiably

- Scheduling and liveness: nightly at 02:30 and watcher every 5 minutes, no missing night since 09-11, no tracebacks in `runner.log`, weekly tier ran on 09-20 and 09-27; the nightly checks the watcher's heartbeat.
- One append-only harness ledger, every receipt validated at construction; 0 ERROR rows.
- Receipt -> finding inlet (`receipt_findings.py`): RED at once, AMBER on persistence, ids keyed on the defect, withheld counts printed. It caught the silent HARMONY and DOUBLE_LOOP lenses on 09-16.
- H16: liveness deadlines are measured XmR limits, UNMEASURED below floor, never invented.
- The per-component record-invariant monitors do discriminate where they look: Q34.C1 RED on 21 nights (15 of 187 parity rows not PARITY_OK), Q2.C1 standing review debt on 358 instruments, Q30.A1 a 33-day-stale judge store.
- Append-only monitor: RED six times on real in-place edits to `MILESTONE_LEDGER.md`.
- H35a spec scope ("specs read 7 of 7"), spec requirements by node (141 derived, 10 ABSENT named), loop stages, creation funnel, data have-vs-need.
- Closure chain: applies nothing, checks the route per fix class (one refusal on record), certificate mandatory on close.
- H44: words on top, no overall number, degraded mode keeps the run alive. CAPABILITY's AMBER cap holds (0 RED in 8,876 receipts).
- H76 data freshness: class-aware limits 3/5/8 against the threaded day, once per instrument per day, pinned by nine planted tests including the replayed September freeze.

## Not determined
- Whether any cost-sensitivity run actually wrote the KC4 pool.
- Whether 2,810 fabric hand-off LOOKs lacking "quality" (rows the capped reader never reaches) are a defect or a different row shape.
- Whether `cluster_id` empty on all 76,826 KC4 registrations is by design.
- Who writes three work-order rows with lenses "BUILDER-TRACK" and "UI-LIVENESS-AUDIT".
- The charter run-room page was not read; the vault was not consulted.
- Counts marked "about" in the question-bank section are a reader's judgment, not a mechanical count.
