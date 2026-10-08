# Cluster audit, fault by fault (read-only, 2026-10-08)

Inputs: `tools/fold_clusters.py` CLUSTERS (read live: 57 clusters, 135 rows; the log grew CL-164..166 during the audit), the fault log via `id_registry.build_index()` (CL-15 and CL-77 read by hand: MISSHAPED), `benchmark.FAULT_CLASS`, `id_registry.CL_DISPOSITION`, vault `05-build/fault-build-order.md` station 2, `governance/fault_intake.py`.

Criterion applied (the method's own, station 2): *"the Where cell's owner module + the gap the row names (R3). Cross-references and topic words are evidence, never the rule ... Rows naming two owner modules are two clusters."* SAME = same owner and gap as the cluster's other rows; PARTIAL = same owner or same gap, not both, or the cluster is a topic; WRONG = another existing cluster owns both.

| id | cluster | mechanism (owner, failure kind; K = benchmark FAULT_CLASS) | verdict | reason | suggested cluster |
|---|---|---|---|---|---|
| CL-25 | F01-JUDGE-VALIDATION-SET (done) | loop_background judge_survivor: fixed 75/25 split vs ruled rolling holdout (K09) | SAME | judge's validation design | F01 |
| CL-26 | F01-JUDGE-VALIDATION-SET (done) | run_specifications.walk_forward_score never asked by judge (K07) | SAME | validator not consumed by judge | F01 |
| CL-27 | F01-JUDGE-VALIDATION-SET (done) | research/pbo.py CSCV built, judge never calls (K03) | SAME | validator not consumed by judge | F01 |
| CL-28 | F01-JUDGE-VALIDATION-SET (done) | monte_carlo.signal_permutation zero callers (K03) | SAME | validator not consumed by judge | F01 |
| CL-29 | F01-JUDGE-VALIDATION-SET (done) | no planted-leak gate for the backtest (K17) | PARTIAL | absence claim; its disposition note says the gate exists and the judge is blind to the leak | F01 |
| CL-140 | F01-JUDGE-VALIDATION-SET (done) | judge_survivor holdout re-read up to 19x; effective_trials undercounts (K05) | SAME | holdout discipline of the same judge (module overlap points to F09 via bg_passes) | F01 |
| CL-141 | F01-JUDGE-VALIDATION-SET (done) | pbo.compute stochastic_dominance is the sign of degradation (K05) | PARTIAL | a defect INSIDE a validator, not the judge failing to call it | F01 |
| CL-01 | F02-GATES-THAT-CANNOT-FAIL | research/judge.py creation score recorded, never compared (K07) | PARTIAL | written-never-read, not a door that cannot reject; owner is the creation score | F17 (with CL-07) |
| CL-02 | F02-GATES-THAT-CANNOT-FAIL | robustness_gate drawdown_envelope cannot fail (K01) | SAME | gate cannot reject | F02 |
| CL-03 | F02-GATES-THAT-CANNOT-FAIL | robustness_gate regime_lag gates on an unfailable statistic (K01) | SAME | gate cannot reject | F02 |
| CL-13 | F02-GATES-THAT-CANNOT-FAIL | whole G1+KC4 chain passes noise more than real edges (measured) | SAME | the cluster's evidence leg | F02 |
| CL-65 | F02-GATES-THAT-CANNOT-FAIL | mc_discrimination: measured discrimination (measured) | SAME | the cluster's evidence leg | F02 |
| CL-128 | F02-GATES-THAT-CANNOT-FAIL | robustness_gate.assemble door 1 vs loop caller: never-MinTRL reads FAILED not CANNOT_EVALUATE (K05) | PARTIAL | door/caller contract mismatch on the MinTRL door, not a door that cannot fail | F02, or F18 (MinTRL door) |
| CL-165 | F02-GATES-THAT-CANNOT-FAIL | creation_score.haircut_sharpe raises CreationScoreMisuse the loop does not catch (K05) | WRONG CLUSTER | an exception contract between creation_score and its caller, not a door that cannot reject; CL-07 is the same owner pair | F17 (creation_score contract, with CL-07 and CL-01) |
| CL-39 | F03-DATA-GATE-GATES-NOTHING | research/data_gate.evaluate: tradeable is a class constant, gate admits all (K01) | SAME | data gate | F03 |
| CL-40 | F03-DATA-GATE-GATES-NOTHING | data_gate splice-seam waiver voids statistics, judged anyway (K07) | SAME | data gate | F03 |
| CL-41 | F03-DATA-GATE-GATES-NOTHING | no per-strategy data-depth requirement before spawn (K17) | SAME | data sufficiency at the gate | F03 |
| CL-54 | F03-DATA-GATE-GATES-NOTHING | not_ready_remedy routes are an unread string tuple (K09) | SAME | data gate's shortfall branch | F03 |
| CL-11 | F04-SHAPE-MAP-COVERAGE | loop EFFECTS vs run_specifications.SINGLE: families unreachable (K03) | SAME | family/shape reach | F04 |
| CL-23 | F04-SHAPE-MAP-COVERAGE | known_knowns effects can never spawn (K03) | SAME | family/shape reach | F04 |
| CL-30 | F04-SHAPE-MAP-COVERAGE | shape_family_map lacks 10 of 16 families (K05) | SAME | shape map coverage | F04 |
| CL-31 | F04-SHAPE-MAP-COVERAGE | 16 families trade 6 shapes (measured) | SAME | shape map coverage evidence | F04 |
| CL-44 | F04-SHAPE-MAP-COVERAGE | no theme carries more than one shape; exit dimension uncalled (K17) | PARTIAL | about THEMES and exits; F13 owns theme | F13 |
| CL-42 | F05-SPAWN-ROUTE-AND-EDGE-MAP | research/spawn.py: 9 of 10 creation routes cannot reach spawn (K03) | SAME | spawn route | F05 |
| CL-43 | F05-SPAWN-ROUTE-AND-EDGE-MAP | spawn: no creation-route id on a strategy (K06) | SAME | spawn provenance | F05 |
| CL-47 | F05-SPAWN-ROUTE-AND-EDGE-MAP | the word mechanism means two things; glossary silent (K05) | PARTIAL | terminology across edge_screen, family_mechanism, glossary; not spawn's gap | F05 |
| CL-56 | F05-SPAWN-ROUTE-AND-EDGE-MAP | edge_map reaches spawn as the constant flat (K02) | SAME | spawn input | F05 |
| CL-143 | F05-SPAWN-ROUTE-AND-EDGE-MAP | family_mechanism.FAMILY_MECHANISM lacks 2 families; raises (K16) | PARTIAL | table coverage in family_mechanism, nearer CL-99's half | F05 |
| CL-55 | F06-TRIAL-REGISTRY-BLANK-SLOTS | Trial.regime_label never populated (K16) | SAME | trial_registry blank slot | F06 |
| CL-78 | F06-TRIAL-REGISTRY-BLANK-SLOTS | Trial.cluster_id never populated (K16) | SAME | trial_registry blank slot | F06 |
| CL-24 | F07-HUNT-ALLOCATOR-LEARNER | spawn_priors inert: fabric labels almost nothing (K02) | PARTIAL | learner input starved by the fabric, partly F15's handover | F07 |
| CL-48 | F07-HUNT-ALLOCATOR-LEARNER | hunt_allocation return path unplugged; learner fed zero (K07) | SAME | learner loop | F07 |
| CL-53 | F07-HUNT-ALLOCATOR-LEARNER | tier_budget allocates nothing (K07) | SAME | learner/allocator | F07 |
| CL-82 | F07-HUNT-ALLOCATOR-LEARNER | hunt_allocation arm key keeps vendor suffix (K14) | SAME | allocator join key | F07 |
| CL-21 | F08-HUNT-BY-SHAPE (done) | edge_screen UU tier unbuilt (K09) | SAME | hunt | F08 |
| CL-34 | F08-HUNT-BY-SHAPE (done) | no mechanism proposer (K17) | SAME | hunt | F08 |
| CL-77 | F08-HUNT-BY-SHAPE (done) | no HUNT: fixed sweep (MISSHAPED row, read by hand) | SAME | the cluster's anchor | F08 |
| CL-113 | F08-HUNT-BY-SHAPE (done) | screen trial id keyed on SHAPE not effect (K08) | PARTIAL | an id-keying/overcount defect in edge_screen, folded with the hunt | F08 |
| CL-49 | F09-LOOP-RECORD-UNTIMED | judge_survivor row persists no performance profile (K06) | SAME | loop record | F09 |
| CL-69 | F09-LOOP-RECORD-UNTIMED | loop logs untimed prose; progress ledger has no join key (K06) | SAME | loop record | F09 |
| CL-87 | F09-LOOP-RECORD-UNTIMED | judged-row files not the full record; 29 batches unresolved (K15) | SAME | loop record | F09 |
| CL-06 | F10-LOOP-COST-INPUT | loop judges instruments the registry cannot price (K14) | SAME | loop cost input | F10 |
| CL-09 | F10-LOOP-COST-INPUT | run_specifications r_volume_spike charges cost every bar (K08) | PARTIAL | one family's cost-accounting bug, not the loop's input | F10 |
| CL-14 | F10-LOOP-COST-INPUT | hunt_config toll bar 1.0 = break-even (K17) | SAME | loop cost gate | F10 |
| CL-17 | F10-LOOP-COST-INPUT | loop CLASS_COST/DEFAULT_COST vs cost_registry (K05) | SAME | loop cost input | F10 |
| CL-152 | F10-LOOP-COST-INPUT | cost_registry ISUS v2 vs measured venue fees; drift acted on by nothing (K05) | PARTIAL | registry-vs-venue drift, not the loop's input; owner cost_registry/venue_fee_measure | F10 or standalone |
| CL-04 | F11-REGIME-MODULES-UNREACHED (done) | runtime/regime_exit reaches no consumer (K03) | SAME | regime module unreached | F11 |
| CL-05 | F11-REGIME-MODULES-UNREACHED (done) | runtime/regime_forecast failed and the file is silent (prose) | PARTIAL | a file not stating its own failure, not an unreached module | F11 |
| CL-52 | F11-REGIME-MODULES-UNREACHED (done) | regime_weight_test station has zero callers (K03) | SAME | regime module unreached | F11 |
| CL-45 | F12-ENSEMBLE-STATION | experiment E1 (pooled fit) never run (K09) | PARTIAL | a fit-convention experiment; the ensemble only consumes it | F12 |
| CL-51 | F12-ENSEMBLE-STATION | spec_ensemble station skipped (K03) | SAME | ensemble station | F12 |
| CL-18 | F13-BREADTH-AND-THEME | nominal breadth 3.6x effective (measured) | SAME | effective-breadth measurement | F13 |
| CL-32 | F13-BREADTH-AND-THEME | no theme taxonomy (design) | PARTIAL | theme taxonomy: a second mechanism inside F13 | F13 |
| CL-33 | F13-BREADTH-AND-THEME | theme reachability not derived from the mandate; sharia/admission (design) | PARTIAL | mandate-to-target derivation | F13 |
| CL-35 | F13-BREADTH-AND-THEME | breadth admission not measured; trial_clustering (design) | SAME | effective-breadth measurement | F13 |
| CL-98 | F13-BREADTH-AND-THEME | two-variants-per-theme bound enforced by nothing (K09) | PARTIAL | theme-bound enforcement (tier_budget/grids) | F13 |
| CL-10 | F14-VENDOR-FETCH-AND-TIME | aux series stale; 3 of 4 have no refresh producer (K04) | PARTIAL | a missing PRODUCER/refresh job, not the fetch path | standalone (or with CL-123/CL-130: nothing runs the producer) |
| CL-16 | F14-VENDOR-FETCH-AND-TIME | intraday cells never reach a gate (K15) | WRONG CLUSTER | data sufficiency; CL-15's row names it as MinTRL's only route: Only more bars do, which is CL-16 | F03 or F18 |
| CL-66 | F14-VENDOR-FETCH-AND-TIME | fetch path catches every exception as one; retries forever (K12) | SAME | vendor fetch error taxonomy | F14 |
| CL-72 | F14-VENDOR-FETCH-AND-TIME | estate-minted timestamp used as the data's time, three loops (K11) | PARTIAL | names three owners (live adapter, fabric cache, creation); station 2 says two owners = two clusters | standalone |
| CL-46 | F15-PREMIUM-AND-BUCKET-ROUTE | fabric presence at family x instrument handed as family x bucket (design) | SAME | fabric-to-creation handover | F15 |
| CL-74 | F15-PREMIUM-AND-BUCKET-ROUTE | creation has no hold/premium route (design) | PARTIAL | a creation ROUTE that cannot reach spawn: F05's gap | F05 |
| CL-75 | F15-PREMIUM-AND-BUCKET-ROUTE | no bucket verdict (design) | SAME | fabric-to-creation handover | F15 |
| CL-08 | F16-PAPER-AND-FORWARD-EVIDENCE (done) | t1 paper_running_score on an oversampled series (K08) | SAME | forward evidence reduction | F16 |
| CL-63 | F16-PAPER-AND-FORWARD-EVIDENCE (done) | forward evidence cannot tell QUIET from STUCK (K12) | SAME | forward evidence reduction | F16 |
| CL-07 | F17-CREATION-FEEDBACK-CIRCUIT | loop deflation scope vs creation_score contract (K05) | SAME | creation_score contract | F17 |
| CL-50 | F17-CREATION-FEEDBACK-CIRCUIT | no closed circuit failed-strategy to next spawn (K07) | PARTIAL | the learner return path: CL-48's gap in F07 | F07 |
| CL-15 | F18-STATISTICAL-POLICY (done) | MinTRL is the binding gate, a bar-length problem (MISSHAPED, read by hand) | SAME | sample-sufficiency door | F18 |
| CL-97 | F18-STATISTICAL-POLICY (done) | no outlier/winsorization policy (K17) | PARTIAL | a second, unrelated policy; L17 built two separate modules for 15 and 97 | standalone (F18 is a topic) |
| CL-19 | F19-LOOP-MAIN-REFACTOR (done) | loop_background main() is 1,496 lines (K18) | SAME | unique | F19 |
| CL-20 | F20-HEALTH-ESTATE | health has no discrimination check (K01) | SAME | check cannot answer its question | F20 |
| CL-84 | F20-HEALTH-ESTATE | monitors grade a month-old universe literal (K04) | PARTIAL | stale input; the register attaches it to HC-STALE-INPUT, not F20's row | F20 |
| CL-88 | F20-HEALTH-ESTATE | cost_sensitivity pool check cannot tell its own write (K05) | SAME | check cannot answer its question | F20 |
| CL-90 | F20-HEALTH-ESTATE | plant harness crashed and the checker reads GREEN (K12) | SAME | check cannot answer its question | F20 |
| CL-91 | F20-HEALTH-ESTATE | power receipt at a length the spec owes nothing (measured) | PARTIAL | receipt scope; register HC-HARNESS-REPAIR | F20 |
| CL-92 | F20-HEALTH-ESTATE | checker reads arch to code, not the reverse (design) | PARTIAL | coverage direction; register HC-ARCH-DRIFT | F20 |
| CL-163 | F20-HEALTH-ESTATE | monitors c41 grades a file the promotion judge never writes (K01) | SAME | check cannot answer its question | F20 |
| CL-12 | F21-GOVERNANCE-TOOLING | ruling_register misses three in-force rulings (K09) | PARTIAL | ruling-register completeness: the same gap as CL-115 | RULING-REGISTER (CL-12 + CL-115) |
| CL-93 | F21-GOVERNANCE-TOOLING | provisional self-resolutions age unreported (design) | PARTIAL | governance interval; register HC-GOV-INTERVAL | standalone |
| CL-94 | F21-GOVERNANCE-TOOLING | no independent validator (design) | WRONG CLUSTER | a process design over the whole estate, not tooling; register CR-INDEPENDENT-READER | standalone |
| CL-101 | F21-GOVERNANCE-TOOLING | done_index verifies BUILT against commit content no longer in HEAD (K06) | SAME | done_index verification | DONE-INDEX (101, 111, 160) |
| CL-103 | F21-GOVERNANCE-TOOLING | staging a synthesised ledger drops others' addenda (design) | PARTIAL | the ledger STAGER, a different module from done_index | LEDGER-STAGER (103, 133, 144, 148) |
| CL-111 | F21-GOVERNANCE-TOOLING | done_index reads BUILT out of prose (design) | SAME | done_index verification | DONE-INDEX (101, 111, 160) |
| CL-155 | F21-GOVERNANCE-TOOLING | addendum 535 is in the ledger twice (K08) | PARTIAL | addendum number-space duplicate; CL-138 is its detection twin | ADDENDUM-NUMBER (138, 155) |
| CL-85 | F22-HARNESS-HYGIENE | plant_strategies writes into live loop state (K10) | SAME | harness contaminates what it measures | F22 |
| CL-86 | F22-HARNESS-HYGIENE | creation daemon not restarted on rule-engine change (K13) | WRONG CLUSTER | daemon code staleness, not contamination | standalone (or DAEMON-MANAGER with CL-122, CL-123) |
| CL-102 | F22-HARNESS-HYGIENE | ibkr_probe_prepare rewrites system.yaml and loses comments (design) | SAME | a probe writes into live config | F22 |
| CL-112 | F22-HARNESS-HYGIENE | test asserts exclusive ownership of a shared counter (design) | PARTIAL | a TEST pinned to shared live state: pairs with CL-156, not with the harnesses | F22 sub-pair with CL-156 |
| CL-156 | F22-HARNESS-HYGIENE | fx-isolation test pins >=100 against a live universe of 82 (K05) | PARTIAL | a TEST pinned to live state: pairs with CL-112 | F22 sub-pair with CL-112 |
| CL-64 | F23-TESTING-ENGINE-LOG (done) | market_data adjusted_close restates history under registered trials (K10) | WRONG CLUSTER | a trial-store/data-snapshot fault, not the live order path; CL-120 is the same mechanism and is OPEN | F29 (with CL-120) |
| CL-67 | F23-TESTING-ENGINE-LOG (done) | live_bot treats every adapter exception alike (K12) | SAME | live order path | F23 |
| CL-68 | F23-TESTING-ENGINE-LOG (done) | promotion_judge fixed-n CI re-read hourly (measured) | PARTIAL | sequential-testing error in the forward judge, not the order path | F50 (forward judge) |
| CL-70 | F23-TESTING-ENGINE-LOG (done) | live decision journal in memory; no order event log (K06) | SAME | live order path | F23 |
| CL-71 | F23-TESTING-ENGINE-LOG (done) | account/position sync has no owner (venue) | SAME | live order path | F23 |
| CL-73 | F23-TESTING-ENGINE-LOG (done) | nothing protects positions while the link is down (venue) | SAME | live order path | F23 |
| CL-60 | F24-EVIDENCE-NOT-IN-THE-TREE (done) | cited measurements exist only in a scratchpad (K06) | SAME | evidence not in the tree | F24 (CL-148 is its prevention) |
| CL-99 | F24-EVIDENCE-NOT-IN-THE-TREE (done) | hypothesis_registry, family_mechanism, provenance reached by nothing (K03) | PARTIAL | three unreached modules: the provenance third is CL-142's gap, the other two F05's | split: F43 / F05 |
| CL-115 | F25-GOV-CITED-RULINGS (done) | system.yaml cites R-ECON-1/2; ruling_register.by_id returns nothing (K09) | WRONG CLUSTER | same owner (ruling_register) and same gap as CL-12 | RULING-REGISTER with CL-12 |
| CL-116 | F26-ORDER-RACE-CLASSIFIER (done) | order_race_harness._classify: DOUBLE_SEND on cancelled-unfilled re-entry (design) | PARTIAL | same module as F23's harness; kept apart as a CHECK repair (R3), which is defensible | standalone (check repair) |
| CL-117 | F27-FAULT-INTAKE | fault log has no intake door (design) | SAME | fault intake | F27 |
| CL-159 | F27-FAULT-INTAKE | fold_clusters --status counts folded rows as work (K05) | PARTIAL | same tool, different gap (status arithmetic) | F27 |
| CL-166 | F27-FAULT-INTAKE | fold_clusters --check PARTLY FOLDED clause vs the door that appends into folded clusters (K05) | SAME | fault-intake tooling; it is also the CAUSE of the singleton pattern | F27 |
| CL-121 | F28-LIVE-PATH-RESIDUE (done) | live_bot/live_lifecycle: partial fill latches ERROR (venue) | PARTIAL | order-lifecycle handling: F23's mechanism, residue | F23 lineage |
| CL-122 | F28-LIVE-PATH-RESIDUE (done) | no single-instance guard for the live runner (venue) | PARTIAL | process guard / daemon_manager coverage, not order handling | standalone or DAEMON-MANAGER |
| CL-120 | F29-RESTATED-CACHES | trial carries no byte fingerprint; .US caches restate (K06) | SAME | data snapshot of a registered trial | F29 (absorb CL-64) |
| CL-129 | F30-LENS-REACH-STALE (done) | protocol_lens.reach_of reads a module newer than the census as REACHED (K04) | PARTIAL | a health check graded on a stale census, CL-84's kind; the register filed it under CR-STAT-POLICY by provenance | F20 |
| CL-118 | F31-REJUDGE-SPAWN-IDS (done) | counterfactual_cost_rejudge spawn ids from salted hash + pid (design) | SAME | re-run reproducibility of the re-judge | F31 |
| CL-123 | F32-REGIME-LOOPS-NOT-RUNNING (done) | regime_loop/cross_asset_loop not under daemon_manager (K04) | SAME | cross-asset loop not running | F32 (absorb F33) |
| CL-130 | F33-CROSS-ASSET-PANEL-OWNERS (done) | cross_asset_panel.csv read with no producer; two panels, one name (K05) | SAME | the cross-asset loop's input has no producer: same pipeline as CL-123 | merge F32 + F33 |
| CL-131 | F34-LIVENESS-SCOPE (done) | store_liveness.stores walks data/ only (K09) | PARTIAL | health census scope: a check that cannot see; fixed by moving the stores | F20 |
| CL-132 | F35-SITTING-RULING-ROUTE (done) | alerts/rulings routes on a YES substring (design) | SAME | unique owner; same KIND as CL-111 (state read from prose by substring) | standalone |
| CL-133 | F36-STAGE-REPORT-NOTES (done) | ledger_stage TRAVELLING report counts headings only (design) | PARTIAL | ledger stager: same module and gap family as CL-103, CL-144, CL-148 | LEDGER-STAGER |
| CL-134 | F37-SALTED-HASH-SEEDS (done) | mc_decay_predictors and remediation sim seed from salted hash() (design) | PARTIAL | same failure (salted builtin hash) as CL-118, different owner | F31 (salted-hash reproducibility) |
| CL-135 | F38-REJUDGE-DIAL-RACE | re-judge workers share one dial store: a race (design) | PARTIAL | same file and gap (re-run not reproducible) as CL-118; found by the F31 session | F31 |
| CL-136 | F39-SHUFFLE-PLANT-BAR (done) | decay gate shuffle-truth plant: one shuffle against a fixed bar (design) | SAME | uncalibrated plant bar; unique | standalone |
| CL-137 | F40-CROSS-ASSET-SCALES (done) | cross_asset_regime._distribute absolute logistic scales (K05) | SAME | estimator input scaling | F40 (absorb F49) |
| CL-138 | F41-STRUCK-HEADING-PARSE (done) | citation_check.ADDENDUM_HEAD misses a struck-number heading (K01) | PARTIAL | heading grammar; its detection twin is CL-155 | ADDENDUM-NUMBER (138, 155) |
| CL-139 | F42-SIM-CALIBRATION-UNCHECKED (done) | mc_live_edge_monitor rho 0.3 does not reproduce CL-18 (K05) | SAME | sim calibration; unique | standalone |
| CL-142 | F43-TRUSTED-PREFIX-UNENFORCED (done) | trusted_prefix unreached; loader reads the CSV whole (K09) | SAME | trusted-prefix consumption; station 1 moved the fix to market_data.get_bars | F43 |
| CL-144 | F44-LEDGER-CORRECTION-MERGED (done) | ledger correction came back line-merged (K10) | PARTIAL | cause unlocated; the repair landed in the STAGER | LEDGER-STAGER |
| CL-145 | F45-CITATION-ARTIFACTS-PATH (done) | citation_check.unresolvable_paths: artifacts/ .py reads MISSING (K05) | PARTIAL | citation path resolution; CL-148 rests on the same path_states | with CL-148 |
| CL-146 | F46-REGISTER-SHAPE-UNWATCHED | external formatter re-rendered the register; nothing noticed (K10) | SAME | register shape unwatched | F46 |
| CL-161 | F46-REGISTER-SHAPE-UNWATCHED | bare pipes in five rows; MISSHAPED_ROWS lists three (K06) | SAME | register shape | F46 |
| CL-147 | F47-HELD-BOOK-SERIES-KEY (done) | held_book.load_adjusted_series ignores t0_parity.SERIES_SPEC (K14) | SAME | research-series resolution | F47 (absorb F57) |
| CL-148 | F48-CITED-EVIDENCE-UNSTAGED | a ledger commit can cite evidence not in the commit (K01) | PARTIAL | by owner the STAGER (CL-103/133/144); by gap CL-60's prevention | LEDGER-STAGER |
| CL-149 | F49-SAME-DAY-RHO-PROXY | cross_asset_panel rho_proxy is a same-day statistic (K05) | WRONG CLUSTER | feeds the same _distribute that F40 rescaled; logged by the F40 fold as its sibling | F40 |
| CL-150 | F50-PASS-CANNOT-BE-REVOKED | promotion_judge demote/retire routes have no standing caller (K03) | SAME | forward judge | F50 |
| CL-162 | F50-PASS-CANNOT-BE-REVOKED | forward_feedback.attribute retires on returns only; discriminator uncalled (K05) | SAME | forward judge | F50 |
| CL-151 | F51-REGISTER-ORDER-EOL (done) | register_order --write rewrites every line ending (K05) | PARTIAL | a writer rewriting the whole register: CL-146's gap, from our own tool | F46 |
| CL-153 | F52-EXECUTOR-ACCESS-DENIED | loop_executor PermissionError recurring, unescalated (K12) | SAME | unique | standalone |
| CL-154 | F53-MILESTONE-UNSCORED | double_loop validates the milestone measures' template only (K09) | PARTIAL | a check that cannot answer its question | F20 |
| CL-157 | F54-OPPORTUNITY-STAGE-MOVED | opportunity replay moved stage; tripwire read as noise (K05) | SAME | unique | standalone |
| CL-158 | F55-WORK-ORDER-DUPLICATES-REGROW | work_orders supersede not applied at filing (K08) | SAME | unique | standalone |
| CL-160 | F56-DONE-CREDITED-TO-ANY-COMMIT | done_index credits BUILT to any commit touching the file (K06) | WRONG CLUSTER | same function (done_index.verify_item) and gap as CL-101/CL-111; its own row cites both | DONE-INDEX with CL-101, CL-111 |
| CL-164 | F57-ISUS-RESEARCH-PROXY | t0_parity.SERIES_SPEC substitutes SPY.US for ISUS with no basis (K05) | PARTIAL | the same declaration CL-147 resolved; logged by the F47 fold | F47 |

## Summary

**Verdicts (135 rows):** SAME 79, PARTIAL 48, WRONG CLUSTER 8 (CL-16, CL-64, CL-86, CL-94, CL-115, CL-149, CL-160, CL-165).

**Sound multi-row clusters (one mechanism):** F03, F06, F09, F16, F46, F50; near-sound (one PARTIAL each): F01, F04, F07, F08, F11, F12, F15, F27.

**Mixed multi-row clusters:** F21 (5 mechanisms: done_index, ledger stager, ruling register, addendum numbering, plus two process designs CL-93/94); F22 (harness writes live state 85/102; tests pinned to live state 112/156; daemon staleness 86); F23 (CL-64 is a trial-snapshot fault; CL-68 is the forward judge's sequential test); F14 (fetch errors 66, refresh producers 10, intraday sufficiency 16, estate-wide timestamps 72); F13 (effective breadth 18/35 vs theme taxonomy 32/33/98); F18 (MinTRL vs outlier policy: a topic, built as two modules); F20 (an umbrella the register itself splits into four rows); F02 (CL-01 and CL-165 are creation_score, not doors); F17 (CL-50 is F07's learner return path); F24 (CL-99 splits F43/F05).

**Merges recommended:**
- DONE-INDEX: CL-160 (F56) into F21's CL-101/CL-111 (same `done_index.verify_item`).
- RULING-REGISTER: CL-115 (F25) with CL-12 (F21).
- LEDGER-STAGER: CL-103 (F21) + F36 (133) + F44 (144) + F48 (148).
- ADDENDUM-NUMBER: F41 (138) with CL-155 (F21).
- F49 (149) into F40; F33 (130) with F32 (123); F57 (164) into F47; F51 (151) into F46; F38 (135) and F37 (134) into F31; CL-64 (F23) into F29 with CL-120.
- Health checks that cannot answer their question: F30 (129), F34 (131), F53 (154) into F20.
- CL-01, CL-165 to F17 with CL-07; CL-50 to F07; CL-74 to F05; CL-44 to F13; CL-68 to F50.
- Genuinely standalone: F19, F26 (a check repair, R3), F35, F39, F42, F52, F54, F55; CL-86, CL-93, CL-94, CL-72, CL-97.

**Tool criterion vs method criterion, measured:**
- The proposer is raw basename overlap (`fault_intake.propose_clusters`). `loop_background.py` is in the surface of 19 of 57 clusters, so it carries no mechanism signal.
- Leave-one-out over the 103 rows in multi-row clusters before CL-165/166 landed: own cluster first for 62 (60%, matching PROPOSER_MEASURED top1 0.60); not in the top three for 27; 10 rows name no module at all.
- For the 21 re-assignments above, the proposer offers the right target for 9 (CL-64, 68, 131, 135, 148, 149, 160, 164, 165) and misses 12. Ruling, gap and theme membership are invisible to filenames.
- The register already disagrees with the map. Six `CL_DISPOSITION` rows span 18 clusters: `CR-GOV-READINGS` holds 9 faults from F21/F36/F41/F44/F45/F51, with comments such as *"Attaches to L10 beside CL-133 and CL-138, the stager's other two"*. The station-2 rule *"the cluster ATTACHES to that row ... create nothing new"* is obeyed in the register and not in the map.

**Cost of the 20 DONE singletons:**
- Addendum headings naming the cluster or its CL ids: 35 for 20 faults (1.75 per fault), against 26 for 28 faults (0.93) in the 8 done multi-row clusters. This is a proxy based on heading text only.
- 10 of the 20 left a same-mechanism sibling OPEN elsewhere, each logged by that fold as a new cluster: F31 left CL-135, F33 and F40 left CL-149, F36/F44/F45 left CL-148, F43 and F47 left CL-164, F51 left CL-146/161, F41 left CL-155. The rows' own Evidence cells record which session found each one (for example CL-149: *"measured 2026-10-08 by the F40 fold"*).

**Is it the method or the enforcement?** Both. The original 24-cluster map broke its own rule: F18, F21, F22 and F23 are topics or provenance labels. But the singleton wave comes from enforcement:
- `fold_clusters.py --check` fails any PARTLY FOLDED cluster (*"PARTLY FOLDED — a window would be handed closed rows ... drop those rows from the cluster, or fold the rest"*).
- F56's own note says CL-160 was *"Not folded into F21-GOVERNANCE-TOOLING ... because adding a row to a partly-folded cluster is what `tools/fold_clusters.py --check` reports as handing a window closed rows"*.
- The door's `new_cluster` needs only key, mechanism, files and tier. It never asks why the proposals were declined.
- CL-166 (logged today) is this same contradiction.
