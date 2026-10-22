# What should a strategy's data requirement be keyed on? (CL-39 sub-ruling 5, the qualification) — 2026-10-09

RESEARCH ONLY. No existing file edited; no vault, ledger or git write; no daemon; no vendor fetch.
New files: `scripts/mc_data_requirement_key.py`; `artifacts/data_requirement_key_2026-10-09/`
(`mc_keys.json`, `r1_noise_share.json`, `r2_top_gainers_real.json`, `census.json`, `run_all_{1,2}.log`,
`sha1_run{1,2}.txt`). Seed 20261009, 100 reps a cell, two full runs byte-identical (sha1 of mc_keys.json 67ffa6fc).
Grades: A peer-reviewed/replicated; A- peer-reviewed, replication unchecked; B practitioner/vendor; D our own
measurement or simulation; E chosen a priori, to be pre-registered.

Hussain, verbatim: *"b, but I need you to go and check if per shape's data requirement is the right call ... for
momentum on a higher timeframe i think bar level data would be enough but its for the top gainers id need the
tick level data. its an example, i need you to research and confirm"*.

---

## 0. Verdict

**Keying the data requirement by shape alone is wrong. He is right about the principle: the same shape needs
different data at different speeds.** Grade: mechanism A (Roll 1984; Aït-Sahalia & Mykland/Yu; Conrad-Gultekin-Kaul
1997), magnitude D (our simulation and the cached data).

**His example comes out differently on our own data.** For the top gainers, bars are not the binding problem. On
199 cached crypto pairs over the last year, a causal top-5 ranking loses money before costs at every horizon tried.
When a day's eventual top-3 gainer first shows in a causal 1h top-5 on 15m bars, a median 84% of that day's move is
still ahead (82% fifteen minutes later). The hard part is telling the eventual winner apart from the many coins that
spike and then revert. That is selection, and tick data does not solve it. Tick data pays only when an edge lives
inside the first minutes AND the bot can execute inside those minutes. The estate measures no execution latency
today.

**What the requirement should be keyed on** (option c, with shape as one input):
1. **The fields the rule reads.** All 16 loop families read closes only.
2. **The sign of the bias a stale or bounced price puts on the rule.** The shape decides this sign: reversion
   shapes are pushed toward a false pass, momentum shapes toward a false kill.
3. **The noise share of the instrument at that bar**, measured. This is a property of the instrument and the
   interval, not the shape.
4. **How fast the edge acts**: measured after the run as delay retention, and declared before spawn wherever the
   hypothesis states a horizon (a cue such as "top gainers intraday").

Shape × interval (option b) is better than shape-only and still wrong in both directions.

---

## 1. Sources

| # | Source | Grade | What it establishes |
|---|---|---|---|
| S3 | Roll (1984) *J. Finance* 39(4) (read 2026-10-08) | A | "the expected value of the spread-induced serial covariance is independent of the time interval chosen". The bounce variance s²/2 is fixed and its share of a bar's variance falls as 1/Δt, so noise share is a property of instrument × interval. |
| S2 | Aït-Sahalia & Mykland (2003/RFS 2005) (read 2026-10-08) | A | "very high frequency data are mostly composed of market microstructure noise". Finer is not automatically better. |
| S14 | Aït-Sahalia & Yu (2009), *Ann. Appl. Stat.*, arXiv 0906.1444 (abstract read today) | A- | "more liquid stocks ... have lower noise and noise-to-signal ratio measured from their high frequency returns". The noise share is keyed to the instrument's liquidity. |
| S4 | Conrad, Gultekin & Kaul (1997) *JBES* (abstract) | A | "accounting for this 'bounce' by using bid prices eliminates all profits from price reversals ... any remaining profits disappear at trivial levels of transaction costs". Reproduced below: once the spread is charged, the bounce false pass disappears. |
| S15 | Zaremba, Bilgin, Long, Mercik & Szczygielski (2021), *IRFA* 78 (abstract read today) | A- | "cryptocurrencies with low last day's return significantly outperform their counterparts with high last day's return ... the daily reversals result from the illiquidity ... the handful of largest and most tradeable coins exhibit daily momentum rather than a reversal". Independent support for R2 below. |
| S16 | Kitron & Wengrowicz, arXiv 2608.21888 (Aug 2026, preprint, abstract only) | B | At 15 min, "90% of 183 Binance pairs carry significant directional reversal against 2.7% of 187 US stocks and ETFs". The effect is about 1.3 bp, tiny against costs. |
| S1, S5-S13 | as recorded in `data_req_research.md` §1 | A- to B | Latency cost scales with σ√Δt/spread (S1). Institutional model-to-fill cost is 1-2 bp at a daily horizon (S5). Stale prints create spurious lead-lag (S13). |

