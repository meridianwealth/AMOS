"""F139 / CL-554: which tests a change owes, what a close need not repeat, and
where the suite's time goes. `research/R-CL554-suite-time-build.md`."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import gate_verdicts as GV
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import test_durations as TD
from adaptive_apex.governance import test_select as TS

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def mini(tmp_path):
    r = tmp_path
    (r / "adaptive_apex" / "pkg").mkdir(parents=True)
    (r / "adaptive_apex" / "__init__.py").write_text("")
    (r / "adaptive_apex" / "pkg" / "__init__.py").write_text("")
    (r / "adaptive_apex" / "pkg" / "leaf.py").write_text('CONF = "knobs.yaml"\n')
    (r / "adaptive_apex" / "pkg" / "mid.py").write_text("from adaptive_apex.pkg import leaf\n")
    (r / "adaptive_apex" / "pkg" / "lone.py").write_text("X = 1\n")
    (r / "adaptive_apex" / "pkg" / "harn.py").write_text("X = 1\n")
    (r / "scripts").mkdir()
    (r / "scripts" / "job.py").write_text("from adaptive_apex.pkg import lone\n")
    (r / "tools").mkdir()
    (r / "tools" / "tool.py").write_text("from adaptive_apex.pkg import lone\n")
    (r / "tests").mkdir()
    (r / "tests" / "test_chain.py").write_text("from adaptive_apex.pkg import mid\n")
    (r / "tests" / "test_child.py").write_text('RUN = ["python", "scripts/job.py"]\n')
    (r / "tests" / "test_tool.py").write_text("sys_path = 1\nimport tool\n")
    (r / "tests" / "test_doc.py").write_text('D = "NOTES.md"\n')
    (r / "tests" / "test_none.py").write_text("Z = 1\n")
    (r / "conftest.py").write_text("from adaptive_apex.pkg import harn\n")
    return r


# ------------------------------------------------------------- the selector
def test_a_test_reaching_a_module_through_a_second_import_is_selected(mini):
    """The regex and the import-line scan both miss this one: the gap."""
    assert TS.select(["adaptive_apex/pkg/leaf.py"], mini)["tests"] == ["tests/test_chain.py"]
    assert HC.select_tests(["adaptive_apex/pkg/leaf.py"], tests_dir=mini / "tests") == []


def test_a_script_a_test_runs_as_a_child_and_what_it_imports_are_reached(mini):
    got = TS.select(["adaptive_apex/pkg/lone.py"], index=TS.Index(mini, "tests"))["tests"]
    assert "tests/test_child.py" in got and "tests/test_tool.py" in got
    assert "tests/test_child.py" not in TS.select(["adaptive_apex/pkg/lone.py"],
                                                  index=TS.Index(mini, "none"))["tests"]


def test_a_module_naming_a_script_in_a_table_reaches_it_only_in_the_widest_arm(mini):
    (mini / "scripts" / "table.py").write_text('LOOPS = ["scripts/job.py"]\n')
    (mini / "tests" / "test_table.py").write_text("import table\n")
    arm = {a: "tests/test_table.py" in TS.select(["scripts/job.py"], index=TS.Index(mini, a))["tests"]
           for a in TS.ARMS}
    assert arm == {"none": False, "tests": False, "all": True}


def test_configuration_reaches_through_the_closure_and_a_document_only_directly(mini):
    (mini / "knobs.yaml").write_text("a: 1\n")
    (mini / "NOTES.md").write_text("n\n")
    assert TS.select(["knobs.yaml"], mini)["tests"] == ["tests/test_chain.py"]
    (mini / "adaptive_apex" / "pkg" / "mid.py").write_text('from adaptive_apex.pkg import leaf\nN = "NOTES.md"\n')
    assert TS.select(["NOTES.md"], mini)["tests"] == ["tests/test_doc.py"]


def test_the_harness_selects_the_whole_suite_and_a_hub_is_never_capped(mini):
    for path in ("conftest.py", "adaptive_apex/pkg/harn.py", "requirements.lock"):
        r = TS.select([path], mini)
        assert r["whole_suite"] == [path] and len(r["tests"]) == r["of"] == 5


def test_a_changed_test_selects_itself_and_nothing_reached_is_named(mini):
    r = TS.select(["tests/test_none.py", "nowhere/at_all.xyz"], mini)
    assert r["tests"] == ["tests/test_none.py"] and r["unreached"] == ["nowhere/at_all.xyz"]


def test_a_relative_import_is_an_edge(mini):
    """The dynamic sample's finding: `from .sibling import X` is how a package
    imports its own modules, and `gate_modules` reads absolute imports only."""
    pkg = mini / "adaptive_apex" / "pkg"
    (pkg / "sib.py").write_text("X = 1\n")
    (pkg / "sub").mkdir()
    (pkg / "sub" / "__init__.py").write_text("")
    (pkg / "sub" / "deep.py").write_text("Y = 1\n")
    (pkg / "rel.py").write_text("from .sib import X\nfrom .sub.deep import Y\nfrom . import lone\n")
    (mini / "tests" / "test_rel.py").write_text("from adaptive_apex.pkg import rel\n")
    for path in ("sib.py", "sub/deep.py", "lone.py"):
        assert "tests/test_rel.py" in TS.select([f"adaptive_apex/pkg/{path}"], mini)["tests"], path


def test_a_file_the_harness_reads_and_a_root_package_marker_reach_everything(mini):
    (mini / "adaptive_apex" / "pkg" / "harn.py").write_text('D = "planted.json"\n')
    (mini / "planted.json").write_text("{}")
    assert TS.select(["planted.json"], mini)["whole_suite"] == ["planted.json"]
    assert TS.select(["adaptive_apex/__init__.py"], mini)["whole_suite"] == ["adaptive_apex/__init__.py"]


def test_a_module_a_test_names_as_a_path_string_is_reached(mini):
    """The class amos-assistant measured (R-SUITE-TIME §7, Rothermel and Harrold 1996):
    a test that reads a module's source by path, without importing it."""
    (mini / "tests" / "test_reads_src.py").write_text('SRC = REPO / "x" / "adaptive_apex/pkg/lone.py"\n')
    assert "tests/test_reads_src.py" in TS.select(["adaptive_apex/pkg/lone.py"], mini)["tests"]


