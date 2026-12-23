# R-CL1565 — Step 1: what the algorithmic-trading and ML literature says the creation loop's pre-registered family set should contain, and how it should be widened (survey, step 1 of the programme)


**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE,
K00:design), logged through the door this session. RESEARCH ONLY: nothing is
built, no family is admitted, `config/theme_variants.yaml` is not touched
(editing it is a governance act with a dated admission). The judge — Hansen SPA,
BHY, KC4, the held-out windows, ARCH-06 §43 G6-2 — is the UNCHANGED comparator
(R3); a change to it is §46.3 or §51's route and is not this note's.*

**Direction, verbatim.** Hussain, ledger addendum 1914: *"yes and itsone of the
most important pieces of the estate so make sure we research algo tradin and
machine learning techniques extensively to see what we can adopt and run
simulations to compare. if you cant access certain litrature, tell m so i can
get access for you"*. The target, his correction relayed by amos-assistant
2026-12-23, verbatim: *"rule checker meant thepre registered set of
shapes,families we have set which we test to capture edge"*.

## 1. Route (R4, in order)

The claim: *the family set holds no ensemble, learned, online-weighted or
regime-conditioned family, and has never been surveyed against the
literature*. FILE and QUOTE: `scripts/loop_background.py` `EFFECTS` (22 pairs,
each a single hand-written rule); `adaptive_apex/research/shape_family_map.py`
docstring, *"This is a FROZEN dictionary with a version string. Changing an
entry is a new version — a governance act with a ledger record"*.

1. Our own cached data: `research/R-F12-ensemble-rule.md` (2026-10-19) measured
   an EQUAL-WEIGHT ensemble of a family's GRID MEMBERS against pooled selection
   on 110 cells — pooled won, B − A = +0.038 Sharpe, t 1.9 (its §9). That is an
   ensemble WITHIN one family, not across families and not performance-weighted;
   it answers a different object. Its source table leaned on abstracts (its §4
   says so per row), which addendum 1833 now forbids; its D measurement stands.
2. The owners' docstrings: `shape_family_map.py` (mechanism decides, never score,
   never regime — a rule about BINDING a family, not about what families exist);
   `config/theme_variants.yaml` (a variant is admitted only by a dated ruling
   naming what it tests; cap 8, CL-254, addendum 723).
3. Provenance and scope: every map entry is CHOSEN A PRIORI on the checklist's
   family definitions (map docstring, "R1 PROVENANCE OF THE ENTRIES").
4. Consumers: the hunt spawns only what `EFFECTS` × `theme_variants` admit; an
   edge outside the set is never spawned, so no judge can pass it.