**Cited and not quoted (these shape nothing):** Lo-MacKinlay magnitudes, Hasbrouck, Bouchaud et al. on impact
time scales, López de Prado's information-driven bars, Gao-Han-Li-Zhou intraday momentum, and the Binance/Kraken API
field documentation (§5).

---

## 2. Reconciliation — code, vault, ledger (R4: file and quote)

- **Two owners disagree about the shapes of the 10 families (R4(a), and this is the finding).**
  - `shape_family_map.py` maps shape → family for 11 E15a targets. Only 6 of the loop's 16 families are targets.
  - `scripts/loop_background.py` `KU_HYPS` already assigns each of the other 10 a shape "from the map's closed
    vocabulary": ma_crossover, macd and hull_ma → ma_cross; stoch_rsi → oscillator_extreme; bollinger_squeeze and
    vcp → breakout; log_corridor, divergence, dead_cat and martingale_dca → stretch.
  - Sub-ruling 5's premise ("10 of 16 have no shape") is therefore true of the map file and false of the loop.
  - Addendum 533's note counts the 16 as 9 momentum / 5 reversal / 1 seasonality. The KU_HYPS assignments give
    8 / 7 / 1. A third reading.
  - `shape-family-map-2` can adopt KU_HYPS's assignments as its draft. They need his ratification as shapes; today
    they are a screen-window convenience.
- **Data requirements in code.**
  - `screen_core.SHAPE_REQUIREMENTS = {"oscillator_extreme": ("volume",)}`, from addendum 492. Volume is a mark for
    bounce, and bounce is an instrument × interval property, which is the same point as this note.
  - It is reached only via `shape_hunt`. The loop passes `fields_present=("close",)` to the data gate.
- **The loop has no cross-sectional family.** `xs_momentum` exists in `run_specifications.GRIDS` (252-day lookback,
  daily closes are enough), but it is not in `EFFECTS`. "Top gainers" exists only as:
  - the H37 opportunity list (addendum 223: top-3 by close-to-close, an outcome definition);
  - the CL-34 cue (`scripts/mc_uu_cue.py`), which rightly refuses an outcome-selected set.

  So one shape, `cross_sectional`, already carries two requirements: daily closes at 252 days, and sub-hour
  synchronous snapshots for intraday gainers. This is his point, found in the code.
- **Fills.** `run_specifications.single_returns` fills at the decision bar's close, with zero latency
  (2026-10-08 trace). `t1_paper.py` fills one bar later.
- **Caches.**
  - Intraday is closes only. `market_data.py:479` reads `series.append((ts, float(b[4])))`: from every Binance kline
    it keeps the close and DISCARDS the open, high, low, volume and trade count already in the response.
  - OHLCV for about 134 series is stale since 2026-09-01.
  - No ticks, quotes or depth feed the loop. `kraken_depth_adapter.py` exists, unwired.
- **Pre-spawn vs post-run.**
  - Known before spawn: family (and so shape, fields and bias sign), interval, instrument, its cached closes (and so
    the noise share), the registry cost, and the family's measured turnover (`TURNOVER`).
  - Known only after the run: delay retention. It is cheap: the same backtest with the fill moved one 15m cache step,
    on data already held, wherever a 15m cache exists.
  - A hypothesis's reaction horizon is pre-spawn only if the hypothesis states one.

---

## 3. Break-test

### 3.1 MC: four keys, six planted worlds, 2,000 cells

