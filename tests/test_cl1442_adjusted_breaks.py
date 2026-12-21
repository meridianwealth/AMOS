"""F70 / CL-1442, PROVISIONAL on R-CL1442-1 (a), O2''(a)
(research/R-CL1442-1-adjusted-split-break.md, READY; results 88ad8f68).

The vendor's ADJUSTED daily series can carry the split it is adjusted for
(TECH.US before 2022-11-30 at x16). Before this build `split_adjustment`
consulted nothing for a daily read on the adjusted close, so the break reached
every reader as a one-day return. The cut is SERVED only behind the
PROVISIONAL switch `adjusted_breaks.CUT_SERVED`, OFF (serving it reds
`mc_f70_data_acts.py` S5, a 46.3 item); OFF, the break is declared. Plants
(RED on the base 0a002ec7, where the module is absent) and twins (GREEN here),
on the three covered readers: `get_daily`'s
`_split_adjusted`, `series/adjusted_source.resolve` and the intraday split
witness `split_records.adjusted_daily_witness`."""
import json
import math
import random
from datetime import date, timedelta

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.series import adjusted_breaks as ab
from adaptive_apex.series import adjusted_source as A

SYM, STEM = "PLANT.US", "PLANT_US"
D = 200            # the record's bar


def _days(n):
    d, out = date(2021, 1, 4), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _series(*, before=1.0, genuine=0.0, n=260, seed=7, sd=0.01):
    """An adjusted daily series; bars before D multiplied by `before` (the
    vendor's left-in jump), and a genuine log move `genuine` on D."""
    days, rng, p, out = _days(n), random.Random(seed), 100.0, []
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0, sd))
        if k == D:
            p *= math.exp(genuine)
        out.append((d, p))
    return [(d, v * (before if k < D else 1.0)) for k, (d, v) in enumerate(out)]


@pytest.fixture
def served(monkeypatch):
    """The PROVISIONAL switch on: the cut is served (the arm the gates scored)."""
    monkeypatch.setattr(ab, "CUT_SERVED", True)


def _cache(tmp, monkeypatch, series, *, ratio="4.000000/1.000000", intraday=None,
           suffix="_daily.csv"):
    monkeypatch.setattr(md, "CACHE", tmp)
    (tmp / "splits").mkdir(exist_ok=True)
    (tmp / "splits" / f"{STEM}_splits.csv").write_text(
        f"date,split\n{series[D][0]},{ratio}\n", encoding="utf-8")
    if suffix == "_daily.csv":
        (tmp / f"{STEM}_daily.csv").write_text(
            "date,value\n" + "".join(f"{d},{v}\n" for d, v in series), encoding="utf-8")
        (tmp / f"{STEM}_daily.provenance.json").write_text(
            json.dumps({"symbol": SYM, "field": "adjusted_close"}), encoding="utf-8")
    else:
        (tmp / f"{STEM}_ohlcv.csv").write_text(
            "date,open,high,low,close,adjusted_close,volume\n"
            + "".join(f"{d},{v},{v},{v},{v},{v},1000\n" for d, v in series), encoding="utf-8")
        (tmp / f"{STEM}_ohlcv.provenance.json").write_text(
            json.dumps({"symbol": SYM}), encoding="utf-8")
    if intraday:
        (tmp / f"{STEM}_1h.csv").write_text(
            "date,value\n" + "".join(f"{d} 19:30,{v}\n" for d, v in intraday), encoding="utf-8")


def _jump(rows):
    return abs(math.log(rows[D][1] / rows[D - 1][1])) if len(rows) > D else None


# ------------------------------------------------------------------ plants --

def test_plant_ratio_break_is_cut_on_the_get_daily_path(tmp_path, monkeypatch, served):
    s = _series(before=4.0)                       # 4:1 left inside the adjusted series
    _cache(tmp_path, monkeypatch, s)
    assert md.split_adjustment(SYM, s) is None    # seed 739539's contract stands
    served = md._split_adjusted(SYM, s)
    assert served[0][0] == s[D][0] and len(served) == len(s) - D


def test_plant_tech_x16_is_cut_and_confirmed_by_the_intraday(tmp_path, monkeypatch, served):
    s = _series(before=16.0)                      # TECH's shape: the split written twice
    raw = [(d, v * (4.0 if k < D else 1.0)) for k, (d, v) in enumerate(_series())]
    _cache(tmp_path, monkeypatch, s, intraday=raw[D - 70:], suffix="_ohlcv.csv")
    r = A.resolve(STEM, tmp_path)
    assert r.breaks["state"] == "CUT" and r.breaks["served_from"] == s[D][0]
    assert [(b["state"], b["by"]) for b in r.breaks["breaks"]] == [("CONFIRMED", "intraday")]
    assert r.rows[0][0] == s[D][0]
    assert "CL-1442" in r.reason and r.as_record()["breaks"]["withheld"] == D


