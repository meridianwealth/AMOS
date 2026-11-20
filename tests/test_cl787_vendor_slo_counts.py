"""F14 / CL-787 (G36 HC-DQ-SLO-WIRE, ratified in ledger addendum 570): the
vendor SLO COUNTING. Each world is written by the SHIPPED writers
(`FetchMemory.record_failure`, `market_data._record_vintage`), on fixed
instants, and read by the shipped `vendor_slo_counts.record`.

The PLANT is the gap itself: fetches happened and nothing counted them. The
TWIN is the same path on a healthy day, which must read zero faults WITH its
request count, and a day with no fetch at all, which must read ZERO REQUESTS.
"""

import ast
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

from adaptive_apex.data_vendors import fetch_memory as fm
from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import response_taxonomy as T
from adaptive_apex.data_vendors import vendor_slo as slo
from adaptive_apex.health import vendor_slo_counts as vsc

REPO = Path(__file__).resolve().parents[1]


def _at(day, hour=12):
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hour, 0, tzinfo=timezone.utc)


def _fail(root, day, key, vendor, *, status=None, detail="", exc_type="URLError"):
    mem = fm.FetchMemory(fm.STORE, root=str(root))
    mem.record_failure(key, vendor=vendor, now=_at(day),
                       refusal={"vendor": vendor, "http_status": status,
                                "body_code": None, "detail": detail},
                       exc_type=exc_type, detail=detail)


def _ok(root, day, name, vendor, n=1, *, orphan=False):
    """`n` publishes of one cache file, through the shipped vintage writer."""
    path = Path(root) / "data" / "cache" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not orphan:
        path.write_text("date,close\n", encoding="utf-8")
    for i in range(n):
        text = f"date,close\n2026-01-02,1.0\n2026-01-05,{1.0 + i / 10}\n"
        md._record_vintage(path, text, {
            "fetched_on": day, "vendor": vendor,
            "observed_at": _at(day, hour=1 + i).isoformat()})


def _world(root):
    """D0 2026-11-01: the failure store's first, partial day. D1 and D2 are
    complete. D3 is the day the nightly runs on."""
    _fail(root, "2026-11-01", "AAA.US@1d@eodhd", "eodhd")
    _ok(root, "2026-11-01", "AAA_US_daily.csv", "EODHD", 4)
    # D1: 5 eod publishes; one link FAULT; one no-status "not found" REFUSAL.
    _ok(root, "2026-11-02", "AAA_US_daily.csv", "EODHD", 3)
    _ok(root, "2026-11-02", "BBB_US_ohlcv.csv", "EODHD", 2)
    _fail(root, "2026-11-02", "CCC.US@1d@eodhd", "eodhd")
    _fail(root, "2026-11-02", "DDD.US@1d-ohlcv@eodhd", "eodhd",
          detail="Ticker Not Found.", exc_type="VendorNotFoundError")
    _ok(root, "2026-11-02", "BTC-USD_CC_1h.csv", "binance-public-klines", 2)
    _fail(root, "2026-11-02", "EURJPY.FOREX@4h@eodhd", "eodhd")
    # D2: healthy. Fetches and no failure at all.
    _ok(root, "2026-11-03", "AAA_US_daily.csv", "EODHD", 2)
    _ok(root, "2026-11-03", "EURJPY_FOREX_1h.csv", "eodhd-intraday", 1)


def _rows(root):
    return vsc.read_store(str(root))


# -- the plant: fetches happened, and now something counts them ----------------
def test_plant_the_nightly_counts_real_fetches_into_a_dated_store(tmp_path):
    _world(tmp_path)
    out = vsc.record(str(tmp_path), "2026-11-04")
    assert out["written"] == ["2026-11-02", "2026-11-03"]
    d1 = _rows(tmp_path)["2026-11-02"]["slis"]
    assert d1["eodhd/eod"] == {"state": vsc.COUNTED, "requests": 7, "faults": 1,
                               "buckets": {"FAULT": 1, "OK": 5, "REFUSAL": 1}}
    assert d1["eodhd/intraday"] == {"state": vsc.COUNTED, "requests": 1,
                                    "faults": 1, "buckets": {"FAULT": 1}}
    assert d1["binance/klines"]["requests"] == 2
    assert d1["binance/klines"]["faults"] == 0
    assert os.path.exists(tmp_path / vsc.STORE_REL)


def test_plant_the_nightly_script_calls_the_counting(tmp_path):
    """The row's own words: nothing calls it. The nightly's `main` must."""
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    main = next(n for n in ast.parse(src).body
                if isinstance(n, ast.FunctionDef) and n.name == "main")
    body = ast.get_source_segment(src, main)
    assert "vendor_slo_counts" in body and "_vsc.record(" in body
    assert 'print(_vsc_rec["line"])' in body


