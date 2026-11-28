"""F237 / CL-891: a close's time is split between check T (the tests) and check G (the gates), and read back.

Plants first (research/R-CL891-close-phase-split.md). On HEAD a7a32eca, before the build, all 13 nodes then in
this file FAILED: `verify` took no `phase_f` and the reader did not exist. So no twin here was green on HEAD. A
TWIN below is the healthy path of the SAME mechanism (the old record's shape still read, the verdict unchanged),
and the tests that were green before and must stay green are the existing close tests, named in the note.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import handoff_check as HC

REPO = Path(__file__).resolve().parents[1]
GATE = "scripts/mc_a.py"


def _cp():
    from adaptive_apex.governance import close_phases as CP
    return CP


def _tool():
    spec = importlib.util.spec_from_file_location("handoff_check_tool_cl891", REPO / "tools" / "handoff_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ the world: one cluster, T then G, nothing live
def _world(tmp_path, monkeypatch, *, t_red_at_head=False, gate_raises=False):
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import gate_verdicts as GV
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import repo_watch
    from adaptive_apex.governance import sealed_suite as SS

    class FakeRelease:
        @staticmethod
        def _hermetic_release(commit, on, with_artifacts):
            return Path(".")

    def run_gates(where, sel, python, on, **_kw):
        if gate_raises:
            raise RuntimeError("the export died")
        return {g: {"verdict": RG.RED} for g in sel["gates"]}

    def to_run(sel, commit, on, side, repo, quiet=False):
        if side == "base":                           # the base is on record GREEN: the head's red is the fold's
            return {**sel, "gates": {}}, {g: {"verdict": RG.GREEN} for g in sel["gates"]}
        return sel, {}

    monkeypatch.setattr(repo_watch, "watched", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(HC, "_tools_module", lambda name: FakeRelease)
    monkeypatch.setattr(SS, "carry_history", lambda *a: None)
    monkeypatch.setattr(GV, "write", lambda rows, path=None: True)
    monkeypatch.setattr(GV, "rows_for", lambda *a, **k: [])
    monkeypatch.setattr(RG, "run_gates", run_gates)
    monkeypatch.setattr(HC, "_gates_to_run", to_run)
    monkeypatch.setattr(HC, "close_range", lambda a, **k: {"commits": ["c1"], "changed": ["adaptive_apex/x.py"],
                                                          "base": "b", "head": "h"})
    monkeypatch.setattr(HC, "_head_index", lambda rng, repo: {GATE: {"adaptive_apex/x.py"}})
    monkeypatch.setattr(HC, "attribute_fold_gates", lambda *a, **k: {})
    monkeypatch.setattr(HC, "_tests_static", lambda *a, **k: (None, {}))
    monkeypatch.setattr(HC, "FAIL_FAST", False)      # every cheap check fails in this bare world; G is asked anyway
    key = "F237-X"
    AS.hand(key, "s1", by="a", on="2026-11-20", rows=[], root=tmp_path)
    clusters = {key: SimpleNamespace(key=key, rows=(), files=("adaptive_apex/x.py",))}
    kw = dict(state=AS.load(tmp_path), clusters=clusters, open_rows=set(), ledger="", handoff_rows=[],
              known_cl=lambda i: False, is_commit_f=lambda t: False, is_ancestor_f=lambda t: False, head="h",
              select_f=lambda files, extra=(): ["tests/test_x.py"], at_head_f=lambda fs: (list(fs), []),
              tests_f=lambda ts: (False, "1 failed", ["tests/test_x.py::test_a"]),
              head_rerun_f=lambda ns: (list(ns) if t_red_at_head else []),
              open_rows_f=lambda: {}, rows_f=lambda: {}, run_tests=True, run_gates=True)
    return key, kw


WHOLE_CLOSE = ["T started", "T rerun at head started", "T rerun at head finished", "T finished",
               "G started", "G head started", "G head finished", "G base started", "G base finished",
               "G attribution started", "G attribution finished", "G finished"]


def test_plant_a_close_says_when_t_and_g_each_started_and_finished(tmp_path, monkeypatch):
    """PLANT: on HEAD `verify` took no `phase_f`, so T and G ran inside one 'verify' stamp and the record could
    not say which of them a long close's hours were."""
    key, kw = _world(tmp_path, monkeypatch)
    said = []
    v = HC.verify(key, phase_f=said.append, **kw)
    assert said == WHOLE_CLOSE
    assert v["checks"]["T"][0] is True and "G" in v["checks"]


