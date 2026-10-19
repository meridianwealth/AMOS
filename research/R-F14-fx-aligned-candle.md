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