# -- the twin: the same path, healthy ------------------------------------------
def test_twin_a_healthy_day_reads_zero_faults_with_its_request_count(tmp_path):
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-04")
    d2 = _rows(tmp_path)["2026-11-03"]["slis"]
    assert d2["eodhd/eod"] == {"state": vsc.COUNTED, "requests": 2, "faults": 0,
                               "buckets": {"OK": 2}}
    assert d2["eodhd/intraday"]["requests"] == 1


def test_twin_a_day_with_no_fetch_is_zero_requests_never_zero_faults(tmp_path):
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-06")          # 11-04, 11-05: nothing
    quiet = _rows(tmp_path)["2026-11-05"]["slis"]
    for name in ("eodhd/eod", "eodhd/intraday", "binance/klines"):
        assert quiet[name] == {"state": vsc.ZERO_REQUESTS, "requests": 0}
        assert "faults" not in quiet[name]
    assert _rows(tmp_path)["2026-11-03"]["slis"]["binance/klines"] == {
        "state": vsc.ZERO_REQUESTS, "requests": 0}


# -- what the mechanism does that the check does not require --------------------
def test_an_sli_no_store_can_see_is_uncounted_never_zero(tmp_path):
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-04")
    row = _rows(tmp_path)["2026-11-02"]["slis"]
    assert set(row) == {f"{v}/{e}" for v, e in slo.SLIS}
    for vendor, endpoint in slo.SLIS:
        if (vendor, endpoint) not in vsc.COVERED:
            assert row[f"{vendor}/{endpoint}"] == {"state": vsc.UNCOUNTED}
    assert "kraken/OHLC" in out_line(tmp_path).split("NOT COUNTED")[1]


def out_line(root):
    return vsc.line(_rows(root), "2026-11-04")


def test_covered_is_exactly_what_the_two_mappings_can_produce():
    made = {vsc.success_endpoint({"vendor": v, "file": f}) for v, f in (
        ("EODHD", "X_daily.csv"), ("EODHD", "X_ohlcv.csv"),
        ("eodhd-intraday", "X_1h.csv"), ("eodhd-intraday-1m", "X_1m.csv"),
        ("binance-public-klines", "X_15m.csv"),
        ("binance-public-klines-1m", "X_1m.csv"))}
    made |= {vsc.failure_endpoint({"vendor": v, "key": k}) for v, k in (
        ("eodhd", "X@1d@eodhd"), ("eodhd", "X@1d-ohlcv@eodhd"),
        ("eodhd", "X@8h@eodhd"), ("binance", "X@4h@binance"))}
    assert made == set(vsc.COVERED)
    assert set(vsc.COVERED) <= set(slo.SLIS)


def test_only_complete_days_are_written_and_the_first_failure_day_is_not(tmp_path):
    _world(tmp_path)
    _ok(tmp_path, "2026-11-04", "AAA_US_daily.csv", "EODHD", 1)
    out = vsc.record(str(tmp_path), "2026-11-04")
    assert "2026-11-04" not in out["written"]         # still arriving
    assert "2026-11-01" not in out["written"]         # failures unknown before
    assert out["first_failure_day"] == "2026-11-01"


def test_a_second_run_writes_nothing_and_a_missed_night_is_caught_up(tmp_path):
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-03")
    assert vsc.record(str(tmp_path), "2026-11-03")["written"] == []
    before = (tmp_path / vsc.STORE_REL).read_bytes()
    out = vsc.record(str(tmp_path), "2026-11-07")     # three nights missed
    assert out["written"] == ["2026-11-03", "2026-11-04", "2026-11-05",
                              "2026-11-06"]
    assert (tmp_path / vsc.STORE_REL).read_bytes().startswith(before)


def test_an_undeclared_endpoint_is_tallied_by_name_and_invents_no_sli(tmp_path):
    _world(tmp_path)
    _ok(tmp_path, "2026-11-02", "AAA_US_splits.csv", "EODHD", 2)
    _fail(tmp_path, "2026-11-02", "ZZZ@1h@unrouted", "unrouted")
    vsc.record(str(tmp_path), "2026-11-04")
    row = _rows(tmp_path)["2026-11-02"]
    assert row["undeclared"] == {"eodhd/splits": {"OK": 2},
                                 "unrouted/1h": {"FAULT": 1}}
    assert row["slis"]["eodhd/eod"]["requests"] == 7   # unchanged by either
    assert "eodhd/splits 2" in out_line(tmp_path)


