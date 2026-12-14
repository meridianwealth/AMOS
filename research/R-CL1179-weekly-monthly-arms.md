# R-CL1179 — weekly and monthly bar sizes in the hunt, by the four steps (F131 / CL-1179)

**Four-step: step 4 of 4** (complete: pre-registration 754e289a amended 1e1218d6, gate abcee393, results below)

Session A11, worktree wt-A11, 2026-12-14. Handed by the dispatcher (batch B-2026-12-11c, Hussain "yes"), RULING-HELD:
research by the four steps, then build the recommendation PROVISIONAL (R-CL1179-1).

The row (vault `05-build/open-items.md`, CL-1179), quoted: *"The hunt has no bar size longer than daily: every asset
class hunts 1d, 8h, 4h, 1h and 15m only, so weekly and monthly horizons, derivable from the daily history the cache
already holds, have never been tested"*. Its ruling cell: *"adding a bar size changes the ruled hunt design and its
trial accounting (new arms, new KC4 pools); engineering raises it and does not pick"*.

Governing record, read first:
- **Operator directive 2026-09-01, "hunt all timeframes"** (`config/hunt_config.yaml` header, addendum 162), and the
  toll principle: *"bar size is never the wall — the round-trip cost is"*.
- **Addendum 665's CL-41 (ii):** the MinBTL variant cap is *"counted nominally per instrument across every family, bar
  size and re-ask"*. A new bar size is a new count.
- **`research/R-HORIZON-RESOLUTION-2026-12-11.md`** (live-review, results 58abdd37): the sweep varies horizon and
  resolution together because grids are counted in BARS (its table 1.1); in a cost-dominated world the best
  resolution is *"the least bad, the one that trades least"*; its D1 probe was WITHDRAWN. Nothing here reopens it; this
  note measures the one thing it did not, bar sizes LONGER than a day.

## Route (R4)

The claim, with its file and quote: `config/hunt_config.yaml` lines 40-48 list `["1d", "8h", "4h", "1h", "15m"]` for
every class; `adaptive_apex/data_vendors/market_data.py:1297` `INTERVALS = ("15m", "1h", "4h", "8h", "1d")`, and
`get_bars` raises `MarketDataMisuse` for any other interval (line 1516). Step 1 of the routing (our own data) confirms
it: the newest hunt plan (`data/loop_state/bg_hunt_allocation.jsonl`, run_on 2026-12-14) carries arms at those five
sizes only. Step 3 (provenance and its scope): the list's basis is the 2026-09-01 directive, whose words are "all
timeframes"; the config's own comment says the five were what the vendor serves intraday, so a size LONGER than a day
was never considered and never refused. That is an unbuilt intent's edge, not a ruled exclusion. The claim survives:
no weekly or monthly arm exists, and none was ruled out.

## 1. Step 1 — each option broken alone, on our stores

### 1.0 What the hunt holds today (measured 2026-12-14, grade D)

- **Looks and finds by bar size**, newest plan (`bg_hunt_allocation.jsonl`, run_on 2026-12-14, summed over classes):

| Bar size | Looks | Finds |
|---|---|---|
| 1d | 39,873 | 23 |
| 8h | 19,662 | 0 |
| 4h | 23,176 | 0 |
| 1h | 38,321 | 0 |
| 15m | 39,412 | 0 |

  Every find is on the longest arm; 120,571 sub-daily looks found nothing.
- **Grids are in bars** (`scripts/run_specifications.py:1685`). The pre-registered candidates: breakout N 20 / M 10,
  ma_cross N 200, ts_momentum N 252, stretch_reversion N 20 k 2.0, rsi_reversion n 14 at 30/70. On a weekly arm with the
  same grid, ts_momentum N 252 is a five-year lookback; on a monthly arm, 21 years.
- **Where a new bar size lands in code:** `market_data.INTERVALS` and `get_bars` (no resampler above 1d),
  `hunt_allocation.BARS_PER_DAY`, `loop_background.HUNT_BARS_PER_DAY` and its bars-a-year table, the
  interval-aware floor (`tests/test_hunt_floor_interval_aware.py`), and the MinBTL count (CL-41 (ii)).