def test_the_selector_stays_outside_what_names_every_gate():
    """The self-test runs under the executor loop, and the store-write census follows
    what a loop's code names: `release_gates` must not enter that closure."""
    for mod in ("test_select", "import_graph"):
        src = (REPO / "adaptive_apex" / "governance" / f"{mod}.py").read_text(encoding="utf-8")
        assert "import release_gates" not in src


def test_release_gates_keeps_the_names_it_lent():
    from adaptive_apex.governance import import_graph as IG
    from adaptive_apex.governance import release_gates as RG
    assert RG.closure is IG.closure and RG.gate_modules is IG.gate_modules and RG.module_file is IG.module_file


def test_an_unknown_arm_is_refused(mini):
    with pytest.raises(ValueError):
        TS.Index(mini, "some")


def test_the_estates_own_gate_reads_its_replay_against_this_selector():
    src = (REPO / "scripts" / "mc_cl554_suite_time.py").read_text(encoding="utf-8")
    assert "selector_version" in src and "ae24543896da5e468581886380cb19eb2c6f3387" in src


# ------------------------------------------------------------- the gate record
class _Blobs:
    def __init__(self):
        self.b = {("c1", "scripts/mc_a.py"): b"x=1\n", ("c1", "scripts/mc_d.py"): b"# dated\n",
                  ("c1", "scripts/mc_r.py"): b"x=1\n", ("c1", "scripts/mc_s.py"): b"x=1\n"}

    def __call__(self, c, g):
        return self.b.get((c, g))


def _signal(t):
    return {"date_flags": ["--on"] if "dated" in t else []}


@pytest.fixture
def rec(tmp_path):
    blobs = _Blobs()
    path = tmp_path / "v.jsonl"
    res = {"scripts/mc_a.py": {"verdict": "GREEN"}, "scripts/mc_d.py": {"verdict": "GREEN"},
           "scripts/mc_r.py": {"verdict": "RED"}, "scripts/mc_s.py": {"verdict": "GREEN"}}
    GV.write(GV.rows_for(res, commit="c1", on="2026-11-01", side="base", read_blob=blobs, signal=_signal), path)
    sel = {"gates": {g: ["m"] for g in res}, "other": 1}

    def go(on="2026-11-01", side="base", declared=(), commit="c1"):
        return GV.split(sel, commit=commit, on=on, side=side, read_blob=blobs, signal=_signal,
                        declared=declared, rows=GV.read(path))
    return blobs, go, path


