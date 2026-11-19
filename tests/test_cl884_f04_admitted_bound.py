"""CL-884 (F74, session A6, 2026-11-19): mc_f04_shape_map's I4 bound reads the rule
programme's ADMITTED intervals from `config/rule_programme.yaml`, not a hard-coded 1d.

CL-777 wave 3 admitted abnormal_fall_fx on fx 1d AND 8h (pre-registration d1ade388,
wiring 111def18). I4 held every non-intraday family to 1d, so the gate read 32 ruled
8h cells as a scope leak on every run. The twin (an admitted 8h fx cell) is RED on
HEAD's gate bytes; the plants (a refused interval, a wrong market) stay caught.
"""
from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f04_shape_map as m  # noqa: E402


def _run(monkeypatch, cells):
    """Run i4_scope over a two-symbol universe where `decide` applies only on `cells`."""
    from adaptive_apex.research import family_scope as fs
    u = {"fx": [{"symbol": "EURUSD.FOREX"}], "crypto": [{"symbol": "BTC-USD.CC"}]}

    def decide(family, sym, interval, data_date):
        return fs.Scope((sym, interval) in cells, "test")

    ctx = SimpleNamespace(decide=decide, pass_equities=set(), feed_last={})
    monkeypatch.setattr(m, "_scope_ctx", lambda: (u, ctx))
    monkeypatch.setattr(m.fs, "F04_FAMILIES", ("abnormal_fall_fx",))
    return m.i4_scope(None)


def test_the_oracle_reads_the_ruled_admission():
    adm = m._admitted_oracle()
    assert adm["abnormal_fall_fx"] == (("1d", "8h"), ("fx",))


def test_twin_an_admitted_8h_fx_cell_is_in_mechanism(monkeypatch):
    ok, out = _run(monkeypatch, {("EURUSD.FOREX", "1d"), ("EURUSD.FOREX", "8h")})
    assert ok, out["out_of_mechanism"]


@pytest.mark.parametrize("cell", [("EURUSD.FOREX", "4h"), ("EURUSD.FOREX", "15m"),
                                  ("BTC-USD.CC", "8h"), ("BTC-USD.CC", "1d")])
def test_plant_a_refused_interval_or_wrong_market_is_caught(monkeypatch, cell):
    ok, out = _run(monkeypatch, {cell})
    assert not ok and out["n_out_of_mechanism"] == 1, out
