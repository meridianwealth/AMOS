r"""THE REPO WATCHER — did a run write the live repository? CL-358 (F22),
2026-10-23. Research note `research/R-CL358-git-isolation.md`.

THE GAP, NAMED (R3). fb81af0 "base" landed on the live branch and the live
`.git/config` was rewritten mid-morning on 2026-10-22, and nothing measured it:
sessions found it because `git status` read a benchmark copy. `git_env` closes
the route that incident travelled; this is the DETECTOR behind it, for routes
nobody has named yet.

WHAT IT DOES. `fingerprint` reads the live repository before a run (its
config file's bytes and keys, HEAD, every ref, and, when asked, the size and
mtime of every file under `data/`); `compare` reads it again after and names
each change:
  SUSPECT  the config file changed (the keys that moved are named), a
           `core.worktree` is set, HEAD switched branch, a ref was deleted or
           rewound, or a commit appeared that carries no
           `Commit-Route: safe_commit` trailer and is not an evidence snapshot
           on an `evidence/` branch.
  EXPECTED a routed commit (another session's, through the route), an
           evidence snapshot, a remote-tracking or notes ref that moved
           forward.
  NOTE     a live store changed. Standing loops write these all day, so a
           change is LISTED and never attributed to the run.
REPORT MODE (the only mode built): a SUSPECT verdict is printed and recorded,
never raised. Promoting it to a refusal is its own act, once the record shows
what a quiet run looks like.

LIMITS, stated. A change made and undone inside the window is invisible. A
SUSPECT finding names WHAT changed, not WHICH process changed it: a peer's
plain `git commit` during a suite reads SUSPECT too, and it is one
(HC.governance.commit_route names the same commit nightly). The store section
is only a list.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

from adaptive_apex.governance import git_env

ROUTE_KEY, ROUTE_VALUE = "Commit-Route", "safe_commit"
EVIDENCE_PREFIX = "refs/heads/evidence/"
EVIDENCE_SUBJECT = "evidence snapshot "
FORWARD_ONLY = ("refs/remotes/", "refs/notes/")
RECORD_REL = os.path.join("data", "governance", "repo_watch.jsonl")
SUSPECT, EXPECTED, NOTE, CLEAN = "SUSPECT", "EXPECTED", "NOTE", "CLEAN"
_FS, _RS = "\x1f", "\x1e"


def _git(repo, *args) -> Optional[str]:
    r = subprocess.run(["git", *args], cwd=os.fspath(repo), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=git_env.scrubbed(GIT_OPTIONAL_LOCKS="0"))
    return r.stdout if r.returncode == 0 else None


def _stores(live: Path) -> Dict[str, list]:
    out = {}
    base = live / "data"
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d != "cache"]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            out[Path(p).relative_to(live).as_posix()] = [st.st_size, st.st_mtime_ns]
    return out


def fingerprint(repo, *, stores: bool = False) -> dict:
    """What the live repository looks like now."""
    repo = Path(repo)
    common = git_env.git_common_dir(repo)
    if common is None:
        return {"repo": str(repo), "git": None}
    cfg = Path(common) / "config"
    raw = cfg.read_bytes() if cfg.is_file() else b""
    keys = _git(repo, "config", "--file", str(cfg), "--list") or ""
    refs = {}
    for line in (_git(repo, "for-each-ref", "--format=%(refname)%00%(objectname)") or "").splitlines():
        if "\0" in line:
            name, sha = line.split("\0", 1)
            refs[name] = sha
    head_ref = (_git(repo, "symbolic-ref", "-q", "HEAD") or "").strip()
    fp = {"repo": str(repo), "git": common, "config_sha": hashlib.sha256(raw).hexdigest(),
          "config": sorted(set(keys.splitlines())), "head_ref": head_ref,
          "head": (_git(repo, "rev-parse", "HEAD") or "").strip(), "refs": refs}
    if stores:
        fp["stores"] = _stores(repo)
    return fp


def _new_commits(repo, old: Optional[str], new: str, others: List[str]) -> List[dict]:
    """Commits reachable from `new` and not from `old` (or, for a created ref,
    from any ref that existed before)."""
    excl = [old] if old else others
    out = _git(repo, "log", f"--format=%H{_FS}%an <%ae>{_FS}%s{_FS}"
               f"%(trailers:key={ROUTE_KEY},valueonly,separator=%x2C){_RS}", new, "--not", *excl, "--")
    rows = []
    for rec in (out or "").split(_RS):
        rec = rec.strip("\n")
        if rec:
            sha, who, subject, route = (rec.split(_FS) + [""] * 4)[:4]
            rows.append({"sha": sha, "author": who, "subject": subject,
                         "routed": ROUTE_VALUE in {v.strip() for v in route.split(",")}})
    return rows


def _key_diff(before: List[str], after: List[str]) -> dict:
    b, a = set(before), set(after)
    return {"added": sorted(a - b), "removed": sorted(b - a)}


def compare(before: dict, after: dict) -> dict:
    """The verdict on one window."""
    f: List[dict] = []
    if not before.get("git") or not after.get("git"):
        return {"verdict": CLEAN if before.get("git") == after.get("git") else SUSPECT,
                "findings": [] if before.get("git") == after.get("git") else
                [{"kind": "REPO_CHANGED", "level": SUSPECT, "why": "the git dir appeared or vanished"}]}
    repo = after["repo"]
    if before["config_sha"] != after["config_sha"]:
        f.append({"kind": "CONFIG_CHANGED", "level": SUSPECT, **_key_diff(before["config"], after["config"])})
    wt = [k for k in after["config"] if k.lower().startswith("core.worktree=")]
    if wt:
        f.append({"kind": "WORKTREE_SET", "level": SUSPECT, "value": wt})
    if before["head_ref"] != after["head_ref"]:
        f.append({"kind": "HEAD_SWITCHED", "level": SUSPECT, "from": before["head_ref"], "to": after["head_ref"]})
    b, a = before["refs"], after["refs"]
    for ref in sorted(set(b) | set(a)):
        old, new = b.get(ref), a.get(ref)
        if old == new:
            continue
        if new is None:
            f.append({"kind": "REF_DELETED", "level": SUSPECT, "ref": ref, "was": old})
            continue
        if old and _git(repo, "merge-base", "--is-ancestor", old, new) is None:
            f.append({"kind": "REF_REWOUND", "level": SUSPECT, "ref": ref, "from": old, "to": new})
            continue
        if ref.startswith(FORWARD_ONLY):
            f.append({"kind": "REF_FORWARD", "level": EXPECTED, "ref": ref, "to": new})
            continue
        for c in _new_commits(repo, old, new, list(b.values())):
            evidence = ref.startswith(EVIDENCE_PREFIX) and c["subject"].startswith(EVIDENCE_SUBJECT)
            ok = c["routed"] or evidence
            f.append({"kind": "COMMIT_ROUTED" if c["routed"] else
                      ("COMMIT_EVIDENCE" if evidence else "COMMIT_UNROUTED"),
                      "level": EXPECTED if ok else SUSPECT, "ref": ref, **c})
    if "stores" in before and "stores" in after:
        moved = sorted(p for p in set(before["stores"]) | set(after["stores"])
                       if before["stores"].get(p) != after["stores"].get(p))
        if moved:
            f.append({"kind": "STORES_CHANGED", "level": NOTE, "count": len(moved), "first": moved[:25]})
    return {"verdict": SUSPECT if any(x["level"] == SUSPECT for x in f) else CLEAN, "findings": f}


def record_path(live=None) -> Path:
    return Path(live if live is not None else git_env.live_repo()) / RECORD_REL


def record(row: dict, path) -> None:
    from adaptive_apex.governance import locked_append
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    locked_append.append_line(path, json.dumps(row, sort_keys=True))


def start(label: str, repo=None, *, stores: bool = False, out=None,
          clock: Callable[[], float] = time.time, write: bool = True) -> dict:
    """The BEFORE half. Never raises: a watcher never breaks the run it watches."""
    state: dict = {"label": label, "stores": stores, "out": out, "clock": clock, "write": write}
    try:
        state["repo"] = Path(repo) if repo is not None else git_env.live_repo()
        state["before"] = fingerprint(state["repo"], stores=stores)
        state["t0"] = clock()
    except Exception as exc:
        state["error"] = f"{type(exc).__name__}: {exc}"
    return state


def finish(state: dict) -> Optional[dict]:
    """The AFTER half: compare, record, print a SUSPECT verdict. Never raises."""
    if "before" not in state:
        return None
    try:
        repo, label = state["repo"], state["label"]
        res = compare(state["before"], fingerprint(repo, stores=state["stores"]))
        row = {"label": label, "repo": str(repo), "t0": state["t0"], "t1": state["clock"](), **res}
        state["result"] = row
        if state["write"]:
            record(row, state["out"] if state["out"] is not None else record_path(repo))
        if res["verdict"] == SUSPECT:
            print(f"REPO WATCH ({label}): SUSPECT — "
                  + "; ".join(f"{x['kind']} {x.get('ref', '')}".strip()
                              for x in res["findings"] if x["level"] == SUSPECT),
                  file=sys.stderr)
        return row
    except Exception as exc:
        state["error"] = f"{type(exc).__name__}: {exc}"
        return None


@contextlib.contextmanager
def watched(label: str, repo=None, *, stores: bool = False, out=None,
            clock: Callable[[], float] = time.time, write: bool = True):
    """Fingerprint around a block; record the verdict (REPORT mode: never raises)."""
    state = start(label, repo, stores=stores, out=out, clock=clock, write=write)
    try:
        yield state
    finally:
        finish(state)
