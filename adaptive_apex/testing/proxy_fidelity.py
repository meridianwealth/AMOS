"""Proxy fidelity — how far a declared research series sits from the
instrument the account would HOLD, measured every tester cycle, in shadow.

`F57 ISUS-RESEARCH-PROXY` (fault CL-164, 2026-10-09).

THE GAP (R3). `t0_parity.SERIES_SPEC` substitutes SPY.US (USD, S&P 500) for
ISUS (GBX, MSCI USA Islamic), and T0, T1, the strategy metrics and the held
book all run on the substitute. Until this module nothing recorded how far
the two differ, so a running score earned on the substitute could not be
checked at the moment it was read. What the system did in its absence: it
published BH-ISUS-001's T1 score on SPY.US in USD and said nothing about the
held instrument, whose GBP return over the same forward window was measured
2026-10-09 at about seven times the substitute's.

WHAT THIS DOES THAT THE ROW'S CHECK DOES NOT REQUIRE:

1. **The SAME paper engine on each series.** `shadow_twins` replays
   `t1_paper.step_paper` from admission into SCRATCH state, once on the
   research object, once on the research object converted to the account
   currency, and once on the trade route — same family, params, cost,
   admission date and scorer (`running_score_record`). The difference
   between two shadows is therefore the SERIES and nothing else; the live
   store is never written and never read for the comparison.
2. **The fit, on the trade route's own calendar.** `weekly_fit` reports
   correlation, beta, tracking error and annual drift of weekly log returns,
   with n and the window, so "corr 0.82" can never be quoted without its
   sample.
3. **An absence reads as one.** A trade route that is not cached, or whose
   newest bar is older than the research object's by more than
   `STALE_AFTER_DAYS`, makes the row UNMEASURED with the reason, never a
   number computed on a stale tail.

WHAT IT DELIBERATELY DOES NOT DO. It never changes which series T1 scores
on, and no decision path reads its store: choosing the scoring series is
ruling R-F57-1 (HALT class 7 under `config/delegation_interval.yaml`, "any
number a decision path newly reads"). The record is what that ruling, and
the T-R2 shortfall decomposition after it, stand on.

DETERMINISM: no clock; `as_of` is threaded; identical inputs give identical
rows.
"""

from __future__ import annotations

import bisect
import datetime as _dt
import json
import math
import pathlib
import tempfile
from typing import Dict, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance.locked_append import open_append

#: A trade-route series whose newest bar trails the research object's by
#: more than this many calendar days is STALE and the row is UNMEASURED.
#: R1 — chosen a priori: 7 calendar days spans a long weekend plus one UK
#: and one US holiday that do not coincide, so a live series never trips it;
#: the ISUS.LSE cache trailed by 20 days on 2026-10-08, which it must catch.
STALE_AFTER_DAYS = 7

#: Weekly windows shorter than this are not reported as a fit. R1 — chosen a
#: priori: 26 weeks is half a year; below it a correlation's standard error
#: (about 1/sqrt(n)) exceeds 0.2 and the number is noise wearing a fit.
MIN_WEEKS = 26

#: The three shadows, in the order the record prints them.
SHADOWS = ("research_object", "research_object_account_ccy", "trade_route")

#: GBX is pence: the same currency as GBP at a fixed 1/100, so returns are
#: identical and no conversion series is needed.
_SAME_CURRENCY = {("GBX", "GBP"), ("GBP", "GBX"), ("GBP", "GBP"),
                  ("USD", "USD"), ("GBX", "GBX")}


class FidelityMisuse(Exception):
    """A caller asked for a comparison the inputs cannot support."""


# ------------------------------------------------------------- the series

def _ffill_at(keys: List[str], values: Mapping[str, float],
              d: str) -> Optional[float]:
    i = bisect.bisect_right(keys, d)
    return values[keys[i - 1]] if i else None


def to_account_currency(series: Sequence[Tuple[str, float]], *,
                        currency: str, account_currency: str,
                        fx: Optional[Sequence[Tuple[str, float]]] = None,
                        fx_pair: Optional[str] = None
                        ) -> List[Tuple[str, float]]:
    """`series` re-expressed in the account currency.

    `fx` is the quote series of `fx_pair` (e.g. GBPUSD = USD per GBP), read
    as of each bar's date, last value carried (the FX close nearest at or
    before the equity close). A bar with no FX value at or before it is
    DROPPED, never priced at a guessed rate. Only the USD -> GBP route is
    implemented; any other pair refuses rather than inverting by guess."""
    if (currency, account_currency) in _SAME_CURRENCY:
        return list(series)
    if (currency, account_currency) != ("USD", "GBP"):
        raise FidelityMisuse(
            f"no conversion declared from {currency} to {account_currency}")
    if fx_pair != "GBPUSD" or not fx:
        raise FidelityMisuse("USD -> GBP needs the GBPUSD series")
    vals = dict(fx)
    keys = sorted(vals)
    out = []
    for d, px in series:
        rate = _ffill_at(keys, vals, d)
        if rate and rate > 0:
            out.append((d, px / rate))
    return out


