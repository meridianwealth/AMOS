"""THE POINT-IN-TIME COMPANION: the same rule, replayed over the index as it stood at the window's
start, departed members included, beside a US-equity trend replay.

F199 / CL-58 survivorship, RULED option (b) (*"recommendation taken for f87-1,58,722,737-h1"*,
ledger note abc46336, bound in addendum 1316), part (b). Design: research/R-F199-pit-replay-proofs.md
Part 3, step 3c. The measurement it rests on is step 3b (bc727ede). NOW - PIT is +0.13 to +0.15
Sharpe on the four trend families: our equities enter from TODAY's certified-index snapshot, so a
replay of one inherits the selection. Record-only (CL-721 "a"). Never forward evidence (R-L02-2).
The judge-holdout discount is NOT ruled and is not opened.

THE KEY is (family, candidate params, window_start, window_end), not the instrument. The population
figure is the same for every US name judged on one window, so it is computed once per key and read by
every row that shares it. One look per key, kept in an append-only ledger beside the replay ledger.

THE DATA is the live tree's point-in-time breadth cache (`artifacts/breadth_pit_cache`, written by
`scripts/rebuild_breadth_pit.py --fetch`): per-name daily closes and the cached Wikipedia roster and
change log behind `index_membership`. **This module never fetches.** A standing loop must not page
a publisher. Where the cache does not reach the window's end, the companion reads DEFERRED and names
the date, never a figure over a narrowed window. The S&P 500 stands in for the certified index, and
every block says so.

THE ENGINE is `measure_f199_cl58_survivorship.py`'s, carried here. Its invariant I0 held it to the
shipped `pit_replay.replay_window` within 3.0e-15 (bc727ede), and `tests/test_f199_pit_companion.py`
re-checks it on a sample. A member that DEPARTED inside the window while held takes the
pre-registered delisting haircut delta = -0.30 on its last bar (step 3a, a9173084).
"""
from __future__ import annotations

import bisect
import json
import math
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

TREND = ("breakout", "ma_cross", "ma_crossover", "ts_momentum")
DELTA = -0.30            # step 3a's pre-registered decision delta
COST_SIDE = 0.001        # step 3a's cost per side, so the companion is the measured figure's own
MIN_BARS = 20            # step 3a: a member with fewer window returns is counted, not averaged
CACHE_REL = "artifacts/breadth_pit_cache"
PROXY = "S&P 500 point-in-time roster (Wikipedia change log), standing in for the certified index"
DEFAULT_LEDGER_BASENAME = "pit_companions.jsonl"
SERVED, DEFERRED, NOT_APPLICABLE, FAILED = "computed", "deferred", "not_applicable", "failed"
UNMEASURED = "unmeasured"   # F313 / CL-1366: in scope, but no population figure exists at this bar


def applies(family: str, instrument: str) -> bool:
    return family in TREND and str(instrument).upper().endswith(".US")


def key(family: str, params: Mapping, window_start: str, window_end: str) -> str:
    p = ",".join(f"{k}={params[k]}" for k in sorted(params))
    return f"{family}|{p}|{window_start}|{window_end}"


