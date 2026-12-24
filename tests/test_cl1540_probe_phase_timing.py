"""F345 / CL-1540 O4 (R-CL1540 RULED, ledger addendum 2047): every probe a close's red-cause localisation runs is
timed BY PHASE (the absence check, the worktree, the vault copy, pytest's start, the node itself, and the two
teardowns), printed on one line the queue's run file keeps, and read back across closes, so a week of closes says
where an hour-long probe's time goes. Nothing here sets a bound or changes a verdict.

Plants first (research/R-CL1540-O4-probe-phase-timing.md): each RED plant failed on HEAD f43cee9f before the build;
each GREEN twin passed there and must keep passing.
"""
from __future__ import annotations

import contextlib
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

import pytest

from adaptive_apex.governance import close_phases as CP
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import red_cause as RC
from adaptive_apex.governance import red_cause_probe as RP
from adaptive_apex.governance import vault_path as VP

REPO = Path(__file__).resolve().parents[1]
NODE = "tests/test_x.py::test_y[a::b c]"     # a parametrised id holding "::" and a space, read back whole


class _Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def add(self, s):
        self.t += s


def _staged(monkeypatch, clock, *, worktree_ok=True, red=True, node_s=2.0, raise_in_pytest=False):
    """A probe's every phase replaced by one that advances the clock a known amount."""
    def absent(repo, code, node):
        clock.add(0.1)
        return False

    class WT:
        def __init__(self, repo, commit, link=True):
            self.link = link

        def __enter__(self):
            clock.add(10.0)
            return Path("wt") if worktree_ok else None

        def __exit__(self, *exc):
            clock.add(4.0)

    @contextlib.contextmanager
    def venv(source=None, rev="HEAD"):
        clock.add(3.0)
        yield {}
        clock.add(0.5)

    seen = {}

    def run(tests, repo, env=None, durations=False, **k):
        seen["durations"] = durations
        clock.add(45.0)
        if raise_in_pytest:
            raise OSError("pytest would not start")
        failed = HC.Reds([NODE] if red else [])
        if durations and node_s is not None:
            failed.node_seconds = {NODE: node_s}
        return (not red), "1 failed" if red else "1 passed", failed
    monkeypatch.setattr(RP, "node_absent_at", absent)
    monkeypatch.setattr(HC, "HeadWorktree", WT)
    monkeypatch.setattr(VP, "gate_environment", venv)
    monkeypatch.setattr(HC, "run_pytest", run)
    return seen


# ------------------------------------------------------------------ the line and its reader (pure)
def test_plant_a_probe_line_reads_back_as_its_phases():
    """RED plant: the line the probe prints is the line the reader parses; pytest's start is pytest less the node."""
    line = CP.probe_line("abcdef1234567890", {"absent": 0.1, "worktree": 10.0, "vault": 3.0, "pytest": 45.0,
                                               "node": 2.0, "vault_release": 0.5, "removal": 4.0, "total": 64.6},
                         "red", NODE)
    got = CP.read_probes("noise\n" + line + "\n  red cause: something else\n")
    assert len(got) == 1
    p = got[0]
    assert (p["code"], p["result"], p["node"]) == ("abcdef1234", "red", NODE)
    assert p["seconds"]["start"] == pytest.approx(43.0)
    assert p["seconds"]["worktree"] == 10.0 and p["seconds"]["total"] == 64.6


def test_plant_the_line_maker_refuses_a_phase_its_reader_does_not_know():
    with pytest.raises(ValueError):
        CP.probe_line("abc", {"collection": 1.0}, "red", NODE)
    with pytest.raises(ValueError):
        CP.probe_line("abc", {"worktree": 1.0}, "red", "a\nb")


def test_plant_a_phase_not_reached_is_not_read_never_zero():
    """A probe whose worktree could not be made reached no vault copy and no pytest: those read None, not 0."""
    line = CP.probe_line("abc", {"absent": 0.1, "worktree": 10.0, "removal": 0.0, "total": 10.1}, "no run", NODE)
    p = CP.read_probes(line)[0]
    assert "vault" not in p["seconds"] and "pytest" not in p["seconds"] and "start" not in p["seconds"]
    tot = CP.probe_total([p])
    assert tot["phases"]["vault"]["read"] == 0 and tot["phases"]["vault"]["seconds"] is None
    assert tot["phases"]["worktree"]["read"] == 1


def test_plant_the_total_says_where_the_time_went_over_the_probes_that_read_each_phase():
    lines = [CP.probe_line("a", {"worktree": 10.0, "vault": 5.0, "pytest": 85.0, "node": 80.0, "total": 100.0},
                           "red", NODE),
             CP.probe_line("b", {"worktree": 30.0, "vault": 5.0, "pytest": 3565.0, "node": 5.0, "total": 3600.0},
                           "green", NODE),
             CP.probe_line("c", {"worktree": 20.0, "vault": 5.0, "pytest": 75.0, "total": 100.0}, "red", NODE)]
    tot = CP.probe_total(CP.read_probes("\n".join(lines)))
    assert tot["probes"] == 3 and tot["by_result"] == {"red": 2, "green": 1}
    assert tot["phases"]["worktree"] == {"read": 3, "seconds": 60.0, "median": 20.0, "max": 30.0,
                                         "share": pytest.approx(60.0 / 3800.0)}
    # the node is read on two probes only; its share is over THOSE probes' totals, never over all three
    assert tot["phases"]["node"]["read"] == 2
    assert tot["phases"]["node"]["share"] == pytest.approx(85.0 / 3700.0)
    assert tot["phases"]["start"]["seconds"] == pytest.approx(5.0 + 3560.0)
    assert tot["total_seconds"] == 3800.0


