"""F119 / CL-953: a nightly promotion attempt killed mid-run (a machine restart) is a LOST attempt,
recorded on the chain and named by HC.release.promotion, never read as "no attempt was made".

Measured 2026-11-20 (live-review): the 2026-11-19 and 2026-11-20 attempts were killed by restarts
(10:30Z, and 04:14Z by Windows Update); `promotion_acts.jsonl` has no row for either night, the
marker `data/governance/promotion_attempt.json` was left behind, and the next night's receipt read
"RED DAY: no promotion attempt in the 2 run days". `attempt_lock` then deleted the marker as stale.

PLANTS, RED on HEAD 2b448ebc: `test_plant_a_dead_attempts_marker_reads_lost_not_no_attempt` (the
receipt says no attempt) and `test_plant_replacing_a_stale_marker_records_the_lost_attempt` (the
lock deletes the evidence and the chain gets nothing). GREEN twins on the same paths:
`test_twin_a_running_attempts_marker_is_not_lost` and
`test_twin_no_marker_and_no_attempt_still_reads_no_attempt`.
"""
from __future__ import annotations

import json
import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import promotion as P
from adaptive_apex.health import release_promotion as RP

DEAD = 999999991          # no such pid (the existing stale-lock test's figure)


def _g(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=git_env.scratch_env(repo)).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _g(r, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("tag.gpgsign", "false")):
        _g(r, "config", k, v)
    (r / "a.txt").write_text("1\n", encoding="utf-8")
    _g(r, "add", "a.txt")
    _g(r, "commit", "-q", "-m", "c1")
    return r


def _rec(repo, c, fails=()):
    lane = lambda f: {"status": "RAN", "counts": {}, "not_passed":   # noqa: E731
                      {n: {"outcome": "failed", "message": "x"} for n in f}}
    return P.gate_record(commit=c, tree=P.tree_of(repo, c), base=None,
                         sealed={"commit": c, "partition": {"ok": True},
                                 "lanes": {"hermetic": lane(fails), "live": lane(())}},
                         mc={"status": "PASS"}, replay={"status": "RUN"}, carried=[])


def _marker(repo, *, pid, commit, on):
    p = P.attempt_path(repo)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"pid": pid, "commit": commit, "on": on, "session": "nightly"}), encoding="utf-8")
    return p


def _log(repo, on, last="  gate scripts/mc_x.py: GREEN rc 0 in 5.4 s"):
    d = P.attempt_path(repo).parent / "promotion_runs"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{on}.log").write_text(f"PROMOTE abc (HEAD) on {on}\n{last}\n", encoding="utf-8")


def _read(repo, on):
    return RP.reading_for(str(repo), str(repo), run_on=on, health_root=str(repo / "nohealth"))


def _chain_with_an_old_verdict(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c, fails=["t::x"]), on="2026-11-18", session="nightly")
    return c


# ------------------------------------------------------------------ plants
def test_plant_a_dead_attempts_marker_reads_lost_not_no_attempt(repo):
    c = _chain_with_an_old_verdict(repo)
    _marker(repo, pid=DEAD, commit=c, on="2026-11-20")
    _log(repo, "2026-11-20")
    out, _, detail = _read(repo, "2026-11-21")
    assert out == "RED"
    assert "LOST" in detail and c[:12] in detail and "2026-11-20" in detail, detail
    assert "no promotion attempt in" not in detail, "CL-953: a killed attempt read as no attempt at all"


def test_plant_replacing_a_stale_marker_records_the_lost_attempt(repo):
    c = _chain_with_an_old_verdict(repo)
    _marker(repo, pid=DEAD, commit=c, on="2026-11-19")
    _log(repo, "2026-11-19", last="  gate scripts/mc_f91_session_accountability.py: GREEN rc 0 in 1103.3 s")
    with P.attempt_lock(repo, c, on="2026-11-20", session="nightly"):
        pass
    rows, _ = P.read_acts(repo)
    lost = [r for r in rows if r.get("kind") == getattr(P, "LOST", "promotion_lost")]
    assert len(lost) == 1, "CL-953: the stale marker was deleted and nothing recorded the lost attempt"
    ev = lost[0]["event"]
    assert ev["commit"] == c and ev["started_on"] == "2026-11-19" and ev["pid"] == DEAD
    assert "mc_f91_session_accountability" in ev["log_last_line"]
    assert lost[0]["t"] == "2026-11-20"


# ------------------------------------------------------------------ twins
def test_twin_a_running_attempts_marker_is_not_lost(repo):
    c = _chain_with_an_old_verdict(repo)
    _marker(repo, pid=os.getpid(), commit=c, on="2026-11-19")
    out, _, detail = _read(repo, "2026-11-19")
    assert "LOST" not in detail
    with pytest.raises(P.AttemptRunning):
        with P.attempt_lock(repo, c, on="2026-11-19", session="t"):
            pass
    assert not [r for r in P.read_acts(repo)[0] if r.get("kind") == "promotion_lost"]


def test_twin_no_marker_and_no_attempt_still_reads_no_attempt(repo):
    _chain_with_an_old_verdict(repo)
    out, _, detail = _read(repo, "2026-11-21")
    assert out == "RED" and "no promotion attempt" in detail and "LOST" not in detail


# ------------------------------------------------------------------ the mechanism beyond the check
def test_a_recorded_lost_attempt_in_the_window_is_named_with_its_log(repo):
    c = _chain_with_an_old_verdict(repo)
    _marker(repo, pid=DEAD, commit=c, on="2026-11-19")
    _log(repo, "2026-11-19")
    with P.attempt_lock(repo, c, on="2026-11-20", session="nightly"):
        pass                                     # tonight's attempt also killed? no: it ended cleanly
    out, _, detail = _read(repo, "2026-11-20")
    assert out == "RED" and "LOST" in detail and "2026-11-19" in detail and "mc_x.py" in detail


def test_a_lost_attempt_after_a_verdict_is_noted_and_the_day_keeps_its_verdict(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-11-20", session="nightly")
    _marker(repo, pid=DEAD, commit=c, on="2026-11-21")
    out, _, detail = _read(repo, "2026-11-21")
    assert out == "GREEN" and "PROMOTED" in detail and "LOST" in detail


def test_a_lost_row_is_never_counted_as_a_verdict(repo):
    """THE DAY's attempt kinds are unchanged: a LOST row is not PROMOTE, FAIL or REFUSED."""
    assert P.LOST not in (P.PROMOTE, P.FAIL, P.REFUSED)
    assert P.attempts_on([{"kind": P.LOST, "t": "2026-11-20"}], "2026-11-20") == []


def test_an_unreadable_log_still_records_the_loss(repo):
    c = _chain_with_an_old_verdict(repo)
    _marker(repo, pid=DEAD, commit=c, on="2026-11-19")
    with P.attempt_lock(repo, c, on="2026-11-20", session="nightly"):
        pass
    ev = [r for r in P.read_acts(repo)[0] if r.get("kind") == P.LOST][0]["event"]
    assert ev["log_last_line"] is None and ev["log_last_written"] is None
