r"""THE RANGE INPUT: a rule's read of a finished bar's open, high and low (F04 / CL-570, CL-571).

Ruled by Hussain, ledger addenda 1083 (R-CL570-1, crypto) and 1085 (R-CL571-1, listed equities). The
research is `research/R-CL570-CL571-range-input.md`; read its section 7 before changing a guard.

THE GAP, NAMED BEFORE THE BUILD (R3)
======================================
Every rule in `scripts/run_specifications.py` receives (date, close) rows, so no rule could read a
finished bar's open, high or low on any market. Today, with no range rule admitted, nothing reads
this input: the act opens it, and each range family owes its own dated admission (addendum 533 R2 and
R3, CL-254's bar). `family_scope.RANGE_FAMILIES` is empty until one is ruled.

HOW A RULE READS IT
=====================
    `bar_range(s, i, p)` is (open, high, low) of bar `i` of series `s`, on `s`'s own price scale, or None.

`p` carries `symbol` and `interval`, injected by `family_scope`, as for the intraday family. None
means NO SIGNAL at this bar and is never a value carried from an earlier bar: `_aux_at`, the lookup
behind `load_aux`, returns the most recent point at or before a date, which here would hand a rule
yesterday's range as today's. That, and that the store has no interval and no scale, is why this is
not an aux column. `explain` says why a read is None; `coverage` counts the reasons over a series.

WHAT IT REFUSES, EACH WITH ITS OWN REASON
===========================================
  * FX, intraday equity bars, and any market the rulings do not name (R-CL570-1 (iv), R-CL571-1 (5)).
  * VOLUME: there is no accessor. Its research-only label stands.
  * An over-the-counter US name (clause 4), or one whose venue we hold no record of, fail-closed
    (`scripts/fetch_us_listing_venues.py` writes the record).
  * A bar with no recorded range (clause 3), or one that contradicts itself, on any market.
  * A bar of an equity name where no-range bars are routine at that bar (clause 3; `ROUTINE_*`,
    R-CL571-2, provisional). The share is read up to and including that bar, so the skip is causal.
  * A bar not yet finished. R-TB-4's trusted count is honoured on the RANGE file itself, because a
    series can hold a settled close while the range file's row for that day is still partial.

THE PRICE SCALE (clause 2, load-bearing)
==========================================
An equity series is the ADJUSTED close and the file's open, high and low are RAW. Reading one against
the other moves a range rule's entries by 77% to 330% (addendum 1085). Each bar is carried by that
day's ratio of the series' close to the file's raw close, the judge's own carry for the open
(`loop_background._session_plan`), and the vendor's own stated way to adjust a bar. The ratio is taken
at read time from the series in hand, so the bar's SHAPE (high over close) is fixed by that bar alone,
and a later dividend that restates the whole adjusted history moves its level and not its shape.

CRYPTO (R-CL570-1 clause ii)
==============================
Only the Binance companion files, never the vendor's daily bars. A native 15m or 1h series IS that
file's close, so a close that differs (`close-disagrees`) means the two were not one fetch, and the
bar is refused. A 4h or 8h bar is its clock slot's hours (`clock_bars`), whole slots only. A daily bar
is the whole UTC day built from the hours, the form the ruling's break test measured; a daily series
is the VENDOR's close, so two guards apply (R-CL570-2, provisional), neither with a tolerance to
choose: the close must lie inside that day's range, and be nearer that day's close than the day
before's. MEASURED 2026-11-06: on 20 of the coins holding both files the vendor's daily close sits more
than 5% from Binance's at the median over the last 250 bars, 7 of them still current. That is the
sentinel's own ticker-collision class (JUP, ARB, CYBER, LAYER; `prospecting/sentinel.py` owns it), and
those cells park there. This guard is the bar-level form of the same fact, for this input. Without the first guard a ratio carry would paint one asset's range onto
another; without the second, a day-late vendor stamp would read a day ahead. No clock read anywhere.
"""
from __future__ import annotations