**Set-up.**
- Grid: 1-minute; efficient price plus iid Roll bounce.
- The bar verdict follows the estate's convention: decide on the close, fill at that close, last-trade prices,
  the true spread charged (so this tests data, not cost; cost is CL-65's).
- Truth: the same rule run on quotes (mid), executed λ later at the ask or bid. λ = 1 min is a fast bot; λ = 15 min
  is the estate's cache grain.
- Pass test: t > 1.96. This is a proxy, not the KC4 judge.

**The keys.**
- K1: shape only.
- K2: shape × a per-shape bar floor.
- K3: measured. The verdict is read at the first observable print (+15m) net of spread. A passing cell whose gross
  edge does not survive the 15m step (retention < 0.70) is REQUIREd finer data.
- K4: K3 plus the hypothesis's declared horizon (< 60 min → REQUIRE).

**Totals, truth = quote bot at 1 minute:**

| key | correct | false passes | missed edges | data asked | of it needless | top-gainer tick edges missed (of 200 reps) |
|---|---|---|---|---|---|---|
| K1 shape only | 65.7% | 28 | 102 | 600 | 556 | 21 |
| K2 shape × interval | 72.3% | 45 | 19 | 700 | 490 | 0 |
| K3 measured | **93.5%** | 12 | 117 | 201 | **1** | 0 |
| K4 measured + declared | 88.2% | **7** | **15** | 801 | 215 | 0 |

**Totals, truth at 15 minutes (the estate's own grain):** K1 61.0% (212 false passes), K2 76.5%, **K3 98.3%**
(12 / 22 / 1 needless), K4 83.3% (312 needless). Fine data is needless when execution is slow.

**Per world (bar verdict right = bar verdict equals the 1-minute quote-bot truth):**
- **Same shape (trend), two speeds.**
  - Slow drift (half-life 20 days) at 1d: bars right 98%.
  - Fast drift (half-life 20 minutes) at 15m: bars right **14%**. A 1-minute quote bot finds the edge 86% of the
    time; on bars the bounce masks it. This is his example, confirmed.
- **Bounce-only reversion (no edge; FX-like: σ 10%, spread 20 bp).** With the spread charged, bars pass only 0-2%
  at every interval, even though measured ρ is 0.87 at 15m. The bounce false pass is a cost omission, not a
  resolution problem (S4).
- **True 2-day reversion.**
  - At 1d, bars are right 90%.
  - At 4h, bars pass 43% against a real edge of 11%. K2 accepts stretch at 4h and is wrong. K3's +15m re-read
    passes 3%.
- **Top gainers, 2-hour continuation (B).** Bars are right at every interval, and a 1h ranking captures the edge.
  A minute-by-minute bot earns +547 bp an event.
- **Top gainers, move within 25 minutes (B2).**
  - At 15m: bars pass 100%; the quote bot passes 76% at 1 minute and **0% at 15 minutes**.
  - The tick bot earns +221 bp an event.
  - No bar clock reaches this edge. Only K2/K3/K4 ask for the data, and only a ≤1-minute executor can use it.
- **Plant: hindsight top-gainer ranking** (rank by the bar's own future move). Passes 100% in every cell, so it is
  RED as required, and is refused by the cue door's truncation check (CL-34).

### 3.2 Real data (cached, read-only; caches as of today)

**R1. Noise share ρ = s²/(2σ²_bar), measured at 15m and scaled by Roll's interval invariance.** Each cell gives the
median ρ and, in brackets, the share of instruments over 10%. The 15m estimate has a standard error of about 0.008;
a direct 1d estimate has about 0.06 and is contaminated by true reversal, so it is not used.

| class (n) | 15m | 1h | 4h | 8h | 1d |
|---|---|---|---|---|---|
| crypto majors (14) | 1.8% (7%) | 0.5% (0%) | 0.1% | 0.06% | 0.02% |
| crypto alts (255) | 7.3% (36%) | 1.9% (3%) | 0.5% (2%) | 0.2% | 0.08% |
| FX (152) | 12.6% (62%) | 3.5% (11%) | 0.9% (3%) | 0.5% (3%) | 0.15% (1%) |
| US equity (72 sampled) | 1.8% (7%) | 0.5% (1%) | 0.1% | 0.06% | 0.02% |

The 15m stale share (bars with zero change) is a median of 9.4% for alts, 4% for majors, 3.3% for FX and 0.8% for
US equities. **The requirement varies with instrument × interval, and shape does not enter.**

**R2. Top gainers on the real panel** (199 Binance-sourced pairs, 2025-10-09 to 2026-10-09; top-5 by causal
trailing return; excess over the equal-weight universe, before costs):
- 1h ranking, held 1h: −17.9 bp (t −11.6).
- 4h ranking, held 4h: −36.3 bp (t −6.3).
- 24h ranking, held 24h: −201 bp (t −6.2).
- Yesterday's top 3, held today: −157 bp (t −3.5).
- Hindsight top 3 (the H37 definition): **+1,879 bp a day (t 40.6). This is an outcome, not a signal.**
- Reversal, not continuation, which agrees with S15 and S16. Filling later loses less because the edge is negative.

**R3. When could a top gainer be seen?** Over 1,091 top-3 gainer-days, the median share of the day's move still
ahead was:
- 84% at the first causal 1h-top-5 sighting;
- 82% 15 minutes later;
- 77% one hour later.

The largest single hour carries a median 49% of the day's move. This is conditioned on hindsight, so it shows
timing is not the binding loss, not that the edge exists.

### 3.3 Census

**The 14 passes, all at 1d** (12 not void):
- **K1** sends 6 to "quotes required": every reversion-shaped pass, at ρ 1-5%. All 6 are needless.
- **K2** accepts all 12.
- **K3/K4** read all 12 at their first tradable price on data already held (next open for equities; the 15m cache
  for FX). AIQUY divergence (retention 0.68) and PSO stretch (0.53, measured at a whole day's delay; no OHLCV) fall
  under 0.70. At 1d that calls for a re-read at the first tradable price, not new data. Both stayed positive on
  2026-10-08 (AIQUY next-open Sharpe 0.73 → 0.51; PSO 0.45 → 0.24 at a day's delay).
- **No new data source is needed for any pass.**

**Measured retention at +15m** (2026-10-08 grid, 6 instruments, cells with gross SR > 0.3; grade D, thin): below
0.70 for stretch_reversion at 15m and 1h, stoch_rsi at 15m and 1h, divergence at 1h, ts_momentum at 15m, and
martingale_dca at 4h/8h/1d (1 cell each). The d/H rule computed from turnover predicts ≤ 2% loss for most of these.
**Delay loss cannot be read from a static table, by shape or by family. It must be measured.**

---

## 4. Proposal — what `shape-family-map-2` keys on (for ratification, in plain words)

> *"The shape map keeps its job: which family a mechanism belongs to. It now covers all 16 loop families, starting
> from the shapes the loop already uses (KU_HYPS). Each shape also records which way a stale or bounced price
> pushes its results. Data requirements are not set by shape. They are set per cell from four things: the fields
> the rule reads, how noisy that instrument's prices are at that bar size (measured), how fast the edge acts
> (measured by re-running the backtest one 15-minute step later, and taken from the hypothesis where it states a
> horizon), and whether we can execute that fast. Every cell is judged at the first price it could really have
> traded, net of a measured spread. A cell whose edge does not survive that, or whose hypothesis says it acts
> within an hour, is recorded as waiting on finer data. It never passes on bars."*

### The table it implies

The table applies to the 16 families × 5 intervals.

**Tiers.**
- **T0:** the cached closes at that interval, plus the 15m cache for the +15m re-read, plus the registry spread.
- **T1:** T0 plus a MEASURED spread for the instrument (a quote sample), not a class interim.
- **T2:** sub-15m data (1m bars or trades) plus a measured execution latency.

| family (shape; which way bounce pushes) | 1d | 8h | 4h | 1h | 15m |
|---|---|---|---|---|---|
| ts_momentum (trend; toward a false kill) | T0 | T0 | T0 | T0 / T1 FX, alts | T1 FX, alts; T2 if retention < 0.70 (measured 2/3) |
| breakout, bollinger_squeeze, vcp (breakout; false kill) | T0 | T0 | T0 | T0 / T1 FX, alts | T1 FX, alts; T2 on retention |
| ma_cross, ma_crossover, macd, hull_ma (ma_cross; false kill) | T0 | T0 | T0 | T0 / T1 FX, alts | T1 FX, alts; T2 on retention (macd, hull_ma hold about 3h and 2.3h) |
| stretch_reversion, log_corridor, divergence, dead_cat (stretch; **false pass**) | T0 | T0 | T0 | **T1** FX, alts; T2 on retention (stretch, divergence measured < 0.70) | **T1 mandatory** FX, alts; T2 on retention (stretch measured 3/4) |
| martingale_dca (stretch; false pass) | T0 | T0 | T0 (retention measured low, re-read) | T2 candidate (hold about 1.5h, d/H 16%) | **T2** (hold about 23 min) |
| rsi_reversion, stoch_rsi (oscillator; **false pass**) | T0 | T0 | T0 | **T1** FX, alts; T2 on retention (stoch measured 2/3) | **T1 mandatory**; T2 on retention (stoch measured 3/4) |
| seasonality (calendar; none) | T0 | T0 | T0 | T0 / T1 FX, alts | T1; the session or venue clock, not the bar |

How to read the table:
- "On retention" is a post-run check, not a pre-spawn refusal.
- The T1 condition is per instrument (ρ_15m-scaled > 0.10). In practice it touches FX and alt-coin cells at 15m and
  1h only.
- A hypothesis that declares a sub-hour horizon (for example, top gainers intraday) is T2 at every interval.
- The volume mark addendum 492 requires for the oscillator screen stays, as a field requirement.

---

## 5. New data sources: need, cost, feasibility

1. **Free, already fetched, discarded (do this first).** Binance klines carry open, high, low, volume, trade count
   and taker-buy volume in the same response the estate already pays nothing for. `market_data.py:479` keeps only
   the close. Keeping them gives:
   - Corwin-Schultz/EDGE spreads at 15m;
   - real volume marks (addendum 492's oscillator requirement);
   - a stale-bar flag.

   Cost: a code change and about 5x the cache size. (The field list is from the vendor's documentation, cited and
   not quoted.)
2. **Spread measurement, T1.**
   - The Kraken public ticker and Depth (`kraken_depth_adapter.py` exists) and the daily venue_fees loop already
     sample spreads for traded names. Extending the sample to the hunted alts and FX costs no money.
   - IBKR: `scripts/ibkr_quote_spread.py` exists and waits on the gateway login.
3. **Tick / trades, T2.**
   - Kraken publishes full trade history on the public Trades endpoint, free and paginated. This is not verified
     at origin this session; the repo has no caller.
   - The cost is engineering, storage, and a **latency measurement**: `latency_monitor.py` says "Apex measures no
     latency of any kind".
   - **No current consumer:** all 14 passes are 1d; the 15m cells pass the cost-speed door 0 of 318 times; the
     top-gainers hypothesis is not a loop family.
   - Recommendation: build T2 only when a hypothesis that declares a sub-hour horizon reaches the queue (a CL-34 cue
     or a new family), and pair it with a latency measurement.

---

## 6. Attacks

- **Hindsight thresholds.**
  - The 0.10 and 0.70 lines are from 2026-10-08 (U2/U4, grade E) and were not tuned here.
  - The 60-minute declared line is new here, and E: one cache step is ≥ 25% of the horizon by d/H.
  - World amplitudes were tuned for power once each, recorded in the script. The first tuning pass found two design
    errors, kept on record: the truth must be a quote bot, and the bar must charge the true spread. Before those
    fixes K1 looked better on false passes.
- **Pre-spawn vs post-run.**
  - K3's retention needs a run. It is the same backtest re-read, on data already held, so it gates the VERDICT, not
    the spawn.
  - What K3 cannot do is discover an edge that lives below the cache grain when the bar verdict fails. Only a
    declared horizon (K4) can ask for that data before spawn. Undeclared sub-grain edges remain the UU finder's job.
- **Settled rulings.**
  - shape-family-map-1's ratification (addendum 111) is untouched: shape → family stays data, versioned, and
    mechanism-only.
  - CL-39 sub-rulings:
    - 1: defect and shortfall checks stay apart; these are SHORTFALL-class checks.
    - 4: the bar-size route is not reopened. T2 is new DATA at the same bar, not a new bar size.
    - 5: until map-2 is ratified, unmapped families stay record-only.
  - CL-76 (vault row, read): *"the statistic that finds each kind of edge differs by SHAPE"*. This proposal agrees
    with it: shape keys the SCREEN statistic and the bias sign. It does not key the data requirement. No conflict.
- **Duplication.** The ρ check belongs in `screen_core.require_data` / the data gate, not a new module, and its
  defect half (stale share) belongs in the sentinel's shared checks per sub-ruling 1. U1 (fill at the first
  observable print) is the 2026-10-08 latency proposal, not a new rule.

---

## 7. Honest limits

- **Synthetic worlds and truth.** The worlds are synthetic, and the truth is a model of a quote-equipped bot at an
  a-priori 1-minute latency.
- **The pass test is a proxy.** It is a t-test, not the KC4 judge, run on full samples, not holdouts.
- **Roll's estimator reads zero spread under true momentum.** In the fast-trend world, measured ρ was 0 at a 30 bp
  spread. It cannot measure the spread for momentum-signed rules, so T1 must come from quotes or OHLC, not from
  closes.
- **The real panel is not Kraken.** The prices are Binance, closes only, with no high or low.
- **R3 is conditioned on hindsight.**
- **The census retention figure is thin:** 6 instruments.
- **The real caches move.** The R1/R2 hashes hold as of 2026-10-09 only.

---

## 8. Questions for Hussain

1. **Ratify the key** (§4 wording): requirements are set per cell from the fields read, the measured noise share,
   the measured or declared reaction speed and our execution speed. The shape map carries only the family and the
   bias sign.
2. **Ratify the shapes for the 10 families** as `KU_HYPS` already assigns them, or amend any. In particular,
   martingale_dca, dead_cat and log_corridor are filed under "stretch".
3. **Adopt provisionally the three E lines:** ρ > 0.10 → measured spread required; retention < 0.70 → finer data
   required; a declared horizon < 60 min → T2.
4. **The top-gainers tick route.** Hold it until a sub-hour hypothesis is in the queue (recommended), or build it now
   (Kraken trades plus a latency measurement)?
5. **Keep the discarded Binance OHLCV fields** (free; engineering's)? This is put to him because it changes cache
   size and the provenance schema.
