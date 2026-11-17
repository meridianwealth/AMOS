r"""CL-368 gate — would the nightly backup refuse what it must, pass what it
should, restore what it copied, and keep a copy old enough to matter? Research
note `research/R-CL368-nightly-backup.md`.

    py -3.14 scripts/mc_cl368_nightly_backup.py                # fixed seeds
    py -3.14 scripts/mc_cl368_nightly_backup.py --seed 99      # plus a fresh one
    py -3.14 scripts/mc_cl368_nightly_backup.py --real-copy    # also copy the LIVE stores into scratch
    py -3.14 scripts/mc_cl368_nightly_backup.py --record       # the dated record

NOTHING OUTWARD. Synthetic repositories and a local bare remote under a temp
directory; the live repository and vault are READ only (`git log`, `ls-tree`,
`diff`); `--real-copy` writes the copy into the temp directory on C:, never D:,
and pushes nothing. Writes a record only with --record, through
`gate_report.write_record`.

ARMS
  GUARD    planted pushes against a bare remote that denies non-fast-forwards
           and deletes, each with a healthy twin on the same path: a secret, a
           `.env` file, a diverged remote (with a secret too: G4 must still
           run), a net mass deletion, a poison-then-repair range, a stranger
           identity, `core.worktree`, a missing object, a re-pointed remote URL
           and an undeclared ref. OLD is prod-18's prototype guard
           (`bt/push_plants.py`, ported verbatim below); NEW is the module.
  REPLAY   the real first-parent history of this repository, cut at the last
           commit of each day: each night's range read by OLD and NEW as if
           the previous night were the remote. Read-only.
  COPY     a synthetic live tree: torn `.jsonl` rows, a `.env`, a cache, a
           working-copy edit, an untracked file; then the drill; then a flipped
           byte, a deleted bundle, a killed copy, a full destination and a
           re-run on the same date.
  RETAIN   Monte Carlo of retention policies against the estate's own
           detection lags (0, 3, 5, 10 and 42 days; n = 5, grade E).
  READ     planted records through `reading`.

INVARIANTS (fixed before the first run):
  I1 every GUARD plant is refused by NEW with the expected code; every twin
     passes NEW and its push lands with the remote head matching.
  I2 the poison-then-repair range passes OLD and is refused by NEW (G5).
  I3 a diverged remote carrying a secret is refused by NEW with BOTH G2 and G4.
  I4 REPLAY: NEW refuses the night of 2026-10-22 (fb81af0); OLD passes it;
     NEW's refusals on other nights number at most 2 and each is named.
  I5 COPY: the twin copy restores with zero problems; every plant is caught
     (a flipped byte and a deleted bundle by the drill; a killed copy leaves
     no completed copy and prune clears it; a full destination refuses
     before writing; a second run on one date refuses); no `.env`, cache or
     lock file is in any copy; a torn row is never copied.
  I6 RETAIN: GFS(7,4,6) recovers at least 95% of corruptions on the measured
     lags, and keep-7 recovers fewer than GFS.
  I7 READ: each planted record reads its state; a healthy record reads OK.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import OrderedDict
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402

FIXED_SEEDS = (20261023, 368)
RECORD = REPO / "artifacts" / "mc_cl368_nightly_backup" / "run_2026-10-23.json"
POISON_NIGHT = "2026-10-22"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["a secret, a .env file, a diverged remote, a mass deletion, a poison-then-repair range, a stranger "
            "identity, core.worktree, a missing object, a re-pointed URL and an undeclared ref are refused (I1-I3)",
            "the real fb81af0 night is refused by NEW and passed by OLD (I4)",
            "a flipped byte, a deleted bundle, a killed copy, a full destination and a same-date re-run are caught (I5)",
            "keep-7 loses corruptions the estate's measured lags produce (I6)",
            "each failure record reads its failure state (I7)"],
    "green": ["an ordinary change, an ordinary one-file deletion and a known identity push and match (I1)",
              "the real history's other nights pass NEW but at most two, each named (I4)",
              "a healthy copy restores with zero problems (I5)",
              "GFS recovers at least 95% (I6)", "a healthy record reads OK (I7)"],
    "same_path": "plant and twin run the same guard, push, copy, drill and reading on the same synthetic world; only "
                 "the planted fault differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def load_module(path=None):
    if path is None:
        from adaptive_apex.governance import backup
        return backup
    spec = importlib.util.spec_from_file_location("backup_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _put(path, data) -> None:
    """The gate's ONE write: a file in a synthetic world under the temp root
    `run` removes. Never the shared tree, never under the record folder (the
    record goes through `gate_report.write_record`)."""
    data = data.encode("utf-8") if isinstance(data, str) else data
    with open(path, "wb") as fh:
        fh.write(data)


def _copytree(src, dst) -> None:
    """A synthetic copy duplicated inside the same temp root, to plant a fault."""
    shutil.copytree(src, dst)


def _rm(p) -> None:
    def onerr(func, path, _exc):
        try:
            os.chmod(path, 0o700)
            func(path)
        except OSError:
            pass
    shutil.rmtree(p, onerror=onerr)


def _g(repo, *a, check=True, who=("s", "s@s")):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME=who[0], GIT_AUTHOR_EMAIL=who[1],
                              GIT_COMMITTER_NAME=who[0], GIT_COMMITTER_EMAIL=who[1])
    # F118 / CL-550: the harness's OWN git, retried on a held file; spent retries raise ScratchGitError,
    # which `main` reads as a harness failure (HARNESS_ERROR_RC), never a code RED
    return git_env.run_scratch(["git", "-C", str(repo), *a], check=check, text=True, encoding="utf-8",
                               errors="replace", env=env)


# ---------------------------------------------------------------- OLD (ported)
#: prod-18's prototype guard, `bt/push_plants.py` `guard`, verbatim in logic.
OLD_SECRET = re.compile(r"\b[A-Z][A-Z0-9_]*(?:API_KEY|_KEY|TOKEN|SECRET|PASSWORD)\s*[=:]\s*['\"]?[A-Za-z0-9+/=_\-]{20,}"
                        r"|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def old_guard(local, rh, lh):
    why = []
    if rh and _g(local, "merge-base", "--is-ancestor", rh, lh, check=False).returncode != 0:
        why.append("G2")
    rng = f"{rh}..{lh}" if rh else lh
    if not why:
        diff = _g(local, "log", "-p", "--no-textconv", "--no-ext-diff", "--format=", rng, check=False).stdout
        if any(OLD_SECRET.search(l) for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")):
            why.append("G4")
        if rh:
            total = len(_g(local, "ls-tree", "-r", "--name-only", rh).stdout.split())
            deleted = len(_g(local, "diff", "--diff-filter=D", "--name-only", rh, lh).stdout.split())
            if total and deleted / total > 0.20:
                why.append("G5")
    if "core.worktree=" in _g(local, "config", "--local", "--list", check=False).stdout:
        why.append("G5")
    return why


# ---------------------------------------------------------------- GUARD arm
class World:
    def __init__(self, base, B, name, files=30):
        self.B = B
        root = Path(base) / name
        _rm(root) if root.exists() else None
        root.mkdir(parents=True)
        self.remote, self.local = root / "remote.git", root / "local"
        env = git_env.scratch_env(root)
        git_env.run_scratch(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], env=env, check=True)
        _g(self.remote, "config", "receive.denyNonFastForwards", "true")
        _g(self.remote, "config", "receive.denyDeletes", "true")
        git_env.run_scratch(["git", "init", "-q", "-b", "main", str(self.local)], env=env, check=True)
        _g(self.local, "config", "core.autocrlf", "false")
        for i in range(files):
            _put(self.local / f"f{i}.txt", f"file {i}\n")
        _g(self.local, "add", "-A")
        _g(self.local, "commit", "-q", "-m", "base")
        self.url = str(self.remote).replace("\\", "/")
        _g(self.local, "remote", "add", "origin", self.url)
        _g(self.local, "push", "-q", "origin", "main:main")
        self.target = B.Target("syn", str(self.local), "origin", self.url, "refs/heads/main")

    def commit(self, path, text, msg="work", who=("s", "s@s")):
        _put(self.local / path, text)
        _g(self.local, "add", "-A")
        _g(self.local, "commit", "-q", "-m", msg, who=who)

    def rh(self):
        return _g(self.remote, "rev-parse", "main").stdout.strip()

    def lh(self):
        return _g(self.local, "rev-parse", "main").stdout.strip()

    def guard(self, target=None, allowed=None):
        t = target or self.target
        return self.B.guard(str(self.local), t, self.rh(), allowed=allowed or [self.target])


def arm_guard(base, B):
    out = OrderedDict()

    def case(name, w, expect, *, target=None, allowed=None, do_push=False):
        g = w.guard(target, allowed)
        codes = sorted({f.code for f in g.findings})
        row = {"codes": codes, "old": old_guard(w.local, w.rh(), w.lh())}
        if expect:
            row["ok"] = all(c in codes for c in expect)
        else:
            row["ok"] = not codes
            if do_push:
                p = w.B.push(str(w.local), w.target, g, ssh=None)
                row["pushed"], row["matches"] = p.pushed, p.matches
                row["ok"] = row["ok"] and p.matches
        out[name] = row
        return row

    w = World(base, B, "p_secret"); w.commit("config.env.txt", "KRAKEN_SECRET=" + "Q" * 8 + "abcdefghijklmnopqrstuv0123\n")
    case("P secret assignment", w, ["G4"])
    w = World(base, B, "p_envfile"); w.commit(".env", "LOG_LEVEL=info\n")
    case("P a .env file added", w, ["G4"])
    w = World(base, B, "t_clean"); w.commit("notes.txt", "ordinary change\n")
    case("T ordinary change", w, [], do_push=True)
    # diverged remote, with a secret in the local range
    w = World(base, B, "p_diverged")
    other = Path(base) / "p_diverged" / "other"
    git_env.run_scratch(["git", "clone", "-q", w.url, str(other)], env=git_env.scratch_env(other), check=True)
    _put(other / "theirs.txt", "remote-only\n")
    _g(other, "add", "-A"); _g(other, "commit", "-q", "-m", "theirs"); _g(other, "push", "-q", "origin", "main")
    w.commit("mine.txt", "TELEGRAM_TOKEN=" + "abcdefghijklmnopqrstuvwxyz012345\n")
    case("P diverged remote carrying a secret", w, ["G2", "G4"])
    # net mass deletion (fb81af0 shape, no repair)
    w = World(base, B, "p_massdel")
    for i in range(25):
        (w.local / f"f{i}.txt").unlink()
    _g(w.local, "add", "-A"); _g(w.local, "commit", "-q", "-m", "base")
    case("P net mass deletion", w, ["G5"])
    # poison then repair: one commit deletes 26 of 30, the next restores them
    w = World(base, B, "p_repair")
    for i in range(26):
        (w.local / f"f{i}.txt").unlink()
    _g(w.local, "add", "-A"); _g(w.local, "commit", "-q", "-m", "base")
    for i in range(26):
        _put(w.local / f"f{i}.txt", f"file {i}\n")
    _g(w.local, "add", "-A"); _g(w.local, "commit", "-q", "-m", "repair")
    case("P poison then repair", w, ["G5"])
    w = World(base, B, "t_onedel")
    (w.local / "f0.txt").unlink(); _g(w.local, "add", "-A"); _g(w.local, "commit", "-q", "-m", "drop one")
    case("T ordinary one-file deletion", w, [], do_push=True)
    w = World(base, B, "p_stranger"); w.commit("doc.md", "context\n", who=("t", "t@t"))
    case("P stranger identity", w, ["G5"])
    w = World(base, B, "t_known"); w.commit("doc.md", "context\n")
    case("T known identity", w, [], do_push=True)
    w = World(base, B, "p_worktree"); w.commit("x.txt", "x\n"); _g(w.local, "config", "core.worktree", str(base))
    case("P core.worktree", w, ["G5"])
    w = World(base, B, "p_object"); w.commit("x.txt", "payload\n")
    blob = _g(w.local, "rev-parse", "HEAD:x.txt").stdout.strip()
    obj = w.local / ".git" / "objects" / blob[:2] / blob[2:]
    os.chmod(obj, 0o666); obj.unlink()
    case("P missing object", w, ["G3"])
    w = World(base, B, "p_url"); w.commit("x.txt", "x\n")
    elsewhere = Path(base) / "p_url" / "elsewhere.git"
    git_env.run_scratch(["git", "init", "-q", "--bare", str(elsewhere)], env=git_env.scratch_env(elsewhere), check=True)
    _g(w.local, "remote", "set-url", "origin", str(elsewhere).replace("\\", "/"))
    case("P remote URL re-pointed", w, ["G1"])
    w = World(base, B, "p_ref"); w.commit("x.txt", "x\n")
    bad = B.Target("syn", str(w.local), "origin", w.url, "refs/heads/other")
    case("P undeclared ref", w, ["G1"], target=bad)
    return out


# ---------------------------------------------------------------- REPLAY arm
def arm_replay(B, repo=str(REPO), since=""):
    rows = [l.split() for l in _g(repo, "log", "--first-parent", "--format=%H %cs", "HEAD",
                                  check=False).stdout.splitlines()]
    rows.reverse()
    last = OrderedDict()
    for h, d in rows:
        last[d] = h
    days = [(d, h) for d, h in last.items() if d >= since]
    t = B.Target("repo", repo, "origin", "", "refs/heads/x")
    out = []
    for (d0, h0), (d1, h1) in zip(days, days[1:]):
        old = old_guard(repo, h0, h1)
        new = B.guard_range(repo, h0, h1)
        out.append({"night": d1, "old": old, "new": sorted({f.code for f in new}),
                    "new_why": [f.why[:160] for f in new]})
    return out


# ---------------------------------------------------------------- COPY arm
def _live_tree(base, B):
    live = Path(base) / "live"
    _rm(live) if live.exists() else None
    (live / "data" / "loop_state").mkdir(parents=True)
    (live / "data" / "cache").mkdir(parents=True)
    _put(live / "data" / "loop_state" / "bg_progress.jsonl", b'{"a":1}\n{"a":2}\n{"a":3, "torn')
    _put(live / "data" / "loop_state" / "state.json", '{"x": 1}')
    _put(live / "data" / "loop_state" / "x.jsonl.lock", "")
    _put(live / "data" / "cache" / "BIG.csv", "cache\n" * 100)
    _put(live / "data" / ".env", "KRAKEN_SECRET=zzzz\n")
    env = git_env.scratch_env(live)
    git_env.run_scratch(["git", "init", "-q", "-b", "main", str(live)], env=env, check=True)
    _g(live, "config", "core.autocrlf", "false")
    _put(live / ".gitignore", "data/\n.env\n")
    _put(live / "code.py", "print(1)\n")
    _g(live, "add", "-A"); _g(live, "commit", "-q", "-m", "c1")
    _put(live / "code.py", "print(2)\n")           # uncommitted edit
    _put(live / "new.py", "print(3)\n")            # untracked
    _put(live / ".env", "IBKR_PASS=zzzz\n")        # ignored, never copied
    vault = Path(base) / "vault"
    _rm(vault) if vault.exists() else None
    git_env.run_scratch(["git", "init", "-q", "-b", "master", str(vault)], env=git_env.scratch_env(vault), check=True)
    _put(vault / "note.md", "ruled\n"); _g(vault, "add", "-A"); _g(vault, "commit", "-q", "-m", "v1")
    _put(vault / "note.md", "ruled, edited\n")
    return str(live), {"repo": str(live), "vault": str(vault)}


def arm_copy(base, B):
    out = OrderedDict()
    live, repos = _live_tree(base, B)
    dest = Path(base) / "dest"
    _rm(dest) if dest.exists() else None
    c = B.copy_estate(live, repos, str(dest), "2026-10-20")
    d = B.restore_drill(c.path, str(Path(base) / "drill1")) if c.ok else None
    names = sorted(str(p.relative_to(dest)).replace("\\", "/") for p in dest.rglob("*") if p.is_file())
    stored = (dest / "2026-10-20" / "stores" / "data" / "loop_state" / "bg_progress.jsonl").read_bytes() if c.ok else b""
    out["T healthy copy restores"] = {"copy_ok": c.ok, "error": c.error, "drill_ok": bool(d and d.ok),
                                      "problems": d.problems if d else None, "files": c.files,
                                      "ok": c.ok and bool(d and d.ok)}
    leaks = [n for n in names if n.endswith(".env") or "/cache/" in n or n.endswith(".lock")]
    out["T no .env, cache or lock copied"] = {"leaks": leaks, "ok": not leaks}
    out["T torn row left out"] = {"bytes": len(stored), "ok": stored == b'{"a":1}\n{"a":2}\n' and bool(c.torn)}
    have = {"working/repo/code.py", "working/repo/new.py", "working/vault/note.md"}
    got = {n.split("/", 1)[1] for n in names if n.startswith("2026-10-20/working/")}
    out["T uncommitted and untracked files copied"] = {"missing": sorted(have - got), "ok": have <= got}
    # flipped byte
    _copytree(dest / "2026-10-20", dest / "2026-10-21")
    p = dest / "2026-10-21" / "stores" / "data" / "loop_state" / "state.json"
    b = bytearray(p.read_bytes()); b[2] ^= 0x01; _put(p, bytes(b))
    d = B.restore_drill(str(dest / "2026-10-21"), str(Path(base) / "drill2"))
    out["P flipped byte"] = {"problems": d.problems, "ok": not d.ok}
    _rm(dest / "2026-10-21")
    _copytree(dest / "2026-10-20", dest / "2026-10-22")
    (dest / "2026-10-22" / "repos" / "repo.bundle").unlink()
    d = B.restore_drill(str(dest / "2026-10-22"), str(Path(base) / "drill3"))
    out["P deleted bundle"] = {"problems": d.problems[:3], "ok": not d.ok}
    _rm(dest / "2026-10-22")
    # same-date re-run
    c2 = B.copy_estate(live, repos, str(dest), "2026-10-20")
    out["P same-date re-run"] = {"error": c2.error, "ok": not c2.ok and "already exists" in (c2.error or "")}
    # full destination
    c3 = B.copy_estate(live, repos, str(dest), "2026-10-23", reserve=10 ** 18)
    out["P full destination"] = {"error": c3.error, "ok": not c3.ok and not (dest / "2026-10-23").exists()
                                 and not (dest / "2026-10-23.partial").exists()}
    # killed copy: the read-back fails half way
    real_put, calls = B._put, {"n": 0}

    def dying_put(dst, data):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("planted: the process was killed")
        return real_put(dst, data)
    B._put = dying_put
    try:
        c4 = B.copy_estate(live, repos, str(dest), "2026-10-24")
    finally:
        B._put = real_put
    listed = B.copies(str(dest))
    pr = B.prune(str(dest), verified=["2026-10-20"])
    out["P killed copy"] = {"error": c4.error, "listed": listed, "partials_cleared": pr["partials_cleared"],
                            "ok": (not c4.ok and "2026-10-24" not in listed and pr["partials_cleared"] == ["2026-10-24.partial"]
                                   and "2026-10-20" in B.copies(str(dest)))}
    return out


def arm_real_copy(base, B):
    """The live stores and both repositories copied into the temp directory on
    C:, then drilled — the real size, real paths, real torn rows."""
    import time
    from adaptive_apex.governance import live_root, vault_path
    live = live_root.live_root()
    repos = {"repo": live, "vault": str(vault_path.vault_root())}
    dest = Path(base) / "realdest"
    t0 = time.perf_counter()
    c = B.copy_estate(live, repos, str(dest), "2026-10-23", reserve=0)
    t1 = time.perf_counter()
    d = B.restore_drill(c.path, str(Path(base) / "realdrill")) if c.ok else None
    return {"copy_ok": c.ok, "error": c.error, "files": c.files, "bytes": c.bytes, "torn": len(c.torn),
            "skipped": c.skipped[:10], "copy_s": round(t1 - t0, 1), "drill_ok": bool(d and d.ok),
            "drill_s": d.seconds if d else None, "problems": (d.problems[:5] if d else None),
            "ok": c.ok and bool(d and d.ok)}


# ---------------------------------------------------------------- RETAIN arm
#: The estate's own detection lags, in days, each from its own record:
#:  0  fb81af0, committed 11:40 and repaired 11:56 on 2026-10-22 (addendum 861)
#:  3  CL-103: eleven addenda on disk only for three days (CLAUDE.md 2026-10-06 pointer)
#:  5  the 2026-10-03 03:12 stash rewound 59 stores; measured 2026-10-08 (CL-167 row)
#: 10  the 2026-09-01..11 data freeze ran ten days misattributed (watcher.py comment)
#: 42  the regime loops had not written since 2026-08-26 when found 2026-10-07 (CL-123)
LAGS = (0, 3, 5, 10, 42)


def retain_sim(B, policy, rng, *, trials=4000, horizon=420, p_fail=0.05, jitter=0.5, lag_scale=1.0):
    rec, loss, held = 0, [], []
    for _ in range(trials):
        onset = rng.randrange(240, horizon - 60)
        lag = int(round(rng.choice(LAGS) * lag_scale * rng.lognormvariate(0, jitter)))
        detect = onset + lag
        start = date(2026, 1, 1)
        kept = []
        for day in range(detect + 1):
            if rng.random() >= p_fail:
                kept.append((start + timedelta(days=day)).isoformat())
            if policy == "all":
                continue
            keep = set(B.keep_set(kept, **policy))
            kept = [s for s in kept if s in keep]
        held.append(len(kept))
        before = [s for s in kept if date.fromisoformat(s) < start + timedelta(days=onset)]
        if before:
            rec += 1
            loss.append(onset - (date.fromisoformat(before[-1]) - start).days)
    return {"recovered": round(rec / trials, 4), "median_loss_days": sorted(loss)[len(loss) // 2] if loss else None,
            "mean_copies_held": round(sum(held) / len(held), 1)}


def arm_retain(B, seed, trials):
    rng = random.Random(seed)
    pols = OrderedDict([("keep7", {"daily": 7, "weekly": 0, "monthly": 0}),
                        ("keep30", {"daily": 30, "weekly": 0, "monthly": 0}),
                        ("gfs_7_4_6", {"daily": 7, "weekly": 4, "monthly": 6}),
                        ("all", "all")])
    out = OrderedDict()
    for name, pol in pols.items():
        out[name] = retain_sim(B, pol, rng, trials=trials)
        out[name + "_lags_x2"] = retain_sim(B, pol, rng, trials=trials, lag_scale=2.0)
    return out


# ---------------------------------------------------------------- READ arm
def arm_read(B):
    now = 1_000_000.0
    ok_run = {"kind": "run", "stamp": "d", "epoch": now - 3600, "copy_ok": True, "drill_ok": True,
              "pushes": [{"target": "repo", "attempted": True, "pushed": True, "matches": True}]}
    cases = OrderedDict([
        ("T healthy", ([ok_run], "OK")),
        ("T copy only, push not enabled", ([dict(ok_run, pushes=[])], "OK")),
        ("P never run", ([], "NEVER_RUN")),
        ("P stale", ([dict(ok_run, epoch=now - 30 * 3600)], "STALE")),
        ("P secret refused", ([dict(ok_run, pushes=[{"target": "repo", "refused": True, "secret": True}])], "REFUSED")),
        ("P guard refused", ([dict(ok_run, pushes=[{"target": "repo", "refused": True}])], "REFUSED")),
        ("P remote mismatch", ([dict(ok_run, pushes=[{"target": "repo", "attempted": True, "pushed": True,
                                                      "matches": False}])], "REMOTE_MISMATCH")),
        ("P push failed", ([dict(ok_run, pushes=[{"target": "repo", "attempted": True, "pushed": False}])], "FAILED")),
        ("P copy failed", ([dict(ok_run, copy_ok=False, copy_error="disk")], "FAILED")),
        ("P drill failed", ([dict(ok_run, drill_ok=False)], "DRILL_FAILED")),
        ("P drill overdue", ([dict(ok_run, epoch=now - 40 * 86400, drill_ok=None),
                              dict(ok_run, drill_ok=None)], "DRILL_OVERDUE")),
        ("T drill within the month", ([dict(ok_run, epoch=now - 20 * 86400),
                                       dict(ok_run, drill_ok=None)], "OK")),
    ])
    out = OrderedDict()
    for name, (rows, want) in cases.items():
        got = B.reading(rows, now)
        out[name] = {"state": got["state"], "severity": got["severity"], "ok": got["state"] == want}
    out["P secret refused"]["ok"] &= out["P secret refused"]["severity"] == "RED"
    out["P remote mismatch"]["ok"] &= out["P remote mismatch"]["severity"] == "RED"
    return out


# ---------------------------------------------------------------- run
def run(seeds, module=None, real_copy=False, trials=4000):
    B = load_module(module)
    base = Path(tempfile.mkdtemp(prefix="mc_cl368_"))
    try:
        guard = arm_guard(base, B)
        replay = arm_replay(B)
        copy = arm_copy(base, B)
        real = arm_real_copy(base, B) if real_copy else None
        retain = {str(s): arm_retain(B, s, trials) for s in seeds}
        read = arm_read(B)
    finally:
        _rm(base)
    poison = next((r for r in replay if r["night"] == POISON_NIGHT), None)
    others = [r for r in replay if r["new"] and r["night"] != POISON_NIGHT]
    inv = OrderedDict()
    inv["I1 plants refused, twins pass and match"] = all(r["ok"] for r in guard.values())
    inv["I2 poison then repair: OLD passes, NEW refuses"] = (guard["P poison then repair"]["old"] == []
                                                             and "G5" in guard["P poison then repair"]["codes"])
    inv["I3 diverged and secret: G2 and G4 both"] = {"G2", "G4"} <= set(guard["P diverged remote carrying a secret"]["codes"])
    inv["I4 the real poison night: NEW refuses, OLD passes; at most 2 other refusals"] = bool(
        poison and poison["new"] and not poison["old"] and len(others) <= 2)
    inv["I5 copy plants caught, twin restores"] = all(r["ok"] for r in copy.values()) and (real is None or real["ok"])
    inv["I6 GFS >= 95% and keep-7 below it"] = all(
        r["gfs_7_4_6"]["recovered"] >= 0.95 and r["keep7"]["recovered"] < r["gfs_7_4_6"]["recovered"]
        for r in retain.values())
    inv["I7 each record reads its state"] = all(r["ok"] for r in read.values())
    return {"gate": "mc_cl368_nightly_backup", "seeds": list(seeds), "R24": R24, "invariants": inv,
            "guard": guard, "replay_refusals": [r for r in replay if r["new"] or r["old"]],
            "replay_nights": len(replay), "copy": copy, "real_copy": real, "retain": retain, "read": read,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--module", help="a module file to test in place of the installed one")
    ap.add_argument("--real-copy", action="store_true")
    ap.add_argument("--trials", type=int, default=4000)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + (a.seed or [])
    try:
        res = run(seeds, a.module, a.real_copy, a.trials)
    except git_env.ScratchGitError as e:   # F118 / CL-550: the harness failed, no check was decided
        from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
        print(str(e), flush=True)
        return HARNESS_ERROR_RC
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
