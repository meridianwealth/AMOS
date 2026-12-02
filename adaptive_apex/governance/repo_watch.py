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
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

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
    fp["hooks"] = hook_files(repo)
    if stores:
        fp["stores"] = _stores(repo)
    return fp


#: R-LAW-3 (RULED by Hussain, ledger addendum 942): *"`repo_watch.fingerprint`
#: gains the managed file's hash (and absence) as a key, SUSPECT on change"*,
#: and until the managed file exists the hooks run from the project file,
#: which *"the nightly fingerprints ... meanwhile"* (addenda 940, 941). Both
#: are read; None is an absent file (F121 / CL-447).
MANAGED_SETTINGS = r"C:\Program Files\ClaudeCode\managed-settings.json"
PROJECT_SETTINGS = os.path.join(".claude", "settings.json")


def hook_files(repo, managed: str = MANAGED_SETTINGS) -> Dict[str, Optional[str]]:
    out: Dict[str, Optional[str]] = {}
    for key, path in (("project", Path(repo) / PROJECT_SETTINGS), ("managed", Path(managed))):
        try:
            out[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            out[key] = None
    return out


def hook_drift(tree, paths=(PROJECT_SETTINGS.replace(os.sep, "/"), "tools/hooks")) -> Optional[List[Tuple[str, str]]]:
    """F171 / CL-691, R-CL691-1 option H1 (PROVISIONAL; research/R-CL691-1-session-routing-four-steps.md):
    the hook settings and hook files of `tree` whose CONTENT differs from the tree's HEAD, as
    (status, path), plus the untracked ones as ("??", path). [] when the tree runs exactly the
    committed hooks; None when git could not be read.

    THE GAP. `hook_files` hashes the same files, and `compare` names a change BETWEEN two
    fingerprints of one run (R-LAW-3's "meanwhile"). A change made before a window opens, and
    never committed, reads as no change: measured 2026-12-02, the live tree ran an uncommitted
    `.claude/settings.json` (a hook made async) that no commit or record named. Every session in a
    tree runs that tree's hooks (`${CLAUDE_PROJECT_DIR}`), so this is the hook state a session RAN.

    Content after git's own normalisation (`git diff --name-status HEAD`), never `git status` or
    raw bytes: under core.autocrlf a line-ending-only rewrite reads ` M` to status and to a byte
    comparison while git's content comparison reads it clean (gate C4; pre-registration amended at
    0ecefd33). Reports; refuses nothing; the managed file stays R-LAW-3's, Hussain's act."""
    found: List[Tuple[str, str]] = []
    try:
        diff = _git(tree, "diff", "--name-status", "HEAD", "--", *paths)
        others = _git(tree, "ls-files", "--others", "--exclude-standard", "--", *paths)
    except OSError:                         # no such tree: unreadable, never "no drift"
        return None
    if diff is None or others is None:
        return None
    for ln in diff.splitlines():
        if ln.strip():
            st, _, p = ln.partition("\t")
            found.append((st.strip(), p.strip()))
    found += [("??", p.strip()) for p in others.splitlines() if p.strip()]
    return found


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


# ------------------------------------------------------- protected refs
# ONE table for every ref whose writer is a single estate tool (CL-431, agreed
# with prod-2f for F119): how a CREATED tip is recognised, whether the ref may
# move (never, or fast-forward only), and that it is never deleted (a delete is
# REF_DELETED above). A protected ref is never read through the commit-route
# rule below, which is why a forced tag move once read CLEAN.
def _peels_to_commit_on_another_ref(repo, ref: str, new: str) -> Tuple[bool, str]:
    """F119 live-ready: promotion never makes a commit, so the tip already
    sits on another ref that is not itself protected."""
    out = _git(repo, "for-each-ref", "--contains", new, "--format=%(refname)") or ""
    others = [r for r in out.split() if r != ref and protected_rule(r) is None]
    return (True, f"tip on {others[0]}") if others else (False, "tip is on no other ref")


def _promotion_tag(repo, ref: str, new: str) -> Tuple[bool, str]:
    """F119 live/r<YYYYMMDD>-<sha7>: annotated, peels to a commit whose sha
    starts with the name's sha7, first message line 'promotion of <sha>'."""
    m = re.fullmatch(r"refs/tags/live/r\d{8}-([0-9a-f]{7})", ref)
    if not m:
        return False, "the tag name is not live/r<YYYYMMDD>-<sha7>"
    if (_git(repo, "cat-file", "-t", new) or "").strip() != "tag":
        return False, "the tag is not annotated"
    sha = (_git(repo, "rev-parse", f"{new}^{{commit}}") or "").strip()
    if not sha.startswith(m.group(1)):
        return False, f"the tag peels to {sha[:12]}, not {m.group(1)}"
    first = ((_git(repo, "tag", "-l", "--format=%(contents:subject)", ref[len("refs/tags/"):]) or "")
             .strip())
    if first != f"promotion of {sha}":
        return False, f"the tag message reads {first[:60]!r}"
    return True, f"promotion of {sha[:12]}"


def _pinned_proof(repo, ref: str, new: str) -> Tuple[bool, str]:
    """CL-431 refs/proofs/<sha>: named for its own tip, which declares itself
    a proof in its own message (`proof_commits.declares_proof`)."""
    from adaptive_apex.governance import proof_commits as PC
    if ref != PC.pin_ref(new):
        return False, "the pin is not named for its tip"
    if PC.declares_proof(_git(repo, "log", "-1", "--format=%B", new) or ""):
        return True, "a self-declared proof"
    return False, "the tip does not declare a proof"


#: (match, kind EXPECTED reads, moves allowed, recogniser) - match is an exact
#: ref name or a prefix ending in "/"; moves: "none" or "ff"
PROTECTED_REFS = (
    ("refs/proofs/", "PROOF_PINNED", "none", _pinned_proof),
    ("refs/heads/live-ready", "PROMOTED", "ff", _peels_to_commit_on_another_ref),
    ("refs/tags/live/", "PROMOTION_TAGGED", "none", _promotion_tag),
)


def protected_rule(ref: str):
    for rule in PROTECTED_REFS:
        if (ref.startswith(rule[0]) if rule[0].endswith("/") else ref == rule[0]):
            return rule
    return None


def _protected_finding(repo, rule, ref: str, old: Optional[str], new: str) -> dict:
    _match, kind, moves, recognise = rule
    if old and moves == "none":
        return {"kind": "PROTECTED_REF_MOVED", "level": SUSPECT, "ref": ref, "from": old, "to": new,
                "why": "this ref is created once and never moved"}
    ok, why = recognise(repo, ref, new)
    return {"kind": kind if ok else "PROTECTED_REF_UNRECOGNISED", "level": EXPECTED if ok else SUSPECT,
            "ref": ref, "to": new, "why": why}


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
    if "hooks" in before and "hooks" in after:
        for k in sorted(set(before["hooks"]) | set(after["hooks"])):
            if before["hooks"].get(k) != after["hooks"].get(k):
                f.append({"kind": "HOOKS_CHANGED", "level": SUSPECT, "file": k,
                          "from": before["hooks"].get(k), "to": after["hooks"].get(k),
                          "why": "the governance hooks' settings file changed (R-LAW-3, addendum 942)"})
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
        rule = protected_rule(ref)
        if rule is not None:
            f.append(_protected_finding(repo, rule, ref, old, new))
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
