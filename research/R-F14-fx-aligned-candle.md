# R-F14 (second fold) — the FX aligned daily candle, and which clock the vendor's is on

*Cluster `F14-VENDOR-FETCH-AND-TIME` #2, fault CL-327, session prod-49, 2026-10-19. Approved by Hussain in
ledger addendum 797: "this has to be kept modular and we've got to reseach and break test while building. has to
be done carefully and professionally". Seed: `research/HANDOVER-F14-fx-aligned-candle.md`. Gate:
`scripts/mc_f14_fx_candle.py`.*

## 0. The gap (R3), and what the build does that no check requires

The vendor's FX daily candle ends at different hours for different pairs (16:00 New York for 98 of 149, 17:00 for
23, 00:00 UTC for 21 by the hourly feed, `research/R-F14-vendor-fetch-and-time.md` §3), and its row does not say
which. The estate today reads every pair's vendor close as if one clock governed them all. The build gives the
estate its own candle at the ONE ruled cutoff (17:00 New York, addendum 768), built from the vendor's 1-minute
bars. It says of every day how much of the day it saw, and it never publishes a day it did not see. It also
answers R-F14-1's open question (when is a vendor candle finished?) from the vendor's OWN minutes, not from the
one-price hourly feed.

Modules, each with its own tests and a plant and twin:

| piece | module | tests |
|---|---|---|
| cutoff | `adaptive_apex/series/fx_day.py` | `tests/test_fx_day.py` |
| minute fetch | `adaptive_apex/data_vendors/market_data.py` `eodhd_minutes` | `tests/test_fx_minute_budget.py` |
| call budget | `adaptive_apex/data_vendors/fx_minute_budget.py` | `tests/test_fx_minute_budget.py` |
| builder and own store | `adaptive_apex/series/fx_candle.py` | `tests/test_fx_candle.py` |
| vendor comparison | `adaptive_apex/series/fx_vendor_compare.py` | `tests/test_fx_vendor_compare.py` |
| drift alert | `adaptive_apex/series/fx_drift.py` | `tests/test_fx_drift.py` |
| runner | `scripts/build_fx_candles.py` | (the gate) |

## 1. Pre-registration — fixed before the first real reading (2026-10-19)

Written after the power simulation of §2 and before any real pair was compared. Every figure is **chosen a
priori** unless marked otherwise.

