"""F27 / CL-942: the fault door's own two lines are a RECORD claim, never held by a ruling.

The door (`tools/log_fault.py --write`) writes the vault row, the `FAULT_CLASS` entry in
`adaptive_apex/health/benchmark.py` and the cluster line in `tools/fold_clusters.py`, and commits none of them. A
row logged needing a ruling makes its own cluster ruling-blocked, and `tools/fold_claim.py` refused the claim the two
lines need ("a blocked cluster holds no claim"), so the row sat class-less until Hussain typed an override
(measured 2026-11-20: CL-941, CL-940; CL-949 at this build). Research: research/R-CL942-door-lines-record-claim.md.

PLANTS (RED on the base, 937cda50): a claim of ONLY the door's two constants, on a ruling-blocked (or deferred)
cluster, is granted and recorded as a record claim, in either spelling. TWINS (GREEN before and after): a claim
that adds any build unit, the whole file, or a different constant of the same files is still refused.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

BLOCKING = ('**YES** - the threshold is Hussain\'s to set (governance); nothing ruled yet')
FC_BARE = "adaptive_apex/health/benchmark.py::FAULT_CLASS"
FC_MOD = "adaptive_apex/health/benchmark.py::module::FAULT_CLASS"
CL_BARE = "tools/fold_clusters.py::CLUSTERS"
CL_MOD = "tools/fold_clusters.py::module::CLUSTERS"


def _world(tmp_path, monkeypatch, *, deferred=False):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    from tools import fold_clusters as FC

    class C:
        key = "F03-DATA-GATE-GATES-NOTHING"
        alone = False
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: C)
    monkeypatch.setattr(TOOL, "_behind_note", lambda repo: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {C.key: ["CL-941"]})
    monkeypatch.setattr(TOOL, "_block_cells", lambda ids, repo: ({i: BLOCKING for i in ids}, {1400}))
    if deferred:
        from adaptive_apex.governance import dispatcher as D
        monkeypatch.setattr(D, "deferred_clusters", lambda cs, *a, **k: {C.key: ["CL-941"]})
        monkeypatch.setattr(FC, "open_rows", lambda *a, **k: {})
    return TOOL, C


def _claim(TOOL, tmp_path, units, deferred_ids=None):
    led = str(tmp_path / "claims.jsonl")
    argv = ["claim", "F03-DATA-GATE-GATES-NOTHING", "--session", "A2"]
    for u in units:
        argv += ["--fn" if "::" in u else "--file", u]
    rc = TOOL.main(argv, repo=str(tmp_path), ledger=led, queue_ids={"CL-941"},
                   deferred_ids=deferred_ids if deferred_ids is not None else set())
    return rc, led


# ------------------------------------------------------------------ the predicate --

@pytest.mark.parametrize("units", [[FC_MOD, CL_MOD], [FC_BARE, CL_BARE], [FC_MOD], [CL_BARE],
                                   ["adaptive_apex\\health\\benchmark.py::FAULT_CLASS"]])
def test_cl942_plant_the_doors_two_lines_are_a_record_claim(units):
    from tools import fold_claim as TOOL
    assert TOOL.door_record_claim(units) is True


@pytest.mark.parametrize("units", [
    [],
    [FC_MOD, "scripts/loop_background.py::judge_survivor"],
    [FC_MOD, CL_MOD, "tests/test_cl941_first_bar.py"],
    ["tools/fold_clusters.py"],                                  # the whole file is a build unit
    ["adaptive_apex/health/benchmark.py"],
    ["tools/fold_clusters.py::ruling_blocked"],                  # code in the same file
    ["tools/fold_clusters.py::module::HUB_CLAIMS"],              # another constant of the same file
    ["adaptive_apex/health/benchmark.py::module::<expr>"],
    ["other/benchmark.py::FAULT_CLASS"],                         # same basename, another path
])
def test_cl942_twin_anything_else_is_not_a_record_claim(units):
    from tools import fold_claim as TOOL
    assert TOOL.door_record_claim(units) is False


def test_cl942_the_door_units_are_the_doors_own_writes():
    """If the door ever writes elsewhere, the record set must move with it (the door's paths, read)."""
    from tools import fold_claim as TOOL
    from tools import log_fault as LF
    rel = {p.resolve().relative_to(ROOT.resolve()).as_posix() for p in (LF.BENCHMARK, LF.CLUSTERS)}
    assert {p for p, _ in TOOL.DOOR_UNITS} == rel
    import inspect
    from adaptive_apex.governance import fault_intake as FI
    src = inspect.getsource(FI)
    for _, name in TOOL.DOOR_UNITS:
        assert f'_dict_node(src, "{name}")' in src or f'"{name}"' in src


# ------------------------------------------------------------------ the claim tool --

@pytest.mark.parametrize("units", [[FC_MOD, CL_MOD], [FC_BARE, CL_BARE]])
def test_cl942_plant_a_blocked_cluster_grants_its_door_lines(tmp_path, monkeypatch, capsys, units):
    TOOL, _ = _world(tmp_path, monkeypatch)
    rc, led = _claim(TOOL, tmp_path, units)
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "RECORD CLAIM" in out and "CL-942" in out
    row = FCL.load(led)[-1]
    assert row["verb"] == "claim" and row["ruling_check"] == "record"
    # spelled canonically when the file is present (the tool's CL-640 step); this world has no source files
    assert TOOL.door_record_claim(row["units"]) and len(row["units"]) == 2


def test_cl942_plant_a_deferred_cluster_grants_its_door_lines(tmp_path, monkeypatch, capsys):
    TOOL, _ = _world(tmp_path, monkeypatch, deferred=True)
    rc, led = _claim(TOOL, tmp_path, [FC_MOD, CL_MOD], deferred_ids={"CL-941"})
    out = capsys.readouterr().out
    assert rc == 0, out
    assert FCL.load(led)[-1]["ruling_check"] == "record"


@pytest.mark.parametrize("units", [
    [FC_MOD, CL_MOD, "scripts/loop_background.py::judge_survivor"],
    ["tools/fold_clusters.py"],
    ["tools/fold_clusters.py::module::HUB_CLAIMS"],
])
def test_cl942_twin_a_build_claim_on_a_blocked_cluster_is_still_refused(tmp_path, monkeypatch, capsys, units):
    TOOL, _ = _world(tmp_path, monkeypatch)
    rc, led = _claim(TOOL, tmp_path, units)
    out = capsys.readouterr().out
    assert rc == 1 and "ruling-blocked by CL-941" in out, out
    assert "RECORD CLAIM" not in out
    assert FCL.load(led) == []


def test_cl942_twin_a_build_claim_on_a_deferred_cluster_is_still_refused(tmp_path, monkeypatch, capsys):
    TOOL, _ = _world(tmp_path, monkeypatch, deferred=True)
    rc, led = _claim(TOOL, tmp_path, [FC_MOD, "tests/test_x.py"], deferred_ids={"CL-941"})
    out = capsys.readouterr().out
    assert rc == 1 and "DEFERRED" in out, out


def test_cl942_extending_a_record_claim_with_a_build_unit_is_refused(tmp_path, monkeypatch, capsys):
    """The record claim admits the lines, not the cluster: the next claim is read again, whole."""
    TOOL, _ = _world(tmp_path, monkeypatch)
    rc, led = _claim(TOOL, tmp_path, [FC_MOD, CL_MOD])
    assert rc == 0
    rc2, _ = _claim(TOOL, tmp_path, ["scripts/loop_background.py::judge_survivor"])
    out = capsys.readouterr().out
    assert rc2 == 1 and "ruling-blocked by CL-941" in out
    assert [r["verb"] for r in FCL.load(led)] == ["claim"]


def test_cl942_from_forecast_is_never_a_record_claim(tmp_path, monkeypatch, capsys):
    TOOL, C = _world(tmp_path, monkeypatch)
    led = str(tmp_path / "claims.jsonl")
    rc = TOOL.main(["claim", C.key, "--session", "A2", "--fn", FC_MOD, "--from-forecast"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-941"}, deferred_ids=set())
    out = capsys.readouterr().out
    assert rc == 1 and "ruling-blocked by CL-941" in out


def test_cl942_twin_an_unblocked_claim_is_not_marked_record(tmp_path, monkeypatch, capsys):
    """The mark says the ruling check was not read; a cluster nothing blocks reads it plainly."""
    TOOL, _ = _world(tmp_path, monkeypatch)
    from tools import fold_clusters as FC
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    rc, led = _claim(TOOL, tmp_path, [FC_MOD, CL_MOD])
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "ruling_check" not in FCL.load(led)[-1]
