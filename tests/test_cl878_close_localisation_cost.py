"""F233 / CL-878: a close's red-cause localisation is recorded (time per red), shares its work inside a close (one
selection per commit) and across closes (a turn an earlier close proved is tried first, and re-proved, never taken).

Plants first (research/R-CL878-close-localisation-cost.md): each RED test here failed on HEAD a2711644 before the
build; each GREEN twin passed there and must keep passing.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import red_cause as RC
from adaptive_apex.governance import red_cause_probe as RP


# ------------------------------------------------------------------ find_turn (pure)
def _world(k, log=None):
    def red_at(i):
        if log is not None:
            log.append(i)
        return i >= k
    return red_at


def test_plant_a_proven_hint_is_found_in_six_probes():
    """RED plant: a correct hint is re-proved (its pair, twice) after the head and start probes: 6 probes, not 14."""
    r = RC.find_turn(600, _world(337), hint=337)
    assert r["turn"] == 337
    assert len(r["probes"]) == 6


def test_twin_bisection_without_a_hint_is_unchanged():
    """GREEN twin: no hint, today's bisection, probe for probe."""
    log = []
    r = RC.find_turn(600, _world(337, log))
    assert r["turn"] == 337
    assert log[:2] == [600, 0] and len(r["probes"]) == RC.probes_needed(600)


@pytest.mark.parametrize("hint", [1, 336, 338, 600, 50])
def test_a_wrong_hint_falls_through_and_names_the_true_turn(hint):
    r = RC.find_turn(600, _world(337), hint=hint)
    assert r["turn"] == 337
    assert len(r["probes"]) <= RC.probes_needed(600) + RC.HINT_PROBES


def test_a_hint_locates_a_window_past_the_bisection_budget():
    """5,000 states need 17 probes, over MAX_PROBES: today UNKNOWN; a proven hint is re-proved in 6."""
    assert RC.find_turn(5000, _world(4321))["label"] == RC.UNKNOWN
    r = RC.find_turn(5000, _world(4321), hint=4321)
    assert r["turn"] == 4321 and len(r["probes"]) == 6


def test_a_wrong_hint_past_the_budget_reads_unknown_never_the_hint():
    r = RC.find_turn(5000, _world(4321), hint=17)
    assert "turn" not in r and r["label"] == RC.UNKNOWN


def test_a_hint_that_reproduces_once_but_not_on_the_rerun_is_not_taken():
    """A flake: the pair reads green/red once, then not. Never named; bisection runs instead."""
    seen = {}

    def red_at(i):
        seen[i] = seen.get(i, 0) + 1
        if i == 100 and seen[i] == 1:
            return True                     # a one-off flake at the hint
        return i >= 337
    r = RC.find_turn(600, red_at, hint=100)
    assert r.get("turn") == 337


# ------------------------------------------------------------------ close_causes over a real (tiny) history
def _git(repo, *a, env=None):
    from adaptive_apex.governance import git_env
    e = git_env.scratch_env(repo, **(env or {}))
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _repo(path: Path, n: int, t0: int, session_of=lambda i: "PEERX"):
    path.mkdir()
    _git(path, "init", "-q", "-b", "main")
    _git(path, "config", "user.email", "t@t")
    _git(path, "config", "user.name", "t")
    shas = []
    for i in range(n):
        (path / f"f{i}.txt").write_text(str(i))
        _git(path, "add", "-A")
        when = f"{t0 + 60 * (i + 1)} +0000"
        _git(path, "commit", "-q", "-m", f"c{i}\n\nCommit-Session: {session_of(i)}",
             env={"GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when})
        shas.append(_git(path, "rev-parse", "HEAD"))
    return shas


@pytest.fixture()
def history(tmp_path):
    """A code repo of 1 commit before the hand-out day and 40 after; a vault of 1 before and 0 after."""
    t0 = RP.day_start("2026-11-19")
    code, vault = tmp_path / "code", tmp_path / "vault"
    before = _repo(code, 1, t0 - 7200)
    shas = []
    for i in range(40):
        (code / f"g{i}.txt").write_text(str(i))
        _git(code, "add", "-A")
        when = f"{t0 + 60 * (i + 1)} +0000"
        _git(code, "commit", "-q", "-m", f"g{i}\n\nCommit-Session: {'PEERX' if i != 25 else 'PEERY'}",
             env={"GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when})
        shas.append(_git(code, "rev-parse", "HEAD"))
    _repo(vault, 1, t0 - 7200)
    return {"code": code, "vault": vault, "before": before[0], "shas": shas,
            "vhead": _git(vault, "rev-parse", "HEAD")}


def _probe_turning_at(shas, turn_sha, calls):
    idx = {s: i for i, s in enumerate(shas)}

    def probe(node, code, vsha):
        calls.append((node, code))
        return idx.get(code, -1) >= idx[turn_sha]
    return probe


def _verdict(h, reds):
    return {"reds": {r: "x" for r in reds}, "excused": {}, "head": h["shas"][-1]}


def test_plant_selection_runs_once_per_commit_across_reds(history):
    """RED plant: three reds over one window select each commit ONCE (it was once per red per commit)."""
    calls, sel = [], []

    def select(paths):
        sel.append(tuple(paths))
        return ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]
    probe = _probe_turning_at(history["shas"], history["shas"][25], calls)
    RP.close_causes(_verdict(history, ["tests/test_a.py::t", "tests/test_b.py::t", "tests/test_c.py::t"]),
                    closer="ME", handed_on="2026-11-19", repo=history["code"], vault=history["vault"], state={},
                    vault_head=history["vhead"], probe=probe, layout_probe=lambda *a: True, select_tests=select,
                    prior_causes=[], log=lambda s: None)
    assert len(sel) == 40


def test_twin_close_causes_names_the_peer_turn(history):
    """GREEN twin: the located commit and its session are the true turn's."""
    calls = []
    probe = _probe_turning_at(history["shas"], history["shas"][25], calls)
    out = RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), closer="ME", handed_on="2026-11-19",
                          repo=history["code"], vault=history["vault"], state={}, vault_head=history["vhead"],
                          probe=probe, layout_probe=lambda *a: True,
                          select_tests=lambda p: ["tests/test_a.py"], log=lambda s: None)
    assert out[0].label == RC.PEER and out[0].commit == history["shas"][25] and out[0].session == "PEERY"


def test_plant_an_earlier_close_s_turn_is_tried_first_and_reproved(history):
    """RED plant: a turn an earlier close located, inside this window, is re-proved in 6 probes, not bisected."""
    calls = []
    turn = history["shas"][25]
    probe = _probe_turning_at(history["shas"], turn, calls)
    prior = [{"kind": "test", "red": "tests/test_a.py::t", "commit": turn, "repo": "code", "label": "PEER"}]
    out = RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), closer="ME", handed_on="2026-11-19",
                          repo=history["code"], vault=history["vault"], state={}, vault_head=history["vhead"],
                          probe=probe, layout_probe=lambda *a: True,
                          select_tests=lambda p: ["tests/test_a.py"], prior_causes=prior, log=lambda s: None)
    assert out[0].commit == turn and out[0].label == RC.PEER
    assert len(calls) == 6, calls


