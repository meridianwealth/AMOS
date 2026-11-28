"""Which READER a judged verdict assumes, its fill offset, and that reader's
measured arrival: recorded on the judged row, REPORT ONLY.

F14 / R-F14L-3, PROVISIONAL (Hussain's direction of ledger 0766b79b: READY
ruling-held asks are built provisionally and he reviews them after; the ask's
note research/R-F14-lookahead-latency.md reads READY, results c46a07b5).

THE GAP (R3). No judged row says which reader its verdict assumes: the replay
fills at a convention measured from the bar's close, and nothing records which
source the live reader would read that bar from, or how late that source's bars
arrive. The ask's own pre-registration OVERTURNED an arrival INVARIANT (the bound
read from our fetches refused healthy cells and missed a heavy tail), so what is
built is the record its results kept: *"Each judged cell's record names the
reader its verdict assumes, its fill offset and that reader's measured arrival,
with UNMEASURED said where it is unmeasured. No pass or fail word, no gate."*

WHAT A ROW CARRIES (`block`):
  reader    the vendor the estate routes this (symbol, interval) to
            (`routing.vendor_for_symbol`), or "unrouted" with the reason;
  fill      the fill convention the verdict was priced at, read from the row's
            own `fill_convention` block (its `plan`), never re-derived;
  arrival   that reader's arrival summary from `series.vintage_arrival` where
            one is measured (EODHD intraday), with its count, its p90 upper
            bound in seconds and its resolution; otherwise UNMEASURED with the
            reason. Never zero for an unmeasured reader (R4 clause (c)).

LIMITS, stated. The arrival is read from our own fetches: when WE saw a bar, an
upper bound on its arrival by up to one fetch gap (the ask's results: the bound
is far too wide to be a threshold). Daily readers, Binance and the brokers have
no arrival record this reads and read UNMEASURED. The summary is computed once
per process per root, over the ledgers as they stood then, and the block says
which observation it is as of.

DETERMINISM: no clock is read.
"""
from __future__ import annotations

import os
from typing import Mapping, Optional

from adaptive_apex.series import vintage_arrival as _va

VERSION = "arrival-record-1"
MEASURED_SOURCES = {("eodhd", True): _va.SOURCE}       # (reader, intraday?) -> arrival source
_SUMMARY: dict = {}


def summary_for(root: str) -> dict:
    """{source: summary dict} for `root`'s intraday vintage ledgers, once per
    process per root, with the newest observation it read."""
    key = os.path.abspath(root)
    if key in _SUMMARY:
        return _SUMMARY[key]
    from adaptive_apex.data_vendors import market_data as _md
    folder = os.path.join(root, "data", "cache", "vintages")
    ledgers, newest = {}, None
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".jsonl") or _va.interval_of(name[:-6] + ".csv") is None:
                continue
            rows = _md.read_vintages(os.path.join(root, "data", "cache", name[:-6] + ".csv"))
            if rows:
                ledgers[name[:-6]] = rows
                for r in rows:
                    o = r.get("observed_at")
                    if o and (newest is None or o > newest):
                        newest = o
    out = {"as_of_observation": newest,
           "sources": {s: v.as_dict() for s, v in _va.summary(ledgers).items()}}
    _SUMMARY[key] = out
    return out


def block(symbol: str, interval: str, fill_block: Optional[Mapping], *,
          summary: Optional[Mapping] = None, root: str = ".") -> dict:
    """The judged row's `arrival` field. Never raises; REPORT ONLY."""
    try:
        from adaptive_apex.data_vendors.routing import vendor_for_symbol
        reader = vendor_for_symbol(symbol, interval)
        reader_note = None
    except Exception as exc:                            # noqa: BLE001
        reader, reader_note = "unrouted", f"{type(exc).__name__}: {str(exc)[:160]}"
    plan = (fill_block or {}).get("plan") if isinstance(fill_block, Mapping) else None
    fill = {"convention": (plan or {}).get("convention") if isinstance(plan, Mapping) else None,
            "fill_block_state": (fill_block or {}).get("state") if isinstance(fill_block, Mapping) else None}
    source = MEASURED_SOURCES.get((reader, interval != "1d"))
    if source is None:
        arrival = {"state": "UNMEASURED",
                   "reason": f"no arrival record reads the {reader} reader at {interval}; "
                             "unmeasured is not zero"}
    else:
        summ = summary if summary is not None else summary_for(root)
        got = (summ.get("sources") or {}).get(source)
        arrival = (dict(got, as_of_observation=summ.get("as_of_observation")) if got else
                   {"state": "UNMEASURED", "source": source,
                    "reason": "no ledger row of this source carries the newest bar's full stamp yet"})
    out = {"version": VERSION, "reader": reader, "interval": interval, "fill": fill,
           "arrival": arrival, "gates": False,
           "basis": "R-F14L-3, PROVISIONAL (ledger 0766b79b): a record; it judges nothing"}
    if reader_note:
        out["reader_note"] = reader_note
    return out