def _week(d: str) -> Tuple[int, int]:
    y, w, _ = _dt.date.fromisoformat(d).isocalendar()
    return y, w


def weekly_fit(own: Sequence[Tuple[str, float]],
               proxy: Sequence[Tuple[str, float]], *,
               since: Optional[str] = None) -> dict:
    """Fit of `proxy` to `own` on weekly log returns (last close per ISO
    week, weeks both series traded). Beta is own regressed on proxy.

    Returns `{"n_weeks", "first", "last", "corr", "beta", "tracking_error",
    "drift"}` (TE and drift annualised by 52; drift = own minus proxy), or
    `{"n_weeks", "reason"}` below `MIN_WEEKS`."""
    def last_per_week(s):
        out = {}
        for d, v in s:
            if (since is None or d >= since) and v and v > 0:
                out[_week(d)] = (d, v)
        return out
    a, b = last_per_week(own), last_per_week(proxy)
    weeks = sorted(set(a) & set(b))
    ra, rb, dates = [], [], []
    for w0, w1 in zip(weeks, weeks[1:]):
        ra.append(math.log(a[w1][1] / a[w0][1]))
        rb.append(math.log(b[w1][1] / b[w0][1]))
        dates.append(a[w1][0])
    n = len(ra)
    if n < MIN_WEEKS:
        return {"n_weeks": n, "reason": (
            f"{n} common weeks < the {MIN_WEEKS}-week floor: a fit on fewer "
            "is noise wearing a number")}
    ma, mb = sum(ra) / n, sum(rb) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    saa = sum((x - ma) ** 2 for x in ra)
    sbb = sum((y - mb) ** 2 for y in rb)
    if saa <= 0 or sbb <= 0:
        return {"n_weeks": n, "reason": "zero variance in one series"}
    diff = [x - y for x, y in zip(ra, rb)]
    md = sum(diff) / n
    te = math.sqrt(sum((x - md) ** 2 for x in diff) / n) * math.sqrt(52)
    return {"n_weeks": n, "first": dates[0], "last": dates[-1],
            "corr": sab / math.sqrt(saa * sbb), "beta": sab / sbb,
            "tracking_error": te, "drift": md * 52}


# ------------------------------------------------------------ the shadows

def shadow_score(series: Sequence[Tuple[str, float]], *, strategy_id: str,
                 family: str, instrument: str, params: Mapping,
                 cost_side: float, start_after: str) -> dict:
    """The T1 running score the REAL paper engine would publish on `series`.

    Replays `t1_paper.step_paper` from admission into a scratch state file,
    then scores through `t1_paper.running_score_record` — the published
    score's own path. The scratch directory is deleted; nothing is written
    to the tester's stores."""
    from adaptive_apex.testing.t1_paper import (
        running_score_record, step_paper)
    with tempfile.TemporaryDirectory(prefix="proxy_fidelity_") as tmp:
        # scratch names carry no store suffix: `health/loop_stages` derives a
        # loop's stores from the literals in its import closure, and a
        # basename like the tester's own would read as an ambiguous store
        state = pathlib.Path(tmp) / "shadow_state.scratch"
        tele = pathlib.Path(tmp) / "shadow_telemetry.scratch"
        step = step_paper(state, tele, strategy_id=strategy_id,
                          family=family, instrument=instrument,
                          params=params, series=series, cost_side=cost_side,
                          start_after=start_after)
        from adaptive_apex.governance import jsonl_rows as _jr
        got = _jr.read_rows(state)
        if not got.exists:             # the old read_text raised here; keep it
            raise FileNotFoundError(2, "No such file or directory", str(state))
        _jr.tell(got)
        rows = list(got.rows)
    rec = running_score_record(rows, strategy_id)
    return {"score": rec.get("score"), "n_points": rec.get("n_points"),
            "se": rec.get("se"), "reason": rec.get("reason"),
            "equity": step.get("equity"), "last_date": step.get("last_date")}


def staleness(own: Sequence[Tuple[str, float]],
              research: Sequence[Tuple[str, float]]) -> Optional[str]:
    """Why the trade route cannot be compared today, or None."""
    if not own:
        return "the trade route is not cached"
    if not research:
        return "the research object is not cached"
    lag = (_dt.date.fromisoformat(research[-1][0])
           - _dt.date.fromisoformat(own[-1][0])).days
    if lag > STALE_AFTER_DAYS:
        return (f"the trade route's newest bar {own[-1][0]} trails the "
                f"research object's {research[-1][0]} by {lag} days "
                f"(> {STALE_AFTER_DAYS}): STALE, compared on nothing")
    return None