def test_a_wrong_earlier_turn_costs_at_most_hint_probes_and_names_the_true_one(history):
    calls = []
    probe = _probe_turning_at(history["shas"], history["shas"][25], calls)
    prior = [{"kind": "test", "red": "tests/test_a.py::t", "commit": history["shas"][10], "label": "PEER"}]
    out = RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), closer="ME", handed_on="2026-11-19",
                          repo=history["code"], vault=history["vault"], state={}, vault_head=history["vhead"],
                          probe=probe, layout_probe=lambda *a: True,
                          select_tests=lambda p: ["tests/test_a.py"], prior_causes=prior, log=lambda s: None)
    assert out[0].commit == history["shas"][25]


def test_an_earlier_turn_outside_the_window_or_for_another_node_is_ignored(history):
    calls_a, calls_b = [], []
    turn = history["shas"][25]
    kw = dict(closer="ME", handed_on="2026-11-19", repo=history["code"], vault=history["vault"], state={},
              vault_head=history["vhead"], layout_probe=lambda *a: True,
              select_tests=lambda p: ["tests/test_a.py"], log=lambda s: None)
    RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), probe=_probe_turning_at(history["shas"], turn, calls_a),
                    prior_causes=[], **kw)
    RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), probe=_probe_turning_at(history["shas"], turn, calls_b),
                    prior_causes=[{"kind": "test", "red": "tests/test_OTHER.py::t", "commit": turn},
                                  {"kind": "test", "red": "tests/test_a.py::t", "commit": "f" * 40}], **kw)
    assert len(calls_a) == len(calls_b)


def test_plant_each_red_carries_its_time_and_probe_count(history):
    """RED plant: the log line and the cause say how long the red took and how many probes, from a THREADED clock."""
    lines, ticks = [], iter(range(0, 10_000, 30))
    probe = _probe_turning_at(history["shas"], history["shas"][25], [])
    out = RP.close_causes(_verdict(history, ["tests/test_a.py::t"]), closer="ME", handed_on="2026-11-19",
                          repo=history["code"], vault=history["vault"], state={}, vault_head=history["vhead"],
                          probe=probe, layout_probe=lambda *a: True,
                          select_tests=lambda p: ["tests/test_a.py"], prior_causes=[], log=lines.append,
                          clock=lambda: float(next(ticks)))
    assert out[0].seconds is not None and out[0].seconds > 0
    assert any("finished in" in ln and "probe" in ln for ln in lines), lines
    assert any(ln.startswith("  red cause: localisation total") for ln in lines), lines
    assert RC.parse(RC.line(out[0]))[0]["seconds"] == out[0].seconds


def test_prior_causes_default_reads_the_queue_record_finished_before_now(tmp_path, monkeypatch):
    """The default hint source is close_queue's own record: located test causes of FINISHED runs, nothing else."""
    from adaptive_apex.governance import close_queue as CQ
    rec = tmp_path / "close_queue.jsonl"
    rows = [
        {"event": "submitted", "id": "J1", "cluster": "C1", "session": "S", "t": "2026-11-18T00:00:00Z"},
        {"event": "finished", "id": "J1", "outcome": "NOT_CLOSED", "attempt": 1, "t": "2026-11-18T01:00:00Z",
         "lines": [], "causes": [{"kind": "test", "red": "tests/t.py::a", "commit": "a" * 40, "label": "PEER"},
                                 {"kind": "test", "red": "tests/t.py::b", "label": "ENV"},
                                 {"kind": "gate", "red": "scripts/mc_x.py", "commit": "b" * 40, "label": "PEER"}]},
    ]
    for r in rows:
        CQ.write(rec, r)
    got = RP.prior_causes(rec)
    assert [(c["red"], c["commit"]) for c in got] == [("tests/t.py::a", "a" * 40)]
    assert RP.prior_causes(tmp_path / "absent.jsonl") == []