def test_a_no_status_not_found_counts_as_a_request_and_not_as_a_fault(tmp_path):
    """The two owners disagree on this shape; the count reads the bucket the
    estate acted on, which is fetch memory's."""
    ref = {"vendor": "eodhd", "http_status": None, "body_code": None}

    class R:
        vendor, http_status, body_code, retry_after = "eodhd", None, None, None
    assert T.classify(R()).bucket == T.FAULT
    assert fm.bucket_for(ref, detail="Ticker Not Found.").bucket == T.REFUSAL
    rec = vsc.Fetch("eodhd", "eod", T.REFUSAL)
    got = slo.aggregate([rec], lambda r: r.endpoint, bucket_of=lambda r: r.bucket)
    assert (got["eodhd/eod"].requests, got["eodhd/eod"].faults) == (1, 0)
    # and the default is unchanged: no bucket_of, the taxonomy decides
    assert slo.aggregate([R()], lambda r: "eod")["eodhd/eod"].faults == 1


def test_a_row_dated_on_or_after_the_run_day_is_not_counted(tmp_path):
    _world(tmp_path)
    _ok(tmp_path, "2026-12-01", "AAA_US_daily.csv", "EODHD", 5)
    out = vsc.record(str(tmp_path), "2026-11-04")
    assert out["written"] == ["2026-11-02", "2026-11-03"]
    assert sum(r["slis"]["eodhd/eod"]["requests"]
               for r in _rows(tmp_path).values()) == 9


def test_a_ledger_with_no_cache_file_beside_it_is_not_a_fetch(tmp_path):
    """CL-686 held the live tree's orphan ledgers as untellable from plants;
    one is 249 harness rows. No publish made them, so none is counted."""
    _world(tmp_path)
    _ok(tmp_path, "2026-11-02", "X_FOREX_daily.csv", "EODHD", 6, orphan=True)
    vsc.record(str(tmp_path), "2026-11-04")
    assert _rows(tmp_path)["2026-11-02"]["slis"]["eodhd/eod"]["requests"] == 7


def test_no_failure_record_means_nothing_is_counted_and_it_says_so(tmp_path):
    _ok(tmp_path, "2026-11-02", "AAA_US_daily.csv", "EODHD", 3)
    out = vsc.record(str(tmp_path), "2026-11-04")
    assert out["written"] == [] and "no failure record" in out["reason"]
    assert not os.path.exists(tmp_path / vsc.STORE_REL)
    assert "no complete day is counted yet" in out["line"]


def test_the_window_says_how_many_days_it_really_counted(tmp_path):
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-04")
    obs, meta = vsc.window(_rows(tmp_path), "2026-11-04")
    assert (meta["days_counted"], meta["window_days"]) == (2, vsc.WINDOW_DAYS)
    assert obs["eodhd/eod"].window_days == 2
    assert (obs["eodhd/eod"].requests, obs["eodhd/eod"].faults) == (9, 1)
    line = out_line(tmp_path)
    assert "2 of 28 day(s) counted" in line
    assert "eodhd/eod 1 fault(s) of 9 fetch(es)" in line


def test_the_counting_ships_no_threshold_no_alarm_and_no_receipt(tmp_path):
    """Addendum 570: 'No figure was ruled and none was asked for.'"""
    src = (REPO / "adaptive_apex" / "health" / "vendor_slo_counts.py").read_text(
        encoding="utf-8")
    tree = ast.parse(src)
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                for a in n.names} | {n.module for n in ast.walk(tree)
                                     if isinstance(n, ast.ImportFrom)}
    assert not {"CheckReceipt", "adaptive_apex.health.ledger",
                "adaptive_apex.alerts"} & imported
    _world(tmp_path)
    vsc.record(str(tmp_path), "2026-11-04")
    text = (tmp_path / vsc.STORE_REL).read_text(encoding="utf-8")
    for word in ("threshold", "outcome", "AMBER", "RED", "burn"):
        assert word not in text
    for row in map(json.loads, text.splitlines()):
        assert set(row) == {"schema", "day", "recorded_as_of", "slis", "undeclared"}


def test_as_of_is_threaded_and_a_bad_one_is_refused(tmp_path):
    with pytest.raises(ValueError):
        vsc.record(str(tmp_path), "yesterday")
    src = (REPO / "adaptive_apex" / "health" / "vendor_slo_counts.py").read_text(
        encoding="utf-8")
    for clock in ("time.time", ".now(", ".today(", "utcnow"):
        assert clock not in src
