"""When may a standing loop be replaced by the code on disk? CL-244, F22
third fold (2026-10-16).

THE GAP, NAMED BEFORE THE BUILD (R3). `scripts/daemon_manager.py` restarts a
running loop whenever the bytes of any file it runs change on disk —
`_source_fingerprint`'s own words, *"Catches BOTH committed changes and
uncommitted on-disk edits"* — and the scheduled `ensure` does it every five
minutes, with no look at what the new code is. So a session's half-finished
edit becomes the estate's running code. Measured 2026-10-16 on the creation
loop's own start record (`data/loop_state/bg_events.jsonl`, `run_start` rows,
loop-file digest against every committed version): 9 of 42 starts ran a loop
file that matches NO commit, 2 of that day's 3; the two crashes the fault row
cites (`NameError` on `sym` and on `worker_sender_changed`) are both names a
function read as globals its module never bound, in uncommitted
intermediates.

WHAT THIS DOES.
1. `uncommitted` names every watched file whose working-tree state differs
   from HEAD (modified, staged, deleted or untracked) — one whole-tree
   `git status`, 0.08 s here.
2. A RUNNING loop whose code changed is replaced only when its whole watched
   set is COMMITTED: release from a revision in version control (Humble &
   Farley 2010; Google SRE ch. 8, which names the hazard "inadvertently
   picking up unrelated changes"). While anything is uncommitted the restart
   is DEFERRED and the old process — the code it already loaded — keeps
   running.
3. Before replacing a running loop, `preflight` compiles every changed
   watched file and reads each for a function-level name that resolves to a
   module global the module never binds (the shape of both recorded
   crashes). Only a finding the LAUNCH commit's copy of that file does not
   have refuses the replacement: on HEAD the reader finds exactly one such
   name in 801 closure files, a deliberately guarded `in globals()` lookup,
   and refusing on a finding the running code already has buys nothing.
   Make before break: the running process is never stopped for code that
   fails this.
4. A loop that is NOT running is always started (its absence is already a
   P0 alert); if its watched set is dirty, the start is recorded with the
   uncommitted files' patch against HEAD under `data/daemon/launch_code/`,
   so the record keeps a copy of the code that ran.
Every decision that changes is one row in `data/daemon/deploy_decisions.jsonl`.

WHAT IT DOES NOT DO. It cannot make an uncommitted START safe: a loop that
dies while a session's edit is on disk restarts onto that edit, recorded and
patched, because refusing would trade a crash for an outage. It does not
read configuration a loop loads (as `HC.daemon_code` says of itself). A
committed bug that is not a syntax error or an unbound global is not caught:
Gray 1985's Bohrbug, which no restart policy cures. FAIL-OPEN: where git
cannot answer, the manager behaves as it did before this module and the row
says NOT JUDGED.

Determinism: decisions read no clock; the row's `at` is recorded only.
"""

from __future__ import annotations

import builtins
import datetime as _dt
import json
import os
import subprocess
import symtable
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

DECISIONS = os.path.join("data", "daemon", "deploy_decisions.jsonl")
LAUNCH_CODE = os.path.join("data", "daemon", "launch_code")

RESTART, DEFER, REFUSE, NOT_JUDGED = "RESTART", "DEFER_UNCOMMITTED", "REFUSE_PREFLIGHT", "NOT_JUDGED"
START, START_UNCOMMITTED = "START", "START_UNCOMMITTED"
#: F120 / CL-1263 (R-CL1263-1, PROVISIONAL, session A6, 2026-12-11): the manager could not
#: launch a loop (`daemon_manager.start`: no release interpreter). A standing verdict,
#: repeated every ensure while it holds, so it is deduplicated like a deferral.
LAUNCH_REFUSED = "LAUNCH_REFUSED"
#: The decisions that are ACTS: each one is a process started or replaced, so each one is
#: a row, even onto the code the loop last ran. Every other action is a standing verdict.
ACTS = (START, START_UNCOMMITTED, RESTART, "RESTART_RELEASE")

_BUILTINS = frozenset(dir(builtins))


def _git(root: str, *args: str, binary: bool = False):
    out = subprocess.run(["git", "-C", root, *args], capture_output=True,
                         timeout=30, text=not binary)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or b"")[:200] if binary else out.stderr[:200])
    return out.stdout


