# Fault log re-scored against the built checker — 2026-10-05

Newest nightly read: 2026-10-05. 99 faults. Tally: {"CAUGHT": 37, "CLASS-CAUGHT": 29, "MISSED": 6, "NOT-A-STORE": 22, "SYMPTOM": 5}

Basis: THREE LEGS (R-24 (c)): CLASS = benchmark newest fresh-seed grade per class (history.jsonl); TWIN = the healthy twin planted beside it was quiet (INDISCRIMINATE when it was not); LIVE = the newest nightly's non-GREEN receipts naming a token from the fault's Where cell. CAUGHT needs all three; a disagreement is the finding; a token match is a reading, not a proof

| Fault | Class | Leg 1: class (fresh seed) | Leg 2: twin | Leg 3: live receipt(s) | Verdict | Agreement |
|---|---|---|---|---|---|---|
| CL-01 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | Q30.A1 AMBER (judge); HC.field_reach AMBER (judge); HC.freshness AMBER (judge) | **CAUGHT** | all three legs agree |
| CL-02 | K01 GATE-CANNOT-REJECT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-03 | K01 GATE-CANNOT-REJECT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-04 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-05 | K00:prose — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-06 | K14 JOIN-KEY-ORPHAN | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-07 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-08 | K08 OVERCOUNTED-SERIES | MISSED | quiet | H35a.requirements AMBER (testing) | **SYMPTOM** | legs DISAGREE: live names it, the class is not caught |
| CL-09 | K08 OVERCOUNTED-SERIES | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-10 | K04 STALE-INPUT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-11 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-12 | K09 RULED-NOT-BUILT | CAUGHT | quiet | H35a.scope AMBER (governance); HC.reach AMBER (governance); HC.protocol.P1.1 AMBER (governance) | **CAUGHT** | all three legs agree |
| CL-13 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-14 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | CAP.G5.hunt_config AMBER (config, hunt_config); H35a.scope AMBER (config); HC.protocol.summary AMBER (config) | **CAUGHT** | all three legs agree |
| CL-15 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-16 | K15 CONSERVATION-GAP | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-17 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-18 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-19 | K18 STAGES-IN-ONE-FUNCTION | SHADOW | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-20 | K01 GATE-CANNOT-REJECT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-21 | K09 RULED-NOT-BUILT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-22 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-23 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-24 | K02 CONSTANT-FIELD | MISSED | quiet | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **SYMPTOM** | legs DISAGREE: live names it, the class is not caught |
| CL-25 | K09 RULED-NOT-BUILT | CAUGHT | quiet | CAP.G8.adaptive_apex/health/allocator_learning. AMBER (0); CAP.G8.adaptive_apex/health/baseline_integrity. AMBER (0); CAP.G8.adaptive_apex/health/blank_fields.py AMBER (0) | **CAUGHT** | all three legs agree |
| CL-26 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-27 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-28 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-29 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-30 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-31 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-32 | K00:design — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-33 | K00:design — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-34 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | H35a.scope AMBER (governance); item5.cell_predictions AMBER (cell_prediction); HC.reach AMBER (governance) | **CAUGHT** | all three legs agree |
| CL-35 | K00:design — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-36 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-37 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | CAP.G8.adaptive_apex/health/data_need.py AMBER (need); cost.drift AMBER (need); Q34.C1 RED (flips) | **CAUGHT** | all three legs agree |
| CL-38 | K08 OVERCOUNTED-SERIES | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-39 | K01 GATE-CANNOT-REJECT | CAUGHT | quiet | Q17.C1.drill RED (data_gate, evaluate) | **CAUGHT** | all three legs agree |
| CL-40 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | Q17.C1.drill RED (data_gate) | **CAUGHT** | all three legs agree |
| CL-41 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | Q17.C1.drill RED (data_gate) | **CAUGHT** | all three legs agree |
| CL-42 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-43 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-44 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-45 | K09 RULED-NOT-BUILT | CAUGHT | quiet | CAP.G5.instrument_universe AMBER (rs); CAP.G5.hunt_config AMBER (rs); CAP.G5.market_cache AMBER (rs) | **CAUGHT** | all three legs agree |
| CL-46 | K00:design — | — | no twin on the record | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** | outside a store's reach |
| CL-47 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | REPLAY.OPP-2026-09-02-2 AMBER (event); REPLAY.OPP-2026-09-04-2 AMBER (event); REPLAY.OPP-2026-09-05-3 AMBER (event) | **CAUGHT** | all three legs agree |
| CL-48 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | item5.cell_predictions AMBER (loop_state); HC.door.tally AMBER (loop_state); HC.door.equal AMBER (loop_state) | **CAUGHT** | all three legs agree |
| CL-49 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | HC.protocol.P1.1 AMBER (stab) | **CAUGHT** | all three legs agree |
| CL-50 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | CAP.G5.instrument_universe AMBER (rs); CAP.G5.hunt_config AMBER (rs); CAP.G5.market_cache AMBER (rs) | **CAUGHT** | all three legs agree |
| CL-51 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | CAP.G8.adaptive_apex/health/allocator_learning. AMBER (with); CAP.G8.adaptive_apex/health/baseline_integrity. AMBER (with); CAP.G8.adaptive_apex/health/blank_fields.py AMBER (with) | **CAUGHT** | all three legs agree |
| CL-52 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | Q30.A1 AMBER (judge); HC.field_reach AMBER (judge); HC.freshness AMBER (judge) | **CAUGHT** | all three legs agree |
| CL-53 | K07 WRITTEN-NEVER-READ | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-54 | K09 RULED-NOT-BUILT | CAUGHT | quiet | Q17.C1.drill RED (data_gate) | **CAUGHT** | all three legs agree |
| CL-55 | K16 SLOT-NEVER-FILLED | CAUGHT | quiet | H35a.scope AMBER (register); H35a.requirements AMBER (register); item5.cell_predictions AMBER (register) | **CAUGHT** | all three legs agree |
| CL-56 | K02 CONSTANT-FIELD | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-57 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (cost); H35a.requirements AMBER (testing); cost.drift AMBER (cost) | **CAUGHT** | all three legs agree |
| CL-58 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | Q17.C1.drill RED (data_gate); HC.door.replay AMBER (replay) | **CAUGHT** | all three legs agree |
| CL-59 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | HC.stage.screen AMBER (holdout); HC.stage.pilot AMBER (holdout); ARCH.append_only.MILESTONE_LEDGER.md RED (MILESTONE_LEDGER, MILESTONE_LEDGER.md) | **CAUGHT** | all three legs agree |
| CL-60 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-61 | K10 TORN-RECORD | CAUGHT | quiet | CAP.G8.adaptive_apex/health/closure_chain.py AMBER (os); CAP.G8.adaptive_apex/prospecting/availability_v AMBER (os); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (os) | **CAUGHT** | all three legs agree |
| CL-62 | K11 TIME-NOT-THE-DATAS | CAUGHT | quiet | cost.drift AMBER (date); HC.door.replay AMBER (replay); HC.freshness AMBER (date) | **CAUGHT** | all three legs agree |
| CL-63 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | quiet | H35a.requirements AMBER (testing) | **CAUGHT** | all three legs agree |
| CL-64 | K10 TORN-RECORD | CAUGHT | quiet | HC.protocol.P4.1 AMBER (data_vendors) | **CAUGHT** | all three legs agree |
| CL-65 | K00:measured — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-66 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | quiet | HC.protocol.P4.1 AMBER (data_vendors) | **CAUGHT** | all three legs agree |
| CL-67 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-68 | K00:measured — | — | no twin on the record | H35a.requirements AMBER (testing); HC.reach AMBER (loop_tester, loop_tester.py) | **NOT-A-STORE** | outside a store's reach |
| CL-69 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | H35a.requirements AMBER (import); item5.cell_predictions AMBER (loop_state); HC.door.tally AMBER (bg_failures, bg_failures.jsonl) | **CAUGHT** | all three legs agree |
| CL-70 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | CAP.G8.adaptive_apex/health/grounded_live.py AMBER (live); CAP.G8.adaptive_apex/health/store_liveness.py AMBER (live); item5.cell_predictions AMBER (open) | **CAUGHT** | all three legs agree |
| CL-71 | K00:venue — | — | no twin on the record | CAP.reconcile AMBER (reconcile) | **NOT-A-STORE** | outside a store's reach |
| CL-72 | K11 TIME-NOT-THE-DATAS | CAUGHT | quiet | cost.drift AMBER (date); HC.door.replay AMBER (replay); HC.freshness AMBER (date) | **CAUGHT** | all three legs agree |
| CL-73 | K00:venue — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-74 | K00:design — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-75 | K00:design — | — | no twin on the record | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** | outside a store's reach |
| CL-76 | K00:measured — | — | no twin on the record | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** | outside a store's reach |
| CL-77 | K00:design — | — | no twin on the record | item5.cell_predictions AMBER (loop_state); HC.door.tally AMBER (loop_state); HC.door.equal AMBER (loop_state) | **NOT-A-STORE** | outside a store's reach |
| CL-78 | K16 SLOT-NEVER-FILLED | CAUGHT | quiet | H35a.scope AMBER (register); H35a.requirements AMBER (register); item5.cell_predictions AMBER (register) | **CAUGHT** | all three legs agree |
| CL-79 | K06 RECORD-CANNOT-REPLAY | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-80 | K02 CONSTANT-FIELD | MISSED | quiet | — | **MISSED** | no leg catches it |
| CL-81 | K02 CONSTANT-FIELD | MISSED | quiet | H42.dependency_growth AMBER (tier); H42.unverified_components AMBER (tier); HC.reach AMBER (citation) | **SYMPTOM** | legs DISAGREE: live names it, the class is not caught |
| CL-82 | K14 JOIN-KEY-ORPHAN | MISSED | quiet | Q17.C1.drill RED (head); Q17.C1 RED (head); Q34.C1 RED (head) | **SYMPTOM** | legs DISAGREE: live names it, the class is not caught |
| CL-83 | K11 TIME-NOT-THE-DATAS | CAUGHT | quiet | Q17.C1.drill RED (series); Q17.C1 RED (series); HC.field_reach AMBER (series) | **CAUGHT** | all three legs agree |
| CL-84 | K04 STALE-INPUT | CAUGHT | quiet | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **CAUGHT** | all three legs agree |
| CL-85 | K10 TORN-RECORD | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-86 | K13 DAEMON-RUNS-OLD-CODE | CAUGHT | quiet | H35a.scope AMBER (governance); H35a.requirements AMBER (import, scripts); HC.daemon_code AMBER (scripts) | **CAUGHT** | all three legs agree |
| CL-87 | K15 CONSERVATION-GAP | MISSED | quiet | REPLAY.OPP-2026-09-02-2 AMBER (kc4_pool, kc4_pool.jsonl); REPLAY.OPP-2026-09-04-2 AMBER (kc4_pool, kc4_pool.jsonl); REPLAY.OPP-2026-09-05-3 AMBER (kc4_pool, kc4_pool.jsonl) | **SYMPTOM** | legs DISAGREE: live names it, the class is not caught |
| CL-88 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | HC.reach AMBER (cost_sensitivity) | **CAUGHT** | all three legs agree |
| CL-89 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | CAP.G8.adaptive_apex/health/freshness_wire.py AMBER (freshness); CAP.G8.adaptive_apex/health/order_freshness.py AMBER (freshness, freshness.py); H35a.requirements AMBER (testing) | **CAUGHT** | all three legs agree |
| CL-90 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | quiet | CAP.G8.adaptive_apex/health/plant_weekly.py AMBER (plant_weekly, plant_weekly.py) | **CAUGHT** | all three legs agree |
| CL-91 | K00:measured — | — | no twin on the record | CAP.G8.adaptive_apex/health/plant_weekly.py AMBER (plant_weekly, plant_weekly.py) | **NOT-A-STORE** | outside a store's reach |
| CL-92 | K00:design — | — | no twin on the record | CAP.G8.adaptive_apex/health/component_implement AMBER (component_implementation, component_implementation.py); CAP.G8.adaptive_apex/health/spec_requirements.p AMBER (spec_requirements, spec_requirements.py) | **NOT-A-STORE** | outside a store's reach |
| CL-93 | K00:design — | — | no twin on the record | HC.daemon_code AMBER (alerts); HC.reach AMBER (alerts); ARCH.append_only.MILESTONE_LEDGER.md RED (MILESTONE_LEDGER, MILESTONE_LEDGER.md) | **NOT-A-STORE** | outside a store's reach |
| CL-94 | K00:design — | — | no twin on the record | — | **NOT-A-STORE** | outside a store's reach |
| CL-95 | K05 TWO-OWNERS-DISAGREE | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-96 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-97 | K17 DESIGN-ITEM-ABSENT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-98 | K09 RULED-NOT-BUILT | CAUGHT | quiet | — | **CLASS-CAUGHT** | class and twin agree; the live leg is silent tonight |
| CL-99 | K03 BUILT-NOT-CALLED | CAUGHT | quiet | H35a.scope AMBER (governance); Q17.C1.drill RED (series); Q17.C1 RED (series) | **CAUGHT** | all three legs agree |
