"""F104 / CL-368: the nightly backup's guard, copy, drill, retention and reading.

Each plant has a healthy twin on the same path (R-24). The repositories are
synthetic, under tmp_path, with their git environment from `git_env` (CL-358).
The gate with the real-history replay and the retention Monte Carlo is
`scripts/mc_cl368_nightly_backup.py`.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B
from adaptive_apex.governance import git_env


def _g(repo, *a, who=("s", "s@s")):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME=who[0], GIT_AUTHOR_EMAIL=who[1],
                              GIT_COMMITTER_NAME=who[0], GIT_COMMITTER_EMAIL=who[1])
    # F118 / CL-550: the test's OWN scratch git, retried on a held file ("unable to write file ...:
    # Permission denied" under close load); a failure that is not transient still fails the test
    r = git_env.run_scratch(["git", "-C", str(repo), *a], check=False, text=True, encoding="utf-8",
                            errors="replace", env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture()
def short():
    """A SHORT temp directory: a long pytest basetemp pushes git's object paths
    past Windows' MAX_PATH ("Filename too long"), measured 2026-10-23."""
    d = Path(tempfile.mkdtemp(prefix="b368_"))
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture()
def world(short):
    tmp_path = short
    remote, local = tmp_path / "remote.git", tmp_path / "local"
    env = git_env.scratch_env(tmp_path)
    git_env.run_scratch(["git", "init", "-q", "--bare", "-b", "main", str(remote)], env=env, check=True)
    _g(remote, "config", "receive.denyNonFastForwards", "true")
    git_env.run_scratch(["git", "init", "-q", "-b", "main", str(local)], env=env, check=True)
    _g(local, "config", "core.autocrlf", "false")
    for i in range(30):
        (local / f"f{i}.txt").write_text(f"file {i}\n")
    _g(local, "add", "-A")
    _g(local, "commit", "-q", "-m", "base")
    url = str(remote).replace("\\", "/")
    _g(local, "remote", "add", "origin", url)
    _g(local, "push", "-q", "origin", "main:main")
    t = B.Target("syn", str(local), "origin", url, "refs/heads/main")
    return local, remote, t


def _guard(local, remote, t):
    rh = _g(remote, "rev-parse", "main").strip()
    return B.guard(str(local), t, rh, allowed=[t])


def _codes(g):
    return sorted({f.code for f in g.findings})


# ------------------------------------------------------------------ guard
def test_an_ordinary_change_passes_pushes_and_the_remote_matches(world):
    local, remote, t = world
    (local / "n.txt").write_text("ordinary\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "work")
    g = _guard(local, remote, t)
    assert g.ok, g.findings
    p = B.push(str(local), t, g)
    assert p.pushed and p.matches


def test_poison_then_repair_is_refused_although_the_net_tree_is_whole(world):
    local, remote, t = world
    for i in range(26):
        (local / f"f{i}.txt").unlink()
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "base")
    for i in range(26):
        (local / f"f{i}.txt").write_text(f"file {i}\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "repair")
    g = _guard(local, remote, t)
    assert "G5" in _codes(g) and any("deletes 26 of its parent's 30" in f.why for f in g.findings)
    p = B.push(str(local), t, g)
    assert not p.pushed and _g(remote, "rev-parse", "main").strip() == g.remote_head


def test_a_one_file_deletion_is_not_poisoning(world):
    local, remote, t = world
    (local / "f0.txt").unlink()
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "drop one")
    assert _guard(local, remote, t).ok


