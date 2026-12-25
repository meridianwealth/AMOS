"""The per-loop PATH INVENTORY — addendum 717's own condition for the release
model: can each standing loop run from a copy, and what does it reach outside
that copy? Built for CL-244's full fix (addendum 783).

THE GAP, NAMED BEFORE THE BUILD (R3). `adaptive_apex/research/loop_sandbox.py`
`live_paths_left` reads the module-level path constants of ONE module. A loop
reaches paths through its whole import closure, through functions that build
paths at call time, through `subprocess` (git) and through `open` on a path
another module computed; none of that is a module constant. The 2026-10-15
inventory read the constants and reasoned about the rest; this one RUNS the
loop and records what it opens.

WHAT THIS DOES. `run_loop_inventory` runs a loop's script in a child
interpreter under a PEP 578 audit hook that appends one line per file-system
and subprocess event — `open` with its mode, `os.listdir` / `os.scandir`,
`os.mkdir`, `os.rename`, `os.remove`, `os.rmdir`, `shutil` copies,
`subprocess.Popen` — for a bounded time, then classifies every path against
the release root, its junctions and the live root:

    INSIDE_RELEASE     read under the release's own files (its code, config,
                       frozen artifacts) — expected
    INSIDE_WRITE       a WRITE under the release's own files — a finding: a
                       release is frozen, and the write would be lost at the
                       next release or, worse, land in the frozen copy
    JUNCTION           under a junctioned folder (`data/`, the caches) — the
                       live stores, by design
    LIVE_DIRECT        the live tree's path, reached directly (an absolute
                       literal, a resolved path, the live-root setting) — named,
                       so a reader can see what the setting carries
    OUTSIDE            anything else: temp, the Python installation, the user
                       profile, the vault, the charter — listed, never judged
    GIT                a `git` subprocess with its working directory — in a
                       release there is no `.git`; the reader must go through
                       `live_root`
    PYTHON             the interpreter's own files (stdlib, site-packages)
    PYCACHE            a `__pycache__` write — the interpreter's, not the
                       loop's; the manager launches release loops with
                       PYTHONDONTWRITEBYTECODE=1 so the release stays frozen

The hook is PEP 578: *"hooks added from Python are only for the current
interpreter"* — a loop's own child processes are NOT seen inside; their
invocation is recorded as a SUBPROCESS event (command line and working
directory), which is how a `git` call is found. A child's own file access is
a stated limit of this inventory, not a measurement of zero.

THE HONEST LIMIT, CARRIED. Coverage is what ran inside the time budget: a path
a loop touches only on its weekly branch is not in a two-minute run. The
report says how long the loop ran and how it ended (exit code, or terminated
at the budget). A static leg lists each closure module's path CONSTANTS beside
the dynamic reads, so a constant never exercised is still seen.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

INSIDE_RELEASE, INSIDE_WRITE, JUNCTION, LIVE_DIRECT, OUTSIDE, GIT, PYTHON, PYCACHE = (
    "INSIDE_RELEASE", "INSIDE_WRITE", "JUNCTION", "LIVE_DIRECT", "OUTSIDE", "GIT", "PYTHON", "PYCACHE")
CLASSES = (INSIDE_RELEASE, INSIDE_WRITE, JUNCTION, LIVE_DIRECT, OUTSIDE, GIT, PYTHON, PYCACHE)
#: The interpreter's own trees: its standard library and site-packages. Reads
#: there are the runtime's, not the loop's, and are classed PYTHON so OUTSIDE
#: keeps meaning "a path of the estate's the release does not carry".
PYTHON_ROOTS = tuple(sorted({os.path.abspath(p) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix)}))
ENV_OUT = "AMOS_PATH_INVENTORY_OUT"

#: The wrapper the child interpreter runs. It installs the hook, re-arms it in
#: grandchildren through the environment, and runs the script as __main__ with
#: the script's own path as __file__ (so `Path(__file__).resolve().parents[1]`
#: derives the release root exactly as under the manager).
_WRAPPER = r'''
import os, sys, runpy, io
_out_path = os.environ["AMOS_PATH_INVENTORY_OUT"]
_fh = open(_out_path, "a", encoding="utf-8", buffering=1)
_W = {"w", "a", "x", "+"}
def _mode_is_write(mode):
    return any(c in str(mode) for c in _W)
def _rec(kind, path, extra=""):
    try:
        if path is None:
            return
        p = os.fspath(path) if not isinstance(path, int) else None
        if p is None:
            return
        if isinstance(p, bytes):
            p = p.decode(errors="replace")
        if os.path.normcase(os.path.abspath(p)) == os.path.normcase(os.path.abspath(_out_path)):
            return
        _fh.write(kind + "\t" + os.path.abspath(p) + "\t" + str(extra) + "\n")
    except Exception:
        pass
def _hook(event, args):
    try:
        if event == "open":
            path, mode, flags = args[0], args[1], args[2]
            if mode is None:
                import os as _o
                w = bool(flags & (_o.O_WRONLY | _o.O_RDWR | _o.O_APPEND | _o.O_CREAT | _o.O_TRUNC))
            else:
                w = _mode_is_write(mode)
            _rec("WRITE" if w else "READ", path, mode if mode is not None else flags)
        elif event in ("os.listdir", "os.scandir"):
            _rec("LIST", args[0] if args and args[0] is not None else ".")
        elif event in ("os.mkdir",):
            _rec("MKDIR", args[0])
        elif event in ("os.rename",):
            _rec("RENAME", args[0], args[1]); _rec("WRITE", args[1], "rename-target")
        elif event in ("os.remove", "os.unlink", "os.rmdir"):
            _rec("REMOVE", args[0])
        elif event in ("shutil.copyfile", "shutil.copymode", "shutil.copystat", "shutil.copytree", "shutil.move"):
            _rec("READ", args[0], event); _rec("WRITE", args[1], event)
        elif event == "subprocess.Popen":
            exe, argv, cwd, env = args
            # on Windows the event carries the command LINE as one string
            cmd = (argv if isinstance(argv, str) else " ".join(str(a) for a in (argv or [])))[:300]
            _rec("SUBPROCESS", cwd or os.getcwd(), cmd)
    except Exception:
        pass
sys.addaudithook(_hook)
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
'''


def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p))


def _under(path: str, root: str) -> bool:
    p, r = _norm(path), _norm(root).rstrip("\\/")
    return p == r or p.startswith(r + os.sep)


def classify(path: str, kind: str, *, release_root: str, live_root: str,
             junctions: Sequence[str]) -> str:
    """One class per event. Containment is tested on the UNRESOLVED path:
    a junctioned path keeps the release prefix (`os.path.abspath` does not
    resolve junctions; `Path.resolve()` would, and escapes the release — see
    research note §3)."""
    if kind == "SUBPROCESS":
        return GIT if path.endswith(("\tgit", )) else OUTSIDE
    if kind in ("WRITE", "MKDIR", "RENAME", "REMOVE") and "__pycache__" in os.path.normpath(path).split(os.sep):
        return PYCACHE                       # a bytecode WRITE; a read of the stdlib's is PYTHON below
    for j in junctions:
        if _under(path, os.path.join(release_root, j)):
            return JUNCTION
    if _under(path, release_root):
        return INSIDE_WRITE if kind in ("WRITE", "MKDIR", "RENAME", "REMOVE") else INSIDE_RELEASE
    if _under(path, live_root):
        return LIVE_DIRECT
    if any(_under(path, r) for r in PYTHON_ROOTS):
        return PYTHON
    return OUTSIDE


@dataclass
class Event:
    kind: str
    path: str
    extra: str
    klass: str


@dataclass
class InventoryResult:
    loop: str
    script: str
    argv: List[str]
    release_root: str
    live_root: str
    seconds: float
    ended: str                       # "exit <code>" | "terminated at budget"
    events: List[Event] = field(default_factory=list)
    tail: str = ""

    def by_class(self) -> Dict[str, List[Event]]:
        out: Dict[str, List[Event]] = {k: [] for k in CLASSES}
        for e in self.events:
            out[e.klass].append(e)
        return out

    def distinct(self, klass: str) -> List[str]:
        seen, out = set(), []
        for e in self.events:
            if e.klass == klass and e.path not in seen:
                seen.add(e.path)
                out.append(e.path)
        return out

    def findings(self) -> Dict[str, List[str]]:
        """What the release model must answer for this loop: writes into the
        frozen copy; git subprocesses; the live tree's files read directly."""
        return {
            INSIDE_WRITE: self.distinct(INSIDE_WRITE),
            GIT: sorted({e.extra for e in self.events if e.klass == GIT}),
            LIVE_DIRECT: self.distinct(LIVE_DIRECT),
            OUTSIDE: self.distinct(OUTSIDE),
        }

    def to_json(self) -> dict:
        return {"loop": self.loop, "script": self.script, "argv": self.argv,
                "release_root": self.release_root, "live_root": self.live_root,
                "seconds": round(self.seconds, 1), "ended": self.ended,
                "counts": {k: len(v) for k, v in self.by_class().items()},
                "distinct": {k: self.distinct(k) for k in CLASSES},
                "findings": self.findings(), "tail": self.tail[-2000:]}