def fidelity_row(*, strategy_id: str, family: str, instrument: str,
                 params: Mapping, cost_side: float, admitted_on: str,
                 route: Mapping, research: Sequence[Tuple[str, float]],
                 own: Sequence[Tuple[str, float]],
                 fx: Optional[Sequence[Tuple[str, float]]],
                 live_score: Optional[float], as_of: str,
                 fit_since: str = "2016-01-01",
                 live_record: Optional[Mapping] = None) -> dict:
    """One strategy's fidelity record for one tester cycle.

    `route` is `t0_parity.trade_route(instrument)`. `live_score` is the
    published T1 score as read from the newest period row (None when the
    scorer refused); it is carried for the reader, and the comparison
    stands on the shadows, which share one engine.

    `live_record` is `running_score_record` over the LIVE state store. When
    given, the row says whether the research-object shadow REPRODUCES it
    (same bar count, same score): a published score that the same engine on
    the same series cannot reproduce stands on a different bar path — on
    2026-10-09 BH-ISUS-001's stood on 22 bars where its series held 28,
    because the store stepped 09-01 -> 09-10 in one call before per-bar
    points were recorded."""
    base = {"shape": "proxy_fidelity", "as_of": as_of,
            "strategy_id": strategy_id, "instrument": instrument,
            "research_symbol": route.get("research_symbol"),
            "trade_route_symbol": route.get("symbol"),
            "account_currency": route.get("account_currency"),
            "admitted_on": admitted_on, "live_score": live_score,
            "decides": ("nothing: shadow; the scoring series is ruling "
                        "R-F57-1 (HALT class 7)")}
    why = staleness(own, research)
    if why:
        return {**base, "status": "UNMEASURED", "reason": why,
                "trade_route_last_bar": own[-1][0] if own else None,
                "research_last_bar": research[-1][0] if research else None}
    acct = route.get("account_currency")
    research_acct = to_account_currency(
        research, currency=route.get("research_currency") or "",
        account_currency=acct, fx=fx, fx_pair="GBPUSD")
    own_acct = to_account_currency(
        own, currency=route.get("currency") or "", account_currency=acct)
    # every shadow ends on the SAME date, the last bar all three hold, so a
    # trade route one bar behind cannot read as a different score
    end = min(research[-1][0], own_acct[-1][0], research_acct[-1][0])
    cut = lambda s: [(d, v) for d, v in s if d <= end]      # noqa: E731
    series_of = {"research_object": cut(research),
                 "research_object_account_ccy": cut(research_acct),
                 "trade_route": cut(own_acct)}
    shadows = {}
    for name in SHADOWS:
        shadows[name] = shadow_score(
            series_of[name], strategy_id=strategy_id, family=family,
            instrument=instrument, params=params, cost_side=cost_side,
            start_after=admitted_on)
    tr = shadows["trade_route"]["score"]
    ro = shadows["research_object"]["score"]
    gap = (ro - tr) if (tr is not None and ro is not None) else None
    sign_agrees = (None if gap is None else (ro > 0) == (tr > 0))
    live_check = None
    if live_record is not None:
        # against the UNCUT research series: the live store is not cut to
        # the last bar the route shares, so a one-bar-late route must not
        # read as a different bar path
        rs = (shadows["research_object"] if research[-1][0] == end else
              shadow_score(research, strategy_id=strategy_id, family=family,
                           instrument=instrument, params=params,
                           cost_side=cost_side, start_after=admitted_on))
        same_n = live_record.get("n_points") == rs["n_points"]
        ls, ss = live_record.get("score"), rs["score"]
        same_score = (ls is None and ss is None) or (
            ls is not None and ss is not None and abs(ls - ss) < 1e-9)
        live_check = {
            "reproduced": bool(same_n and same_score),
            "live_n_points": live_record.get("n_points"),
            "shadow_n_points": rs["n_points"],
            "live_score": ls, "shadow_score": ss,
            "why": (None if same_n and same_score else
                    "different bar path: the live store holds "
                    f"{live_record.get('n_points')} bar points where the "
                    f"series holds {rs['n_points']} since admission"
                    if not same_n else
                    "same bar count, different score: the series or the "
                    "engine differs")}
    return {**base, "status": "MEASURED", "compared_to": end,
            "live_vs_research_shadow": live_check,
            "shadows": shadows,
            "score_gap_research_minus_trade_route": gap,
            "sign_agrees": sign_agrees,
            "fit_research_object": weekly_fit(own_acct, research,
                                              since=fit_since),
            "fit_research_object_account_ccy": weekly_fit(
                own_acct, research_acct, since=fit_since),
            "fit_since": fit_since}


def append_once(path, row: Mapping) -> bool:
    """Append `row` unless a row for the same (strategy, as_of) with the same
    status, `compared_to` and gap is already the newest for that key —
    tester cycles run ~25 times a day and a repeat measurement is not a new
    observation. Returns True when written."""
    p = pathlib.Path(path)
    key = (row.get("strategy_id"), row.get("as_of"))
    sig = (row.get("status"), row.get("compared_to"),
           row.get("score_gap_research_minus_trade_route"),
           row.get("reason"))
    last = None
    if p.exists():
        from adaptive_apex.governance import jsonl_rows as _jr
        for r in _jr.rows(p):
            if (r.get("strategy_id"), r.get("as_of")) == key:
                last = r
    if last is not None and (
            last.get("status"), last.get("compared_to"),
            last.get("score_gap_research_minus_trade_route"),
            last.get("reason")) == sig:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return True
