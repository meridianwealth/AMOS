"""CL-706 part 3 (F140-CLOSE-COST, session A9, 2026-11-16): one recorded baseline per commit.

Ruling: ledger note under addendum 1184 ("RECOMMENDATION TAKEN"), its (3). Research and the gap:
research/R-CL706-per-commit-baseline.md. Every controller session already writes a row to
`data/governance/test_durations.jsonl` keyed by commit; these tests pin that the row now carries
which tests FAILED, whether the tree WAS its commit (G2), and whether the run covered whole files
(G3), and that `baseline_at` reads a red as k of n clean runs, never as a verdict.

Every test here is pure: no store is written and no pytest is spawned."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

from adaptive_apex.governance import test_durations as TD

C = "c0ffee" * 6 + "abcd"


def _row(failed=(), *, clean=True, whole=True, ran=("tests/test_a.py::t1", "tests/test_a.py::t2"),
         commit=C, t=1.0, cap=None):
    c = TD.Collector()
    for n in ran:
        c.add(n, 0.1, failed=n in failed)
    kw = {} if cap is None else {"failed_cap": cap}
    return c.row(t=t, wall_s=1.0, commit=commit, workers=None, lane="hermetic",
                 clean=clean, whole_files=whole, **kw)


def test_plant_a_red_at_a_clean_commit_is_recorded_and_read():
    """RED on 4016f166+b6c9dcfd: the row kept no outcome, so no reader could say a test was red at C."""
    r = _row(failed=("tests/test_a.py::t1",))
    assert r["failed"] == ["tests/test_a.py::t1"] and r["clean"] is True and r["whole_files"] is True
    b = TD.baseline_at([r], C, ["tests/test_a.py::t1", "tests/test_a.py::t2"])
    assert b["tests/test_a.py::t1"]["verdict"] == TD.RED and (b["tests/test_a.py::t1"]["red"], b["tests/test_a.py::t1"]["of"]) == (1, 1)
    assert b["tests/test_a.py::t2"]["verdict"] == TD.NOT_RED


def test_twin_a_dirty_run_is_never_its_commits_baseline():
    """G2: a builder's run is HEAD plus edits; its reds are not the base's."""
    r = _row(failed=("tests/test_a.py::t1",), clean=False)
    assert TD.baseline_at([r], C, ["tests/test_a.py::t1"])["tests/test_a.py::t1"]["verdict"] == TD.UNRECORDED


def test_a_partial_run_names_its_reds_but_vouches_for_nothing_else():
    """G3: -k, node ids or --deselect: a test not among the failures may simply not have run."""
    r = _row(failed=("tests/test_a.py::t1",), whole=False)
    b = TD.baseline_at([r], C, ["tests/test_a.py::t1", "tests/test_a.py::t2"])
    assert b["tests/test_a.py::t1"]["verdict"] == TD.RED
    assert b["tests/test_a.py::t2"]["verdict"] == TD.UNKNOWN


def test_a_test_whose_file_did_not_run_is_unknown_not_green():
    r = _row()
    assert TD.baseline_at([r], C, ["tests/test_b.py::t9"])["tests/test_b.py::t9"]["verdict"] == TD.UNKNOWN


def test_a_flaky_red_reads_as_k_of_n_never_as_one_verdict():
    """Luo et al. 2014 (A): one recorded red can be noise, so every clean run is counted."""
    rows = [_row(failed=("tests/test_a.py::t1",), t=1.0), _row(t=2.0), _row(t=3.0)]
    b = TD.baseline_at(rows, C, ["tests/test_a.py::t1"])["tests/test_a.py::t1"]
    assert (b["verdict"], b["red"], b["of"]) == (TD.RED, 1, 3)


def test_a_cut_row_is_red_for_the_ids_it_lists_and_unknown_for_the_rest():
    ran = [f"tests/test_a.py::t{i}" for i in range(5)]
    r = _row(failed=tuple(ran[:4]), ran=ran, cap=2)
    assert r["failed_n"] == 4 and r["failed_cut"] is True and len(r["failed"]) == 2
    b = TD.baseline_at([r], C, ran)
    listed = set(r["failed"])
    for n in ran:
        assert b[n]["verdict"] == (TD.RED if n in listed else TD.UNKNOWN)


def test_another_commits_rows_say_nothing_about_this_one():
    r = _row(failed=("tests/test_a.py::t1",), commit="f" * 40)
    assert TD.baseline_at([r], C, ["tests/test_a.py::t1"])["tests/test_a.py::t1"]["verdict"] == TD.UNRECORDED


def test_old_rows_without_the_new_fields_are_never_read_as_a_baseline():
    """2,740 rows before this build carry no `clean`: absence is not cleanliness."""
    r = _row(failed=())
    for k in ("clean", "whole_files", "failed", "failed_n", "failed_cut"):
        r.pop(k)
    assert TD.baseline_at([r], C, ["tests/test_a.py::t1"])["tests/test_a.py::t1"]["verdict"] == TD.UNRECORDED


def test_clean_ignores_the_live_store_junctions_and_lock_files_only():
    assert TD.tree_clean([" M data/x/y.jsonl", "?? artifacts/a.json", "?? MILESTONE_LEDGER.md.rwlock",
                          "?? data/governance/q.lock"]) is True
    assert TD.tree_clean([]) is True
    assert TD.tree_clean([" M tools/x.py"]) is False
    assert TD.tree_clean(["?? tests/test_new.py"]) is False
    assert TD.tree_clean([" M MILESTONE_LEDGER.md"]) is False
    assert TD.tree_clean(None) is False                 # git could not answer: never clean


def test_whole_files_reads_every_way_a_session_selects_part_of_a_file():
    assert TD.whole_files(["tests/test_a.py", "tests"]) is True
    assert TD.whole_files(["tests/test_a.py::t1"]) is False
    assert TD.whole_files(["tests/test_a.py"], keyword="t1") is False
    assert TD.whole_files(["tests/test_a.py"], markexpr="slow") is False
    assert TD.whole_files(["tests/test_a.py"], deselect=["tests/test_a.py::t2"]) is False
    assert TD.whole_files(["tests/test_a.py"], lf=True) is False


def test_the_root_conftest_hook_passes_each_reports_failure_to_the_collector():
    """The hook is what feeds the record: a setup or call failure must reach `failed`."""
    spec = importlib.util.spec_from_file_location("_root_conftest_cl706",
                                                  Path(__file__).resolve().parents[1] / "conftest.py")
    src = spec.loader.get_source("_root_conftest_cl706")
    assert "failed=report.failed" in src
    assert "clean=" in src and "whole_files=" in src


def _suite_time():
    spec = importlib.util.spec_from_file_location("_suite_time_cl706",
                                                  Path(__file__).resolve().parents[1] / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_baseline_verb_reads_the_record_and_runs_nothing_without_run(capsys):
    st = _suite_time()
    rc = st.run_baseline(C, ["tests/test_a.py::t1", "tests/test_a.py::t2"], run=False,
                         rows=[_row(failed=("tests/test_a.py::t1",))])
    out = capsys.readouterr().out
    assert rc == 0 and "RED        1 of 1  tests/test_a.py::t1" in out and "NOT_RED" in out
    assert "never a verdict" in out


def test_the_baseline_verb_refuses_to_run_in_a_tree_that_is_not_the_commit(capsys, monkeypatch):
    """A run from a dirty or other tree would be recorded clean=False and serve no one: it says so."""
    st = _suite_time()
    monkeypatch.setattr(st.TD, "head_commit", lambda *a, **k: "f" * 40)
    rc = st.run_baseline(C, ["tests/test_a.py::t1"], run=True, rows=[])
    assert rc == 2 and "NOT RUN" in capsys.readouterr().out
