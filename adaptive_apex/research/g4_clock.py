"""g4 on ONE clock: the candidate folded onto each held-book member's own
trading days before their tails are paired (F02 / CL-409, 2026-10-27).

THE GAP. `judge.g4_correlation_to_book` pairs the candidate's own keys with
each member's. An INTRADAY candidate is keyed "YYYY-MM-DD HH:MM" and the held
book is daily, so no key is shared and every member read `calendar`: g4 had
no measurement for about half of all judged cells (2,665 of 5,521 rows in
`bg_failures.jsonl`, measured 2026-10-26). What an intraday strategy adds to
the book is its P&L over each of the book's days, so the measurement exists;
g4 never took it.

WHAT THIS DOES.
  * `member_clocks` puts each member's daily returns on the trading day each
    summarises, through CL-410's reader (`adaptive_apex.series.series_clock`,
    owned by F14): a confirmed OFFSET period is relabelled, a MIXED,
    UNRELATED or UNMEASURED date is HELD and counted, never paired. It also
    takes, per member date D, the window (close(P), close(D)] from the
    reader's RULED close (`anchor_close_utc`: 17:00 New York for FX, the
    session close for an equity venue, 00:00 UTC otherwise, DST included),
    P being D's previous day ON THE MEMBER'S CALENDAR.
  * `fold_onto_member` sums the candidate's LOG bar returns
    (`run_specifications.single_returns` is log) whose bar START lies in
    each window — Hayashi and Yoshida's (2005) overlap rule with one leg
    observed daily. A weekday member's Monday takes the weekend; a bar in no
    window (a holiday, a date CL-308 dropped or the reader held) is DROPPED,
    never moved to a neighbour, whose return is still one trading day's.
  * A member date whose previous calendar day is not a member date is HELD
    (a holiday and a dropped date cannot be told apart from the returns),
    and a member the reader gives no ruled close is held whole.
  * A 4h/8h candidate is not bars but every k-th hourly close; its block P&L
    is split EXACTLY into hourly P&L where the rule's positions and the
    hourly rows reproduce every block (`disaggregate_blocks`), and otherwise
    every member window a block's span cuts is held (`cut_dates`).
  * Once the reader exists a DAILY candidate and every member are put on
    their trading days too (`daily_join_on`), every held date counted;
    `DAILY_JOIN_POLICY` reverts that in one word (R-CL409-1, provisional).
  * Without the reader every member is UNMEASURED with cause `clock`. The
    import is lazy and named, so its absence is a state the record shows.

WHY THE MEMBER'S CLOCK. Pairing on the wrong day reads near-zero correlation,
the PERMISSIVE direction for a diversification gate; pairing over the wrong
hours (UTC midnight against a 21:00 FX close) blurs the tail. The research
note is `research/R-CL409-g4-intraday.md`; the gate is
`scripts/mc_cl409_g4_intraday.py`.
"""
from __future__ import annotations

import bisect
import datetime as dt
import math
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

#: Where CL-410's reader lives (F14, session prod-8a). Read lazily, so this
#: module and g4 work, and say so, before it exists.
SERIES_CLOCK_MODULE = "adaptive_apex.series.series_clock"

#: The reader's names this module calls.
READER_NAMES = ("reading_for", "align", "anchor_close_utc")

#: CL-435 (F02, ruled "yes" by Hussain 2026-10-28, relayed by amos-assistant):
#: the IDENTITY reader (CL-415, F02's addendum 958). The clock reader asks
#: which day a daily file's return belongs to, and reads a correlation, which
#: calls a quarter pairable wherever another instrument co-moves with this
#: one; the identity reader asks whether the daily file IS this instrument,
#: by level (Schwenkler, Shah & Yang, grade A, research/R-CL415-sibling-
#: identity.md). A held-book member's quarter it reads CONTRADICTED is HELD,
#: named with that cause, never paired. Read lazily, like the clock reader.
IDENTITY_MODULE = "adaptive_apex.series.sibling_identity"

