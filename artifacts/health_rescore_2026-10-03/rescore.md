# Fault log re-scored against the built checker — 2026-10-03

Newest nightly read: 2026-10-02. 89 faults. Tally: {"CAUGHT": 20, "CLASS-CAUGHT": 30, "MISSED": 7, "NOT-A-STORE": 28, "SYMPTOM": 4}

Basis: CLASS = benchmark newest fresh-seed grade per class (history.jsonl); LIVE = the newest nightly's non-GREEN receipts naming a token from the fault's Where cell; a token match is a reading, not a proof

| Fault | Class | Fresh grade | Live receipt(s) naming it | Verdict |
|---|---|---|---|---|
| CL-01 | K07 WRITTEN-NEVER-READ | CAUGHT | Q30.A1 AMBER (judge) | **CAUGHT** |
| CL-02 | K01 GATE-CANNOT-REJECT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-03 | K01 GATE-CANNOT-REJECT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-04 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-05 | K00:prose — | — | — | **NOT-A-STORE** |
| CL-06 | K14 JOIN-KEY-ORPHAN | MISSED | — | **MISSED** |
| CL-07 | K05 TWO-OWNERS-DISAGREE | CAUGHT | — | **CLASS-CAUGHT** |
| CL-08 | K08 OVERCOUNTED-SERIES | MISSED | H35a.requirements AMBER (testing) | **SYMPTOM** |
| CL-09 | K08 OVERCOUNTED-SERIES | MISSED | — | **MISSED** |
| CL-10 | K04 STALE-INPUT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-11 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-12 | K09 RULED-NOT-BUILT | CAUGHT | H35a.scope AMBER (governance) | **CAUGHT** |
| CL-13 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-14 | K00:design — | — | CAP.G5.hunt_config AMBER (config, hunt_config); H35a.scope AMBER (config) | **NOT-A-STORE** |
| CL-15 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-16 | K15 CONSERVATION-GAP | MISSED | — | **MISSED** |
| CL-17 | K05 TWO-OWNERS-DISAGREE | CAUGHT | — | **CLASS-CAUGHT** |
| CL-18 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-19 | K00:design — | — | — | **NOT-A-STORE** |
| CL-20 | K01 GATE-CANNOT-REJECT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-21 | K09 RULED-NOT-BUILT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-22 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-23 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-24 | K02 CONSTANT-FIELD | MISSED | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **SYMPTOM** |
| CL-25 | K09 RULED-NOT-BUILT | CAUGHT | CAP.reconcile AMBER (0); REPLAY.OPP-2026-09-02-1 AMBER (0); REPLAY.OPP-2026-09-02-2 AMBER (0) | **CAUGHT** |
| CL-26 | K07 WRITTEN-NEVER-READ | CAUGHT | — | **CLASS-CAUGHT** |
| CL-27 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-28 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-29 | K00:design — | — | — | **NOT-A-STORE** |
| CL-30 | K05 TWO-OWNERS-DISAGREE | CAUGHT | — | **CLASS-CAUGHT** |
| CL-31 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-32 | K00:design — | — | — | **NOT-A-STORE** |
| CL-33 | K00:design — | — | — | **NOT-A-STORE** |
| CL-34 | K00:design — | — | H35a.scope AMBER (governance); item5.cell_predictions AMBER (cell_prediction) | **NOT-A-STORE** |
| CL-35 | K00:design — | — | — | **NOT-A-STORE** |
| CL-36 | K06 RECORD-CANNOT-REPLAY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-37 | K05 TWO-OWNERS-DISAGREE | CAUGHT | CAP.G8.adaptive_apex/health/data_need.py AMBER (need); cost.drift AMBER (need); Q34.C1 RED (flips) | **CAUGHT** |
| CL-38 | K08 OVERCOUNTED-SERIES | MISSED | — | **MISSED** |
| CL-39 | K01 GATE-CANNOT-REJECT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-40 | K07 WRITTEN-NEVER-READ | CAUGHT | — | **CLASS-CAUGHT** |
| CL-41 | K00:design — | — | — | **NOT-A-STORE** |
| CL-42 | K03 BUILT-NOT-CALLED | CAUGHT | — | **CLASS-CAUGHT** |
| CL-43 | K06 RECORD-CANNOT-REPLAY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-44 | K00:design — | — | — | **NOT-A-STORE** |
| CL-45 | K09 RULED-NOT-BUILT | CAUGHT | CAP.G5.instrument_universe AMBER (rs); CAP.G5.hunt_config AMBER (rs); CAP.G5.market_cache AMBER (rs) | **CAUGHT** |
| CL-46 | K00:design — | — | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** |
| CL-47 | K05 TWO-OWNERS-DISAGREE | CAUGHT | REPLAY.OPP-2026-09-02-2 AMBER (event); REPLAY.OPP-2026-09-03-3 AMBER (event); REPLAY.OPP-2026-09-04-2 AMBER (event) | **CAUGHT** |
| CL-48 | K07 WRITTEN-NEVER-READ | CAUGHT | item5.cell_predictions AMBER (loop_state) | **CAUGHT** |
| CL-49 | K06 RECORD-CANNOT-REPLAY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-50 | K07 WRITTEN-NEVER-READ | CAUGHT | CAP.G5.instrument_universe AMBER (rs); CAP.G5.hunt_config AMBER (rs); CAP.G5.market_cache AMBER (rs) | **CAUGHT** |
| CL-51 | K03 BUILT-NOT-CALLED | CAUGHT | CAP.G8.adaptive_apex/health/allocator_learning. AMBER (with); CAP.G8.adaptive_apex/health/closure_chain.py AMBER (with); CAP.G8.adaptive_apex/health/component_implement AMBER (with) | **CAUGHT** |
| CL-52 | K03 BUILT-NOT-CALLED | CAUGHT | Q30.A1 AMBER (judge) | **CAUGHT** |
| CL-53 | K07 WRITTEN-NEVER-READ | CAUGHT | — | **CLASS-CAUGHT** |
| CL-54 | K09 RULED-NOT-BUILT | CAUGHT | — | **CLASS-CAUGHT** |
| CL-55 | K16 SLOT-NEVER-FILLED | CAUGHT | H35a.scope AMBER (register); H35a.requirements AMBER (register); item5.cell_predictions AMBER (register) | **CAUGHT** |
| CL-56 | K02 CONSTANT-FIELD | MISSED | — | **MISSED** |
| CL-57 | K00:design — | — | CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (cost); H35a.requirements AMBER (testing); cost.drift AMBER (cost) | **NOT-A-STORE** |
| CL-58 | K00:design — | — | — | **NOT-A-STORE** |
| CL-59 | K00:design — | — | ARCH.append_only.MILESTONE_LEDGER.md RED (MILESTONE_LEDGER, MILESTONE_LEDGER.md) | **NOT-A-STORE** |
| CL-60 | K06 RECORD-CANNOT-REPLAY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-61 | K10 TORN-RECORD | CAUGHT | CAP.G8.adaptive_apex/health/closure_chain.py AMBER (os); CAP.G8.adaptive_apex/prospecting/availability_v AMBER (os); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (os) | **CAUGHT** |
| CL-62 | K11 TIME-NOT-THE-DATAS | CAUGHT | cost.drift AMBER (date) | **CAUGHT** |
| CL-63 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | H35a.requirements AMBER (testing) | **CAUGHT** |
| CL-64 | K10 TORN-RECORD | CAUGHT | — | **CLASS-CAUGHT** |
| CL-65 | K00:measured — | — | — | **NOT-A-STORE** |
| CL-66 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-67 | K12 REPEAT-FAILURE-NO-MEMORY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-68 | K00:measured — | — | H35a.requirements AMBER (testing) | **NOT-A-STORE** |
| CL-69 | K06 RECORD-CANNOT-REPLAY | CAUGHT | H35a.requirements AMBER (import); item5.cell_predictions AMBER (loop_state) | **CAUGHT** |
| CL-70 | K06 RECORD-CANNOT-REPLAY | CAUGHT | item5.cell_predictions AMBER (open) | **CAUGHT** |
| CL-71 | K00:venue — | — | CAP.reconcile AMBER (reconcile) | **NOT-A-STORE** |
| CL-72 | K11 TIME-NOT-THE-DATAS | CAUGHT | cost.drift AMBER (date) | **CAUGHT** |
| CL-73 | K00:venue — | — | — | **NOT-A-STORE** |
| CL-74 | K00:design — | — | — | **NOT-A-STORE** |
| CL-75 | K00:design — | — | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** |
| CL-76 | K00:measured — | — | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **NOT-A-STORE** |
| CL-77 | K00:design — | — | item5.cell_predictions AMBER (loop_state) | **NOT-A-STORE** |
| CL-78 | K16 SLOT-NEVER-FILLED | CAUGHT | H35a.scope AMBER (register); H35a.requirements AMBER (register); item5.cell_predictions AMBER (register) | **CAUGHT** |
| CL-79 | K06 RECORD-CANNOT-REPLAY | CAUGHT | — | **CLASS-CAUGHT** |
| CL-80 | K02 CONSTANT-FIELD | MISSED | — | **MISSED** |
| CL-81 | K02 CONSTANT-FIELD | MISSED | H42.dependency_growth AMBER (tier) | **SYMPTOM** |
| CL-82 | K14 JOIN-KEY-ORPHAN | MISSED | — | **MISSED** |
| CL-83 | K11 TIME-NOT-THE-DATAS | CAUGHT | — | **CLASS-CAUGHT** |
| CL-84 | K04 STALE-INPUT | CAUGHT | CAP.G8.adaptive_apex/prospecting/availability_v AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/certified_hold AMBER (prospecting); CAP.G8.adaptive_apex/prospecting/cost_coverage. AMBER (prospecting) | **CAUGHT** |
| CL-85 | K10 TORN-RECORD | CAUGHT | — | **CLASS-CAUGHT** |
| CL-86 | K13 DAEMON-RUNS-OLD-CODE | CAUGHT | H35a.scope AMBER (governance); H35a.requirements AMBER (import, scripts) | **CAUGHT** |
| CL-87 | K15 CONSERVATION-GAP | MISSED | REPLAY.OPP-2026-09-02-2 AMBER (kc4_pool, kc4_pool.jsonl); REPLAY.OPP-2026-09-03-3 AMBER (kc4_pool, kc4_pool.jsonl); REPLAY.OPP-2026-09-04-2 AMBER (kc4_pool, kc4_pool.jsonl) | **SYMPTOM** |
| CL-88 | K05 TWO-OWNERS-DISAGREE | CAUGHT | — | **CLASS-CAUGHT** |
| CL-89 | K00:design — | — | H35a.requirements AMBER (testing); ARCH.append_only.MILESTONE_LEDGER.md RED (MILESTONE_LEDGER, MILESTONE_LEDGER.md) | **NOT-A-STORE** |
