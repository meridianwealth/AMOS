# CONTEXT FOR THE SYSTEMS TESTING ENGINEER: AMOS / Adaptive Apex, Stage-1 exit

> ## AUTHORITATIVE: what "tier 1 and tier 2 fixes" means (confirmed by Hussain, 2026-10-22; supersedes every other reading in this document)
>
> The tiers are the ones defined on each cluster in `tools/fold_clusters.py` (the `Cluster.tier` field and its comment, also stated a priori in vault `05-build/fault-build-order.md`):
>
> | Tier | Definition |
> |---|---|
> | 1 | On the money path, or the binding constraint. |
> | 2 | Frees another cluster, or is undetectable by the health estate. |
> | 3 | Everything else. |
>
> Counted from the module on 2026-10-22: 100 clusters, 13 in tier 1, 51 in tier 2, 36 in tier 3. Each cluster is a mechanism with an owner surface and the fault rows (CL ids) that name its gap; a cluster is "folded" when its rows are folded into the register. Which clusters are open or done is read with `tools/fold_clusters.py --status` and `tools/assignments.py status`; this document does not restate that, because it changes daily.
>
> **Tier 1 clusters (13):** F01-JUDGE-VALIDATION-SET, F02-GATES-THAT-CANNOT-FAIL, F03-DATA-GATE-GATES-NOTHING, F04-SHAPE-MAP-COVERAGE, F08-HUNT-BY-SHAPE, F10-LOOP-COST-INPUT, F16-PAPER-AND-FORWARD-EVIDENCE, F21-GOVERNANCE-TOOLING, F25-GOV-CITED-RULINGS, F27-FAULT-INTAKE, F73-KILL-SWITCH-MISSING-DEFAULT, F91-SESSION-ACCOUNTABILITY, F97-SCORECARD-TRUNCATED.
>
> **Tier 2 clusters (51):** F05-SPAWN-ROUTE-AND-EDGE-MAP, F06-TRIAL-REGISTRY-BLANK-SLOTS, F07-HUNT-ALLOCATOR-LEARNER, F09-LOOP-RECORD-UNTIMED, F12-ENSEMBLE-STATION, F13-BREADTH-AND-THEME, F14-VENDOR-FETCH-AND-TIME, F15-PREMIUM-AND-BUCKET-ROUTE, F17-CREATION-FEEDBACK-CIRCUIT, F19-LOOP-MAIN-REFACTOR, F20-HEALTH-ESTATE, F22-HARNESS-HYGIENE, F23-TESTING-ENGINE-LOG, F26-ORDER-RACE-CLASSIFIER, F28-LIVE-PATH-RESIDUE, F29-RESTATED-CACHES, F33-CROSS-ASSET-PANEL-OWNERS, F34-LIVENESS-SCOPE, F35-SITTING-RULING-ROUTE, F43-TRUSTED-PREFIX-UNENFORCED, F44-LEDGER-CORRECTION-MERGED, F46-REGISTER-SHAPE-UNWATCHED, F47-HELD-BOOK-SERIES-KEY, F50-PASS-CANNOT-BE-REVOKED, F52-EXECUTOR-ACCESS-DENIED, F53-MILESTONE-UNSCORED, F54-OPPORTUNITY-STAGE-MOVED, F55-WORK-ORDER-DUPLICATES-REGROW, F56-DONE-CREDITED-TO-ANY-COMMIT, F57-ISUS-RESEARCH-PROXY, F58-TRACKED-LIVE-STORES, F59-D7-CLASS-UNPROPOSED, F60-REGIME-WINDOW-UNBOUNDED, F62-BOUNDARY-OWNER-CALLERS, F63-EXECUTION-LATENCY-UNMEASURED, F64-RCL16-RETURN-UNITS, F66-ARTIFACT-RECORDS-UNGUARDED, F68-FORWARD-COST-BASIS, F69-GHOST-MATCH-UNANCHORED, F70-DATA-GAP-OPEN-ITEMS, F72-FILL-CAPTURE-UNSCHEDULED, F77-BREADTH-RECORD-UNSCHEDULED, F78-ASK-TIER-RATCHET, F81-US-EQUITY-SPREAD-POINT, F86-WORK-ORDER-RETIREMENT, F88-CREATION-E-FORM, F93-FX-CONVERSION-UNCHARGED, F95-PAPER-FX-NOTIONAL-FREE, F98-IN-PLACE-STORE-WRITES, F100-VAULT-READERS-UNPINNED, F102-FORWARD-AVERAGED-TRADING.
>
> Any other sense of "tier" below (the register's Tier column, Hussain's 2026-10-06 and 2026-09-24 rulings, the T0/T1/T2 tester ladder) is background and is NOT what "the tier 1 and tier 2 fixes" means in the task for which this document was written. The two mitigation approaches are for the case where these tier 1 and tier 2 cluster fixes do not bring the estate closer to its next milestone. Do not draw conclusions from a cluster's NAME alone; a cluster's note and rows say what it actually fixes.


Written 2026-10-22 from a read-only survey of `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` (the repo, "R:" below) and the vault `~/Documents/AMOS-vault/` ("V:" below). Nothing was run that writes; every figure was read from a saved file or parsed from a JSONL store with a throwaway read-only script. Where I could not find or verify something the text says UNVERIFIED and names what I looked at.

Provenance tags used for figures (CLAUDE.md rule R1): **[data: file]** = derived by me from the named data file on 2026-10-22; **[record: file/addendum]** = quoted from a written record; **[a priori]** = a rule the estate chose before measuring; **[mine]** = my own arithmetic on the above.

## Table of contents
1. Purpose and how to use this document
2. The milestone (Stage-1 exit) and where each done-measure stands
3. The estate end to end (map)
4. What the estate has actually produced
5. How the estate can be questioned (read-only instruments, schemas)
6. Known blind spots, known faults, what waits on Hussain; "tier 1 and tier 2"
7. Evidence rules the questions must respect
8. Glossary
9. Questions an engineer could not safely ask

---

## 1. Purpose and how to use this document

You are to draft a fixed set of questions that will be put to the estate, so that its answers show how close it is to the Stage-1 exit milestone and what blocks it. This document does not draft them. It gives you (a) the exact milestone and its seven measures, (b) a map of the estate so you can tell which component can answer which question, (c) the real instruments and stores that already answer questions (so you do not invent a new one; CLAUDE.md rule: run `tools/capability_inventory.py --check <term>` before building anything), (d) the traps: what the estate can't measure, what is stale, what is running older code than is committed, and (e) the evidence rules a good question must obey.

Two habits the estate insists on, which your questions should inherit: a question must say what answer would make it FAIL (CLAUDE.md "a gate that passes because nothing happened", V:`06-reference/strategy-run-order.md` "Three traps"); and an absence of a measurement is never a value (R4 clause c, below).

Read order if short of time: section 2, then 6, then 5.

---

## 2. The milestone

### 2.1 What it is
The current milestone is **Stage-1 exit ("Early Proof of Value")**, line `M5.stage1_exit` of the goal contract. Source: `R:data/health/goal_contract.json`, a JSON list of 5 versions; the last is version 5, dated 2026-09-11, `ratified_by` "Hussain (in session, 2026-09-11; ledger addendum 262)", `provisional: false`. Text: "CURRENT MILESTONE: Stage-1 exit (Early Proof of Value), the stage the estate is in (s40)." Also CLAUDE.md dated note 2026-09-11 ("goal contract is RATIFIED at v5 ... current milestone: Stage-1 exit per section 41").

ARCH-06 section 41 (V:`01-architecture/S41-milestones-and-exit-criteria.md`) says Stage 1 mandatory exit evidence is: principal value proposition supported; complete evidence and PRL (prediction/record/log) trail; repeatable paper outcome; precision and value-weighted recall gates; user reliance or adoption signal; continuation economics credible; plus (amendment v1.4) a scored adaptation-proposal record for the adaptation classes testable at Stage 1, per decision D7.