def test_twin_a_close_asked_for_no_phases_reads_the_same_verdict(tmp_path, monkeypatch):
    """TWIN: the stamps only report. With and without them, every check reads the same."""
    key, kw = _world(tmp_path, monkeypatch)
    said = []
    assert HC.verify(key, **kw)["checks"] == HC.verify(key, phase_f=said.append, **kw)["checks"]
    assert said


def test_plant_the_stamps_read_back_as_seconds_for_t_and_for_g(tmp_path, monkeypatch):
    """PLANT, end to end: the words `verify` says, printed by the close's own line-maker one minute apart, read
    back as T 3 min and G 7 min, with G's sides and attribution each timed."""
    CP = _cp()
    key, kw = _world(tmp_path, monkeypatch)
    t0 = _dt.datetime(2026, 11, 20, 2, 0, 0)
    lines = [CP.stamp_line("verify", "started", t0)]

    def say(word):
        name, _, edge = word.rpartition(" ")
        lines.append(CP.stamp_line(name, edge, t0 + _dt.timedelta(minutes=len(lines))))

    HC.verify(key, phase_f=say, **kw)
    lines.append(CP.stamp_line("verify", "finished", t0 + _dt.timedelta(minutes=len(lines))))
    s = CP.split("HANDOFF CHECK ...\n" + "\n".join(lines) + "\n  ok  R  every row folded\n")
    assert s["seconds"]["T"] == 180 and s["seconds"]["G"] == 420
    assert s["seconds"]["T rerun at head"] == 60
    assert (s["seconds"]["G head"], s["seconds"]["G base"], s["seconds"]["G attribution"]) == (60, 60, 60)
    assert s["seconds"]["verify"] == 780
    assert s["other"] == {"verify": 180, "T": 120, "G": 240}
    assert s["unread"] == ["red cause"] and not s["at_least"]


def test_twin_a_green_selection_has_no_rerun_phase(tmp_path, monkeypatch):
    """TWIN: T green in the live tree runs nothing at HEAD, so no re-run phase is stamped (never a 0 s one)."""
    key, kw = _world(tmp_path, monkeypatch)
    kw["tests_f"] = lambda ts: (True, "3 passed")
    said = []
    HC.verify(key, phase_f=said.append, **kw)
    assert said[:2] == ["T started", "T finished"] and "T rerun at head started" not in said


def test_a_gate_side_that_raises_is_left_started_and_unfinished(tmp_path, monkeypatch):
    """A killed or crashed phase must not read as a finished one: the stamps stop where the close did."""
    key, kw = _world(tmp_path, monkeypatch, gate_raises=True)
    said = []
    with pytest.raises(RuntimeError):
        HC.verify(key, phase_f=said.append, **kw)
    assert said[-2:] == ["G started", "G head started"]


def test_fail_fast_runs_no_g_and_stamps_none(tmp_path, monkeypatch):
    """R-CL592-3 stands: G is not run once another check failed, and a G that never ran has no stamp."""
    key, kw = _world(tmp_path, monkeypatch)
    monkeypatch.setattr(HC, "FAIL_FAST", True)
    said = []
    v = HC.verify(key, phase_f=said.append, **kw)
    assert "NOT RUN" in v["checks"]["G"][1] and not [w for w in said if w.startswith("G")]


# ------------------------------------------------------------------ the reader
OLD = """  phase: verify started 2026-11-20T02:37:18Z
  phase: verify finished 2026-11-20T02:45:01Z
HANDOFF CHECK F79-VENUE-FILL-FIELDS (session A5, HEAD a323b93c): FAIL
  BAD T  1 failing test(s) of this cluster's selection
  BAD G  NOT RUN: T already failed, so the close cannot pass; G runs when every other check passes
  phase: red cause started 2026-11-20T02:45:01Z
  red cause: localisation total 1579 s over 1 red(s), 3 probe(s), 1221 commit selection(s)
  phase: red cause finished 2026-11-20T03:13:15Z
NOT CLOSED: F79-VENUE-FILL-FIELDS stays OPEN to A5
"""


