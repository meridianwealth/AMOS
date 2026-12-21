"""I22 HC-FRESHNESS-WIRE — the freshness module's per-vendor answer is a
nightly receipt. Planted both ways on a temporary cache.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.freshness_wire import QUESTION_ID, freshness_receipt, open_dated

REPO = Path(__file__).resolve().parents[1]


def _sidecar(root: Path, symbol, vendor, interval, fetched, last):
    (root / "cache").mkdir(parents=True, exist_ok=True)
    (root / "cache" / f"{symbol}_{interval}.provenance.json").write_text(json.dumps({
        "symbol": symbol, "vendor": vendor, "interval": interval,
        "fetched_on": fetched, "last": last}), encoding="utf-8")


def test_a_vendor_with_a_stale_series_is_amber_and_names_the_worst(tmp_path):
    _sidecar(tmp_path, "AAA.US", "EODHD", "1d", "2026-10-02", "2026-10-02")
    _sidecar(tmp_path, "DEAD.US", "EODHD", "1d", "2026-10-02", "2026-06-01")
    r = freshness_receipt("2026-10-03", root=str(tmp_path), cache_dir=str(tmp_path / "cache"))
    assert r.outcome == "AMBER" and r.question_id == QUESTION_ID
    assert "EODHD: 1/2 stale, worst DEAD.US missing" in r.detail
    assert "EODHD@1d 1 of 2" in r.detail           # the open-dated count, not judged


def test_all_fresh_is_green_and_no_sidecar_is_unmeasured(tmp_path):
    _sidecar(tmp_path, "AAA.US", "EODHD", "1d", "2026-10-02", "2026-10-02")
    r = freshness_receipt("2026-10-03", root=str(tmp_path), cache_dir=str(tmp_path / "cache"))
    assert r.outcome == "GREEN" and "0/1 stale" in r.detail
    assert freshness_receipt("2026-10-03", root=str(tmp_path),
                             cache_dir=str(tmp_path / "none")).outcome == "SKIPPED"


def test_open_dated_counts_per_vendor_and_interval(tmp_path):
    _sidecar(tmp_path, "A", "binance", "1h", "2026-10-02", "2026-10-02")
    _sidecar(tmp_path, "B", "binance", "1h", "2026-10-02", "2026-10-01")
    _sidecar(tmp_path, "C", "EODHD", "1d", "2026-10-02", "2026-10-02")
    from adaptive_apex.data_vendors import freshness as fr
    got = open_dated(fr.scan(str(tmp_path / "cache")))
    assert got == {"EODHD@1d": (1, 1), "binance@1h": (1, 2)}


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "freshness_receipt"]
    assert len(calls) == 1