def test_the_close_phase_reader_is_unchanged_by_a_probe_line():
    text = ("  phase: red cause started 2026-11-20T00:00:00Z\n"
            + CP.probe_line("a", {"worktree": 1.0, "total": 1.0}, "red", NODE) + "\n"
            "  phase: red cause finished 2026-11-20T01:00:00Z\n")
    assert CP.split(text)["seconds"] == {"red cause": 3600.0}


# ------------------------------------------------------------------ the probe itself
def test_plant_a_timed_probe_prints_each_phase(monkeypatch):
    clock, lines = _Clock(), []
    seen = _staged(monkeypatch, clock)
    probe = RP.default_probe(Path("repo"), Path("vault"), clock=clock, log=lines.append)
    assert probe(NODE, "abcdef1234567890", "v1") is True
    assert seen["durations"] is True
    got = CP.read_probes("\n".join(lines))
    assert len(got) == 1, lines
    s = got[0]["seconds"]
    assert s == pytest.approx({"absent": 0.1, "worktree": 10.0, "vault": 3.0, "pytest": 45.0, "node": 2.0,
                               "start": 43.0, "vault_release": 0.5, "removal": 4.0, "total": 62.6})
    assert got[0]["result"] == "red" and got[0]["node"] == NODE and got[0]["code"] == "abcdef1234"


def test_plant_a_probe_whose_worktree_fails_prints_the_phases_it_reached(monkeypatch):
    clock, lines = _Clock(), []
    _staged(monkeypatch, clock, worktree_ok=False)
    probe = RP.default_probe(Path("repo"), Path("vault"), clock=clock, log=lines.append)
    assert probe(NODE, "abc", "v1") is None
    s = CP.read_probes("\n".join(lines))[0]
    assert s["result"] == "no run"
    assert s["seconds"] == pytest.approx({"absent": 0.1, "worktree": 10.0, "removal": 4.0, "total": 14.1})


def test_plant_a_probe_that_raises_still_prints_its_line_and_reads_no_run(monkeypatch):
    clock, lines = _Clock(), []
    _staged(monkeypatch, clock, raise_in_pytest=True)
    probe = RP.default_probe(Path("repo"), Path("vault"), clock=clock, log=lines.append)
    assert probe(NODE, "abc", "v1") is None
    p = CP.read_probes("\n".join(lines))[0]
    assert p["result"] == "no run (OSError)"
    assert "pytest" not in p["seconds"]           # the run never returned: its time is in the total, unsplit
    assert p["seconds"]["total"] == pytest.approx(clock.t - 1000.0)
    assert p["seconds"]["removal"] == 4.0          # the worktree still goes, and its time is still read


def test_plant_a_node_pytest_does_not_report_reads_start_and_node_unread(monkeypatch):
    clock, lines = _Clock(), []
    _staged(monkeypatch, clock, node_s=None)
    RP.default_probe(Path("repo"), Path("vault"), clock=clock, log=lines.append)(NODE, "abc", "v1")
    s = CP.read_probes("\n".join(lines))[0]["seconds"]
    assert s["pytest"] == 45.0 and "node" not in s and "start" not in s


def test_twin_an_untimed_probe_prints_nothing_and_reads_the_same(monkeypatch):
    """GREEN twin: no clock, no line, the same verdict, and pytest asked for no durations (today's run)."""
    clock, lines = _Clock(), []
    seen = _staged(monkeypatch, clock)
    probe = RP.default_probe(Path("repo"), Path("vault"))
    assert probe(NODE, "abc", "v1") is True
    assert seen["durations"] is False


def test_an_absent_node_needs_no_worktree_timed_or_not(monkeypatch):
    clock, lines = _Clock(), []
    monkeypatch.setattr(RP, "node_absent_at", lambda *a: True)

    def no_worktree(*a, **k):
        raise AssertionError("an absent node needs no worktree")
    monkeypatch.setattr(HC, "HeadWorktree", no_worktree)
    assert RP.default_probe(Path("r"), Path("v"))(NODE, "abc", "v") == RC.ABSENT
    assert RP.default_probe(Path("r"), Path("v"), clock=clock, log=lines.append)(NODE, "abc", "v") == RC.ABSENT
    p = CP.read_probes("\n".join(lines))[0]
    assert p["result"] == "absent" and set(p["seconds"]) == {"absent", "total"}


# ------------------------------------------------------------------ run_pytest's own node seconds
def _tiny(tmp_path: Path) -> Path:
    d = tmp_path / "proj"
    (d / "tests").mkdir(parents=True)
    (d / "tests" / "test_x.py").write_text(textwrap.dedent("""\
        import time
        def test_slow():
            time.sleep(0.3)
        def test_red():
            assert False
    """), encoding="utf-8")
    return d


