"""CL-233 (F22 third fold, 2026-10-16): the weekly counterfactual re-judge
judges every cell inside the write fence, and a cell whose run wrote outside
its scratch has its verdict withheld.

The judge itself is stubbed: these tests are about the fence around it, so a
stub that writes where the real judge might is the plant, and one that writes
only into the scratch is its twin. The "live" folder is a temporary one.
"""
from __future__ import annotations

import os
import sys
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import counterfactual_cost_rejudge as cf  # noqa: E402
from adaptive_apex.governance.locked_append import pair_lock  # noqa: E402
from adaptive_apex.research import write_fence  # noqa: E402


class _PW:
    def isolation_proof(self, *a):
        return {"proven": True}

    def write_proof(self, scratch_dir, proof):
        pathlib.Path(scratch_dir, "isolation_test.json").write_text("{}", encoding="utf-8")


@pytest.fixture()
def worker(tmp_path, monkeypatch):
    scratch, live = tmp_path / "scratch", tmp_path / "live"
    scratch.mkdir(); live.mkdir()
    monkeypatch.setattr(cf, "_fence_roots", lambda s: [str(scratch)])
    # F38 / CL-135: a real worker carries the parent's seeded dials, and a
    # cell whose class dial is not among them is refused before the fence.
    monkeypatch.setattr(cf, "_W", {"proven": True, "scratch_dir": str(scratch), "pw": _PW(),
                                   "lb": None, "data_root": str(live), "live_pool": "",
                                   "dials": {"24-7": 0.0}})
    yield scratch, live
    assert not write_fence.armed()


def test_a_cell_that_writes_a_live_store_has_its_verdict_withheld(worker, monkeypatch):
    scratch, live = worker

    def judged(cell):
        try:
            with open(live / "lineage.jsonl", "a", encoding="utf-8") as fh:   # the leak
                fh.write("{}\n")
        except PermissionError:
            pass                       # the loop swallows its own write errors
        return "final_pass", {"cell": list(cell)}
    monkeypatch.setattr(cf, "_one_cell_judged", judged)
    cat, row = cf._one_cell(("BTC-USD.CC", "macd", "1d"))
    assert cat == cf.NOT_HERMETIC and row["verdict_withheld"] == "final_pass"
    assert row["fence_refused"][0][0] == "open"
    assert not (live / "lineage.jsonl").exists()        # refused, never written


def test_the_twin_writing_only_into_its_scratch_keeps_its_verdict(worker, monkeypatch):
    scratch, _live = worker

    def judged(cell):
        (scratch / "scratch_pool_1.jsonl").write_text("{}\n", encoding="utf-8")
        return "judged_fail", {"cell": list(cell)}
    monkeypatch.setattr(cf, "_one_cell_judged", judged)
    assert cf._one_cell(("BTC-USD.CC", "macd", "1d"))[0] == "judged_fail"


def test_reading_the_live_cache_through_its_pair_lock_is_not_a_leak(worker, monkeypatch):
    """Measured: armed strictly, the fence refused the cache's lock sidecar
    and read 12 of 12 sampled cells as no_data. Coordination mode allows
    exactly the lock and the no-op mkdir."""
    _scratch, live = worker
    cache = live / "cache"
    cache.mkdir()
    (cache / "btc-usd_cc_daily.csv").write_text("d,c\n", encoding="utf-8")

    def judged(cell):
        with pair_lock(str(cache / "btc-usd_cc_daily.csv")):
            open(cache / "btc-usd_cc_daily.csv", encoding="utf-8").read()
        return "judged_fail", {"cell": list(cell)}
    monkeypatch.setattr(cf, "_one_cell_judged", judged)
    assert cf._one_cell(("BTC-USD.CC", "macd", "1d"))[0] == "judged_fail"


def test_the_strict_fence_still_refuses_the_lock_for_every_other_harness(tmp_path):
    live = tmp_path / "live"
    live.mkdir()
    write_fence.arm([str(tmp_path / "scratch")])
    try:
        with pytest.raises(PermissionError):
            open(live / "x.csv.rwlock", "a+b").close()
    finally:
        rep = write_fence.disarm()
    assert not rep["hermetic"] and rep["coordinated"] == 0


def test_a_withheld_verdict_is_counted_in_neither_judged_nor_passed():
    src = (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    assert 'tally["judged"] = tally["judged_fail"] + tally["final_pass"]' in src
    assert "NOT_HERMETIC: 0}" in src
    cell = src.split("def _one_cell(cell)")[1].split("\ndef ")[0]
    assert "write_fence.arm(_fence_roots(" in cell and "coordination=True" in cell
    init = src.split("def _init_worker")[1].split("\ndef ")[0]
    assert init.index("write_fence.arm(") < init.index("import loop_background as lb")


def _import_fresh(tmp_path, name, coordination):
    """Import a module never compiled before, under the fence, and return
    the fence's record. The module and its __pycache__ sit outside the
    allowed root, as the loop's modules do in a counterfactual worker."""
    import importlib
    pkg = tmp_path / f"src_{name}"
    pkg.mkdir()
    (pkg / f"{name}.py").write_text("X = 1\n", encoding="utf-8")
    sys.path.insert(0, str(pkg))
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = False
    write_fence.arm([str(tmp_path / "scratch")], coordination=coordination)
    try:
        importlib.import_module(name)
    finally:
        rep = write_fence.disarm()
        sys.dont_write_bytecode = saved
        sys.path.remove(str(pkg))
        sys.modules.pop(name, None)
    return rep


def test_a_first_compile_under_the_strict_fence_is_counted_not_refused(tmp_path):
    """CL-289: CPython writes `<name>.pyc.<id>` and may mkdir `__pycache__`;
    the strict fence now exempts exactly those shapes, as its docstring always
    said it did. (Until the repair this test asserted the gap: refused.)"""
    rep = _import_fresh(tmp_path, "cl289_strict_mod", coordination=False)
    assert rep["hermetic"] and rep["bytecode"] >= 1 and rep["refused"] == []


def test_the_bytecode_exemption_is_no_wider_than_cpythons_shapes(tmp_path):
    """The plant: a `.pyc.<n>` name outside `__pycache__`, a `.pyc.tmp`
    inside it, and a mkdir of any other folder are still refused."""
    live = tmp_path / "live"
    (live / "__pycache__").mkdir(parents=True)
    write_fence.arm([str(tmp_path / "scratch")])
    try:
        for target in (live / "x.pyc.123", live / "__pycache__" / "x.pyc.tmp"):
            with pytest.raises(PermissionError):
                open(target, "wb").close()
        with pytest.raises(PermissionError):
            os.mkdir(live / "not_a_cache")
    finally:
        rep = write_fence.disarm()
    assert len(rep["refused"]) == 3 and rep["bytecode"] == 0


def test_a_first_compile_in_coordination_mode_is_counted_not_refused(tmp_path):
    """The twin: the counterfactual worker's mode, after any code change."""
    rep = _import_fresh(tmp_path, "cl289_coord_mod", coordination=True)
    assert rep["hermetic"] and rep["bytecode"] >= 1     # one rule, both modes (CL-289)