#: How a bar KEY relates to the bar's span, per creation-loop interval.
#: 15m and 1h are native bars keyed by their start. 4h and 8h are NOT bars:
#: `market_data` takes each clock slot's last hourly close (`series/clock_bars.py`,
#: `_RESAMPLE_FROM_1H`), so the key is the start of the block's LAST hour and
#: the return runs from the previous block's close to this one's. Pinned
#: against `market_data._RESAMPLE_FROM_1H` by the tests.
NATIVE_MINUTES = {"15m": 15, "1h": 60}
RESAMPLED_FROM_1H = {"4h": 4, "8h": 8}
INTERVALS = tuple(NATIVE_MINUTES) + tuple(RESAMPLED_FROM_1H)

#: How close a block's hourly parts must sum to its net return for the
#: split to be the SAME series (float noise; a priori). Summing log returns
#: telescopes exactly, so a larger gap is a different series, not noise.
DISAGGREGATION_TOLERANCE = 1e-9

#: A member's clock states, as g4 reads them.
#:   * `aligned` — every member date is on the trading day it summarises.
#:   * `relabelled` — some periods were OFFSET and were moved to their day.
#:   * `unmeasured` — no reading puts the member on a known clock: the reader
#:     is absent, raised, or held every date.
MEMBER_CLOCK_STATES = ("aligned", "relabelled", "unmeasured")



class G4ClockMisuse(ValueError):
    """A key this module cannot place, or mixed key kinds."""


def is_intraday_key(key) -> bool:
    """A key with a time part ("YYYY-MM-DD HH:MM[...]")."""
    return len(str(key)) > 10


def key_kind(returns: Mapping) -> str:
    """'daily', 'intraday' or 'empty'. Mixed keys are refused: a series with
    both is not one series and no day can be assigned to it honestly."""
    if not returns:
        return "empty"
    kinds = {n > 10 for n in set(map(len, map(str, returns)))}
    if len(kinds) > 1:
        raise G4ClockMisuse(
            "a return series mixes daily and intraday keys: no single clock "
            "can be assigned to it")
    return "intraday" if kinds.pop() else "daily"


def _start(key) -> dt.datetime:
    """A bar's start, naive UTC, from "YYYY-MM-DD HH:MM" (sliced, not
    strptime'd: a candidate carries thousands of bars)."""
    s = str(key)
    try:
        if s[4] != "-" or s[7] != "-" or s[10] != " " or s[13] != ":":
            raise ValueError(s)
        return dt.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                           int(s[11:13]), int(s[14:16]))
    except (ValueError, IndexError) as exc:
        raise G4ClockMisuse(f"intraday key {s!r} is not YYYY-MM-DD HH:MM") from exc


_EPOCH = dt.datetime(1970, 1, 1)