def test_plant_the_intraday_witness_is_the_daily_as_served(tmp_path, monkeypatch, served):
    s = _series(before=4.0)
    _cache(tmp_path, monkeypatch, s)
    w = sr.adjusted_daily_witness(SYM, [(s[-1][0] + " 13:30", 1.0)])
    assert min(w) == s[D][0] and len(w) == len(s) - D


def test_plant_an_unreferenced_break_is_cut_under_arm_a(tmp_path, monkeypatch, served):
    s = _series(before=math.exp(0.3))            # 8 sd and more, matches no ratio
    _cache(tmp_path, monkeypatch, s)
    r = A.resolve(STEM, tmp_path)
    assert [b["state"] for b in r.breaks["breaks"]] == ["UNREFERENCED"]
    assert r.rows[0][0] == s[D][0]


# ------------------------------------------------------------------- twins --

def test_twin_a_genuine_move_the_intraday_refutes_is_served_whole(tmp_path, monkeypatch, served):
    s = _series(genuine=math.log(0.5))           # a real -50% day on the split's date
    raw = [(d, v * (4.0 if k < D else 1.0)) for k, (d, v) in enumerate(s)]
    _cache(tmp_path, monkeypatch, s, intraday=raw[D - 70:])
    r = A.resolve(STEM, tmp_path)
    assert r.breaks["state"] == "CLEAN"
    assert [(b["state"], b["by"]) for b in r.breaks["breaks"]] == [("REFUTED", "intraday")]
    assert r.rows == s and md._split_adjusted(SYM, s) == s


def test_twin_a_correct_adjusted_series_is_served_whole_and_says_nothing(tmp_path, monkeypatch, served):
    s = _series()
    _cache(tmp_path, monkeypatch, s)
    r = A.resolve(STEM, tmp_path)
    assert r.breaks is None and "breaks" not in r.as_record() and r.rows == s
    assert md._split_adjusted(SYM, s) == s
    assert sr.adjusted_daily_witness(SYM, [(s[-1][0] + " 13:30", 1.0)]) == dict(s)


def test_twin_a_flat_series_reads_on_the_floor_without_raising(tmp_path, monkeypatch, served):
    s = [(d, 10.0) for d in _days(260)]
    _cache(tmp_path, monkeypatch, s)
    assert md._split_adjusted(SYM, s) == s


def test_twin_a_non_equity_is_never_read(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    s = _series(before=4.0)
    assert sr.adjusted_break_reading("BTC-USD.CC", s) is None
    assert md._split_adjusted("BTC-USD.CC", s) == s


def test_twin_an_intraday_series_is_never_cut(tmp_path, monkeypatch):
    s = [(d + " 13:30", v) for d, v in _series(before=4.0)]
    _cache(tmp_path, monkeypatch, [(d[:10], v) for d, v in s])
    assert sr.adjusted_break_reading(SYM, s) is None


def test_twin_a_close_read_is_left_to_split_adjust(tmp_path, monkeypatch):
    """A non-US daily read on `close` is split_adjust's (CL-1114 L1), never cut here."""
    s = _series(before=4.0)
    assert md._adjusted_cut("PLANT.PA", s, "close") == s


# ------------------------------------------- the PROVISIONAL switch, OFF --

def test_plant_off_the_break_is_declared_on_the_record(tmp_path, monkeypatch):
    """OFF (the default until S5's criterion is ruled under 46.3): the break is
    still read and the record says so, so a reader can see what it stood on."""
    assert ab.CUT_SERVED is False
    s = _series(before=4.0)
    _cache(tmp_path, monkeypatch, s)
    r = A.resolve(STEM, tmp_path)
    assert r.breaks["state"] == "CUT" and r.breaks["served_cut"] is False
    assert "DECLARED" in r.reason


def test_twin_off_every_covered_reader_serves_the_series_as_read(tmp_path, monkeypatch):
    s = _series(before=4.0)
    _cache(tmp_path, monkeypatch, s)
    assert A.resolve(STEM, tmp_path).rows == s
    assert md._split_adjusted(SYM, s) == s
    assert sr.adjusted_daily_witness(SYM, [(s[-1][0] + " 13:30", 1.0)]) == dict(s)


@pytest.mark.parametrize("name", ["NOISE_K", "SIGMA_BARS", "RESID_K", "NOISE_MIN_LOG",
                                  "WITNESS_TOL", "WITNESS_MIN_LOG"])
def test_the_constants_are_split_adjusts_imported_never_copied(name):
    from adaptive_apex.series import adjusted_breaks as ab
    from adaptive_apex.series import split_adjust as sa
    assert getattr(ab, name) is getattr(sa, name)
