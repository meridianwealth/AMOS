"""CL-490 (F16, R-CL490-1, ledger addendum 1029): T0's parity verdict covers
every recorded signal, not only the last 30 bars.

Research `research/R-CL490-whole-window-parity.md`; gate
`scripts/mc_cl490_whole_window.py`.
"""
from __future__ import annotations

import json
import pathlib
import sys
from datetime import date, timedelta

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import t0_parity   # noqa: E402

SID = "S-OLD"


def _series(n):
    return [((date(2020, 1, 1) + timedelta(days=i)).isoformat(), 100.0 + i)
            for i in range(n)]


def _plant_old_record(parity: pathlib.Path, d: str):
    """A recorded signal of 0 on an old date. buy_and_hold recomputes 1 on
    every bar, so this is a flip on that date and on no other."""
    parity.parent.mkdir(parents=True, exist_ok=True)
    parity.write_text(json.dumps({
        "strategy_id": SID, "data_date": d, "signal": 0, "spec_hash": "h",
        "verdict": "PARITY_OK", "flips": [], "checked_on": d}) + "\n",
        encoding="utf-8")


def _run(tmp, s, **kw):
    return t0_parity.run_parity(tmp / "p.jsonl", tmp / "f.jsonl",
                                strategy_id=SID, family="buy_and_hold",
                                instrument="X", params={}, spec_hash="h",
                                series=s, lessons_path=tmp / "l.jsonl",
                                run_on=s[-1][0], **kw)


def test_the_scope_is_every_recorded_by_r_cl490_2():
    """~~Built and NOT adopted (addendum 1050)~~ — ADOPTED by R-CL490-2
    (RULED by Hussain, "yes", ledger addendum 1052): every recorded signal,
    with the print domain declared at 5 bp of price or finer."""
    assert t0_parity.VERDICT_SCOPE == "every_recorded"
    assert t0_parity.VERDICT_SCOPES == ("every_recorded", "window")
    assert t0_parity.VERDICT_DOMAIN_MAX_TICK_BP == 5.0


@pytest.fixture
def every_recorded(monkeypatch):
    monkeypatch.setattr(t0_parity, "VERDICT_SCOPE", "every_recorded")


def test_an_old_flip_reaches_the_verdict(tmp_path, every_recorded):
    s = _series(400)
    old = s[300][0]                       # 99 bars before the newest
    _plant_old_record(tmp_path / "p.jsonl", old)
    r = _run(tmp_path, s)
    assert r["verdict"] == "DEFECT_DATA_REVISION"
    assert r["flips"] == [{"date": old, "recorded": 0, "recomputed": 1}]


def test_the_window_misses_the_same_flip(tmp_path, monkeypatch):
    monkeypatch.setattr(t0_parity, "VERDICT_SCOPE", "window")
    s = _series(400)
    _plant_old_record(tmp_path / "p.jsonl", s[300][0])
    assert _run(tmp_path, s)["verdict"] == "PARITY_OK"


def test_an_old_flip_does_not_age_out(tmp_path, every_recorded):
    s = _series(400)
    _plant_old_record(tmp_path / "p.jsonl", s[300][0])
    for n in (400, 420, 460, 520):
        assert _run(tmp_path, _series(n))["verdict"] == "DEFECT_DATA_REVISION"


def test_an_old_flip_files_one_lesson_with_the_scope_named(tmp_path, every_recorded):
    s = _series(400)
    old = s[300][0]
    _plant_old_record(tmp_path / "p.jsonl", old)
    _run(tmp_path, s)
    _run(tmp_path, _series(401))
    rows = [json.loads(l) for l in (tmp_path / "l.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    real = [r for r in rows if r.get("kind") == "REAL"]
    assert [r["lesson_id"] for r in real] == [f"T0-PARITY-{SID}-{old}"]
    assert "recorded signal(s) checked" in real[0]["statement"]


def test_a_clean_record_reads_parity_ok(tmp_path, every_recorded):
    s = _series(400)
    for n in (380, 390, 400):
        assert _run(tmp_path, _series(n))["verdict"] == "PARITY_OK"


def test_a_recorded_date_the_series_no_longer_carries_is_not_a_flip(tmp_path, every_recorded):
    s = _series(400)
    _plant_old_record(tmp_path / "p.jsonl", "1999-01-01")
    assert _run(tmp_path, s)["verdict"] == "PARITY_OK"


def test_an_unknown_scope_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(t0_parity, "VERDICT_SCOPE", "some")
    with pytest.raises(t0_parity.ParityDefect):
        _run(tmp_path, _series(300))


def test_the_window_basis_is_struck_in_place():
    src = (REPO / "adaptive_apex" / "testing" / "t0_parity.py").read_text(encoding="utf-8")
    assert "~~R1 — chosen a priori: vendor restatements land" in src
    assert "addendum 1029" in src and "addendum 1052" in src


def test_every_row_carries_the_declared_domain(tmp_path):
    r = _run(tmp_path, _series(400))
    assert r["domain"]["in_domain"] is True
    assert r["domain"]["max_tick_bp"] == 5.0
    assert r["domain"]["basis"] == "R-CL490-2, ledger addendum 1052"
    row = json.loads((tmp_path / "p.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["domain"] == r["domain"]


def test_a_coarse_print_is_named_outside_the_domain(tmp_path):
    # two decimals at a price near 1: one tick is about 100 bp of price
    s = [((date(2020, 1, 1) + timedelta(days=i)).isoformat(),
          round(1.0 + 0.01 * (i % 7), 2)) for i in range(400)]
    r = _run(tmp_path, s)
    assert r["domain"]["in_domain"] is False
    assert r["domain"]["tick_bp"] > 5.0


def test_the_domain_is_read_at_the_window_low():
    s = [("d%04d" % i, 1000.0 - i * 2.4) for i in range(400)]   # falls to 41.6
    d = t0_parity.verdict_domain(s)
    assert d["tick_bp"] == round((10.0 ** -d["decimals"]) / min(v for _, v in s[-250:]) * 1e4, 4)


def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_cl490_whole_window.py"))
    assert r24.conforms(decl) == []


def test_the_gate_reads_green_on_a_small_run():
    import scripts.mc_cl490_whole_window as g
    res = g.run_seed(5, 1, 3)
    inv = g.invariants(res)
    assert inv["J1"] and inv["J2"], res