def test_twin_a_close_written_before_the_split_reads_t_and_g_unread_never_zero():
    """TWIN (the live record's shape after CL-878, F79-...-212 run 1): verify and red cause read as before; T and
    G carry no stamp, and that is `unread`, not 0 s and not 'verify was all T'."""
    s = _cp().split(OLD)
    assert s["seconds"] == {"verify": 463, "red cause": 1694}
    assert s["unread"] == ["T", "G"]
    assert s["other"] == {"verify": None, "T": None, "G": None}


def test_plant_a_close_killed_inside_g_reads_a_floor_and_no_figure():
    """PLANT: a close that died in G's head side. Its G has no seconds; with the run's end it has a floor."""
    CP = _cp()
    text = ("  phase: verify started 2026-11-20T00:00:00Z\n  phase: T started 2026-11-20T00:00:10Z\n"
            "  phase: T finished 2026-11-20T00:30:10Z\n  phase: G started 2026-11-20T00:30:10Z\n"
            "  phase: G head started 2026-11-20T00:30:20Z\n  gate scripts/mc_a.py: GREEN rc 0 in 9000.0 s\n")
    s = CP.split(text)
    assert s["seconds"] == {"T": 1800} and s["at_least"] == {} and s["unread"] == ["red cause"]
    assert s["open"] == {"verify": "2026-11-20T00:00:00Z", "G": "2026-11-20T00:30:10Z",
                         "G head": "2026-11-20T00:30:20Z"}, "a running close's open phases are named, never dropped"
    assert s["other"]["verify"] is None and s["other"]["G"] is None
    s = CP.split(text, ended="2026-11-20T07:30:10Z")
    assert s["seconds"] == {"T": 1800}
    assert s["at_least"] == {"verify": 27010, "G": 25200, "G head": 25190}
    opened = [p.name for p in CP.read(text) if p.open]
    assert opened == ["verify", "G", "G head"]


def test_a_finish_with_no_start_is_kept_and_never_paired_forward():
    CP = _cp()
    ps = CP.read("  phase: T finished 2026-11-20T00:10:00Z\n  phase: T started 2026-11-20T00:20:00Z\n")
    assert [(p.started, p.finished) for p in ps] == [(None, "2026-11-20T00:10:00Z"), ("2026-11-20T00:20:00Z", None)]
    assert all(p.seconds is None for p in ps)


def test_an_unknown_phase_name_is_carried_through():
    s = _cp().split("  phase: fold note started 2026-11-20T00:00:00Z\n  phase: fold note finished 2026-11-20T00:00:05Z\n")
    assert s["seconds"] == {"fold note": 5}


def test_the_line_maker_refuses_a_name_its_reader_would_misread():
    CP = _cp()
    now = _dt.datetime(2026, 11, 20)
    for bad in ("T started", "G finished twice", "a\nb"):
        with pytest.raises(ValueError):
            CP.stamp_line(bad, "started", now)
    with pytest.raises(ValueError):
        CP.stamp_line("T", "ended", now)
    assert CP.STAMP.search(CP.stamp_line("G attribution", "finished", now)).group("name") == "G attribution"


def test_a_total_counts_the_closes_that_split_apart_from_those_that_cannot():
    CP = _cp()
    new = CP.split("  phase: verify started 2026-11-20T00:00:00Z\n  phase: T started 2026-11-20T00:00:00Z\n"
                   "  phase: T finished 2026-11-20T00:10:00Z\n  phase: verify finished 2026-11-20T00:11:00Z\n")
    t = CP.total([CP.split(OLD), new])
    assert (t["runs"], t["split_runs"], t["unsplit_runs"]) == (2, 1, 1)
    assert t["seconds"]["T"] == 600 and "G" not in t["seconds"]


# ------------------------------------------------------------------ the tool: the edge that reads the clock
def test_plant_the_close_tool_hands_its_stamp_to_verify_and_prints_what_the_reader_reads(monkeypatch, capsys):
    """PLANT: `--close` passes its own `phase` to `verify`; a plain verify, and `--json`, pass none."""
    tool = _tool()
    got = []
    monkeypatch.setattr(tool.AS, "load", lambda *a, **k: {})
    monkeypatch.setattr(tool.AS, "current", lambda *a, **k: None)

    def verify(cluster, **kw):
        got.append(kw.get("phase_f"))
        if kw.get("phase_f"):
            kw["phase_f"]("T started")
            kw["phase_f"]("T finished")
        return {"cluster": cluster, "passed": False, "missing": ["x"], "checks": {}, "session": None, "head": "h"}

    monkeypatch.setattr(tool.HC, "verify", verify)
    monkeypatch.setenv("AMOS_CLOSE_QUEUE_JOB", "1")
    assert tool.main(["F237-X", "--close", "--session", "s1"]) == 2
    out = capsys.readouterr().out
    assert got[-1] is not None
    names = [(p.name, p.seconds is not None) for p in _cp().read(out)]
    assert names == [("verify", True), ("T", True)]
    tool.main(["F237-X", "--no-tests"])
    tool.main(["F237-X", "--close", "--session", "s1", "--json"])
    assert got[1:] == [None, None]