def test_plant_run_pytest_reports_each_nodes_own_seconds_when_asked(tmp_path):
    d = _tiny(tmp_path)
    ok, _tail, failed = HC.run_pytest(["tests/test_x.py"], d, durations=True)
    assert ok is False and "tests/test_x.py::test_red" in failed
    ns = failed.node_seconds
    assert ns["tests/test_x.py::test_slow"] >= 0.3
    assert "tests/test_x.py::test_red" in ns


def test_twin_run_pytest_unasked_reads_the_same_and_reports_no_seconds(tmp_path):
    d = _tiny(tmp_path)
    ok, _tail, failed = HC.run_pytest(["tests/test_x.py"], d)
    assert ok is False and list(failed) == ["tests/test_x.py::test_red"]
    assert not getattr(failed, "node_seconds", {})


# ------------------------------------------------------------------ the close wires its clock into its probes
def test_plant_a_timed_close_times_its_own_default_probes(monkeypatch):
    made = []

    def fake_default(repo, vault, link=True, clock=None, log=None):
        made.append({"link": link, "clock": clock, "log": log})
        return lambda node, code, vsha: False
    monkeypatch.setattr(RP, "default_probe", fake_default)
    monkeypatch.setattr(RP, "_git", lambda *a: "")
    ev = RC.Event("code", "h" * 40, 2_000_000_000, "PEER")
    monkeypatch.setattr(RP, "history", lambda repo, head, t0, label: ("b" * 40, [ev] if label == "code" else []))
    clock, lines = _Clock(), []
    RP.close_causes({"reds": {NODE: "x"}, "excused": {}, "head": "h" * 40}, closer="ME", handed_on="2026-11-19",
                    repo=Path("r"), vault=Path("v"), state={}, vault_head="v" * 40, select_tests=lambda p: [],
                    log=lines.append, prior_causes=[], clock=clock)
    assert [m["link"] for m in made] == [True, False]
    assert all(m["clock"] is clock and m["log"] == lines.append for m in made)


def test_twin_a_caller_probe_is_never_replaced(monkeypatch):
    def fake_default(*a, **k):
        raise AssertionError("a caller's probe is used as given")
    monkeypatch.setattr(RP, "default_probe", fake_default)
    monkeypatch.setattr(RP, "_git", lambda *a: "")
    ev = RC.Event("code", "h" * 40, 2_000_000_000, "PEER")
    monkeypatch.setattr(RP, "history", lambda repo, head, t0, label: ("b" * 40, [ev] if label == "code" else []))
    out = RP.close_causes({"reds": {NODE: "x"}, "excused": {}, "head": "h" * 40}, closer="ME",
                          handed_on="2026-11-19", repo=Path("r"), vault=Path("v"), state={}, vault_head="v" * 40,
                          select_tests=lambda p: [], log=lambda s: None, prior_causes=[], clock=_Clock(),
                          probe=lambda node, code, vsha: False)
    assert len(out) == 1


# ------------------------------------------------------------------ the week's reader
def _tool():
    spec = importlib.util.spec_from_file_location("close_phases_tool_cl1540", REPO / "tools" / "close_phases.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_plant_the_tool_reads_the_probe_phases_of_every_run(tmp_path, capsys):
    tool = _tool()
    rec = tmp_path / tool.CQ.RECORD_REL
    runs = rec.parent / "close_runs"
    runs.mkdir(parents=True)
    (runs / "J1-run1.txt").write_text("  phase: verify started 2026-11-20T00:00:00Z\n", encoding="utf-8")
    (runs / "J2-run1.txt").write_text("\n".join([
        CP.probe_line("a", {"worktree": 600.0, "vault": 60.0, "pytest": 2940.0, "node": 40.0, "total": 3600.0},
                      "red", NODE),
        CP.probe_line("b", {"worktree": 30.0, "vault": 10.0, "pytest": 20.0, "node": 10.0, "total": 60.0},
                      "green", NODE)]) + "\n", encoding="utf-8")
    rows = []
    for j in ("J1", "J2"):
        rows += [{"event": "submitted", "id": j, "cluster": "F1-X", "session": "s", "t": "2026-12-24T00:00:00Z"},
                 {"event": "started", "id": j, "output": f"C:/elsewhere/{j}-run1.txt", "t": "2026-12-24T00:00:00Z"},
                 {"event": "finished", "id": j, "outcome": "NOT_CLOSED", "t": "2026-12-24T02:00:00Z"}]
    rec.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert tool.main(["--root", str(tmp_path), "--probes"]) == 0
    out = capsys.readouterr().out
    assert "PROBE PHASES: 2 probe(s) in 1 of 2 run(s); 1 run(s) print no probe line" in out
    assert "pytest start" in out and "worktree" in out
    assert "probes of an hour or more (1)" in out
    # the hour-long probe's start dominates: 2,900 of its 3,600 s
    assert "pytest start 0.81 h (80.6%)" in out
