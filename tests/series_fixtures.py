"""Test helper: write a CSV together with the provenance sidecar it needs.

Not a test module — no `test_` prefix, so pytest does not collect it.

R-TB-1 makes provenance mandatory: `CSVReplayAdapter` refuses a file without a
`.provenance.json` beside it. Every fixture CSV therefore needs one, and
writing it by hand in each test would put the interval in twenty places.

**The sidecar this writes is REAL, not a stub.** It goes through the same
loader and the same spacing cross-check as `data/backtests/s023/isus_daily.csv`
— which is the point: a fixture that bypassed the check would leave the check
untested on every path that matters.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

#: Fixture bars are 4 hours apart unless a test says otherwise.
#:
#: R1 — BASIS: **chosen a priori, constrained by what exists.** It is not an
#: arbitrary grid: `ReplayFeatureEnricher` defines feature families for `_d`
#: and `_4h` only, so a fixture at any other interval registers and verifies
#: cleanly and then has nothing to compute. 4h is the shorter of the two,
#: which keeps fixture timestamps small.
#:
#: That constraint is itself worth seeing rather than working around: the
#: series layer admits any interval, and the feature layer covers two.
FIXTURE_INTERVAL_SECONDS = 14400


def write_provenance(csv_path,
                     *,
                     bar_interval_seconds: int = FIXTURE_INTERVAL_SECONDS,
                     symbol: str = "BTC-USD",
                     venue: str = "kraken",
                     timestamp_unit: str = "seconds",
                     timestamp_convention: str = "close",
                     series_id: str = "FIXTURE",
                     trusted_bars: int | None = None,
                     source: str = "test fixture, generated in-test") -> Path:
    """Write the sidecar for `csv_path` and return its path.

    R-TB-4's `trusted_bars` is COUNTED from the file rather than defaulted:
    the generators here emit only CLOSED bars, so "every bar is complete" is a
    true declaration about synthetic data and not an assumption standing in
    for one. Pass `trusted_bars` explicitly to write a fixture with a
    deliberately incomplete tail.
    """
    p = Path(csv_path)
    if trusted_bars is None:
        text = p.read_text(encoding="utf-8-sig") if p.exists() else ""
        rows = [ln for ln in text.splitlines() if ln.strip()]
        # CSV carries a header row; JSONL does not.
        trusted_bars = max(0, len(rows) - (1 if p.suffix.lower() == ".csv" else 0))
    sidecar = p.with_name(p.name + ".provenance.json")
    sidecar.write_text(json.dumps({
        "schema_version": 2,
        "trusted_bars": trusted_bars,
        "series_id": series_id,
        "bar_interval_seconds": bar_interval_seconds,
        "timestamp_unit": timestamp_unit,
        "timestamp_convention": timestamp_convention,
        "interval_declared_by": "BUILDER_EMITTED",
        "symbol": symbol,
        "venue": venue,
        "source": source,
        "notes": "Fixture series. The interval is emitted by the same helper "
                 "that spaces the rows, so the declaration is independent of "
                 "the file in the sense that matters: a row-spacing bug "
                 "changes the data without changing the claim, and the "
                 "cross-check catches it.",
    }, indent=2) + "\n", encoding="utf-8")
    return sidecar


def write_bars_csv(csv_path,
                   rows,
                   *,
                   header: str = "ts,open,high,low,close,volume",
                   **provenance) -> Path:
    """Write a bar CSV AND its sidecar. Returns the CSV path."""
    p = Path(csv_path)
    p.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    write_provenance(p, **provenance)
    return p


def hourly_ts(index: int, start: int = 1_700_000_000) -> int:
    """A timestamp on the fixture grid, so spacing matches the declaration."""
    return start + index * FIXTURE_INTERVAL_SECONDS


# ═══════════════════════════ the two-series fixture (R-TB-3, 2026-08-14)

H4_SECONDS = 14_400
DAY_SECONDS = 86_400
BARS_PER_DAY = DAY_SECONDS // H4_SECONDS          # 6

#: The 4-hour series' own oscillation, in bars. Chosen a priori at 9 so its
#: period (36 hours) is NOT a whole number of days: a component that completed
#: an integer number of cycles per day would leave the daily aggregate looking
#: identical every day and would make the intraday channel decorative.
_H4_CYCLE_BARS = 9.0

#: The intraday component's period, in bars. Exactly one day, so it is the
#: shape WITHIN a day — the part a daily OHLCV bar cannot express, because a
#: bar records only first/max/min/last and not the path between them.
_INTRADAY_CYCLE_BARS = float(BARS_PER_DAY)


def build_h4_bars(n: int, start_ts: int = 1_780_185_600,
                  seed_offset: float = 0.0) -> list[dict]:
    """**SYNTHETIC**, deterministic, a pure function of the bar index.

    THE 4-HOUR SERIES IS PRIMARY AND THE DAILY IS ITS TRUE AGGREGATE. That is
    the honest relationship between two resolutions of one instrument, and it
    is the opposite of the R-BV-1 fabrication: there, one series was WRITTEN
    TWICE under two names and the values were equal by construction; here the
    values genuinely differ — a daily high is the max of six 4-hour highs, a
    daily volume is their sum, and `atr_20_d` over daily bars is a different
    quantity from `atr_20_4h` over 4-hour bars.

    The intraday component (`_INTRADAY_CYCLE_BARS`) is what the daily series
    CANNOT carry: a daily bar records first, max, min and last, and says
    nothing about the path between them. Two days with identical daily OHLCV
    can have different intraday sequences, and the 4-hour features — EMA-20
    over 4-hour bars, the 12-bar z-score, true range — read that path.

    Stamps are BAR OPENS, Binance's documented kline convention, because that
    is the convention the estate's real 4-hour file uses and the one where
    getting close-vs-stamp wrong is a silent four-hour lookahead.
    """
    bars = []
    for k in range(n):
        i = k + seed_offset
        trend = 30_000.0 + 4_000.0 * math.sin(i / (_H4_CYCLE_BARS * 15.0)) + i * 1.4
        swing = 900.0 * math.sin(i / _H4_CYCLE_BARS)
        intraday = 260.0 * math.sin(2.0 * math.pi * i / _INTRADAY_CYCLE_BARS)
        close = trend + swing + intraday
        bars.append({
            "ts": start_ts + k * H4_SECONDS,
            "open": round(close * 0.9985, 2),
            "high": round(close * 1.0045 + abs(intraday) * 0.15, 2),
            "low": round(close * 0.9955 - abs(intraday) * 0.15, 2),
            "close": round(close, 2),
            "volume": round(900.0 + 60.0 * (k % 7) + abs(intraday) * 0.4, 2),
        })
    return bars


def aggregate_to_daily(h4_bars: list[dict], start_ts: int = 1_780_185_600
                       ) -> list[dict]:
    """The TRUE daily OHLCV aggregate of complete 4-hour days.

    A correct aggregation, not a relabelling — which is the whole difference
    from the fabrication. An incomplete trailing day is DROPPED rather than
    aggregated from part of itself: a daily bar built from four of its six
    4-hour bars would be a bar that never existed, which is the no-carry-
    forward rider (R-TB-3) applied at construction time.

    The day boundary is a property of this GENERATOR and not a claim about the
    world: Apex has no session calendar (see `data_integrity._baseline_spacing`
    and the J1 waiver), and a fixture on a UTC-midnight grid is a stated
    construction, not an assumption anyone is entitled to reuse.
    """
    daily = []
    for d in range(len(h4_bars) // BARS_PER_DAY):
        chunk = h4_bars[d * BARS_PER_DAY:(d + 1) * BARS_PER_DAY]
        daily.append({
            "ts": start_ts + d * DAY_SECONDS,
            "open": chunk[0]["open"],
            "high": round(max(b["high"] for b in chunk), 2),
            "low": round(min(b["low"] for b in chunk), 2),
            "close": chunk[-1]["close"],
            "volume": round(sum(b["volume"] for b in chunk), 2),
        })
    return daily


_SYNTHETIC_NOTE = (
    "SYNTHETIC FIXTURE, not market evidence. Generated by "
    "tests/series_fixtures.py as a pure function of the bar index — no "
    "randomness, no wall clock — for the determinism harness. The 4-hour "
    "series is primary and the daily series is its true OHLCV aggregate over "
    "complete days, which is the real relationship between two resolutions of "
    "one instrument and NOT the R-BV-1 fabrication: there one series was "
    "written twice under two names with values equal by construction, here a "
    "daily high is the max of six 4-hour highs and the two feature families "
    "are different quantities. Stamps are bar OPENS (Binance kline convention)."
)


def write_two_series(directory, *, days: int = 60,
                     start_ts: int = 1_780_185_600,
                     seed_offset: float = 0.0,
                     h4_bars: list[dict] | None = None):
    """Write a 4-hour CSV and a daily CSV, each with its own sidecar.

    Returns `(daily_path, h4_path, h4_bars, daily_bars)`. Pass `h4_bars` to
    write a perturbed series: the daily file is RE-AGGREGATED from whatever is
    passed, so a change to one 4-hour close propagates into its day exactly as
    it would in the world, rather than leaving the two files inconsistent.
    """
    directory = Path(directory)
    if h4_bars is None:
        h4_bars = build_h4_bars(days * BARS_PER_DAY, start_ts=start_ts,
                                seed_offset=seed_offset)
    daily_bars = aggregate_to_daily(h4_bars, start_ts=start_ts)

    h4_path = directory / "synthetic_4h.csv"
    daily_path = directory / "synthetic_1d.csv"
    for path, bars, interval, series_id in (
        (h4_path, h4_bars, H4_SECONDS, "SYNTHETIC_BTC_4H"),
        (daily_path, daily_bars, DAY_SECONDS, "SYNTHETIC_BTC_1D"),
    ):
        lines = ["ts,open,high,low,close,volume"]
        for b in bars:
            lines.append(f"{b['ts']},{b['open']},{b['high']},{b['low']},"
                         f"{b['close']},{b['volume']}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        write_provenance(path, bar_interval_seconds=interval,
                         timestamp_convention="open", series_id=series_id,
                         source=_SYNTHETIC_NOTE)

    return daily_path, h4_path, h4_bars, daily_bars
