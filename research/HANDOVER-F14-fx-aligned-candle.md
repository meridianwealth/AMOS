# HANDOVER — F14's FX aligned daily-candle build (approved by Hussain, ledger addendum 797)

*Written 2026-10-19 by session prod-49 after F14's five rows closed (addendum 800). The build is NOT started:
it was stopped before the first line on a context judgement, so nothing of it is in the code. This file is the
seed, so nothing lives only in a scratchpad. It is a HANDOVER, not a three-legged research note, and is named so
that `tools/r24_conformance.py` (which reads `research/R-*.md`) does not count it as one.*

## 1. The gap (R3)

The vendor's FX DAILY candle does not end at one hour. Measured on 149 FX pairs (`research/R-F14-vendor-fetch-and-time.md`
§3, the cached 1h feed against the cached daily): the nearest 1h close to the daily close is **16:00 New York for 98,
17:00 NY for 23, 00:00 UTC for 21**, 18:00 NY for 7. Two pairs dated the same day can cover windows up to eight hours
apart, so every cross-pair reading — a cross's legs, a correlation, the cross-asset panel, breadth, the three FX
crosses the estate trades (CHFSGD, CHFZAR, MXNZAR) — mixes them invisibly. R-F14-1 (interim option (a): trust a vendor
FX bar only after 00:00 UTC next day) fixes WHEN a candle counts as finished, never WHAT it contains.

## 2. Hussain's terms, verbatim (addendum 797)

*"yes for both. for the fx brief, just bare in mind, this has to be kept modular and we've got to reseach and break
test while building. has to be done carefully and professionally"*

## 3. Measurements already taken (2026-10-19, read-only, EODHD — grade B, the vendor)

* FX **1-minute** bars carry full open/high/low/close, from at least **2010** (CHFSGD, CHFZAR, MXNZAR, EURUSD probed on
  one day each in 2010, 2012, 2016, 2026): ~1,440 bars a day, first stamp 00:00 UTC, fields `timestamp`, `gmtoffset`,
  `datetime`, `open`, `high`, `low`, `close`. MXNZAR 2010 was sparse (833 bars) — holes are real.
* One 1m request spans at most **120 days** (a 150-day request answers HTTP **422**); a 120-day call took **~3.7 s**
  and returned 126,450 bars. From 2010 that is **~43 calls and ~2.6 minutes per pair**; ~150 pairs is several hours
  and of order a billion minute bars — the build must AGGREGATE AS IT FETCHES and store only daily candles.
* The cached FX **1h/15m** are one-price (O=H=L=C) bars from October 2020 and a **different feed** from the 1m one:
  never splice them (memory note on EODHD depth; `research/R-F70-data-gap-acts.md`).
* An unknown ticker answers HTTP 404 `Ticker Not Found.`; since F14 `http_client` types it.
* **Every bar fetch must live in `adaptive_apex/data_vendors/market_data.py`** — `tests/test_single_history_channel.py`
  (CP-VENDOR-1) fails any `/api/intraday/` endpoint elsewhere.

## 4. Design — modular, each piece its own tests and plant/twin

1. **Cutoff** (`adaptive_apex/series/fx_day.py`, drafted below): trading day D = (17:00 NY on D-1, 17:00 NY on D],
   built in America/New_York via `zoneinfo`; weekdays only; a minute in the Friday-17:00-to-Sunday-17:00 gap belongs
   to no day; a DST-change day is 1,380 or 1,500 minutes, read from the bounds.
