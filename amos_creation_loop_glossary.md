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
| `family_conventions` | **Strategy-class conventions (pre-cutoff validation)** | pooled parameter estimation; handcrafting; parameter plateau; strategy class definition | SVG · YAML family_conventions · E15a · F19 |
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

Rule: a new component gets its canonical label and search terms here BEFORE it appears in any other file.