### 2.2 The seven done-measures (verbatim from the contract, `done_measures`)
1. principal value proposition supported (s41)
2. complete evidence and PRL trail (s41; s25 prediction-before-run)
3. repeatable paper outcome (s41)
4. precision and value-weighted recall gates passed (s41; s5 proof measures)
5. user reliance or adoption signal (s41; s42's willingness-to-rely, tested only after evidence)
6. continuation economics credible (s41)
7. scored adaptation-proposal record for the testable classes (s41 v1.4 / D7)

Negative clause (verbatim): "NOT exited by assertion: not on simulation/replay evidence alone (s27 modes), not with recall gates waived, not without the baseline comparison s42 pre-registers, not with the adaptation record missing". The contract line is `firewalled: true` (the scorer must not feed back into what it measures).

Other contract lines (same file, version 5): priority lines P1.constraints (false-pass share within cap, zero mandate incidents, evidence parameters untouched), P2.matured_alpha (matured net Sharpe lower bound, G6-2, on a control chart), P3.cost; M1.first_real_fill is completed (GBP 10 live-proven twice, addenda 163-193; probe record `R:data/tester/probe_gbp10_result.json` dated 2026-09-03); M2.100k, M3.living_book, M4.multi_user are future milestones, drafted but `ratified: false` for M2 in the printed version. Transition lines T1.paper_to_live and T2.single_to_multi are "in progress". I did not read the M3/M4 text in full: UNVERIFIED beyond what is above.

### 2.3 How each measure is read (MET / NOT_MET / UNMEASURED)
Source: `R:adaptive_apex/health/milestone_score.py` (docstring, F53 / CL-154) and `R:scripts/score_milestone.py`. Do not run the script (it writes history).

- **MET**: a declared criterion is satisfied on admissible evidence.
- **NOT_MET**: a criterion was evaluated on admissible evidence and failed.
- **UNMEASURED**: anything else, always with a reason class: NO_INSTRUMENT, NO_RECORD, BELOW_FLOOR, AWAITING_HORIZON, NO_OCCASION, STALE, POSTDATES_RUN, READER_ERROR. "UNMEASURED never converts to NOT_MET and never counts" (R4 clause c). The scorer prints no tally ("N of 7") by design; the milestone line is words, "exit evidence COMPLETE or INCOMPLETE". Shelf life of a reading is 90 days (`SHELF_LIFE_DAYS`, chosen a priori by the author, self-resolved and provisional, per the docstring R-F53-2).
- The criteria for measures 2, 3 and 7 are R-F53-3, *self-resolved and PROVISIONAL until Hussain confirms* (docstring). Measure 4's criterion is milestone 14's own. Measures 1, 5, 6 have NO criterion because ARCH-06 section 42 makes the success criteria the owner's pre-registration and none exists.
- The score does not declare the stage exited. **That is Hussain's act** (docstring: "Declare the stage exited — that is Hussain's (§41's evidence, his act)").
- Honest limit: the history store is shadow, read by no decision path; the nightly receipt is `HC.milestone.stage_exit` (shadow).

### 2.4 Where each measure stands (newest saved score, run_on 2026-10-22)
Source: last row of `R:data/health/milestone_scores.jsonl` (14 rows, first run_on 2026-10-09; I parsed row states for the last 6 days and they are unchanged: only measure 4 NOT_MET, the rest UNMEASURED). `contract_version` 5, `criteria_version` 1, `exit_evidence_complete: false`.

| # | Measure | State | Reason | Detail (verbatim/condensed from the row) |
|---|---|---|---|---|
| 1 | principal value proposition supported | UNMEASURED | NO_INSTRUMENT | "no §42 comparison record exists: nothing compares estate-assisted decisions with the current process, no-action and a simple baseline" |
| 2 | complete evidence and PRL trail | UNMEASURED | AWAITING_HORIZON | mode REPLAY. "replay half admissible: 20783 resolved, every one registered before its run; paper half awaits its first g3 horizon — furthest paper strategy S-BG-0238 at 31 of 63 periods". Criterion: 0 resolved creation predictions without a prior registration and every paper strategy past the 63-period g3 horizon resolved, at least one. Sources: `data/loop_state/bg_predictions.jsonl`, `data/tester/telemetry.jsonl`, `data/forward/g3_resolutions.jsonl` |
| 3 | repeatable paper outcome | UNMEASURED | BELOW_FLOOR | mode PAPER. "largest pooled paper n is 4 of 30 (stretch_reversion\|ibkr); below the floor the gate cannot evaluate". Criterion: a family+venue pool with pooled paper n >= 30 (T-R3, pooled per T-R12) holding a strategy promoted past T1 by the full gate (T-R7). Source `data/tester/t2_status.json` |
| 4 | precision and value-weighted recall gates passed | **NOT_MET** | FAILED | mode SIMULATION, as_of **2026-08-08**. "gate run 2026-08-08 did not pass: PER-SCENARIO FLOOR: 2 scenario(s) below 60% — §46.5 — E2-3, E2-4; effective N 35.0 < 80 — §46.2 (planning ICC 0.4)". Source `artifacts/gate/m14_gate_run_2026-08-08.json`. Criterion: the section 46 gate scorer's verdict passed against a >= 300-labelled-positive ground truth (V:`05-build/milestone-plan.md` M14, line 951) |
| 5 | user reliance or adoption signal | UNMEASURED | NO_INSTRUMENT | "no §42 reliance record exists; §42 orders it tested only after evidence is available" |
| 6 | continuation economics credible | UNMEASURED | NO_INSTRUMENT | "no programme-level record compares improvement with implementation, complexity and governance cost" |
| 7 | scored adaptation-proposal record | UNMEASURED | AWAITING_HORIZON | mode SHADOW, as_of 2026-10-21. "'Regime thresholds, volatility-conditioned sizing, signal decay': 4 raised, none scored yet; 'Universe and eligibility responses': 1 scored". Criterion: at least one scored proposal in each D7 Stage-1 class. Sources `data/loop_state/bg_regime_proposals.jsonl`, `data/loop_state/bg_proposals.jsonl` |

Derived observations [mine]: (i) no measure is MET; six of seven are not failing but unmeasured, one (4) is a real, dated failure. (ii) Measure 4's evidence is dated 2026-08-08; with the 90-day shelf life it would turn STALE around 2026-11-06 (08 Aug + 90 days) [mine; I did not confirm that the reader applies shelf life to this particular reader; read `read_stage1_gate`, `milestone_score.py` line 410, before relying on it]. (iii) Measures 1, 5, 6 have no instrument at all: asking the estate for them returns nothing; they need the owner's section 42 pre-registration first. (iv) A MET on measure 3 or 7 resting on non-PAPER evidence cannot satisfy the negative clause (modes list in `milestone_score.py`: SIMULATION, REPLAY, SHADOW, PAPER, MICRO_LIVE, CONTROLLED, SCALED; at least one MET must rest on PAPER or better).

The repo's own prior verdict, ledger addendum 288, "0 of 7 met", was cited to "chat evidence" with no per-measure record; the scorer replaced it (milestone_score.py docstring).

---

## 3. The estate end to end

### 3.1 Governing documents, rules and layout
- ARCH-06 v1.6 governs; "where the code and the architecture disagree, the code changes; where the architecture is silent, existing behaviour stands" (CLAUDE.md). Sections live in V:`01-architecture/S01..S51`.
- AMOS is **Sharia-SCREENED, not Sharia-compliant**. "Compliant" may not be asserted outside engineering until G1-CERT (`adaptive_apex/compliance/g1_cert.py`). Whether a Sharia decision is ratified is read from the dated ledger entry, never a vault note.
- `MILESTONE_LEDGER.md` is append-only, numbered addenda (last read: addendum 845, line ~88489). `STRATEGY_HISTORY.md` records what each strategy measured. `legend/` is archived: never touched. `meridian-reference/` is never edited or imported.
- Governance gates (V:`01-architecture/S43-governance-gates.md`): G1 Sharia methodology and scope (redefined 2026-07-30: a screening record per instrument), G1-CERT (claim-triggered), G2 security/data/evidence/clean release, G3 Stage-1 experiment and reporting, G4 micro-live/controlled mode, G5 capital or external exposure (non-zero capital), G6 scale increase (confers A4); G6 has four requirements G6-1 capital retention (necessary, not evidence of edge), **G6-2 realised edge**, G6-3 live readiness, G6-4 adaptation calibration (details in section 7).

### 3.2 The standing loops
Source: `R:scripts/daemon_manager.py`, dict `LOOPS` (line 73 onward). Registration there IS the alarm (`alerts/rules.py daemons_down` raises P0 for any member whose pid is gone). Twelve entries:

| name | script | cadence | what it does |
|---|---|---|---|
| creation | `scripts/loop_background.py` | continuous | The creation loop ("background" sweep): for each (instrument, interval, family) cell it gates data, runs a pilot, screens, spawns strategies, runs the judge, registers trials, writes passes and failures |
| tester | `scripts/loop_tester.py` | 3600 s | The testing loop: intake of passed strategies, T0 parity, T1 paper, T2 status; writes the scorecard-derived stores |
| fabric | `scripts/loop_fabric.py` | 3600 s | Prospecting: universe snapshots, targeting table, frontier, fabric ledger, return router |
| cost_sensitivity | `scripts/cost_sensitivity_weekly.py` | weekly | Cost counterfactual measurement |
| venue_fees | `scripts/venue_fee_measure.py` | daily | Measured venue fees vs the registry (COST DRIFT line) |
| executor | `scripts/loop_executor.py` | 5 s | Executes SIGNED operational commands from the run room |
| alerts | `scripts/loop_alerts.py` | 60 s | Telegram notifier; decides delivery only |
| regime | `scripts/regime_loop.py` | own loop | Per-asset live regime calls |
| cross_asset | `scripts/cross_asset_loop.py` | own loop | Joint cross-asset regime view |
| fill_capture | `scripts/capture_venue_telemetry.py` | 3600 s | Read-only capture of venue fills |
| kappa_collector | `scripts/measure_kraken_kappa.py` | daily | Public Kraken tape, 30 minute collection |
| probe_weekly | `scripts/weekly_probe.py` | weekly | Weekly GBP 10 probe: preflight plus validate-only order; a live round trip goes out ONLY if `data/governance/probe_authorisation.json` is armed by a person |

Also: the nightly health runner (`scripts/run_full_assurance.py`, not in LOOPS as read; UNVERIFIED how it is scheduled; CLAUDE.md says a scheduled elevated task "AMOS Loop Manager" runs `ensure`).

### 3.3 The pipeline, stage by stage
Per V:`06-reference/strategy-run-order.md` and `R:amos_testing_loop_v3.yaml`:

0. **Specify** (stage 0): Strategy Intake Feasibility Checklist section E (`R:Strategy-Intake-Feasibility-Checklist.md`): trigger, exit, horizon, warm-up, sizing, benchmark, candidate and sweep; written BEFORE data is examined; the candidate is pre-registered as the classic or cited parameterisation, never the grid's best.
1. **Universe and prospecting**: instruments enter the traded/hunted universe via `config/instrument_universe.yaml` (hand file, senior) plus machine files under `data/prospecting/` (e.g. `instrument_universe_discovered.yaml`, dated `universe_u-YYYY-MM-DD.json` snapshots). Screens decide admission, fail-closed (ledger addendum 229). Sharia screening: `adaptive_apex/compliance/` (`crypto_screening.py`: Group A spot-route, Group B research-only).
2. **Hypothesis / spawn**: `adaptive_apex/research/spawn.py`, `shape_family_map.py`, `creation_route.py` (route is a required keyword; routes OPEN/SHUT/UNRULED), `family_mechanism.py`. Strategies are named `S-BG-<n>` (BG = background loop). A strategy is spawned from a "shape" and filed under a family.
3. **Data gate** (station 1): `research/data_gate.py`, `creation_gate.py`, `gate_authority.py` (`config/data_gate_checks.yaml`: a check gates only with evidence, else it records). A cell that cannot be run is "parked" with a route (`data/loop_state/bg_parked.jsonl`; open items folded in `bg_data_gap_state.json`; print with `tools/data_gaps.py`).
4. **Pilot** (`research/pilot_test.py`) then **screen** (`research/screening_stage.py`, `screen_core.py`, `edge_screen.py`): outcomes in `bg_progress.jsonl` such as "pilot: killed", "pilot: refused", "screen: absent".
5. **The judge** (`research/judge.py`, loop entry `scripts/loop_background.py judge_survivor`): "five gates in fixed order, one score, one verdict". g1 = `robustness_gate` with eight pass/fail doors: sample_sufficiency (the MinTRL door: enough data to tell the Sharpe from zero), parameter_plateau, regime_lag, drawdown_envelope, cost_speed_limit, kc1_risk_gate, kc2_return_floor, kc3_fragility (field names read from `data/loop_state/bg_passes.jsonl`). KC1: net-of-cost return per max drawdown at least 1.25 times buy-and-hold (a tie fails); KC2: net return at least 50% of the comparator; KC3: remove the single largest drawdown-avoidance episode and KC1 must still hold; KC4: multiple-comparisons haircut (the KC1 margin must survive deflation for every idea tried; implemented with Hansen's SPA test, `research/hansen_spa.py`, and a cross-rule door `cross_rule_door.py`; rows carry `kc4_spa_p`, `kc4_pass`, `kc4_cross_rule`); KC5: cross-asset majority (`research/cross_asset_validation.py`; marked Phase 2 in STRATEGY_HISTORY; whether it gates in the current judge: UNVERIFIED). g2 = creation score = the deflated Sharpe ratio (`research/deflated_sharpe.py`, `creation_score.py`) , the only gate that scores; g3 = predicted retention OOS/IS, RECORDED not gated because its threshold is unruled; g4 = tail correlation to the held book, recorded not gated; g5 = annotation of historical fade (`judge.py` docstring). Source for KC definitions: `R:STRATEGY_HISTORY.md` lines 206-214.
   - **Holdout discipline** (`research/holdout.py`, `holdout_reservation.py`, `holdout_discipline.py`): ledger addendum 642: "the first holdout read of a cell is the verdict of record; a later read ... can never grant a pass to a cell that failed it (it may still take one away)". `holdout_discipline.py` docstring (measured 2026-10-08): 902 of 3,200 distinct cells were judged more than once (up to 20 times) and **15 of the 23 final-pass rows are from re-read cells**; this affects how to read the 23 passes (section 4).
   - **Station** (new, addendum 843, 2026-10-20): the judge now judges ONE averaged position of the merged ensemble members (`research/spec_ensemble.py`, `station_doors.py`); a station pass is HELD at forward intake ("WAITS ON AVERAGED TRADING", `testing/forward_holds.py`) because the forward stage trades one grid point as a 0/1 signal (fault CL-348, now in research note `R-F102-forward-averaged-trading.md`, pre-registered only).
6. **Pass and registration**: a final pass is a row in `data/loop_state/bg_passes.jsonl`; the strategy enters the testing loop's registry (`data/tester/registry.jsonl`, with `t0_frozen.jsonl` freezing params and spec hash). Trials are registered write-ahead in `data/trials/kc4_pool.jsonl` (the KC4 trial pool; hold-out batches `holdout_reservations.jsonl`).
7. **Tester ladder** (`adaptive_apex/testing/`; spec `amos_testing_loop_v3.yaml`, overlay v4):
   - **T0 shadow / parity**: verify the strategy COMPUTES correctly live; signals must match the frozen spec bar for bar; "earns nothing — parity is a correctness check, not a track record" (spec). Code `testing/t0_parity.py`, store `data/tester/t0_parity.jsonl`.
   - **T1 paper**: "Pessimistic-fill paper trading": cross the spread, pay taker fees, partial fills against visible depth; fills may only be worse than optimistic (T-R1). First stage that earns forward evidence, at a paper exchange rate of 0.5 of live (T-R8). Code `testing/t1_paper.py`; state `data/tester/t1_state.jsonl`; telemetry `data/tester/telemetry.jsonl`. T1 exit requires trade count within expectation, paper shortfall inside the cost dial, and the T-R3 precision target (a 30-observation floor).
   - **T2 live pilot** at measurement size (smallest venue-permitted size; modelled impact under 10% of the cost dial, T-R4); a paper twin runs in parallel; shortfall = live minus twin. Code `testing/t2_live_gate.py`, `promotion_judge.py`, `evidence_sizing.py`; status `data/tester/t2_status.json`. The real-money gate sits in front; ladder runs "to T1 only" until the Sharia authority is appointed per the spec's own words (spec dated 2026-08-28; whether that still holds: UNVERIFIED, check ledger).
   - **T3 sized live**: not reached.
8. **Live path** (`adaptive_apex/run_live_loop.py`, `runtime/live_bot.py`, `live_lifecycle.py`): order journal write-ahead (`runtime/order_event_log.py`, store path `data/live/order_events.jsonl`); venue refusal classification (`execution/venue_errors.py`), submit resolution by client id (`runtime/submit_resolution.py`), account sync (`runtime/account_sync.py`), venue guard and dead-man switch (`runtime/venue_guard.py`), one runner per venue account (`runtime/account_lock.py`; lock file `data/live/locks/live-kraken.lock`), **kill switch** (`runtime/kill_switch.py`; file `data/kill_switch.json`, currently `{"enabled": true}`; a missing global file reads STOPPED; a written `false` halts at once; CL-230/268). Short fill handling: `live_lifecycle.on_entry_short` (R-F28-1). Venues: Kraken (crypto) and IBKR (equities, FX, metals; the account is a CASH account, GBP base, per amos-assistant 2026-10-20 in `R:research/R-ASSISTANT-PRESENTATION-LIST.md`).
9. **Cost**: single source `execution/cost_registry.py`, bitemporal, "no default, no nearest match, no silent zero" (an unregistered instrument raises `CostScheduleAbsent`). Read the registry, not the figures in CLAUDE.md, which are dated and partly superseded (CLAUDE.md itself warns of this at its 2026-10-09 note).

### 3.4 The paper book
15 strategies are in the tester registry (`data/tester/registry.jsonl`, 15 rows) [data]: 14 creation passes plus `BH-ISUS-001`, a buy-and-hold baseline on ISUS (UNVERIFIED as to what "BH" stands for; the id pattern and its t2 budget text support a baseline reading). T2 status 2026-10-22: 10 `HOLDING_AT_T1`, 5 `REFUSED` [data: `data/tester/t2_status.json`]. The refusals are "cost dial ABSENT: no cost schedule for '009150.KO' / 'DPLM.LSE' / 'MCK.US' / 'PSO.US' / 'ABBN.SW' on any venue" (S-BG-10385, 12567, 14325, 15164, 8878). Three holding rows have "cost at the DEPLOYED size UNMEASURED" (ISUS no cached daily series; S-BG-7900/7903 "series REFUSED: a one-day 10x move (unit seam) on 2025-05-02"). Book-level: the IBKR venue book reads UNMEASURED because the fill capture has a HOLE (R-F72-3) from epoch to 2026-10-13. Limits `capital_gbp` 10000, `loss_limit` 0.3, `hard_stop_gbp` 3000 (t2_status framework block, effective_from 2026-10-09).

### 3.5 The health estate ("the checker")
- Governing spec: `R:amos_health_checker_v10.yaml` (v7/v8/v9 superseded, kept). The build document is DERIVED (`tools/gen_health_build_md.py`).
- Nightly: `scripts/run_full_assurance.py`; report `R:data/health/full_assurance_report.txt` (the `GRADED FROM:` line says what ran). Eight checker domains graded in words, never a number (by ruling H19): CORRECT, ALIVE, GROUNDED, PRODUCTIVE, ARCHITECTURE, DOUBLE_LOOP, HARMONY, CAPABILITY. Tonight (2026-10-22): CORRECT failing; ALIVE watch; GROUNDED failing; PRODUCTIVE watch; ARCHITECTURE watch; DOUBLE_LOOP watch; HARMONY fine; CAPABILITY watch. "per-domain green shares ... REPORTING ONLY" (e.g. Harness itself 21.6%, Judge gates 1-5 50.0%, Feed verification 42.9%, Data gate 60.0%) [record: that file].
- Receipts go to the harness ledger `data/health/harness_ledger.jsonl` (30,595 rows; fields checker, component_no, finding_id, outcome, question_id, run_on, seed, detail). Findings `data/health/findings.jsonl` (891 rows), work orders `data/health/work_orders.jsonl`, closure chain `closure_chain.jsonl`.
- **Shadow vs alarm**: a question runs in SHADOW unless the detector gate (`adaptive_apex/health/detector_changes.py`, the DETECTOR GATE table) has adopted it with evidence; a shadow question cannot alarm. **Authority gate** (`health/authority_gate.py`): a RED acts as RED only from a suite that has earned it (H12); tonight "effective RED 0; RED downgraded to AMBER 4". The **freeze board** (`data/health/freeze_board.json`, `health/freeze_board.py`) is the one reader the three loops call at their gates; an empty board is the ruled state while no suite holds RED_TRIGGER (CLAUDE.md 2026-10-03 note).
- **Fault log and benchmark**: faults are rows CL-nn in the vault fault log, logged ONLY via `tools/log_fault.py`; each has a class K01..K18 in `adaptive_apex/health/benchmark.py` `CLASSES` (K01 GATE-CANNOT-REJECT, K02 CONSTANT-FIELD, K03 BUILT-NOT-CALLED, K04 STALE-INPUT, K05 TWO-OWNERS-DISAGREE, K06 RECORD-CANNOT-REPLAY, K07 WRITTEN-NEVER-READ, K08 OVERCOUNTED-SERIES, K09 RULED-NOT-BUILT, K10 TORN-RECORD, K11 TIME-NOT-THE-DATAS, K12 REPEAT-FAILURE-NO-MEMORY, K13 DAEMON-RUNS-OLD-CODE, K14 JOIN-KEY-ORPHAN, K15 CONSERVATION-GAP, K16 SLOT-NEVER-FILLED, K17 DESIGN-ITEM-ABSENT, K18 STAGES-IN-ONE-FUNCTION; K00 = not plantable). The benchmark (`scripts/run_health_benchmark.py`) plants a fresh fault per class in a copy of the estate, runs the REAL nightly, and grades MISSED / NOTICED / INDISCRIMINATE / SHADOW / CAUGHT. The newest saved benchmark row is dated around 2026-10-04 (head ece0ecc, fresh seed 20261004; `R:artifacts/health_benchmark/history.jsonl`, 25 rows); its last two rows caught 0 of 1 and 1 of 2 planted [data]. So **the benchmark's evidence is about 18 days old** as of 2026-10-22 and I could not verify a newer one.
- **Alerts** (`adaptive_apex/alerts/`): decide DELIVERY only (tier P0/P1/P2, channel, repeat, ack, mute); Telegram only by ruling; unconfigured it records and sends nothing; the outbox `data/alerts/outbox.jsonl` (518 rows) is the record. An "ASK" tier lets Hussain query the estate from his phone (`alerts/ask.py`, read-only Claude run). `data/alerts/ask_rung.json` currently reads rung COMMANDS: "plant(s) GREEN in the window: dialogue.buried — the tier stands down until a full clean window" [data].

### 3.6 Release model (what is committed is not necessarily what runs)
Per CL-244 (ledger addenda 717, 786-789, 835): loops run from a frozen, non-git export under `C:/dev/AdaptiveApex/releases/<id>` with `data/` and `artifacts/` junctioned to the live tree. `R:data/governance/releases.json` [data]: `current` = `r20261017-556c49d`, adopted by Hussain 2026-10-19 ("R-CL244-10 go now, 2026-10-18"). `ls releases/` shows also `r20261017-3ced892`, `r20261020-0f2d6e1`, `r20261020-2cda514`, and `current`. The current release's commit (556c49d) is dated 2026-10-17 18:07; **HEAD (9141f0d) is 148 commits later** (`git rev-list --count 556c49d..HEAD`, 2026-10-22). Release r20261020-0f2d6e1 was built but NOT adopted (assistant list 2026-10-20: suite gate FAIL on 9 environmental failures; MC-gate clause FAIL, 48 failures, 18 own-verdict REDs unresolved; decision queued for Hussain). Any code merged in the last five days is therefore not what the loops run. Rows in telemetry/proxy stores carry a `release` field that tells you which code made them (e.g. `t1_state.jsonl` rows carry `"release": "r20261017-556c49d"`).

The working tree is also dirty with other sessions' work (git status at start shows many modified files and untracked data/plants/*); assume concurrent sessions.

---

## 4. What the estate has actually produced

All numbers below are [data] from files read on 2026-10-22 unless stated. Counts are of ROWS, which can over-count (see K08 OVERCOUNTED-SERIES and the re-read caveat).

### 4.1 Creation (backtest judge)
- `data/loop_state/bg_progress.jsonl`: 372,895 rows (one per cell outcome). Outcome families: gate 138,058; no data 103,411; toll gate 84,637; infeasible window ex ante 15,555; vendor-blocked 15,121; judged 5,930; pilot 5,271; screen 4,178; seeded 539; holdout discipline 195. Within the judged/pilot/screen rows: `judged: FAILED` 5,892; `judged: PASSED FINAL PASS` 23; `judged: PASSED` 14 (a pass at a stage short of final: UNVERIFIED exact meaning); `judged: CANNOT_EVALUATE` 1; `screen: absent` 4,178; `pilot: killed` 3,618; `pilot: refused` 1,653.
- **23 final passes**, `data/loop_state/bg_passes.jsonl` (23 rows, dates 2026-08-28 to 2026-10-02; the newest is S-BG-18767 on 2026-10-02). The funnel monitor says last pass 2026-10-02, **0 passes in the last 7 days, 27 judged in that window, state STARVING**, failing doors in the window: kc3_fragility 26, sample_sufficiency 25, kc1_risk_gate 24; toll gate killed 1% of the last 3,000 cells [data: last row of `data/health/funnel_history.jsonl`, day 2026-10-22, written by `adaptive_apex/health/creation_funnel.py`].
- `data/loop_state/bg_failures.jsonl`: 5,488 judged-failed rows (fields batch_id, strategy_id, family, instrument, interval, run_on, g1_state, g1_doors, g1_door_values, kc1_ratio, kc1_benchmark_met, kc4_spa_p, kc4_pass, kc4_cross_rule, g2_creation_score, g3..., judgement, final_pass).
- The highest strategy id seen is S-BG-20313 (2026-10-22). I did not establish how many strategies were SPAWNED in total; ids are not dense (UNVERIFIED).
- KC4 pool (`data/trials/kc4_pool.jsonl`): 172,247 event rows (events like RESOLVED; fields event, trial_id, date, trial_type, strategy_id, family, instrument_bar_size, regime_label, cluster_id, held_out_batch_id, result_summary, basis, retrospective). Rows are events, not distinct trials.
- Parked/data-gap: `bg_parked.jsonl` 72,570 rows; a ledger note (addendum 695) says 4,654 parked cells at that time, 119 MORE_HISTORY cells on 35 instruments (see `tools/data_gaps.py`).
- Cell predictions (nightly line, 2026-10-22): registered 20,890, resolved 20,832, open 58; "skill vs pool — stage +0.376 (n=20638), kc4 +0.193 (n=2533), g1 -0.015 (n=2533)". Skill is measured against a pool baseline; g1 skill negative means the loop's own prior about door-1 outcomes was no better than baseline [record: report; interpretation mine, check `research/cell_prediction.py`].
- Of the 23 passes, 15 came from re-read cells as measured on 2026-10-08 (above); whether the forward stage has since been fed only first-read passes: UNVERIFIED.

### 4.2 Registry and paper
- Tester registry: 15 strategies (14 creation passes + BH-ISUS-001), `data/tester/registry.jsonl`. So 14 of the 23 passes reached the tester; why 9 did not: UNVERIFIED (look at `data/forward/processed.jsonl`, `intake` code, `forward_holds.py`, `settled_parks.jsonl`).
- T0 parity: 410 rows in `t0_parity.jsonl`.
- T1/T2 states: 10 HOLDING_AT_T1, 5 REFUSED; T1 pooled n toward the 30 floor per strategy: [4, 4, 2, 2, 1, 1, 0] (funnel history 2026-10-22, field `t1_n_toward_30_floor`); largest pooled n 4 of 30 (score row).
- **Paper trades.** Summing `trades_this_step` over `data/tester/t1_state.jsonl` (13,538 rows, last_date 2026-09-01 to 2026-10-22, 15 strategies) gives **22** [mine; the meaning of `trades_this_step` as "closed trades" versus "fills" is UNVERIFIED]. Per strategy 0 to 2 each. Earlier records: CLAUDE.md (2026-09-23): "six trades in twenty-two days"; ledger addendum around line 69420 (about 2026-10-05): "13 trades in total, across 10 days, ever; most recent on 2026-10-02" and "21.4 trades a strategy-year against a 30-observation floor is about 1.4 years per verdict" (ledger line 69910, UNVERIFIED date of that addendum). The binding constraint on the milestone is repeated in CLAUDE.md: "the binding constraint is not cost at all — the paper book produced six trades in twenty-two days".
- Evidence sizing, 2026-10-22: 1 NO_EVIDENCE, 2 SIZED, 7 UNSIZED_BELOW_FLOOR; "every bet <= 0.124x full Kelly"; PROVISIONAL (report line).
- Proxy fidelity: `data/tester/proxy_fidelity.jsonl` (22 rows): replays the paper engine on both the research series and the trade-route series; shadow.

### 4.3 Live
- Real-money history: M1 first real fill is done; two GBP 10 BTC round trips proven (probe result 2026-09-03: buy 0.00016725 BTC at 59789.4, sell at 59842.6, net round trip 151.2 bps vs model 160.0 [record: `data/tester/probe_gbp10_result.json`]).
- Weekly probe: rows 2026-10-17 and 2026-10-20 both `UNARMED`, validate-only VALIDATED_NOT_SUBMITTED (`data/tester/probe_runs.jsonl`). No live order has been placed by the estate outside probes as far as I can see.
- `data/live/order_events.jsonl` does not exist (`data/live/execution_delay.json` as_of 2026-10-12: journal `exists: false`, `rows: 0`; both venues "WAITS_ON_EXECUTION"). No order has ever been journaled on this path. Therefore ANY question about live fills, delay, shortfall, or venue refusal handling returns UNMEASURED.
- Kill switch file `{"enabled": true}` (not fired). `data/live_state.json` shows lifecycle FLAT on BTC-USD saved at an old timestamp (saved_ts 1777650694, which is around 2026-05; UNVERIFIED conversion).
- The IBKR account is cash, GBP, 4,987.67 GBP (assistant list 2026-10-20). A "proof is one small real US buy" is queued for the AutoFX question (addendum 844); not done as of the last record I read.

---

## 5. How the estate can be questioned

### 5.1 Rules for a safe read-only session
- Do NOT run: `tools/done_index.py` (about 16 minutes, per memory note; its `--emit` writes), `scripts/score_milestone.py` (appends history), the test suite, `tools/register_order.py --write`, `tools/breadth.py ... --write`, `tools/judgement_record.py --reconstruct --write`, `tools/log_fault.py --write`, `tools/rulings_tickets.py --applied`, `tools/data_gaps.py --draft DIR`, any `scripts/mc_*`, any loop script.
- Read-only means reading the stores directly (JSON/JSONL) and tools run WITHOUT their write flags. Stores are appended while you read: parse tolerant of a half-written last line (I used `try/except` per line).
- Never print `.env` or secrets. Never read `data/` through git operations that rewind it (CLAUDE.md CL-167 rule: no `git stash --all`, `git clean -x`, no checkout/reset that rewinds ignored stores).

### 5.2 Instruments (what each can answer)
| Instrument | Answers | Cannot answer | Safe? |
|---|---|---|---|
| `tools/capability_inventory.py --check <term>` (`--json`, `--guards`, `--data`) | does a capability exist; GENERATED from `adaptive_apex/`, `scripts/`, `tools/` | whether it works or is wired | read-only (per its argparse; not run) |
| `tools/register.py` filters `--owner --startable --workstream --milestone --tier` | what is outstanding, owned by Hussain, startable | whether a DONE row's claim is true | read-only |
| `tools/id_namespace.py --check <id>` (also `--report`, `--spaces`) | what an id (CL-n, CPB-n, REG-n, row id) means and which row owns it | content of the fault | read-only |
| `tools/done_index.py` | what is BUILT, verified against git | quick answers | slow (~16 min); `--emit` writes; do not run |
| `tools/rulings_tickets.py` | open rulings given by Hussain from his phone, verbatim | | `--applied/--reversed` write; plain listing read-only |
| `tools/register_order.py --freed` (no `--write`) | rows reading BLOCKED whose blockers all finished | undeclared blockers | read-only without `--write` |
| `tools/fold_clusters.py` (`--waves`, `--status`, `--tier`, `--cluster`) | the fault clusters, their tiers, open vs done | | read-only; it has ledger-reading cost |
| `tools/data_gaps.py --as-of D` | per missing input: what is missing, cost, route | | read-only without `--draft` |
| `tools/breadth.py coverage` / `admit` | which return sources are reachable; breadth admission | | read-only; `record --write` writes |
| `tools/judgement_record.py` (no `--write`) | judged/failed counts reconstructed from the run journal | | read-only without `--write` |
| `scripts/check_claim.py "<claim>"` | routes a claim through R4's first six steps | | read-only (I did not run it) |
| `tools/sectiongraph.py "$HOME/Documents/AMOS-vault" backlinks <N>` | what cites ARCH-06 section N (MANDATORY for such questions per CLAUDE.md; do not use grep) | | read-only |
| `scripts/measure_*` (e.g. `measure_strategy_metrics.py`, `measure_execution_delay.py`) | recompute a measurement | | many write a store; treat as unsafe unless the docstring says otherwise |

### 5.3 Stores and their schemas (field names read from the last row)
All paths under `R:`.

| Store | Rows (2026-10-22) | Fields / content | Freshness |
|---|---|---|---|
| `data/loop_state/bg_progress.jsonl` | 372,895 | `cell`, `outcome`, and on newer rows `t`, `run_id`, `seq`, `refusal`, `tier`, `family`, `data_as_of`, `strategy_id`, `batch_id` (only 94,872 rows carry `t`; older rows have just cell+outcome) | live (last 2026-10-22T10:28Z) |
| `data/loop_state/bg_passes.jsonl` | 23 | batch_id, strategy_id, family, instrument, run_on, g1_state, g1_doors{8 doors}, kc1_ratio, kc1_benchmark_met, kc4_spa_p, kc4_pass, g2_creation_score, g3, judgement, final_pass, effective_trials, holdout_note, screening_note | last 2026-10-02 |
| `data/loop_state/bg_failures.jsonl` | 5,488 | same as passes plus g1_door_values, g1_retired_door_values, regime_lag_shadow, kc4_cross_rule(_note), g2_role, g3_in_sample/out_of_sample/reason, interval | live |
| `data/loop_state/bg_predictions.jsonl` | 42,029 | kind (fitted / registered / resolved / campaign), seq, ref_seq, cell, run_on, tick, outcome, stage_actual, g1_actual, kc4_p, kc4_actual, scored, scores, classes, registered_before_run | live |
| `data/loop_state/bg_parked.jsonl` | 72,570 | cell, check, family, gap, instrument, interval, kind, measured, route, run_on, shortfall, shortfall_unit, state | live |
| `data/loop_state/bg_proposals.jsonl`, `bg_regime_proposals.jsonl` | 95, 6 | adaptation proposals (D7 classes) | live |
| `data/trials/kc4_pool.jsonl` | 172,247 | see 4.1 | live |
| `data/tester/registry.jsonl` | 15 | strategy_id, family, instrument, spec_hash, scorecard_status, verified_on, source_batch | 2026-10-03 write |
| `data/tester/t0_frozen.jsonl` | 15 | strategy_id, family, instrument, params, spec_hash | 2026-10-03 |
| `data/tester/t0_parity.jsonl` | 410 | strategy_id, data_date, signal, spec_hash, verdict, flips, checked_on | 2026-10-22 08:21 |
| `data/tester/t1_state.jsonl` | 13,538 | strategy_id, held, hold_px, equity, last_date, pending, trades_this_step, bars_this_step, bar_equity, release | live |
| `data/tester/telemetry.jsonl` | 27,241 | shape ("period"), strategy_id, period_end, stage, running_score, cusum_state, dials_vs_f28, capacity_signal, counterparty_act, learning{...} | live (19 MB; do not load carelessly) |
| `data/tester/t2_status.json` | 15 strategy rows | per strategy: budget, cost, deployment, n_fills, sesoi, state, why; plus `framework` (book per venue, limits) | live |
| `data/tester/strategy_metrics.json` | | measured_on, basis, metrics, series_sources | 2026-10-17 |
| `data/tester/proxy_fidelity.jsonl` | 22 | research vs trade-route series replay | 2026-10-22 02:14 |
| `data/forward/lessons.jsonl`, `lesson_resolutions.jsonl` | 1,225; 633 | filed lessons (lesson_id, kind, cause, strategy_id) and their closure | live |
| `data/forward/fill_capture_runs.jsonl` | 334 | venue, captured_on, status, n_read, n_held_new, lookback_days, window_start, error, release | live |
| `data/backtests/<sid>/post_test.jsonl` (136 folders) | varies | benchmark_version, code_hash, cost_model_version, data_snapshot_hash, is_in_sample_only, measured, recorded_on, run_id, stated_gaps, strategy_id, window_start/end; **append-only, read the LAST row** | per strategy |
| `data/live/order_events.jsonl` | ABSENT | order-event journal, intent written before send | n/a |
| `data/health/harness_ledger.jsonl` | 30,595 | checker, component_no, finding_id, outcome, question_id, run_on, seed, detail | nightly |
| `data/health/findings.jsonl` | 891 | finding_id, lens, loop, symptom, likely_cause, evidence, fix_class, persistence, money_path, ... | nightly |
| `data/health/closure_chain.jsonl` | 816 | order_id, finding_id, state, history, reopen_count ... | nightly |
| `data/health/funnel_history.jsonl` | one row/day | creation{state, passes_in_window, judged_in_window, failing_doors, last_pass_on}, intake_admitted, parity_rows, registry_rows, t1_n_toward_30_floor, t2_states | daily |
| `data/health/milestone_scores.jsonl` | 14 | contract_version, criteria_version, readings[7], run_on | daily since 2026-10-09 |
| `data/health/full_assurance_report.txt/.json` | | the nightly words | 2026-10-22 |
| `data/alerts/outbox.jsonl` | 518 | at, data_day, key, kind, message_id, release, tier | live |
| `data/runs/runs.jsonl` | 6 | executor event rows | |
| `data/prospecting/*` | | `universe_u-<date>.json`, `targeting_table.json`, `table_k.json`, `frontier.json`, `fabric_ledger.jsonl` (80,905 rows: patch_id, stage, event, expected_value, cost_vector ...) | live |
| `data/loop_state/regime_loop_calls.jsonl` | 173,022 | recorded_at, instrument, declared_regime, information_set, labeller_version, as_of_bar, ... release | live |

Other useful sources: `MILESTONE_LEDGER.md` (read bottom-up for the last `READY FOR NEXT MILESTONE`), `STRATEGY_HISTORY.md`, `data/conviction_register.json`, `research/R-*.md` (each fold has a research note), `artifacts/health_benchmark/history.jsonl`, `artifacts/mc_*/` gate outputs.

### 5.4 Which questions each family can answer
- "How far is the milestone, measure by measure?" `milestone_scores.jsonl` last row, plus `milestone_score.py` for each reader's criterion and sources.
- "Is the creation funnel starving, at which gate?" `funnel_history.jsonl`, `bg_failures.jsonl` door fields, `bg_passes.jsonl`.
- "Is the estate learning from its predictions?" report lines CELL PREDICTIONS, LOOP LEARNING STAGES (`data/health/loop_stages.json`).
- "Do paper results have enough n?" `t2_status.json` (`n_fills`, reasons), `t1_state.jsonl`, funnel `t1_n_toward_30_floor`.
- "Is cost known for each held instrument?" `t2_status.json` cost block ("cost dial ABSENT"), `cost_registry.py`, report COST DRIFT / COST FIDELITY lines.
- "Would the health checker catch the next fault of kind Kxx?" the benchmark history (stale, see 3.5), the DETECTOR GATE table, and the report's PROTOCOL LENS.
- "Is anything frozen?" `freeze_board.json`.
- "What waits on Hussain?" `tools/register.py --owner Hussain`, `tools/rulings_tickets.py`, `research/R-ASSISTANT-PRESENTATION-LIST.md`.
- "Is a loop running, on which code?" `data/daemon` pid files (not read), `scripts/daemon_manager.py status` (it has a status command; whether it is read-only: UNVERIFIED, so prefer reading `data/governance/releases.json` and rows' `release` fields).

---

## 6. Known blind spots, known faults, and what waits on Hussain

### 6.1 "Tier 1 and tier 2 fixes": what the record says (AMBIGUOUS; flagged)
I found **three** distinct uses of "tier" and no record that defines "the tier 1 and tier 2 fixes" as such:

1. **The register's `Tier` column** (V:`05-build/open-items.md`, `Seq` table, column "Tier"). Counts [data: my parse of that table, 257 rows, 199 `DONE`, 58 live (not DONE)]: Tier 1 = 85 rows total / 14 live; Tier 2 = 119 / 29 live; Tier 3 = 53 / 15 live. Live-row owners: engineering 46, Hussain 7, research 2, external 1, other 2. The file defines the TIER column only as "how urgent a row is" (line 46); the fault-fold station 3 defines the tier a priori: **"1 = on the money path or the constraint; 2 = frees at least one register row, or undetectable by the health estate; 3 = everything else"** (V:`05-build/fault-build-order.md` line 44).
2. **The fault-cluster tier** in `R:BUILD_ORDERS.md` and `R:tools/fold_clusters.py` (`Cluster.tier`). Hussain's ruling 2026-10-06 (quoted in `fold_clusters.py` lines 1391-1392 and in BUILD_ORDERS.md line 18): **"yes so we do tier 1 and 2 first then tier 3s"**. Tier 3 is held back until no tier-1 or tier-2 cluster is left (`TIER_GATE = {3: (1, 2)}`).
3. **The testing loop's "T0/T1/T2" tiers** (section 3.3), and the **trial/hunt tiers** (known_known / known_unknown / unknown-unknown, `tier_budget`), which are unrelated.

My best reading, UNVERIFIED as the user's intent: "tier 1 and tier 2 fixes" = the register/fault-cluster work ordered by Hussain's 2026-10-06 ruling (tiers 1 and 2 first, defined by money-path/constraint and by frees-a-row/undetectable). I found nothing that says tier 1 and tier 2 are expected to "move us closer to the next milestone", and in fact the register says the binding constraint on Stage-1 evidence is paper-trade volume, which no engineering tier row directly changes (see 6.3). Ask the user to confirm which sense is meant.

**The "two mitigation approaches" the user says are being started: I could not find them in the record.** I grepped MILESTONE_LEDGER.md (through addendum 845), `BUILD_ORDERS.md`, the vault `05-build/*.md`, `research/R-ASSISTANT-PRESENTATION-LIST.md` and the newest research notes; the word "mitigation" appears only in unrelated old addenda. The newest builds that bear on the evidence-volume constraint are F12 (the ensemble "station": one averaged position, addendum 843, 2026-10-20) and its follow-up F102 (carrying the averaged position through the forward stage, pre-registered 2026-10-22, nothing built). Whether those are the "mitigations" is a guess and I did not rely on it. They are session-level work the user may have described verbally.

### 6.2 Fault log by theme and what the register says is outstanding
Live register rows (58 not-DONE of 257) that a milestone question might touch, from my parse of `open-items.md`:
- **Evidence volume and sizing (the constraint)**: `Z01 M14-EVID` (evidence sizing built; "not one strategy has the observations", blocked on "observations, not code"), `Z02 M14-E24` (scenario E2-4 fails; "more fills — NOT live trading"), `Y03 M14-E23` (E2-3 fails on one 80bp spread applied across time buckets; not dissolved), `G10 CP-PAPER-SIG` (paper step is size-blind, sequenced after Z01), `Z3 M14-BREADTH-RESTATED`.
- **Creation judge integrity** (tier 1 mostly): `L53 CR-DATA-GATE`, `L01 CR-PILOT-TRADE-UNIT`, `L02 CR-PIT-REPLAY`, `L03 CR-BOUNDARY-OWNER`, `L04 CR-BARCLOSE-OWNER`, `L09 CR-SCREEN-CORE`, `L22 CR-HUNT-BY-SHAPE`, `L28 CR-SELECTION-SHADOW` ("Four overfitting validators are built, tested and reached by nothing on the judge's path"), `L32 CR-HOLDOUT-DISCIPLINE`. Most read "OPEN — ~~BUILT~~" with named NOT-done leftovers.
- **Health estate**: `I59 HC-ZERO-TOLERANCE-RAIS` ("The estate raised 76 REDs and froze nothing; 4 of 8 checkers can never earn the authority to freeze"), `I60/I61` leftover gate and nightly read (not built), `I50 HC-GATE-CALIBRATION` (blocked on rulings), `I30 HC-PERSIST-ASK`, `I57`, `I32`, `I52`.
- **Cost / data**: `G24 CP-PROBE`, `G23 CP-RELOOK`, `G35`, `G36 HC-DQ-SLO-WIRE`, `G38 CP-PREVIEW-PENCE`, `G39 CP-PRICEABLE-SPAN`, `G40 CP-UNIVERSE-TWO-SOURCE`, `D9 HC-DQ-BTC-NOV2025` (BTC archive missing all of November 2025), `D10`, `L58 CR-DATA-ACTS`, `X17 CP-KRAKEN-TIER` (Hussain to park USD 20,000 as plain fiat).
- **Live plumbing**: `H2 CP-VENUE-IDENTITY`, `L19`, `L23` (BUILT with named leftovers).
- **Governance / Hussain's**: `X01 GOV-Q6` (ETH screening, Sharia authority), `X08 GOV-Q5`, `X09 GOV-G3`, `X10 GOV-G4`, `X11 GOV-G5`, `X12 GOV-Q2` ("Four scenarios cannot score because Apex places no orders; one needs a real fill"), `X14 GOV-Q7`.
Caveat: many "live" rows carry status "OPEN — ~~BUILT~~ ..." meaning BUILT but with leftovers; I did not verify each against code.

### 6.3 What the estate cannot currently measure (UNMEASURED items)
- Measures 1, 5, 6 of the milestone: no instrument exists (section 42 pre-registration absent).
- Live fills, execution delay, shortfall, venue refusal behaviour: journal absent; `execution_delay` verdict WAITS_ON_EXECUTION on both venues.
- The IBKR venue book (drawdown, equity): UNMEASURED because of the fill capture HOLE (R-F72-3, fault CL-280).
- Cost at deployed size for ISUS (no cached series), two unit-seam-refused series, and five instruments with no registered schedule (REFUSED).
- Spread for US names: the account has no US real-time entitlement (CL-286, Hussain's decision); quote-based US spreads cannot be sampled. Registered figures there rest on delayed quotes and bounds (CLAUDE.md F81, F82 notes).
- Net Sharpe with a lower 95% bound (G6-2): the T2 budget text for BH-ISUS-001 reads "measured 0.000592 (lower 95% bound -0.001674)" on n=30 [data: t2_status.json]. G6-2 needs a pre-registered window and registered costs; no record of a G6-2 pre-registration was found by me (UNVERIFIED).
- Whether more history would pass the MinTRL door: `research/sufficiency_attribution.py` classifies each judged row's door (NEVER / SHORT / SUFFICIENT); CLAUDE.md pointer 2026-10-07. I did not run it; its saved output location is UNVERIFIED.
- Benchmark of the checker: stale (~18 days).
- Health `PROTOCOL LENS`: PRESENT 0, FAILING 6, UNEXERCISED 14, ABSENT 0, RULED-ABSENT 3, NOT-GRADEABLE 2 [report]. FAILING items: P2.1, P3.1, P4.2, P4.3, P5.1, P6.1, tied to AMBER plant results `HC.plants.power`, `HC.plants.leak`, `HC.plants.doors`, `cost.drift`.
- "COMPONENT IMPLEMENTATION (F17): 8 of 50 spec components have NO implementing module"; ABSENT spec requirements (10): prospecting.node.family_conditional_presence_screen, resource_governor, rulings P-R12, P-R2, P-R21, P-R31, P-R32, testing.node.deployment_scheduler, T-R10, T-R17 [report; note the per-domain list also says "Deployment scheduler 100.0%", so the two readings differ; I did not reconcile them].

### 6.4 Tonight's health report highlights (2026-10-22, `data/health/full_assurance_report.txt`)
CORRECT and GROUNDED "failing"; 44 mechanical findings; 150 open work orders (states DIAGNOSED=148, REMEDIATION_DETERMINED=2; 84 awaiting root cause via governance_G, 39 via owner_page_R, 17 via owner_page_D, 8 via claude_code_C); discovery ratio 0.678 (185 self-detected vs 88 externally discovered: "a human found the external ones first"); cost drift: `ibkr/EURUSD.FOREX spread 0.089 vs 1.4` DRIFT, `ibkr/SGLN.LSE` ABSENT; data have-vs-need: of 4,991 (instrument, interval) rows SATISFIED 3,783, SHORT 240, INTERVAL_UNREADABLE 960, HAVE_UNREADABLE 8; adaptive proposals: raised 1, last sweep failing door kc3_fragility on 23 of 23 judged.

### 6.5 Waiting on Hussain
From `R:research/R-ASSISTANT-PRESENTATION-LIST.md` (a VIEW; ledger is the record), items queued as of 2026-10-21: the release adoption and R-CL244-12 (gates compared against the base release); provisionals R-F12-B1, B3, B4, R-F12-1 to 3 (the station and what gates while forward cannot trade an average position); R-F74-5, R-F74-4b; CL-351; earlier standing backlog (R-F18-1/2, R-F23-1, R-F28-1, R-F46-1/2, R-F50-1..3, R-F53-1..3, R-F56-1, R-F02-1..6, R-F57-2..4, R-F68-1, CL-76 (a)-(e)); the 2026-10-15 triage items such as L41 / R-F57-1 (score ISUS on ISUS.LSE, HALT class 7), ADD-678 (R-CL-16 time leg), ADD-709 (G10 ahead of Z01). Also the IBKR AutoFX test (a small real US buy, addendum 844). Note CLAUDE.md rule: a provisional that was researched and break-tested "stands as built and the row is DONE" (reads IN FORCE, AWAITING PRESENTATION, never RATIFIED) until he accepts it. Questions should therefore treat R-F53-3 (the milestone criteria for measures 2, 3, 7) as provisional.

### 6.6 Doc-versus-code conflicts noticed
- CLAUDE.md (lists the cost table with 3 rows) vs `cost_registry.py`: CLAUDE.md itself says the table is "N rows short" and "Read the registry, never this file's figures". Use the code.
- Spec `amos_testing_loop_v3.yaml` says "Until the authority is appointed, the ladder runs to T1 only", while `t2_status.json` computes T2 budgets, a venue book and loss limits. Whether T2 is allowed to place orders: the real-money gate and the ledger decide; I did not verify the current ruling.
- Report says "Deployment scheduler 100%" green share but ABSENT requirement `testing.node.deployment_scheduler`. Unreconciled.
- Funnel monitor says STARVING while the Strategy History says passes occurred through 2026-10-02: consistent (0 in last 7 days).
- Release lag (3.6): code at HEAD is not what is running.

---

## 7. Evidence rules the questions must respect

- **R1 provenance**: every figure carries a basis (primary source, "derived from data" with the data named, or "chosen a priori" with reasons). Never blank.
- **R2**: close when the evidence is complete; every closed item carries a dated disposition; check the record for an existing disposition before raising a ruling.
- **R3**: build the gap, not the check; where a build does not move the verdict, that is the finding. Nothing about the check may be changed to accommodate the build.
- **R4 route before declaring broken**: order 1 own cached data, 2 the failing thing's own docstring, 3 provenance and its scope, 4 who consumes the value, 5 the store of what actually happened, 6 the ledger, 7 external research. Clauses: (a) a contradiction between two owners IS the finding; (b) silence is not an explanation; **(c) a declared gap explains the ABSENCE of a measurement, NEVER the VALUE of one** ("interim, UNMEASURED" places no bound on the error; the fx-cross figures were ~5x too wide). A defect claim is malformed without its file and quote.
- **Evidence grades** (memory note `project_evidence_grading_scale.md`, legend `amos_creation_loop_v21.yaml:5` which defines only A/B/E): A = peer-reviewed/replicated literature; B = practitioner-measured; C = a hedge/blend (rare); **D = the estate's own simulation or measurement**; **E = a priori / declared prior**. Not an ordinal ladder: D is not "better than E".
- **Edge (G6-2)**: "the lower 95% bound on realised NET Sharpe, computed after registry-resolved costs, shall exceed zero over a pre-registered window"; a system with no edge passes it at exactly the alpha level, 5%, at every horizon. The window and G6-4's count are pre-registered before the evidence period and not adjusted after (S43 lines 48-59). Capital scale does not shorten the window; breadth (effective independent streams, capped by correlation) is the only legitimate lever. G6-1 retention is a floor, not edge.
- **Pre-registration and holdout**: Section E written before data is examined; first holdout read of a cell is the verdict of record (addendum 642); re-reads are not added to effective trials; every judged row's holdout note reports the real read count; KC4 deflates against the configurations actually swept (a candidate reported without its pool cannot be deflated).
- **Simulation/replay alone does not exit Stage 1** (negative clause).
- **Costs**: resolved through `execution/cost_registry.py`, bitemporal (lookup carries a date and a known_by date), per leg; a corrected measurement is a restated past (addendum 677), a fee change is a change. Never double one leg to get a round trip (CL-207).
- **Determinism**: no wall clock inside decision paths (thread dates); no unseeded randomness. Questions about "today" must pass a date.
- **Sharia**: "screened", never "compliant"; a Sharia decision is ratified only by a dated ledger entry.
- **Governance**: a blank ruling bracket means HALT; HALT classes (a venue order, etc.) are not an engineer's to resolve. Ratification needs Hussain's verbatim formulation (memory note: ambiguous one-liners are questions about the record).
- **Counts mislead**: report tests collected AND passed; row counts over-count (re-reads, K08); the milestone scorer prints no tally by ruling.

---

## 8. Glossary (estate terms, as used above)
- **AMOS / Apex**: the estate (Adaptive Apex brought to the AMOS ARCH-06 architecture).
- **ARCH-06 v1.6**: the governing architecture, sections S01..S51 in the vault.
- **Addendum**: a numbered, append-only entry in `MILESTONE_LEDGER.md`; the record of what was built and ruled.
- **Register / `Seq` table**: the one list of outstanding work, in V:`05-build/open-items.md`; rows have id, Owner, Status, Blocked on, Tier, Workstream, Milestone.
- **CL-nn**: a fault-log id (a logged fault); **K01..K18**: its class; **F-nn / L-nn / CR-**: cluster/fold numbers and register row names (e.g. F12 ENSEMBLE-STATION is register row L80 CR-ENSEMBLE-STATION).
- **R-xxx-n**: a ruling id (e.g. R-F53-3); **provisional** = self-resolved by a session and awaiting Hussain; **ratified** = accepted by him in a dated entry.
- **HALT class**: a decision (e.g. a venue order) that only Hussain may take.
- **Creation loop / judge / cell / spawn**: the loop that tries (instrument, interval, family) cells, spawns strategies and judges them.
- **Door**: one pass/fail test inside gate 1 (eight doors). **MinTRL / sample_sufficiency**: minimum track record length: is there enough data to tell the Sharpe from zero. **SPA**: Hansen's Superior Predictive Ability test. **DSR**: deflated Sharpe ratio. **KC1..KC5**: kill criteria (section 3.3). **Plateau**: neighbouring parameters also work. **Holdout**: data reserved and read once. **Toll gate**: a cheap early cost screen (62%+ of cells in bg_progress end there or at "gate").
- **Station**: the averaged-position ensemble judged since 2026-10-20 (addendum 843).
- **Parked cell**: a cell that cannot be run, recorded with a remedy route; **data gap**: the missing input that parks it.
- **Scorecard / registry**: the tester's list of passed strategies (`data/tester/registry.jsonl`).
- **T0 / T1 / T2 / T3**: shadow parity / pessimistic paper / live pilot at measurement size / sized live.
- **Paper twin**: the paper run that continues beside live; live minus twin = implementation shortfall.
- **Cost dial / F28 dials**: the declared cost budget per trade the forward stage checks fills against.
- **T-R3**: the precision rule with a 30-observation floor. **g3 horizon**: 63 periods before a paper strategy's prediction resolves.
- **PRL trail**: prediction/record/log evidence trail (section 25: prediction before run).
- **D7**: decision on adaptation proposals; **adaptation proposal**: an estate-computed suggestion (e.g. a regime threshold) that is scored and never applied (A4 gate).
- **Shadow**: computed and recorded but read by no decision path. **Detector gate**: the table that decides which health questions may alarm. **Authority gate / freeze board**: a RED acts only from a suite that has earned it; the board lists what is frozen.
- **Receipt / harness ledger**: a health question's recorded answer; the append-only ledger of them.
- **Work order**: a health finding turned into a tracked order; **fix class** C/D/G/I/R: who can fix it (I = input only Hussain can give; D/R = operator page acts; C/G = Claude Code).
- **Release**: frozen, non-git export of one commit from which the loops run (CL-244).
- **Kill switch**: file `data/kill_switch.json`; `enabled: true` = not fired.
- **Probe**: GBP 10 round trip used to measure real cost; the weekly probe is validate-only unless armed by a person.
- **Registry (cost)**: `cost_registry.py`; **bitemporal**: effective date and known-by date.
- **Estate**: this whole system; **assistant session (amos-assistant)**: Hussain's single assistant session through which provisionals are presented.
- **G1..G6, G6-2**: governance gates; G6-2 is realised-edge (section 7).

---

## 9. Questions an engineer could not safely ask, and why

1. Anything needing a **live order** (fill rate, shortfall, venue refusal, delay, round-trip cost at a new size, AutoFX behaviour): a venue order is a HALT class; the weekly probe is UNARMED on purpose; the order journal is empty. Ask only what the saved records say, and expect UNMEASURED.
2. Anything needing a **gateway login** (IBKR quotes, previews, fill capture backfill, `scripts/ibkr_cost_preview.py`, `scripts/ibkr_quote_spread.py`, quote sampler): refuse without Hussain's login; the sessions that ran them did so with him logged in.
3. Anything needing **credentials/secrets** (`.env`, Kraken TradeVolume): never print or read raw; length/existence checks only.
4. Anything that **writes**: running the milestone scorer, the nightly, benchmark, `done_index --emit`, the executor commands (CMD-007/008/009 are signed run-room commands, not for an engineer to fire), `tools/log_fault.py --write`, `tools/register_order.py --write`, ledger or register edits, `fold_claim`, `safe_commit`, restarting a loop/daemon (the manager stands down in a release; never restart from a tool shell).
5. Anything that **rewinds `data/`** by git (stash --all, clean -x, checkout/reset to old trees; CL-167).
6. A question whose answer depends on **running the creation judge on a held-out cell**: a re-read costs trials and breaks holdout discipline (addenda 642, 649); ask the saved rows instead.
7. A question that **claims Sharia compliance** or assumes ETH/other asset eligibility (X01 is the Sharia authority's, not Hussain's or engineering's).
8. A question that **changes a check to fit a build** (R3) or **declares the stage exited** (Hussain's act).
9. Questions about **measures 1, 5, 6** that presume an instrument exists (none does).
10. Questions answered by **user-reliance or commercial validation** (section 42) cannot be answered from any store.
11. Questions about **what is running right now** should be framed against the release (3.6), not HEAD; to answer them you would need the pid files and `daemon_manager.py status` (read-only status: UNVERIFIED), which I did not run.

---
*End. Not verified, in one place: the "two mitigation approaches" (not found), the exact meaning of "tier 1 and tier 2 fixes" (three candidate senses), total strategies spawned, why 9 of 23 passes are not in the tester registry, whether T2 may place orders under the current ruling, the exact unit of `trades_this_step`, the saved location of MinTRL attribution output, the nightly scheduling, and whether KC5 gates in the current judge.*

---

## Reconciliation notes added by the assistant on review (2026-10-22)

- **Pass counts.** The passes file `data/loop_state/bg_passes.jsonl` holds 23 rows. The companion scope document counts 17 current-format passes, because six rows are legacy duplicates from before the file had an `interval` field (for example the AMD.US rows of 2026-08-28 to 08-31). Both figures are true of different bases. Where this document says "23 passes", read it as 23 ROWS, of which 17 are distinct current-format passes. Verify before quoting either.
- **"Tier 1 and tier 2 fixes".** The companion document reads it as the register's Tier column (Hussain, 2026-09-24: Tier 1 = multipliers, Tier 2 = on the current milestone's path; 14, 30 and 15 rows for tiers 1, 2 and 3 on 2026-10-22). The meaning is NOT yet confirmed by Hussain. Treat it as the leading reading, not a fact.
- **The two mitigation approaches** are recorded nowhere in the ledger up to addendum 845; this document and its companion are the first record of them.
- **Account balance.** The IBKR balance quoted elsewhere (about GBP 4,988, from a read-only call on 2026-10-20) is not the same as the T2 per-venue limit in configuration (GBP 10,000). Do not treat either as the other.
