# R-CL1076 (2026-12-04): what the held-out replays say about why the swing strategies lose, and which better designs are worth testing on replays nobody has seen

**Row.** CL-1076, cluster F276-SWING-HELDOUT-LESSONS, session A12, worktree wt-A12. RESEARCH only (S9: no strategy is built or traded ahead of its own evidence). Opened at Hussain's word, 2026-12-04: *"how do we use that to our advantage and create a better performing swing strategies than the ones we have created already?"*

**The row's own four steps** (vault `05-build/open-items.md`, CL-1076): (1) split held-out returns into gross and cost and add max drawdown; (2) contrast the strongest and weakest held-out strategies by family, regime, turnover and exit style, as hypotheses only (the windows are spent); (3) pre-registered candidate designs (held-out ranking, family-level judging, asymmetric exits, conviction or volatility sizing, regime gating) judged only on replays nobody has seen. Nothing is built or traded until it reads.

**Four-step: step 1 of 4**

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