**The comparison (R-F14-1's question).** For each FX pair in the cache, from the SAME 1-minute bars, read the
close at three candidate clocks: 16:00 NY on D, 17:00 NY on D, 00:00 UTC at the end of D. The close is the newest
minute strictly before the clock's close and no more than 60 minutes stale. Compare it with the vendor's own
daily close for D, on weekdays only.

* e = |log(C_built / C_vendor)| in basis points; m(c) = its median over the shared days; w(c) = the share of
  untied days (the two nearest clocks differing by more than 0.01 bp) on which c is the nearest.
* MATCH(c): c has the least m, m(c) <= **1.0 bp**, w(c) >= **0.80**. AMBIGUOUS: the least m is within 1.0 bp and no
  clock wins 80%: a hold, never resolved to the nearer one. NONE: no clock within 1.0 bp, a finding, never forced to
  the nearest. INSUFFICIENT: fewer than **40** shared days.
* Why 1.0 bp: a vendor candle built from these minutes reproduces to rounding, and a close one hour off moves by the
  hour's return, several bp on a major. Why 0.80: four days in five. Why 40: two trading months. Sensitivity at 0.5
  and 2.0 bp is reported and decides nothing.
* **Windows** (each one 1-minute request per pair, at most 120 days):
  * **W1, primary:** trading days 2026-01-20 to 2026-05-15. It spans the US DST change of 2026-03-08, which §2 shows is
    required: a fixed-UTC vendor clock is indistinguishable from a New York one inside a window with no DST change.
  * **W2, history:** 2016-01-19 to 2016-05-13 (spans 2016-03-13).
  * **W3, current:** the newest 119 calendar days closed at the run (no DST change; it checks that the clock is
    still the one W1 read).

  A pair's verdict is W1's. W2 and W3 are reported as the same verdict or as a changed one.
* **R-F14-1's answer is fixed now, before the reading:** (a) is CONFIRMED for a pair whose W1 verdict is MATCH at a
  clock no later than 00:00 UTC next day. It is REFUTED for a pair whose diagnostic clock (below) is later. A pair
  that reads AMBIGUOUS, NONE or INSUFFICIENT is reported by name, with its diagnostic, and is not counted as
  confirming.
* **Diagnostic, not pre-registered and deciding nothing:** for a non-MATCH pair, the same statistic at every whole
  hour in New York and in UTC (`fx_vendor_compare.diagnose`).

**The candle's hole rules** (`series/fx_candle.py`). A day is a HOLE if:

* coverage is under 0.50;
* a run of missing minutes inside it is 180 or more;
* the first minute is more than 60 minutes after the open, or the last more than 60 minutes before the close;
* or two different bars share one minute.

The reasons are in the module's docstring. Hole rates are reported per pair and none of these thresholds is moved
after the build.

**Divergence characterisation.** Per pair over W1, the median, p95 and maximum of e between the CANONICAL candle and
the vendor's daily close.

**The drift alert** (`series/fx_drift.py`). Per pair, the daily e at the pair's MATCHED vendor clock. It is DRIFT
when the median over the newest 20 shared days exceeds 1.0 bp **and** exceeds 3 times the pair's own baseline (the
median of the 250 shared days before them, floored at 0.1 bp). It is CLOCK_MOVED when the nearest clock over those
20 days is no longer the matched one on at least 80% of the untied days.

*Dated amendment, 2026-10-19, before any real drift reading:* CLOCK_MOVED is read FIRST, and only when ANOTHER
candidate clock reproduces the vendor over the newest 20 days by the MATCH rule (median within 1.0 bp, nearest on 80%
of untied days). The rule as first written above read a 4 bp feed shift as a clock move on both of the gate's fixed
seeds (its I5), because a shifted feed makes a neighbouring clock nearer on some days without reproducing the vendor.
The DRIFT condition is unchanged.

**Plants** (the gate; each must turn its invariant RED, with a healthy twin on the same path):

* P1, a fixed-offset cutoff (no DST);
* P2, a vendor candle stamped on another clock;
* P3, a multi-hour hole published as a whole day;
* P4, a splice of a second feed's bars into the 1-minute day;
* P5, the drift alert, a vendor feed that moves.

## 2. Simulated — the statistic's power, before the real reading

A random walk per minute over 170 days from 2026-01-20, spanning DST, with the 16:00-18:00 NY hours at 0.3 times the
volatility. Vendor close = the minute close at a true clock times a feed noise. Per-minute volatility was 0.6, 1.3
and 3.0 bp, noise 0, 0.3 and 1.0 bp, 6 seeds each: 270 simulated worlds through `fx_vendor_compare.read_pair`.

* **No wrong MATCH in 270 worlds.** Every MATCH named the true clock.
* True clock 16:00 NY / 17:00 NY / 00:00 UTC, noise <= 0.3 bp: MATCH on 107 of 108 worlds (one AMBIGUOUS). At 1.0 bp
  noise on the quiet pairs (0.6 and 1.3 bp a minute) the verdict falls to AMBIGUOUS on 22 of 36: a hold, never a
  wrong clock. At 3.0 bp a minute, 1.0 bp of noise still matches all 18.
* True clock 13:00 NY (another clock): NONE on all 54. The least median was 4.5 to 30 bp.
* True clock fixed 21:00 UTC across the DST change: AMBIGUOUS on 53 of 54 (one NONE). The median is 0 at the matching
  side of each half-year, but no single candidate wins 80%. This is why every window that decides a verdict spans a
  DST change.

