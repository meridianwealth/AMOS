"""Historical crisis replay: a judged candidate's path through NAMED stress windows.

F303 / CL-1311 (session A7, 2026-12-24; research/R-F303-stress-scenarios.md). THE GAP (R3): nothing
named a crisis window and reported a candidate's behaviour inside it before promotion. The nearest
check, KC3's fragility door, REMOVES the single largest drawdown-avoidance episode to test
dependence on it; it names no window and reports no path, and its episode is the strategy's own,
not the market's.

WHAT THIS DOES. `replay` reads the judged object's own dated net returns (the returns every door
read, at the cell's fill plan) and the instrument's own closes, and for every window in `WINDOWS`
reports:

  * COVERAGE: FULL (the judged dates span the window), PARTIAL (they overlap it) or NONE; a window
    the series does not reach is listed as NONE, never dropped, so an absence reads as an absence;
  * the strategy's total log return, worst drawdown inside the window, per-bar volatility, and the
    share of bars it earned a non-zero return (a proxy for time in the market);
  * the instrument held throughout (buy and hold) over the same dates: its total log return and
    worst drawdown, so the strategy's figure is read against the market it traded;
  * WHICH WINDOW OF THE JUDGEMENT it fell in: `development` (the fit saw it, so the replay is
    in-sample and shows behaviour, not out-of-sample evidence), `holdout`, or `straddles`;
  * whether the window's scope (crypto, equity, all) is the instrument's class.

A RECORD. `gates` is False, no verdict reads it, and no threshold is set: a bar on a crisis
drawdown would be a governance figure (the row's own words). Pure: no clock, no store, no
randomness. A historical window is one path the market took; it bounds nothing about the next one
(the literature's own objection, carried in the note), which is why this is a report and not a test.

THE WINDOWS. Each carries its dates' SOURCE and how the dates are defined (R1); see `WINDOWS`.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple, NamedTuple


class Window(NamedTuple):
    name: str
    start: str            # first date inside the window (ISO)
    end: str              # last date inside the window (ISO)
    scope: str            # "all" | "equity" | "crypto"
    definition: str       # how the two dates are defined
    source: str           # the dates' basis (R1)


#: The named windows (note section 7). The sources define windows three incompatible ways (NBER
#: months, index peak-to-trough days, event days); each row says which. "derived from data" names
#: our cached series and the search span the peak and trough were read in (A7, 2026-12-24). A
#: window is one path the market took: it is reported, never a bound.
_FRED_SP = "FRED SP500 daily close (S&P 500), read by the F303 research leg"
WINDOWS: Tuple[Window, ...] = (
    Window("GFC_RECESSION", "2008-01-01", "2009-06-30", "all",
           "NBER business-cycle recession months, Dec 2007 peak to Jun 2009 trough (trough method)",
           "FRED USREC = 1 from 2008-01 through 2009-06 (NBER dates); Fed History, Rich 2013: "
           "'began in December 2007 and ended in June 2009'"),
    Window("GFC_EQUITY", "2007-10-09", "2009-03-09", "equity",
           "S&P 500 peak to trough, by close",
           "months from Fed History, Rich 2013 ('fell 57 percent from its October 2007 peak to its "
           "trough in March 2009'); days derived from data: SPY_US_daily.csv max close in "
           "2007-07..12 is 2007-10-09, min in 2009-01..04 is 2009-03-09"),
    Window("CNY_DEVALUATION_2015", "2015-08-11", "2015-08-25", "all",
           "event start (the PBoC's 11 August announcement) to the end of the 18-25 August sell-off",
           "BIS Quarterly Review Sep 2015 overview: 'on 11 August announced major changes to its "
           "foreign exchange policy'; Chinese equities fell a further 21% 'from 18 to 25 Aug'"),
    Window("VOLMAGEDDON_2018", "2018-01-26", "2018-02-08", "equity",
           "S&P 500 peak to trough around the 5 February VIX spike, by close",
           "BIS Quarterly Review Mar 2018, 'Volatility is back' (event, 5 Feb); days derived from "
           f"data: {_FRED_SP}, max 2018-01-26 2872.87, min 2018-02-08 2581.00"),
    Window("CRYPTO_BEAR_2018", "2017-12-16", "2018-12-15", "crypto",
           "BTC peak to trough, by close",
           "derived from data: BTC-USD_CC_daily.csv max close in 2017-11..2018-01 is 2017-12-16 "
           "(19,497), min in 2018-11..2019-01 is 2018-12-15 (3,237); no official source"),
    Window("COVID_EQUITY", "2020-02-19", "2020-03-23", "equity",
           "S&P 500 peak to trough, by close",
           f"derived from data: {_FRED_SP}, 2020-02-19 3386.15 and 2020-03-23 2237.40; NBER "
           "recession Feb-Apr 2020 (FRED USREC); Fed FSR May 2020: stress 'mid-March'"),
    Window("COVID_CRYPTO", "2020-02-12", "2020-03-12", "crypto",
           "BTC peak to the 12 March 2020 crash day, by close",
           "derived from data: BTC-USD_CC_daily.csv max close in 2020-02 is 2020-02-12 (10,326), "
           "min in 2020-03 is 2020-03-12 (4,971); no official source"),
    Window("RATE_SHOCK_2022", "2022-01-03", "2022-10-12", "equity",
           "S&P 500 peak to trough, by close",
           f"derived from data: {_FRED_SP}, 2022-01-03 4796.56 and 2022-10-12 3577.03"),
    Window("TERRA_LUNA_2022", "2022-05-01", "2022-05-31", "crypto",
           "the calendar month of the collapse (the source dates it to the month only)",
           "SEC press release 2023-32: 'In May 2022, UST depegged from the U.S. dollar'"),
    Window("FTX_2022", "2022-11-05", "2022-11-21", "crypto",
           "BTC peak to trough around FTX's failure, by close",
           "CFTC release 8638-22: conduct 'through November 11, 2022'; days derived from data: "
           "BTC-USD_CC_daily.csv max close 2022-11-01..07 is 2022-11-05, min 2022-11-07..30 is "
           "2022-11-21"),
)

ROLE = {"role": "record", "gates": False}


def _path(rets: Sequence[float]) -> dict:
    eq, peak, mdd = 0.0, 0.0, 0.0
    for r in rets:
        eq += r
        peak = max(peak, eq)
        mdd = max(mdd, 1.0 - math.exp(eq - peak))
    n = len(rets)
    m = sum(rets) / n if n else 0.0
    vol = math.sqrt(sum((r - m) ** 2 for r in rets) / (n - 1)) if n > 1 else None
    return {"bars": n, "total_log": eq, "max_drawdown": mdd, "vol_per_bar": vol}


def replay(*, dated: Sequence[Tuple[str, float]], closes: Sequence[Tuple[str, float]],
           dev_end_date: Optional[str], asset_class: Optional[str],
           windows: Sequence[Window] = None) -> dict:
    """The crisis-replay record.

    `dated`: the judged object's (date, net log return) in order, both windows. `closes`: the
    instrument's (date, close) in order (buy and hold is read from consecutive closes on the
    judged dates). `dev_end_date`: the first holdout date (None: everything is development).
    `asset_class`: the instrument's class, for each window's scope."""
    windows = WINDOWS if windows is None else windows
    base = {**ROLE, "basis": (
        "F303 / CL-1311: each named window's strategy path (the judged object's net returns at the "
        "cell's fill plan) and the instrument held throughout, on the judged dates; which window "
        "of the judgement it fell in. A record, never a gate.")}
    if not dated:
        return {**base, "state": "UNMEASURED", "reason": "no judged dates", "windows": []}
    first, last = dated[0][0][:10], dated[-1][0][:10]
    close_at = {d[:10]: c for d, c in closes}
    order = [d[:10] for d, _ in closes]
    prev = {order[i]: order[i - 1] for i in range(1, len(order))}
    dev_end = (dev_end_date or "9999")[:10]
    out: List[dict] = []
    for w in windows:
        row = {"name": w.name, "start": w.start, "end": w.end, "scope": w.scope,
               "in_scope": (w.scope == "all" or asset_class is None or w.scope == asset_class),
               "definition": w.definition, "source": w.source}
        inside = [(d[:10], r) for d, r in dated if w.start <= d[:10] <= w.end]
        if not inside:
            out.append({**row, "coverage": "NONE"})
            continue
        row["coverage"] = "FULL" if first <= w.start and last >= w.end else "PARTIAL"
        row["first_judged"], row["last_judged"] = inside[0][0], inside[-1][0]
        rets = [r for _, r in inside]
        row["strategy"] = {**_path(rets),
                           "nonzero_share": sum(1 for r in rets if r != 0.0) / len(rets)}
        bh = []
        for d, _ in inside:
            p = prev.get(d)
            if p is not None and close_at.get(p) and close_at.get(d):
                bh.append(math.log(close_at[d] / close_at[p]))
        row["buy_and_hold"] = _path(bh) if bh else None
        dev = sum(1 for d, _ in inside if d < dev_end)
        row["judgement_window"] = ("development" if dev == len(inside) else
                                   "holdout" if dev == 0 else "straddles")
        out.append(row)
    covered = sum(1 for r in out if r["coverage"] != "NONE")
    return {**base, "state": "MEASURED" if covered else "NO_WINDOW_COVERED",
            "judged_first": first, "judged_last": last, "covered": covered,
            "windows": out}


__all__ = ["WINDOWS", "Window", "replay"]
