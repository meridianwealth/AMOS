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
    book_stale, failed, book_n = paper_book_reading(run_on, root, cache_dir)
    book_note = (f"paper book at the run day {run_on}: {len(book_stale)} of {book_n} series stale"
                 + (" (" + ", ".join(book_stale[:8]) + ")" if book_stale else "")
                 + f"; refresher FAILED asks on {run_on}: {len(failed)}"
                 + (" (" + ", ".join(failed[:8]) + ")" if failed else ""))
    if book_stale or failed:
        return CheckReceipt(
            run_on=run_on, checker="GROUNDED", component_no=50,
            component_label="Harness itself", question_id=QUESTION_ID,
            outcome="AMBER", seed=None,
            inputs_note=f"{len(readings)} price-series sidecars under {cache_dir}; the paper book's own "
                        "series graded at the run day (F14 / CL-1374)",
            detail=f"{book_note} || {line}")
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
            f"no vendor has a stale series — {line} || {book_note} || newest bar dated the "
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


def paper_book_reading(run_on: str, root: str = ".", cache_dir: Optional[str] = None):
    """`(stale, failed, n)`: the T1 paper book's OWN daily series graded at the RUN DAY, and the tester
    refresher's FAILED asks made on the run day. F14 / CL-1374 (audit depth challenge R09 group 5;
    research/R-CL1374-paper-book-freshness.md).

    THE GAP. `scan` without `as_of` grades each series against the day it was last FETCHED, so an outage
    that stops fetching freezes the series and its fetch day together and reads fresh; Q32.A1 compares the
    paper lanes with the same frozen cache; and `bar_refresh.refresh_due`'s FAILED rows were read by
    nothing. CL-531 graded at the run day for the traded universe only.

    WHAT IT READS. Exactly the files the forward stage reads: `bar_refresh.targets` over the tester
    registry (the refresher's own list, so the two cannot disagree), each at
    `market_data.cache_path`'s sidecar, assessed by `freshness.assess(..., as_of=run_on)` with the venue
    calendar and the one-session tolerance it already carries. It does NOT grade the whole cache at the
    run day: on the live cache that flags 1,393 of 3,705 sidecars (measured 2026-12-11), most of them
    series no loop is stepping. `n` counts the targets read; a target with no sidecar is reported as
    stale by name ("no sidecar"), since an absent file is not a fresh one. FAILED asks are rows of
    `bar_refresh.RECORD` whose `at` falls on `run_on` (UTC). Never raises: an unreadable registry or
    record reads as nothing to grade, and the caller's own scan still stands."""
    import json as _json
    from adaptive_apex.data_vendors.market_data import cache_path
    stale, failed, n = [], [], 0
    try:
        from adaptive_apex.testing import bar_refresh as br
        tg = br.targets(br._registry_rows(root))
    except Exception:                                       # noqa: BLE001
        tg, br = [], None
    base = cache_dir or os.path.join(root, "data", "cache")
    for t in tg:
        if t.interval != "1d":
            continue
        n += 1
        side = os.path.join(base, cache_path(t.symbol, "1d").name).replace(".csv", ".provenance.json")
        try:
            with open(side, encoding="utf-8") as fh:
                rd = fr.assess(_json.load(fh), None, as_of=run_on)
        except FileNotFoundError:
            stale.append(f"{t.symbol} no sidecar")
            continue
        except Exception:                                   # noqa: BLE001
            continue
        if rd.stale:
            stale.append(f"{t.symbol} {rd.missing_bars} bars behind (fetched {rd.fetched_on})")
    if br is not None:
        path = os.path.join(root, br.RECORD)
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        row = _json.loads(line)
                    except ValueError:
                        continue
                    if row.get("outcome") == br.FAILED and str(row.get("at", ""))[:10] == str(run_on)[:10]:
                        failed.append(f"{row.get('symbol')} {str(row.get('why', ''))[:60]}")
        except OSError:
            pass
    return stale, failed, n
