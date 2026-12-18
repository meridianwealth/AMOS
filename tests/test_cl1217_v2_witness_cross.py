"""F14 / CL-1217, R-CL1217-1 V2c PROVISIONAL: the vendor's daily close cross-checked against the executing
broker's (Kraken, for the paper book's `.CC` legs), recorded only.

The planted run pre-registered in research/R-CL1217-V2-broker-witness.md section 4 (committed at 22a8a6e8
before this file). P1-P5 are RED on HEAD 22a8a6e8 (no `witness_cross` module; the declaration reads no store).
Twins T1-T2 are the same path, healthy. Kraken is stubbed; nothing is fetched.
"""
from __future__ import annotations

import datetime as dt
import json

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _kraken(closes, error=None):
    """A Kraken OHLC answer: one daily candle per (day, close), plus the uncommitted current day last."""
    def fetch(url, params):
        if error:
            raise OSError(error)
        rows = []
        for d, c in closes:
            t = int(dt.datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp())
            rows.append([t, "1", "1", "1", str(c), "1", "10", 5])
        return {"error": [], "result": {"XXBTZUSD": rows, "last": 0}}
    return fetch


def _rows(root):
    p = root / "data" / "tester" / "witness_cross.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_plant_p1_a_settled_day_writes_both_closes_and_the_difference(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    fetch = _kraken([("2026-12-12", 100.0), ("2026-12-13", 101.0), ("2026-12-14", 102.0)])
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-12": 100.05, "2026-12-13": 101.0}})
    rows = _rows(tmp_path)
    got = {r["day"]: r for r in rows if r["state"] == "CROSSED"}
    assert set(got) == {"2026-12-12", "2026-12-13"}
    r = got["2026-12-12"]
    assert (r["vendor_close"], r["broker_close"], r["broker"]) == (100.05, 100.0, "kraken")
    assert abs(r["diff_bp"] - 5.0) < 1e-9


def test_plant_p2_the_uncommitted_candle_and_an_unpassed_day_write_no_row(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    fetch = _kraken([("2026-12-13", 101.0), ("2026-12-14", 102.0)])
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-13": 101.0, "2026-12-14": 102.0}})
    days = {r["day"] for r in _rows(tmp_path) if r["state"] == "CROSSED"}
    assert "2026-12-14" not in days and "2026-12-13" in days


def test_plant_p3_first_write_wins_and_a_restatement_is_a_new_fact(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    fetch = _kraken([("2026-12-12", 100.0), ("2026-12-13", 101.0)])
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-12": 100.0}})
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-12": 100.0}})
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-12": 99.0}})
    rows = [r for r in _rows(tmp_path) if r["day"] == "2026-12-12"]
    assert [r["state"] for r in rows] == ["CROSSED", "VENDOR_RESTATED"]
    assert rows[0]["vendor_close"] == 100.0 and rows[1]["vendor_close"] == 99.0


def test_plant_p4_a_failed_broker_read_is_recorded_failed_never_a_zero(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    W.step(str(tmp_path), NOW, _kraken([], error="timed out"), {"BTC-USD.CC": {"2026-12-12": 100.0}})
    rows = _rows(tmp_path)
    assert len(rows) == 1 and rows[0]["state"] == "FAILED" and "timed out" in rows[0]["why"]
    assert "diff_bp" not in rows[0]


def test_plant_p5_the_declaration_reads_the_store(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    from adaptive_apex.data_vendors.witnesses import book_declaration
    fetch = _kraken([("2026-12-11", 100.0), ("2026-12-12", 100.0), ("2026-12-13", 101.0),
                     ("2026-12-14", 102.0)])                 # the current, uncommitted candle, last
    W.step(str(tmp_path), NOW, fetch, {"BTC-USD.CC": {"2026-12-11": 100.02, "2026-12-12": 100.05,
                                                     "2026-12-13": 101.0}})
    s = book_declaration(str(tmp_path))
    assert "3 leg-days cross-checked" in s and "max 5.0 bp" in s, s
    assert "equity and fx 0" in s


def test_twin_t1_an_empty_store_reads_zero_cross_checks(tmp_path):
    from adaptive_apex.data_vendors.witnesses import book_declaration
    s = book_declaration(str(tmp_path))
    assert "0 cross-checks run" in s and "cannot be told apart" in s


def test_twin_t2_a_non_kraken_leg_is_skipped_and_named(tmp_path):
    from adaptive_apex.data_vendors import witness_cross as W
    W.step(str(tmp_path), NOW, _kraken([("2026-12-12", 1.0)]), {"AAPL.US": {"2026-12-12": 200.0}})
    rows = _rows(tmp_path)
    assert len(rows) == 1 and rows[0]["state"] == "SKIPPED"
    assert "IBKR settled-daily reader not built" in rows[0]["why"]


def test_plant_the_tester_cycle_runs_the_cross_check_guarded():
    import ast
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "one_cycle")
    body = ast.get_source_segment(src, fn)
    assert "witness_cross import run" in body and 'row["witness_cross"]' in body
    assert body.index("witness_cross import run") < body.index("run_stations(on)")
