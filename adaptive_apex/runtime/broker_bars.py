"""The EXECUTING BROKER's own bars: R-CL629-1 (ledger addendum 1129).

F153 / CL-629. Hussain, verbatim: *"live trading loop shouldnt actually be
trading on eodhd's bar. we should be training and testing on eodhd but when
live. our trades should be on bars same as our broker"*. So a LIVE decision
reads the bars of the venue that executes it: Kraken's own OHLC for a
Kraken-routed symbol, IBKR's own history for an IBKR-routed one, never
EODHD's. EODHD stays the research feed (clause (ii)); nothing here is read by
the judge, the paper twin's research record or the creation loop.

What this module does:

* `read_bars` — the CLOSED bars a broker shows now for one symbol and bar
  size, newest last. A bar is closed only once the venue shows a later one
  AND its close instant is at or before OUR read instant: the venue's last
  entry is always dropped (Kraken: "not-yet-committed"; amended 2026-11-11
  when the loop's own test showed a just-closed last entry read as final),
  and so is one our clock has not yet passed (Kraken returned a bar
  as finished about 1 s before its close by our clock on 2026-11-10; counting
  it later overstates the lag by at most the skew, the safe direction).
* A read that cannot be honest is REFUSED by name (`BrokerBarsUnavailable`),
  never an empty list: an unknown symbol, an unmapped bar size, a venue error,
  a malformed answer, or DELAYED data. IBKR serves US shares delayed on this
  account (no realtime entitlement, memory and R-CL286-1), and a delayed bar
  read as live would put the decision minutes late with nothing saying so.
* `sighting` — one read as a `publication_lag.Sighting`, so the scheduler's
  lag is measured from the SAME reader it later decides on.

Pure but for the injected `fetch(url, params) -> json`: no wall clock is read
(the caller passes `now`), nothing is written. Read-only endpoints only: no
order, no account, no key.
"""

from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Tuple

from adaptive_apex.runtime import publication_lag as pl

UTC = _dt.timezone.utc
VERSION = "broker-bars-1"

KRAKEN = "kraken"
IBKR = "ibkr"

#: The source name each venue's bars are recorded and measured under.
SOURCE = {KRAKEN: "kraken_ohlc", IBKR: "ibkr_history"}

KRAKEN_OHLC_URL = "https://api.kraken.com/0/public/OHLC"
IBKR_HISTORY_PATH = "/v1/api/iserver/marketdata/history"

#: Bar size -> minutes. R1: the estate's intraday intervals
#: (`research/intraday_session.BAR_STEP`) that BOTH venues serve.
INTERVAL_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240}
#: IBKR's own bar strings for the same sizes (Client Portal Web API, the
#: `bar` parameter of /iserver/marketdata/history).
IBKR_BAR = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h"}
#: How far back an IBKR read asks. R1, derived from the rules' own need: every
#: registered family rule warms up over `run_specifications.WARMUP` = 252 bars
#: before its first position, so each period holds at least that many bars of
#: a 24/5 FX session (1m: 1,440 a day, capped by the venue at 1,000 points;
#: 5m: 576 in 2 days; 15m: about 480 in a week; 1h: about 500 in a month;
#: 4h: about 780 in six months). `loop_bars` refuses a series still short.
IBKR_PERIOD = {"1m": "1d", "5m": "2d", "15m": "1w", "1h": "1m", "4h": "6m"}

#: Kraken's own spelling of the estate's crypto bases (Kraken REST docs: the
#: legacy X-prefixed asset codes; XBT is Kraken's code for bitcoin).
KRAKEN_BASE = {"BTC": "XBT"}

#: IBKR contract ids, DECLARED and never guessed. R1: EURUSD's IDEALPRO conid
#: 12087792 read from the gateway's own history answer on 2026-11-11
#: (symbol "EUR", "European Monetary Union Euro"). A symbol not listed is
#: refused by name until its conid is read from the gateway and added here.
IBKR_CONID = {"EURUSD.FOREX": "12087792"}


class BrokerBarsUnavailable(RuntimeError):
    """A broker read that cannot be honest. `reason` says why."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Bar:
    start: _dt.datetime
    close_at: _dt.datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    def as_dict(self) -> dict:
        return {"start": self.start.isoformat(), "close_at": self.close_at.isoformat(),
                "o": self.open, "h": self.high, "l": self.low, "c": self.close,
                "v": self.volume}


@dataclass(frozen=True)
class BarRead:
    venue: str
    source: str
    symbol: str
    interval: str
    read_at: _dt.datetime
    bars: Tuple[Bar, ...]
    dropped_open: int = 0

    @property
    def newest(self) -> Optional[Bar]:
        return self.bars[-1] if self.bars else None


Fetch = Callable[[str, Mapping[str, str]], Any]


def _aware(t: _dt.datetime) -> _dt.datetime:
    if not isinstance(t, _dt.datetime) or t.tzinfo is None:
        raise BrokerBarsUnavailable(f"{t!r}: every instant is UTC-aware")
    return t.astimezone(UTC)


def venue_for(symbol: str) -> Optional[str]:
    """The venue whose bars a live decision on `symbol` reads (R-CL629-1 (i)):
    the venue that executes it, by the estate's one routing owner."""
    from adaptive_apex.research.fill_convention import venue_of_symbol
    return venue_of_symbol(symbol)


