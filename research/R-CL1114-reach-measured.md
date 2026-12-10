# CL-1114 — the no-witness split path, its reach MEASURED on the live cache (A3, 2026-12-10)

Research only, no build. Written by session A3 at F70 (R4 route, steps 2-5)
before amos-assistant released F70 to the pool on 2026-12-10 to hand A3
F314. Whoever takes F70 / CL-1114 next: read this before researching again.
Scripts and their outputs are beside it in `research/cl1114/` (read-only on
the live cache, argv = live repo root).

**Four-step: step 1 of 4**

This note is the MEASURED INPUT to step 1 of CL-1114's four steps; the
options, the graded sources (step 2), the recommendation (step 3) and the
pre-registered gate (step 4) are owed by whoever builds it.

## 1. The row's named locus is closed on the default path by another mechanism (R4 (a))

CL-1114 says a non-US DAILY series has no witness, so the noise rule decides
alone. Since ledger addendum 1558 (`market_data.NON_US_ADJUSTED_DEFAULT =
True`, R-CL984-1 (c1)), `default_field` is `adjusted_close` for a non-US
equity, and `market_data.split_adjustment` returns None for a daily series
read on the adjusted close: the noise rule is never reached on the default
daily path. Measured (`measure_reach.py`): 96 non-US equities hold split
records; 93 daily files hold `adjusted_close`, 3 hold `close` (HSBA.LSE,
ISDE.LSE, SGLN.LSE; a named-field or declared reader re-fetches them).

## 2. The mechanism is LIVE on non-US (and .US) INTRADAY series

`split_adjust.read_record` hands every record with |log factor| <
`WITNESS_MIN_LOG` (0.1, ratio about 1.105) to the noise rule even where a
witness exists, and the noise rule cannot apply below `NOISE_MIN_LOG` (log
1.5). Measured (`measure_served.py`: the served series' last bar per day
against the vendor's adjusted close, median 5 days each side, 2 skipped):
the raw jump IS served on

| symbol | records (ratio) | served shift vs -log ratio |
|---|---|---|
| AI.PA 1h and 15m | 2022-06-06, 2024-06-10, 2026-06-08 (1.1) | -0.0953 vs -0.0953 |
| 068270.KO 1h and 15m | 6 records 2020-2026 (1.02-1.05) | equal to within 0.004 |
| CNQ.TO 1h and 15m | 2022-08-22 (1.021) | -0.0209 vs -0.0208 |
| 2359.HK 1h only | 2021-05-28 (1.2), NOT_THE_RATIO by the witness (placement refused); 15m APPLIED | -0.1813 vs -0.1823 |
| ULVR.LSE | 2025-12-09 (0.889, consolidation with a demerger) | 0.068 vs 0.118 (not a pure split) |

`.US` (`measure_located_us.out.json`): AIQUY, BDX, HON (2), IBM, MRK, RBGLY:
same verdict (UNDISCRIMINATED by noise) on sub-0.1 records.

## 3. A located witness separates them on these series (feasibility, not a design)

`measure_located.py`: q_d = log(last bar of day d / adjusted close d). The
one-day step at the record's first witnessed session equals log factor to
within 0.004 on every in-span sub-0.1 record except 068270.KO 2020-12-29
(step -0.036 vs -0.020; sd 0.008) and RBGLY.US (D a month after the record
date); the q-step robust sd before D is 0 to 0.008; the largest other step
within 5 sessions is at most 0.016. Caveats for the four steps: the adjusted
close is DIVIDEND-adjusted too, so an ex-dividend on the same day moves the
step by its yield (sign as a forward split on an already-adjusted series);
placement on the bar fails `WITNESS_PLACE_K` x the bar's sd for small
splits, so placement would be by date (the ex-date session's opening bar).
Changing either is a new number in a decision path: four steps first.

## 4. Two latent gaps beside it (zero live reach measured)

- `split_adjustment` keys the "never touch" guard on `default_field(symbol)`,
  not on the field actually read: a caller naming `close` for a non-US
  equity gets the raw close with NO split reading at all. No production
  caller names `close` today (grep of adaptive_apex/, scripts/, config/).
- `split_records.adjusted_daily_witness` reads `{safe}_daily.csv` without
  checking its sidecar field; a file holding `close` would be read as the
  adjusted witness. Of the 3 such files, none has an intraday series.