def test_a_green_on_record_is_read_and_a_red_never_is(rec):
    _b, go, _p = rec
    todo, reused = go()
    assert sorted(reused) == ["scripts/mc_a.py", "scripts/mc_d.py", "scripts/mc_s.py"]
    assert list(todo["gates"]) == ["scripts/mc_r.py"] and todo["other"] == 1
    assert reused["scripts/mc_a.py"]["verdict"] == "GREEN" and reused["scripts/mc_a.py"]["selected_for"] == ["m"]


def test_an_edited_gate_runs_again_but_a_line_ending_is_no_edit(rec):
    """The note's B4, and an export carries CRLF where git carries LF."""
    b, go, _p = rec
    b.b[("c1", "scripts/mc_a.py")] = b"x=1\r\n"
    assert "scripts/mc_a.py" in go()[1]
    b.b[("c1", "scripts/mc_a.py")] = b"x=2\n"
    assert "scripts/mc_a.py" in go()[0]["gates"]


def test_another_commit_runs_again_and_a_dated_gate_only_reads_its_own_date(rec):
    b, go, _p = rec
    b.b[("c2", "scripts/mc_a.py")] = b"x=1\n"
    assert not go(commit="c2")[1]
    later = go(on="2026-11-02")
    # R-CL604-1 (Hussain, ledger addendum 1113): no GREEN crosses a day, so the undated gate runs again too
    assert "scripts/mc_d.py" in later[0]["gates"] and "scripts/mc_a.py" in later[0]["gates"]


def test_a_gate_declaring_live_state_is_never_read(rec):
    assert "scripts/mc_s.py" in rec[1](declared=("scripts/mc_s.py",))[0]["gates"]


def test_as_ruled_no_green_is_read_on_a_later_day_at_either_side(rec):
    """R-CL604-1, Hussain "yes" (ledger addendum 1113): a GREEN is reused only on the day it was earned."""
    _b, go, _p = rec
    assert "scripts/mc_a.py" in go(on="2026-11-01", side="head")[1]
    assert "scripts/mc_a.py" in go(on="2026-11-02", side="head")[0]["gates"]
    assert "scripts/mc_a.py" in go(on="2026-11-02", side="base")[0]["gates"]


def test_the_head_is_bounded_tighter_than_the_base(rec, monkeypatch):
    """The age bounds of R-SUITE-TIME section 4, as they read with cross-day reuse set back on (the twin of the
    ruling above): the head reads two days, the base fourteen."""
    monkeypatch.setattr(GV, "CROSS_DAY_REUSE", True)
    _b, go, _p = rec
    assert "scripts/mc_a.py" in go(on="2026-11-03", side="head")[1]
    assert "scripts/mc_a.py" in go(on="2026-11-04", side="head")[0]["gates"]
    assert "scripts/mc_a.py" in go(on="2026-11-15", side="base")[1]
    assert "scripts/mc_a.py" in go(on="2026-11-16", side="base")[0]["gates"]
    assert "scripts/mc_a.py" in go(on="2026-10-31", side="base")[0]["gates"]     # a date before the run


def test_a_newer_red_cancels_an_older_green(rec):
    b, go, p = rec
    GV.write(GV.rows_for({"scripts/mc_a.py": {"verdict": "RED"}}, commit="c1", on="2026-11-01", side="base",
                         read_blob=b, signal=_signal), p)
    assert "scripts/mc_a.py" in go()[0]["gates"]


def test_a_reused_result_is_not_recorded_again_so_its_age_stays_true(rec):
    b, go, _p = rec
    assert GV.rows_for(go()[1], commit="c1", on="2026-11-05", side="base", read_blob=b, signal=_signal) == []