2. **Minute fetch** (`market_data.eodhd_minutes`, beside `eod_rows`): raw 1m rows for one window <= 120 days, no
   writes; the CALL BUDGET (per-run cap, per-pair incremental from the store's last day, the fetch memory of CL-66)
   is a separate small module.
3. **Builder** (`adaptive_apex/series/fx_candle.py`): minutes -> one candle per trading day (O first open, H max, L
   min, C last close, minute count, coverage, first/last stamp); a day under a pre-registered coverage is a HOLE,
   labelled and never published as complete; completeness against `observed_at` by the cutoff.
4. **Own store**: one file per pair under the data folder with a provenance sidecar (source 1m, convention
   FX-NY1700, coverage); **never the series the loop reads until a ruling says so**. Vendor daily stays, LABELLED,
   before the 1m history begins.
5. **Vendor comparison** (`adaptive_apex/series/fx_vendor_compare.py`) and **drift alert**: see §5.

## 5. Pre-registration (fix BEFORE measuring)

* From the SAME 1m data, build each pair's candle at three cutoffs — 16:00 NY, 17:00 NY, 00:00 UTC — and find which
  reproduces the vendor's own daily CLOSE. Statistic: per pair, the median |log(C_built / C_vendor)| over the shared
  period, by cutoff; a pair's vendor cutoff is the argmin. Tolerance (to be fixed in the note before the first run):
  a match is a median under a stated number of basis points, and a pair matching NONE of the three is a finding
  ("another clock"), never forced to the nearest. This answers R-F14-1's open question from the vendor's OWN minutes.
* Characterise the 17:00-NY candle's divergence from the vendor's daily on the shared period, per pair.
* Drift alert: the rolling median divergence over the last N days against its own history, threshold stated first.
* **Plants** (each must turn its invariant RED, a healthy twin on the same path): a fixed-offset cutoff with no DST
  (summer candles shifted an hour); a pair stamped on another clock; a planted multi-hour hole published as a whole
  day; a splice of 1h-feed values into the 1m candle.
* Careful and professional: commit nothing that changes a live read; report residual gaps honestly.

## 6. The drafted cutoff module (not committed as code; copy it to start)

```python
"""What IS an FX day? — the ONE cutoff the estate's own FX candles are built at.

F14, the FX aligned daily-candle build (approved by Hussain, ledger addendum
797: *"this has to be kept modular and we've got to reseach and break test
while building"*). This module owns the cutoff and nothing else; the builder
(`series/fx_candle.py`), the vendor comparison (`series/fx_vendor_compare.py`)
and the fetch (`data_vendors/market_data.py` `eodhd_minutes`) each read it.

THE GAP (R3)
============
The vendor's FX daily candles do not end at one hour: measured on 149 pairs
(research/R-F14-vendor-fetch-and-time.md §3), the nearest 1h close to the
daily close is 16:00 New York for 98, 17:00 NY for 23 and 00:00 UTC for 21.
Two pairs dated the same day can therefore cover windows up to eight hours
apart, and every cross-pair reading (a cross's legs, a correlation, the
cross-asset panel, breadth) mixes them invisibly. R-F14-1 fixed WHEN a vendor
candle may be trusted; nothing fixed WHAT it contains.

THE CONVENTION (R1)
===================
Trading day D runs from 17:00 America/New_York on the previous calendar day
to 17:00 America/New_York on D. **RULED**: the 17:00 New York close is the FX
session Hussain ruled in ledger addendum 768. **SOURCED**: FXCM (B, a
broker): *"5 PM EST in New York is considered the beginning and end of the
Forex trading day"*; CME's FX futures roll their trade date in the 17:00-18:00
NY break (cited and not quoted). Built in the America/New_York zone through
`zoneinfo`, so the boundary is 21:00 UTC in US summer time and 22:00 UTC in
winter by construction; a fixed UTC offset is wrong for half the year (the
DST plant of `scripts/mc_f14_fx_candle.py`).

Days D are Monday to Friday. Sunday 17:00 NY opens Monday's day; a minute
stamped between Friday 17:00 NY and Sunday 17:00 NY belongs to NO trading day
(the market is shut, and a stray quote there is not a day of its own).

DETERMINISM: no clock is read; every function takes its instant.
"""

from __future__ import annotations

import datetime as _dt
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = _dt.timezone.utc
CUTOFF_LOCAL = _dt.time(17, 0)
CONVENTION = "FX-NY1700"          #: the label every built candle carries
TRADING_WEEKDAYS = frozenset({0, 1, 2, 3, 4})


def day_end_utc(day: _dt.date) -> _dt.datetime:
    """The instant trading day `day` closes: 17:00 New York on `day`."""
    return _dt.datetime.combine(day, CUTOFF_LOCAL, tzinfo=NY).astimezone(UTC)


def day_start_utc(day: _dt.date) -> _dt.datetime:
    """The instant trading day `day` opens: 17:00 New York on the day before
    (a Monday opens on Sunday). Built in New York, so a DST change between
    the two calendar days moves only the side it falls on."""
    return _dt.datetime.combine(day - _dt.timedelta(days=1), CUTOFF_LOCAL,
                                tzinfo=NY).astimezone(UTC)


def bounds_utc(day: _dt.date) -> Tuple[_dt.datetime, _dt.datetime]:
    return day_start_utc(day), day_end_utc(day)


def trading_day_of(instant) -> Optional[_dt.date]:
    """The trading day a minute STARTING at `instant` belongs to, or None
    when it falls in the weekend gap. `instant` is an aware datetime or an
    epoch-seconds number (a vendor's bar-start stamp)."""
    if isinstance(instant, (int, float)):
        instant = _dt.datetime.fromtimestamp(float(instant), UTC)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    local = instant.astimezone(NY)
    day = local.date() + (_dt.timedelta(days=1)
                          if local.time() >= CUTOFF_LOCAL else _dt.timedelta(0))
    return day if day.weekday() in TRADING_WEEKDAYS else None


def expected_minutes(day: _dt.date) -> int:
    """Minutes in trading day `day`: 1,440, except across a DST change, when
    the New York day is 1,380 or 1,500 minutes long. Read from the bounds,
    never assumed."""
    a, b = bounds_utc(day)
    return int((b - a).total_seconds() // 60)


def is_complete(day: _dt.date, observed_at) -> bool:
    """Had trading day `day` closed when the data was observed?"""
    if isinstance(observed_at, str):
        observed_at = _dt.datetime.fromisoformat(observed_at)
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=UTC)
    return observed_at >= day_end_utc(day)
```