import collections
import datetime as _dt
import json
import pathlib
from typing import Dict, List, Mapping, NamedTuple, Optional, Tuple

#: R-CL571-1 clause 4. A closed list: a venue is read as an exchange only by being named here. DERIVED
#: from the vendor's own venue codes on 2026-11-06; TXSE waits for a name on it to matter.
EXCHANGE_VENUES = frozenset({"NYSE", "NASDAQ", "NYSE ARCA", "NYSE MKT", "AMEX", "BATS"})
#: R-CL571-3, PROVISIONAL: the ruling's check ran on common stocks and on SPY, an ETF. A warrant, a
#: unit or a mutual fund was never measured.
LISTED_TYPES = frozenset({"Common Stock", "ETF"})
#: R-CL571-2, PROVISIONAL. "Routine" in the ruling carries no number. CHOSEN A PRIORI: 252 bars, one
#: trading year. DERIVED from data for the share: over the listed names' 252-bar windows, the peaks run
#: 4.0% (NVS), then 19.0% (SHEL), so 5% sits in that empty stretch (artifacts/cl570_range_input). It
#: acts on nothing until a range family is admitted, which is itself Hussain's act.
ROUTINE_WINDOW = 252
ROUTINE_SHARE = 0.05

CRYPTO, EQUITY = "crypto", "equity"
#: The reasons a read is None. `READ` is a read that succeeded.
READ = "read"
NOT_IN_SCOPE = "not-in-scope"
NO_ARGS = "no-symbol-or-interval"
NO_FILE = "no-range-file"
NO_BAR = "no-bar-in-range-file"
FORMING = "bar-not-finished"
NO_RANGE = "no-recorded-range"
CONTRADICTS = "bar-contradicts-itself"
ROUTINE = "no-range-is-routine-here"
PARTIAL = "slot-not-whole"
CLOSE_DISAGREES = "close-disagrees"
OUTSIDE_RANGE = "close-outside-the-range"
OTHER_DAY = "close-nearer-the-day-before"
NO_PRICE = "no-price"

_EPS = 1e-9
_ONE_FIFTEEN = {"15m": "15m", "1h": "1h"}
_FROM_HOURS = {"4h": 4, "8h": 8}


class BarRange(NamedTuple):
    """Deliberately no volume, and no close: the rule already holds the close."""
    open: float
    high: float
    low: float


class Scope(NamedTuple):
    open: bool
    market: Optional[str]
    reason: str


class _Bar(NamedTuple):
    o: float
    h: float
    l: float
    c: float
    prior_close: Optional[float] = None
    routine: bool = False
    whole: bool = True


class _Table(NamedTuple):
    bars: Mapping[str, _Bar]
    forming: frozenset


# ---------------------------------------------------------------------------------------- the scope
def _cache() -> pathlib.Path:
    from adaptive_apex.data_vendors import market_data as _md
    return pathlib.Path(_md.CACHE)


def _read_text(path) -> Optional[str]:
    from adaptive_apex.runtime.durable_replace import read_shared_text
    try:
        return read_shared_text(path)
    except OSError:
        return None


_LISTING: Dict[str, Tuple[object, dict]] = {}


def _stat(path) -> Optional[Tuple[int, int]]:
    try:
        st = pathlib.Path(path).stat()
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def _venues() -> dict:
    path = _cache() / "catalogue_us_listing.json"
    key, memo = str(path), _LISTING.get(str(path))
    stamp = _stat(path)
    if memo is not None and memo[0] == stamp:
        return memo[1]
    text = _read_text(path) if stamp else None
    try:
        venues = json.loads(text).get("venues", {}) if text else {}
    except ValueError:
        venues = {}
    _LISTING[key] = (stamp, venues)
    return venues


