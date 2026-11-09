"""What a simulation gate reaches, at one commit: its selection closure and its reuse key (F140 / CL-591, CL-592).

THE GAP (CL-591). `release_gates.gate_index` built each gate's closure from `import_graph.gate_modules`, which
follows `adaptive_apex` imports and a top-level `scripts/x` import only. A gate that reaches estate code as
`import scripts.x`, `from scripts import x`, `from scripts.x import y`, `tools.x`, a sibling gate, or a package's
relative import was outside it: 65 of 363 gates on 2026-11-09, and F89's close passed at 1bfefe2c without running
mc_f12_station and mc_f102_averaged_trading, both RED there (artifacts/close_speed_replay_2026-11-09, 0674d065).

THE GAP (CL-592, part a). A GREEN was reused only on the SAME commit. A gate's verdict is a function of the bytes it
loads, not of the commit's name, so a later commit that changed none of them re-ran it for nothing.

WHAT THIS MODULE SAYS, both from ONE reader (`test_select.scan`, the suite selector's, never a second copy):
  * `imports`: each gate's IMPORT closure, transitive over every repo file (adaptive_apex, scripts incl. gates,
    tools, test helpers), with `scripts.x`, `tools.x`, bare, and relative imports as edges. This SELECTS.
  * `wide`: the same closure started from the gate's imports AND the repo `.py` files it names in a string (the
    importlib and subprocess routes). This KEYS reuse, and is wider than what selects, so a reuse is never keyed on
    less than the selection reads (Shi et al. 2019: static selection misses reflection; strings are its route here).
  * `closure_digest`: sha256 over the git BLOB ids of the gate, its wide closure, and `GLOBAL_INPUTS` at the
    commit. Equal digests mean the same bytes for everything the reader can see the gate load, the file-dependency
    rule of Gligoric et al. (ISSTA 2015), keyed by content as Bazel keys a test result on its inputs.
  * `reads_clock` / `reads_live`: a gate whose text reads the wall clock, or names a live store, gets the RUN DATE
    in its key (R-CL592-1, self-resolved): its verdict depends on something no blob holds. Replayed: 47.3 of 48.1
    gate-hours kept, no recorded RED hidden. Bazel's stricter line (`external`: never cached) is the declared
    live-state manifest's, which is never reused at all (`gate_verdicts`).

**LIMITS.** A file reached neither by import nor by a `.py` string (a research note, the vault, an artifact) is
outside the key; the record's age bound (`gate_verdicts.MAX_AGE_DAYS`) is what limits it. The clock and live-store
readers are recognised in the GATE's text only; a closure module that reads either is not seen. Flakiness is
unmeasured: a flaky GREEN reused is a flaky GREEN believed, as on the same commit before this.
Pure but for git and a scratch folder; no clock.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Iterable, Mapping, Optional, Set

from adaptive_apex.governance import git_env
from adaptive_apex.governance import import_graph as IG
from adaptive_apex.governance import test_select as TS

VERSION = "gate-closure-1"
#: R-CL591-1 (self-resolved, provisional): which closure SELECTS. "imports" reads every import form;
#: "legacy" reverts in one word to `import_graph.gate_modules` over adaptive_apex and non-gate scripts.
SELECTION = "imports"
GATE_GLOB = "mc_*.py"
#: Tracked files OUTSIDE every closure whose change re-keys every gate: configuration and data shipped beside the
#: code, and the environment pins. Measured 2026-11-09: 5 of 97 commits touched such a file in the replay window.
GLOBAL_PREFIXES = ("config/",)
GLOBAL_CODE_DIRS = ("adaptive_apex/", "scripts/", "tools/")
GLOBAL_FILES = frozenset({"requirements.txt", "requirements.lock", "conftest.py", "pytest.ini", "pyproject.toml"})
#: The same patterns the replay measured (artifacts/close_speed_replay_2026-11-09/s6_flags.py).
_CLOCK = re.compile(r"date\.today\(|datetime\.now\(|datetime\.utcnow\(|\btime\.time\(\)")
_LIVE = re.compile(r"""["']data["']\s*[,)/]|["']data/(loop_state|tester|forward|health|governance|cache|"""
                   r"""prospecting|alerts|paper|runs|aux)""")


def is_gate(path: str) -> bool:
    return path.startswith("scripts/") and "/" not in path[8:] and Path(path).match(GATE_GLOB)


def reads_clock(text: str) -> bool:
    return bool(_CLOCK.search(text or ""))


def reads_live(text: str) -> bool:
    return bool(_LIVE.search(text or ""))


def is_global_input(path: str) -> bool:
    if path in GLOBAL_FILES or path.startswith(GLOBAL_PREFIXES):
        return True
    return path.startswith(GLOBAL_CODE_DIRS) and not path.endswith(".py")


# ------------------------------------------------------------------ closures
def indices(scanned: dict) -> Dict[str, Dict[str, Set[str]]]:
    """{"imports": {gate: closure}, "wide": {gate: closure}} from one `test_select.scan`."""
    graph = {rel: set(im) for rel, im in scanned["imports"].items()}
    imports, wide = {}, {}
    for g in sorted(r for r in scanned["imports"] if is_gate(r)):
        start = set(scanned["imports"].get(g, ()))
        imports[g] = IG.closure(start, graph) - {g}
        ws = start | set(scanned["strings"].get(g, ()))
        wide[g] = IG.closure(ws, graph) - {g}
    return {"imports": imports, "wide": wide}


def gate_indices(root) -> Dict[str, Dict[str, Set[str]]]:
    return indices(TS.scan(Path(root)))


# ------------------------------------------------------------------ a commit's tree and blobs
def blob_ids(commit: str, repo) -> Dict[str, str]:
    """{path: blob id} for every tracked file at `commit` (one `git ls-tree`)."""
    out = subprocess.run(["git", "ls-tree", "-r", "--full-tree", commit], cwd=str(repo), capture_output=True,
                         text=True, check=True, env=git_env.scrubbed(), encoding="utf-8", errors="replace").stdout
    ids: Dict[str, str] = {}
    for line in out.splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob":
            ids[path] = parts[2]
    return ids


def tree_at(commit: str, repo, into=None) -> Path:
    """A scratch copy of `commit`'s code: every tracked `.py` with its bytes and every other tracked path under
    the code folders as an EMPTY file, so the scan's existence checks hold and nothing large is copied. Cached by
    commit id under the system temp folder (outside every repository and store)."""
    blobs = blob_ids(commit, repo)
    sha = subprocess.run(["git", "rev-parse", commit], cwd=str(repo), capture_output=True, text=True, check=True,
                         env=git_env.scrubbed()).stdout.strip()
    base = Path(into) if into is not None else Path(tempfile.gettempdir()) / "amos_gate_closure"
    done = base / sha
    if (done / ".complete").is_file():
        return done
    work = base / f"{sha}.{os.getpid()}.partial"
    shutil.rmtree(work, ignore_errors=True)
    py = sorted(p for p in blobs if p.endswith(".py"))
    if py:
        # one pathspec, never one argument per file: 2,430 paths overflow the Windows command line
        arc = subprocess.run(["git", "archive", "--format=tar", sha, "--", "*.py"], cwd=str(repo),
                             capture_output=True, check=True, env=git_env.scrubbed()).stdout
        import io
        import tarfile
        work.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(arc)) as t:
            t.extractall(work, filter="data")
    for p in blobs:
        if not p.endswith(".py") and p.startswith(("adaptive_apex/", "scripts/", "tools/", "tests/", "config/")):
            f = work / p
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()
    (work / ".complete").touch()
    try:
        work.rename(done)
    except OSError:                                     # another process won the race: use its copy
        shutil.rmtree(work, ignore_errors=True)
    prune(base, keep=done)
    return done


#: how many commit trees the cache keeps (chosen a priori: a tree is about 36 MB, measured 2026-11-09; a close
#: makes two and four closes run at once, so 24 holds a day of closes in under 1 GB)
KEEP_TREES = 24


def prune(base, keep=None, n: int = KEEP_TREES) -> int:
    """Remove all but the `n` newest complete trees and any partial copy older than a day; never `keep`. A tree
    is removed under a reader only if 24 newer trees are made during its scan (about 15 s), and the next
    `tree_at` for it rebuilds it. Never raises; returns how many were removed."""
    import time as _time
    base = Path(base)
    removed = 0
    try:
        trees = sorted((d for d in base.iterdir() if (d / ".complete").is_file()),
                       key=lambda d: d.stat().st_mtime, reverse=True)
        stale = [d for d in base.iterdir() if d.name.endswith(".partial")
                 and _time.time() - d.stat().st_mtime > 86400]
    except OSError:
        return 0
    for d in trees[n:] + stale:
        if keep is not None and d == Path(keep):
            continue
        shutil.rmtree(d, ignore_errors=True)
        removed += 1
    return removed


# ------------------------------------------------------------------ the reuse key
def closure_digest(gate: str, wide: Iterable[str], blobs: Mapping[str, str]) -> Optional[str]:
    """sha256 over (path, blob id) of the gate, its wide closure and every global input, or None when any of
    them is not a tracked blob at the commit (an untracked file cannot be keyed)."""
    # Windows resolves a path whatever its case, so the scan can name `health/CHECKERS/__init__.py` for the
    # tracked `health/checkers/__init__.py` (measured 2026-11-09: 321 of 363 gates keyless without this). A
    # case-insensitive match is taken only when it is unique.
    folded: Dict[str, list] = {}
    for p in blobs:
        folded.setdefault(p.lower(), []).append(p)
    paths = set()
    for p in {gate, *wide}:
        if p not in blobs and len(folded.get(p.lower(), ())) == 1:
            p = folded[p.lower()][0]
        paths.add(p)
    lines = []
    for p in sorted(paths):
        b = blobs.get(p)
        if b is None:
            return None
        lines.append(f"{p}\0{b}")
    lines += [f"{p}\0{b}" for p, b in sorted(blobs.items()) if is_global_input(p) and p not in paths]
    return hashlib.sha256(("\n".join([VERSION, *lines])).encode("utf-8")).hexdigest()


def keys_at(commit: str, repo, *, root=None, gates: Optional[Iterable[str]] = None) -> Dict[str, dict]:
    """{gate: {"digest", "dated", "why_dated"}} for `commit`. `root` is a tree OF THAT COMMIT to scan (an
    export the caller already has); without one, `tree_at` makes one. A gate absent at the commit is left out."""
    root = Path(root) if root is not None else tree_at(commit, repo)
    scanned = TS.scan(root)
    wide = indices(scanned)["wide"]
    blobs = blob_ids(commit, repo)
    out: Dict[str, dict] = {}
    for g in (sorted(wide) if gates is None else gates):
        if g not in wide:
            continue
        text = scanned["text"].get(g, "")
        why = [w for w, hit in (("clock", reads_clock(text)), ("live store", reads_live(text))) if hit]
        out[g] = {"digest": closure_digest(g, wide[g], blobs), "dated": bool(why), "why_dated": why}
    return out
