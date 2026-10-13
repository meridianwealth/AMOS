"""The PRE-SAMPLE block: the vendor's history BEFORE the series the loop holds,
kept apart from it — the data a judged SHORT cell's re-judgement may run on.

F70 `DATA-GAP-OPEN-ITEMS` (CL-212; CL-41 (i), ledger addendum 665, Hussain
"yes", 2026-10-12): *"the re-judgement runs the whole judge, only on data that
did not select the cell: a new-calendar block sized at the registered Sharpe
1.0 (2.71 years), or a FROZEN PRE-SAMPLE BLOCK with the configuration fixed and
the boundary fixed by date; every look is a counted trial."*

THE GAP, NAMED (R3). The fold sent every MORE_HISTORY gap to route 2, "source
deeper history", OWED — and nothing could take it. For daily cells it read as
impossible: `market_data.DEFAULT_START` is 1990-01-01, commented *"Earlier than
anything the estate trades has existed"*, so the cache began at 1990 for every
long-listed equity. That comment is false: the vendor serves CTAS from
1983-08-19 (1,616 bars before 1990), FUJIY from 1980-03-17 (2,453), SKFRY from
1985-10-25 (944) and COHR from 1987-10-02 (575) — four of the nine tier-1
near-misses (`research/R-F70-data-gap-acts.md` §3). Those bars selected no
cell: no sweep, pilot or judge has ever read them.

WHY A SEPARATE STORE, AND NOT AN EARLIER `DEFAULT_START`. The judge's holdout is
the last 25% of the dated series (`research/holdout.boundary_for_dated`).
Prepending history to the series the loop reads moves that boundary EARLIER,
into bars that were development data and selected cells — a reused holdout,
which the ruling forbids (*"the holdout boundary fixed by date"*) and the
module's own `holdout_discipline` refuses. So the block lives in its own
folder, `data/cache/presample/`, which `get_daily` never opens, and carries its
BOUNDARY — the first date of the series the loop held when the block was taken
— on its sidecar. Every bar in it is strictly before that date.

WHAT IT DOES THAT A CHECK DOES NOT REQUIRE. It makes route 2 TAKEABLE for the
daily cells it can serve, and says per instrument whether it can: a block at
least `required_depth.FRESH_BLOCK_YEARS` long is ELIGIBLE for the ruled
re-judgement; a shorter one is recorded with its span; an instrument the
vendor holds nothing earlier for reads EXHAUSTED, so the fold stops calling a
calendar-only gap a data act someone owes.

THE BLOCK IS THE SAME QUANTITY as the series it precedes: the field is
`market_data.default_field` (adjusted for `.US`), and the vendor's adjusted
series is continuous across the boundary by construction (one adjustment
basis, fetched at one time) — the block is fetched with the loop's own first
bar INCLUDED and that bar compared, so a block on a different basis is caught
rather than spliced (`BASIS_TOL`).

NOT BUILT HERE, AND NAMED. (1) The intraday pre-sample (EODHD serves US 1m
since 2004 and FX 1m from about 2012, where 5m and 1h start October 2020): the
US half needs the split records this cluster fetches and costs about 250 API
calls a symbol; the FX half is a DIFFERENT FEED from the native 1h (median
3 bp apart in every overlapping hour; the native FX 1h bar is one print,
O=H=L=C), so it can never be spliced onto the series it would precede.
(2) The re-judgement itself is `research/presample_rejudge.py`.

DETERMINISM. No clock: `fetched_on` is the caller's.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import required_depth as rd

PRESAMPLE = "presample"
EARLIEST = "1900-01-01"
#: The block must be fetched on the loop series' basis: the vendor's value on
#: the boundary bar, read with the block, must equal the loop's first bar to
#: within this relative tolerance. R1 — chosen a priori: a quote rounded to six
#: significant figures differs by < 1e-6; one split or dividend re-basing moves
#: it by percent. 1e-4 sits between.
BASIS_TOL = 1e-4
#: Plant hook for the gate (`scripts/mc_f70_data_acts.py --plant overlap_block`).
CUT_AT_BOUNDARY = True

ELIGIBLE = "ELIGIBLE"          # >= FRESH_BLOCK_YEARS: the ruled re-judgement may run
SHORT_BLOCK = "SHORT_BLOCK"    # a block exists but is under the ruled size
EXHAUSTED = "EXHAUSTED"        # the vendor holds nothing before the boundary
BASIS_MISMATCH = "BASIS_MISMATCH"
STATES = (ELIGIBLE, SHORT_BLOCK, EXHAUSTED, BASIS_MISMATCH)


@dataclass(frozen=True)
class Block:
    symbol: str
    boundary: str                  # the loop series' first date when taken
    series: List[Tuple[str, float]]
    fetched_on: str
    field: str
    state: str
    years: float
    basis_check: Optional[float]   # relative gap on the boundary bar

    @property
    def first(self) -> Optional[str]:
        return self.series[0][0] if self.series else None

    @property
    def last(self) -> Optional[str]:
        return self.series[-1][0] if self.series else None

    def as_dict(self) -> dict:
        return {"symbol": self.symbol, "boundary": self.boundary,
                "first": self.first, "last": self.last, "bars": len(self.series),
                "years": round(self.years, 3), "state": self.state,
                "field": self.field, "fetched_on": self.fetched_on,
                "basis_check": self.basis_check}


def _dir(cache=None) -> pathlib.Path:
    return pathlib.Path(cache or md.CACHE) / PRESAMPLE


def path_for(symbol: str, cache=None) -> pathlib.Path:
    safe = symbol.replace("/", "-").replace(".", "_")
    return _dir(cache) / f"{safe}_daily.csv"


def loop_boundary(symbol: str, cache=None) -> Optional[str]:
    """The first date of the daily series the loop reads — read from its file,
    never from a constant, so a block is cut where THAT series begins."""
    safe = symbol.replace("/", "-").replace(".", "_")
    p = pathlib.Path(cache or md.CACHE) / f"{safe}_daily.csv"
    if not p.exists():
        return None
    rows = md._read_cached(p, lambda rows: rows[:1])
    return str(rows[0]["date"])[:10] if rows else None


def fetch_block(symbol: str, *, boundary: str, fetched_on: str, cache=None,
                fetch: Optional[Callable[[str, str, str], list]] = None,
                loop_first_value: Optional[float] = None) -> Block:
    """THE DATA ACT for one instrument: the vendor's bars before `boundary`,
    published to the pre-sample folder with the boundary on its sidecar."""
    field = md.default_field(symbol)
    rows = (fetch or md.eod_rows)(symbol, EARLIEST, boundary)
    vals = []
    on_boundary = None
    for r in rows:
        d = str(r.get("date") or "")[:10]
        v = r.get(field) or r.get("close")
        if not d or not v:
            continue
        if d == boundary:
            on_boundary = float(v)
        if CUT_AT_BOUNDARY and d >= boundary:
            continue
        vals.append((d, float(v)))
    vals.sort()
    basis = None
    if on_boundary is not None and loop_first_value:
        basis = abs(on_boundary / loop_first_value - 1.0)
    years = rd.span_years([d for d, _ in vals]) or 0.0
    if not vals:
        state = EXHAUSTED
    elif basis is not None and basis > BASIS_TOL:
        state = BASIS_MISMATCH
    elif years >= rd.FRESH_BLOCK_YEARS:
        state = ELIGIBLE
    else:
        state = SHORT_BLOCK
    blk = Block(symbol, boundary, vals, fetched_on, field, state, years, basis)
    _dir(cache).mkdir(parents=True, exist_ok=True)
    md._publish(path_for(symbol, cache),
                "date,value\n" + "\n".join(f"{d},{v}" for d, v in vals), {
                    "symbol": symbol, "vendor": "EODHD", "field": field,
                    "interval": "1d", "role": "PRE-SAMPLE block (F70, CL-212)",
                    "boundary": boundary, "fetched_on": fetched_on,
                    "bars": len(vals), "first": blk.first, "last": blk.last,
                    "years": round(years, 3), "state": state,
                    "basis_check": basis, "fresh_block_years": rd.FRESH_BLOCK_YEARS,
                    "note": "never read by market_data.get_daily; every bar is "
                            "strictly before the boundary, which is the date "
                            "the loop's series began when this was taken"},
                indent=1)
    return blk


def read_block(symbol: str, cache=None) -> Optional[Block]:
    p = path_for(symbol, cache)
    if not p.exists():
        return None
    side = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    series = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                              for r in rows if r.get("value")])
    return Block(symbol, side["boundary"], series, side.get("fetched_on", ""),
                 side.get("field", ""), side.get("state", ""),
                 float(side.get("years") or 0.0), side.get("basis_check"))


def _loop_first_value(symbol: str, cache=None) -> Optional[float]:
    safe = symbol.replace("/", "-").replace(".", "_")
    p = pathlib.Path(cache or md.CACHE) / f"{safe}_daily.csv"
    if not p.exists():
        return None
    rows = md._read_cached(p, lambda rows: rows[:1])
    try:
        return float(rows[0]["value"]) if rows else None
    except (KeyError, ValueError):
        return None


def wanted(root: str = ".") -> List[dict]:
    """The daily instruments judged SHORT cells wait on, tier 1 first — the
    fold's own ranking (`data_gaps._sufficiency_failures`)."""
    import os
    from adaptive_apex.research import data_gaps as gaps
    fails = list(rd.read_jsonl(os.path.join(root, "data", "loop_state",
                                            "bg_failures.jsonl")))
    by: dict = {}
    for f in gaps._sufficiency_failures(fails):
        if f["interval"] != "1d":
            continue
        e = by.setdefault(f["instrument"], {"instrument": f["instrument"],
                                            "cells": 0, "near_miss": 0,
                                            "min_multiple": None})
        e["cells"] += 1
        e["near_miss"] += int(bool(f["near_miss"]))
        m = f["calendar_multiple"]
        if m is not None and (e["min_multiple"] is None or m < e["min_multiple"]):
            e["min_multiple"] = m
    return sorted(by.values(), key=lambda e: (-e["near_miss"], -e["cells"],
                                              e["instrument"]))


