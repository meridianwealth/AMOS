"""CL-1665 (F104, session A9): the CL-472 gate's V5 tells a pre-fold
MISATTRIBUTION the shipped resolver corrected from an attribution it LOST.

On HEAD before the fix V5 read every pre-fold attribution as truth, so the
live tree's data/aux/breadth_pit/L.json (ticker L's prices), which the
pre-fold resolver gave to l_emitter's charter state/L.json by a plain
str.endswith, read as "lost" and turned the gate RED in every close and
release, while a worktree (tracked data only) read GREEN on the same code.

Fixture worlds only (a tmp repo): no live store is read here. The gate's own
run reads the live stores.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts" / "mc_cl472_store_name_resolution.py"


@pytest.fixture(scope="module")
def gate():
    spec = importlib.util.spec_from_file_location("_mc_cl472_cl1665", GATE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def pre(gate):
    return gate.pre_fold()


def _world(tmp: Path, src: str, stores: dict):
    (tmp / "m.py").write_text(src, encoding="utf-8")
    return [str(tmp / "m.py")], str(tmp), stores


#: the live shape of aux_feeds: a directory constant joined with the name.
#: The pre-fold parser drops DIR and keeps the one-part chain "v.jsonl",
#: which its str.endswith matches to BOTH stores of the name.
CONSTANT_DIR = (
    "import os\n"
    "DIR = os.path.join('data', 'aux')\n"
    "V = os.path.join(DIR, 'v.jsonl')\n"
)
TWO_STORES = {"v.jsonl": ["data/aux/v.jsonl", "data/aux/bp/v.jsonl"]}

#: a whole literal path: both resolvers name the one store.
LITERAL = "import os\nP = os.path.join('data', 'x', 'a.jsonl')\n"
ONE_STORE = {"a.jsonl": ["data/x/a.jsonl"]}


def test_a_pre_fold_basename_misattribution_is_a_correction_not_a_loss(gate, pre, tmp_path):
    files, repo, stores = _world(tmp_path, CONSTANT_DIR, TWO_STORES)
    old, _ = pre.stores_named_by(files, repo, stores)
    assert set(old) == {"data/aux/v.jsonl", "data/aux/bp/v.jsonl"}   # the misattribution
    lost, corrected, amb, named_any = gate.split_lost(pre, gate.SHIPPED, files, repo, stores)
    assert lost == [] and amb == [] and named_any
    assert corrected == [("data/aux/bp/v.jsonl", "m.py")]


def test_green_twin_an_attribution_both_make_is_neither_lost_nor_corrected(gate, pre, tmp_path):
    files, repo, stores = _world(tmp_path, LITERAL, ONE_STORE)
    lost, corrected, amb, named_any = gate.split_lost(pre, gate.SHIPPED, files, repo, stores)
    assert (lost, corrected, amb, named_any) == ([], [], [], True)


def test_plant_p6_a_resolver_dropping_a_chain_attribution_is_a_loss(gate, pre, tmp_path):
    files, repo, stores = _world(tmp_path, LITERAL, ONE_STORE)
    lost, corrected, _, _ = gate.split_lost(pre, gate.v5_plant("P6"), files, repo, stores)
    assert lost == [("data/x/a.jsonl", "m.py")] and corrected == []


def test_plant_p7_a_parser_losing_the_chain_is_a_loss_not_a_correction(gate, pre, tmp_path):
    files, repo, stores = _world(tmp_path, LITERAL, ONE_STORE)
    lost, corrected, _, _ = gate.split_lost(pre, gate.v5_plant("P7"), files, repo, stores)
    assert lost == [("data/x/a.jsonl", "m.py")] and corrected == []


def test_a_bare_name_is_never_read_as_a_correction(gate, tmp_path):
    p = tmp_path / "m.py"
    p.write_text("NAME = 'v.jsonl'\nprint(NAME)\n", encoding="utf-8")
    assert gate.is_correction(gate.SHIPPED, str(p), "data/aux/bp/v.jsonl") is False


def test_a_bare_duplicate_with_no_directory_evidence_stays_a_loss(gate, tmp_path):
    p = tmp_path / "m.py"
    p.write_text("NAME = 'v.jsonl'\nprint(NAME)\n", encoding="utf-8")
    assert gate.is_correction(gate.SHIPPED, str(p), "data/aux/bp/v.jsonl",
                              TWO_STORES["v.jsonl"]) is False


def test_a_chain_naming_the_basename_elsewhere_is_a_correction(gate, tmp_path):
    """The l_emitter shape: the file names <charter>/state/L.json; the store
    data/aux/breadth_pit/L.json is a ticker's price file."""
    p = tmp_path / "m.py"
    p.write_text("import os\ndef f(root):\n    return os.path.join(root, 'state', 'L.json')\n",
                 encoding="utf-8")
    assert gate.is_correction(gate.SHIPPED, str(p), "data/aux/breadth_pit/L.json",
                              ["data/aux/breadth_pit/L.json"]) is True


def test_v5_reads_the_stores_of_the_live_tree_not_this_trees(gate):
    from adaptive_apex.governance.live_root import live_root
    assert os.path.normcase(gate.stores_root()) == os.path.normcase(str(live_root(gate.REPO)))
