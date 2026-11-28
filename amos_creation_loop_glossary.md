# AMOS creation loop — naming glossary (canonical labels)

Every artefact (SVG, YAML, checklist, rulings) uses the canonical label. The search terms are the literature keywords that open the topic up.

| YAML id | Canonical label | Search terms | Appears in |
|---|---|---|---|
| `data_gate` | **Point-in-time data integrity & sample-size gate** | point-in-time data; survivorship bias; look-ahead bias; minimum backtest length; minimum track record length | SVG box 1 · YAML data_gate · Checklist A–D |
| `not_ready_remedy` | **Data-shortfall remedy branch** | cross-sectional pooling; data augmentation via instrument pooling; sample-size shortfall | SVG remedy box · YAML not_ready_remedy |
| `regime_detect` | **Real-time regime detection (filtered probabilities)** | Hamilton filter vs smoother; Markov-switching; hidden Markov model regime detection; online regime classification | SVG · YAML regime_detect · F20 |
| `edge_screen` | **Conditional return predictability screening** | predictive regression; event study; return anomaly detection; conditional expected return | SVG · YAML edge_screen |
| `known_knowns_inventory` | **Published-effect inventory (known-knowns queue)** | anomaly literature; factor zoo; replicated return predictors; Harvey-Liu-Zhu factor list | YAML known_knowns_inventory |
| `tier_budget` | **Research budget allocation by prior strength** | known/unknown taxonomy; research portfolio allocation; feature-importance signal discovery (MDA, permutation importance) | SVG · YAML tier_budget · F18 |
| `trial_registry` | **Multiple-testing trial registry** | multiple hypothesis testing; family-wise error rate; false discovery rate; probability of backtest overfitting; optimal number of clusters (ONC) | SVG · YAML trial_registry · F21 |
| `edge_map` | **Regime-conditional edge probability map** | conditional performance attribution; regime-dependent alpha; effective number of bets | SVG · YAML edge_map · F20 |
| `family_conventions` | **Strategy-class conventions (pre-cutoff validation) — eleven families incl. event** | pooled parameter estimation; handcrafting; parameter plateau; strategy class definition | SVG · YAML family_conventions · E15a · F19 |
| `spawn` | **Pre-registered strategy specification** | pre-registration; pre-analysis plan; specification search; hypothesis freezing | SVG · YAML spawn · Section E, F17–F20 |
| `pilot_test` | **Limited-sample pilot test** | pilot backtest; minimum trade count; sequential testing | SVG · YAML pilot_test · F22 |
| `spec_ensemble` | **Specification ensemble with volatility-scaled barriers** | forecast combination; specification ensemble; triple-barrier method; ATR-scaled exits; timing luck | SVG · YAML spec_ensemble · E10 |
| `regime_weight_test` | **Nested regime-conditioning test** | meta-labelling; regime-switching strategy selection; conditional forecast combination; volatility targeting | SVG · YAML regime_weight_test · F20 |
| `controls` | **Null benchmark & bootstrap placebo** | White reality check; Hansen SPA; stationary bootstrap; placebo test | SVG · YAML regime_weight_test.controls |
| `judge` | **Five-gate judgement, one score** | stage-gate review; go/no-go criteria; research pipeline gating; pre-registered decision rule | SVG judge panel · YAML judge · Section F, F23 |
| `g1` | **Robustness health gate** | sensitivity analysis; parameter stability; minimum track record length; cost speed limit | SVG judge 1 · YAML judge.g1 · F23 |
| `g1_breakpoint_profile` | **Stress-sensitivity break-point profile** | breakeven transaction cost; latency tolerance; parameter perturbation; regime-lag sensitivity; drawdown quantile | YAML g1_breakpoint_profile · F28 |
| `drawdown_limit` | **Drawdown stop-out quantile (triple penance)** | drawdown-based stop-out; time under water; triple penance rule; serial correlation drawdown | YAML drawdown_limit · F23 |
| `g2` | **Deflated Sharpe ratio with clustered effective trials** | deflated Sharpe ratio; probabilistic Sharpe ratio; effective number of trials; selection bias under multiple testing | SVG judge 2 · YAML judge.g2 · F24 |
| `g3` | **Walk-forward efficiency (predicted vs realised retention)** | walk-forward efficiency; walk-forward optimisation; out-of-sample retention | SVG judge 3 · YAML judge.g3 · F23 |
| `g4` | **Marginal diversification test (downside correlation)** | marginal contribution to portfolio Sharpe; exceedance / downside correlation; effective number of bets; fundamental law of active management | SVG judge 4 · YAML judge.g4 · F23 |
| `g5` | **Alpha decay watch** | alpha decay; post-publication decay; signal complexity | SVG judge 5 · YAML judge.g5 · F23 |
| `holdout` | **Rolling batched out-of-sample validation** | rolling-origin evaluation; forward chaining; reusable holdout; adaptive data analysis; batch validation | YAML standing_rules · F23 (held-out batch id) |
| `embargo` | **Purged and embargoed validation windows** | purged cross-validation; embargo; label overlap leakage | YAML standing_rules · F22 |
| `scorecard` | **Strategy registry with provenance** | strategy metadata registry; provenance tracking; research reproducibility | SVG · YAML scorecard · Section F |
| `status_shadow` | **Incubation status (paper-trade, no capital)** | strategy incubation; paper trading; shadow trading | YAML scorecard.status · F26 |
| `status_passed` | **Capital-eligible status** | strategy approval; allocation eligibility | YAML scorecard.status · F26 |
| `status_failed` | **Kept failure (placebo-eligible)** | negative results retention; control group; publication bias | YAML scorecard.status · F26 |
| `status_parked` | **Turned away at the data gate** | insufficient sample; deferred hypothesis | YAML scorecard.status · F26 · not_ready_remedy |
| `status_retired` | **Terminal decommission; returns only as a new spawn** | strategy decommissioning; alpha decay; capacity retirement | YAML scorecard.retired_rule · F26 |
| `running_score` | **Post-deployment performance tracking** | live vs backtest performance; track record updating; Bayesian updating of Sharpe | YAML running_score · F25 |
| `forward_results` | **Forward-results feedback with failure attribution** | alpha decay monitoring; root-cause attribution; live-vs-backtest divergence | SVG learning panel · YAML forward_results |

