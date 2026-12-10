"""F101 / CL-1384: the CL-1039 gate (`scripts/mc_cl1039_flat_replay.py`) reaches
the forward leg through the REAL `t1_paper.step_paper` and declares itself
hermetic ("Nothing in the estate is read or written"), but ran with
`t0_parity.AUX_ROOT` left at None, the tree the rules live in. The census
(`tests/test_cl699_hermetic_aux.py`) turned red on it and failed every peer
close whose selection reached it.

The RED plant: every forward call the gate makes must run under
`t0_parity.hermetic_aux` (the root an empty `aux_hermetic_` directory). On
HEAD 0b5f87d4 the root is None at each call.

The GREEN twin, same path: the gate's verdict beside a planted estate root
(a contract-valid cross-asset panel, built as `test_cl699_hermetic_aux.py`
builds it) equals its verdict beside an empty root. It holds before and after
the fix, because the gate's one family (breakout) reads no aux input; the pin
makes that hold by mechanism, not by the family's choice.
"""
from __future__ import annotations

import json
import os

import pytest

import scripts.mc_cl1039_flat_replay as gate
import scripts.run_specifications as rs
from adaptive_apex.runtime import cross_asset_panel as cap
from adaptive_apex.testing import t0_parity as t0
from adaptive_apex.testing import t1_paper


@pytest.fixture(autouse=True)
def _aux_store_restored(monkeypatch):
    monkeypatch.setattr(rs, "_AUX", {})
    monkeypatch.setattr(rs, "_AUX_STAMP", ())
    rs._VRP_CACHE.clear()
    yield
    rs._VRP_CACHE.clear()


def _estate_root(tmp_path) -> str:
    rows = cap.frozen_history()
    doc = cap.document(rows, built_through=max(rows),
                       sources={"planted": "F101 / CL-1384 test"})
    d = tmp_path / "estate" / "data" / "loop_state"
    d.mkdir(parents=True)
    (d / "cross_asset_panel.json").write_text(json.dumps(doc), encoding="utf-8")
    return str(tmp_path / "estate")


def test_cl1384_plant_every_forward_call_runs_inside_the_hermetic_seam(monkeypatch):
    seen = []
    real = t1_paper.step_paper

    def spy(*a, **k):
        seen.append(t0.AUX_ROOT)
        return real(*a, **k)

    monkeypatch.setattr(t1_paper, "step_paper", spy)
    gate.run_seed(1039, 3, None)
    assert seen, "the gate made no forward call"
    bad = [r for r in seen
           if r is None or not os.path.basename(r).startswith("aux_hermetic_")]
    assert bad == [], f"forward calls outside t0_parity.hermetic_aux: roots {bad[:3]}"
    assert t0.AUX_ROOT is None, "the seam did not restore the root"


def test_cl1384_twin_the_verdict_beside_a_planted_estate_equals_the_empty_root(tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(t0, "AUX_ROOT", str(empty))
    bare = gate.run_seed(1039, 6, None)
    monkeypatch.setattr(t0, "AUX_ROOT", _estate_root(tmp_path))
    beside = gate.run_seed(1039, 6, None)
    assert bare["with_fill"] > 0
    assert beside == bare
