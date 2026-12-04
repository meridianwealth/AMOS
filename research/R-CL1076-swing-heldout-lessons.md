# R-CL1076 (2026-12-04): what the held-out replays say about why the swing strategies lose, and which better designs are worth testing on replays nobody has seen

**Row.** CL-1076, cluster F276-SWING-HELDOUT-LESSONS, session A12, worktree wt-A12. RESEARCH only (S9: no strategy is built or traded ahead of its own evidence). Opened at Hussain's word, 2026-12-04: *"how do we use that to our advantage and create a better performing swing strategies than the ones we have created already?"*

**The row's own four steps** (vault `05-build/open-items.md`, CL-1076): (1) split held-out returns into gross and cost and add max drawdown; (2) contrast the strongest and weakest held-out strategies by family, regime, turnover and exit style, as hypotheses only (the windows are spent); (3) pre-registered candidate designs (held-out ranking, family-level judging, asymmetric exits, conviction or volatility sizing, regime gating) judged only on replays nobody has seen. Nothing is built or traded until it reads.

~~Four-step: step 1 of 4~~ (the note has since reached step 2)

~~Four-step: step 2 of 4~~ (the note has since reached step 3)

~~Four-step: step 3 of 4~~ (the note has since reached step 4: pre-registration 553ecab1, gate 8b1508b2, results section 5)

## 0. Frame

**Route (R4).** The claim is the row's: *"the replay record cannot say whether costs or the signal lose the money (no gross/cost split, no drawdown)"*. File and quote: `adaptive_apex/research/pit_replay.py`, `record_replay` writes `paper_net_return` and `paper_sharpe` (`_RECORDED_FIGURES`), and no gross figure, cost or drawdown. Step 1 (our own cached data) answers it: the judged row carries `cost.round_trip_bps` (`data/loop_state/bg_failures.jsonl`), and the replay can be re-run in scratch through the shipped engine at that cost and at a numerically zero cost. Nothing further in the routing is needed.

**Check what exists (S3).** `capability_inventory.py --check`: `gross_return`, `stop_loss`, `trailing_stop`, `volatility_scal`, `family_judg`, `regime_gate`: no module. `drawdown`: 55 modules, none on the replay ledger. `averaged_position` / station: **the judge already judges a family's parameter grid as one averaged position** (F12, addendum 814; `testing/averaged_position.py`), so "family-level judging" is an extension of a built thing, not a new one. `deflated_sharpe.py` (Bailey and Lopez de Prado), `conviction_calibration.py`, `testing/evidence_sizing.py` (2x-Kelly bound) exist. Our own prior notes read first: `research/R-CL695-3-pit-capture.md`, `research/R-F174-swing-overlay-sizing.md`, `research/R-F175-reversion-exits.md`, `research/R-F01-selection-overfit.md`, `research/R-CL04-regime-sizing-multipliers.md`.

**Settled rulings this must not re-open.** R-CL695-1 (addendum 1609 item 5): *"dont adopt it, so your recommendation basically"*: no core-plus-overlay sizing, which Hussain read as *"so basically not selling all of it when the exit signal hits"*. A partial-exit or conviction-sizing candidate must differ from that form in what it does, or it is that ruling re-asked. R-L02-2 (RATIFIED 2026-11-16): a replay never counts as forward evidence for sizing.

