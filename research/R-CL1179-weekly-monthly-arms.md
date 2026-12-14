# R-CL1179 — weekly and monthly bar sizes in the hunt, by the four steps (F131 / CL-1179)

**Four-step: step 1 of 4**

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