def parse_events(out_path: str, *, release_root: str, live_root: str,
                 junctions: Sequence[str]) -> List[Event]:
    events: List[Event] = []
    if not os.path.exists(out_path):
        return events
    with open(out_path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t", 2)
            if len(parts) < 2:
                continue
            kind, path = parts[0], parts[1]
            extra = parts[2] if len(parts) > 2 else ""
            if kind == "SUBPROCESS":
                first = extra.split(" ", 1)[0].lower()
                klass = GIT if os.path.basename(first) in ("git", "git.exe") else OUTSIDE
                events.append(Event(kind, path, extra, klass))
                continue
            events.append(Event(kind, path, extra,
                                classify(path, kind, release_root=release_root,
                                         live_root=live_root, junctions=junctions)))
    return events


def run_loop_inventory(loop: str, script_rel: str, argv: Sequence[str], *,
                       release_root: str, live_root: str,
                       junctions: Sequence[str], out_dir: str,
                       budget_seconds: float, python: Optional[str] = None,
                       env: Optional[Dict[str, str]] = None) -> InventoryResult:
    """Run one loop from `release_root` under the hook for at most
    `budget_seconds`, then classify what it touched."""
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    rec = os.path.join(out_dir, f"{loop}.events.tsv")
    log = os.path.join(out_dir, f"{loop}.log")
    if os.path.exists(rec):
        os.remove(rec)
    child_env = dict(os.environ)
    child_env.update(env or {})
    child_env[ENV_OUT] = rec
    child_env.setdefault("PYTHONIOENCODING", "utf-8")
    script = os.path.join(release_root, script_rel)
    cmd = [python or sys.executable, "-c", _WRAPPER, script, *argv]
    t0 = time.monotonic()
    with open(log, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, cwd=release_root, stdout=lf, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, env=child_env)
        try:
            code = proc.wait(timeout=budget_seconds)
            ended = f"exit {code}"
        except subprocess.TimeoutExpired:
            _terminate_tree(proc.pid)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                pass
            ended = "terminated at budget"
    seconds = time.monotonic() - t0
    try:
        with open(log, encoding="utf-8", errors="replace") as fh:
            tail = fh.read()[-4000:]
    except OSError:
        tail = ""
    events = parse_events(rec, release_root=release_root, live_root=live_root, junctions=junctions)
    return InventoryResult(loop, script_rel, list(argv), release_root, live_root,
                           seconds, ended, events, tail)


def _terminate_tree(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:                                                # pragma: no cover
        try:
            os.kill(pid, 9)
        except OSError:
            pass


# ------------------------------------------------------------ the static leg
def module_path_constants(module_file: str, root: str) -> Dict[str, str]:
    """Module-level string / Path constants that look like paths, read from
    the SOURCE (never imported): a constant never exercised in the dynamic
    run is still listed. Best effort by regex; the dynamic leg is the proof."""
    import re
    out: Dict[str, str] = {}
    try:
        src = Path(module_file).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for m in re.finditer(r'^([A-Z][A-Z0-9_]*)\s*=\s*(.+)$', src, flags=re.M):
        name, expr = m.group(1), m.group(2)
        if any(tok in expr for tok in ('"data', "'data", '"artifacts', "'artifacts", '"config',
                                        "'config", '".env', "'.env", "MILESTONE_LEDGER",
                                        'Path(__file__)', 'os.path.dirname(')):
            out[name] = expr.strip()[:160]
    return out


def condition_holds(results: Iterable[InventoryResult]) -> Dict[str, object]:
    """Addendum 717's condition, as a reading: every loop ran from the copy
    (its process started and reached its first I/O), wrote nothing into the
    frozen copy, and every git subprocess and direct live-tree read is NAMED
    for the live-root setting to carry. Returns the verdict and the lists."""
    res = list(results)
    inside_writes = {r.loop: r.findings()[INSIDE_WRITE] for r in res if r.findings()[INSIDE_WRITE]}
    gits = {r.loop: r.findings()[GIT] for r in res if r.findings()[GIT]}
    lives = {r.loop: r.findings()[LIVE_DIRECT] for r in res if r.findings()[LIVE_DIRECT]}
    never_ran = [r.loop for r in res if not r.events]
    # F107 / CL-1238: a pass run on stores a standing loop already writes stops at
    # that loop's lock (runtime/loop_lock.py) and exits REFUSED_EXIT having written
    # nothing; its pass did not run, so the condition is not read from it. Run
    # `--hermetic` for an estate copy, where no standing loop holds the lock.
    from adaptive_apex.runtime.loop_lock import REFUSED_EXIT
    lock_refused = [r.loop for r in res if r.ended == f"exit {REFUSED_EXIT}"]
    return {"holds": not inside_writes and not never_ran and not lock_refused,
            "inside_writes": inside_writes, "git_subprocesses": gits,
            "live_direct": lives, "never_ran": never_ran, "lock_refused": lock_refused,
            "loops": [r.loop for r in res]}