**Differential.** Two candidate readings of "the swing strategies lose held out", and the evidence that separates them:
- (G1) **cost**: the signal earns a gross edge and the round-trip cost (registry or venue measurement, often 160-240 bps) takes it. Separated by step 1: gross positive and net negative on most windows, cost drag rising with turnover.
- (G2) **signal**: the selected rule has no held-out gross edge at all; selection explains what the screen saw (R-CL695-3: development S twice the window's). Separated by step 1: gross itself near zero or negative, cost only deepening it.
- (G3) **risk shape**: the rule earns gross but its drawdowns are deeper than its return pays for (a Sharpe problem, not a mean problem). Separated by step 1's drawdown against buy-and-hold over the same bars.

**Gap (R3).** Missing: any record of what a held-out window earned before cost, what the cost took, and how deep it fell. In its absence the system reads one net figure per window and cannot tell a cost problem from a signal problem, so a redesign cannot be aimed (exits and sizing answer G3, turnover bands answer G1, selection-aware ranking answers G2). Today the creation loop ranks on the development span, where rules read about twice their held-out figure.

**Classification.** Research only: no money, no venue order, no universe or compliance change, no decision-path number. The measurement is read-only, re-runs looks already taken, and writes no store. Any candidate design is pre-registered and judged later on unseen replays; adopting one would be a decision-path change and goes to Hussain.

**Pre-mortem.** Assume this fails in a month. Why? (a) The decomposition mis-attributes: the rebuilt replay is not the recorded one (guarded: a fidelity leg must reproduce the recorded net, and windows that do not are reported and excluded). (b) Step 2's contrasts are read as findings: they are on spent windows (R-CL695-3 O8d) and are hypotheses only. (c) The candidates are judged on the windows that suggested them: the pre-registration names replays appended after its own commit as the only test set. (d) A candidate wins only gross: every candidate is charged the registry cost on the engine, never a cheaper one.

## 1. Step 1: the held-out replays split into gross and cost, with drawdown, on our stores

**Measured on this tree's live stores, 2026-12-04** (derived from data). `research/measure_r_cl1076.py` (read-only; `--summary` prints the tables below from its output):

- Inputs: `data/trials/pit_replays.jsonl` (244 rows, replay_on 2026-11-18 to 2026-12-04), the judged rows in `data/loop_state/bg_failures.jsonl` (all 244 replayed strategies are judged FAILED; each carries `cost.round_trip_bps`, the cost the judge charged), `data/trials/kc4_pool.jsonl` (`instrument_bar_size`), `data/cache/` through the door `market_data.get_bars` with every vendor fetch patched to raise.
- Each window is re-run through the SHIPPED engine (`pit_replay.replay_window`, which never writes the replay ledger) into a scratch store, twice: at the judge's side cost (round trip / 2, as `scripts/loop_background.py` passes it), and at `GROSS_SIDE` = 1e-8 a side. The engine refuses a zero cost by design (T-R1, *"a zero or negative side cost is an optimistic fill"*), so the gross leg is numerically zero cost, chosen a priori and labelled as a measurement, never a fill.
- **Fidelity.** 243 of 244 served (S-BG-30939 not in the cache, not fetched). The rebuilt net equals the recorded `paper_net_return` within 1e-6 on **218 of 243** (float noise ~1e-10). The 25 that do not are excluded and named by family: volume_spike 9, lead_lag 7, opex_week 3, divergence 2, rsi2_trend 2, rsi_reversion 1, seasonality 1. The lead_lag and volume_spike rebuilds come back flat where the recorded run traded: their engine path reads a second series (the leader; volume) the rebuild does not serve. Cause not established further; they are left out rather than guessed.
- **The windows are spent** (R-CL695-3 O8d). This is a descriptive decomposition of looks already taken; nothing below is a finding about any design, only a hypothesis for step 4.

**The decomposition** (medians per window; a window is one strategy's whole held-out span, median about 4.5 years, so returns are over the window, not a year; Sharpe is annualised at 252):

| Set | n | gross | net | cost drag | gross > 0 | net > 0 | cost flips sign | Sharpe gross | Sharpe net | max DD net | buy-hold return | buy-hold max DD | net beats buy-hold | DD shallower than buy-hold | exposure | trades / yr | cost bps RT |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ADMISSIBLE | 107 | +6.5% | -0.3% | 8.6 pts | 70 | 52 | 18 | 0.25 | 0.09 | -24.5% | +11.6% | -41.6% | 38 | 95 | 0.21 | 40 | 14 |
| ADMISSIBLE crypto | 15 | -24.3% | -58.7% | 39.9 pts | 5 | 0 | 5 | -0.21 | -0.87 | -72.4% | -72.5% | -85.3% | 10 | 10 | 0.42 | 78 | 220 |
| ADMISSIBLE equity | 92 | +6.6% | +2.3% | 7.2 pts | 65 | 52 | 13 | 0.26 | 0.18 | -20.2% | +30.9% | -39.0% | 28 | 85 | 0.21 | 36 | 14 |
| CONTAMINATED | 111 | +4.7% | -5.0% | 4.6 pts | 62 | 51 | 11 | 0.22 | -0.02 | -22.9% | +1.4% | -37.9% | 51 | 108 | 0.40 | 42 | 17 |
| CONTAMINATED crypto | 16 | -10.9% | -34.8% | 28.5 pts | 4 | 0 | 4 | -0.07 | -0.58 | -57.6% | -80.2% | -84.7% | 13 | 16 | 0.18 | 28 | 215 |
| CONTAMINATED equity | 95 | +6.9% | +3.6% | 3.9 pts | 58 | 51 | 7 | 0.29 | 0.17 | -19.0% | +2.7% | -34.8% | 38 | 92 | 0.43 | 45 | 14 |

Turnover drives cost: across the ADMISSIBLE windows, trades a year and cost drag rank-correlate at **+0.62** (Spearman).

**What step 1 says, against the differential (section 0):**

1. **Crypto: G2 (signal) AND G1 (cost).** On the 15 admissible crypto windows the median rule loses **before** cost (gross -24%), and cost then takes another 40 points at a median 220 bps round trip and 78 trades a year. Not one crypto window is positive after cost (0 of 15; 0 of 16 contaminated). No exit or sizing form can rescue a gross loser. And at this cost a crypto rule must earn more than 220 bps gross on every round trip just to break even: at the median 78 engine trades a year (about 39 round trips) that is a hurdle no measured window cleared.
2. **Equities: G1 is minor, G2 is the question, G3 is not the problem.** At 14 bps round trip, cost takes a median 7 points over a 4.5-year window and flips 13 of 92. The median equity rule is positive after cost (+2.3%, 52 of 92) with a Sharpe of 0.18, **but it trails buy-and-hold** (+30.9%) on 64 of 92, because it is in the market only 21% of the time. Its drawdown is shallower than buy-and-hold's on 85 of 92. So the equity rules mostly behave as **an exposure cut with little timing**, which is R-CL695-3's per-strategy finding (0 of 115 time the market) seen in return terms.
3. **The overall median net of -0.3% is a mix of two different failures**: crypto rules that lose on signal and cost, and equity rules that are cheap to run, mostly positive, and too rarely invested to matter.
4. **Selection reads in the contaminated rows.** Contaminated equity windows read a gross Sharpe of 0.29 against 0.26 admissible; the gap is small in this set and smaller than R-CL695-3's 2x on S, because buy-and-hold over the contaminated windows was much weaker (+2.7% against +30.9%, different periods). Period, not selection alone, moves these medians: a hypothesis, not a measurement.

**Step 2 of the row, the contrast (ADMISSIBLE, reproduced, per family; hypotheses only, the windows are spent):**

| Family | n | gross | net | cost drag | net > 0 | Sharpe net | max DD net | exposure | trades / yr | cost bps RT |
|---|---|---|---|---|---|---|---|---|---|---|
| seasonality | 18 | +27.4% | +15.9% | 18.0 | 10 | 0.23 | -26.6% | 0.19 | 48 | 14 |
| stoch_rsi | 13 | +18.8% | +12.3% | 10.6 | 8 | 0.17 | -32.9% | 0.50 | 38 | 32 |
| rsi2_trend | 8 | +14.4% | +8.1% | 9.9 | 5 | 0.26 | -23.4% | 0.12 | 29 | 14 |
| rsi_reversion | 8 | +7.3% | +3.7% | 2.6 | 7 | 0.22 | -7.9% | 0.42 | - | 14 |
| stretch_reversion | 7 | +4.7% | +4.0% | 1.2 | 6 | 0.18 | -8.1% | 0.23 | - | 14 |
| divergence | 7 | +3.4% | +1.3% | 1.8 | 4 | 0.10 | -17.5% | 0.21 | 17 | 14 |
| macd | 9 | +5.6% | -20.4% | 24.1 | 2 | -0.13 | -53.5% | 0.50 | 101 | 19 |
| hull_ma | 7 | -19.8% | -25.4% | 19.0 | 1 | -0.25 | -60.0% | 0.49 | 135 | 19 |
| abnormal_fall_fx | 9 | -1.4% | -10.6% | 11.9 | 1 | -0.53 | -11.5% | 0.05 | 30 | 13 |
| opex_week | 4 | -6.2% | -17.4% | 12.0 | 1 | -0.11 | -35.4% | 0.21 | 36 | 14 |

(Families with three or fewer reproduced windows are in the script's output and not read here: N too small per cell.) "-" in trades / yr: sub-day intervals, not annualised by the script.

**Hypotheses the contrast offers (each is an option for step 3, broken alone here on the stores):**

- **H-T (turnover).** The two worst families with enough windows, hull_ma and macd, trade 101-135 times a year; the cost drag (19-24 pts) turns macd's positive gross negative. The reversion families that do best after cost (rsi_reversion, stretch_reversion) have the smallest drag (1-3 pts) and shallowest drawdowns (-8%). *Break:* family and turnover are confounded (trend-following MA families are also the high-turnover ones), so turnover alone cannot be credited from these rows.
- **H-X (exposure).** The equity rules lose to buy-and-hold mainly by being out of the market (21%). *Break:* an exposure increase is not timing; a rule that is long more often earns more of the drift and more of the falls, which R-CL695-3 measured as the same share. Raising exposure is a beta choice, not an edge, and a sizing choice already ruled on in form (R-CL695-1).
- **H-C (crypto cost).** At ~220 bps round trip nothing in crypto survives. *Break:* the gross is negative too, so a cheaper venue alone would not make these rules positive (median gross -24%).
- **H-S (selection).** Ranking on held-out evidence would have picked seasonality, stoch_rsi, rsi2_trend first. *Break:* that ranking is read off these very windows; it is the reused holdout itself and can only be tested on replays appended after a pre-registration.

## 2. Step 2: sources, graded, one per lever with its contrary source

Read by a research leg on 2026-12-04. Depth is stated per source: **ABSTRACT** means the publisher's or RePEc's abstract was read verbatim; **SECONDARY** means a search excerpt or third-party summary. No full text was read (the PDFs fetched did not decode and SSRN refused), so every figure carries only its abstract's conditions. The house notes already on record were read first: `research/R-CL04-regime-sizing-multipliers.md`, `research/R-F174-swing-overlay-sizing.md` (Cederburg at primary depth, p.97), `research/R-F175-reversion-exits.md`, `research/R-F01-selection-overfit.md`.

| Grade | Source | Depth | Finding (verbatim where quoted) | Scope, and what it does not cover | Lever |
|---|---|---|---|---|---|
| A | Sullivan, Timmermann & White (1999), J. Finance 54(5):1647-91 https://ideas.repec.org/p/ehl/lserod/119144.html | ABSTRACT | "evaluate simple technical trading rules while quantifying the data-snooping bias and fully adjusting for its effect" | DJIA daily, 100 years; costs not stated in the abstract | 1 |
| A | Bajgrowicz & Scaillet (2012), JFE 106(3):473-91 https://archive-ouverte.unige.ch/unige:79889 | ABSTRACT | an investor "would never have been able to select ex ante the future best-performing rules"; "the performance is completely offset by the introduction of low transaction costs" | DJIA daily 1897-2011; "low" costs, far below ours | 1, 2, 6 (contrary) |
| A | Chordia, Goyal & Saretto (2020), RFS 33(5):2134-79 https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2134-2179..html | ABSTRACT | t thresholds "at 3.8 and 3.4"; false rejections "about 45%" ignoring multiple testing | equity cross-section, not timing rules | 1 |
| A | Jensen, Kelly & Pedersen (2023), J. Finance 78(5):2465-2518 https://econpapers.repec.org/RePEc:nbr:nberwo:28432 | ABSTRACT | most factors "work out-of-sample"; evidence "strengthened (not weakened) by the large number of observed factors"; clustered "into 13 themes" | equity factors, long/short; the dissent on haircut size, and the support for pooling by theme | 1 (contrary), 2 |
| B | Bailey & Lopez de Prado (2014), JPM 40(5):94-107 (authors sell quant advisory and books) https://papers.ssrn.com/abstract=2460551 | SECONDARY | DSR "corrects for two leading sources of performance inflation" | a method; no evidence that ranking by it improves held-out results | 1 |
| A | Neely, Rapach, Tu & Zhou (2014), Mgmt Sci 60(7):1772-91 https://econpapers.repec.org/RePEc:inm:ormnsc:v:60:y:2014:i:7:p:1772-1791 | ABSTRACT | technical indicators "display statistically and economically significant in-sample and out-of-sample predictive power" | US equity premium, monthly, combination forecasts; not net-of-cost trading | 2 |
| A | Zakamulin (2014), J. Asset Mgmt 15(4):261-78 https://ideas.repec.org/a/pal/assmgt/v15y2014i4d10.1057_jam.2014.25.html | ABSTRACT | "the performance of market timing strategies is highly overstated, to say the least" | US index, MA and TSMOM long/flat, realistic costs | 2, 5, 6 (contrary) |
| A | Kaminski & Lo (2014), J. Fin. Markets 18:234-54 https://econpapers.repec.org/RePEc:eee:finmar:v:18:y:2014:i:c:p:234-254 | ABSTRACT | "certain stop-loss policies can increase expected return while substantially reducing volatility" (at longer sampling frequencies) | applied to buy-and-hold; stops help only with positive serial correlation (SECONDARY for that condition) | 3 |
| A | Lo & Remorov (2017), J. Fin. Markets 34:1-15 https://doi.org/10.1016/j.finmar.2017.02.003 | SECONDARY | "tight stop-loss strategies tend to underperform the buy-and-hold policy ... due to excessive trading costs" | US stocks daily, after costs | 3 (contrary) |
| C | Han, Zhou & Zhu, "Taming Momentum Crashes" (working paper, via CXO Advisory, which sells a research subscription) https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/ | SECONDARY | gross, not net; worst month -49.8% to -17.4% at a 15% stop | long/short cross-sectional momentum, gross of cost | 3 (not leaned on) |
| D | `research/R-F175-reversion-exits.md` line 47, our own measurement | own | on our reversion rules, exits lowered Sharpe; mean trade -0.10 to -0.16 pp | our population | 3 (contrary) |
| A | Moreira & Muir (2017), J. Finance 72(4):1611-44 https://www.nber.org/papers/w22208 | ABSTRACT | managed portfolios "produce large alphas, substantially increase factor Sharpe ratios" | equity factors and FX carry, monthly, ex-post constant | 4 |
| A | Barroso & Santa-Clara (2015), JFE 116(1):111-20 https://ideas.repec.org/a/eee/jfinec/v116y2015i1p111-120.html | ABSTRACT | managing risk "virtually eliminates crashes and nearly doubles the Sharpe ratio" | long/short stock momentum | 4 |
| B | Harvey et al. (2018), JPM 45(1):14-33 (Man Group page; Man sells vol-targeted funds) https://www.man.com/maninstitute/the-impact-of-volatility-targeting | SECONDARY | improves Sharpe for equities and credit; "negligible" for bonds, FX, commodities; fewer extreme returns everywhere | 60+ assets; turnover and cost not stated | 4 |
| A | Cederburg, O'Doherty, Wang & Yan (2020), JFE 138(1):95-117 https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117 | ABSTRACT | "do not systematically outperform their corresponding unmanaged portfolios"; real-time versions earn "lower ... Sharpe ratios" | 103 US equity strategies, real time | 4 (contrary) |
| A | Barroso & Detzel (2021), JFE 140(3):744-67 https://ideas.repec.org/a/eee/jfinec/v140y2021i3p744-767.html | ABSTRACT | after costs, factors other than the market "generally produces zero abnormal returns and significantly reduces Sharpe ratios"; the market's version "robust to transaction costs" but superior "only ... when sentiment is high" | US equity factors; the survivor is the long market, the case nearest ours | 4 (contrary) |
| A | Moskowitz, Ooi & Pedersen (2012), JFE 104(2):228-50 https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:228-250 | ABSTRACT | time-series momentum "for each of the 58 liquid instruments" | diversified futures, long/short | 5 |
| A | Huang, Li, Wang & Zhou (2020), JFE 135(3):774-94 https://ideas.repec.org/a/eee/jfinec/v135y2020i3p774-794.html | ABSTRACT | "asset-by-asset time series regressions reveal little evidence of TSM, both in- and out-of-sample" | same universe; directly the single-instrument case | 5 (contrary) |
| A | Marmi, Pacati, Reno & Risso (2013), IJCEE 3(1/2):91-101 https://ideas.repec.org/a/ids/ijcome/v3y2013i1-2p91-101.html | ABSTRACT | on Faber's SMA filter: "We reject this conclusion, showing that a lot of caution should be used" | bootstrap re-test | 5 (contrary) |
| ~~B~~ not graded: not read | Faber (2007) (Cambria sells ETFs and funds) | not read | 10-month SMA long/flat | not read; listed for the record only | 5 |
| A | Liu & Tsyvinski (2021), RFS 34(6):2689-2727 https://ideas.repec.org/a/oup/rfinst/v34y2021i6p2689-2727..html | ABSTRACT | "there is a strong time-series momentum effect" | BTC, ETH, XRP; predictability, not net-of-cost rules | 5 |
| A | Hudson & Urquhart (2021), Ann. Oper. Res. 297(1):191-220 https://ideas.repec.org/a/spr/annopr/v297y2021i1d10.1007_s10479-019-03357-1.html | ABSTRACT | "there is no predictability for Bitcoin in the out-of-sample period, although predictability remains in other cryptocurrency markets" | ~15,000 rules, five coins | 5 (contrary for BTC) |
| A | Grobys, Ahmed & Sapkota (2020), FRL 32:101396 https://ideas.repec.org/a/eee/finlet/v32y2020ics1544612319308852.html | ABSTRACT | excluding Bitcoin, a 20-day MA "generates an excess return of 8.76% p.a." | 11 coins, 2016-2018 only; costs not stated | 5 |
| A | Novy-Marx & Velikov (2016), RFS 29(1):104-47 https://ideas.repec.org/a/oup/rfinst/v29y2016i1p104-147..html | ABSTRACT | "Introducing a buy/hold spread, with more stringent requirements for establishing positions than for maintaining them, is the most effective cost mitigation technique" | monthly equity anomalies, not daily single-instrument rules | 6 |
| A | Hsu, Taylor & Wang (2016), J. Int. Econ. 102:188-208 https://ideas.repec.org/a/eee/inecon/v102y2016icp188-208.html | ABSTRACT | "substantial predictability and excess profitability in both developed and emerging currencies" | FX, 45 years, data-snooping controlled; FX costs far below crypto taker | 6 (contrary) |

### 2.1 What step 2 changes

- **No lever has A-grade evidence that it turns a long/flat single-instrument technical rule profitable after costs, out of sample.** Each lever's supporting A source is on a different object (diversified, long/short, monthly, gross, or index-level). Each has an A contrary source on the object nearest ours (Bajgrowicz & Scaillet; Zakamulin; Huang et al.; Cederburg et al.; Barroso & Detzel; Lo & Remorov).
- **The best-supported lever is cost mitigation by a buy/hold band** (Novy-Marx & Velikov, A): a stricter rule to enter than to stay. It is measured on monthly equity anomalies, so on our daily rules it is E, worth pre-registering.
- **Vol scaling: the one A survivor after costs is the broad long market** (Barroso & Detzel), which is the case nearest a long/flat single instrument; but "only when sentiment is high", and Cederburg finds no systematic real-time gain. It is E, and its turnover must be charged at our registry costs.
- **Exits: A theory and our own D measurement agree against stops on reversion rules** (negative serial correlation). Exits are E only for the trend families, if at all.
- **Selection-corrected ranking and family pooling** are E: no source measures them on our object, and our 2x development-to-held-out decay is the test bed.

## 3. Step 3: the options refined, reconciled, broken, and the recommendation

### 3.1 Reconciliation: code, vault and research

- **The code (what runs).** The creation loop already has four of the row's five levers in some form:
  - a **toll gate**: a cell is spawned only if its measured capture per trip on the TRAINING span is at least `min_capture_toll_multiple` x the registry round trip (`scripts/loop_background.py:5392`; `config/hunt_config.yaml:62`, `1.0`, *"chosen a priori at 1.0, the arithmetic floor"*);
  - a **turnover cap** that is switched off (`max_trips_per_year: null`, *"the toll gate below already prices frequency honestly"*);
  - **family-level judging**: the judge judges the station, the averaged position over the family's pre-registered grid (F12, addendum 814; `testing/averaged_position.py`);
  - a **buy-and-hold benchmark** in KC1 (`kc1_ratio`, `kc1_benchmark_met` on every judged row);
  - `research/deflated_sharpe.py` exists and is not used to rank.
- **The vault (what was ruled).** R-CL695-1: no core-plus-overlay (no partial exit). R-L02-2: a replay is never forward evidence for sizing. CL-1076: research only, nothing built until it reads.
- **The research (section 2).** No lever has A evidence for our object; the best-supported cost lever is a stricter entry than stay (Novy-Marx & Velikov); selection decays in-sample winners (Bajgrowicz & Scaillet; Sullivan, Timmermann & White).

**Where they disagree, and why.** The toll gate's 1.0 is an **assumption the store has since overturned**: it is read on the span the rule was selected on, where rules read about twice their held-out figure (R-CL695-3: development S +0.0132 against held-out +0.0065). Measured now on the 107 reproduced ADMISSIBLE windows (derived from data, step 1's output): held-out GROSS capture per completed round trip against the charged round trip has a **median ratio of 0.96**: crypto -0.34 (median capture -74 bps against 220 bps; 0 of 15 at 1x), equity 1.62 (22.5 bps against 14 bps; 52 of 92 at 1x, 38 at 2x). A floor of 1.0 on an inflated span lands the held-out median exactly at break-even, which is what the net median (-0.3%) shows. The turnover cap's comment (*"the toll gate ... already prices frequency honestly"*) rests on the same assumption.

### 3.2 The options, each against its break

| Option | Kept as | Why |
|---|---|---|
| K1 **buy/hold band**: enter on a stricter signal than the one that keeps a position, plus a minimum hold, on the SAME judged rules | **pre-register (E)** | Aims at G1 where it bites: turnover and cost drag rank-correlate +0.62; macd and hull_ma lose 19-24 pts to cost. Best-supported cost lever (Novy-Marx & Velikov, A, on another object). Full position in or out, so it is not R-CL695-1's overlay. Break: it cannot fix crypto's negative gross, and a band can delay entries that carried the edge; the paired test measures both. |
| K2 **selection-aware ranking**: rank on the deflated Sharpe (existing module) rather than the raw development Sharpe | **pre-register (E)** | Aims at G2's selection half. Break: Bajgrowicz & Scaillet (A) found correction does not make rules persist; so the test is whether the rank PREDICTS held-out net better, not whether it makes anything profitable. |
| K3 **toll multiple read against selection decay** | **a finding for Hussain, and a pre-registered measurement** | The 1.0 floor on an inflated span is the measured mechanism of break-even held-out results (3.1). Changing the multiple is a NEW NUMBER in a decision path (FIX_DRILL step 6): Hussain's, not built here. What can be pre-registered is the measurement that would size it: on unseen replays, held-out capture over development capture per round trip. |
| K4 family-level judging | **dropped: exists** | The station is the family's averaged grid (F12). Extending it is not shown to help by any source (Bajgrowicz & Scaillet's rule portfolio still failed after cost). |
| K5 asymmetric exits (stops, targets) | **dropped** | A theory (Kaminski & Lo; Lo & Remorov) and our own D (`R-F175-reversion-exits.md`: exits lowered Sharpe on our reversion rules) agree against stops where serial correlation is negative; the two trend families with more than three windows hold 16 between them (hull_ma 7, macd 9), too few to pre-register a family-specific claim. |
| K6 volatility or conviction sizing | **dropped** | A contrary on the nearest object (Cederburg et al.; Barroso & Detzel after cost). Sizing evidence must be forward (R-L02-2), so a replay could not support it anyway, and a conviction-scaled partial position is close to the form R-CL695-1 declined. |
| K7 regime gating / raising exposure | **dropped** | Step 1's H-X: the equity rules trail buy-and-hold by being out of the market; raising exposure buys the drift, which is beta, not an edge (R-CL695-3: equal shares of rises and falls). Huang et al. (A) find little single-asset time-series momentum. |
| K8 crypto cost | **a finding, no option** | 0 of 31 crypto windows positive after cost; the gross is negative too (step 1). Nothing to build: the honest statement is that daily crypto swing rules at ~220 bps round trip are uneconomic on this evidence. |

### 3.3 Recommendation

1. **Tell Hussain the answer to his question plainly, as the step-1 decomposition reads it** (amos-assistant's to route): the swing book loses for two different reasons. Crypto rules lose before cost and cost makes it worse; equity rules are cheap and mostly positive but are mostly exposure cuts that trail buy-and-hold. And the loop's own toll gate admits cells at break-even on the span that flatters them by about 2x, so the held-out median lands at break-even.
2. **Pre-register K1 and K2 together** (step 4), each paired on the SAME unseen ADMISSIBLE windows as its unchanged twin, judged once, at registry cost on the shipped engine; and **pre-register K3's measurement** (development against held-out capture per trip) on the same windows.
3. **Put K3's number to Hussain only after its measurement reads** (a new number in the decision path; S10). Nothing is built, traded or re-ruled here.

### 3.4 What the mechanism does that the check does not require (R3)

CL-1076's check is "can the record say whether cost or the signal loses the money". The step-1 decomposition answers it once. What the recommendation adds: it names the **mechanism in the code** (the toll floor read on the selection span) that produces break-even held-out results, and it pre-registers the two changes and the one measurement with the best support, on windows nobody has seen, against their own unchanged twins. The replay ledger's lack of gross, cost and drawdown columns is a record gap that the measurement script works around; recording them per row is `pit_replay.record_replay`'s change and is listed as a LEFTOVER for F199's owner, not built here (research only).

### 3.5 Seven-item break of the recommendation (FIX_DRILL step 14)

| Item | Reading |
|---|---|
| Reused holdout | The 130 ADMISSIBLE windows are spent. K1, K2 and K3 are judged only on replays whose `replay_on` is after the step-4 pre-registration commit's date and whose `look_number` is 1. Nothing in step 1 or 2 selected them except as hypotheses. |
| Hindsight labels | ADMISSIBLE is `pit_replay`'s label written at replay time; not chosen here. |
| Small N per cell | Per family the cells are 2-18 windows: no per-family claim is pre-registered. K1 and K2 are pooled and paired; step 4 fixes N from simulated power. |
| Uncounted trials | Counted: the decomposition, the per-family contrast (10 families read), the capture ratio, the 8 options. The confirmatory tests are three, named in step 4, with one family-wise correction. |
| Cost differences | Every arm runs on the shipped engine at the judge's charged round trip; the twin and the variant pay the same cost per trip, so K1's gain, if any, is turnover, not a cheaper fill. |
| A settled ruling it re-opens | None. K1 trades full position (not R-CL695-1's overlay); K6 is dropped partly for that reason; nothing reads a replay as sizing evidence (R-L02-2). K3's number is put to Hussain, not changed. |
| An existing module it duplicates | K2 uses `research/deflated_sharpe.py`; K4 is dropped because stations exist; the measurement reuses `pit_replay.replay_window` and `judged_positions`. A band (K1) has no module: `capability_inventory --check hysteresis` finds only scheduler and telemetry uses, `no_trade` nothing. |

**Prediction, declared before step 4** (chosen a priori from section 2's contrary weight and step 1's +0.62): K1 raises median paired net on the high-turnover half of windows and leaves the low-turnover half unchanged, about 0.6 probability; K2's rank predicts held-out net no better than the raw development Sharpe, about 0.6; K3 reads held-out capture at about half of development capture, about 0.7.

## 4. Step 4: pre-registration (committed alone, before any gate code is written or run)

~~Simulation leg: scripts/mc_r_cl1076_heldout.py (a gate with an R24 literal; committed alone after this section, run after its own commit).~~ *(struck at the results landing, 2026-12-04: that gate, 8b1508b2, ran as registered but its R24 literal lacked the declaration keys `tools/r24_conformance.py` reads; the same gate with those keys added and nothing else changed is the leg now, re-run on the same seeds, section 5.)*

**Simulation leg:** `scripts/mc_r_cl1076_heldout_v2.py`

Every number below is **chosen a priori** with its reason (R1); none is derived from the spent windows except where it says so.

### 4.1 The arms

- **Twin (T):** the judged rule's own positions (`pit_replay.judged_positions`), unchanged.
- **K1, buy/hold band:** the same positions with two changes, applied causally bar by bar: (a) a **minimum dwell of h = 5 bars** in any state: after a position change no further change for 5 bars (one trading week on daily bars; chosen a priori as the shortest hold that halves the turnover of a rule whose mean dwell is under 5, our high-turnover families' 101-135 trades a year); (b) for a station's fractional position, a **no-trade band of delta = 0.25**: the held position moves to the target only when they differ by at least 0.25 (a quarter of full notional, chosen a priori as one member in four of a typical station). Full position in or out for point rules: not R-CL695-1's overlay.
- **K2, ranking:** each window's rule is scored by (i) its raw development Sharpe (the judge's per-bar estimator on the development span, net of cost) and (ii) its deflated Sharpe, `research/deflated_sharpe.deflate`, with the judged row's `effective_trials` and the development span's skewness and kurtosis.
- **K3, capture decay:** gross capture per completed round trip on the development span and on the held-out window, for the same rule.

### 4.2 How a real window is scored

- Net return of T and K1 is computed by one position-based calculator: decide at t-1, fill at t's close (lag 2, the paper engine's convention), cost per side x |change in position|, at the judge's charged round trip (`cost.round_trip_bps` / 2 per side).
- **Fidelity guard:** the calculator's T net must equal the shipped engine's net for that window (`measure_r_cl1076.py`'s rebuild, itself within 1e-6 of the recorded figure) within **0.005** (half a return point over the window, chosen a priori as an order below the materiality bar below). A window that fails either guard is excluded and counted.

### 4.3 The worlds (all synthetic; the R24 literal carries every number)

Returns are iid Student-t with 4 degrees of freedom scaled to 2% daily volatility (chosen a priori: a fat-tailed daily equity-like series), 1,100 bars per window (step 1's median window, derived from data). A rule is a two-state 0/1 Markov position with mean dwell L bars. Skill is planted as: the position held over bar t+2 is 1 with probability q when r(t+2) > 0, decided at t.

| World | Plants | What it checks |
|---|---|---|
| W0 size | q = 0.5 (no skill), cost 0, L = 3 | K1's paired test rejects at its level or below |
| W1 cost power | q = 0.5, cost 14 bps round trip (step 1's equity median, derived), L = 3 | K1 detects the turnover saving it exists to buy |
| W2 harm | q = 0.6 with skill only at the next bar, cost 0, L = 2 | K1's test must NOT call K1 better where the band destroys a fast signal |
| W3 K2 size | rules whose development Sharpe = true + noise, trials equal for all | the DSR-vs-raw correlation test rejects at its level or below |
| W4 K2 power | as W3 but trials vary 1-200 and the noise of the max grows with trials (expected-max inflation, Bailey and Lopez de Prado) | the test detects the deflation's advantage where it should exist |

Fixed seeds 1076 and 20261204; one fresh seed reported, not judged. 1,000 worlds per cell; 999 bootstrap replicates inside each.

### 4.4 The tests, the criteria, and N

- **K1 test:** one-sided Wilcoxon signed-rank on the paired differences d = net(K1) - net(T), H1: median d > 0, at **0.025** (KC4's 0.05 split over the two confirmatory tests, Bonferroni).
- **K2 test:** one-sided paired bootstrap (B = 9,999 in the confirmatory read) of Spearman(DSR, held-out net) - Spearman(raw, held-out net), H1: > 0, at **0.025**.
- **K3:** descriptive only: the median of held-out over development capture per round trip, with a 95% bootstrap interval. No test.
- **Criteria, on every fixed seed:** C1 W0 rejection rate <= 0.07; C2 W2 rejection rate <= 0.07; C3 W3 rejection rate <= 0.07 (0.025 plus Monte Carlo and small-sample slack, chosen a priori); C4 W1 power >= 0.80 and C5 W4 power >= 0.80 at the N chosen.
- **N** is the smallest of {30, 45, 60, 90} windows at which C4 and C5 both hold on both fixed seeds. If none does, the confirmatory read is NOT run and that is the result.

### 4.5 Materiality (what a pass would have to mean)

- K1 is worth putting to Hussain only if, besides rejecting, the median paired gain is at least **+1.0 return point over a window** (chosen a priori: a seventh of step 1's 7.2-point median equity cost drag) AND the median paired change in net Sharpe is not negative.
- K2 is worth putting to Hussain only if the Spearman difference is at least **+0.10** (chosen a priori: the smallest difference a ranking change would visibly reorder in a 30-90 window set).

### 4.6 The confirmatory read (declared now, run later, once)

- Rows: `data/trials/pit_replays.jsonl` rows with `admissibility.state` ADMISSIBLE, `look_number` 1, `replay_on` on or after **2026-12-05** (strictly after this commit's date), reproduced by `research/measure_r_cl1076.py` and passing 4.2's guard; the first N in ledger order. lead_lag and volume_spike are excluded in advance (step 1: their rebuild does not reproduce).
- Read once, by one script committed before the read, after N rows exist (step 1's rate: about 14 replays a day, about half ADMISSIBLE, about 85% reproduced, so about 6 a day: 5 to 15 days).
- **Predictions on the read** (section 3.5, unchanged): K1 helps the high-turnover half and not the low, about 0.6; K2 no better than raw, about 0.6; K3 about one half, about 0.7.
- **What each outcome means.** K1 reject and material: a buy/hold band is put to Hussain as a creation-loop form (a decision-path change, his). K1 not reject: the band is dropped and the cost lever is the toll multiple (K3). K2 reject and material: DSR ranking is put to Hussain. K3: its median sizes the toll-multiple question for Hussain whichever way K1 and K2 go.

## 5. Step 4: results, against the pre-registration 553ecab1

**Gate.** `scripts/mc_r_cl1076_heldout.py`, committed alone at 8b1508b2 and run after that commit (re-run as v2 0ffd20da, below), 1,000 worlds a cell, fixed seeds 1076 and 20261204, fresh seed 20261205 reported. Before the scored run, a 3-world smoke run checked only that it executes (it first stopped on `deflated_sharpe`'s refusal to deflate one trial, and the gate scores a one-trial rule by its PSR, as the module requires; that change is in the committed gate). Nothing was scored before 8b1508b2.

**Gate v2.** The results landing was refused because 8b1508b2's R24 literal did not declare its RED plants, GREEN twins, shared path and seeds in the keys `tools/r24_conformance.py` reads. `scripts/mc_r_cl1076_heldout_v2.py` is that gate with those keys added and no logic, world, criterion or figure changed (its own commit, 0ffd20da). It was re-run after that commit on the same seeds: every rejection rate, every median difference and the verdict equal the 8b1508b2 run on both fixed seeds and the fresh one. The old gate is not edited.

### 5.1 The criteria

Rejection rates (the share of worlds the test rejects at 0.025), at N = 30 / 45 / 60 / 90:

| World | seed 1076 | seed 20261204 | fresh 20261205 | Criterion |
|---|---|---|---|---|
| W0 K1 size | 0.028 / 0.026 / 0.028 / 0.036 | 0.027 / 0.021 / 0.020 / 0.022 | 0.024 / 0.029 / 0.024 / 0.031 | C1 <= 0.07: **PASS** |
| W1 K1 power | 0.534 / 0.716 / **0.833** / 0.947 | 0.503 / 0.676 / **0.810** / 0.934 | 0.533 / 0.710 / 0.817 / 0.943 | C4 >= 0.80 from N = 60 |
| W2 K1 harm | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | C2 <= 0.07: **PASS** |
| W3 K2 size | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | C3 <= 0.07: **PASS** |
| W4 K2 power | 0.040 / 0.052 / 0.084 / 0.116 | 0.052 / 0.059 / 0.095 / 0.139 | 0.038 / 0.062 / 0.093 / 0.139 | C5 >= 0.80: **FAIL at every N** |

Median paired difference net(K1) - net(twin) per window: W0 -0.07 / -0.17 points (no effect, as planted), W1 +9.5 / +9.2 points (the turnover saving at 14 bps), W2 -264 / -263 points (the band destroys a fast signal, as planted; the test never calls it better).

**Verdict, as section 4.4 wrote it:** C1, C2 and C3 pass; **no N in the grid satisfies C4 and C5 together, so the confirmatory read is NOT run, and that is the result.** Nothing about the gate or the criteria is changed to accommodate it (R3).

### 5.2 What the result means

1. **K2 (deflated-Sharpe ranking) cannot be tested at any feasible size.** Even where its advantage is planted (trials 1-200, expected-max inflation), the ranking difference is detected in 4-14% of worlds at 30-90 windows. A real advantage of this size would never be seen at the replay rate (about 6 usable windows a day). K2 is **dropped as untestable on this record**, not as wrong. Its size is clean (W3: 0 of 1,000; with equal trials the deflation is a monotone of the raw Sharpe, so the ranks are identical).
2. **K1 (buy/hold band) is testable**: size 0.020-0.036, never fooled by the harm plant, power 0.81-0.83 at 60 windows on both fixed seeds and the fresh one. Section 4.4 tied it to K2's N, so it does not run under this pre-registration. **Running K1 alone needs a NEW pre-registration**, committed alone and disclosed as made after this gate: its own N (60, from this gate's W1, derived from the simulation), level 0.05 (no second test to split with), same arms, guard, materiality and read window. That is the next act, not taken here (R3: a pre-registration is not edited after its gate reads).
3. **K3 is unaffected** (descriptive, no criterion): it reads on the same unseen windows whenever they are read, and its median sizes the toll-multiple question for Hussain.
4. **Prediction misses and hits (3.5).** K2: predicted "no better than raw", but the gate shows it would not be measurable either way. K1 and K3: not yet read.

**Agreement:** the three legs agree that **the swing book's held-out loss has two different causes**: the code (step 1: crypto loses before cost at 220 bps; equity rules are positive after cost but trail buy-and-hold at 21% exposure), the vault (R-CL695-3: the strategies are exposure cuts with no detectable timing; R-CL695-1 declined the overlay), and the research (section 2: selection decays in-sample winners; cost erases technical-rule profits at far lower cost than ours). They agree that **turnover is the cost lever** (step 1's +0.62; Novy-Marx and Velikov; the gate's W1). They **DISAGREE on the toll gate**: the code's 1.0 floor was chosen a priori as "the arithmetic floor", but the store shows that 1.0 on the selection span lands held-out capture at 0.96x cost, and the research (selection decay) says why. **Why they disagree: an assumption the store has since overturned** (the multiple does not account for the selection span's inflation). Resolving it changes a number in a decision path, so it is Hussain's.