def test_an_identity_the_remote_never_carried_is_refused_and_a_known_one_is_not(world):
    local, remote, t = world
    (local / "a.md").write_text("a\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "ok")
    assert _guard(local, remote, t).ok
    (local / "b.md").write_text("b\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "base", who=("t", "t@t"))
    g = _guard(local, remote, t)
    assert "G5" in _codes(g) and any("t@t" in f.why for f in g.findings)


def test_a_secret_is_refused_even_when_the_remote_has_diverged(world, short):
    local, remote, t = world
    tmp_path = short
    other = tmp_path / "other"
    git_env.run_scratch(["git", "clone", "-q", t.url, str(other)], env=git_env.scratch_env(other), check=True)
    (other / "theirs.txt").write_text("x\n")
    _g(other, "add", "-A"); _g(other, "commit", "-q", "-m", "theirs"); _g(other, "push", "-q", "origin", "main")
    (local / "cfg.txt").write_text("KRAKEN_SECRET=" + "Qw3rTy" * 5 + "\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "work")
    assert {"G2", "G4"} <= set(_codes(_guard(local, remote, t)))


def test_a_placeholder_value_is_not_a_secret_and_a_long_literal_is():
    assert B.scan_added_lines('+++ b/t.py\n+FAKE_KEY = "fakefakefakefakefakefakefake1234"\n') == []
    assert B.scan_added_lines('+++ b/c.py\n+API_KEY = "' + "Zq8Lm2Np4Rt6" + 'Vx9Bc1Df3Gh5Jk7"\n') == [("assignment", "c.py")]
    assert B.scan_added_lines("+++ b/.env\n+LOG=1\n") == [("env_file", ".env")]
    assert B.scan_added_lines("+++ b/.env.example\n+LOG=1\n") == []


def test_a_re_pointed_remote_url_and_an_undeclared_ref_are_refused(world, tmp_path):
    local, remote, t = world
    other = B.Target("syn", str(local), "origin", t.url, "refs/heads/other")
    assert "G1" in _codes(B.guard(str(local), other, None, allowed=[t]))
    _g(local, "remote", "set-url", "origin", str(tmp_path / "elsewhere.git").replace("\\", "/"))
    assert "G1" in _codes(_guard(local, remote, t))


def test_the_push_argv_can_never_force_or_delete(world):
    _, _, t = world
    argv = B.push_argv(t)
    assert argv == ["push", "--porcelain", "origin", "refs/heads/main:refs/heads/main"]
    assert not any(a.startswith(("--force", "+", "--delete", "--mirror")) for a in argv)


def test_core_worktree_in_the_config_is_refused(world, tmp_path):
    local, remote, t = world
    (local / "a.md").write_text("a\n")
    _g(local, "add", "-A"); _g(local, "commit", "-q", "-m", "ok")
    _g(local, "config", "core.worktree", str(tmp_path))
    assert "G5" in _codes(_guard(local, remote, t))


# ------------------------------------------------------------------ copy and drill
@pytest.fixture()
def estate(short):
    tmp_path = short
    live = tmp_path / "live"
    (live / "data" / "s").mkdir(parents=True)
    (live / "data" / "cache").mkdir(parents=True)
    (live / "data" / "s" / "rows.jsonl").write_bytes(b'{"a":1}\n{"a":2, "to')
    (live / "data" / "s" / "x.json").write_text('{"x": 1}')
    (live / "data" / "cache" / "SER.csv").write_text("c\n")
    (live / "data" / ".env").write_text("K=v\n")
    git_env.run_scratch(["git", "init", "-q", "-b", "main", str(live)], env=git_env.scratch_env(live), check=True)
    (live / ".gitignore").write_text("data/\n.env\n")
    (live / "code.py").write_text("1\n")
    _g(live, "add", "-A"); _g(live, "commit", "-q", "-m", "c")
    (live / "code.py").write_text("2\n")
    (live / ".env").write_text("SECRET=v\n")
    vault = tmp_path / "vault"
    git_env.run_scratch(["git", "init", "-q", "-b", "master", str(vault)], env=git_env.scratch_env(vault), check=True)
    (vault / "n.md").write_text("n\n"); _g(vault, "add", "-A"); _g(vault, "commit", "-q", "-m", "v")
    return str(live), {"repo": str(live), "vault": str(vault)}, tmp_path / "dest"


def test_a_copy_restores_and_carries_no_secret_cache_or_torn_row(estate, short):
    tmp_path = short
    live, repos, dest = estate
    c = B.copy_estate(live, repos, str(dest), "2026-10-23")
    assert c.ok, c.error
    names = [p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()]
    assert not [n for n in names if n.endswith(".env") or "/cache/" in n]
    assert (dest / "2026-10-23" / "stores" / "data" / "s" / "rows.jsonl").read_bytes() == b'{"a":1}\n'
    assert "2026-10-23/working/repo/code.py" in names and "2026-10-23/working/vault/n.md" in names
    d = B.restore_drill(c.path, str(tmp_path / "drill"))
    assert d.ok and d.checked == len(json.loads((dest / "2026-10-23" / B.MANIFEST).read_text())["files"])


def test_a_flipped_byte_fails_the_drill(estate, short):
    tmp_path = short
    live, repos, dest = estate
    c = B.copy_estate(live, repos, str(dest), "2026-10-23")
    p = dest / "2026-10-23" / "stores" / "data" / "s" / "x.json"
    p.write_bytes(p.read_bytes().replace(b"1", b"2"))
    d = B.restore_drill(c.path, str(tmp_path / "drill"))
    assert not d.ok and any("x.json" in s for s in d.problems)


def test_a_killed_copy_is_never_a_copy_and_prune_clears_it(estate, monkeypatch):
    live, repos, dest = estate
    assert B.copy_estate(live, repos, str(dest), "2026-10-22").ok
    calls = {"n": 0}
    real = B._put

    def dying(dst, data):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("killed")
        return real(dst, data)
    monkeypatch.setattr(B, "_put", dying)
    c = B.copy_estate(live, repos, str(dest), "2026-10-23")
    assert not c.ok and B.copies(str(dest)) == ["2026-10-22"]
    assert B.prune(str(dest), verified=["2026-10-22"])["partials_cleared"] == ["2026-10-23.partial"]
    assert B.copies(str(dest)) == ["2026-10-22"]


def test_a_date_is_never_copied_twice_and_a_full_destination_refuses_first(estate):
    live, repos, dest = estate
    assert B.copy_estate(live, repos, str(dest), "2026-10-23").ok
    again = B.copy_estate(live, repos, str(dest), "2026-10-23")
    assert not again.ok and "already exists" in again.error
    full = B.copy_estate(live, repos, str(dest), "2026-10-24", reserve=10 ** 18)
    assert not full.ok and not (dest / "2026-10-24").exists() and not (dest / "2026-10-24.partial").exists()


# ------------------------------------------------------------------ retention
def _days(n, start="2026-01-01"):
    from datetime import date, timedelta
    d0 = date.fromisoformat(start)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


def test_the_ruled_retention_keeps_the_newest_seven():
    ds = _days(20)
    assert B.keep_set(ds) == ds[-7:]


def test_grandfather_father_son_keeps_weeks_and_months_beyond_the_seven():
    ds = _days(200)
    k = B.keep_set(ds, daily=7, weekly=4, monthly=6)
    assert set(ds[-7:]) <= set(k) and len(k) > 7 and min(k) < ds[-60]


def test_prune_never_deletes_the_newest_verified_copy(tmp_path):
    for s in _days(10):
        (tmp_path / s).mkdir()
        (tmp_path / s / B.MANIFEST).write_text("{}")
    out = B.prune(str(tmp_path), verified=["2026-01-02"], daily=3)
    assert "2026-01-02" in out["kept"] and "2026-01-02" in B.copies(str(tmp_path))
    (tmp_path / "notes").mkdir()
    B.prune(str(tmp_path), daily=1)
    assert (tmp_path / "notes").is_dir()


# ------------------------------------------------------------------ reading
NOW = 1_000_000.0
OK = {"kind": "run", "stamp": "d", "epoch": NOW - 3600, "copy_ok": True, "drill_ok": True, "pushes": []}


@pytest.mark.parametrize("rows,state,sev", [
    ([OK], "OK", None),
    ([], "NEVER_RUN", "AMBER"),
    ([dict(OK, epoch=NOW - 27 * 3600)], "STALE", "AMBER"),
    ([dict(OK, pushes=[{"target": "repo", "refused": True, "secret": True}])], "REFUSED", "RED"),
    ([dict(OK, pushes=[{"target": "repo", "attempted": True, "pushed": True, "matches": False}])],
     "REMOTE_MISMATCH", "RED"),
    ([dict(OK, copy_ok=False, copy_error="disk")], "FAILED", "AMBER"),
    ([dict(OK, drill_ok=False)], "DRILL_FAILED", "AMBER"),
    ([dict(OK, epoch=NOW - 40 * 86400, drill_ok=None), dict(OK, drill_ok=None)], "DRILL_OVERDUE", "AMBER"),
])
def test_each_record_reads_its_state(rows, state, sev):
    r = B.reading(rows, NOW)
    assert (r["state"], r["severity"]) == (state, sev), r


def test_a_drill_is_due_monthly_as_ruled():
    rows = [dict(OK, stamp="2026-10-01")]
    assert not B.drill_due(rows, "2026-10-30") and B.drill_due(rows, "2026-10-31")
    assert B.drill_due([], "2026-10-23")


def test_the_store_path_is_classified_and_never_a_tracked_class():
    from adaptive_apex.governance import live_stores as LS
    rel = B.RECORD_REL.replace("\\", "/")
    assert LS.classify(rel) in LS.LEAVES


# ------------------------------------------------------------------ the watcher
def _watch(root):
    from adaptive_apex.health.watcher import run_cycle
    receipts, _ = run_cycle("2026-10-23", now=NOW, root=str(root), health_root=str(root / "health"))
    return [(r.question_id, r.outcome) for r in receipts if r.question_id == "WATCH.backup"]


def test_the_watcher_grades_nothing_before_the_backup_is_installed(tmp_path):
    assert _watch(tmp_path) == []


def test_the_watcher_reads_an_installed_backup_that_never_ran_as_amber(tmp_path):
    (tmp_path / os.path.dirname(B.RECORD_REL)).mkdir(parents=True)
    assert _watch(tmp_path) == [("WATCH.backup", "AMBER")]


def test_the_watcher_is_quiet_on_a_healthy_backup_and_red_on_a_secret(tmp_path):
    rec = tmp_path / B.RECORD_REL
    rec.parent.mkdir(parents=True)
    rec.write_text(json.dumps(OK) + "\n")
    assert _watch(tmp_path) == []
    rec.write_text(json.dumps(dict(OK, pushes=[{"target": "repo", "refused": True, "secret": True}])) + "\n")
    from adaptive_apex.health.watcher import run_cycle
    receipts, _ = run_cycle("2026-10-24", now=NOW, root=str(tmp_path), health_root=str(tmp_path / "health2"))
    assert [(r.question_id, r.outcome) for r in receipts if r.question_id == "WATCH.backup"] == [("WATCH.backup", "RED")]