# ------------------------------------------------------------------ the record: one entry per RUN
def test_a_job_that_died_and_ran_again_is_two_runs_each_with_its_own_output():
    """`close_queue.fold` keeps a job's last run; the hours of the run that died are a close's hours too."""
    rows = [{"event": "submitted", "id": "J1", "cluster": "F1-X", "t": "2026-11-20T00:00:00Z"},
            {"event": "started", "id": "J1", "output": "a/J1-run1.txt", "t": "2026-11-20T01:00:00Z"},
            {"event": "finished", "id": "J1", "outcome": "DIED", "t": "2026-11-20T02:00:00Z"},
            {"event": "started", "id": "J1", "output": "a/J1-run2.txt", "t": "2026-11-20T03:00:00Z"},
            {"event": "finished", "id": "J9", "outcome": "CLOSED", "t": "2026-11-20T03:30:00Z"}]
    got = _cp().runs(rows)
    assert [(r["attempt"], r["output"], r["outcome"], r["ended"]) for r in got] == [
        (1, "a/J1-run1.txt", "DIED", "2026-11-20T02:00:00Z"), (2, "a/J1-run2.txt", None, None)]
    assert got[0]["cluster"] == "F1-X"


def test_the_reader_tool_never_adds_an_unsplit_close_into_t_or_g(tmp_path, capsys):
    """The tool over a planted record: one close before the split, one after, one killed in G. The totals name
    how many closes they stand on, and the killed close's G is a floor on its own line."""
    import json as _json
    spec = importlib.util.spec_from_file_location("close_phases_tool_cl891", REPO / "tools" / "close_phases.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    rec = tmp_path / tool.CQ.RECORD_REL
    runs = rec.parent / "close_runs"
    runs.mkdir(parents=True)
    (runs / "J1-run1.txt").write_text(OLD, encoding="utf-8")
    (runs / "J2-run1.txt").write_text(
        "  phase: verify started 2026-11-20T00:00:00Z\n  phase: T started 2026-11-20T00:00:00Z\n"
        "  phase: T finished 2026-11-20T01:00:00Z\n  phase: G started 2026-11-20T01:00:00Z\n"
        "  phase: G finished 2026-11-20T04:00:00Z\n  phase: verify finished 2026-11-20T04:00:00Z\n", encoding="utf-8")
    (runs / "J3-run1.txt").write_text(
        "  phase: verify started 2026-11-20T00:00:00Z\n  phase: T started 2026-11-20T00:00:00Z\n"
        "  phase: T finished 2026-11-20T00:30:00Z\n  phase: G started 2026-11-20T00:30:00Z\n", encoding="utf-8")
    lines = []
    for j, end, outcome in (("J1", "2026-11-20T03:13:15Z", "NOT_CLOSED"), ("J2", "2026-11-20T04:00:01Z", "CLOSED"),
                            ("J3", "2026-11-20T05:30:00Z", "DIED")):
        lines += [{"event": "submitted", "id": j, "cluster": "F1-X", "session": "s", "t": "2026-11-19T00:00:00Z"},
                  {"event": "started", "id": j, "output": f"C:/elsewhere/{j}-run1.txt", "t": "2026-11-20T00:00:00Z"},
                  {"event": "finished", "id": j, "outcome": outcome, "t": end}]
    rec.write_text("".join(_json.dumps(r) + "\n" for r in lines), encoding="utf-8")
    assert tool.main(["--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "3 run(s) on the record; 0 with no output file to read; 2 stamp T apart from G (CL-891); 1 do not" in out
    assert "T against G, finished phases only: T 1.50 h, G 3.00 h (G is the larger)" in out
    assert "ended inside G: 1 run(s), at least 5.00 h more (a floor, not added)" in out
