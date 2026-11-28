"""CL-705 (F27-FAULT-INTAKE): a Where cell's backticked path is read WHOLE.

The door's `_PATH` pattern listed `json` before `jsonl` and let a trailing
character class swallow the rest of the backticks, so `decisions.jsonl` was
read as `decisions.json`, and `<name>.pyc.<id>` as `<name>.py`. Every reader
takes a row's owner from its FIRST backticked path, so a JSONL store could not
be named as an owner (the door refused it as OWNER_MODULE_NOT_FIRST), and the
cluster graph (`tools/fold_clusters.py` `row_modules`, which carried its own
copy of the pattern) counted a file that does not exist as contention.

The plants are RED on d85dfffb; the twins are the healthy reads beside them,
on the same path, and must stay green. Research note:
`research/R-CL705-where-path-extension.md`.
"""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

from adaptive_apex.governance import fault_intake as FI

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))
import fold_clusters as fc  # noqa: E402


# ------------------------------------------------------------------- plants

def test_a_jsonl_store_is_read_whole_not_as_json():
    where = ("`artifacts/paper_test/decisions.jsonl` (its rows), written by "
             "`adaptive_apex/live/paper_ledger.py`")
    assert FI.where_paths(where) == ["artifacts/paper_test/decisions.jsonl",
                                     "adaptive_apex/live/paper_ledger.py"]


def test_a_jsonl_store_can_be_named_as_the_rows_owner():
    """The defect as A7 met it: the door refused a correct owner."""
    d = FI.FaultDraft(
        fault="x", today="x", evidence="x 2026-11-13", why="x", owner="eng",
        needs_ruling="no", fault_class="K00:design",
        where="`artifacts/paper_test/decisions.jsonl`, appended by "
              "`adaptive_apex/live/paper_ledger.py`",
        owner_module="artifacts/paper_test/decisions.jsonl")
    codes = {p.code for p in FI.validate(d, cluster_keys=["_"], proposals=[])}
    assert "OWNER_MODULE_NOT_FIRST" not in codes


def test_a_longer_extension_is_not_read_as_a_shorter_one():
    """`.pyc.<id>` is a byte-code temp file, not the module `<name>.py`."""
    assert FI.where_paths("CPython writes `<name>.pyc.<id>` first") == []
    assert FI.where_paths("`config/system.yamlx`") == []


class _Issuance:
    prefix = "CL"

    def __init__(self, local, where):
        self.local, self._where = local, where

    def cell(self, name):
        assert name == "Where"
        return self._where


class _Index:
    def __init__(self, *issuances):
        self.issuances = list(issuances)


def _cluster(rows):
    return dataclasses.replace(fc.CLUSTERS[0], rows=tuple(rows))


def test_the_cluster_graph_counts_the_jsonl_store_it_names():
    idx = _Index(_Issuance("9001", "`data/loop_state/bg_passes.jsonl` and "
                                   "`data/aux/attempts.jsonl`"))
    mods = fc.row_modules(_cluster(["9001"]), index=idx)
    assert mods == {"bg_passes.jsonl", "attempts.jsonl"}


def test_the_cluster_graph_and_the_door_read_paths_by_one_rule():
    """One reader, not two copies: what the door reads, the graph counts."""
    where = ("`a/b.jsonl`, `c/d.json`, `e.py::fn`, `<n>.pyc.<id>`, "
             "`f/g.md` section 3")
    idx = _Index(_Issuance("9002", where))
    mods = fc.row_modules(_cluster(["9002"]), index=idx)
    assert mods == {p.split("/")[-1] for p in FI.where_paths(where)}


# ------------------------------------------------------------------- twins

def test_twin_a_json_py_and_md_path_still_read_whole():
    where = ("`data/health/watcher_cadence.json`, "
             "`adaptive_apex/governance/fault_intake.py::where_paths` and "
             "`05-build/open-items.md` row CL-705, `x.csv`, `y.yaml`")
    assert FI.where_paths(where) == [
        "data/health/watcher_cadence.json",
        "adaptive_apex/governance/fault_intake.py",
        "05-build/open-items.md", "x.csv", "y.yaml"]


def test_twin_a_python_owner_is_still_accepted_and_a_wrong_one_refused():
    base = dict(fault="x", today="x", evidence="x 2026-11-13", why="x",
                owner="eng", needs_ruling="no", fault_class="K00:design",
                where="`adaptive_apex/live/paper_ledger.py` writes "
                      "`artifacts/paper_test/decisions.jsonl`")
    ok = FI.FaultDraft(owner_module="adaptive_apex/live/paper_ledger.py", **base)
    bad = FI.FaultDraft(owner_module="artifacts/paper_test/decisions.jsonl",
                        **base)
    assert "OWNER_MODULE_NOT_FIRST" not in {
        p.code for p in FI.validate(ok, cluster_keys=["_"], proposals=[])}
    assert "OWNER_MODULE_NOT_FIRST" in {
        p.code for p in FI.validate(bad, cluster_keys=["_"], proposals=[])}