class CacheProvider:
    """The live tree's breadth cache, read only. `roster`, `departures` and `series` never fetch."""

    def __init__(self, cache_dir):
        self.dir = Path(cache_dir)
        self._series: Optional[Dict[str, List[Tuple[str, float]]]] = None
        self._m = None

    def _membership(self):
        if self._m is None:
            from adaptive_apex.data_vendors import index_membership as im
            wiki = self.dir / "_wikitext"

            def opener(page: str) -> str:
                p = wiki / (page.replace("/", "_").replace("&", "and") + ".wikitext")
                if not p.exists():
                    raise im.MembershipUnavailable(f"{p}: no cached roster page; this module never fetches")
                return p.read_text(encoding="utf-8")
            self._m = im.load(opener)
        return self._m

    def roster(self, as_of: str) -> frozenset:
        return self._membership().members_on(as_of)

    def departures(self, start: str, end: str) -> frozenset:
        return self._membership().departures_between(start, end)

    def all_series(self) -> Dict[str, List[Tuple[str, float]]]:
        if self._series is None:
            from adaptive_apex.data_vendors import breadth_pit_feed as _bp
            from adaptive_apex.data_vendors import split_records as _sr
            out = {}
            for p in self.dir.glob("*.json"):
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if not isinstance(data, dict) or "__error__" in data or not data:
                    continue
                ser = sorted((d, float(v)) for d, v in data.items() if v is not None and float(v) > 0)
                # F47 / CL-1480: through the CL-1442 break door, at the name's cached
                # split records; whole, as before, while adjusted_breaks.CUT_SERVED is off.
                if ser:
                    ser = _sr.cut_adjusted(_bp.vendor_symbol(p.stem), ser)
                if ser:
                    out[p.stem.replace("_", ".")] = ser
            self._series = out
        return self._series

    def last_date(self) -> Optional[str]:
        """How far the cache reaches. Where a producer's pass is on record
        (F14 / CL-858) it is the day that pass COMPLETED through, so a pass
        killed halfway cannot make a window read as covered by the first few
        names it wrote. The frozen original has no pass and reads its newest
        bar, as before."""
        from adaptive_apex.data_vendors import breadth_pit_feed as _bp
        reached = _bp.through(str(self.dir))
        if reached:
            return reached
        s = self.all_series()
        return max((v[-1][0] for v in s.values()), default=None)


def _day(stamp) -> str:
    """F313 / CL-1366 fix (2): the cache is DAILY, so a window bound is read by its date. An
    intraday stamp ('2026-12-09 21:00') compared as text with a date ('2026-12-09') read as
    beyond a cache that covers its day."""
    return str(stamp)[:10]


def is_intraday(bar_size: Optional[str]) -> bool:
    """A bar shorter than a day, as the estate spells one ('1h', '5h', '15m', '1m', '5min');
    None, '1d', '1w' and longer are not."""
    import re
    return bool(re.fullmatch(r"\d+\s*(h|m|min|s)", str(bar_size or "1d").strip().lower()))


def averaged_engine(series, targets: Mapping, start_bar, end_bar, *, delta, departed):
    """(Sharpe, net, n returns) of a FRACTIONAL target path over [start_bar, end_bar), the station's
    p-bar (F313 / CL-1366 fix (1), R-CL1366-1 option S-a). The target decided at bar t's close is
    traded at bar t+1's close (`t1_paper.step_paper_averaged`'s one-bar delay, the engine the replay
    trades a station on), each order through `averaged_position.rebalance` at COST_SIDE; a departed
    member's last point loses `delta` on the HELD value only. On a 0/1 path it is `engine` (I1,
    pinned in tests/test_f199_pit_companion.py; 505 names to 3e-14 on the live cache, step 1)."""
    from adaptive_apex.testing.averaged_position import rebalance
    equity, holding, booked, pending, pts = 1.0, 0.0, 0.0, None, []
    for t in range(start_bar, end_bar):
        px, prev = series[t][1], series[t - 1][1]
        if holding > 0:
            cash = equity - holding
            holding *= px / prev
            equity = cash + holding
        if pending is not None:
            equity, holding, _s, _v, _q = rebalance(equity, holding, pending, COST_SIDE)
            booked = pending
        pending = None
        tgt = targets.get(series[t][0])
        if tgt is not None and tgt != booked:
            pending = float(tgt)
        pts.append(equity)
    if departed and holding > 0 and pts:
        pts[-1] = pts[-1] + holding * delta
    return _figures(pts)


def _figures(pts):
    if not pts:
        return None, None, 0
    net = pts[-1] - 1.0
    rets = [pts[i] / pts[i - 1] - 1 for i in range(1, len(pts))]
    if len(rets) < MIN_BARS:
        return None, net, len(rets)
    mu = sum(rets) / len(rets)
    v = sum((x - mu) ** 2 for x in rets) / (len(rets) - 1)
    return (mu / math.sqrt(v) * math.sqrt(252) if v > 0 else None), net, len(rets)