def kraken_pair(symbol: str) -> str:
    """BTC-USD.CC -> XBTUSD. Refused unless the symbol is a crypto pair."""
    if not symbol.endswith(".CC") or "-" not in symbol:
        raise BrokerBarsUnavailable(f"{symbol}: not a Kraken-routed crypto pair")
    base, quote = symbol[:-3].split("-", 1)
    return KRAKEN_BASE.get(base, base) + quote


def kraken_series_key(symbol: str) -> str:
    """The key Kraken gives the one OHLC series for `symbol` (F268 / CL-1344).

    Kraken's OHLC page (docs.kraken.com, get-ohlc-data, read whole 2026-12-23):
    *"Pair keys use the internal format (`XXBTZUSD`)"*. No rule rebuilds that
    legacy X/Z form from the symbol, so it is DECLARED, in the one place the
    estate already declares it: `kraken_depth_adapter.PAIR_CODES`. A pair listed
    there answers under its code. Any other pair answers under the name it was
    asked by. Measured the same day on the public endpoint: XBTUSD, ETHUSD and
    XRPUSD answered under XXBTZUSD, XETHZUSD and XXRPZUSD, and SOLUSD under
    SOLUSD. A legacy pair not yet declared there is refused, by name, until it is.
    """
    from adaptive_apex.data_vendors.kraken_depth_adapter import PAIR_CODES
    pair = kraken_pair(symbol)
    return PAIR_CODES.get(symbol[:-3], pair)


def _closed(rows: Sequence[Bar], now: _dt.datetime) -> Tuple[Tuple[Bar, ...], int]:
    """The bars the venue has FINISHED: never its last entry, which Kraken
    documents as "the current, not-yet-committed timeframe" and IBKR returns
    as the bar still forming, even when that entry's close has passed by our
    clock (a bar just closed may still take late prints); and never a bar our
    clock has not passed. A bar is closed once the venue shows a LATER one."""
    keep = tuple(b for b in rows[:-1] if b.close_at <= now)
    return keep, len(rows) - len(keep)


def _num(x: Any, what: str) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise BrokerBarsUnavailable(f"malformed {what}: {x!r}")
    # F268 / CL-1344: `float()` accepts 'NaN' and 'inf'; neither is a reading.
    if not math.isfinite(v):
        raise BrokerBarsUnavailable(f"{what} {x!r} is not finite")
    return v


def _vouched(bars: list, label: str) -> list:
    """The bars sorted by start, or a named refusal of the WHOLE read (F268 /
    CL-1344). The rule runs on every close a read returns, so one bar it cannot
    stand on is a read it cannot stand on. A refusal is recorded by the bar loop
    as a MISSING tick and decides nothing (`scripts/loop_bars.run_firing`).

    * Each price is positive and low <= open, close <= high. A no-trade interval
      (Kraken: O = H = L = C = the previous close, volume 0) passes.
    * No two bars share a start: which one is the venue's bar cannot be told.
    Volume is only required finite (`_num`); it is no input to a rule, and a
    sign convention for "no volume" is not read here.
    """
    for b in bars:
        if not (0 < b.low <= min(b.open, b.close) and max(b.open, b.close) <= b.high):
            raise BrokerBarsUnavailable(
                f"{label}: bar {b.start.isoformat()} is inconsistent "
                f"(o {b.open!r} h {b.high!r} l {b.low!r} c {b.close!r})")
    bars = sorted(bars, key=lambda b: b.start)
    for a, b in zip(bars, bars[1:]):
        if a.start == b.start:
            raise BrokerBarsUnavailable(f"{label}: two bars have the same start "
                                        f"{a.start.isoformat()}")
    return bars