## 3. Sources, graded

| grade | source | what it says |
|---|---|---|
| A | Ruling, ledger addendum 768 | the FX session closes at 17:00 New York |
| B | FXCM, education page (a broker) | "5 PM EST in New York is considered the beginning and end of the Forex trading day" |
| B | EODHD intraday API, the vendor's own answers (probed 2026-10-19) | 1m bars carry O/H/L/C/volume, the stamp is the minute's start, at most 120 days a request (150 answered HTTP 422), an unknown ticker answers 404 |
| B | IANA tz database via Python `zoneinfo` | America/New_York changes at 02:00 local on the second Sunday of March and the first Sunday of November |

## 4. Measured on this tree (2026-10-19, before the comparison)

* **The 1-minute feed quotes the weekend.** EURUSD on Saturday 2026-03-07 had 1,366 one-minute bars at about 2% of a
  weekday minute's volume, with 12 to 22 distinct closes per six hours. CHFZAR and MXNZAR are the same. The real
  market opens at Sunday 17:00 NY. **The vendor's DAILY series carries Saturday and Sunday rows** (EURUSD 2026-03-07
  1.1619, 2026-03-08 1.15694). Under the ruled convention those minutes belong to no trading day. The comparison reads
  weekdays only, and the count of weekend vendor rows is reported in §5.
* **DST never falls inside a trading day.** New York changes clocks at 02:00 on a Sunday, inside the weekend gap.
  Every canonical trading day is therefore 1,440 minutes; what moves is the UTC hour of the Friday/Monday boundary
  (22:00 UTC before 2026-03-08, 21:00 after). The handover expected 1,380 and 1,500-minute days, and computing the
  bounds refuted it.

## 5. The real reading

*(Appended after the run, below this line, without editing §1.)*

Run 2026-10-19 (`scripts/build_fx_candles.py compare`, every cached FX pair, 157), record
`artifacts/f14_fx_candle/compare_2026-10-19.json`. Code at commit b9638dc; pre-registration at 71d2777.

### 5.1 The pre-registered verdicts

| window | MATCH | AMBIGUOUS | NONE | INSUFFICIENT |
|---|---|---|---|---|
| W1 (2026-01-20..05-15, across DST) | 2 (GBPUSD, XAGUSD, both at 00:00 UTC end of D) | 12 | 136 | 7 |
| W2 (2016, across DST) | 0 | 0 | 132 | 25 |
| W3 (newest 119 days) | 3 (NOKAUD, XAGUSD, XAUUSD, all 00:00 UTC) | 25 | 125 | 4 |

**The vendor's FX daily is not its own 1-minute feed, for 136 of 157 pairs.** No pre-registered clock comes within
1.0 bp; at the best diagnostic offset (§5.2) the level still differs by a median of 2.5 bp (deciles 0.9 to 13.5 bp).
Sensitivity (decides nothing): at 0.5 bp, 147 NONE and 2 MATCH; at 2.0 bp, 94 NONE, 54 AMBIGUOUS and 2 MATCH. **The
verdicts are not stable over time:** of the two W1 MATCHes, neither holds its clock in W2 and one in W3. The 7
INSUFFICIENT pairs are degenerate or empty (EUREUR, GBPGBP, USDUSD, SGDCAD, NOKAUD, NOKNZD, NOKSGD).

### 5.2 Diagnostic, not pre-registered: WHEN the vendor's close is

This is the return-correlation sweep of `fx_vendor_compare.diagnose`, split at the DST change. W1 best correlation,
deciles 0.958 to 0.999. Its peak is sharp where the timing is real: CHFZAR scores 0.9988 at 0.0 h and 0.9965 a quarter
hour away.

