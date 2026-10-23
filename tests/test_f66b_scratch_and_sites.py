"""F66 second fold (2026-10-14): CL-232 and CL-235.

CL-232 - a writer's WORKING files never live in a record folder, a record is
published whole or not at all, and a writer never deletes a path it did not
create in the same call. CL-235 - the in-place census counts WRITE SITES, so a
gate that names `gate_report` is no longer exempt as a whole.

Every test plants its own world; the live-tree tests at the end read the
committed estate. Research note `research/R-F66b-scratch-and-sites.md`; gate
`scripts/mc_f66b_scratch_and_sites.py`.
"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import types

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import gate_report

REPO = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture
def estate(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setattr(gate_report, "REPO", repo)
    monkeypatch.setattr(gate_report, "ARTIFACTS", repo / "artifacts")
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    monkeypatch.setattr(gate_report, "FOLDER_RENAME_DELAYS_S", (0.0, 0.0, 0.0))
    return repo


def _sharing_refusal():
    """What Windows raises for a rename refused by an open handle: the
    winerror is set through OSError's own constructor (on Windows it maps 5
    to PermissionError, errno 13; elsewhere errno 13 alone is the refusal)."""
    return OSError(13, "Access is denied", None, 5)


# --------------------------------------------------------------------------
# one record file: whole or absent, never over another
# --------------------------------------------------------------------------

def test_a_publish_that_dies_before_the_link_leaves_no_record_and_the_next_is_whole(estate, monkeypatch):
    out = estate / "artifacts" / "g" / "result.json"

    def die(*a, **k):
        raise KeyboardInterrupt
    monkeypatch.setattr(gate_report.os, "link", die)
    with pytest.raises(KeyboardInterrupt):
        gate_report.write_record('{"v": 1}', out)
    assert not out.exists()                                  # never a torn record
    monkeypatch.undo()
    monkeypatch.setattr(gate_report, "REPO", estate)
    monkeypatch.setattr(gate_report, "ARTIFACTS", estate / "artifacts")
    assert gate_report.write_record('{"v": 1}', out) == out
    assert out.read_text(encoding="utf-8") == '{"v": 1}'
    assert not list(out.parent.glob("*.partial"))           # this call's own temporary removed


def test_the_publish_never_lands_on_an_existing_record(estate):
    out = estate / "artifacts" / "r.json"
    out.parent.mkdir(parents=True)
    out.write_text("first", encoding="utf-8")
    with pytest.raises(FileExistsError):
        gate_report._publish("second", out)
    assert out.read_text(encoding="utf-8") == "first"
    assert not list(out.parent.glob("*.partial"))


def test_the_published_bytes_equal_the_pre_fold_exclusive_create(estate):
    text = '{\n "a": 1,\n "b": [1, 2]\n}'
    a, b = estate / "artifacts" / "a.json", estate / "artifacts" / "b.json"
    gate_report._publish(text, a)
    with open(b, "x", encoding="utf-8") as fh:               # the route it replaced
        fh.write(text)
    assert a.read_bytes() == b.read_bytes()


def test_debris_a_killed_run_left_is_never_reused_or_deleted(estate):
    out = estate / "artifacts" / "r" / "summary.json"
    out.parent.mkdir(parents=True)
    debris = out.parent / f".summary.json.{os.getpid()}-0.partial"
    debris.write_text("left by a run TerminateProcess killed", encoding="utf-8")
    gate_report.write_record('{"v": 2}', out)
    assert out.read_text(encoding="utf-8") == '{"v": 2}'
    assert debris.read_text(encoding="utf-8") == "left by a run TerminateProcess killed"


def test_a_link_refused_by_a_reader_is_retried(estate, monkeypatch):
    real, calls = os.link, []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) < 3:
            raise _sharing_refusal()
        return real(src, dst)
    monkeypatch.setattr(gate_report.os, "link", flaky)
    monkeypatch.setattr("adaptive_apex.runtime.durable_replace.RETRY_DELAYS_S", (0.0,) * 7)
    out = estate / "artifacts" / "x.json"
    gate_report._publish("t", out)
    assert out.read_text(encoding="utf-8") == "t" and len(calls) == 3


# --------------------------------------------------------------------------
# a record SET (rows + summary): one folder rename, or the earlier kept whole
# --------------------------------------------------------------------------

FILES = {"rows.jsonl": "r1\nr2\n", "summary.json": '{"n": 2}'}


def test_a_record_set_is_published_whole(estate):
    d = estate / "artifacts" / "cf" / "2026-10-14" / "rt20"
    r = gate_report.write_record_set(FILES, d)
    assert r == {"status": "published", "scratch": None}
    assert sorted(p.name for p in d.iterdir()) == ["rows.jsonl", "summary.json"]
    assert not list(d.parent.glob(".*partial"))


def test_the_same_set_again_writes_nothing(estate):
    d = estate / "artifacts" / "cf" / "rt20"
    gate_report.write_record_set(FILES, d)
    before = {p.name: p.stat().st_mtime_ns for p in d.iterdir()}
    assert gate_report.write_record_set(FILES, d)["status"] == "same"
    assert {p.name: p.stat().st_mtime_ns for p in d.iterdir()} == before


def test_a_set_that_differs_leaves_the_record_whole_and_keeps_the_run_in_scratch(estate, capsys):
    d = estate / "artifacts" / "cf" / "rt20"
    gate_report.write_record_set(FILES, d)
    r = gate_report.write_record_set({"rows.jsonl": "r9\n", "summary.json": '{"n": 2}'}, d)
    assert r["status"] == "kept_earlier"
    assert (d / "rows.jsonl").read_text(encoding="utf-8") == "r1\nr2\n"
    assert (pathlib.Path(r["scratch"]) / "rows.jsonl").read_text(encoding="utf-8") == "r9\n"
    assert "kept whole" in capsys.readouterr().err


def test_a_set_is_completed_only_where_what_it_holds_agrees(estate):
    d = estate / "artifacts" / "cf" / "rt20"
    d.mkdir(parents=True)
    (d / "rows.jsonl").write_bytes(b"r1\r\nr2\r\n")                   # line endings aside
    assert gate_report.write_record_set(FILES, d)["status"] == "completed"
    assert (d / "summary.json").read_text(encoding="utf-8") == '{"n": 2}'
    e = estate / "artifacts" / "cf" / "rt33"
    e.mkdir(parents=True)
    (e / "rows.jsonl").write_text("other\n", encoding="utf-8")
    assert gate_report.write_record_set(FILES, e)["status"] == "kept_earlier"
    assert not (e / "summary.json").exists()                 # never one run's summary beside another's rows


def test_a_racing_publish_loses_to_the_folder_that_won(estate, monkeypatch):
    d = estate / "artifacts" / "cf" / "rt20"
    real = os.rename

    def racer(src, dst):
        pathlib.Path(dst).mkdir(parents=True)
        (pathlib.Path(dst) / "rows.jsonl").write_text("theirs\n", encoding="utf-8")
        (pathlib.Path(dst) / "summary.json").write_text("{}", encoding="utf-8")
        return real(src, dst)
    monkeypatch.setattr(gate_report.os, "rename", racer)
    assert gate_report.write_record_set(FILES, d)["status"] == "kept_earlier"
    assert (d / "rows.jsonl").read_text(encoding="utf-8") == "theirs\n"
    assert not list(d.parent.glob(".*partial"))


def test_a_rename_refused_by_a_reader_is_retried_then_kept_in_scratch_never_lost(estate, monkeypatch):
    d = estate / "artifacts" / "cf" / "rt20"
    real, calls = os.rename, []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) < 2:
            raise _sharing_refusal()
        return real(src, dst)
    monkeypatch.setattr(gate_report.os, "rename", flaky)
    assert gate_report.write_record_set(FILES, d)["status"] == "published" and len(calls) == 2

    def refuse(src, dst):
        raise _sharing_refusal()
    monkeypatch.setattr(gate_report.os, "rename", refuse)
    e = estate / "artifacts" / "cf" / "rt33"
    r = gate_report.write_record_set(FILES, e)
    assert r["status"] == "unpublished" and not e.exists()
    assert (pathlib.Path(r["scratch"]) / "rows.jsonl").read_text(encoding="utf-8") == FILES["rows.jsonl"]
    assert not list(e.parent.glob(".*partial"))


def test_an_error_no_reader_explains_is_raised_without_a_retry(estate, monkeypatch):
    calls = []

    def bad(src, dst):
        calls.append(1)
        raise OSError(22, "The parameter is incorrect", None, 87)
    monkeypatch.setattr(gate_report.os, "rename", bad)
    with pytest.raises(OSError):
        gate_report.write_record_set(FILES, estate / "artifacts" / "cf" / "rt20")
    assert len(calls) == 1
    assert not list((estate / "artifacts" / "cf").glob(".*partial"))


def test_a_set_outside_the_artifacts_folder_is_written_plainly(estate, tmp_path):
    d = tmp_path / "elsewhere"
    assert gate_report.write_record_set(FILES, d)["status"] == "published"
    assert gate_report.write_record_set({"rows.jsonl": "new\n"}, d)["status"] == "published"
    assert (d / "rows.jsonl").read_text(encoding="utf-8") == "new\n"


# --------------------------------------------------------------------------
# a run's working directory
# --------------------------------------------------------------------------

def test_a_scratch_run_is_outside_the_repository_emptied_on_entry_and_kept(estate, tmp_path):
    with gate_report.ScratchRun("counterfactual/2026-10-14/rt20") as d:
        assert not d.resolve().is_relative_to(estate.resolve())
        (d / "scratch_pool_1.jsonl").write_text("x\n", encoding="utf-8")
    assert (d / "scratch_pool_1.jsonl").exists()             # kept for inspection
    with gate_report.ScratchRun("counterfactual/2026-10-14/rt20") as d2:
        assert d2 == d and list(d2.iterdir()) == []          # the next run starts empty


def test_a_second_live_run_of_one_name_is_refused_and_clears_nothing(estate):
    first = gate_report.ScratchRun("counterfactual/x")
    d = first.start()
    (d / "isolation_1.json").write_text("{}", encoding="utf-8")
    try:
        with pytest.raises(gate_report.ScratchBusy):
            gate_report.ScratchRun("counterfactual/x").start()
        assert (d / "isolation_1.json").exists()
    finally:
        first.close()
    gate_report.ScratchRun("counterfactual/x").start()       # free once the first ends


def test_a_scratch_run_cannot_leave_its_root_or_point_into_the_repository(estate, monkeypatch):
    for bad in ("../x", "/abs", ""):
        with pytest.raises(ValueError):
            gate_report.scratch_dir(bad)
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(estate / "inside"))
    with pytest.raises(ValueError):
        gate_report.ScratchRun("r").start()


# --------------------------------------------------------------------------
# the re-judge driver, run for real with only the judging stubbed
# --------------------------------------------------------------------------

def _driver(repo, scratch, killed_at=None, version=0):
    spec = importlib.util.spec_from_file_location(
        f"cfr_{id(repo)}_{version}", REPO / "scripts" / "counterfactual_cost_rejudge.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.REPO = repo
    m.candidate_cells = lambda cost, eff: [("A", "1h", "f"), ("B", "1h", "f"), ("C", "1h", "f")]
    state = {}

    class P:
        def __init__(self, n, initializer=None, initargs=()):
            self.n, self.i, self.a = n, initializer, initargs

        def __enter__(self):
            for k in range(self.n):
                state["pid"] = 100 + k
                self.i(*self.a)
            return self

        def __exit__(self, *e):
            return False

        def imap(self, fn, cells, chunksize=1):
            for j, c in enumerate(cells):
                state["pid"] = 100 + j % self.n
                yield fn(c)

    def init(sd, *a):
        state.setdefault("dirs", {})[state["pid"]] = sd
        (pathlib.Path(sd) / f"isolation_{state['pid']}.json").write_text('{"proven": true}', encoding="utf-8")

    def one(cell):
        if cell[0] == killed_at:
            raise KeyboardInterrupt
        d = pathlib.Path(state["dirs"][state["pid"]])
        with open(d / f"scratch_pool_{state['pid']}.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"trial_id": cell[0]}) + "\n")
        return "judged_fail", {"cell": list(cell), "v": version}
    m.Pool, m._init_worker, m._one_cell = P, init, one
    return m


@pytest.fixture
def driver_estate(estate, monkeypatch):
    monkeypatch.setitem(sys.modules, "loop_background", types.SimpleNamespace(EFFECTS={}))
    return estate


def test_the_rejudge_keeps_no_working_file_in_the_record_folder(driver_estate, capsys):
    s = _driver(driver_estate, None).rejudge(20.0, "2026-10-14/rt20", None, "2026-10-14", 2)
    rec = driver_estate / "artifacts" / "counterfactual" / "2026-10-14" / "rt20"
    assert sorted(p.name for p in rec.iterdir()) == ["rows.jsonl", "summary.json"]
    assert s["record"]["status"] == "published"
    summ = json.loads((rec / "summary.json").read_text(encoding="utf-8"))
    assert summ["scratch"]["proofs"] == 2 and summ["scratch"]["pool_lines"] == 3
    assert summ["isolation"]["workers"] == 2


def test_a_differing_rerun_of_one_tag_leaves_the_record_and_its_files(driver_estate, capsys):
    _driver(driver_estate, None, version=0).rejudge(20.0, "t/rt20", None, "2026-10-14", 2)
    rec = driver_estate / "artifacts" / "counterfactual" / "t" / "rt20"
    before = {p.name: p.read_bytes() for p in rec.iterdir()}
    s = _driver(driver_estate, None, version=1).rejudge(20.0, "t/rt20", None, "2026-10-14", 2)
    assert s["record"]["status"] == "kept_earlier"
    assert {p.name: p.read_bytes() for p in rec.iterdir()} == before


def test_a_killed_rejudge_leaves_nothing_in_the_record_folder(driver_estate):
    with pytest.raises(KeyboardInterrupt):
        _driver(driver_estate, None, killed_at="B").rejudge(20.0, "t/rt20", None, "2026-10-14", 2)
    assert not (driver_estate / "artifacts" / "counterfactual" / "t").exists()


def test_the_commitment_does_not_depend_on_pids_or_order(tmp_path):
    cfr = importlib.util.spec_from_file_location("cfr_c", REPO / "scripts" / "counterfactual_cost_rejudge.py")
    m = importlib.util.module_from_spec(cfr)
    cfr.loader.exec_module(m)
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(), b.mkdir()
    (a / "scratch_pool_1.jsonl").write_text("x\ny\n", encoding="utf-8")
    (a / "scratch_pool_2.jsonl").write_text("z\n", encoding="utf-8")
    (b / "scratch_pool_77.jsonl").write_text("z\ny\nx\n", encoding="utf-8")
    ca, cb = m.scratch_commitment(a, "n", "r\n"), m.scratch_commitment(b, "n", "r\r\n")
    assert ca == cb
    assert m.scratch_commitment(a, "n", "other\n")["rows_sha256"] != ca["rows_sha256"]


def test_no_writer_of_the_counterfactual_folder_unlinks_or_writes_its_record_in_place():
    src = (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    assert ".unlink(" not in src and "ScratchRun(" in src and "write_record_set(" in src
    weekly = (REPO / "scripts" / "cost_sensitivity_weekly.py").read_text(encoding="utf-8")
    assert "gate_report.write_record(" in weekly and '"record": (s.get("record")' in weekly
    for gate in ("mc_judge_fill_cost_configs.py", "mc_cost_wiring_proposal.py"):
        g = (REPO / "scripts" / gate).read_text(encoding="utf-8")
        assert "ScratchRun(" in g and 'OUT / "scratch' not in g and 'OUT / "sandbox"' not in g


# --------------------------------------------------------------------------
# CL-235: the census by write site
# --------------------------------------------------------------------------

def test_a_write_quoted_in_a_comment_or_dumped_to_stdout_is_not_a_site():
    src = ('# was: open("artifacts/x.json", "w")\n'
           'json.dump(res, sys.stdout, indent=1)\n'
           'json.dump(res, fh)\n')
    assert [n for n, _ in gate_report.write_sites(src)] == [3]


def _census_repo(tmp_path, gates):
    r = tmp_path / "c"
    (r / "scripts").mkdir(parents=True)
    for n, s in gates.items():
        (r / "scripts" / n).write_text(s, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=r, env=git_env.scrubbed())
    subprocess.run(["git", "add", "-A"], cwd=r, env=git_env.scrubbed())
    return r


def test_a_migrated_gate_with_one_raw_write_stays_in_the_backlog(tmp_path):
    r = _census_repo(tmp_path, {"mc_x.py": 'from adaptive_apex.governance import gate_report\n'
                                           'gate_report.write_record(t, "artifacts/x.json")\n'
                                           'open("artifacts/y.json", "w").write(t)\n'})
    assert gate_report.in_place_writers(r) == ["mc_x.py"]


def test_a_declared_site_exempts_only_itself_and_an_edit_undeclares_it(tmp_path, monkeypatch):
    site = 'Path(tmp, "w.json").write_text(t, encoding="utf-8")'
    r = _census_repo(tmp_path, {"mc_d.py": f'# artifacts/d\n{site}\n',
                                "mc_e.py": f'# artifacts/e\n{site}  # edited\n'})
    monkeypatch.setattr(gate_report, "NON_RECORD_SITES",
                        {"mc_d.py": {site: "a temp world"}, "mc_e.py": {site: "a temp world"}})
    assert gate_report.in_place_writers(r) == ["mc_e.py"]


def test_a_declaration_that_matches_no_site_is_stale(tmp_path, monkeypatch):
    r = _census_repo(tmp_path, {"mc_s.py": "# artifacts\n"})
    monkeypatch.setattr(gate_report, "NON_RECORD_SITES", {"mc_s.py": {"gone()": "x"}, "mc_z.py": {}})
    assert gate_report.stale_site_declarations(r) == ["mc_s.py: gone()", "mc_z.py: the gate is gone"]


def test_the_live_declarations_are_all_current():
    assert gate_report.stale_site_declarations(REPO) == []
    for gate, sites in gate_report.NON_RECORD_SITES.items():
        assert sites and all(why.strip() for why in sites.values()), gate


def test_the_five_gates_that_joined_after_the_first_fold_are_migrated():
    for gate in gate_report.MIGRATED_F66B:
        src = (REPO / "scripts" / gate).read_text(encoding="utf-8")
        assert "gate_report.write_record(" in src, gate
        assert gate_report.write_sites(src) == [], gate
        assert gate not in gate_report.LEGACY_IN_PLACE
