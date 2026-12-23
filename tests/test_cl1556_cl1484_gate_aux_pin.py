"""F230 / CL-1556: the R-CL1484-1 gate (`scripts/mc_cl1484_withholding_basis.py`) reads every aux input
from the root it names (`--live`), never from the tree it sits in, and its plants read none.

The store leg's families come from the live registry, so an aux-fed US leg is possible; before this
row the leg's `_rule_signals` resolved aux against the hosting tree (in a worktree, the frozen
`artifacts/*_raw.csv` originals), which is CL-1016's mechanism. Each test builds a throwaway live root.
"""
from __future__ import annotations

import json
import pathlib

import pytest

import scripts.mc_cl1484_withholding_basis as G
import scripts.run_specifications as rs
from adaptive_apex.testing import t0_parity as T0
from adaptive_apex.testing import withholding as W


def _live_root(tmp_path: pathlib.Path, family: str) -> pathlib.Path:
    root = tmp_path / "live"
    (root / "data" / "tester").mkdir(parents=True)
    (root / "data" / "loop_state").mkdir(parents=True)
    (root / "data" / "cache").mkdir(parents=True)
    (root / "data" / "aux").mkdir(parents=True)
    row = {"strategy_id": "S-PLANT", "instrument": "PLANT.US", "family": family,
           "verified_on": "2020-01-01", "params": {}}
    (root / "data" / "tester" / "registry.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (root / "data" / "loop_state" / "bg_passes.jsonl").write_text("", encoding="utf-8")
    (root / "data" / "tester" / "t1_state.jsonl").write_text("", encoding="utf-8")
    return root


def _seen(monkeypatch):
    """Stub the leg's inputs and record, at the moment the leg is measured, where aux reads go."""
    seen = []
    rows = [(f"2020-01-{d:02d}", 100.0 + d, 100.0 + d) for d in range(1, 29)]
    monkeypatch.setattr(W, "_ohlcv_rows", lambda inst, cache: rows)
    monkeypatch.setattr(W, "for_step", lambda gross, *a, **k: (gross, {"state": "stub"}))
    monkeypatch.setattr("adaptive_apex.testing.averaged_position.forward_params", lambda s: {})

    def leg(family, params, gross, net, start_after):
        seen.append({"aux_paths": [str(p) for p in rs._aux_paths()], "aux_root": T0.AUX_ROOT})
        return {"ex_dates": 0, "flips_ex": 0, "bars": len(gross), "flips_all": 0, "drag": 0.0}

    monkeypatch.setattr(G, "measure_leg", leg)
    return seen


def _under(path: str, root: pathlib.Path) -> bool:
    return pathlib.Path(path).resolve().is_relative_to(root.resolve())


def test_plant_an_aux_fed_store_leg_reads_the_named_root_aux_not_the_hosting_tree(tmp_path, monkeypatch):
    """RED before CL-1556: the leg's aux paths resolved under this tree (G.REPO), not under `--live`."""
    root = _live_root(tmp_path, "volume_spike")
    seen = _seen(monkeypatch)
    out = G.store(root)
    assert len(seen) == 1
    assert all(_under(p, root) for p in seen[0]["aux_paths"]), seen[0]["aux_paths"]
    assert seen[0]["aux_root"] is not None and _under(seen[0]["aux_root"], root)
    # the record says which aux it read, and it is the named root's
    assert out.get("aux_root") == str(root)
    assert out.get("aux_paths") and all(_under(p, root) for p in out["aux_paths"])


def test_twin_a_price_leg_measures_as_before_and_the_aux_binding_is_restored(tmp_path, monkeypatch):
    root = _live_root(tmp_path, "breakout")
    before = ([str(p) for p in rs._aux_paths()], T0.AUX_ROOT)
    seen = _seen(monkeypatch)
    out = G.store(root)
    assert out["measured_m1"] == 1 and out["us_legs"] == 1 and out["unmeasured_m1"] == []
    assert len(seen) == 1
    assert ([str(p) for p in rs._aux_paths()], T0.AUX_ROOT) == before


def test_the_plants_read_no_aux_input_and_still_fire(monkeypatch):
    seen = []
    real = G._signals

    def spy(family, params, series):
        seen.append(T0.AUX_ROOT)
        return real(family, params, series)

    monkeypatch.setattr(G, "_signals", spy)
    before = T0.AUX_ROOT
    out = G.planted(1)
    assert out["P-FLIP_RED"] is True and out["T-NODIV_GREEN"] is True
    assert seen and all(r is not None and r != before for r in seen)
    assert T0.AUX_ROOT == before