def engine(series, pos, start_bar, end_bar, *, warm, delta, departed):
    """(Sharpe, net, n returns) of the paper path over [start_bar, end_bar): enter or exit on the
    bar after the signal at cost COST_SIDE; a departed member held at its last bar takes `delta`."""
    eq, held, pending, pts = 1.0, False, None, []
    for t in range(start_bar, end_bar):
        px, prev = series[t][1], series[t - 1][1]
        if pending == "enter" and not held:
            eq *= 1.0 / (1.0 + COST_SIDE)
            held = True
        elif pending == "exit" and held:
            eq *= px * (1.0 - COST_SIDE) / prev
            held = False
        elif held:
            eq *= px / prev
        pending = None
        sig = pos[t - warm] if 0 <= t - warm < len(pos) else None
        if sig is not None:
            if sig and not held:
                pending = "enter"
            elif not sig and held:
                pending = "exit"
        pts.append(eq)
    if departed and held and pts:
        pts[-1] = pts[-1] * (1.0 + delta)
    return _figures(pts)


def compute(family: str, params: Mapping, window_start: str, window_end: str, provider, *,
            fn: Optional[Callable] = None, warm: Optional[int] = None) -> dict:
    """The population figure for one key. Never raises.

    F313 / CL-1366: `params` is the judged object as the replay hands it. A STATION
    (`{'station': {...}}`, the loop's default object since 2026-10-20) runs its averaged position
    p-bar on every member series (`averaged_position.position_path`, the shipped station arithmetic)
    through `averaged_engine`, never the point rule on the station dict (which raised KeyError
    'N'). A station spec without members is refused by name. Window bounds are read by DATE."""
    import scripts.run_specifications as rs
    from adaptive_apex.data_vendors import delisted_join as dj
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station, position_path
    station = is_station(params)
    fn = fn or (None if station else rs.SINGLE[family])
    warm = rs.WARMUP if warm is None else warm
    base = {"key": key(family, params, window_start, window_end), "family": family,
            "params": dict(params), "window_start": window_start, "window_end": window_end,
            "object": "station" if station else "point",
            "proxy": PROXY, "delta": DELTA, "decides": False, "forward_evidence": False}
    ws, we = _day(window_start), _day(window_end)
    try:
        if station:
            st = params[STATION_KEY]
            if not (isinstance(st, Mapping) and st.get("member_params") and st.get("members")):
                return dict(base, state=FAILED,
                            reason="the station spec names no members (members / member_params): "
                                   "there is no averaged position to replay, and no point stands in")
        last = provider.last_date()
        if last is None or _day(last) < we:
            return dict(base, state=DEFERRED,
                        reason=f"the point-in-time price cache ends {last}, before the window's end "
                               f"{we}: no figure over a narrowed window, and this never fetches")
        roster = provider.roster(ws)
        departed = provider.departures(ws, we)
        allser = provider.all_series()

        def fetch(sym):
            s = allser.get(sym)
            return None if not s else {"bars": len(s), "last": s[-1][0]}
        joined = dj.join(roster, ws, fetch)
        served = [j.symbol for j in joined if j.outcome == dj.SERVED]
        gaps = sorted(j.symbol for j in joined if j.outcome in (dj.VENDOR_GAP, dj.NOT_FETCHED))
        sharpes, short, held_departed = [], 0, 0
        for sym in served:
            ser = allser[sym]
            dates = [d for d, _ in ser]
            sb = max(bisect.bisect_left(dates, ws), warm + 1)
            eb = bisect.bisect_right(dates, we)
            if eb - sb < MIN_BARS + 2:
                short += 1
                continue
            cut = ser[:eb]
            if station:
                sh, _, _ = averaged_engine(cut, position_path(family, params, cut), sb, eb,
                                           delta=DELTA, departed=sym in departed)
            else:
                pos, p = [], 0
                for i in range(warm, len(cut)):
                    p = fn(_StepView(cut, i), i, dict(params), p)
                    pos.append(p)
                sh, _, _ = engine(cut, pos, sb, eb, warm=warm, delta=DELTA,
                                  departed=sym in departed)
            if sh is not None:
                sharpes.append(sh)
                held_departed += int(sym in departed)
        return dict(base, state=SERVED, members=len(roster), served=len(served),
                    departed_in_window=len(departed), departed_averaged=held_departed,
                    vendor_gaps=len(gaps), vendor_gap_names=gaps[:20], too_short=short,
                    averaged=len(sharpes),
                    population_mean_sharpe=(sum(sharpes) / len(sharpes)) if sharpes else None,
                    narrowed=bool(gaps),
                    reason=(f"{len(gaps)} roster members have no prices in the cache and are NOT in "
                            "the average: named, never silently dropped") if gaps else "")
    except Exception as exc:                                    # noqa: BLE001
        return dict(base, state=FAILED, reason=f"{type(exc).__name__}: {exc}"[:300])


