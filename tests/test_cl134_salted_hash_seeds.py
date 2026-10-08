"""CL-134 (cluster F37-SALTED-HASH-SEEDS): the two harness seed sites draw the
same streams in every interpreter, and the estate-wide guard sees every builtin
hash() call.

Each cross-interpreter test also asserts the OLD rule differed across the same
two interpreters, so a pass cannot come from two interpreters that happened to
share a salt.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import salted_hash_scan as sc  # noqa: E402
from adaptive_apex.research.design_sims import remediation_authority_sim as ras  # noqa: E402

DECAY = REPO / "scripts" / "mc_decay_predictors.py"
SIM = REPO / "adaptive_apex" / "research" / "design_sims" / "remediation_authority_sim.py"
NEW_STORE = REPO / "data" / "plants" / "decay_predictors_cl134_20261008.jsonl"


def _in_child(code: str, hash_seed: int) -> str:
    env = dict(os.environ, PYTHONHASHSEED=str(hash_seed), PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert p.returncode == 0, p.stderr[-2000:]
    return p.stdout.strip()


_DECAY_CHILD = (
    "import sys, json; sys.path.insert(0, '.')\n"
    "import numpy as np\n"
    "from scripts.mc_decay_predictors import cell_seed_entropy\n"
    "cells = [('PLANT-HTSH.US', 'breakout'), ('PLANT-TFQS.US', 'ts_momentum')]\n"
    "new = [list(np.random.default_rng(cell_seed_entropy(s, f, 20261002)).random(3)) for s, f in cells]\n"
    "old = [list(np.random.default_rng([20261002, hash(s) % 10 ** 6, len(f)]).random(3)) for s, f in cells]\n"
    "print(json.dumps({'new': new, 'old': old}))\n")


def test_the_decay_cell_seed_is_the_same_in_two_interpreters_and_the_old_one_was_not():
    a = json.loads(_in_child(_DECAY_CHILD, 1))
    b = json.loads(_in_child(_DECAY_CHILD, 2))
    assert a["old"] != b["old"], "the two interpreters shared a salt: the test proves nothing"
    assert a["new"] == b["new"]


_SIM_CHILD = (
    "import sys, json, random; sys.path.insert(0, '.')\n"
    "from adaptive_apex.research.design_sims import remediation_authority_sim as r\n"
    "new = [sorted((f'{c}{t}', v) for (c, t), v in r.build_world(r.BASE_SEED + s * 7919)[1].items()) for s in range(20)]\n"
    "old = [random.Random(hash(('types', r.BASE_SEED + s * 7919)) & 0xffffffff).random() for s in range(20)]\n"
    "print(json.dumps({'new': new, 'old': old}))\n")


def test_the_sim_rotten_types_are_the_same_in_two_interpreters_and_the_old_ones_were_not():
    a = json.loads(_in_child(_SIM_CHILD, 1))
    b = json.loads(_in_child(_SIM_CHILD, 2))
    assert a["old"] != b["old"], "the two interpreters shared a salt: the test proves nothing"
    assert a["new"] == b["new"]


def test_the_types_seed_is_a_string_distinct_from_the_world_seed():
    # a str seed cannot meet the int seed of the world's own random.Random(seed)
    assert ras.types_seed(20260908) == "types|20260908"
    assert isinstance(ras.types_seed(1), str)
    assert ras.types_seed(1) != ras.types_seed(2)


def test_the_cell_seed_is_injective_over_the_estates_families_where_name_length_is_not():
    import scripts.mc_decay_predictors as dp
    import scripts.run_specifications as rs
    syms = sorted({sym for _, sym, _, _ in dp.plant_cells()})
    cells = [(s, f) for s in syms for f in sorted(rs.SINGLE)]
    new = {json.dumps(dp.cell_seed_entropy(s, f, 7)) for s, f in cells}
    by_len = {json.dumps([7, s, len(f)]) for s, f in cells}
    assert len(new) == len(cells)
    assert len(by_len) < len(cells), "no two families share a name length: the contrast proves nothing"


@pytest.mark.parametrize("sym,fam", [("A|B", "breakout"), ("AMD.US", "a|b"), ("", "breakout"), ("\x00X", "breakout")])
def test_the_cell_seed_refuses_a_field_that_cannot_name_a_cell(sym, fam):
    import scripts.mc_decay_predictors as dp
    with pytest.raises(ValueError):
        dp.cell_seed_entropy(sym, fam, 1)


def test_the_store_refuses_a_resume_that_would_mix_two_draws(tmp_path):
    import scripts.mc_decay_predictors as dp
    own = {"symbol": "S", "family": "f", "seed": 5, "seed_scheme": dp.SEED_SCHEME}
    legacy = {"symbol": "T", "family": "f"}
    store = tmp_path / "s.jsonl"
    store.write_text(json.dumps(own) + "\n", encoding="utf-8")
    assert dp.read_store(store, 5) == [own]
    with pytest.raises(SystemExit):
        dp.read_store(store, 6)                       # another root seed
    store.write_text(json.dumps(own) + "\n" + json.dumps(legacy) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        dp.read_store(store, 5)                       # a row drawn under the old scheme
    assert dp.read_store(tmp_path / "absent.jsonl", 5) == []


def test_the_recorded_cl134_store_is_one_draw_under_the_shipped_scheme():
    import scripts.mc_decay_predictors as dp
    rows = dp.read_store(NEW_STORE, 20261002)        # refuses if any row was drawn otherwise
    assert len(rows) == 204
    assert len({(r["symbol"], r["family"]) for r in rows}) == 204


def test_neither_seed_site_calls_the_builtin_hash_any_more():
    for path in (DECAY, SIM):
        rel = path.relative_to(REPO).as_posix()
        assert sc.sites_in_source(rel, path.read_text(encoding="utf-8")) == []
    # and the checker reports HEAD's form of each, so the line above is not vacuous
    assert sc.sites_in_source("x.py", "rng = f([seed, hash(sym) % 10 ** 6, len(fam)])\n")
    assert sc.sites_in_source("x.py", 'r = R(hash(("types", seed)) & 0xffffffff)\n')


def test_the_real_tree_has_no_unexplained_hash_call_and_no_stale_allowance():
    sites = sc.scan(str(REPO))
    assert sc.unexplained(sites) == [], [f"{s.path}:{s.line} {s.source}" for s in sc.unexplained(sites)]
    assert sc.stale_allowances(sites) == []


def test_the_guard_sees_a_call_and_not_the_word():
    seen = sc.sites_in_source("scripts/x.py", "import builtins\na = hash(n)\nb = builtins.hash(n)\n")
    assert [s.line for s in seen] == [2, 3] and all(s.reason is None for s in seen)
    assert sc.sites_in_source("scripts/x.py", '"""hash(x) is salted"""\n# hash(y)\nZ = "hash(z)"\n') == []
    assert sc.sites_in_source("scripts/x.py", "def f(:\n") == []      # unparseable: not this scan's


def test_an_allowance_follows_its_call_text_not_its_line():
    key = next(k for k in sc.ALLOWED if k[0] == "adaptive_apex/health/row_integrity.py")
    moved = sc.sites_in_source(key[0], "\n\n\nk = " + key[1] + "\n")
    assert moved and moved[0].reason                  # lines added above: still explained
    edited = sc.sites_in_source(key[0], "k = hash(raw.strip())\n")
    assert edited and edited[0].reason is None        # the call itself changed: explain it again


def test_the_gate_record_is_green_with_every_plant_red():
    rec = json.loads((REPO / "artifacts" / "mc_cl134_salted_seeds.json").read_text(encoding="utf-8"))
    assert rec["verdict"].startswith("GREEN")
    assert rec["plants_ran"] == rec["plants_red"] == 7
