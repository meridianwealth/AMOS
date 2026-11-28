"""CL-395 (F50): the ruled void list reaches every reader that acts on the registry.

The ruling: ledger addendum 665 section 1, Hussain, "void them" — the
MXNZAR.FOREX ids are "VOID as not evidence and out of the forward book".
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from adaptive_apex.governance import registry_reader_census as C
from adaptive_apex.testing import forward_registry as FR
from adaptive_apex.testing.forward_holds import voided

REPO = Path(__file__).resolve().parents[1]
RULED_VOID = {"S-BG-7900", "S-BG-7903", "S-BG-17968", "S-BG-17971"}


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_cl395_test", REPO / "scripts" / "mc_cl395_void_reach.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _t2():
    spec = importlib.util.spec_from_file_location(
        "t2_cl395_test", REPO / "scripts" / "t2_live_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _root(tmp: Path, yaml_text=None, ids=("A", "B")) -> Path:
    if yaml_text is not None:
        (tmp / "config").mkdir()
        (tmp / "config" / "void_evidence.yaml").write_text(yaml_text, encoding="utf-8")
    reg = tmp / "data" / "tester" / "registry.jsonl"
    reg.parent.mkdir(parents=True)
    reg.write_text("".join(json.dumps({"strategy_id": s}) + "\n" for s in ids),
                   encoding="utf-8")
    return tmp


VOID_B = ("voided:\n  - strategy_ids: [B]\n    ruled_on: \"2026-10-09\"\n"
          "    ruling: a ruling\n")


# ------------------------------------------------------------ the one reader

def test_the_reader_splits_void_rows_off_and_names_each_with_its_ruling(tmp_path):
    v = FR.read(_root(tmp_path, VOID_B))
    assert [r["strategy_id"] for r in v.live] == ["A"]
    assert [r["strategy_id"] for r in v.void] == ["B"]
    why = v.void_record()["B"]
    assert "VOID by ruling" in why and "config/void_evidence.yaml" in why
    assert "addendum 665" in why


def test_no_void_file_voids_nothing(tmp_path):
    v = FR.read(_root(tmp_path, None))
    assert [r["strategy_id"] for r in v.live] == ["A", "B"] and v.void == []


def test_a_void_entry_without_its_ruling_is_refused_never_read(tmp_path):
    root = _root(tmp_path, "voided:\n  - strategy_ids: [B]\n")
    with pytest.raises(ValueError):
        FR.read(root)


def test_a_missing_registry_reads_empty(tmp_path):
    assert FR.read(tmp_path).live == []


def test_the_ruled_void_set_never_shrinks():
    """Fail-closed against a deletion: `voided` reads a missing file as voiding
    nothing (soft-fail), so the estate pins the ruled set as a floor. A lift
    is a later dated entry citing a later ruling, and changes this floor by a
    dated note — never silently (Langley 2014: soft-fail is useless)."""
    assert RULED_VOID <= voided(str(REPO))


# ---------------------------------------------------------------- T2

def test_t2_refuses_a_void_id_before_pooling_and_keeps_live_ones():
    mod = _t2()
    rows = [{"strategy_id": s} for s in ("V", "L")]
    st = mod.refuse_before_pooling(rows, {}, ["V"])          # a list is accepted
    assert st["V"]["state"] == "VOID" and [r["strategy_id"] for r in rows] == ["L"]


def test_a_stage_refused_void_id_keeps_its_stage_state_and_carries_the_void():
    from adaptive_apex.testing import forward_judge as fj
    mod = _t2()
    v = fj.Verdict("demote", "T0", (), "r")
    stages = fj.fold_stages([fj._event("demote", "V", "2026-10-01", "T1", "T0", "L1", v)])
    rows = [{"strategy_id": "V"}]
    st = mod.refuse_before_pooling(rows, stages, {"V"})
    assert st["V"]["state"] == "DEMOTED"           # promotion_judge_check X3 agrees
    assert "VOID by ruling" in st["V"]["void"] and rows == []


def test_t2_reads_the_registry_through_the_one_reader():
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "read_registry(VOID_ROOT, path=str(REG))" in src
    assert "REG.read_text(" not in src


# ----------------------------------------------- the gate's plants, hermetic

@pytest.mark.parametrize("name", ["P1_t2", "P2_judge", "P3_family_fade",
                                  "P4_boundary", "P5_metrics"])
def test_each_plant_honours_the_void_and_its_twin_reaches_the_path(name, tmp_path):
    g = _gate()
    (tmp_path / "p").mkdir()
    (tmp_path / "t").mkdir()
    plant = g.PLANTS[name](tmp_path / "p", True)
    twin = g.PLANTS[name](tmp_path / "t", False)
    assert g.honoured(name, plant), plant
    assert g.acted(name, twin), twin


def test_the_mutant_that_ignores_the_void_list_is_caught_by_every_plant():
    assert all(_gate().run_mutant().values())


# ---------------------------------------------------------------- census

def test_the_census_finds_no_reader_that_bypasses_the_void_list():
    r = C.run()
    assert C.findings(r) == [], C.findings(r)
    assert C.stale_declarations(r) == []


def test_the_census_classes_a_bypass_and_its_routes_out():
    files = [
        ("adaptive_apex/x/bypass.py", 'open("data/tester/registry.jsonl")'),
        ("adaptive_apex/x/mediated.py",
         'P = "data/tester/registry.jsonl"\nfrom adaptive_apex.testing.forward_registry import read'),
        ("adaptive_apex/x/aware.py",
         'P = "data/tester/registry.jsonl"\n'
         'from adaptive_apex.testing.forward_holds import voided as _v'),
        ("scripts/mc_x.py", 'P = REPO / "data" / "tester" / "registry.jsonl"'),
        ("adaptive_apex/x/silent.py", "x = 1"),
    ]
    got = C.census(files)
    assert got == {"adaptive_apex/x/bypass.py": C.FINDING,
                   "adaptive_apex/x/mediated.py": C.MEDIATED,
                   "adaptive_apex/x/aware.py": C.VOID_AWARE,
                   "scripts/mc_x.py": C.GATE}


def test_every_declared_observer_is_a_real_tracked_reader():
    tracked = set(C.tracked())
    assert set(C.DECLARED) <= tracked
    assert all(len(why) > 20 for why in C.DECLARED.values())
