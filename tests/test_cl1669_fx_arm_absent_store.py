"""F22 / CL-1669 — the F22 gate's FX arm read RED, not "cannot evaluate", in
any tree without the live store `data/prospecting/targeting_table.json`: an
ABSENT input read as the CL-156 regression the arm exists to catch, and a real
CL-156 regression in such a tree read the same RED.

Plants and twins, written before the fix and seen on HEAD 09615b45
(research/R-CL1669-fx-arm-absent-store.md, its Plant-first section). Every
test points `scripts.loop_background.REPO` at a temporary estate, so none of
them reads or writes the live store.

  RED plant 1   no store, healthy code: the arm must not read RED, and must
                name the live leg as not evaluated with the absent path.
  RED plant 2   no store, the CL-156 regression planted (an fx failure wipes
                the whole map): the arm must still read RED, from a world it
                builds itself, so the absent store hides nothing.
  GREEN twin 1  store present, healthy code: GREEN, both legs judged.
  RED twin 2    store present, the CL-156 regression planted: RED.
  RED plant 3   store present but the loader breaks (the 2026-10 `ROOT`
                NameError's shape): an `__error__` with the input PRESENT is a
                fault, never "absent" — RED.
  plant 4       the arm's own fixture cannot be built: the gate exits
                `release_gates.HARNESS_ERROR_RC` (read ERROR, still failing).
"""
from __future__ import annotations

import json
import pathlib
import shutil

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]

ROWS = [{"instrument": "SONY.US", "venue": "ibkr", "asset_class": "equity"},
        {"instrument": "ETH-USD", "venue": "kraken", "asset_class": "crypto"},
        {"instrument": "AAPL.US", "venue": "ibkr", "asset_class": "equity"}]


@pytest.fixture
def gate():
    import scripts.mc_f22_harness_hygiene as G
    return G


@pytest.fixture
def lb():
    import scripts.loop_background as lb
    real = lb.REPO
    lb._COST_BLOCKS.clear()
    yield lb
    lb.REPO = real
    lb._COST_BLOCKS.clear()


def _estate(tmp_path, with_store):
    root = tmp_path / "estate"
    (root / "config").mkdir(parents=True)
    shutil.copy(REPO / "config" / "instrument_universe.yaml",
                root / "config" / "instrument_universe.yaml")
    if with_store:
        (root / "data" / "prospecting").mkdir(parents=True)
        (root / "data" / "prospecting" / "targeting_table.json").write_text(
            json.dumps({"rows": ROWS}), encoding="utf-8")
    return root


def _plant_cl156(monkeypatch, lb):
    """The original whole-map except: an fx failure costs every block."""
    real = lb.cost_blocks_for

    def regressed(as_of):
        b = real(as_of)
        if "__fx_error__" in b:
            return {"__error__": {"reason": "planted CL-156: fx failure wiped the map"}}
        return b
    monkeypatch.setattr(lb, "cost_blocks_for", regressed)


def test_absent_store_healthy_code_is_not_red(gate, lb, tmp_path):
    lb.REPO = _estate(tmp_path, with_store=False)
    r = gate.arm_fx()
    assert r["state"] == "GREEN", r
    live = r["legs"]["live"]
    assert live["state"] == "NOT_EVALUATED"
    assert "targeting_table.json" in live["reason"]
    assert r["legs"]["fixture"]["state"] == "GREEN"
    assert "NOT EVALUATED" in r["note"]


def test_absent_store_cl156_regression_still_red(gate, lb, tmp_path, monkeypatch):
    lb.REPO = _estate(tmp_path, with_store=False)
    _plant_cl156(monkeypatch, lb)
    r = gate.arm_fx()
    assert r["state"] == "RED", r
    assert r["legs"]["fixture"]["state"] == "RED"
    assert r["legs"]["live"]["state"] == "NOT_EVALUATED"


def test_present_store_healthy_code_green_both_legs(gate, lb, tmp_path):
    lb.REPO = _estate(tmp_path, with_store=True)
    r = gate.arm_fx()
    assert r["state"] == "GREEN", r
    assert r["legs"]["live"]["state"] == "GREEN"
    assert r["legs"]["fixture"]["state"] == "GREEN"
    assert r["plants_run"] == 6 and r["plants_red"] == 6


def test_present_store_cl156_regression_red(gate, lb, tmp_path, monkeypatch):
    lb.REPO = _estate(tmp_path, with_store=True)
    _plant_cl156(monkeypatch, lb)
    r = gate.arm_fx()
    assert r["state"] == "RED"
    assert r["legs"]["live"]["state"] == "RED"


def test_present_store_broken_loader_is_red_not_absent(gate, lb, tmp_path, monkeypatch):
    lb.REPO = _estate(tmp_path, with_store=True)
    monkeypatch.setattr(lb, "cost_blocks_for",
                        lambda as_of: {"__error__": {"reason": "NameError: name 'ROOT' is not defined"}})
    r = gate.arm_fx()
    assert r["state"] == "RED"
    assert r["legs"]["live"]["state"] == "RED"
    assert "NameError" in r["legs"]["live"]["reason"]


def test_fixture_unbuildable_exits_harness_error(gate, lb, tmp_path, monkeypatch, capsys):
    from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
    lb.REPO = _estate(tmp_path, with_store=False)
    (lb.REPO / "config" / "instrument_universe.yaml").unlink()
    rc = gate.main(["--arms", "FX"])
    assert rc == HARNESS_ERROR_RC
    assert "HARNESS ERROR" in capsys.readouterr().out