| `checklist_fields_by_station` | **Station-gated intake checklist** | pre-registration checklist; provenance capture; stage-gate process | YAML checklist_fields_by_station · Checklist A–F |
| `harness.generators` | **Synthetic data generation with known ground truth** | synthetic ground truth; stationary bootstrap; jump-diffusion stochastic volatility; regime-switching simulation | Harness YAML generators |
| `harness.planted_truth` | **Size and power testing with positive and negative controls** | test size and power; false positive rate calibration; negative controls; planted signal recovery | Harness YAML planted_truth |
| `harness.coverage` | **Simulation-based calibration (coverage checking)** | simulation-based calibration; coverage probability; rank histogram; Talts et al. | Harness YAML coverage |
| `harness.metamorphic` | **Metamorphic testing** | metamorphic relations; test oracle problem; Chen; Segura | Harness YAML metamorphic |
| `harness.mutation` | **Mutation testing** | mutation testing; fault injection; defect pins | Harness YAML mutation |
| `harness.replication` | **Replication study of published effects** | replication; out-of-sample decay; TSMOM; cross-sectional momentum; carry | Harness YAML replication |
| `harness.dashboard` | **Statistical process control dashboard** | statistical process control; Shewhart control chart; 3-sigma control limits | Harness YAML dashboard |
| `testing.router` | **Stage router (test splitter)** | staged deployment; promotion ladder; canary release | Testing YAML stages |
| `testing.paper` | **Pessimistic-fill paper trading** | conservative fill model; queue position; taker fees; partial fills | Testing YAML T1 |
| `testing.pilot` | **Live pilot at measurement size** | canary deployment; transaction cost analysis; pilot trading | Testing YAML T2 |
| `testing.twin` | **Permanent paper twin (implementation shortfall)** | implementation shortfall; Perold; paper portfolio vs real portfolio; TCA decomposition | Testing YAML meta |
| `testing.telemetry` | **Execution telemetry store (post-trade TCA)** | post-trade transaction cost analysis; fill quality; markout | Testing YAML post_test_outcomes |
| `testing.cusum` | **CUSUM sequential decay monitor** | CUSUM; sequential probability ratio test; average run length; Page 1954 | Testing YAML T-R5 |
| `testing.promotion_judge` | **Promotion judge (testing-side)** | promotion gates; demotion policy; asymmetric loss | Testing YAML promotion_judge |
| `edge_capture` | **Edge capture ratio (transfer coefficient)** | transfer coefficient; Clarke de Silva Thorley; fundamental law of active management; implementation efficiency; signal capture | Creation judge annotation · Testing decay attribution |
| `meta.verdict_ledger` | **Verdict ledger (decision audit trail)** | decision audit trail; prediction resolution; forecast verification | Calibration YAML verdict_ledger |
| `meta.channel_scoring` | **Tester calibration (alarm precision-recall & empirical coverage)** | precision recall; empirical coverage; forecast calibration; realised average run length | Calibration YAML channel_scoring |
| `meta.authority_ladder` | **Alarm authority ladder** | alarm governance; graded response; alert fatigue | Calibration YAML channel_authority_ladder |
| `meta.adversarial` | **Adversarial scenario testing (stress testing & adverse selection)** | stress testing; scenario analysis; adverse selection; reverse stress test; worst-case analysis | Calibration YAML adversarial_suite |
| `fabric.universe` | **Hierarchical universe graph with compliance baskets** (contains the Screen-on-touch compliance gate) | investable universe construction; security master; screening cache | Prospecting YAML universe_layer |
| `fabric.ladder` | **Multi-resolution attention ladder** | progressive deepening; triage; anytime algorithms; screening funnel | Prospecting YAML attention_ladder |
| `fabric.allocator` | **Restless-bandit attention index (Whittle)** | restless multi-armed bandit; Whittle index; subsidy for passivity; index policy | Prospecting YAML focus_allocator |
| `fabric.leaving` | **Patch-leaving rule (marginal value theorem)** | marginal value theorem; Charnov; optimal foraging; give-up time; information foraging | Prospecting YAML focus_allocator |
| `fabric.governor` | **Budget-vector governor (bandits with knapsacks)** | bandits with knapsacks; budgeted bandits; anytime cost constraint; resource-constrained exploration | Prospecting YAML resource_governor |
| `fabric.ledger` | **Fabric decision ledger** | decision audit trail; provenance capture; cost accounting | Prospecting YAML fabric ledger |
| `fabric.frontier` | **Prospecting frontier ledger** | search frontier; open-lead queue; value of information | Prospecting YAML edge_search_frontier |
| `fabric.router` | **Matured attribution router** (the fabric’s station on the forward-learning ring) | credit assignment; matured attribution; counterfactual evaluation | Prospecting YAML return_router |
| `truth.event_log` | **Event-sourced single source of truth** | event sourcing; append-only log; single source of truth; as-of semantics; temporal database | Truth-layer YAML architecture |
| `truth.access` | **Attributed least-privilege interface (default-grant)** | zero trust; least privilege; data provenance; audit trail; purpose limitation | Truth-layer YAML attribution |
| `truth.adaptive_accounting` | **Adaptive query accounting (reusable-holdout defence)** | adaptive data analysis; reusable holdout; query budget; Dwork | Truth-layer YAML adaptive_query_accounting |
| `truth.lineage` | **Fact lineage graph** | data lineage; provenance graph; impact analysis | Truth-layer YAML architecture |
| `doctrine.two_lane` | **Two-lane decision cadence (measurement vs adaptive research)** | decision latency; adaptive data analysis boundary; operational cadence | Streamlining YAML doctrine |
| `doctrine.flow` | **Flow control (WIP caps, pull, latency ledger)** | Little's law; theory of constraints; work-in-progress limits; cycle time | Streamlining YAML doctrine |
| `fabric.presence_screen` | **Family-conditional predictability-presence screen** | return predictability tests; anomaly presence detection; variance ratio; pooled hypothesis testing; binomial hit rate; presence-absence data | Prospecting YAML bucket_construction_screens |
| `fabric.perf_ban` | **Performance-metric ranking prohibition** | backtest overfitting; in-sample out-of-sample gap; Wiecki all that glitters; structural feature screening | Prospecting YAML bucket_construction_screens |
| `testing.scheduler` | **Deployment scheduler (slot allocation)** | portfolio slot allocation; no-idle policy; hysteresis; opportunity cost per footprint | Testing YAML deployment_scheduler · T-R15–T-R18 |
| `fabric.targeting_table` | **Targeting table (provenance-carrying instrument list)** | investable list construction; provenance; decision record | Prospecting YAML placement_ruling |
| `fabric.timeframe_labels` | **Timeframe-suitability labels (conditional)** | optimal sampling frequency; cost-to-volatility ratio; signature plot noise floor; signal persistence horizon | Prospecting P-R34 (pending) |
| `fabric.edge_family_buckets` | **Edge-family buckets (presence-profile clustering)** | presence-absence clustering; anomaly co-occurrence; portfolio sorts | Prospecting P-R33 (ratified 2026-09-02) |
| `fabric.evidence_density_floor` | **Evidence-density floor (grid expansion gate)** | exploration budget per arm; sample size per hypothesis; search space control | Prospecting bucket MC finding |
| `fabric.reserve_price` | **Reserve price (knapsack dual price)** | bandits with knapsacks dual variable; shadow price; opportunity cost of budget | Prospecting P-R11 |
| `fabric.crowding` | **Crowding penalty (comomentum)** — measured on residual returns; time-series z against own history; gated by planted test | comomentum; arbitrage capital; crowded trades; strategy crowding | Prospecting P-R13 · crowding_gate.json |
| `fabric.extractability` | **Mandate-aware extractability term** | long-only implementability; short-leg share; implementable anomaly returns; capacity | Prospecting P-R22–P-R27 |
| `fabric.pre_screener` | **Background compliance pre-screener** | pre-computation; cache warming; idle-resource scavenging; screening queue | Prospecting P-R36 |
| `fabric.family_coverage` | **Family-coverage matrix and untried-family quota** | UCB initialisation; every arm sampled once; coverage defect; exploration quota | Prospecting P-R37 (amendment 2026-09-03) |
| `fabric.condition_stamps` | **Condition stamps (priors, never gates)** | regime labels; Amihud illiquidity tier; ATR movement share; filtered labels | Prospecting P-R38 (amendment 2026-09-03) |
| `fabric.bucket_vindication` | **Bucket vindication learning loop** | hierarchical empirical Bayes; credit assignment; closed-batch timing | Prospecting P-R39 (amendment 2026-09-03) |
| `fabric.passing_vindication` | **Passing vindication vs the shadow slice** | counterfactual evaluation; one-step shrunk updates; attention demotion | Prospecting P-R40 (amendment 2026-09-03) |
| `creation.simplicity_gate` | **Simplicity gate (multi must beat 1/N)** | Ledoit–Wolf Sharpe test; 1/N naive diversification; DeMiguel–Garlappi–Uppal; studentized bootstrap | Creation R-CL-28 (amendment 2026-09-03) |
| `creation.net_exposure_decomposition` | **Net-exposure decomposition (passive · diversification · selection)** | Goyal–Jegadeesh net exposure; time-series vs cross-sectional momentum; attribution | Creation R-CL-29 (amendment 2026-09-03) |
| `testing.singles_twin` | **Singles twin and boundary composition test** | 1/N basket twin; paper-vs-paper comparison; Ledoit–Wolf Sharpe test; composition demotion | Testing T-R19 (amendment 2026-09-03) |

Rule: a new component gets its canonical label and search terms here BEFORE it appears in any other file.