def test_the_close_runs_only_what_is_not_on_record_and_merges_the_two(monkeypatch):
    import contextlib
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import repo_watch
    from adaptive_apex.governance import sealed_suite as SS
    ran = []

    class FakeRelease:
        @staticmethod
        def _hermetic_release(commit, on, with_artifacts):
            ran.append(("export", commit))
            return Path(".")

    monkeypatch.setattr(repo_watch, "watched", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(HC, "_tools_module", lambda name: FakeRelease)
    monkeypatch.setattr(SS, "carry_history", lambda *a: None)
    monkeypatch.setattr(GV, "write", lambda rows, path=None: True)
    monkeypatch.setattr(GV, "rows_for", lambda *a, **k: [])
    monkeypatch.setattr(RG, "run_gates", lambda where, sel, python, on, **_kw: {g: {"verdict": "RED"} for g in sel["gates"]})

    def split(sel, commit, on, side, repo):
        if side == "base":
            return {**sel, "gates": {}}, {g: {"verdict": "GREEN", "reused": {}} for g in sel["gates"]}
        return sel, {}

    monkeypatch.setattr(HC, "_gates_to_run", split)
    head, base = HC.run_fold_gates({"head": "h", "base": "b"}, {"gates": {"scripts/mc_a.py": ["m"]}}, "2026-11-04")
    assert head["scripts/mc_a.py"]["verdict"] == "RED" and base["scripts/mc_a.py"]["verdict"] == "GREEN"
    assert ran == [("export", "h")], "a side wholly on record takes not even an export"


def test_a_record_that_cannot_be_read_runs_every_gate(monkeypatch):
    monkeypatch.setattr(GV, "split", lambda *a, **k: (_ for _ in ()).throw(ValueError("torn")))
    sel = {"gates": {"scripts/mc_a.py": ["m"]}}
    assert HC._gates_to_run(sel, "HEAD", "2026-11-04", "head", REPO) == (sel, {})


# ------------------------------------------------------------- the close's run
def test_the_close_runs_in_parallel_but_one_file_and_a_node_list_stay_serial():
    assert HC._parallel_args(["tests/a.py", "tests/b.py"], 8)[:4] == ["-n", "8", "--dist", "worksteal"]
    assert HC._parallel_args(["tests/a.py"], 8) is None
    assert HC._parallel_args(["tests/a.py", "tests/b.py"], 0) is None
    assert HC._parallel_args(["tests/a.py::x", "tests/b.py::y"], 8) is None


def test_the_test_that_only_runs_serially_is_deselected_and_run_after(monkeypatch):
    node = HC.SERIAL_ONLY[0]
    assert node.split("::")[0] in REPO.joinpath(node.split("::")[0]).as_posix()
    calls = []

    class R:
        returncode = 0
        stdout = "1 passed in 1s"
        stderr = ""

    # F241 / CL-899: the selection reaches pytest by file, which lives only while the run does,
    # so the stand-in reads it at the launch; the options are still read off the launch line
    from adaptive_apex.governance import pytest_launch as PL
    monkeypatch.setattr(HC.subprocess, "run",
                        lambda argv, **k: calls.append((argv, PL.selection_of(argv))) or R())
    ok, tail, failed = HC.run_pytest([node.split("::")[0], "tests/b.py"], REPO, workers=8)
    assert ok and failed == [] and "then serially" in tail
    assert "--deselect" in calls[0][0] and "-n" in calls[0][0]
    assert calls[0][1] == [node.split("::")[0], "tests/b.py"]
    assert "-n" not in calls[1][0] and calls[1][1] == [node]


def test_a_parallel_run_that_dies_names_what_it_last_finished():
    said = HC._run_died(1, ["[gw3] [ 12%] PASSED tests/x.py::y"], "", lambda n: n)
    assert "tests/x.py::y" in said and "parallel" in said


def test_a_red_is_confirmed_serially_at_head():
    """A red seen only under parallel load is cleared: `rerun_at_head` names node ids."""
    assert HC._parallel_args(["tests/x.py::y", "tests/z.py::w"], HC.CLOSE_WORKERS) is None


def test_the_regex_stays_additive_and_a_closure_failure_keeps_it(monkeypatch, tmp_path):
    (tmp_path / "test_named.py").write_text("from adaptive_apex.pkg import leaf\n")
    monkeypatch.setattr(TS, "index_for", lambda root: None)
    monkeypatch.setattr(TS, "select", lambda *a, **k: {"tests": ["tests/test_by_closure.py"]})
    got = HC.select_tests(["adaptive_apex/pkg/leaf.py"], extra=["tests/test_extra.py"])
    assert "tests/test_by_closure.py" in got and "tests/test_extra.py" in got
    monkeypatch.setattr(TS, "select", lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    assert "tests/test_extra.py" in HC.select_tests(["adaptive_apex/pkg/leaf.py"], extra=["tests/test_extra.py"])


def test_the_nightlys_per_cluster_look_keeps_the_regex(monkeypatch):
    """`tests/test_health_nightly_smoke.py` found this: the nightly runs each open
    cluster's selected tests, so the closure's size landed on it as well as on the close."""
    monkeypatch.setattr(TS, "select", lambda *a, **k: pytest.fail("the closure was read"))
    assert "tests/test_extra.py" in HC.select_tests(["adaptive_apex/pkg/leaf.py"], extra=["tests/test_extra.py"],
                                                    closure=False)
    src = (REPO / "adaptive_apex" / "health" / "assignment_health.py").read_text(encoding="utf-8")
    assert "closure=False" in src


def test_the_close_builds_one_index_per_process(monkeypatch, tmp_path):
    """The nightly's `handoff_check.verify` calls `select_tests` once per cluster, and
    an index takes about 20 s: per call, it pushed the nightly past its budget."""
    builds = []

    class Fake:
        def __init__(self, root):
            builds.append(root)

    monkeypatch.setattr(TS, "Index", Fake)
    monkeypatch.setattr(TS, "_INDEXES", {})
    monkeypatch.setattr(TS, "select", lambda *a, **k: {"tests": []})
    for _ in range(3):
        HC.select_tests(["adaptive_apex/pkg/leaf.py"])
    assert len(builds) == 1
    assert TS.index_for(tmp_path) is TS.index_for(tmp_path) and len(builds) == 2


def test_the_self_test_reads_the_same_selector(mini, monkeypatch):
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        import run_module_selftest as M
    finally:
        sys.path.remove(str(REPO / "scripts"))
    assert M.tests_importing(str(mini), "pkg/leaf.py") == []
    assert M.tests_reaching(str(mini), "pkg/leaf.py") == ["tests/test_chain.py"]


# ------------------------------------------------------------- the durations
def test_a_tests_phases_are_summed_by_node_id_in_any_order():
    c = TD.Collector()
    for nid, d in (("t.py::a", 1.0), ("t.py::b", 2.0), ("u.py::c", 0.1), ("t.py::a", 0.5), ("t.py::b", 0.25),
                   ("t.py::a", None)):
        c.add(nid, d)
    row = c.row(t=1.0, wall_s=2.04, commit="c", workers=4, lane="hermetic")
    assert row["slow"] == {"t.py::a": 1.5, "t.py::b": 2.25}
    assert row["files"] == {"t.py": {"n": 2, "s": 3.75}, "u.py": {"n": 1, "s": 0.1}}
    assert (row["tests"], row["workers"], row["lane"], row["wall_s"]) == (3, 4, "hermetic", 2.0)


def test_the_store_round_trips_skips_a_torn_line_and_a_failed_write_never_raises(tmp_path):
    p = tmp_path / "d.jsonl"
    c = TD.Collector()
    c.add("t.py::a", 3.0)
    assert TD.write(c.row(t=1.0, wall_s=1.0, commit=None, workers=None, lane=None), p)
    with p.open("a", encoding="utf-8") as fh:
        fh.write("not json\n")
    rows = TD.read(p)
    assert len(rows) == 1 and TD.slowest(rows)[0]["id"] == "t.py::a"
    assert TD.slowest(rows, by_file=True)[0]["id"] == "t.py"
    assert TD.write({"a": 1}, tmp_path / "d.jsonl" / "under_a_file") is False


def test_every_controller_session_records_and_a_worker_does_not():
    src = (REPO / "conftest.py").read_text(encoding="utf-8")
    assert "def pytest_runtest_logreport" in src and "_write_durations()" in src
    start = src.index("def pytest_sessionstart")
    assert src.index('hasattr(session.config, "workerinput")', start) < src.index("test_durations.Collector()", start)


# ------------------------------------------------------------- the drill's words
def test_the_drill_owes_the_closure_set_and_names_the_nightly_as_the_full_suite_proof():
    text = (REPO / "FIX_DRILL.md").read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.startswith("| 18 |"))
    assert "~~the FULL suite" in row and "closure set" in row.lower() and "tools/suite_time.py" in row
    assert "28.D" in row and "nightly" in row
    assert "closure set before and after" in " ".join(text[text.index("**SUITE**"):].split())