def kraken_bars(symbol: str, interval: str, now: _dt.datetime, fetch: Fetch) -> BarRead:
    now = _aware(now)
    mins = INTERVAL_MIN.get(interval)
    if mins is None:
        raise BrokerBarsUnavailable(f"{interval!r}: not a broker bar size")
    pair = kraken_pair(symbol)
    try:
        body = fetch(KRAKEN_OHLC_URL, {"pair": pair, "interval": str(mins)})
    except BrokerBarsUnavailable:
        raise
    except Exception as e:  # recorded by the caller, never read as no bars
        raise BrokerBarsUnavailable(f"kraken OHLC {pair}: {type(e).__name__}: {str(e)[:120]}")
    if not isinstance(body, Mapping):
        raise BrokerBarsUnavailable("kraken OHLC: answer is not an object")
    if body.get("error"):
        raise BrokerBarsUnavailable(f"kraken OHLC {pair}: venue error {body['error']!r}")
    result = body.get("result")
    if not isinstance(result, Mapping):
        raise BrokerBarsUnavailable("kraken OHLC: no result")
    keys = [k for k in result if k != "last"]
    series = [result[k] for k in keys]
    if len(series) != 1 or not isinstance(series[0], list):
        raise BrokerBarsUnavailable(f"kraken OHLC {pair}: expected one series, got {len(series)}")
    # F268 / CL-1344: the one series must be the pair asked for, never whichever came back
    want = kraken_series_key(symbol)
    if keys[0] != want:
        raise BrokerBarsUnavailable(f"kraken OHLC {pair}: the series is keyed {keys[0]!r}, "
                                    f"not the pair asked for ({want!r})")
    step = _dt.timedelta(minutes=mins)
    bars = []
    for row in series[0]:
        # [time (bar START, s), open, high, low, close, vwap, volume, count]
        if not isinstance(row, list) or len(row) < 7:
            raise BrokerBarsUnavailable(f"kraken OHLC {pair}: malformed row {row!r}"[:160])
        start = _dt.datetime.fromtimestamp(int(_num(row[0], "time")), UTC)
        bars.append(Bar(start, start + step, _num(row[1], "open"), _num(row[2], "high"),
                        _num(row[3], "low"), _num(row[4], "close"), _num(row[6], "volume")))
    bars = _vouched(bars, f"kraken OHLC {pair}")
    keep, dropped = _closed(bars, now)
    return BarRead(KRAKEN, SOURCE[KRAKEN], symbol, interval, now, keep, dropped)


def ibkr_bars(symbol: str, interval: str, now: _dt.datetime, fetch: Fetch,
              base: str = "https://localhost:5000") -> BarRead:
    now = _aware(now)
    mins = INTERVAL_MIN.get(interval)
    if mins is None:
        raise BrokerBarsUnavailable(f"{interval!r}: not a broker bar size")
    conid = IBKR_CONID.get(symbol)
    if conid is None:
        raise BrokerBarsUnavailable(f"{symbol}: no IBKR conid declared (IBKR_CONID)")
    params = {"conid": conid, "bar": IBKR_BAR[interval], "period": IBKR_PERIOD[interval],
              "outsideRth": "true"}
    try:
        body = fetch(base.rstrip("/") + IBKR_HISTORY_PATH, params)
    except BrokerBarsUnavailable:
        raise
    except Exception as e:
        raise BrokerBarsUnavailable(f"ibkr history {symbol}: {type(e).__name__}: {str(e)[:120]}")
    if not isinstance(body, Mapping):
        raise BrokerBarsUnavailable("ibkr history: answer is not an object")
    if body.get("error"):
        raise BrokerBarsUnavailable(f"ibkr history {symbol}: venue error {str(body['error'])[:120]!r}")
    delay = body.get("mktDataDelay")
    if delay is None or _num(delay, "mktDataDelay") != 0:
        # R-CL629-1 (iii): IBKR's US bars wait on the realtime entitlement; a
        # delayed bar read as live would decide minutes late, unannounced.
        raise BrokerBarsUnavailable(f"ibkr history {symbol}: DELAYED data (mktDataDelay {delay!r})")
    data = body.get("data")
    if not isinstance(data, list):
        raise BrokerBarsUnavailable(f"ibkr history {symbol}: no data")
    if _num(body.get("barLength"), "barLength") != mins * 60:
        raise BrokerBarsUnavailable(
            f"ibkr history {symbol}: barLength {body.get('barLength')!r} is not {mins * 60} s")
    step = _dt.timedelta(minutes=mins)
    bars = []
    for row in data:
        if not isinstance(row, Mapping) or "t" not in row or "c" not in row:
            raise BrokerBarsUnavailable(f"ibkr history {symbol}: malformed row {row!r}"[:160])
        start = _dt.datetime.fromtimestamp(_num(row["t"], "t") / 1000.0, UTC)   # bar START, ms
        bars.append(Bar(start, start + step, _num(row.get("o"), "o"), _num(row.get("h"), "h"),
                        _num(row.get("l"), "l"), _num(row["c"], "c"), _num(row.get("v", 0), "v")))
    bars = _vouched(bars, f"ibkr history {symbol}")
    keep, dropped = _closed(bars, now)
    return BarRead(IBKR, SOURCE[IBKR], symbol, interval, now, keep, dropped)


READERS: Dict[str, Callable[..., BarRead]] = {KRAKEN: kraken_bars, IBKR: ibkr_bars}


def read_bars(symbol: str, interval: str, now: _dt.datetime, fetch: Fetch,
              venue: Optional[str] = None, **kw) -> BarRead:
    """The executing broker's closed bars for `symbol`, or a named refusal."""
    v = venue or venue_for(symbol)
    reader = READERS.get(v or "")
    if reader is None:
        raise BrokerBarsUnavailable(f"{symbol}: no broker bar reader for venue {v!r}")
    return reader(symbol, interval, now, fetch, **kw)


def sighting(read: BarRead, keep: int = 30) -> pl.Sighting:
    """One read as a publication-lag sighting of its source (the newest
    `keep` closes; a bar present at the first poll is not an observation —
    `publication_lag` decides that, not this)."""
    return pl.Sighting(read.source, read.symbol, read.interval, read.read_at,
                       tuple(b.close_at for b in read.bars[-keep:]))