def act(as_of: str, *, fetch: bool, root: str = ".", sleep: float = 0.1) -> dict:
    import time
    out = []
    for w in wanted(root):
        sym = w["instrument"]
        b = loop_boundary(sym)
        if b is None:
            out.append(dict(w, state="NO_LOOP_SERIES"))
            continue
        blk = read_block(sym)
        if fetch and (blk is None or blk.boundary != b):
            try:
                blk = fetch_block(sym, boundary=b, fetched_on=as_of,
                                  loop_first_value=_loop_first_value(sym))
            except Exception as exc:                   # noqa: BLE001
                out.append(dict(w, state=f"ERROR {type(exc).__name__}",
                                boundary=b))
                continue
            time.sleep(sleep)
        out.append(dict(w, **(blk.as_dict() if blk else
                              {"state": "NOT_FETCHED", "boundary": b})))
    states: dict = {}
    for r in out:
        states[r["state"]] = states.get(r["state"], 0) + 1
    return {"as_of": as_of, "act": "presample", "instruments": len(out),
            "states": dict(sorted(states.items())),
            "eligible_cells": sum(r["cells"] for r in out if r["state"] == ELIGIBLE),
            "eligible_near_miss": sum(r["near_miss"] for r in out if r["state"] == ELIGIBLE),
            "fresh_block_years": rd.FRESH_BLOCK_YEARS, "rows": out}


def line(rep: dict) -> str:
    return (f"presample {rep['as_of']}: {rep['instruments']} daily instruments "
            f"with judged SHORT cells; states {rep['states']}; ELIGIBLE serves "
            f"{rep['eligible_cells']} cell(s), {rep['eligible_near_miss']} tier-1 "
            f"near-miss(es); block >= {rep['fresh_block_years']:.2f} years")
