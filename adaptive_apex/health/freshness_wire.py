"""I22 HC-FRESHNESS-WIRE — the freshness module runs nightly.

THE GAP, NAMED BEFORE THE BUILD (R3). `adaptive_apex/data_vendors/freshness.py`
answers the one question no other check asks — did a fetch succeed and
return something old — in missing bars against each venue's own calendar,
aggregated per vendor. It was built on 2026-09-26 with the measurement that
189 of 3,087 cached series were stale by ninety days or more, and it had no
caller: the number was measured once and never again.

WHAT THIS DOES. One receipt a night, `HC.freshness`: the module's own line
per vendor — stale of total, the worst series, the unmeasurable — AMBER when
any vendor has a stale series, GREEN when none has, UNMEASURED when no
sidecar carried a readable pair. It also counts, per vendor and interval,
the series whose newest bar is dated the fetch day. That count is printed
and NOT judged: at day resolution a bar dated the fetch day is an open bar on
a 24-hour market and a closed one on a venue fetched after its session, and
the sidecar carries a day, not a time. The open-bar faults CL-62 and CL-83
need the fetch time and the venue's close; that is not built here and is
said so.

New rule: AMBER only (build-order ruling R-12). The vendor aggregation is the
module's own (HC-DQ-3's pin), reused.
"""

from __future__ import annotations

import os
from typing import Dict, Optional, Tuple

from ..data_vendors import freshness as fr
from .ledger import CheckReceipt

QUESTION_ID = "HC.freshness"


def open_dated(readings) -> Dict[str, Tuple[int, int]]:
    """{vendor@interval: (series whose newest bar is dated the fetch day,
    series)} — day resolution, reported and not judged."""
    out: Dict[str, list] = {}
    for r in readings:
        key = f"{r.vendor}@{r.interval}"
        row = out.setdefault(key, [0, 0])
        row[1] += 1
        if r.last_bar == r.fetched_on:
            row[0] += 1
    return {k: (v[0], v[1]) for k, v in sorted(out.items())}


def freshness_receipt(run_on: str, root: str = ".",
                      cache_dir: Optional[str] = None) -> CheckReceipt:
    cache_dir = cache_dir or os.path.join(root, "data", "cache")
    passed_over: dict = {}
    readings = fr.scan(cache_dir, not_series=passed_over) if os.path.isdir(cache_dir) else []
    summary = fr.by_vendor(readings)
    line = fr.freshness_line(summary)
    opened = open_dated(readings)
    open_note = "; ".join(f"{k} {a} of {n}" for k, (a, n) in opened.items())
    stale = sum(row["stale"] for row in summary.values())
    if not readings:
        outcome, detail = "SKIPPED", ("UNMEASURED — no cache sidecar carried a "
                                      "readable fetched_on and last")
    elif stale:
        outcome, detail = "AMBER", (
            f"{stale} series return a well-formed answer with a stale newest "
            f"bar — {line} || newest bar dated the fetch day (day resolution, "
            f"not judged): {open_note}")
    else:
        outcome, detail = "GREEN", (
            f"no vendor has a stale series — {line} || newest bar dated the "
            f"fetch day (day resolution, not judged): {open_note}")
    return CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{len(readings)} price-series sidecars under {cache_dir}; missing bars "
                    "against each venue's calendar; per vendor"
                    + ("; not series: " + ", ".join(f"{v} {k}" for k, v in sorted(passed_over.items()))
                       if passed_over else ""),
        detail=detail)