### 1.1 The measurement (`research/data/R-CL1179/step1_measure.py`, output `step1_out.json`)

238 cached daily series, blind to results (every k-th file by name, 59-60 per class: crypto, forex, US equity, other
listed equity), each cut at `holdout.boundary_for_dated` so **no held-out bar is read**. Five price families at their
pre-registered candidates, mirrored from `run_specifications.SINGLE` and **checked bar for bar: 0 mismatched bars** on
all five (ACA-USD, 1,500 bars). Arms:

- **D** daily, today's arm. **W** weekly closes, same params in bars (the row's literal proposal). **M** monthly closes,
  same params in bars. **Wt** weekly closes, params rescaled to the same TIME span (N/5). **Dw** daily bars and params,
  but the position may change only on the week's last trading day (decision frequency, no new bar size).
- Evaluable: lookback + 104 bars (weekly, daily) or + 24 (monthly), i.e. two years after warm-up, the floor's span.
- Net costs: crypto 160 bps and forex 4 bps round trip are `loop_background.CLASS_COST` (registry-derived); other
  classes 20 bps round trip, **chosen a priori** as an order of magnitude for a liquid listed equity. Capture per trip
  (the toll gate's own measure) needs no cost.

Medians across series (full table in the script's output; SR annualised; "net>D" = share of series where the arm's net
SR exceeds D's; "agree" = share of week-ends where the arm's position equals D's):

| Class (median dev years) | Family | D trips/yr, SR net | Dw | W (same bars) | Wt (same time) | M (same bars) |
|---|---|---|---|---|---|---|
| US equity (18.3) | ts_momentum | 3.07, 0.265 | 1.35, 0.294, net>D 0.69 | 0.40, 0.241, eval 48/59 | 1.43, 0.327, net>D 0.66, agree 0.94 | 0.02, 0.306, eval 23/59 |
| US equity | ma_cross | 3.92, 0.232 | 1.82, 0.279, 0.69 | 0.70, 0.232 | 1.89, 0.269, 0.71, agree 0.99 | 0.03, eval 31/59 |
| US equity | stretch_reversion | 4.70, 0.221 | 2.60, 0.197, **0.25** | 0.84, 0.195, 0.42 | 3.46, 0.244, 0.44 | 0.12, 0.120, 0.34 |
| US equity | rsi_reversion | 2.69, 0.235 | 1.78, 0.196, **0.42** | 0.50, 0.262, 0.51 | 4.37, 0.240, 0.56 | 0.07, 0.174 |
| US equity | breakout | 6.09, 0.092 | 3.08, 0.128, 0.58 | 1.21, 0.283, **0.76** | 5.74, 0.149, 0.56 | 0.26, 0.296, 0.81 |
| crypto (6.5) | ts_momentum | 3.04, -0.174 | 1.12, -0.029, 0.75 | eval **14/55** | 1.08, -0.016, 0.65 | eval **0** |
| crypto | ma_cross | 3.69, -0.163 | 1.40, -0.039, 0.74 | eval 19/57 | 1.74, -0.021, 0.71 | eval **0** |
| crypto | stretch_reversion | 4.60, -0.287 | 1.84, -0.008, 0.66 | 0.61, -0.007, 0.65 | 3.37, -0.239, 0.40 | 0.00 trips |
| forex (28.9) | ts_momentum | 3.66, -0.080 | 1.52, -0.052, 0.78 | 0.71, -0.107, 0.47 | 1.66, -0.037, 0.82 | 0.05, eval 50/60 |
| forex | stretch_reversion | 5.02, 0.102 | 2.87, 0.080, 0.55 | 0.98, 0.004, **0.32** | 3.67, 0.075, 0.50 | 0.20, -0.000 |
| other equity (14.7) | ma_cross | 3.84, 0.221 | 1.83, 0.312, 0.61 | 0.57, 0.194, eval 44/60 | 1.77, 0.291, 0.53 | eval 26/60 |

**What the scale of these differences is.** With 18 development years the standard error of an annualised Sharpe is
about 1/sqrt(18) = 0.24 (Lo 2002's iid approximation, step 2 grades it). Every median difference above is 0.01 to 0.19,
mostly under 0.05: **no arm shows an edge D lacks at a size one series could detect.** What moves is TURNOVER: Dw and Wt
halve the trips of the trend families, and that is where their net gain comes from.

### 1.2 Each option, broken alone

**O1 — keep the five arms (today).**
- (a) The trend families on daily bars re-decide every day; deciding weekly (Dw) raises their net SR in 59-80% of US,
  other-equity and forex series and 74-75% of crypto series, at half the trips. O1 never tests that, and the toll gate
  (capture per trip) is exactly what it moves: US equity ts_momentum capture 237 bps per trip on D, 452 on Dw.
- (b) O1 is NOT shown to miss an edge: the differences are a fifth of one SE or less.

**O2 — add 1w and 1mo arms on the existing grids, in bars (the row's literal proposal).**
- (a) It changes the HORIZON, not the resolution: N 252 becomes five years weekly and 21 years monthly. The same
  confound R-HORIZON-RESOLUTION's table 1.1 found in the intraday arms, in the other direction.
- (b) The monthly arm cannot be tested: 0.02 to 0.26 trips a year, so 0.4 to 5 round trips in a median dev span;
  ma_cross and ts_momentum are evaluable on **0 of 55-57** crypto series and 18-31 of 59-60 equity series. A verdict
  on a handful of trades is small N per cell in its plainest form.
- (c) The weekly arm on same-bar grids is evaluable on 14-19 of 55-57 crypto series for the long families, and its
  results are mixed (breakout gains in US equity, net>D 0.76; stretch loses in forex, 0.32): nothing consistent.
- (d) It adds two arms per class, +40% on the five, each a new KC4 pool and a new MinBTL count under CL-41 (ii), for
  arms whose N per cell is the smallest the hunt would hold.

**O3 — add a 1w arm only, grids rescaled to the same time span (Wt).**
- (a) It is mostly the daily strategy sampled weekly: positions agree with D at 80-99% of week-ends (ma_cross 0.90-0.99,
  ts_momentum 0.82-0.97). A trial that is 90% the same as one already counted is an uncounted-trials hazard in reverse:
  MinBTL counts it as a new trial, KC4 pools it apart, and the two verdicts are not independent.
- (b) Its net gain is Dw's gain (turnover), and it LOSES for the fast reversion families (stretch in crypto net>D 0.40,
  rsi in crypto 0.29), where a weekly sample misses the bounce.
- (c) It needs a resampler in `get_bars`, a new INTERVALS entry and every interval table, for a series the loop can
  already step daily.

**O4 — no new bar size; a weekly decision cadence as an element of the trend families on the daily arm (Dw).**
- (a) It captures O3's measured gain (half the trips, net SR up in 59-80% of series for ma_cross and ts_momentum) on
  the series and arm the hunt already runs, the daily one that holds every find.
- (b) It adds variants to a family's grid, so it grows the count (CL-41 (ii)) inside the existing 1d pool, not a new
  pool; the size of that growth is step 3's to bound.
- (c) It hurts the reversion families (US stretch net>D 0.25, rsi 0.42), so it is not a family-blind switch.
- (d) It does not answer the row's question as written ("weekly and monthly horizons"): the long HORIZONS are already
  inside the daily grids (ts_momentum 252 = a year), and the monthly horizon of the literature's TSMOM (12-month
  lookback, monthly rebalance) is reachable as a daily lookback with a monthly cadence, not as a monthly bar.

### 1.3 Step-1 summary (no recommendation yet; that is step 3)

- On our stores, longer BAR SIZES find nothing the daily arm lacks at a detectable size; what longer bars change is
  how often the rule may trade.
- Monthly bars on today's grids are untestable (N trades per cell).
- The gain that exists is turnover on the trend families, and it is reachable without a new bar size.
- Limits: candidates only (not the grids), one cost a priori for non-crypto non-forex equities, median readings across
  series rather than the hunt's SPA verdict, and the dev span only.

## 2. Step 2 — research at each break, graded, quoted

Fetched 2026-12-14 by a research leg. Practitioner HTML and arXiv HTML were read in full. Every journal PDF came back
undecodable and several publishers refused (403), so the journal papers were reached at ABSTRACT depth only: each is
listed, marked **abstract only, NOT USED**, and nothing below rests on it. Sources already read in full text by
`research/R-HORIZON-RESOLUTION-2026-12-11.md` (its table, lines 102-123) are carried from there, named as such.

| Grade | Depth | Source | Verbatim, with location | Bears on | Scope |
|---|---|---|---|---|---|
| B (Sepp at LGT Bank, Lucic at Marex; both sell products) | full text (arXiv HTML) | Sepp & Lucic, "The Science and Practice of Trend-Following Systems", arXiv 2607.19497 (2026), https://arxiv.org/html/2607.19497 | s.3.2: the TSMOM rebalancing frequency *"is typically monthly in the cited literature"*; *"in practice we recommend weekly to monthly rebalancing"*. s.7.1: *"Fast TF with a small long span leads to high turnover and realized costs."* s.7.2: *"it is beneficial to introduce some discretization rules"* | O4 (a), O1 (a) | 84 futures 1997-2026, daily data; preprint |
| B (CFM, a trend manager) | full text (arXiv HTML) | Kurth, Eisler, Rej & Bouchaud, arXiv 2607.01550 (2026), https://arxiv.org/html/2607.01550v1 | abstract: *"since approximately 2009, short-term trends have ceased to deliver reliable returns"*; s.1: *"fast signals (horizons of days to weeks) most affected whereas slow ones are approximately intact"* | O2 (a): horizon, not bar size | ~100 futures 1995-2025, daily settlement |
| B (Machina Capital, a fund manager) | full text (arXiv HTML, first part) | Valeyre, "Breaking the Trend", arXiv 2504.10914v9, https://arxiv.org/html/2504.10914v9 | s.6: shorter time scales *"have no significant impact on a medium-frequency strategy"* | O3 (a) | 70 futures 1990-2023, daily returns, no multiple-testing correction |
| B (FTSE Russell sells indices) | full text | FTSE Russell, "Momentum factor: does it pay to rebalance more frequently?", https://www.lseg.com/en/insights/ftse-russell/momentum-factor-does-it-pay-to-rebalance-more-frequently | Table 1: quarterly 0.51% gross, 0.27% net; semi-annual 0.66% gross, 0.50% net; annual 0.52% gross, 0.41% net; assumes *"a 20 basis point cost for each transaction"* | O4: lower cadence wins net | cross-sectional equity factor; nothing faster than quarterly |
| B (Newfound Research, an asset manager) — **argues the other way** | full text | Newfound, "The Dumb (Timing) Luck of Smart Beta", 2019-11-18, https://blog.thinknewfound.com/2019/11/the-dumb-timing-luck-of-smart-beta/ | *"less frequent rebalancing leads to increasing levels of realized timing luck"*; *"Faster-moving signals (e.g. momentum) tend to exhibit more timing luck than more stable, slower-moving signals"* | O2, O4 (against coarse cadence): one calendar schedule is one draw | US equity style portfolios, semi-annual/annual |
| A, carried | full text in R-HORIZON-RESOLUTION | Bailey, Borwein, Lopez de Prado & Zhu, "Pseudo-Mathematics and Financial Charlatanism" (2014), https://carmamaths.org/jon/backtest.pdf; PBO (2017), https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf | *"if only 5 years of data are available, no more than 45 independent model configurations should be tried"*; PBO (2017): configurations include *"holding periods, sampling frequencies"* | O2 (d), O3 (a): a bar size is a counted configuration | — |
| A, carried | full text in R-HORIZON-RESOLUTION | Harvey & Liu, "Backtesting", JPM (2015), https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF | *"Correlation affects multiple testing, in that it effectively reduces the number of independent tests"* | O3 (a): a 90%-agreeing arm is not an independent test, but a nominal count charges it as one | — |
| A, carried | full text in R-HORIZON-RESOLUTION | Hansen, "A Test for Superior Predictive Ability", JBES 23 (2005), https://cdr.lib.unc.edu/downloads/zp38wf793 | the SPA p-value moved from 4.8% to 10% when the model universe grew | O2 (d), O3 (a): arms cost power | — |
| B, carried — **argues the other way** | full text in R-HORIZON-RESOLUTION | NBIM Discussion Note 1-2014 (an asset owner; sells nothing), https://www.nbim.no/globalassets/documents/news/2014/discussionnote_time_series_momentum_latest.pdf | *"diversification benefits from combining traditional monthly strategies with higher frequency weekly strategies"* | for a weekly component | costs *"beyond the scope"* |
| A | abstract only, **NOT USED** | Jegadeesh (1990) J. Finance; Moskowitz, Ooi & Pedersen (2012) JFE; Levine & Pedersen (2016) FAJ; Garleanu & Pedersen (2013) J. Finance; Novy-Marx & Velikov (2016) RFS; Lo (2002) FAJ | — | — | — |
| B | abstract only, **NOT USED** | Zakamulin & Giner, "Optimal Trading Frequency for Trend-Following Strategies", Springer 2025 | — | — | — |
| C | secondary, paywalled, **NOT USED** | CXO Advisory summaries of Hachemian et al. (2013) and SACEMS | — | — | never leaned on (C) |

**What the sources say at each break.**
- **O2 (a), the horizon jump:** Kurth et al. show that what moves results is the signal HORIZON (fast trends decayed
  after 2009, slow ones held). A same-bars weekly or monthly arm changes the horizon five- or twenty-fold, so a verdict
  on it would be a horizon verdict filed under a bar size: the confound R-HORIZON-RESOLUTION recorded in the other
  direction.
- **O2 (d), O3 (a), trial cost:** MinBTL and PBO name sampling frequency as a counted configuration; Hansen shows a
  larger universe weakens SPA; Harvey & Liu say correlated tests are worth less than independent ones. A weekly arm
  that agrees with daily at 80-99% of week-ends (step 1) is charged in full and contributes little that is new.
- **O4 (a), cadence:** Sepp & Lucic recommend weekly-to-monthly rebalancing and discretisation for trend systems on
  daily data, for turnover; FTSE Russell's net figures favour a lower cadence at 20 bps a transaction. Both are
  practitioner B, both selling; neither tested crypto at 160 bps.
- **Against:** Newfound — a coarse cadence fixed to one calendar day carries timing luck, more for momentum; NBIM
  reports a diversification gain from a weekly component (costs not counted).
- **Not found:** no source tests a weekly or monthly BAR arm against a daily arm at a matched horizon net of costs, and
  none tests crypto or FX at our costs. That is the reason step 4 measures it on planted worlds rather than citing it.

## 3. Step 3 — refine, and the recommendation

**Refinements, each from a break above.**
- **O2 is dropped.** Its weekly arm moves the horizon five-fold (Kurth et al.: horizon is what moves results) and its
  monthly arm cannot be judged: 0.02 to 0.26 trips a year (step 1, 1.2 O2 (b)). No refinement makes a monthly arm on
  20-30 years of data testable at a trade count a verdict can stand on.
- **O3 refined to O3' (weekly arm, time-faithful grids, counted in its own pool):** the only honest form of a weekly
  arm. It is charged as new trials (MinBTL, PBO) for a series that agrees with the daily arm at 80-99% of week-ends.
  Step 4 measures whether the counted pool gains power anyway.
- **O4 refined to O4' (a weekly decision cadence, trend families only, inside the 1d arm's counted pool):** reversion
  families are excluded because step 1 shows they lose (US stretch net>D 0.25). Newfound's timing-luck objection is
  carried as a limit: one fixed week-end is one schedule.
- **O1 refined to O1' (no new arm; the exclusion recorded with its evidence):** the row's own gap is that the longer
  bar sizes are *"excluded by a config list rather than by any evidence"*. O1' keeps the five arms and writes the
  exclusion of 1w and 1mo, with this note as its basis, into `config/hunt_config.yaml`, and the hunt plan carries it,
  so a reader of the plan sees that the longer sizes were measured and why they are not hunted.

**THE RECOMMENDATION (R-CL1179-1): O1'.** Add no weekly or monthly arm; record the exclusion and its evidence where the
hunt reads its arms. Reason: on our stores a longer bar size finds nothing the daily arm lacks at a detectable size
(differences a fifth of one SE or less), the monthly arm is untestable, a weekly arm is mostly a correlated copy that
MinBTL charges in full, and no source tests a longer bar arm against daily at a matched horizon net of cost.

**What would change it, fixed now so step 4 cannot be read to suit:** O4' (cadence) replaces nothing in O1' but is
ADDED to the recommendation, for the cost levels where step 4 finds its counted gain material on every seed; O3'
displaces O1' only if its counted gain is material on every seed AND exceeds O4''s by the materiality margin. The
rule and its numbers are section 4's.

## 4. Step 4 — pre-registration

Committed BEFORE the gate script. The gate is `scripts/mc_cl1179_weekly_arms.py`, committed alone after this section;
the results cite this section's commit.

**Disclosure (uncounted trials).** A draft of the gate was run three times while it was written, at 20 and 100
replicates, seeds 1214 and 99, to check that it runs and that its plant can turn RED. That draft showed counted gains
of about 0.05 for both weekly variants in the 160 bps worlds and about 0 at 20 bps. Seed 1214 is therefore NOT used
below, and the materiality margin was fixed in section 3 before that run, as one edge in twenty.

**Model (all a priori, stated in the script's docstring).** Daily log returns over 20 years (5,040 bars), Student-t(5)
noise. Null worlds: no predictability. Edge worlds: a latent AR(1) drift with a 60-day half-life, scaled so a
perfect-foresight daily rule has Sharpe 0.9. Cost levels 20 bps round trip (vol 1.5% a day) and 160 bps (vol 4%,
`loop_background.CLASS_COST`'s crypto figure).

**Pools, each tested as ONE counted family** (studentised max-mean against cash, moving-block bootstrap, block 20,
300 resamples, Hansen's recentring), level 0.05:
- **D**: ts_momentum N 63/126/189/252 and ma_cross N 50/100/150/200/250 on daily bars (9 members);
- **D+Wt** (O3'): D plus the same 9 on weekly closes at N/5 (18 members);
- **D+Dw** (O4'): D plus the same 9 deciding only at week ends (18 members).

**Replicates and seeds.** 400 null and 400 edge worlds per cost level, per seed; seeds **1215, 7 and one fresh**.

**Criteria.**
- **V1 (validity, plant):** the uncounted pick (the best of D+Wt chosen in sample, tested alone) on zero-cost null
  worlds must exceed the false-pass line 0.05 + 3 SE (SE = sqrt(0.05 x 0.95 / 400), line 0.0827): RED.
- **V2 (validity, twin):** the same choice counted (D+Wt as one family) stays at or under the line: GREEN.
- **V3 (validity):** every counted pool's false-pass rate on null worlds, at each cost, at or under the line.
- **M (materiality):** a pool's gain is its counted pass rate on edge worlds minus D's, paired by world; it is material
  when it is at least 0.05 AND at least 2 paired SE.

**Decision rule (fixed now).**
- If any of V1-V3 fails on any seed, the gate is INVALID and the recommendation stands as O1' with the gate's failure
  stated; nothing is added.
- **O4' is ADDED** to O1', for a cost level, when D+Dw's gain is material at that level on all three seeds.
- **O3' displaces O1'** only when D+Wt's gain is material at a level on all three seeds AND exceeds D+Dw's gain there
  by at least 0.05 on all three seeds.
- Otherwise **O1' stands alone**.

**What this does not test.** Monthly bars (step 1 shows them untestable); the reversion families (excluded from O4' by
step 1); the loop's real SPA (10,000 resamples) and its real grids; regime change; timing luck (one week-end schedule).

The simulation leg is declared with the results, once the gate exists in the tree.

**Agreement:** before the gate runs, the store (step 1) and the literature (step 2) agree that a longer bar size adds no
detectable edge and that what lower cadence changes is turnover; they disagree on nothing yet measured, and neither
covers crypto at 160 bps, which is the simulation leg's to settle. Restated with the results.

## 4a. Step 4 — pre-registration, amended (supersedes section 4's gate commit; criteria unchanged)

Committed 2026-12-14 after a first run of the gate at 82e02049. **Why amended:** that gate carried no module-level
`R24` declaration, so the commit route (`tools/r24_conformance.py`) refused the results as a simulation leg, and the
gate may not be edited between its pre-registration and its results. The gate is therefore re-committed alone after
THIS section, with the `R24` literal added and **no other change** (its diff is that literal and the docstring's
pre-registration line), and run again.

**Disclosure.** The first run's outputs (seeds 1215, 7 and fresh 323396) are kept, unreported as results, in
`research/data/R-CL1179/prereg1_run/`; it was seen before this amendment. Its reading: every validity criterion held
and no gain was material. Because the model is deterministic per seed, seeds 1215 and 7 will reproduce it exactly; the
third seed is a NEW fresh draw, not 323396.

**Everything else in section 4 stands unchanged**: model, pools, replicates, V1-V3, M, and the decision rule.

*(Dated note, 2026-12-14, after the results: the gate this section re-commits is `scripts/mc_cl1179_weekly_arms.py`,
the one section 4 names. This line adds its path for the readiness reader and changes nothing else.)*

## 5. Results of the pre-registered gate (pre-registration 754e289a, amended 1e1218d6; gate abcee393)

Run on 2026-12-14 with 400 null and 400 edge worlds per cost per seed, and 300 resamples. Outputs are in
`research/data/R-CL1179/gate_1215.txt`, `gate_7.txt` and `gate_621779.txt`. Seeds 1215 and 7 reproduce the first
run (`prereg1_run/`) exactly, as section 4a said they would.

| Seed | Plant (uncounted, zero-cost null) | Twin (counted) | Counted false-pass, max over pools and costs | Gain D+Wt 20 / 160 bps | Gain D+Dw 20 / 160 bps |
|---|---|---|---|---|---|
| 1215 | 0.1525 RED | 0.0325 GREEN | 0.045 | 0.0275 / 0.0375 | 0.0175 / 0.0350 |
| 7 | 0.1275 RED | 0.0400 GREEN | 0.040 | 0.0075 / 0.0325 | 0.0050 / 0.0375 |
| 621779 | 0.1600 RED | 0.0325 GREEN | 0.050 | 0.0075 / 0.0125 | 0.0125 / 0.0125 |

The false-pass line is 0.0827. The paired SE of every gain is 0.0075 to 0.0124.

- **V1, V2 and V3 hold on every seed.** The gate is valid.
- **No gain is material on any seed.** Every gain is under 0.05. O4' is NOT added, and O3' does not displace O1'.
- **THE RECOMMENDATION STANDS AS STATED: O1'.** No weekly or monthly arm is added. The exclusion of both, with this
  note as its evidence, is recorded where the hunt reads its arms (`config/hunt_config.yaml`).
- **What the run shows that the rule did not decide.** At 160 bps, both weekly variants gain 0.0125 to 0.0375 on
  every seed. That is ~~about 1 to 3~~ about 1.3 to 4.1 paired SE *(corrected 2026-12-14 by the verify run: 0.0125/0.0097 to 0.0375/0.0092)*: the sign is consistent, but the size is under the margin fixed before
  the run. It is the turnover effect that step 1 measured, recorded as an E-grade observation for any later cadence
  pre-registration on the crypto class. Nothing is built on it.

**Simulation leg:** scripts/mc_cl1179_weekly_arms.py

**Agreement (restated with the results):** all three legs agree that a longer bar size adds no counted power that the
daily arm lacks.
- The store shows differences of a fifth of one SE or less, and a monthly arm that cannot be judged.
- The literature has no matched test, and it counts every arm as a trial.
- The simulation finds every weekly gain under materiality at both costs.

They disagree only at the margin. The store and the simulation both show a small, consistent turnover gain at high
cost. The practitioner sources (grade B) recommend acting on it, and the pre-registered rule does not.