_LIVE: dict = {}


def live_provider() -> "CacheProvider":
    """The live tree's breadth cache: the standing loop's provider. The
    producer's live copy once a pass has completed, else the frozen original
    (`breadth_pit_feed.resolve`); read again whenever a new pass completes, so
    a long-running loop does not hold the day it started on (F14 / CL-858)."""
    from adaptive_apex.governance.live_root import live_root
    from adaptive_apex.data_vendors import breadth_pit_feed as _bp
    folder = _bp.resolve(str(live_root()))
    mark = _bp.stamp(folder)
    if _LIVE.get("stamp") != mark:
        _LIVE["p"], _LIVE["stamp"] = CacheProvider(folder), mark
    return _LIVE["p"]


def ledger_beside(replay_ledger) -> Path:
    return Path(replay_ledger).with_name(DEFAULT_LEDGER_BASENAME)


def lookup(ledger, k: str) -> Optional[dict]:
    from adaptive_apex.governance.jsonl_rows import read_rows
    p = Path(ledger)
    if not p.exists():
        return None
    for r in read_rows(p).rows:
        if r.get("key") == k and r.get("state") == SERVED:
            return r
    return None


def companion(family: str, instrument: str, params: Mapping, window_start: str, window_end: str, *,
              ledger, provider=None, on: Optional[str] = None,
              bar_size: Optional[str] = None) -> dict:
    """The replay block's companion: not applicable, or the ledger's row for the key, or a new
    computation appended once. A DEFERRED or FAILED state is not appended, so a later act with
    data retries it.

    `bar_size` (F313 / CL-1366, PROVISIONAL R-CL1366-1, research/R-CL1366-1-companion-scope.md): an
    INTRADAY cell reads UNMEASURED with its reason, never a figure. The cache holds daily closes
    only, so the same rule cannot be run over the point-in-time population at the cell's own bar,
    and a daily figure for the bar-count params is another rule's (step 1). UNMEASURED says no
    measurement exists; it places no bound on the cell's survivorship inflation (R4 clause (c))."""
    if not applies(family, instrument):
        return {"state": NOT_APPLICABLE,
                "reason": "the companion runs for the four trend families on US equities (the ruling)"}
    k = key(family, params, window_start, window_end)
    if is_intraday(bar_size):
        return {"state": UNMEASURED, "key": k, "bar_size": bar_size, "decides": False,
                "provisional": "R-CL1366-1",
                "reason": (f"a {bar_size} cell: the point-in-time cache holds DAILY closes only, so the "
                           "same rule has no population figure at this bar, and a daily figure for "
                           "these bar-count params would be another rule's. UNMEASURED: no bound on "
                           "this cell's survivorship inflation, never a reading of none")}
    try:
        hit = lookup(ledger, k)
        if hit is not None:
            return dict(hit, looked_up=True)
        if provider is None:
            return {"state": DEFERRED, "key": k,
                    "reason": "no point-in-time data provider was given; the loop passes the live "
                              "tree's breadth cache (`live_provider`), and nothing here reaches for it"}
        row = compute(family, params, window_start, window_end, provider)
        if row["state"] == SERVED:
            from adaptive_apex.governance.locked_append import append_line
            Path(ledger).parent.mkdir(parents=True, exist_ok=True)
            append_line(str(ledger), json.dumps(dict(row, computed_on=on), sort_keys=True, default=str))
        return row
    except Exception as exc:                                    # noqa: BLE001
        return {"state": FAILED, "key": k, "reason": f"{type(exc).__name__}: {exc}"[:300]}
