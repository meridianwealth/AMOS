"""HC.release.promotion and the nightly's daily attempt (ARCH-06 §28.B/C/E
v1.7; CL-427, F119). Every repository is a scratch one under tmp_path; the
live repository, its chain and its release state are never read or written."""
from __future__ import annotations

import json
import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import promotion as P
from adaptive_apex.health import release_promotion as RP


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


def _commit(repo, n):
    (repo / "a.txt").write_text(f"{n}\n", encoding="utf-8")
    _g(repo, "add", "a.txt")
    _g(repo, "commit", "-q", "-m", f"c{n}")
    return _g(repo, "rev-parse", "HEAD")


def _rec(repo, c, fails=()):
    lane = lambda f: {"status": "RAN", "counts": {}, "not_passed":   # noqa: E731
                      {n: {"outcome": "failed", "message": "x"} for n in f}}
    return P.gate_record(commit=c, tree=P.tree_of(repo, c), base=None,
                         sealed={"commit": c, "partition": {"ok": True},
                                 "lanes": {"hermetic": lane(fails), "live": lane(())}},
                         mc={"status": "PASS"}, replay={"status": "RUN"}, carried=[])


def _read(repo, on="2026-10-28", **kw):
    return RP.reading_for(str(repo), str(repo), run_on=on, health_root=str(repo / "nohealth"), **kw)


def test_nothing_attempted_reads_skipped(repo):
    assert _read(repo)[0] == "SKIPPED"


def test_a_promotion_tonight_reads_green(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-28", session="s")
    out, _, detail = _read(repo)
    assert out == "GREEN" and "PROMOTED" in detail and "ANCHOR seq=" in detail


def test_a_failed_attempt_is_a_red_day_naming_the_failure(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c, fails=["tests/t.py::x"]), on="2026-10-28", session="s")
    out, _, detail = _read(repo)
    assert out == "RED" and "RED DAY" in detail and "tests/t.py::x" in detail


def test_no_attempt_in_the_window_is_a_red_day(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-20", session="s")
    out, _, detail = _read(repo, on="2026-10-28")
    assert out == "RED" and "no promotion attempt" in detail


def test_last_nights_attempt_is_inside_the_window(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-27", session="s")
    assert _read(repo, on="2026-10-28")[0] == "GREEN"


def test_nothing_to_promote_is_not_a_red_day(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-27", session="s")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-28", session="s")
    out, _, detail = _read(repo)
    assert out == "GREEN" and "NOTHING TO PROMOTE" in detail


@pytest.mark.parametrize("plant", ["ref_moved", "tag_deleted", "tag_repointed", "tag_by_hand", "ref_by_hand"])
def test_every_record_contradiction_reads_amber(repo, plant):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, 2)
    if plant == "ref_by_hand":
        _g(repo, "update-ref", P.LIVE_READY_REF, c1)
        P.append_act(repo, kind=P.REFUSED, event={"commit": c2, "reasons": ["planted"]}, on="2026-10-28")
        _g(repo, "tag", "-a", "x-unrelated", c1, "-m", "x")
        out, _, detail = _read(repo)
        assert out in ("AMBER", "RED") and "made by hand" in detail
        return
    out0 = P.promote(repo, repo, c1, _rec(repo, c1), on="2026-10-28", session="s")
    if plant == "ref_moved":
        _g(repo, "update-ref", P.LIVE_READY_REF, c2)
    elif plant == "tag_deleted":
        _g(repo, "tag", "-d", out0.tag)
    elif plant == "tag_repointed":
        _g(repo, "tag", "-f", "-a", out0.tag, c2, "-m", "moved")
    elif plant == "tag_by_hand":
        _g(repo, "tag", "-a", "live/r20261028-hand000", c2, "-m", "hand")
    out, _, detail = _read(repo)
    assert out == "AMBER", (plant, detail)


def test_a_clean_twin_of_each_plant_reads_green(repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, 2)
    P.promote(repo, repo, c1, _rec(repo, c1), on="2026-10-27", session="s")
    P.promote(repo, repo, c2, _rec(repo, c2), on="2026-10-28", session="s")
    assert _read(repo)[0] == "GREEN"


def test_a_rewritten_chain_is_seen_against_last_nights_anchor(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-28", session="s")
    rows, _ = P.read_acts(repo)
    out, _, detail = _read(repo, anchor=(0, "f" * 64))
    assert out == "AMBER" and "rewritten" in detail
    assert _read(repo, anchor=(0, rows[0]["hash"]))[0] == "GREEN"


def _release(tmp_path, repo, commit, promotion):
    rel = tmp_path / "releases" / "r20261028-x"
    rel.mkdir(parents=True)
    st = {"commit": commit, "release_id": "r20261028-x"}
    if promotion is not None:
        st["promotion"] = promotion
    (rel / LR.STAMP).write_text(json.dumps(st), encoding="utf-8")
    LR.write_release_state(repo, {"current": "r20261028-x", "previous": None, "history": []})


def test_an_adopted_unpromoted_release_is_named(repo, tmp_path):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-28", session="s")
    _release(tmp_path, repo, c, {"status": "UNPROMOTED", "said": "--unpromoted"})
    out, _, detail = _read(repo)
    assert out == "AMBER" and "UNPROMOTED" in detail


def test_a_legacy_release_is_noted_never_a_finding(repo, tmp_path):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c), on="2026-10-28", session="s")
    _release(tmp_path, repo, c, None)
    out, _, detail = _read(repo)
    assert out == "GREEN" and "LEGACY" in detail