* **2026: three families of pair.**
  * Majors and USD legs: 22:00 UTC before the DST change and 21:00 UTC after it, which is **17:00 New York**. These
    are the largest clusters: 62 pairs before DST, 73 after, and 69 in W3.
  * Crosses, including all three the estate trades (CHFSGD, CHFZAR, MXNZAR): **00:00 UTC on D itself**, the end of
    the PREVIOUS UTC day. That is 29 pairs before, 42 after and 45 in W3. CHFSGD reads 0.9989, CHFZAR 0.9988 and
    MXNZAR 0.9972, each at exactly 0.0 h.
  * A handful at 00:00 UTC at the END of D: GBPUSD, XAUUSD, XAGUSD, and 7 pairs in W3.
* **2016 is another clock again.** The two clusters are at 17:00 UTC on D (50 and 50, which does not move with US
  DST), and at **19:00 / 20:00 UTC on D-1** (37 and 34). The second cluster is a row dated D that closed on the
  evening of D-1.
* **So the misalignment is up to a whole date label, not "up to eight hours".** A cross dated D closes about 21 hours
  before a major dated D, and the clock a pair is on changed between 2016 and 2026 and, for EURUSD, within 2026
  (20:00 UTC in W1, 23.5 h at a lower peak of 0.9906 in W3).
* **CONTRADICTION, recorded and not resolved (R4 clause a).** `research/R-F14-vendor-fetch-and-time.md` §3 reads "the
  nearest 1h close per pair is 16:00 New York for **98**". The 1-minute timing puts the 2026 majors at 17:00 New
  York. That figure was measured on the cached 1h feed, which is a different, smoothed feed: EURUSD's 1h value at
  2026-07-01 20:00 is 1.138044, matching neither that hour's first 1-minute open (1.13789) nor its last close
  (1.13773). Its stamp convention against the minutes could therefore not be established. Which reading of the
  hourly measurement is right is not settled here. The minute reading is the one this build stands on.

### 5.3 R-F14-1, answered

* **Pre-registered rule:** CONFIRMED for 2 pairs (the W1 MATCHes), NOT_COUNTED for 155. The rule could not be decisive
  by itself, because the vendor's daily reproduces its own minutes on almost no pair.
* **Diagnostic:** 147 pairs have every best offset at or before +24 h (00:00 UTC on D+1), within option (a). 4 are
  UNMEASURED (the degenerate pairs). 6 read later: JPYCHF, JPYGBP, JPYUSD, MXNZAR, NOKCAD and SEKCHF, up to +30.5 h.
  **None of the six is credible.** Five peak weakly (correlation 0.62 to 0.89, in W2 or at the weak JPY crosses). NOKCAD
  peaks at +24.25 h at 0.9816, against 0.9808 at +23.25 h, and its level is 70 bp off. That peak is flat and cannot be
  told from the hour before.