def _minute(t: dt.datetime) -> int:
    """Minutes since 1970-01-01 of a naive-UTC datetime."""
    return int((t - _EPOCH).total_seconds() // 60)


def _key_minutes(keys) -> List[int]:
    """Each "YYYY-MM-DD HH:MM" key as minutes since 1970, its date parsed
    once per day (a candidate carries thousands of bars)."""
    day_min: Dict[str, int] = {}
    out = []
    for k in keys:
        s = str(k)
        d = s[:10]
        m = day_min.get(d)
        if m is None:
            m = _minute(dt.datetime.combine(_start(s).date(), dt.time()))
            day_min[d] = m
        try:
            if s[13] != ":":
                raise ValueError(s)
            out.append(m + int(s[11:13]) * 60 + int(s[14:16]))
        except (ValueError, IndexError) as exc:
            raise G4ClockMisuse(f"intraday key {s!r} is not YYYY-MM-DD HH:MM") from exc
    return out


@dataclass(frozen=True)
class Bars:
    """An intraday candidate's bars, parsed once: starts (minutes since 1970,
    naive UTC) sorted, and the running sum of their log returns for O(log n)
    window sums."""

    starts: Tuple[int, ...]
    cumsum: Tuple[float, ...]            # cumsum[i] = sum of the first i bars

    @classmethod
    def of(cls, returns: Mapping) -> "Bars":
        if key_kind(returns) != "intraday":
            raise G4ClockMisuse("Bars takes intraday keys only")
        keys = list(returns)
        rows = sorted(zip(_key_minutes(keys), (float(returns[k]) for k in keys)))
        acc, c = [0.0], 0.0
        for _, r in rows:
            c += r
            acc.append(c)
        return cls(starts=tuple(t for t, _ in rows), cumsum=tuple(acc))

    def window_sum(self, lo: dt.datetime, hi: dt.datetime) -> Tuple[float, int]:
        """(sum, bars) of the bars starting in [lo, hi)."""
        i = bisect.bisect_left(self.starts, _minute(lo))
        j = bisect.bisect_left(self.starts, _minute(hi))
        return self.cumsum[j] - self.cumsum[i], j - i


@dataclass(frozen=True)
class Disaggregation:
    """A resampled candidate split into its hourly P&L, or why not."""

    #: {hourly key: log P&L}; None when the split was refused.
    returns: Optional[Dict[str, float]]
    blocks: int
    reason: str

    def as_record(self) -> dict:
        return {"split": self.returns is not None, "blocks": self.blocks,
                "hourly_bars": None if self.returns is None else len(self.returns),
                "reason": self.reason}


def disaggregate_blocks(blocks: Sequence[tuple], hourly: Sequence[tuple],
                        positions: Mapping[int, int], cost: float,
                        keep: Mapping[str, float]) -> Disaggregation:
    """A 4h/8h candidate's block P&L split EXACTLY into hourly P&L
    (pre-registration amendment 6).

    `blocks` are the resampled bars (`market_data`: every k-th hourly close)
    and `hourly` the 1h rows they were taken from; `positions` the rule's
    position per block index, as `run_specifications.single_returns` keeps
    them; `cost` the round trip it charges (half per turn); `keep` the
    block P&L to split, keyed by block key (the held window). Block i's net
    return is `held * log(c_i / c_(i-1))`, less half the cost on a turn, and
    the block's log return is the sum of its hours' (the resample takes
    closes), so `held * r_h` for each hour, the turn cost on the block's
    last hour, sums to the block EXACTLY: an identity, not an imputation.
    Every block's parts are checked against its own net, and ONE mismatch
    refuses the split whole: then the caller keeps the blocks and g4 holds
    every window a block's span cuts (amendment 5)."""
    at = {str(k): j for j, (k, _) in enumerate(hourly)}
    out: Dict[str, float] = {}
    n = bad = 0
    for i in range(1, len(blocks)):
        key = str(blocks[i][0])
        if key not in keep:
            continue
        n += 1
        j0, j1 = at.get(str(blocks[i - 1][0])), at.get(key)
        if j0 is None or j1 is None or j1 <= j0:
            bad += 1
            continue
        held = positions.get(i - 1, 0)
        parts = []
        for j in range(j0 + 1, j1 + 1):
            c0, c1 = float(hourly[j - 1][1]), float(hourly[j][1])
            parts.append([str(hourly[j][0]),
                          math.log(c1 / c0) if held and c0 > 0 and c1 > 0 else 0.0])
        if positions.get(i, 0) != held:
            parts[-1][1] -= cost / 2
        if abs(sum(r for _, r in parts) - float(keep[key])) > DISAGGREGATION_TOLERANCE:
            bad += 1
            continue
        out.update((k, r) for k, r in parts)
    if not n:
        return Disaggregation(None, 0, "no held block to split")
    if bad:
        return Disaggregation(None, n, (f"split refused: {bad} of {n} held block(s) "
                                        "do not equal the sum of their hours"))
    return Disaggregation(out, n, (f"{n} block(s) split into {len(out)} hourly "
                                   "P&L entries, each block's parts equal to its net"))


def member_calendar(member_dates) -> str:
    """'seven_day' if the member has any Saturday or Sunday date, else
    'weekday'. Read from the member's own dates, never from its class."""
    for d in member_dates:
        if dt.date.fromisoformat(str(d)[:10]).weekday() >= 5:
            return "seven_day"
    return "weekday"


def previous_day(day: dt.date, calendar: str) -> dt.date:
    """D's previous day on the member's calendar."""
    p = day - dt.timedelta(days=1)
    if calendar == "weekday":
        while p.weekday() >= 5:
            p -= dt.timedelta(days=1)
    return p


def vouched_windows(member_dates, close_of) -> Tuple[Dict[str, tuple], int]:
    """({date: (close(P), close(D))}, dates held): the window of every member
    date D whose previous day P ON THE MEMBER'S CALENDAR is itself a member
    date, `close_of(day)` giving a day's ruled close (aware or naive UTC).

    A date whose P is absent is HELD (pre-registration amendment 3): after a
    holiday the member's return spans two trading days, after a date CL-308
    dropped or the reader held it spans one, and the returns cannot tell the
    two apart, so no window can be vouched for. The span's first date is
    held for the same reason."""
    dates = sorted({str(d)[:10] for d in member_dates})
    present = set(dates)
    cal = member_calendar(dates)
    out, held = {}, 0
    for d in dates:
        day = dt.date.fromisoformat(d)
        p = previous_day(day, cal)
        if p.isoformat() not in present:
            held += 1
            continue
        out[d] = (_naive_utc(close_of(p)), _naive_utc(close_of(day)))
    return out, held


def fold_onto_member(bars: Bars, windows: Mapping[str, tuple]
                     ) -> Dict[str, float]:
    """{member date: summed candidate log return over its window}; a date
    whose window holds no bar is not paired."""
    out = {}
    for d, (lo, hi) in windows.items():
        s, n = bars.window_sum(lo, hi)
        if n:
            out[d] = s
    return out


def cut_dates(bars: Bars, windows: Mapping[str, tuple], interval: str) -> set:
    """The member dates whose window a candidate bar's SPAN cuts
    (pre-registration amendment 5, B-HOLD).

    A bar's span is (end - its length, end] for a native bar and (the
    previous block's end, end] for a resampled one, end being its key plus
    one native step. A window boundary strictly inside a span means part of
    that bar's return belongs to the window on each side, and the bar cannot
    be divided without assuming how its return was spread (B-SPLIT, the
    contrary arm the gate measures), so the date is held."""
    if interval not in INTERVALS:
        raise G4ClockMisuse(f"candidate interval {interval!r} is not one of {INTERVALS}")
    if not bars.starts:
        return set()
    step = NATIVE_MINUTES.get(interval, 60)
    ends = [s + step for s in bars.starts]
    if interval in NATIVE_MINUTES:
        opens = [e - step for e in ends]
    else:
        k = RESAMPLED_FROM_1H[interval]
        opens = [ends[0] - 60 * k] + ends[:-1]

    def cut(b: int) -> bool:
        i = bisect.bisect_right(ends, b)          # the first bar ending after b
        return i < len(ends) and opens[i] < b
    out = set()
    for d, (lo, hi) in windows.items():
        if cut(_minute(lo)) or cut(_minute(hi)):
            out.add(d)
    return out


@dataclass(frozen=True)
class MemberClock:
    """One member's daily returns on the trading days they summarise."""

    state: str
    #: {YYYY-MM-DD: return}; empty when `unmeasured`.
    returns: Mapping
    #: Dates the reader HELD (mixed, unrelated or unmeasured on that date).
    held: int
    #: Dates moved off an OFFSET period's stamp.
    moved: int
    reason: str
    #: {date: (close(P), close(D))} naive-UTC windows from the reader's
    #: ruled close (`vouched_windows`); None where the reader supplied no
    #: close — g4 then HOLDS the member (amendment 3), never guesses 00:00.
    windows: Optional[Mapping] = None
    #: The ruled close the windows follow, in the reader's own words.
    close_rule: str = ""
    #: Member dates held because their previous calendar day is absent.
    gap_held: int = 0
    #: Member dates held because the identity reader (CL-435) reads their
    #: quarter CONTRADICTED: the daily file is another instrument there.
    identity_held: int = 0

    def __post_init__(self):
        if self.state not in MEMBER_CLOCK_STATES:
            raise G4ClockMisuse(f"member clock state {self.state!r} is not "
                                f"one of {MEMBER_CLOCK_STATES}")



def unmeasured_clock(reason: str) -> MemberClock:
    return MemberClock(state="unmeasured", returns={}, held=0, moved=0,
                       reason=reason)


def _load_reader():
    """(reading_for, align, anchor_close_utc) from CL-410's module, or
    (None, reason)."""
    import importlib
    try:
        mod = importlib.import_module(SERIES_CLOCK_MODULE)
    except ImportError as exc:
        return None, (f"no clock reader: {SERIES_CLOCK_MODULE} is not "
                      f"importable ({exc}); CL-410 (F14) owns it")
    missing = [n for n in READER_NAMES if not hasattr(mod, n)]
    if missing:
        return None, (f"{SERIES_CLOCK_MODULE} lacks {missing}: the interface "
                      "agreed with CL-410's builder has moved")
    return tuple(getattr(mod, n) for n in READER_NAMES), ""


def _naive_utc(t) -> dt.datetime:
    if t.tzinfo is not None:
        t = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return t


def _close_rule(reading) -> str:
    rules = sorted({str(getattr(p, "close_rule", "") or "")
                    for p in (getattr(reading, "periods", None) or ())} - {""})
    if rules:
        return "; ".join(rules)[:160]
    # CL-410's reader keeps it on the reading's source record (prod-8a,
    # 2026-10-27); the whole record is never the label
    source = getattr(reading, "source", None)
    if isinstance(source, Mapping) and source.get("close_rule"):
        return str(source["close_rule"])[:160]
    return "the reader's ruled close"


def _load_identity():
    """`sibling_identity.reading_for`, or (None, reason)."""
    import importlib
    try:
        mod = importlib.import_module(IDENTITY_MODULE)
    except ImportError as exc:
        return None, f"no identity reader: {IDENTITY_MODULE} is not importable ({exc})"
    fn = getattr(mod, "reading_for", None)
    if fn is None:
        return None, f"{IDENTITY_MODULE} lacks reading_for"
    return fn, ""


def identity_holds(dates, reading) -> Tuple[set, List[str]]:
    """(the dates to hold, the CONTRADICTED quarters' periods they fall in).
    Held: every date inside a quarter `reading` reads CONTRADICTED, and the
    first date after each run of them, whose return starts from the other
    instrument's close. A reading of None holds nothing: no 1h file means no
    witness either way, and the clock reader has already held what it
    cannot place."""
    if reading is None:
        return set(), []
    quarters = [q for q in reading.quarters if q.verdict == "CONTRADICTED"]
    order = sorted(dates)
    inside = {d for d in order for q in quarters if q.start <= d[:10] <= q.end}
    after = {b for a, b in zip(order, order[1:]) if a in inside and b not in inside}
    return inside | after, [q.period for q in quarters
                            if any(q.start <= d[:10] <= q.end for d in inside)]


def clock_one(returns: Mapping, symbol: Optional[str], *,
              reader=None, identity=None) -> MemberClock:
    """Put ONE daily series on its trading days, with its windows.

    `reader` is `(reading_for, align, anchor_close_utc)` or None for the
    lazy load; tests and the gate pass a planted one. Any exception from the
    reader is NAMED and the member is unmeasured — the reader is another
    cluster's code and its failure must not fail the judge.

    `identity` (CL-435) is a `symbol -> IdentityReading or None` callable;
    None skips it, which is how a CANDIDATE is clocked (its series is the
    one it was judged on, seam repair included, and station 1 already
    records its identity). `member_clocks` passes the real reader. A date in
    a quarter it reads CONTRADICTED, and the first date after each such run,
    are held (`identity_holds`) BEFORE the windows are vouched. An exception
    from it is named and the member is unmeasured, as for the clock."""
    if not symbol:
        return unmeasured_clock("the member's series symbol is not recorded")
    if key_kind(returns) != "daily":
        return unmeasured_clock("the member's returns are not daily-keyed")
    if reader is None:
        reader, why = _load_reader()
        if reader is None:
            return unmeasured_clock(why)
    reading_for, align, close_utc = reader
    try:
        reading = reading_for(symbol)
        aligned = align(sorted(returns.items()), reading, kind="return")
        pairs = list(getattr(aligned, "pairs", ()))
        held = len(list(getattr(aligned, "held", ())))
        moved = int(getattr(aligned, "moved", 0) or 0)
        out = {str(d)[:10]: float(r) for d, r in pairs}
        identity_held, contradicted = 0, []
        if identity is not None and out:
            ih, contradicted = identity_holds(out, identity(symbol))
            identity_held = len(ih)
            for d in ih:
                del out[d]
        windows, gap_held = None, 0
        if out and close_utc is not None:
            windows, gap_held = vouched_windows(
                out, lambda day: close_utc(symbol, day))
    except Exception as exc:             # named, never silent (R4 (b))
        return unmeasured_clock(f"clock or identity reader raised on {symbol}: "
                                f"{type(exc).__name__}: {exc}"[:240])
    ident = (f"{identity_held} held as ANOTHER INSTRUMENT (identity "
             f"CONTRADICTED in {', '.join(contradicted)}; CL-435)"
             if identity_held else "")
    if not out:
        return MemberClock(state="unmeasured", returns={}, held=held,
                           moved=moved, identity_held=identity_held,
                           reason=(f"the clock reader held every date of "
                                   f"{symbol} ({held} held)" if not ident else
                                   f"the clock and identity readers held every "
                                   f"date of {symbol} ({held} held by the clock; {ident})"))
    rule = _close_rule(reading) if windows is not None else ""
    return MemberClock(state="relabelled" if moved else "aligned",
                       returns=out, held=held, moved=moved, windows=windows,
                       close_rule=rule, gap_held=gap_held,
                       identity_held=identity_held,
                       reason=(f"{symbol}: {moved} date(s) relabelled, "
                               f"{held} held, {gap_held} held after a gap; "
                               + (f"{ident}; " if ident else "")
                               + (f"windows close by {rule}" if windows is not None
                                  else "the reader supplied no ruled close")))


def reader_available() -> bool:
    """True when CL-410's reader imports with every agreed name. A DAILY
    candidate goes through the reader only then: before it exists the daily
    join is the files' own dates, as it always was."""
    return _load_reader()[0] is not None


#: R-CL409-1 (PROVISIONAL, self-resolved and break-tested by the gate's
#: experiment D; in force awaiting presentation): which dates g4's DAILY join
#: reads once CL-410's reader imports. "reader" puts the candidate and every
#: member on its own trading days through `align` and counts what it holds
#: (pre-registration amendment 7, D7); "stamped" is the files' own dates, as
#: before CL-409, and is the one-word revert. The stamped join is the
#: PERMISSIVE direction on a day-late member. It is the same question CL-416
#: raises for ERC sizing and the seam repair, one of whose answers is the
#: estate's own 17:00 New York candle (addendum 818). The intraday fold does
#: not read it: an intraday key has no stamped day to fall back to.
DAILY_JOIN_POLICY = "reader"
DAILY_JOIN_POLICIES = ("reader", "stamped")


def daily_join_on() -> bool:
    """True when a DAILY g4 candidate goes through the reader: the policy
    says "reader" and the reader imports. An unknown policy is refused."""
    if DAILY_JOIN_POLICY not in DAILY_JOIN_POLICIES:
        raise G4ClockMisuse(f"DAILY_JOIN_POLICY {DAILY_JOIN_POLICY!r} is not one of "
                            f"{DAILY_JOIN_POLICIES}")
    return DAILY_JOIN_POLICY == "reader" and reader_available()


def member_clocks(book: Sequence[tuple], symbols: Mapping[str, str], *,
                  reader=None, identity=None) -> Dict[str, MemberClock]:
    """{member name: MemberClock} for a held book, from each member's series
    symbol (`held_book`'s report, `series[sid]["series_symbol"]`).

    CL-435: every member is also read by the identity reader (`identity`, or
    `sibling_identity.reading_for` loaded lazily); a member whose identity
    reader cannot load is UNMEASURED with the reason, never paired unread."""
    if reader is None:
        reader, why = _load_reader()
        if reader is None:
            return {name: unmeasured_clock(why) for name, _, _ in book}
    if identity is None:
        identity, why = _load_identity()
        if identity is None:
            return {name: unmeasured_clock(why) for name, _, _ in book}
    return {name: clock_one(dict(rets), symbols.get(name), reader=reader,
                            identity=identity)
            for name, rets, _ in book}