def _listed(symbol: str) -> Tuple[bool, str]:
    """Clause 4, fail-closed: an unknown venue is never read as an exchange."""
    code = symbol.rsplit(".", 1)[0]
    row = _venues().get(code)
    if not row:
        return False, f"{symbol}: no listing record, so not read as exchange-listed"
    venue, kind = row.get("exchange"), row.get("type")
    if venue not in EXCHANGE_VENUES:
        return False, f"{symbol}: listed on {venue}, not an exchange the ruling opens"
    if kind not in LISTED_TYPES:
        return False, f"{symbol}: a {kind}, not a type the range was measured on"
    return True, f"{symbol}: {kind} on {venue}"


def _exchange_suffixes() -> Tuple[str, ...]:
    """The non-US exchange routes the estate already owns, read and never copied."""
    from adaptive_apex.prospecting.catalogue_discovery import EXCHANGE_ROUTES
    return tuple(suffix.upper() for suffix, _region in EXCHANGE_ROUTES.values())


def _market_of(symbol: str) -> Optional[str]:
    s = symbol.upper()
    if s.endswith(".CC"):
        return CRYPTO
    if s.endswith(".US") or s.endswith(_exchange_suffixes()):
        return EQUITY
    return None


def scope(symbol: str, interval: str) -> Scope:
    """Whether a rule on this (symbol, interval) may read the range at all."""
    market = _market_of(symbol or "")
    if market is None:
        return Scope(False, None, f"{symbol}: FX and other markets stay refused (addenda 1083, 1085)")
    if market == CRYPTO:
        return Scope(True, CRYPTO, f"{symbol}: crypto at {interval}, from the Binance files")
    if interval != "1d":
        return Scope(False, EQUITY, f"{symbol}: intraday equity bars stay refused (R-CL571-1 clause 5)")
    if symbol.upper().endswith(".US"):
        ok, why = _listed(symbol)
        return Scope(ok, EQUITY, why)
    return Scope(True, EQUITY, f"{symbol}: a listed daily bar by its exchange route")


# ---------------------------------------------------------------------------------- the seams, small
def _carry(close: float, raw_close: float) -> float:
    """Clause 2: the day's ratio of the series' close to the file's raw close."""
    return close / raw_close


def _no_range(o: float, h: float, l: float, c: float) -> bool:
    """Clause 3: a bar that records no range, or a price that is no price."""
    return h <= l or o <= 0 or l <= 0 or c <= 0


def _contradicts(o: float, h: float, l: float, c: float) -> bool:
    return h < max(o, c) - _EPS or l > min(o, c) + _EPS


def _trusted_count(rows: int, range_side: Optional[dict], close_side: Optional[dict]) -> int:
    """How many of the range file's rows are finished: R-TB-4's own count. An equity file carries it;
    a companion's is its close file's, when the two sidecars describe one fetch. Otherwise the newest
    row is not read: it may have been forming when written, and nothing says otherwise."""
    for side, same in ((range_side, True),
                       (close_side, bool(close_side and range_side
                                         and close_side.get("bars") == range_side.get("bars")
                                         and close_side.get("last") == range_side.get("last")))):
        if side and same and isinstance(side.get("trusted_bars"), int):
            if side.get("bars") == rows and 0 <= side["trusted_bars"] <= rows:
                return side["trusted_bars"]
    return max(rows - 1, 0)


def _routine(no_range_in_window: int, window: int) -> bool:
    return window > 0 and no_range_in_window / window > ROUTINE_SHARE


def _daily_guard(close: float, bar: _Bar) -> Optional[str]:
    """R-CL570-2: is the vendor's close at this stamp this UTC day's bar at all?"""
    if not bar.l <= close <= bar.h:
        return OUTSIDE_RANGE
    if bar.prior_close is None or abs(close - bar.c) > abs(close - bar.prior_close):
        return OTHER_DAY
    return None


def _crypto_range_path(symbol: str, file_interval: str) -> pathlib.Path:
    """R-CL570-1 clause ii: the Binance companion, and no other file."""
    from adaptive_apex.data_vendors.market_data import companion_path
    return companion_path(symbol, file_interval)


def _row_at(table: _Table, stamp: str) -> Optional[_Bar]:
    return table.bars.get(stamp)