* **Answer:** no credibly timed vendor FX close falls after 00:00 UTC on D+1.
  * Option (a) never trusts an unfinished vendor bar.
  * (b), 17:00 NY, would trust GBPUSD, XAUUSD and XAGUSD (and W3's other 00:00-UTC pairs) up to seven hours early.
  * (c), per-pair cutoffs, fails on history. Within 2026 the timing is fairly steady (17:00 NY for 73 pairs after the
    DST change in W1, and 69 in W3), but the 2016 clocks are different ones, including a row dated a day late, and
    EURUSD moved within 2026. A per-pair table would have to be dated per period, and nothing in the vendor's row says
    when the period changed.
  * Option (a) stands for the vendor's own bars. **It answers WHEN only.** WHAT a vendor bar holds is a different
    window per pair and per year. The estate's own candle (`series/fx_candle.py`) is complete at 17:00 New York on D
    by construction (`fx_day.is_complete`) and does not need R-F14-1 at all.

### 5.4 The candle itself

W1 over all pairs: 13,188 candles, of which 2,889 are holes:

| hole reason | candles |
|---|---|
| coverage | 2,080 |
| no minutes | 589 |
| stale close | 383 |
| gap | 313 |
| late open | 228 |

50 pairs have no hole, 97 have more than 10% holes and 19 have more than half (thin NOK, SGD and degenerate pairs).

The full store was built for the three traded crosses and their USD legs, from 2010. CHFSGD, for example: 4,380
trading days, 3,638 complete. Two feed properties show up only in the store:

* before 2021 the 1-minute feed stops 4 to 5 hours before Friday's 17:00 NY close, so about 52 Fridays a year are
  holes ("stale close", 574 of 596);
* CHFSGD has 90 days in 2024 with no minutes at all.

The hole rules were not moved after seeing this.

**The store as built** (`scripts/build_fx_candles.py build`, 2026-10-19, 416 requests of a 450 cap, 52 windows a
pair, no refusal). Every pair runs from 2010 to 2026-10-16:

| pair | complete | holes | stale-close holes | no-minute days |
|---|---|---|---|---|
| CHFSGD | 3,638 | 742 | 596 | 92 |
| CHFZAR | 3,564 | 816 | 591 | 167 |
| MXNZAR | 3,526 | 854 | 561 | 158 |
| USDCHF | 3,681 | 699 | 596 | 45 |
| USDSGD | 3,641 | 739 | 562 | 122 |
| USDZAR | 3,581 | 799 | 575 | 141 |
| USDMXN | 3,565 | 730 | 570 | 69 |
| EURUSD | 3,724 | 656 | 588 | 16 |

USDMXN starts 2010-01-07. **The early Friday stop is on every pair, EURUSD included:** before 2021 the own candle has no
Friday close anywhere, so a weekly reading of it before 2021 has no Friday-close week. The canonical candle differs from the vendor's daily by a median per
pair of 1.5 / 4.3 / 29.8 bp (quartiles). The traded crosses read 21.5 (CHFSGD), 44.3 (CHFZAR) and 34.0 bp (MXNZAR),
which is the size of a day's move: the vendor's cross candle dated D is mostly the PREVIOUS day.

The vendor's daily carries weekend rows for 156 of 157 pairs: 6,650 Saturdays and 27,211 Sundays.

**Agreement:** the three legs agree on the mechanism and disagree on one value.

* The graded sources (the ruling, FXCM) fix 17:00 New York as the session.
* The simulation (§2, 270 worlds) shows the statistic never names a wrong clock and holds rather than forces.
* The measurement on our own data agrees that the vendor's majors now close at 17:00 New York by timing. It disagrees
  with the earlier hourly-feed figure (16:00 NY for 98), a contradiction recorded in §5.2 and not resolved, and it
  shows the crosses on another day entirely.

## 6. What this does NOT do (LIMITS)

* Nothing reads the store. Which series a loop, a gate or the cross-asset panel reads is a ruling (Hussain's terms,
  addendum 797), and `tests/test_fx_candle.py` fails on any new importer of the builder.
* The store is built for the traded crosses and legs. The other pairs build when `build` is run again; it is
  incremental and capped at 300 calls a run.
* The drift alert has run only on planted worlds. On real pairs it reads UNMEASURED wherever the comparison found no
  MATCH, which is most pairs. The drift that matters (a vendor clock moving) is visible today only through the
  diagnostic sweep, re-run by `compare`.
* The stale-close and no-minutes holes are the vendor's 1-minute record. No second feed fills them, by design.

## 7. Evidence for the series choice (dated 2026-10-19, after R-F14-1 was ratified in addendum 818)

*Descriptive, NOT pre-registered; nothing here decides anything. It is evidence for Hussain's open question
(which series a loop, gate or panel reads), brought by amos-assistant. Measured read-only on this tree.*

**Who reads the vendor FX daily today** (found by reading the code; the two load-bearing rows re-checked by
hand). The paper path `scripts/t1_paper_run.py` takes FX through `resolve_access` → `get_daily` (close) and
`step_paper` signals, fills and scores on it; T0 parity `scripts/t0_parity_run.py` the same; sizing
`adaptive_apex/testing/capital_framework.py` `_series` (vol, worst day, correlation, seam refusal); the creation
gate and seam repair (`adaptive_apex/research/creation_gate.py`, `adaptive_apex/series/seam_repair.py`
`cache_usd_leg`); the creation loop's trials at a 1d hunt interval. The cross-asset panel reads NO FX (S&P names
only). The traded crosses carry four 1d strategies in `data/tester/registry.jsonl`: S-BG-7669 (CHFSGD) and
S-BG-7685 (CHFZAR), stretch_reversion, live in T1; S-BG-7900 and S-BG-7903 (MXNZAR), voided (addendum 665).
All four were judged on the vendor daily.

