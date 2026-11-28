"""F14 / CL-552 and CL-558: a reference and a deflator that stop are not read as current."""
import json
import sys
from pathlib import Path

from adaptive_apex.data_vendors import kraken_reference as KR
from adaptive_apex.research import data_defects as dd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import regime_loop  # noqa: E402


def _get(prices):
    def get(url):
        if url == KR.PAIRS_URL:
            return {"result": {"XQNT": {"wsname": "QNT/USD"}, "XBTUSD": {"wsname": "XBT/USD"}, "EURX": {"wsname": "A/EUR"}}}
        return {"result": {"XQNT": {"c": [str(prices)]}, "XBTUSD": {"c": ["100"]}, "EURX": {"c": ["1"]}}}
    return get


def test_a_day_old_snapshot_is_refreshed_and_a_fresh_one_is_left(tmp_path):
    r = str(tmp_path)
    got = KR.refresh_due(r, "2026-11-04", get=_get(70.0))
    assert got["ok"] and got["prices"] == 2
    prices, on = KR.read_snapshot(r)
    assert on == "2026-11-04" and prices == {"QNT-USD": 70.0, "BTC-USD": 100.0}
    assert KR.refresh_due(r, "2026-11-04", get=lambda u: 1 / 0) == {"due": False, "age_days": 0}
    assert KR.refresh_due(r, "2026-11-05", get=_get(80.0))["ok"]
    assert KR.read_snapshot(r)[0]["QNT-USD"] == 80.0


def test_a_failed_fetch_leaves_the_old_snapshot_and_says_so(tmp_path):
    r = str(tmp_path)
    KR.write_snapshot(r, {"QNT-USD": 69.0}, "2026-09-09")

    def boom(url):
        raise OSError("down")
    got = KR.refresh_due(r, "2026-11-04", get=boom)
    assert got["ok"] is False and "down" in got["error"] and got["age_days"] == 56
    assert KR.read_snapshot(r) == ({"QNT-USD": 69.0}, "2026-09-09")


def test_a_venue_with_no_prices_never_overwrites_a_good_snapshot(tmp_path):
    r = str(tmp_path)
    KR.write_snapshot(r, {"QNT-USD": 69.0}, "2026-09-09")
    got = KR.refresh_due(r, "2026-11-04", get=lambda u: {"result": {}})
    assert got["ok"] is False and KR.read_snapshot(r)[1] == "2026-09-09"


def test_the_refusal_says_how_old_its_reference_is():
    note = KR.age_note("2026-09-09", "2026-11-04")
    assert note == "reference of 2026-09-09, 56d old"
    got = dd.identity(211.54, 69.31, note)
    assert "3.05x apart, reference of 2026-09-09, 56d old" in got.detail


def test_the_identity_value_and_the_old_call_are_unchanged():
    assert dd.identity(211.54, 69.31).detail == "cached 211.54 vs venue 69.31 (3.05x apart)"
    assert dd.identity(211.54, 69.31, "x").value == dd.identity(211.54, 69.31).value


def test_an_absent_snapshot_reads_undated(tmp_path):
    assert KR.read_snapshot(str(tmp_path)) == ({}, None)
    assert KR.age_note(None, "2026-11-04") == "reference undated"


def test_a_stopped_deflator_refuses_the_twin():
    """The row: UUP's last row is 2026-08-21."""
    last, age, ok = regime_loop.deflator_reading({"2026-08-21": 27.9}, "2026-11-04")
    assert (last, ok) == ("2026-08-21", False) and age == 75


def test_a_long_weekend_does_not_refuse_it():
    assert regime_loop.deflator_reading({"2026-11-01": 27.9}, "2026-11-04")[2] is True
    assert regime_loop.deflator_reading({"2026-10-30": 27.9}, "2026-11-04")[2] is True


def test_no_deflator_refuses_it():
    assert regime_loop.deflator_reading({}, "2026-11-04") == (None, None, False)


def test_the_diagnostic_row_is_no_call():
    """Readers tell a call by `as_of_bar`, as the cross-asset loop's `panel-stalled` row does."""
    src = (REPO / "scripts" / "regime_loop.py").read_text(encoding="utf-8")
    i = src.index('"event": "deflator-stalled"')
    block = src[i - 120:i + 300]
    assert "as_of_bar" not in block and json.dumps("deflator-stalled") in block
