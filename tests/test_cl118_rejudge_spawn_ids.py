"""CL-118 (2026-10-07): the counterfactual re-judge names each spawn by its
cell, so identical inputs give identical ids in any interpreter, and hands its
rows back in the cells' order. Research: research/R-CL118-rejudge-spawn-ids.md;
gate: scripts/mc_cl118_rejudge_ids.py."""

from __future__ import annotations

import ast
import json
import os
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import counterfactual_cost_rejudge as cr                    # noqa: E402
from adaptive_apex.research import pool_witness as pw       # noqa: E402

CELL = ("BTC-USD.CC", "faber_sma", "1d")
TAG = "2026-10-07/rt20"


def test_the_id_names_the_cell_and_the_tag():
    assert cr.spawn_id(TAG, CELL) == "CF-2026-10-07/rt20-BTC-USD.CC|faber_sma|1d"
    assert cr.spawn_id(TAG, list(CELL)) == cr.spawn_id(TAG, CELL)


def test_the_same_cell_gets_the_same_id_in_interpreters_with_different_hash_salts():
    code = ("import sys; sys.path[:0]=[sys.argv[1], sys.argv[1]+'/scripts'];"
            "import counterfactual_cost_rejudge as cr;"
            "print(cr.spawn_id('t', ('BTC-USD.CC','faber_sma','1d')),"
            " hash(('BTC-USD.CC','faber_sma','1d')))")
    out = []
    for seed in ("7", "11"):
        p = subprocess.run([sys.executable, "-c", code, str(REPO)], capture_output=True,
                           text=True, env=dict(os.environ, PYTHONHASHSEED=seed), timeout=300)
        assert p.returncode == 0, p.stderr[-400:]
        out.append(p.stdout.split())
    assert out[0][0] == out[1][0]                     # the id holds
    assert out[0][1] != out[1][1]                     # the salt really differed: not vacuous


@pytest.mark.parametrize("bad", [("A|B", "faber_sma", "1d"), ("BTC.CC", "faber_sma"),
                                 ("BTC.CC", " ", "1d"), ("BTC.CC", "faber_sma", "1d", "x")])
def test_a_cell_that_cannot_be_named_injectively_is_refused(bad):
    with pytest.raises(ValueError):
        cr.spawn_id(TAG, bad)


def test_every_id_the_run_writes_still_carries_the_pool_witness_marker():
    sid = cr.spawn_id(TAG, CELL)
    for tid in (sid, f"BG-{sid}", f"{sid}R"):
        assert pw.is_run_row(json.dumps({"trial_id": tid}))


def test_spawn_and_respawn_ids_are_distinct_over_the_real_population():
    import loop_background as lb
    cells = cr.candidate_cells(20.0, lb.EFFECTS)
    assert len(cells) > 100                           # the population is real, not empty
    ids = [cr.spawn_id(TAG, c) for c in cells]
    allids = ids + [f"{s}R" for s in ids]
    assert len(set(allids)) == len(allids)


def test_the_runner_names_spawns_by_spawn_id_and_hands_rows_back_in_order():
    src = (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    judged = src.split("def _one_cell_judged(cell)")[1].split("\ndef ")[0]
    assert "sid = spawn_id(tag, cell)" in judged
    calls = [n.func for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)]
    names = {getattr(f, "id", "") for f in calls} | {getattr(f, "attr", "") for f in calls}
    assert "hash" not in names                        # no salted builtin anywhere in the runner
    assert "imap_unordered" not in names              # rows come back in the cells' order
    assert "pool.imap(_one_cell, cells, chunksize=1)" in src


def test_the_gate_declares_r24_and_its_record_is_green_with_every_plant_red():
    tree = ast.parse((REPO / "scripts" / "mc_cl118_rejudge_ids.py").read_text(encoding="utf-8"))
    decl = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(getattr(t, "id", "") == "R24" for t in n.targets))
    assert decl["red"] and decl["green"] and decl["same_path"]
    assert decl["seeds"]["fixed"] and decl["seeds"]["fresh"]
    rec = json.loads((REPO / "artifacts" / "mc_cl118_rejudge_ids.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "GREEN"
    assert rec["plants_red"] and all(rec["plants_red"].values())
    assert len(rec["plants_red"]) == len(decl["red"])
    assert rec["e2e"]["rows_byte_identical"] is True
