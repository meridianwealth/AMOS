"""F357-S1-BOOK-INPUT-RECORDS (session A15, 2026-12-24): S1's book input records.

CL-1503 (R-CL1503-1, PROVISIONAL, research/R-F357-book-input-records.md, O3' with O4'): a comparator close
counts for a leg's bar date only when it is dated after the leg's previous bar; a stale one leaves the
comparator, reaches CL-1337's partial-book refusal and is named. CL-1502: a dated, append-only record of each
venue book's GBP equity, read by S1-6 inside the window it prices.

Each RED plant reproduces its row on the code before this build; each GREEN twin runs the same path healthy.
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta

from adaptive_apex.health import milestone_score as M
from adaptive_apex.health import s42_instruments as S
from tests.test_cl746_s42_instruments import C, V, _estate


def _days(n, start="2026-11-02"):
    d0 = date.fromisoformat(start)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


def _freeze_comparator_after(root, sym, last):
    p = root / "data" / "cache" / M._cache_name(sym)
    lines = p.read_text(encoding="utf-8").splitlines()
    keep = [lines[0]] + [ln for ln in lines[1:] if ln.split(",")[0] <= last]
    p.write_text("\n".join(keep) + "\n", encoding="utf-8")


# --- CL-1503: a stale comparator close is not a measured zero ------------------------------------------------

def test_cl1503_plant_a_frozen_comparator_close_is_not_a_zero_return():
    ds = _days(10)
    closes = {d: 100.0 * 1.01 ** i for i, d in enumerate(ds) if i <= 4}     # stops after ds[4]
    comp = S.leg_comparator_returns(ds, [closes])
    assert not any(d in comp for d in ds[5:]), comp
    assert all(d in comp for d in ds[1:5]), comp


def test_cl1503_twin_a_live_comparator_and_a_holiday_both_read():
    ds = _days(12)
    closes = {d: 100.0 * 1.01 ** i for i, d in enumerate(ds)}
    bars = [d for i, d in enumerate(ds) if i not in (5, 6, 7)]            # a closure: no bar and no close
    held = {d: v for d, v in closes.items() if d in bars}
    comp = S.leg_comparator_returns(bars, [held])
    assert sorted(comp) == bars[1:], comp
    # a leg that skips bars over a daily close still reads every one of its own intervals
    comp2 = S.leg_comparator_returns(bars, [closes])
    assert sorted(comp2) == bars[1:], comp2


def test_cl1503_plant_stale_dates_are_named_with_the_close_they_carried():
    ds = _days(8)
    closes = {d: 1.0 + i for i, d in enumerate(ds) if i <= 3}
    st = S.stale_comparator_dates(ds, [closes])
    assert st == {d: ds[3] for d in ds[4:]}, st
    assert S.stale_comparator_dates(ds, [{d: 1.0 + i for i, d in enumerate(ds)}]) == {}


def test_cl1503_plant_s1_1_refuses_a_window_whose_comparator_froze(tmp_path):
    ds = _estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1)    # two hold legs: the true excess is exactly 0
    _freeze_comparator_after(tmp_path, "X1.US", ds[40])
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.UNMEASURED and "S-B" in r.detail, r
    _, _, left, gaps, _ = M.s1_1_book(str(tmp_path), ds[-1])
    assert any("S-B" in x and "stale comparator" in x and "R-CL1503-1" in x for x in left), left
    assert all("S-B" in gaps.get(d, []) for d in ds[41:]), gaps


def test_cl1503_plant_s1_6_refuses_the_same_window(tmp_path):
    ds = _estate(tmp_path, equity_gbp=10000.0)
    _freeze_comparator_after(tmp_path, "X1.US", ds[40])
    r = M.read_continuation(str(tmp_path), ds[-1], C)
    assert r.state == M.UNMEASURED and "CL-1337" in r.detail, r


def test_cl1503_twin_a_whole_book_still_reads(tmp_path):
    ds = _estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state in (M.MET, M.NOT_MET), r
    _, _, left, gaps, _ = M.s1_1_book(str(tmp_path), ds[-1])
    assert gaps == {} and not any("stale" in x for x in left), (gaps, left)


# --- CL-1502: a dated record of the venue books' equity --------------------------------------------------------

def _record(root, rows):
    p = root / "data" / "tester" / "venue_equity.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))


def _snapshot_after(root, ds, days=5, equity=10000.0):
    later = (date.fromisoformat(ds[-1]) + timedelta(days=days)).isoformat()
    p = root / "data" / "tester" / "t2_status.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["as_of"] = later
    doc["framework"]["book"]["ibkr"]["reading"]["equity_gbp"] = equity
    p.write_text(json.dumps(doc), encoding="utf-8")
    return later


def test_cl1502_plant_s1_6_prices_the_window_at_the_equity_recorded_inside_it(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    later = _snapshot_after(tmp_path, ds, equity=50000.0)
    _record(tmp_path, [{"as_of": ds[30], "venue": "ibkr", "equity_gbp": 20000.0},
                       {"as_of": ds[-5], "venue": "ibkr", "equity_gbp": 12000.0},
                       {"as_of": later, "venue": "ibkr", "equity_gbp": 50000.0}])
    r = M.read_continuation(str(tmp_path), later, C)
    assert f"equity read {ds[-5]} from the dated record, inside the window" in r.detail, r
    assert "NOT the window's own capital" not in r.detail, r
    from adaptive_apex.testing.venue_equity_record import window_equity
    assert window_equity(str(tmp_path), ds[1], ds[-1])[:2] == (12000.0, ds[-5])


def test_cl1502_twin_no_record_inside_the_window_falls_back_and_says_so(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    later = _snapshot_after(tmp_path, ds)
    _record(tmp_path, [{"as_of": later, "venue": "ibkr", "equity_gbp": 10000.0}])
    r = M.read_continuation(str(tmp_path), later, C)
    assert "NOT the window's own capital" in r.detail and "no dated equity record covers" in r.detail, r


def test_cl1502_plant_an_unmeasured_venue_on_the_record_day_is_named_never_dropped(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    later = _snapshot_after(tmp_path, ds)
    _record(tmp_path, [{"as_of": ds[-3], "venue": "ibkr", "equity_gbp": 9000.0},
                       {"as_of": ds[-3], "venue": "kraken", "equity_gbp": None, "why": "capture stale"}])
    r = M.read_continuation(str(tmp_path), later, C)
    assert r.state == M.UNMEASURED and "kraken" in r.detail and "dated record" in r.detail, r


def test_cl1502_a_rerun_of_the_same_day_supersedes_and_both_rows_stay(tmp_path):
    from adaptive_apex.testing.venue_equity_record import RECORD_REL, record_book, window_equity
    book = {"ibkr": {"reading": {"state": "MEASURED", "equity_gbp": 100.0}},
            "kraken": {"reading": None, "why": "not SIZED"}}
    assert record_book(str(tmp_path), "2026-12-01", book) == 2
    book["ibkr"]["reading"]["equity_gbp"] = 150.0
    book["kraken"] = {"reading": {"state": "MEASURED", "equity_gbp": 50.0}}
    record_book(str(tmp_path), "2026-12-01", book)
    rows = [json.loads(x) for x in open(os.path.join(str(tmp_path), RECORD_REL), encoding="utf-8")]
    assert len(rows) == 4 and rows[1]["equity_gbp"] is None and rows[1]["why"] == "not SIZED", rows
    assert window_equity(str(tmp_path), "2026-11-01", "2026-12-31") == (200.0, "2026-12-01", "")


def test_cl1502_the_write_is_fail_open():
    from adaptive_apex.testing.venue_equity_record import record_book_guarded

    def broken(path, text):
        raise OSError("disk full")
    n, why = record_book_guarded("unused-root", "2026-12-01",
                                 {"ibkr": {"reading": {"equity_gbp": 1.0}}}, append=broken)
    assert n == 0 and "disk full" in why


def test_cl1502_t2_live_run_records_the_book_after_its_own_status():
    src = open(os.path.join(os.path.dirname(__file__), "..", "scripts", "t2_live_run.py"), encoding="utf-8").read()
    i_status, i_rec = src.find("_write_json(str(OUT)"), src.find("record_book_guarded(")
    assert i_status > 0 and i_rec > i_status, (i_status, i_rec)