**What switching changes** (vendor daily close against the own 17:00 NY candle, complete own days, consecutive
weekdays; log returns):

| pair, period | corr, same date label | corr, vendor row one later | median abs return gap, same label / shifted | 20-day momentum sign disagreement, same label / shifted |
|---|---|---|---|---|
| CHFSGD 2010–2026 | 0.020 | 0.880 | 34.3 / 7.8 bp | 22.7% / 6.7% |
| CHFSGD 2026 | -0.101 | 0.920 | 27.3 / 5.8 bp | 8.4% / 2.4% |
| CHFZAR 2010–2026 | 0.000 | 0.940 | 75.1 / 12.0 bp | 23.8% / 4.8% |
| CHFZAR 2026 | -0.192 | 0.914 | 55.9 / 9.4 bp | 12.3% / 2.8% |
| MXNZAR 2026 | (vendor unusable, below) | | 48.8 / 7.1 bp | 18.7% / 2.9% |

Read: **a vendor cross row dated D is about one trading day BEHIND the own candle dated D** (spot check: CHFSGD
vendor 2026-10-12 = 1.5426, own 2026-10-12 opens 1.54231, i.e. the evening of 10-11). On the same label the two
daily return series are uncorrelated. Anything that joins a vendor cross by DATE to a series on another clock
(the majors, equities, the own candle) pairs different days. Shifted, the residual gap (6–12 bp a day, 2–7% of
20-day signs) is the 2–3 hours between 00:00 UTC and 17:00 NY plus feed differences (§5).

**MXNZAR's vendor daily is not a usable history** (CL-308, already logged): 0.0009 to four decimals before
2025-05-02 (one significant figure), then about 0.9, with a one-day 0.00089646 print on 2026-10-15 in the
2026-10-19 fetch, a different date from the 2026-10-12 step CL-308 recorded (the vendor restates; F29). The own
candle reads 0.87053 on 2016-03-01 and is free of both. On this pair the own candle is the only clean series.

**What switching costs.** The own store holds 83–85% COMPLETE days per pair; before 2021 every Friday is a hole
(the vendor's 1-minute feed stops 4–5 hours before 17:00 NY, §5), so a 1d strategy on it loses about one day in
six of history unless holes are handled by a rule that is itself a ruling. And a strategy judged on the vendor
daily and moved to the own candle is a strategy on a NEW series: its judgement does not carry over.

**The cost of (a) on the crosses, stated more exactly than in addendum 818.** Addendum 818 put (a)'s cost as
"a daily FX candle becoming usable 2 to 3 hours later". That holds for the majors (vendor close 17:00 NY, trusted
from 00:00 UTC). For the crosses the vendor row dated D already ended at 00:00 UTC on D, so (a) trusts it from
00:00 UTC on D+1: **a full day after it finished**. (a) still never trusts an unfinished bar; it is more
conservative on the crosses than the stated cost said. Not measured here: what a day's delay does to the two
live cross strategies' paper fills; that needs a replay of `step_paper` on both timings.

**NOT measured** (open for whoever builds on the choice): the replay of S-BG-7669 and S-BG-7685 on the own
candle; the effect of the one-day offset on `capital_framework`'s correlation leg against instruments on other
clocks.
