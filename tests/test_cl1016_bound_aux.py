"""F230 / CL-1016: a measurement that names a root reads THAT root's aux.

The R-CL880-1 gate's live leg and its step-1 record ran in a worktree; the
rules' `run_specifications.load_aux()` resolved against the hosting tree,
whose aux is the frozen `artifacts/*_raw.csv` (last rows 2026-08-24/25),
while the rows and series came from `--live`. `t0_parity.bound_aux(root)`
binds every aux read to `root` for its duration and restores the tree's own.

RED plants (fail at 83265cea, before the seam): the seam reads the named
root's file; the gate's live leg and round-4 leg, and the step-1 measure
script, see the named root's aux while they walk. GREEN twins: without the
seam the hosting tree's aux is what is read; the seam restores everything,
raise or not.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.testing import t0_parity as t0  # noqa: E402

MARK = 123456.0     # a hash-rate no real aux file carries


def _root(tmp_path: pathlib.Path) -> pathlib.Path:
    """A live root whose data/aux carries one planted hash-rate value."""
    aux = tmp_path / "live" / "data" / "aux"
    aux.mkdir(parents=True)
    (aux / "onchain_series.csv").write_text(f"date,hash-rate\n2026-11-30,{MARK}\n", encoding="utf-8")
    return tmp_path / "live"


def _seen():
    return (rs.load_aux().get("hash-rate") or {}).get("2026-11-30")


# --------------------------------------------------------------- the seam itself

def test_cl1016_plant_bound_aux_reads_the_named_roots_aux(tmp_path):
    root = _root(tmp_path)
    with t0.bound_aux(root) as r:
        assert r == str(root)
        assert _seen() == MARK
        assert t0.AUX_ROOT == str(root)


def test_cl1016_twin_without_the_seam_the_hosting_tree_is_read(tmp_path):
    _root(tmp_path)
    assert _seen() != MARK
    assert all(str(p).startswith(str(rs.REPO)) for p in rs._aux_paths())


def test_cl1016_bound_aux_restores_everything_when_the_body_raises(tmp_path):
    root = _root(tmp_path)
    before = (t0.AUX_ROOT, rs._aux_paths, rs._AUX, rs._AUX_STAMP)
    with pytest.raises(RuntimeError):
        with t0.bound_aux(root):
            assert _seen() == MARK
            raise RuntimeError("body")
    assert (t0.AUX_ROOT, rs._aux_paths, rs._AUX, rs._AUX_STAMP) == before
    assert _seen() != MARK


# --------------------------------------------------------------- the consumers

def _gate_world(tmp_path, monkeypatch, record_cells):
    import scripts.mc_rcl880_1_reading_and_walk as G
    seen = []
    row = {"strategy_id": "S1", "instrument": "X.US", "family": "aux_extreme",
           "data": {"consumed": {"last": "2026-01-02"}}}
    series = [(f"2026-01-{d:02d}", 1.0 + d) for d in range(1, 6)]

    def follow(v, ser):
        seen.append(_seen())
        return {"strategy_id": v["strategy_id"], "instrument": v["instrument"], "family": v["family"],
                "forward": [["2026-01-03", 0.5]], "reason": None}

    monkeypatch.setattr(G.FS, "STORES", ())
    monkeypatch.setattr(G.FS, "verdicts_of_record", lambda rows: [row])
    monkeypatch.setattr(G.FS, "cached_daily", lambda root, sym, as_of: series)
    monkeypatch.setattr(G.FS, "follow", follow)
    rec = tmp_path / "record.json"
    rec.write_text(json.dumps({"cells": record_cells, "cells_total": len(record_cells)}), encoding="utf-8")
    return G, seen, rec


def test_cl1016_plant_the_gates_live_leg_walks_on_the_live_roots_aux(tmp_path, monkeypatch):
    root = _root(tmp_path)
    G, seen, rec = _gate_world(tmp_path, monkeypatch, [
        {"strategy_id": "S1", "instrument": "X.US", "family": "aux_extreme", "forward": [["2026-01-03", 9.0]]}])
    G.live(root, "2026-11-29", str(rec))
    assert seen and all(s == MARK for s in seen), seen
    assert _seen() != MARK                              # restored after the leg


def test_cl1016_plant_round4_rewalks_aux_cells_on_live_aux_and_counts_the_move(tmp_path, monkeypatch):
    root = _root(tmp_path)
    G, seen, rec = _gate_world(tmp_path, monkeypatch, [
        {"strategy_id": "S1", "instrument": "X.US", "family": "aux_extreme", "forward": [["2026-01-03", 9.0]]},
        {"strategy_id": "P1", "instrument": "Y.US", "family": "rsi2_trend", "forward": [["2026-01-03", 1.0]]}])
    out = tmp_path / "corrected.json"
    res = G.live_aux(root, "2026-11-29", str(rec), str(out))
    assert seen and all(s == MARK for s in seen), seen
    f = res["families"]["aux_extreme"]
    assert f["AUX_MOVED"] == 1 and f["EQUAL"] == 1 and f["WINDOW_DIFFERS"] == 0
    assert "rsi2_trend" not in res["families"]          # price cells are carried, not re-walked
    cells = json.loads(out.read_text(encoding="utf-8"))["cells"]
    assert [c["forward"] for c in cells] == [[["2026-01-03", 0.5]], [["2026-01-03", 1.0]]]
    assert res["aux_families_adopting_window"] == ["aux_extreme"]


def test_cl1016_plant_the_step1_measure_builds_its_record_on_the_live_roots_aux(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO / "research"))
    import measure_rcl880_1_options as M
    root = _root(tmp_path)
    seen = []

    class Stop(Exception):
        pass

    def build(r, *, as_of, run_on):
        seen.append(_seen())
        raise Stop()

    monkeypatch.setattr(M.FS, "build_record", build)
    with pytest.raises(Stop):
        M.main(["--live", str(root), "--as-of", "2026-11-29", "--record-out", str(tmp_path / "r.json")])
    assert seen == [MARK]
    assert _seen() != MARK