def test_shadow_turns_red_and_amber_into_skipped_with_the_reading(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c, fails=["t::x"]), on="2026-10-28", session="s")
    r = RP.promotion_receipt("2026-10-28", str(repo), shadow=True, health_root=str(repo / "nohealth"))
    assert r.outcome == "SKIPPED" and "would read RED" in r.detail


def test_an_unreadable_record_reads_error_never_raises(repo, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(RP, "reading_for", boom)
    assert RP.promotion_receipt("2026-10-28", str(repo)).outcome == "ERROR"


# ------------------------------------------------------------ the daily attempt
def test_an_attempt_is_started_once_per_head_per_night(repo):
    seen = []
    ok, _ = RP.start_daily_attempt(repo, repo, run_on="2026-10-28", spawn=lambda a, l: seen.append(a))
    assert ok and seen and seen[0][-4:] == ["--session", "nightly", "--on", "2026-10-28"]
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _rec(repo, c, fails=["t::x"]), on="2026-10-28", session="nightly")
    ok, why = RP.start_daily_attempt(repo, repo, run_on="2026-10-28", spawn=lambda a, l: seen.append(a))
    assert not ok and "already attempted" in why and len(seen) == 1


def test_no_attempt_while_one_is_running(repo):
    c = _g(repo, "rev-parse", "HEAD")
    with P.attempt_lock(repo, c, on="2026-10-28", session="s"):
        ok, why = RP.should_attempt(repo, repo, run_on="2026-10-28")
        assert not ok and "running" in why
    assert RP.should_attempt(repo, repo, run_on="2026-10-28")[0]


def test_a_stale_lock_is_replaced(repo):
    p = P.attempt_path(repo)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"pid": 999999991, "commit": "x"}), encoding="utf-8")
    assert P.running_attempt(repo) is None
    with P.attempt_lock(repo, "c", on="2026-10-28", session="s"):
        assert json.loads(p.read_text(encoding="utf-8"))["pid"] == os.getpid()
    assert not p.exists()


def test_a_second_lock_is_refused(repo):
    with P.attempt_lock(repo, "c", on="2026-10-28", session="s"):
        with pytest.raises(P.AttemptRunning):
            with P.attempt_lock(repo, "c", on="2026-10-28", session="t"):
                pass


def test_a_worktree_never_starts_an_attempt(repo, tmp_path):
    wt = tmp_path / "wt"
    _g(repo, "worktree", "add", "-q", "--detach", str(wt))
    try:
        ok, why = RP.should_attempt(wt, repo, run_on="2026-10-28")
        assert not ok and "not the live tree" in why
    finally:
        # never the plain removal command (CL-167, 28.F(iv)); this scratch tree
        # holds no junction, and rmtree does not follow one (R-GIT-4 E6)
        import shutil
        shutil.rmtree(wt, ignore_errors=True)
        _g(repo, "worktree", "prune")
