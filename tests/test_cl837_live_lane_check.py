"""CL-837 (F234): the live-lane tests in a builder's selection are RUN before landing.

THE FAULT. A session's worktree runs the hermetic lane, so `tools/suite_time.py`
`focused --run` and `select --run` deselected, by name, every live-state test in
their own selection, and printed counts that read clean. d6118f40 landed
`tests/test_cost_coverage.py::test_the_targeted_and_registered_universes_are_DISJOINT`
red that way (CL-823) and 243d1fb3 landed the CLAUDE.md audit red (CL-819); each
node was in the builder's focused set (`research/measure_cl837_live_lane_reach.py`).

The RED plant is `test_plant_...`: a selection whose lane drops a live-state pin
that is red. Its GREEN twin is the same path with the pin green. Nothing here
runs a real sealed lane: the sealed runner and the snapshot are stand-ins, and
the real path is replayed on the two commits by `research/replay_cl837_live_lane.py`.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import sealed_suite as SS
from adaptive_apex.governance import suite_lanes as LN

REPO = Path(__file__).resolve().parents[1]
PIN = "tests/test_cost_coverage.py::test_the_targeted_and_registered_universes_are_DISJOINT"
OTHER = "tests/test_cost_coverage.py::test_other_live_pin"
MANIFEST = {PIN: {"reads": ["data/x"], "reason": "r"}, OTHER: {"reads": ["data/x"], "reason": "r"},
            "tests/test_elsewhere.py::test_live": {"reads": ["data/y"], "reason": "r"}}


def _llc():
    from adaptive_apex.governance import live_lane_check as LLC
    return LLC


def _suite_time():
    name = "_cl837_suite_time"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / "suite_time.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeSealed:
    """A stand-in for `sealed_suite.run`: `by_commit[commit]` is {node: (outcome, message)}."""

    def __init__(self, by_commit, status="RAN"):
        self.by_commit, self.status, self.calls = by_commit, status, []

    def __call__(self, live, commit, **kw):
        self.calls.append({"live": live, "commit": commit, **kw})
        files = set(kw.get("select") or ())
        oc = {n: v for n, v in self.by_commit.get(commit, {}).items() if n.split("::", 1)[0] in files}
        counts = {k: sum(1 for v in oc.values() if v[0] == k) for k in ("passed", "failed", "error", "skipped")}
        counts["collected"] = len(oc)
        return {"commit": commit, "work": str(kw.get("work")), "lanes": {LN.LIVE: {
            "status": self.status, "counts": counts if self.status == "RAN" else None,
            "report": {"lane": LN.LIVE, "kept_names": sorted(oc), "deselected_names": []},
            "not_passed": {n: {"outcome": v[0], "message": v[1]} for n, v in oc.items() if v[0] != "passed"},
            "run": {"exit": 0, "seconds": 1.0, "tail": ""}, "fence": []}}}


def _run(sealed, *, snapshot="SNAP", head="HEAD0", base=None, tests=(PIN, OTHER), manifest=MANIFEST, **kw):
    return _llc().run(REPO, list(tests), base=base, live="LIVE", sealed=sealed, snapshot=lambda t: snapshot,
                      head=lambda t: head, manifest=manifest, resolve=lambda t, c: c, cleanup=lambda w: None, **kw)


# ------------------------------------------------------------------ plant and twin
def test_plant_a_red_live_pin_in_the_selection_is_run_and_named(capsys):
    """The fault: the lane dropped the pin, the counts read clean, the pin was red."""
    ST = _suite_time()
    sealed = FakeSealed({"SNAP": {PIN: ("failed", "assert 50 == 18"), OTHER: ("passed", "")},
                         "HEAD0": {PIN: ("passed", ""), OTHER: ("passed", "")}})
    rc = ST.live_leg([PIN, OTHER], base=None, no_live=False,
                     run=lambda tests, base: _run(sealed, tests=tests, base=base))
    out = capsys.readouterr().out
    assert rc != 0
    assert PIN in out and "assert 50 == 18" in out
    assert "live lane: 2 collected, 1 passed" in out
    assert "RED WITH THIS CHANGE" in out


def test_twin_a_green_live_pin_in_the_selection_is_run_and_counted(capsys):
    ST = _suite_time()
    sealed = FakeSealed({"SNAP": {PIN: ("passed", ""), OTHER: ("passed", "")}})
    rc = ST.live_leg([PIN, OTHER], base=None, no_live=False,
                     run=lambda tests, base: _run(sealed, tests=tests, base=base))
    out = capsys.readouterr().out
    assert rc == 0
    assert "live lane: 2 collected, 2 passed" in out
    assert len(sealed.calls) == 1                      # nothing red, so nothing is re-read at HEAD


def test_nothing_dropped_runs_nothing(capsys):
    ST = _suite_time()
    called = []
    assert ST.live_leg([], base=None, no_live=False, run=lambda *a: called.append(a)) == 0
    assert not called and capsys.readouterr().out == ""


def test_no_live_names_every_node_it_did_not_run(capsys):
    """Declining the leg is on the record by name, and is not a pass."""
    ST = _suite_time()
    called = []
    rc = ST.live_leg([PIN, OTHER], base=None, no_live=True, run=lambda *a: called.append(a))
    out = capsys.readouterr().out
    assert not called and rc == 0
    assert "NOT RUN" in out and PIN in out and OTHER in out


# ------------------------------------------------------------------ the selection's live nodes
def test_live_nodes_are_the_manifests_entries_in_the_selected_files():
    LLC = _llc()
    assert LLC.live_nodes(["tests/test_cost_coverage.py", "tests/test_x.py"], MANIFEST) == sorted([PIN, OTHER])
    assert LLC.live_nodes([PIN + "[a]"], MANIFEST) == sorted([PIN, OTHER])       # the file is the unit
    assert LLC.live_nodes(["tests/test_x.py"], MANIFEST) == []


def test_focused_names_the_live_nodes_of_its_set():
    ST = _suite_time()
    r = ST.focused(["tests/test_cost_coverage.py"], reach=set())
    assert PIN in r["live"]
    assert all(n.split("::", 1)[0] in r["tests"] for n in r["live"])


# ------------------------------------------------------------------ the run and its attribution
def test_the_sealed_run_is_the_live_lane_only_on_the_selected_files_of_the_snapshot():
    sealed = FakeSealed({"SNAP": {PIN: ("passed", ""), OTHER: ("passed", "")}})
    r = _run(sealed)
    c = sealed.calls[0]
    assert c["commit"] == "SNAP" and c["live"] == "LIVE"
    assert tuple(c["lanes"]) == (LN.LIVE,)
    assert list(c["select"]) == ["tests/test_cost_coverage.py"]
    assert r["verdict"] == _llc().GREEN and r["counts"]["collected"] == 2 and r["counts"]["passed"] == 2


def test_a_red_is_read_again_at_head_and_labelled_new_or_carried():
    LLC = _llc()
    sealed = FakeSealed({"SNAP": {PIN: ("failed", "m1"), OTHER: ("failed", "m2")},
                         "HEAD0": {PIN: ("passed", ""), OTHER: ("failed", "m2")}})
    r = _run(sealed)
    assert r["verdict"] == LLC.RED and r["against"] == "HEAD0"
    assert r["red"][PIN]["label"] == LLC.NEW
    assert r["red"][OTHER]["label"] == LLC.CARRIED
    assert sealed.calls[1]["commit"] == "HEAD0"
    assert list(sealed.calls[1]["select"]) == ["tests/test_cost_coverage.py"]


def test_a_red_node_absent_at_head_is_new():
    LLC = _llc()
    sealed = FakeSealed({"SNAP": {PIN: ("failed", "m1")}, "HEAD0": {}})
    assert _run(sealed, tests=(PIN,), manifest={PIN: MANIFEST[PIN]})["red"][PIN]["label"] == LLC.NEW


def test_a_clean_tree_compares_with_its_base_and_with_nothing_when_none_is_given():
    LLC = _llc()
    by = {"HEAD0": {PIN: ("failed", "m1"), OTHER: ("passed", "")}, "BASE": {PIN: ("failed", "m1"), OTHER: ("passed", "")}}
    sealed = FakeSealed(by)
    r = _run(sealed, snapshot="HEAD0", base="BASE")
    assert r["against"] == "BASE" and r["red"][PIN]["label"] == LLC.CARRIED
    sealed = FakeSealed(by)
    r = _run(sealed, snapshot="HEAD0")
    assert r["against"] is None and r["red"][PIN]["label"] == LLC.UNATTRIBUTED and len(sealed.calls) == 1
    assert r["verdict"] == LLC.RED                      # no label clears a red


def test_a_comparison_that_did_not_run_attributes_nothing():
    LLC = _llc()

    class Second(FakeSealed):
        def __call__(self, live, commit, **kw):
            self.status = "RAN" if commit == "SNAP" else "INCOMPLETE"
            return super().__call__(live, commit, **kw)
    sealed = Second({"SNAP": {PIN: ("failed", "m1"), OTHER: ("passed", "")}, "HEAD0": {}})
    assert _run(sealed)["red"][PIN]["label"] == LLC.UNATTRIBUTED


def test_a_lane_that_did_not_complete_is_incomplete_never_green():
    LLC = _llc()
    r = _run(FakeSealed({"SNAP": {PIN: ("passed", ""), OTHER: ("passed", "")}}, status="INCOMPLETE"))
    assert r["verdict"] == LLC.INCOMPLETE


def test_a_declared_node_the_lane_did_not_run_is_incomplete_and_named():
    LLC = _llc()
    r = _run(FakeSealed({"SNAP": {PIN: ("passed", "")}}))             # OTHER is declared and never ran
    assert r["verdict"] == LLC.INCOMPLETE and r["not_run"] == [OTHER]


def test_a_parametrised_run_covers_its_declared_function():
    LLC = _llc()
    r = _run(FakeSealed({"SNAP": {PIN + "[a]": ("passed", ""), PIN + "[b]": ("passed", ""), OTHER: ("passed", "")}}))
    assert r["verdict"] == LLC.GREEN and r["not_run"] == []


def test_a_skip_is_named_and_is_not_a_pass():
    LLC = _llc()
    r = _run(FakeSealed({"SNAP": {PIN: ("skipped", "no targeting table on this machine"), OTHER: ("passed", "")}}))
    assert r["skipped"] == {PIN: "no targeting table on this machine"}
    assert r["counts"]["passed"] == 1 and r["verdict"] == LLC.GREEN


def test_nothing_declared_in_the_selection_runs_no_sealed_lane():
    LLC = _llc()
    sealed = FakeSealed({})
    r = _run(sealed, tests=("tests/test_plain.py",))
    assert r["verdict"] == LLC.NOTHING and not sealed.calls


def test_the_work_folder_is_cleaned_only_through_the_cleanup(tmp_path):
    LLC = _llc()
    seen = []
    LLC.run(REPO, [PIN], live="LIVE", sealed=FakeSealed({"SNAP": {PIN: ("passed", "")}}), snapshot=lambda t: "SNAP",
            head=lambda t: "HEAD0", manifest={PIN: MANIFEST[PIN]}, resolve=lambda t, c: c, work=tmp_path / "w",
            cleanup=seen.append)
    assert seen == [tmp_path / "w"]
    seen.clear()
    LLC.run(REPO, [PIN], live="LIVE", sealed=FakeSealed({"SNAP": {PIN: ("passed", "")}}), snapshot=lambda t: "SNAP",
            head=lambda t: "HEAD0", manifest={PIN: MANIFEST[PIN]}, resolve=lambda t, c: c, work=tmp_path / "w2",
            cleanup=seen.append, keep=True)
    assert seen == []


def test_cleanup_refuses_a_folder_that_still_holds_a_link(tmp_path, monkeypatch):
    LLC = _llc()
    w = tmp_path / "w"
    (w / "live").mkdir(parents=True)
    from adaptive_apex.governance import worktrees as WT
    monkeypatch.setattr(WT, "links_in", lambda root: [str(w / "live" / "data")])
    why = LLC.remove_work(w)
    assert why and "link" in why and w.is_dir()
    monkeypatch.setattr(WT, "links_in", lambda root: [])
    assert LLC.remove_work(w) is None and not w.exists()


# ------------------------------------------------------------------ the sealed runner's selection
def test_lane_argv_without_a_selection_is_the_whole_suite_as_before(tmp_path):
    a = SS.lane_argv(tmp_path, LN.LIVE, 1)
    assert "tests/" in a and not any(str(x).startswith("@") for x in a)


def test_lane_argv_with_a_selection_names_only_it_by_file(tmp_path):
    from adaptive_apex.governance import pytest_launch as PL
    a = SS.lane_argv(tmp_path, LN.LIVE, 1, select=["tests/test_a.py", "tests/test_b.py"])
    assert "tests/" not in a
    assert PL.selection_of(a) == ["tests/test_a.py", "tests/test_b.py"]


def test_the_serial_tail_of_a_selection_is_only_the_selected_serial_nodes():
    node = "tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq"
    assert SS.selected([node], ["tests/test_l_metamorphic.py"]) == [node]
    assert SS.selected([node], [node]) == [node]
    assert SS.selected([node], ["tests/test_other.py"]) == []
    assert SS.selected([node], ()) == [node]            # no selection: the whole suite, so every node


# ------------------------------------------------------------------ what the hermetic run dropped
def test_dropped_live_reads_the_runs_own_lane_report(tmp_path):
    ST = _suite_time()
    rep = tmp_path / "lane.json"
    LN.write_report(rep, {"lane": LN.HERMETIC, "deselected_names": [PIN, "tests/test_x.py::test_not_declared"]})
    assert ST.dropped_live(rep, MANIFEST) == [PIN]
    LN.write_report(rep, {"lane": LN.ALL, "deselected_names": []})
    assert ST.dropped_live(rep, MANIFEST) == []
    assert ST.dropped_live(tmp_path / "absent.json", MANIFEST) is None      # no report: unknown, never "none"


def test_a_run_with_no_lane_report_falls_back_to_the_declared_nodes(capsys):
    """An unknown reading is never read as "nothing was dropped"."""
    ST = _suite_time()
    assert ST.owed_live(None, ["tests/test_cost_coverage.py"], MANIFEST) == sorted([PIN, OTHER])
    assert ST.owed_live([], ["tests/test_cost_coverage.py"], MANIFEST) == []
    assert ST.owed_live([PIN], ["tests/test_cost_coverage.py"], MANIFEST) == [PIN]


@pytest.mark.parametrize("rc,dropped,want", [(0, [PIN], 0), (5, [PIN], 0), (5, [], 5), (1, [PIN], 1)])
def test_an_empty_hermetic_run_is_excused_only_when_its_lane_dropped_the_tests(rc, dropped, want):
    ST = _suite_time()
    assert ST.hermetic_rc(rc, dropped) == want