def _same_close(close: float, bar: _Bar) -> bool:
    """A native crypto series IS the companion's close, exactly; measured 0 of 322,804 differ on BTC."""
    return close == bar.c


# ------------------------------------------------------------------------------------- the tables
def _side(path: pathlib.Path) -> Optional[dict]:
    text = _read_text(path.with_name(path.name[:-4] + ".provenance.json"))
    if not text:
        return None
    try:
        got = json.loads(text)
    except ValueError:
        return None
    return got if isinstance(got, dict) else None


def _rows(path: pathlib.Path) -> Optional[List[Tuple[str, float, float, float, float]]]:
    """Through the data door, under the pair lock. A mixed pair reads as no file: a rule never fetches."""
    from adaptive_apex.data_vendors import market_data as _md

    def parse(rows):
        return [(r["date"], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
                for r in rows]
    try:
        return _md._read_cached(path, parse)
    except (OSError, ValueError, KeyError, _md.CachePairMismatch):
        return None


def _equity_table(symbol: str) -> Optional[_Table]:
    safe = symbol.replace("/", "-").replace(".", "_")
    path = _cache() / f"{safe}_ohlcv.csv"
    rows = _rows(path) if path.exists() else None
    if rows is None:
        return None
    trusted = _trusted_count(len(rows), _side(path), None)
    bars: Dict[str, _Bar] = {}
    window: collections.deque = collections.deque()
    held = 0
    for d, o, h, l, c in rows[:trusted]:
        flag = 1 if _no_range(o, h, l, c) else 0
        window.append(flag)
        held += flag
        if len(window) > ROUTINE_WINDOW:
            held -= window.popleft()
        bars[d] = _Bar(o, h, l, c, routine=_routine(held, len(window)))
    return _Table(bars, frozenset(r[0] for r in rows[trusted:]))


def _companion(symbol: str, file_interval: str):
    path = _crypto_range_path(symbol, file_interval)
    rows = _rows(path) if path.exists() else None
    if rows is None:
        return None, 0
    safe = symbol.replace("/", "-").replace(".", "_")
    close_file = _cache() / f"{safe}_{file_interval}.csv"
    return rows, _trusted_count(len(rows), _side(path), _side(close_file))


def _grouped(rows, trusted: int, key_of, size: int, stamp_of) -> _Table:
    """Group finer rows into bars. `key_of` is the bar a finer stamp belongs to; `stamp_of` the bar's
    stamp from its last row. A group touching an unfinished row is not a bar yet."""
    groups: "collections.OrderedDict" = collections.OrderedDict()
    for idx, row in enumerate(rows):
        key = key_of(row[0])
        if key is not None:
            groups.setdefault(key, []).append((idx, row))
    bars: Dict[str, _Bar] = {}
    forming = set()
    prior = None
    for members in groups.values():
        first, last = members[0][1], members[-1][1]
        stamp = stamp_of(last[0])
        if members[-1][0] >= trusted:
            forming.add(stamp)
        else:
            bars[stamp] = _Bar(first[1], max(m[1][2] for m in members), min(m[1][3] for m in members),
                               last[4], prior_close=prior, whole=len(members) == size)
        prior = last[4]
    return _Table(bars, frozenset(forming))


def _crypto_table(symbol: str, interval: str) -> Optional[_Table]:
    if interval in _ONE_FIFTEEN:
        rows, trusted = _companion(symbol, interval)
        if rows is None:
            return None
        return _Table({r[0]: _Bar(r[1], r[2], r[3], r[4]) for r in rows[:trusted]},
                      frozenset(r[0] for r in rows[trusted:]))
    rows, trusted = _companion(symbol, "1h")
    if rows is None:
        return None
    if interval == "1d":
        return _grouped(rows, trusted, lambda s: s[:10], 24, lambda s: s[:10])
    k = _FROM_HOURS.get(interval)
    if k is None:
        return None
    from adaptive_apex.research.intraday_session import SessionClock
    from adaptive_apex.series import clock_bars as _cb
    clock, span = SessionClock(symbol), _dt.timedelta(hours=k)

    def key_of(stamp):
        got = _cb._slot(_cb._stamp(stamp), clock, span)
        return got[0] if got else None
    return _grouped(rows, trusted, key_of, k, lambda s: s)


def _range_files(symbol: str, interval: str, market: str) -> List[pathlib.Path]:
    if market == EQUITY:
        safe = symbol.replace("/", "-").replace(".", "_")
        return [_cache() / f"{safe}_ohlcv.csv"]
    return [_crypto_range_path(symbol, interval if interval in _ONE_FIFTEEN else "1h")]


_TABLES: Dict[tuple, Tuple[tuple, Optional[_Table]]] = {}
_BOUND: Dict[tuple, Tuple[Scope, Optional[_Table]]] = {}


def reset() -> None:
    """Forget every read table (tests, and a gate between planted worlds)."""
    _TABLES.clear()
    _BOUND.clear()
    _LISTING.clear()


def _table(symbol: str, interval: str, market: str) -> Optional[_Table]:
    paths = _range_files(symbol, interval, market)
    stamp = tuple((str(p), _stat(p)) for p in paths)
    key = (symbol, interval)
    held = _TABLES.get(key)
    if held is not None and held[0] == stamp:
        return held[1]
    table = _equity_table(symbol) if market == EQUITY else _crypto_table(symbol, interval)
    _TABLES[key] = (stamp, table)
    return table


def _bound(s, symbol: str, interval: str) -> Tuple[Scope, Optional[_Table]]:
    """The scope and table for this series in hand: read once per series, not once per bar."""
    key = (symbol, interval, str(_cache()), len(s), s[-1][0], s[-1][1])
    if key not in _BOUND:
        if len(_BOUND) > 64:
            _BOUND.clear()
        verdict = scope(symbol, interval)
        _BOUND[key] = (verdict, _table(symbol, interval, verdict.market) if verdict.open else None)
    return _BOUND[key]


# --------------------------------------------------------------------------------------- the reads
def explain(s, i, p) -> Tuple[Optional[BarRange], str]:
    """(the read, or None, and why). Reads bar `i` only; the caller's series decides what bar `i` is."""
    symbol, interval = (p or {}).get("symbol"), (p or {}).get("interval")
    if not symbol or not interval:
        return None, NO_ARGS
    verdict, table = _bound(s, symbol, interval)
    if not verdict.open:
        return None, NOT_IN_SCOPE
    if table is None:
        return None, NO_FILE
    stamp, close = s[i][0], s[i][1]
    bar = _row_at(table, stamp)
    if bar is None:
        return None, (FORMING if stamp in table.forming else NO_BAR)
    if not bar.whole:
        return None, PARTIAL
    if _no_range(bar.o, bar.h, bar.l, bar.c):
        return None, NO_RANGE
    if _contradicts(bar.o, bar.h, bar.l, bar.c):
        return None, CONTRADICTS
    if close is None or close <= 0:
        return None, NO_PRICE
    if verdict.market == EQUITY:
        if bar.routine:
            return None, ROUTINE
        k = _carry(close, bar.c)
        return BarRange(bar.o * k, bar.h * k, bar.l * k), READ
    if interval == "1d":
        refused = _daily_guard(close, bar)
        if refused:
            return None, refused
    elif not _same_close(close, bar):
        return None, CLOSE_DISAGREES
    return BarRange(bar.o, bar.h, bar.l), READ


def bar_range(s, i, p) -> Optional[BarRange]:
    """What a rule calls. None means no signal at this bar, and the rule holds as it would without it."""
    return explain(s, i, p)[0]


def coverage(symbol: str, interval: str, series) -> Dict[str, int]:
    """Every bar of `series`, counted by the reason it read or did not. An admission reads this."""
    p = {"symbol": symbol, "interval": interval}
    out: Dict[str, int] = collections.Counter()
    for i in range(len(series)):
        out[explain(series, i, p)[1]] += 1
    return dict(out)


__all__ = ["BarRange", "Scope", "bar_range", "coverage", "explain", "reset", "scope"]