def _head_blobs(root: str) -> Dict[str, str]:
    """HEAD's tree as {path: blob id}; {} on an unborn HEAD in a real work tree.
    Raises where git cannot answer at all."""
    try:
        raw = _git(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    except RuntimeError:
        if _git(root, "rev-parse", "--is-inside-work-tree").strip() != "true":
            raise
        return {}
    out: Dict[str, str] = {}
    for entry in raw.split("\0"):
        meta, _, path = entry.partition("\t")
        bits = meta.split()
        if len(bits) == 3 and bits[1] == "blob":
            out[path] = bits[2]
    return out


def uncommitted(root: str, rels: Iterable[str]) -> Optional[List[str]]:
    """The watched files whose CONTENT on disk is not HEAD's (edited, deleted,
    or present and not in HEAD), or None when git cannot say (not a
    repository, git missing): the caller fails open.

    F119 / CL-1567: compared blob against blob — HEAD's tree (`git ls-tree`)
    against the disk's bytes hashed through the path's filters (`git
    hash-object --stdin-paths`, the clean filter `git add` would apply) — and
    never through the index. Before, this read `git status`, which reports
    the index against HEAD and the disk against the index: with the live
    tree's index left stale behind a `.git/index.lock` (2026-12-11 to
    2026-12-23 at least), 339 of 354 files status read as modified equalled
    HEAD byte for byte, and every runner whose watched code changed was
    DEFERRED onto committed code. A mode-only change is not read (the code a
    loop loads is its bytes)."""
    want = sorted({r.replace("\\", "/") for r in rels})
    try:
        head = _head_blobs(root)
        on_disk = [r for r in want if os.path.isfile(os.path.join(root, r))]
        disk: Dict[str, str] = {}
        if on_disk:
            out = subprocess.run(["git", "-C", root, "hash-object", "--stdin-paths"],
                                 input="\n".join(on_disk) + "\n", capture_output=True,
                                 text=True, timeout=60)
            ids = out.stdout.split()
            if out.returncode != 0 or len(ids) != len(on_disk):
                return None
            disk = dict(zip(on_disk, ids))
    except Exception:
        return None
    return [r for r in want
            if (r in disk and head.get(r) != disk[r]) or (r not in disk and r in head)]


def index_lock(root: str) -> Optional[Dict[str, object]]:
    """The tree's `index.lock`, if one stands: its path, its mtime (UTC) and its
    size, else None. F119 / CL-1567: a lock left behind refuses every
    re-sync of the index, so `git status` there reads committed files as
    changed; the gate no longer reads status, and names the lock on each
    decision so an owner sees why and since when. Reads no clock (S8): the
    mtime is the lock's own. Removing it is the operator's act."""
    try:
        rel = _git(root, "rev-parse", "--git-path", "index.lock").strip()
    except Exception:
        return None
    path = rel if os.path.isabs(rel) else os.path.join(root, rel)
    try:
        st = os.stat(path)
    except OSError:
        return None
    since = _dt.datetime.fromtimestamp(int(st.st_mtime), _dt.timezone.utc)
    return {"path": os.path.normpath(path).replace("\\", "/"),
            "since": since.isoformat(), "bytes": st.st_size}


def _lock_note(lock: Optional[Dict[str, object]]) -> str:
    if not lock:
        return ""
    return (f"; {lock['path']} has stood since {lock['since']} ({lock['bytes']} bytes): "
            "the index cannot be re-synced, so `git status` here misreads committed "
            "files; this gate compares content and is not misled (removing a stale "
            "lock is the operator's act)")


def static_findings(source: str, filename: str) -> List[str]:
    """Syntax errors, and names a function reads as module globals that the
    module never binds (an `import *` module is not judged for the latter)."""
    try:
        compile(source, filename, "exec")
        top = symtable.symtable(source, filename, "exec")
    except SyntaxError as exc:
        return [f"SyntaxError at line {exc.lineno}: {exc.msg}"]
    if "import *" in source:
        return []
    bound = {s.get_name() for s in top.get_symbols()
             if s.is_assigned() or s.is_imported() or s.is_namespace()}
    found = set()

    def walk(t):
        for s in t.get_symbols():
            n = s.get_name()
            if n.startswith("__") and n.endswith("__"):
                continue
            unbound_global = s.is_global() or (
                t is top and s.is_referenced() and not s.is_assigned()
                and not s.is_imported())
            if unbound_global and n not in bound and n not in _BUILTINS:
                found.add(f"name {n!r} read in {t.get_name()} is bound nowhere in the module")
        for c in t.get_children():
            walk(c)
    walk(top)
    return sorted(found)


def preflight(root: str, rels: Iterable[str], launch_commit: Optional[str]) -> dict:
    """Findings in the watched Python files that the launch commit's copy of
    the same file did not have. `ok` is False only on such a NEW finding."""
    new: List[Dict[str, str]] = []
    checked = 0
    for rel in rels:
        if not rel.endswith(".py"):
            continue
        p = os.path.join(root, rel)
        try:
            with open(p, encoding="utf-8") as fh:
                src = fh.read()
        except OSError:
            continue
        checked += 1
        found = static_findings(src, rel)
        if not found:
            continue
        before: List[str] = []
        if launch_commit:
            try:
                before = static_findings(_git(root, "show", f"{launch_commit}:{rel}"), rel)
            except Exception:
                before = []          # a file new since launch: every finding is new
        for f in found:
            if f not in before:
                new.append({"file": rel, "finding": f})
    return {"ok": not new, "checked": checked, "new_findings": new}


@dataclass
class Decision:
    action: str
    loop: str
    uncommitted: List[str] = field(default_factory=list)
    new_findings: List[Dict[str, str]] = field(default_factory=list)
    note: str = ""
    #: F119 / CL-1567: the tree's standing `index.lock` (`index_lock`), or None.
    index_lock: Optional[Dict[str, object]] = None


def _restart_decision(root: str, loop: str, rels: List[str],
                      launch_commit: Optional[str]) -> Decision:
    """For a RUNNING loop whose watched code changed: RESTART, DEFER while
    anything is uncommitted, or REFUSE on a new preflight finding."""
    dirty = uncommitted(root, rels)
    if dirty is None:
        return Decision(NOT_JUDGED, loop, note="git could not report the tree; "
                        "restarting as before (fail-open)")
    if dirty:
        return Decision(DEFER, loop, uncommitted=dirty,
                        note=f"{len(dirty)} watched file(s) uncommitted; the running "
                             "process keeps the code it loaded")
    pf = preflight(root, rels, launch_commit)
    if not pf["ok"]:
        return Decision(REFUSE, loop, new_findings=pf["new_findings"],
                        note=f"{len(pf['new_findings'])} new finding(s) in "
                             f"{pf['checked']} file(s) checked; the running process is kept")
    return Decision(RESTART, loop, note=f"committed; preflight clean over {pf['checked']} file(s)")


def _start_decision(root: str, loop: str, rels: List[str]) -> Decision:
    """For a loop that is NOT running: always START, saying whether the code
    it is about to load is committed."""
    dirty = uncommitted(root, rels)
    if dirty is None:
        return Decision(START, loop, note="NOT JUDGED: git could not report the tree")
    if dirty:
        return Decision(START_UNCOMMITTED, loop, uncommitted=dirty,
                        note=f"starting onto {len(dirty)} uncommitted watched file(s); "
                             "their patch against HEAD is kept")
    return Decision(START, loop, note="committed")


def _with_lock(root: str, d: Decision) -> Decision:
    """F119 / CL-1567: the standing index lock goes on the decision and its note.
    The action is never changed by it."""
    d.index_lock = index_lock(root)
    d.note += _lock_note(d.index_lock)
    return d


def restart_decision(root: str, loop: str, rels: List[str],
                     launch_commit: Optional[str]) -> Decision:
    """For a RUNNING loop whose watched code changed: RESTART, DEFER while
    anything is uncommitted (by content, `uncommitted`), or REFUSE on a new
    preflight finding; a standing index lock is named on the decision."""
    return _with_lock(root, _restart_decision(root, loop, rels, launch_commit))


def start_decision(root: str, loop: str, rels: List[str]) -> Decision:
    """For a loop that is NOT running: always START, saying whether the code
    it is about to load is committed; a standing index lock is named."""
    return _with_lock(root, _start_decision(root, loop, rels))


def save_launch_patch(root: str, loop: str, fingerprint: str,
                      files: List[str]) -> Optional[str]:
    """The uncommitted watched files' diff against HEAD (untracked files in
    full), kept so a crash on uncommitted code can be read afterwards."""
    if not files:
        return None
    rel = os.path.join(LAUNCH_CODE, f"{loop}-{fingerprint}.patch")
    out = os.path.join(root, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        tracked = set(_git(root, "ls-files", "-z", "--", *files).split("\0")) - {""}
        body = _git(root, "diff", "--binary", "HEAD", "--", *sorted(tracked), binary=True) \
            if tracked else b""
        for f in sorted(set(files) - tracked):
            try:
                with open(os.path.join(root, f), "rb") as fh:
                    body += f"\n### UNTRACKED {f}\n".encode() + fh.read()
            except OSError:
                body += f"\n### UNTRACKED {f} (unreadable)\n".encode()
    except Exception as exc:
        body = f"### patch not taken: {type(exc).__name__}: {exc}\n".encode()
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_bytes(out, body)
    return rel.replace("\\", "/")


def _last_row(path: str, loop: str) -> Optional[dict]:
    if not os.path.exists(path):
        return None
    last = None
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("loop") == loop:
                last = r
    return last


def record(root: str, d: Decision, *, head: str, fp_running: Optional[str],
           fp_disk: str, extra: Optional[dict] = None) -> bool:
    """Append the decision when it differs from this loop's last one (action
    or the on-disk fingerprint), so a deferral is one row, not 288 a day.

    F120 / CL-1263 (R-CL1263-1, PROVISIONAL): that dedup is for STANDING
    verdicts only. An act (`ACTS`) is always a row: before this, every boot
    or crash restart onto the code a loop last started on was dropped (three
    boots, 45 loop starts, 0 rows, measured 2026-12-11)."""
    path = os.path.join(root, DECISIONS)
    if d.action not in ACTS:
        last = _last_row(path, d.loop)
        if last and last.get("action") == d.action and last.get("fp_disk") == fp_disk:
            return False
    row = {"loop": d.loop, "action": d.action, "head": head,
           "fp_running": fp_running, "fp_disk": fp_disk,
           "uncommitted": d.uncommitted, "new_findings": d.new_findings,
           "note": d.note,
           "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    if d.index_lock:                                  # F119 / CL-1567
        row["index_lock"] = d.index_lock
    if extra:
        row.update(extra)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return True