5. Store: not a defect in a record — K00:design (the search space's own shape).
6. Ledger: addendum 1914 (direction); no earlier ruling admits or refuses an
   ensemble, learned or regime-conditioned FAMILY (CL-45/CL-51/CL-361 rule the
   F12 STATION's arithmetic, not the family set).
7. External research: §4 below.

The step that answered: 1 and 2 together — the absence is real and named by the
set's own design; nothing in the record explains it as ruled.

## 2. Check what exists (S3, measured 2026-12-23 at 3666a8849)

`tools/capability_inventory.py --check`: no module for `meta_label`,
`multiplicative weight`, `gradient_boost`, `lightgbm`, `xgboost`,
`reinforcement`, `dqn`, `regime conditional`, `regime_gate`. What DOES exist
and must not be duplicated:

| exists | what it is | bearing on CL-1565 |
|---|---|---|
| `adaptive_apex/research/spec_ensemble.py` (F12 station) | trades the AVERAGED POSITION of one family's grid members; cost RATIFIED CL-361 (dated note under addendum 1285, 2026-11-17, "yes") | the within-family equal-weight ensemble — a candidate cross-family or weighted ensemble must reuse its cost arithmetic, not write a second |
| `adaptive_apex/research/fit_arms.py` + `scripts/mc_fit_arms.py` | five fitting arms (default, pooled, per-instrument, shrinkage, ensemble) on one reserved holdout | the comparator harness for "combine vs pick"; carries the forecast-combination sources (Genre et al. 2013) |
| `adaptive_apex/research/rule_library.py` `r_ratchet_vote` | full-or-flat majority vote over five ratchet horizons (one family, multi-speed) | the estate's only VOTE; equal-weight, within one family |
| `runtime/regime_estimator.py`, `runtime/cross_asset_regime.py` | causal regime labellers (per-asset and joint) | the input a regime-conditioned selector would read; none reads them to select families |
| `scripts/mc_discrimination.py`, `scripts/mc_edge_screen.py`, `scripts/mc_f12_ensemble_rule.py` | planted-edge and null-world harnesses | the simulation leg reuses these, not a new world generator |

## 3. Seed paper, checked against its full text (A11, 2026-12-23)

Huang, Li, Mei & Gong 2023, *Applied Soft Computing* 147:110802, doi
10.1016/j.asoc.2023.110802; PDF from the reading list, text extracted locally
(12 pages). Confirmed from the text:
- the weighting: each of N = 140 rules' weight moves by its day's revenue
  relative to the cross-rule mean, scaled by the day's range, with an influence
  factor N−/N, N+/N (§4.2, eqs. 13–14); weights sum to a constant;
- the split: one train/test split per market — China 2002–2011 / 2012–2022
  (§6.3), NIFTY 2009–2015 / 2015–2021 (§6.4);
- **the baselines are selected on the test set**, verbatim §6.4: *"In the test,
  MA(30,40) and TRB(25) gains the highest annual net profit among 120 MA rules
  and 20 TRB rules, respectively. Therefore MA(30,40) and TRB(25) are chosen and
  compared with CR-DQN"*;
- costs are realistic for China A-shares: 0.3% buy, 0.3% sell, 0.1% stamp
  duty, minimum fee 5 (Table 1);
- the one ablation that isolates the weighting: CR-DQN with the designed weight
  against "uni-CR-DQN" with every weight 0.007 (§6.3, Table 5).

Grade: **E** — worth pre-registering as an experiment, not evidence: single
split, test-selected baselines, no snooping control over 140 rules plus the
network's own search. What is taken: the object (a performance-weighted vote over
simple rules, judged as ONE family) and its weighting rule as a candidate.

## 4. The survey (five legs, full texts only) — PENDING

*(filled as the five research legs return; each leg's graded table, quotes,
scope, contrary source and NOT USED list is carried here in substance)*

### 4.5 How a family set is generated and widened (leg returned 2026-12-23)

Prior estate reads reused: `research/R-F04-shape-map-coverage.md` (HXZ, JKP,
Hurst–Ooi–Pedersen graded); `research/R-F04-cross-sectional-and-scoped-families.md`
(Asness, Moskowitz & Pedersen 2013); `research/R-F08-cross-rule-and-published.md`
(Harvey & Liu 2020 the other way); `research/R-CL34-uu-new-shapes.md` cites HLZ
from its abstract only — this leg read HLZ in full. **All quotes in this leg are
RELAYED** (text renderings via the fetch tool's summariser, not checked against
the PDF page): refetch_check owed before any is cited outside this note.

| source (full text) | grade | finding, quote, scope |
|---|---|---|
| Sullivan, Timmermann & White 1999, JF | A | 7,846 rules 1897–1986, snooping-adjusted; in-sample best rule *"p-values less than 0.002"* (p.1663); OOS p.1648 *"scant evidence that technical trading rules were of any economic value during the period 1987–1996"*. Universe: *"filter rules, moving averages, support and resistance, channel breakouts, and on-balance volume averages"* |
| Bajgrowicz & Scaillet 2012, JFE | A | see §4.1; §5 *"investors could not have reasonably anticipated which rules would generate positive returns"*; *"One-way transaction costs of less than 5–35 basis points suffice to offset any out-of-sample performance."* |
| Allen & Karjalainen 1999, JFE | A | genetic programming, S&P 1929–1995; §4 p.268 *"Out of sample, the rules do not earn excess returns over a simple buy-and-hold strategy after transaction costs"* |
| Neely, Ulrich & Weller, St Louis Fed WP 2006-046B (JFQA 2009) | A | 10 USD crosses 1973–2005 incl. GP and Markov-switching rules; MA/filter profits *"had disappeared by the early 1990s"* but *"the excess returns of the 1970s and 1980s were genuine"*; less-studied rules *"have probably not completely disappeared"* — decay by market learning, not mining |
| Wei, Kyriakou, Sermpinis & Stasinakis 2024, IJFE (Glasgow eprints) | A, single study | crypto, 7,846 TA rules + 59 fundamental factors, net of Binance costs 2015–2022: *"only one out of 59 FA factors and one out of the 15 top performing TA rules possess genuine forecasting ability"* |
| Kakushadze 2016, "101 Formulaic Alphas", arXiv 1601.00991 | B — written from WorldQuant, whose production alphas these are | *"real-life trading alphas used in production"*, holding 0.6–6.4 days, mean pairwise correlation 15.9%; figures *"exclusive of any trading or transaction costs"*; IS/OOS unstated |
| AlphaGen, Yu et al. KDD 2023, arXiv 2306.12964 | E | RL formula mining, CSI300 test IC 0.0725 vs filtered GP 0.0183, 10 seeds, no significance test; §4.4 *"does not explicitly optimize towards the absolute returns"* |
| Moskowitz, Ooi & Pedersen 2012, JFE | A (AQR authors; AQR sells trend funds) | 52 of 58 futures significant; *"persistence in returns for one to 12 months that partially reverses over longer horizons"*; 1985–2009 |
| Hurst, Ooi & Pedersen 2017, JPM | B — AQR sells managed-futures funds | 67 markets 1880–2016, 1/3/12-month blend, *"performed well in each decade for more than a century"*; *"not claiming… implementable back in the 1880s"* |
| Koijen, Moskowitz, Pedersen & Vrugt, "Carry" (2012 draft; JFE published) | A as published (AQR authors) | carry = *"expected return assuming its price does not change"*; Sharpe 0.62–0.93 within class, 1.49 diversified; *"Global carry returns tend to be low during global recessions"*; no crypto |
| Frazzini & Pedersen, BAB (2013 draft; JFE 2014) | A (replicated as JKP's low-risk theme; AQR) | US BAB Sharpe *"0.78 between 1926 and March 2012"*; Treasuries 0.81, credit 0.82, futures 0.11–0.51 |
| Hou, Xue & Zhang, "Replicating Anomalies" (2017 NBER draft) | A | *"Out of 447 anomalies, 286 (64%) are insignificant at the 5% level"*; 85% at \|t\|≥3; momentum 35% insignificant, trading frictions 93% |
| Jensen, Kelly & Pedersen 2023, JF (publisher's version) | A | Bayesian replication 82.4% of 153 factors in 93 countries; weakest *"'low leverage' and 'size'"*; p.4 *"common frequentist MT corrections can be unnecessarily crude"* |
| Harvey, Liu & Zhu 2016, RFS | A | hurdle *"t-statistic greater than 3.0"*; *"A factor derived from a theory should have a lower hurdle than a factor discovered from a purely empirical exercise."*; BHY *"allows the procedure to work under arbitrary dependency"* |

**Leg verdict.** Large mined rule universes fail out of sample after costs
(STW, Bajgrowicz–Scaillet, Allen–Karjalainen, and Wei et al. on CRYPTO, net of
Binance costs: one rule of the top 15 survives). Mining procedures (GP, formulaic
alphas, RL mining) have no cost-net OOS evidence that passes our bar. What
replicates across classes and a century is a short list of mechanism-backed
families: TS momentum (present), carry (ABSENT), low risk/BAB (partly present as
`low_vol_rank`), value (present as stretch_reversion on price only). The
procedure the A evidence supports for widening is HLZ's: theory-motivated
families face a lower hurdle than mined ones; mined additions face t ≥ 3 and a
BHY-style control across everything tried.

**NOT USED (generation leg), DOIs Crossref-checked.** Brock, Lakonishok & LeBaron
1992, 10.1111/j.1540-6261.1992.tb04681.x; Hsu & Kuan 2005,
10.1093/jjfinec/nbi026; Hsu, Taylor & Wang 2016, 10.1016/j.jinteco.2016.03.012;
Park & Irwin 2007, 10.1111/j.1467-6419.2007.00519.x; Neely, Weller & Dittmar
1997, 10.2307/2331231; Hudson & Urquhart, "Technical trading and
cryptocurrencies", 10.1007/s10479-019-03357-1 (open access but every copy
blocked).

### 4.1 Rule ensembles and online weighting (leg returned 2026-12-23)

R-F12's §4 cited Bajgrowicz & Scaillet from its abstract; this leg read it in
full.

| source | grade | finding, quote, scope |
|---|---|---|
| Bajgrowicz & Scaillet, JFE 106 (2012) 473–491, doi 10.1016/j.jfineco.2012.06.001 (open copy on K. Sheppard's teaching page) | A | DJIA daily 1897–2011, 6 subperiods, 7,846 STW rules; each month select by FDR+ at 10% on the previous month, pool signals equal-weight (a net vote), test the next month. Zero-cost OOS Sharpe (Table 4): ensemble beats the best single rule in 3 of 6 periods (0.47/0.03, 0.55/0.12, −0.31/−0.59), loses in 3 (0.01/0.09, −0.34/0.08, −0.74/−0.27). Table 5: 0–35 bps one-way erases the gain. §5 *"the out-of-sample performance is negative in most cases throughout the recent periods"*; *"less than 5% of the rules remain in the portfolio after the first rebalancing"*; §2.3 *"Setting more weight on the better rules has an effect very similar to reducing the FDR target level to keep fewer rules."*; §4 *"Transaction costs must be treated as endogenous and not exogenous to the selection process."* |
| Hassanniakalager, Sermpinis & Stasinakis, J. Empirical Finance 63 (2021) 230–251, doi 10.1016/j.jempfin.2021.07.006 (accepted version, Glasgow eprints) | E (one study) | EUR/USD, GBP/USD, USD/JPY daily 2010–2016, four 3-year IS / 1-year OOS exercises; 7,846 rules through Romano–Wolf; 3 bps/trade. Dynamic model averaging (DMA) over the top 15 rules: 6.25%/yr, Sharpe 0.64; the SIMPLE AVERAGE of the same 15: 0.07%, Sharpe 0.00 (Table 6). §4.2 *"In trading, model averaging almost always works better than model selection."* BUT: no comparison against the single best rule; forgetting factors chosen in-sample from {0.90, 0.95, 0.99, 1} (fn 6 *"based on the best performance measured in the IS"*) with no snooping control over combiner configurations; DMA trades 62–74×/yr vs 25 (Table 7); 3 bps is far below our crypto registry |
| Murphy & Gebbie, arXiv 1903.02228 | E (preprint) | wealth-proportional weights over 17 strategy types × lookbacks × clusters on JSE stocks, daily 2005–2016 and 5-min H1 2018, sqrt impact + direct costs: *"The (low frequency) daily sampled strategies fail the arbitrage tests after costs."*; §6 *"The current design of the algorithm is not yet ready to be traded on live market data."* Benchmarked against BCRP, not the best expert |

**Leg verdict.** Under persistence, costs and a snooping control jointly, an
EQUAL-WEIGHT vote does not reliably beat the best single rule (A, F1) — and our
own R-F12 measurement agrees (pooled beat the equal-weight grid ensemble, t
1.9). A LEARNED weighting (DMA with forgetting) beat the simple average after
low costs in one E study, never against the best rule and with its combiner
tuned in-sample. **No full-text study of Hedge / multiplicative weights over
trading rules was found** (two searches named in the return), so a learning
rate has no source: any η is chosen a priori and must be counted as trials. No
source tests crypto. Design points carried: costs INSIDE selection (F1 §4);
forgetting half-lives λ 0.99 / 0.95 / 0.90 ≈ 69 / 14 / 6 periods (F2 §2.3);
weighting ≈ keeping fewer rules (F1 §2.3) — i.e. a weighted ensemble and a
stricter selection are near-substitutes, which bears directly on whether a
weighted family is NEW search space or a re-expression of the judge's own
selection.

**NOT USED (ensemble leg), DOIs Crossref-checked unless stated.** Sullivan,
Timmermann & White 1999, J. Finance, 10.1111/0022-1082.00163 (open copy
undecodable by the leg — to be re-tried locally); Hsu, Hsu & Kuan 2010, JEF,
10.1016/j.jempfin.2010.01.001; Rink 2023, 10.1007/s11408-023-00433-2 (Springer
sign-in); Timmermann 2006, Handbook chapter "Forecast Combinations",
10.1016/S1574-0706(05)01004-9. Open but not yet read: Zarrabi, Snaith & Coakley
2017, IRFA, 10.1016/j.irfa.2016.12.010; Neely, Rapach, Tu & Zhou 2014, Mgmt Sci,
10.1287/mnsc.2013.1838 (Crossref 429, unconfirmed); Li & Hoi, arXiv 1212.2129
(first 100k chars only, no cost results there).

### 4.2 Supervised ML: trees, GBM, regularised linear, shallow nets (leg returned 2026-12-23)

Prior estate reads: Gu, Kelly & Xiu cited only as the opposing source in
`research/R-F08-hunt-by-shape.md` and `research/R-CL34-uu-new-shapes.md`; nothing
in the store measures ML net of costs.

| source | grade | finding, quote, scope |
|---|---|---|
| Gu, Kelly & Xiu 2020, RFS 33(5) 2223, Oxford open page | A — **quotes RELAYED** through the fetch tool's summariser (the PDF did not render); refetch_check owed before any figure is cited outside this note | US equities monthly 1957–2016, test 1987–2016, expanding window, yearly refit, 920 features (price AND fundamental). OOS monthly R²: OLS-3 0.16%, ENet 0.11%, PCR/PLS 0.26–0.27%, RF 0.33%, GBRT 0.34%, NN3 0.40%. VW long-short Sharpe NN4 1.35, RF 0.98, GBRT 0.81, OLS-3 0.61, ENet 0.39 (EW NN4 2.45) — GROSS; NN turnover *"between 110% and 130% per month"*; *"the short side of all portfolios is essentially flat in the post-2000 sample"* |
| Krauss, Do & Huck, FAU DP 03/2016 (working paper of EJOR 2017, doi 10.1016/j.ejor.2016.10.031) | A (as published; WP read) | S&P 500 constituents daily 1992–2015, survivor-free, 31 lagged returns, 750-day train / 250 trade. Ensemble 0.45%/day gross, 0.25% after 5 bps/half-turn, Sharpe 1.81 — but 2010–2015, p.19: *"All base learners and the ensemble produce negative annualized returns ranging between -14 and -25 percent p.a. after transaction costs"*; *"some structure is detected, but the effects are not large enough to construct a profitable strategy."* 2008 alone +681%. Loads 0.95 on reversal (p.17); R(1)–R(5) dominate. No linear benchmark |
| Jaquart dissertation, KIT 2022, ch. 2.3 (draft of JFDS 2022) | E | top-100 coins daily 2018–2022, 5 rolling 500/150/150-day periods, 27 lagged returns, 15 bps/half-turn: net Sharpe k=5 LSTM 3.23, GRU 3.12, **logistic regression 2.74**, RF 2.73, GBC 2.49, market 1.33. p.74 *"The substantial advantage of the RF over the LR in terms of accuracy (59.3% vs. 57.5%) notably does not translate into a more favorable Sharpe ratio"*; p.76 *"primarily driven by the long-side"* (short leg RF ≈ 0.00, GBC −0.31); p.76 *"we assume to be able to, on average, buy and sell cryptocurrencies at mid-price"* — no short costs, CoinGecko-aggregated prices |
| Jaquart ch. 2.2 (= JFDS 2021) | A, one short sample | BTC minute data Mar–Dec 2019, 3-month test, accuracy 50.9–56.0%; p.48 *"considering transaction costs of 30 bps per round-trip, trading performance becomes negative for all methods."* |
| Filippou, Rapach, Taylor & Zhou, WP 2 July 2021 | E (not peer-reviewed as read) | G10 FX monthly, test 1995–2020, expanding monthly refit, 70 macro/financial predictors (no technicals). OOS R²: OLS −9.21%, ENet 1.48%, DNN 1.85%, ensemble 1.88%. Carry Sharpe at full bid-ask: ENet 0.56, DNN 0.55, plain carry 0.26; gains concentrated after 2008 |

**Leg verdict.** Every positive result shrinks over time and depends on the cost
assumption. Its gain sits in crises, the long leg and less liquid names. A
REGULARISED LINEAR model on the same features matches the nonlinear ones in
net, tradable terms (Jaquart: LR 2.74 vs RF 2.73; Filippou: ENet 0.56 vs DNN
0.55). On daily data the learned signal mostly rediscovers short-term reversal
and momentum (Krauss: 0.95 reversal loading). **Cost scale:** the registry's
Kraken BTC-USD taker is 80 bps/side — read from the code, not CLAUDE.md:
`execution/cost_registry.py` `kraken_btc_usd_spot_taker_v2()`, `commission_bps=80.0`,
effective 2026-07-31, open-ended, no later version registered (A11, 2026-12-23). That
is 16× Krauss's 5 bps and over 5× Jaquart's 15 bps (A11's arithmetic, not a
measurement). **A model over our OWN rules' signals as features: no study
found** — E, an experiment to pre-register.

**NOT USED (ML leg), DOIs Crossref-checked.** Avramov, Cheng & Metzker 2023,
Mgmt Sci, 10.1287/mnsc.2022.4449 (SSRN 403, CUHK copy behind a bot check) —
**the key contrary source, to be asked of Hussain**; Jaquart, Köpke & Weinhardt
2022, JFDS, 10.1016/j.jfds.2022.12.001 (ScienceDirect 403; dissertation draft
read instead); Krauss et al. EJOR 2017 published version (WP read). Not fetched:
Jensen, Kelly, Malamud & Pedersen (RFS forthcoming); Fieberg et al. (JFQA,
CTREND).

### 4.4 Meta-labelling and regime-conditioned selection (leg returned 2026-12-23)

Prior estate reads: `research/R-CL04-regime-sizing-multipliers.md` (Nystrup
2015/2018 and Ang & Bekaert as abstract-only, NOT USED; its own gate found that
even HINDSIGHT regime tiers beat only 72% of placebo rotations — our D
measurement); `research/R-CL719-regime-lag-door.md` (Ang & Timmermann for
unavoidable lag). Nothing in `research/` covers meta-labelling. Quotes below
came through the fetch tool's extraction of the full text.

| source | grade | finding, quote, scope |
|---|---|---|
| S1 Shu, Yu & Mulvey, arXiv 2402.05272v3 (J. Asset Mgmt 25(5) 2024) | E (one study) | 0/1 index timing by a statistical jump model, 1990–2023, 10 bps one-way, *"we assume a one-day delay"*, rolling 3000-day refit, penalty tuned monthly on an 8-year validation window. Sharpe vs buy-and-hold: S&P 0.68/0.48, DAX 0.44/0.30, Nikkei 0.31/0.12. Detection *"a latency of approximately half a month"* (§3.4.2). Jump penalty cut turnover 141% → 44% vs HMM. Its OWN HMM arm: CAGR below buy-and-hold on S&P (8.5 vs 10.2%) and DAX (6.4 vs 6.8%) |
| S2 Shu, Mulvey et al., arXiv 2406.09578v1 (read 100k of 131k chars) | E (preprint) | 12 assets, OOS 2007–2023, 5 bps, labels *"shifted forward by one day"*; Sharpe LargeCap 0.50 → 0.79, EM 0.20 → 0.85, gold 0.43 → 0.31 (worse). Training labels are jump-model fits over each window — hindsight INSIDE the window (Sec. 3.3 fn 8). *"Admittedly, the regime forecasts are not perfect."* |
| S3 Singh & Joubert, Hudson & Thames blog | B — sells MlFinLab (subscription library on López de Prado's book), ArbitrageLab, PortfolioLab, courses | E-mini OOS 2018–2019: precision mean-reversion 0.17 → 0.20, trend 0.48 → 0.54; *"have yet to add a bet sizing component"*; with a poor primary *"meta-labeling would likely only reduce the downside"*. Two rules, one instrument, ~1 year, no costs, no net Sharpe |
| S4 OpenQuant meta-labelling runbook | C for markets (synthetic), E as a design; sells nothing | planted-regime synthetic, *"net of 5 bps per unit of one-way turnover"*, purged 5-fold OOF: net Sharpe 0.35 primary / 0.78 meta / 1.27 oracle; 30 paths mean gain +0.14 (t 2.7) vs oracle +0.82; no-edge control: meta rejects 88% of bets, net Sharpe stays −0.60; *"Higher net Sharpe did not imply higher F1."*; *"not yet reviewed by a human"* |
| S5 Deng, arXiv 2612.08107v1 | C for this question | no primary-vs-meta comparison, no costs |

**Leg verdict.** Regime TIMING of one asset survives a one-day delay and costs
in two E-grade studies from one group, with a half-month detection lag and a
method dependence (their own HMM arm loses). **No source read compares
regime-based selection AMONG a fixed set of rule families against the same
rules held unconditionally** — which is the estate's object — so that question
is open in the literature as read, and our own R-CL04 gate is the nearest
measurement (hindsight tiers beat 72% of placebos: weak). Meta-labelling: one
B (no costs) and one synthetic C/E; the synthetic result is the useful one as a
DESIGN — it captures about a sixth of the oracle gain and cannot rescue a
no-edge rule. Design points carried: ≥1 bar delay; online (causal) labels only;
purged out-of-fold meta probabilities; judge on net Sharpe, never F1; a no-edge
control in every run.

**NOT USED (meta/regime leg), DOIs Crossref-checked unless stated.** Ang &
Timmermann 2012, Annu. Rev. Fin. Econ. 4, 10.1146/annurev-financial-110311-101808
(NBER pdf 403); Joubert 2022, JFDS, 10.3905/jfds.2022.1.098 (by title query);
Meyer, Barziy & Joubert 2023, JFDS, 10.3905/jfds.2023.1.119; Nystrup, Madsen &
Lindström, Quant. Finance 18(1), 10.1080/14697688.2017.1342857; López de Prado,
AFML (Wiley 2018, commercial, DOI not checked — Crossref 429); Dacco & Satchell
1999, J. Forecasting 18(1) (DOI not checked). PDF-only sources the leg could
not extract (Bulla et al. MPRA 21154; Bessec & Bouabdallah econwpa 0503018;
Timmermann's rady.ucsd.edu pdf; Verma et al. arXiv 2605.27848) are re-tried by
this session with local pypdf before any is marked unreachable.

**Re-tried locally by A11, 2026-12-23 (pypdf, full text, files in the job
scratchpad):**
- **Bulla, Mergner, Bulla, Sesboüé & Chesneau 2010, MPRA 21154** — grade E
  (working paper; one author at Quoniam Asset Management, an asset manager).
  Regime TIMING of DAX, DJIA, NASDAQ 100, Nikkei and S&P 500, daily, ~40 years;
  OOS by a rolling n = 2000 HMM refit, Viterbi state predicted for t+1, a median
  filter k = 6 (§3.2: *"the predicted state at time t + 1 is given by…
  median"*), and *"transaction costs are ﬁxed at 10 basis points (0.10%) for a
  one-way trade"*. Abstract's result, confirmed in the body: *"annualized excess
  returns attain 18.5 to 201.6 basis points"*. Its own literature review is the
  contrary leg: *"Bauer et al. (2004) point out that substantial parts of the
  excess returns disappear after accounting for transaction costs"*. The
  filter cut switches 2–3× (Table 4: S&P 500 134 → 46).
- **Verma, Putri & Lesupi 2025, arXiv 2605.27848** — grade C (independent
  researchers, no costs: *"Transaction costs are set to zero in this baseline
  specification"*). Its Table 6, full sample: RL Sharpe 0.83, top-1 regime
  rotation 0.79, 60/40 rotation 0.82, **monthly equal weight 0.83**, SPY
  buy-and-hold 0.65. **The leg's second-hand note was wrong**: SPY does NOT
  have the higher Sharpe; equal weight ties the regime/RL arms. That tie is the
  finding: regime rotation across three assets did not beat 1/N before costs.
- Bessec & Bouabdallah and Timmermann's rady pdf: not re-tried yet.

### 4.3 Reinforcement-learning agents (leg returned 2026-12-23)

Prior estate reads reused, not redone: Henderson and Agarwal in
`research/R-CL1524-fresh-collapsed-four-steps.md`; Gort in
`research/R-CL1269-gate/sources_legs_2026-12-11.md`; the 2026-12-09 review of
Huang 2023 in `research/R-CREATION-YIELD-2026-12-09.md` ("same-bar fills…
baselines picked on the test set, one run").

| source (full text, arXiv html unless noted) | grade | finding, quote, scope |
|---|---|---|
| Zhang, Zohren & Roberts, arXiv 1911.10107 | E | OOS Sharpe DQN 1.288, A2C 1.050 vs Sign(R) 0.441, long-only 0.058; §4.1 *"We retrain our model at every 5 years, using all data available up to that point."* 50 futures 2005–2019 daily, test 2011–2019, 2 bp train cost, §4.4 to 25 bp. No seeds, no snooping control, hyperparameter search unstated; on equity indices long-only 0.688 beats DQN 0.648 |
| Théate & Ernst, TDQN, arXiv 2004.06627v3 (read to 100k of 110k chars) | E | mean Sharpe 0.404 vs buy-and-hold 0.369, strictly best on 7 of 30; §6.3 *"the DRL trading strategy only barely surpasses the buy and hold strategy"*; §6.2 *"the substantial variance which may result in selecting poorly performing policies"*. 30 stocks/indices daily, one split 2012–17/2018–19, 0.1% cost; tables internally inconsistent (Tesla 0.261 vs 0.621) |
| Liu et al., FinRL, arXiv 2011.09607v2 | C | library showcase; Dow 30, 2019-01 to 2020-09; costs unstated, no seeds, no test |
| Gort et al., arXiv 2209.05559 | E | every agent lost in test (best PPO −34.96% vs equal weight −47.78%); *"we train with H=50 different sets of hyperparameters"*; 10 coins 5-min, one window, 0.3% cost; PBO 8.0% (CPCV) vs 17.5% (walk-forward) |
| André & Coqueret, arXiv 2011.05381v3 (read to 100k of 169k chars) | E | RL 1.08–1.2%/month vs 1/N 1.14%, t-test p 0.82–0.998; *"all portfolios remain somewhat in the vicinity of the 1/N benchmark"*; *"corroborates the sensitivity of RL algorithms to random seeds"*. 100 US stocks monthly 2000–2020, 50 bp/turnover |
| Henderson et al., arXiv 1709.06560v3 | A (seed-variance finding replicated by Agarwal et al., graded in the estate's store) | *"statistically different distributions just from varying random seeds"*; *"many trials must be run with different random seeds when comparing performance"*. MuJoCo, not finance |
| Hambly, Xu & Yang survey, arXiv 2112.04553v4; Pricope review, arXiv 2106.00123 | survey, not graded | Hambly §5 *"general RL algorithms tend to overfit"*; Pricope: *"experiments conducted in unrealistic settings"*, *"no decent profitability level was obtained"* (Pricope's quote is from its abstract and is NOT USED as evidence under addendum 1833) |
| Wang & Klabjan, arXiv 2309.00626 (the contrary source) | E | §6.1 ensemble policy *"outperforms… the buy and hold strategy by 23%"*, but §3.1 assumes *"negligible bid ask spread"* and models NO costs; 5 coins hourly, 208 weekly rolling tests 2018–2022 |

**Leg verdict.** No source meets all four of: pre-registered OOS, net of costs,
multiple seeds, and a snooping control. Where a study clears most of that bar,
the edge shrinks to the simple baseline (Théate vs buy-and-hold, André &
Coqueret vs 1/N); each positive result fails at least one leg. No dedicated
reproduction study of RL trading results was found (two searches named in the
leg's return).

**NOT USED (RL leg).** Aarnio, Turku thesis (HTTP 403, no DOI); Research Square
rs-9824202 v1 (no text layer, no DOI checked); the journal versions of Zhang
(J. Financial Data Science), Théate (Expert Systems with Applications) and
Hambly (Mathematical Finance): arXiv texts were read instead, and their DOIs
are still to be Crossref-checked before any ask goes to Hussain.

## 5. The survey's map — what the literature says the set should contain

Grades are of the EVIDENCE for each technique as read (A/B/C/E, addendum 411).
"In the set" is the code at 3666a8849.

| technique | in the set today | best evidence read | net-of-cost OOS verdict | what the evidence says the set should do |
|---|---|---|---|---|
| Equal-weight vote over rules | `ratchet_vote` (one family, five horizons); F12 station (one family's grid) | A (Bajgrowicz–Scaillet) + our D (R-F12, pooled beats equal-weight, t 1.9) | does NOT reliably beat the best single rule; costs erase it | do not add a cross-family equal-weight vote as a family on this evidence alone |
| Performance-weighted / online ensemble (DMA, Hedge, the seed's CR vote) | absent | E (Hassanniakalager et al.: DMA ≫ simple average at 3 bps, never vs best rule); seed paper E | open — untested vs the best rule, untested at crypto costs; no source for a Hedge learning rate | SIMULATE: the one ensemble form with any positive cost-net evidence, and the seed's own object |
| Supervised ML on price features (RF, GBM, nets) | absent | A (Gu–Kelly–Xiu gross; Krauss) + E (Jaquart, Filippou) | gains decay (Krauss negative 2010–15 after 5 bps), sit in crises and the long leg; nonlinear ≈ regularised linear net | if added, the LINEAR regularised model is the honest first arm; a tree arm only as comparator |
| A learned model over OUR rules' signals as features | absent | none found (E) | unknown | SIMULATE: no study exists, and it is the direct "learned family over the set" object |
| Meta-labelling wrapper on an existing rule | absent | B (Hudson & Thames, no costs) + C/E (synthetic) | ~1/6 of oracle gain on synthetic; cannot rescue a no-edge rule | SIMULATE as a turnover/filter wrapper: at 80 bps/side, cutting bad trades is where a gain would come from |
| Regime-conditioned family SELECTION | absent (estimators exist: `runtime/regime_estimator.py`, `cross_asset_regime.py`) | E (Shu–Mulvey timing, one group; Bulla E; Verma C ties 1/N); our D (R-CL04: hindsight tiers beat 72% of placebos) | regime TIMING of one asset survives 1-day delay in E studies; SELECTION among rule families is untested in any source read | SIMULATE: a literature gap the estate can measure directly, with its own causal labels |
| RL agents (DQN, PPO, A2C) | absent | E at best; Henderson A on seed variance | no source meets pre-registered OOS + costs + seeds + snooping; where close, ≈ baseline | DEFER: lowest evidence, highest trial count; revisit only if the cheaper learned arms show signal |
| Mined rules (GP, formulaic alphas, RL alpha mining) | absent | A AGAINST (Allen–Karjalainen; STW; Wei et al. crypto) | fail OOS after costs | DEFER; if ever tried, HLZ's t ≥ 3 hurdle and BHY over everything mined |
| Carry (FX rate differential; crypto funding/basis) | ABSENT — no family, no funding feed (`capability_inventory --check funding/carry`, 2026-12-23) | A across four classes (Koijen et al.); crypto UNSOURCED | replicates across classes; recession drawdowns | a MECHANISM family the set lacks; a data question first (no funding-rate or rate-differential feed) — a separate row, not a simulation now |
| Low risk / BAB | partly: `low_vol_rank` (XS low vol) | A (Frazzini–Pedersen; JKP replicates) | replicates in equities/Treasuries, weak in futures | present in substance; no action |
| Volume (OBV) and support/resistance | `volume_spike`, `filter_rule` present; OBV and S/R absent | A that they were TESTED (STW), not that they work OOS | fail OOS with the rest of the universe | no action |

## 6. The first simulations — 4 techniques, with reasons

Order is by (evidence that it might add edge) × (cheapness to test honestly on
our own harness) × (how directly it answers his question). Every one is judged
by the EXISTING judge, unchanged; every configuration tried is counted as a
trial; planted-edge and null worlds first (`scripts/mc_discrimination.py`,
`scripts/mc_f12_ensemble_rule.py` harnesses), then our stores; registry costs
read from `execution/cost_registry.py` at the run date.

1. **Performance-weighted cross-family ensemble** (DMA-style forgetting, and the
   seed's CR weighting as a second arm) over the existing families' signals on
   one instrument, against (a) the best single family chosen on development
   (pooled, R-F12's winner) and (b) the equal-weight vote. WHY: it is the seed
   paper's idea and the only ensemble form with positive cost-net evidence (E),
   never tested against the best rule or at crypto costs; and Bajgrowicz–Scaillet
   §2.3 predicts weighting ≈ stricter selection, so the simulation also answers
   whether it is NEW search space or the judge's selection re-expressed.
   Reuses `spec_ensemble`'s position-averaging cost arithmetic (CL-361 ruled).
2. **A regularised linear learned family over our own rules' signals**
   (L1/elastic-net logistic on the family signals + 1–5 bar lagged returns;
   an RF arm as comparator only). WHY: no study exists of this object (E);
   linear ≈ nonlinear net in every source that compared them (Jaquart, Filippou);
   it is the cheapest honest "learned rule"; its trial count is small and
   countable.
3. **Regime-conditioned family selection** using the estate's own causal labels,
   ≥1-bar delay, against the same families held unconditionally. WHY: no source
   read tests selection among rule families — a genuine gap; the estimators exist
   and are causal; our own R-CL04 measurement predicts a weak result, which the
   simulation either confirms or overturns.
4. **Meta-labelling as a trade filter** on the strongest existing families, with
   purged out-of-fold probabilities, judged on net Sharpe (never F1), with a
   no-edge control. WHY: at 80 bps/side the gain, if any, comes from trades NOT
   taken; the synthetic E evidence gives a falsifiable expectation (about a
   sixth of the oracle gain; zero rescue of a no-edge rule).

**Not simulated first, with reasons:** RL (no source clears the bar; seed
variance A-graded; highest trial count); mined rules (A evidence against, on
crypto too); carry (needs a data feed the estate does not have — logged as its
own question, not simulated on a proxy).

## 7. Reconciliation (step 9)

- **Code vs research.** The code holds two equal-weight ensembles (station,
  `ratchet_vote`); the research (A) says equal-weight votes do not beat the best
  rule after costs, and R-F12's own D measurement agrees. No disagreement — the
  code's ensembles are within-family cost devices, not claims of new edge.
- **Vault vs research.** `shape_family_map.py`'s rule "mechanism decides, never
  score, never regime" governs BINDING a family. A regime-conditioned or
  performance-weighted family would be a family whose POSITION depends on regime
  or score — not a binding by score. Stated so the simulation is not mistaken
  for re-opening that rule; whether such a family is admissible at all is
  Hussain's, through `theme_variants.yaml`'s dated admission.
- **Research vs research.** HLZ (t ≥ 3, BHY) against JKP (*"unnecessarily
  crude"*): they grade different objects (mined vs theory-backed); HLZ's own text
  says theory-motivated families take a lower hurdle. The estate's judge is
  unchanged either way.
- **Why they disagree where they do:** the positive ML/ensemble results are
  almost all at 2–15 bps one-way; our crypto cost is 80 bps/side. That is a
  cost difference (addendum 411 checklist item), not a contradiction.

**Agreement:** the three legs agree that equal-weight voting and mined rules add
nothing net of costs, and that what replicates is a short list of
mechanism-backed families. They DISAGREE on learned weighting and learned models,
where the only positive evidence is low-cost and the estate's own question
(a model over its own rule set) is untested anywhere — which is why those are
the simulations.

## 8. Literature asks (addendum 1833) — to Hussain through amos-assistant

Highest value first; each DOI Crossref-checked by the leg that listed it:
1. Avramov, Cheng & Metzker 2023, "Machine Learning vs. Economic Restrictions", Management Science — 10.1287/mnsc.2022.4449 (the key contrary source on ML net of frictions)
2. Hsu, Taylor & Wang 2016, "Technical trading: Is it still beating the foreign exchange market?", J. Int. Econ. — 10.1016/j.jinteco.2016.03.012
3. Hudson & Urquhart, "Technical trading and cryptocurrencies", Annals of OR — 10.1007/s10479-019-03357-1 (open access; every copy was blocked to the fetcher)
4. Joubert 2022, "Meta-Labeling: Theory and Framework", JFDS — 10.3905/jfds.2022.1.098
5. Timmermann 2006, "Forecast Combinations", Handbook of Economic Forecasting — 10.1016/S1574-0706(05)01004-9
6. Ang & Timmermann 2012, "Regime Changes and Financial Markets", Annu. Rev. Fin. Econ. — 10.1146/annurev-financial-110311-101808

## 9. Leftovers

- Relayed quotes (§4.2 Gu–Kelly–Xiu; all of §4.5) — `LIMIT — refetch_check owed before any is cited outside this note`
- No Hedge / multiplicative-weights trading study found; any learning rate is a priori and counted as trials — `LIMIT — stated in §4.1`
- Carry is absent and has no data feed — `LIMIT — a separate row once the survey is reported`
- Simulations 1–4 are not yet pre-registered — `LIMIT — next step on this hand, its own note`

**Simulation leg:** scripts/mc_cl1565_weighted_ensemble.py (the first of the four simulations §6 names; the others are scripts/mc_cl1565_learned_linear.py and scripts/mc_cl1565_regime_selection.py)


### Graded sources this note stands on (grade first; each read in full, survey legs of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| A | Sullivan, Timmermann & White 1999, J. Finance, doi 10.1111/0022-1082.00163 | full text (relayed), survey §4.5 |
| A | Henderson et al. 2018, arXiv 1709.06560v3 (seed variance; replicated) | full text, survey §4.3 |
| A | Krauss, Do & Huck, EJOR 2017 (working paper FAU DP 03/2016) | full text, survey §4.2 |

## 10. Dated note, 2026-12-23 ~13:00Z (session A11): what N = 5 can and cannot say — the power of simulations 1-3, and a correction of the figure sent to amos-assistant

*Raised by amos-assistant (ask 2 of 2026-12-23 ~06:00Z, "negatives may be weak — planted power checks failed"). Checked by reading the three committed real records, not from memory.*

**The measurement (derived from data: `artifacts/cl1565_sim1/real_2026-12-23.json`, `artifacts/cl1565_sim2/real_2026-12-23.json`, `artifacts/cl1565_sim3/real_2026-12-23.json`, field `across_vs_B`).** Over CL-18's five series the paired standard error of (arm holdout Sharpe − B holdout Sharpe) is 0.067 (CR) to 0.215 (E95); sim 2 0.147-0.212; sim 3 0.125. The per-series standard deviation of the difference is se x sqrt(5): 0.15 (CR), 0.26 (H1) to 0.48 (E95); sim 2 0.33-0.47; sim 3 0.28.

**What that can detect.** At a two-sided 5% test with 80% power the minimum detectable mean difference is (1.96 + 0.84) x se = 2.8 x se: **0.19 to 0.60 Sharpe at N = 5**. So:
- **Sims 2 and 3 are not weak in the way asked.** Sim 2's learners lost by 0.35-0.65 (t -2.3 to -3.4), and both sims 2 and 3 lost to B INSIDE planted worlds where B could see the edge (sim 2: K1/K2 RED; sim 3: K1/K2 RED) — evidence about the technique, not about the sample.
- **Sim 1 cannot speak to a small gain.** In its own favourable (rotating) world forgetting gained only +0.10 to +0.24 Sharpe, below the 0.19-0.60 the five-series test can see. "MIXED / worse" at N = 5 does not rule out a gain of that size. **NOT TESTABLE AT N = 5** is the honest reading of sim 1 for small effects.

**Correction of the figure sent to amos-assistant at ~06:00Z.** That answer said N ~125-300 series are needed for a minimum detectable difference of 0.1 Sharpe. Recomputed from the formula N = (2.8 x sd / 0.1)^2 with the per-series sd above (excluding CR and V, which no reading turns on): **N ≈ 53 (sd 0.26) to 181 (sd 0.48) if the series were independent**, and more by the design effect 1 + (N − 1)ρ̄ where ρ̄ is the mean cross-series correlation of the arm-minus-B streams, which was not measured then. The 125-300 range assumed sd 0.4-0.6 and is superseded by this line; the order of magnitude, a panel of hundreds rather than five, stands.

**What follows (next on this hand, before simulation 4):** a pre-registered PANEL re-run of simulations 1 and 3 on a fixed, a-priori panel of the estate's cached daily series, with ρ̄ MEASURED and the standard error widened by it, and a verdict that can say INCONCLUSIVE when the adjusted interval still spans ±0.1: `research/R-CL1565-5-panel-prereg.md`. Simulation 4's pre-registration will state its power target (MDE 0.1 Sharpe at 80%) and its N.


## Dated note, 2026-12-23 (session A11): NO FRESH-SEED LEG yet — fresh_collapsed, and the disclosed deviation that repairs it

*Raised by amos-assistant, relaying A6's CL-1524 census (wt-A6 `research/data/R-CL1524-build/head_census.txt`); checked against this programme's scripts: each `R24["seeds"]` is `{"fixed": [20261223], "fresh": "--seed, run on the day"}`, and every run so far used the default `--seed` 20261223.* On 2026-12-23 the run-day fresh seed IS the fixed seed, so **every CL-1565 gate and real run recorded on 2026-12-23 (sims 1-4 and the panel) has no fresh leg**; none is fresh-seed evidence and none is cited as such. **Deviation, disclosed before it runs:** the fresh leg for this programme is seed **2026122399** (the run day x 100 + 99, outside every fixed seed of these gates), run on the planted/synthetic gates only — the real measurements read no random draw except ρ̄'s pair sample and sim 4's label permutation, which the fresh run of the panel statistic does not change in kind. Results are recorded below as their own block, beside the fixed-seed block, and the fixed-seed readings are not edited.


### Fresh-seed leg, seed 2026122399, run 2026-12-23 (A11) — the disclosed deviation above; records `research/data/R-CL1565-fresh/`

| gate | fixed seed 20261223 | fresh seed 2026122399 |
|---|---|---|
| sim 1 `mc_cl1565_weighted_ensemble` | NOT GREEN, K2 RED | NOT GREEN, K2 RED; K1, K3-K5 OK |
| sim 2 `mc_cl1565_learned_linear` | NOT GREEN, K1/K2 RED | NOT GREEN, K1/K2 RED; K3-K5 OK |
| sim 3 `mc_cl1565_regime_selection` | NOT GREEN, K1/K2 RED | NOT GREEN, K1/K2 RED; K3-K5 OK |
| sim 4 `mc_cl1565_meta_label` | NOT GREEN, K1 RED (ML − B −0.29, t −3.4), K2 RED | NOT GREEN, **K1 OK at the edge** (−0.098, se 0.101, t −0.97), K2 RED (−0.046, t −0.52; MRF −0.011); K3 0.053, K4, K5 OK |
| panel `mc_cl1565_panel` | GREEN, KP1 0.075 | GREEN, KP1 0.070, KP2 1.00, KP3/KP4 clean |

**Reading:** the power failures (K2 everywhere; K1 for sims 2-3) reproduce on a fresh seed, so they are properties of the techniques at this signal-to-noise, not of one draw. The one disagreement is sim 4's K1: the size of the filter's loss where the edge is unconditional is seed-dependent (−0.29 vs −0.10); its sign is not. The panel statistic's calibration reproduces.
