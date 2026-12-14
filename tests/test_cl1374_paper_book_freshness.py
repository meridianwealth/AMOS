"""F14 / CL-1374: a vendor outage that stops the T1 paper book's daily caches advancing must raise.

HC.freshness graded every series against its OWN last fetch day, so a cache last fetched 20 days ago read
fresh (the row's fixture: `freshness_receipt('2026-12-10')` GREEN on a stopped arm). The refresher's
FAILED asks were written to `data/tester/bar_refresh.jsonl` and read by nothing.

PLANTS (red on HEAD): the paper book's own series, frozen 20 days, reads AMBER at the run day; a FAILED
refresher ask on the run day reads AMBER. TWINS (green on HEAD and build): a paper-book series fetched on
the run day reads GREEN; a FAILED ask from weeks ago is not today's; a stale cache series OUTSIDE the
paper book does not turn the receipt (grading every cache series at the run day would flag 1,393 of 3,705
on the live cache, measured 2026-12-11, which is why CL-531 did not).
"""
from __future__ import annotations

import json
import pathlib

from adaptive_apex.health.freshness_wire import freshness_receipt


def _sidecar(cache: pathlib.Path, symbol: str, fetched: str, last: str) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    stem = symbol.replace(".", "_") + "_daily"
    (cache / f"{stem}.csv").write_text(f"date,value\n{last},1.0\n", encoding="utf-8")
    (cache / f"{stem}.provenance.json").write_text(json.dumps({
        "symbol": symbol, "vendor": "EODHD", "field": "adjusted_close", "interval": "1d",
        "fetched_on": fetched, "last": last, "bars": 1, "venue": "ibkr", "source": "eodhd"}),
        encoding="utf-8")


def _root(tmp_path, *, fetched="2026-12-10", last="2026-12-09", failed_at=None, extra=None):
    root = tmp_path / "root"
    (root / "data" / "tester").mkdir(parents=True)
    (root / "data" / "tester" / "registry.jsonl").write_text(json.dumps(
        {"strategy_id": "HOLD-AAPL.US-1d", "family": "buy_and_hold", "instrument": "AAPL.US",
         "interval": "1d"}) + "\n", encoding="utf-8")
    cache = root / "data" / "cache"
    _sidecar(cache, "AAPL.US", fetched, last)
    if extra:
        _sidecar(cache, extra, "2026-11-20", "2026-11-19")
    if failed_at:
        (root / "data" / "tester" / "bar_refresh.jsonl").write_text(json.dumps(
            {"version": "tester-bar-refresh-1", "at": failed_at, "symbol": "AAPL.US", "interval": "1d",
             "outcome": "FAILED", "why": "URLError: vendor down"}) + "\n", encoding="utf-8")
    return str(root)


def test_plant_a_paper_book_series_frozen_twenty_days_reads_amber(tmp_path):
    r = freshness_receipt("2026-12-10", root=_root(tmp_path, fetched="2026-11-20", last="2026-11-19"))
    assert r.outcome == "AMBER", r.detail


def test_plant_a_failed_refresher_ask_on_the_run_day_reads_amber(tmp_path):
    r = freshness_receipt("2026-12-10", root=_root(tmp_path, failed_at="2026-12-10T06:00:00+00:00"))
    assert r.outcome == "AMBER" and "FAILED" in r.detail, r.detail


def test_twin_a_paper_book_series_fetched_on_the_run_day_reads_green(tmp_path):
    r = freshness_receipt("2026-12-10", root=_root(tmp_path))
    assert r.outcome == "GREEN", r.detail


def test_twin_an_old_failed_ask_is_not_todays(tmp_path):
    r = freshness_receipt("2026-12-10", root=_root(tmp_path, failed_at="2026-11-01T06:00:00+00:00"))
    assert r.outcome == "GREEN", r.detail


def test_twin_a_stale_series_outside_the_paper_book_does_not_turn_it(tmp_path):
    r = freshness_receipt("2026-12-10", root=_root(tmp_path, extra="ZZZ.US"))
    assert r.outcome == "GREEN", r.detail
