"""The test index's PARSE CACHE, keyed by content (F140 / CL-754).

THE GAP. `tools/close_queue.py submit` is documented to "be free: it runs detached", yet each submit took about a
minute (measured 2026-11-17 by A2, seven resubmits in about 8 minutes). Its pre-flight `handoff_check.verify`
selects the cluster's tests, and the selection re-parsed every Python file of the tree from scratch in every
process: `test_select.scan` (the import and string edges, about 2,500 files) and `test_scanners.scanners` (the
folder scans, re-parsing every test and the modules they import). Measured on wt-A9 at 8abec5fe under cProfile:
verify 75.2 s, of it the index 30.8 s and the scanners 24.8 s (`research/R-CL754-submit-cost.md`). Nothing kept
a parse past its process (`test_select.index_for` holds one Index per process only), so the close that followed
the submit parsed the same bytes again.

WHAT THIS KEEPS. One entry per file: what `test_select.direct_edges` and `test_scanners` derive from that file's
text. An entry is used only when ALL of these are equal to the moment it was written:
  * the file's TEXT (sha256 of the text as `read_text` returns it), so an edit, committed or not, misses;
  * the UNIVERSE: every `.py` path under `adaptive_apex/`, `tools/`, `scripts/` and `tests/` at any depth, plus
    `conftest.py`, and the root's top-level folder names. An edge is resolved by asking whether a file EXISTS
    (`import_graph.module_file`, `test_select.direct_edges`' `deep` and `real`), and a scan's folders are read
    against the top-level folders, so a file added or removed anywhere a resolution can look changes every key;
  * the CODE that derives an entry: the bytes of `test_select.py`, `import_graph.py`, `test_scanners.py` and this
    module. A change to the reader is a miss for every file, so a stale reading can never outlive the code that
    made it (the pre-mortem's first failure: a reader edited without its VERSION bumped).
That is the file-dependency rule of Gligoric et al. (ISSTA 2015, A) applied to a parse instead of a test run, and
the same content keying `gate_closure.closure_digest` uses for a gate's verdict.

WHERE. Under the repository's git COMMON directory (`<common>/amos-cache/test-index/`), shared by the live tree
and every worktree, never in the estate's store or record folders: it is a derived cache, not a store and not evidence, and
deleting it changes nothing but time. One file per universe digest; the newest `KEEP` are kept.

WHEN IT IS OFF. Under pytest (`PYTEST_CURRENT_TEST`) unless a test names a directory, so no test writes the
shared cache; with `AMOS_TEST_INDEX_CACHE=0`. `AMOS_TEST_INDEX_CACHE=<dir>` names the directory. Off means
in-memory only: every reading is computed exactly as before this module.

**LIMITS.** A reading that depends on something outside the three keys would be served stale; the readers here
read only the file's text and the existence of `.py` files under the four roots (stated in each reader). A
concurrent writer may lose its additions (last writer wins on the whole file); the loser's next run recomputes.
Pure but for reading source files, one git call and its own cache files; no clock in any decision.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

VERSION = "tic-1"
#: chosen a priori: a universe per live tree plus one per worktree near the tip (A1..A10 and the live tree);
#: a pruned universe costs one cold build (about 20 s idle), never a wrong reading
KEEP = 16
ENV = "AMOS_TEST_INDEX_CACHE"
ROOTS = ("adaptive_apex", "tools", "scripts", "tests")
#: the modules whose code derives an entry; their bytes salt every key
_READERS = ("test_select.py", "import_graph.py", "test_scanners.py", "test_index_cache.py")
_HERE = Path(__file__).resolve().parent
_COUNTER = [0]
_LOCK = threading.Lock()


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def code_salt() -> str:
    h = hashlib.sha256(VERSION.encode())
    for name in _READERS:
        try:
            h.update(name.encode() + b"\0" + (_HERE / name).read_bytes())
        except OSError:
            h.update(name.encode() + b"\0<absent>")
    return h.hexdigest()


def universe(root) -> Tuple[List[str], List[str]]:
    """(every `.py` path a resolution can ask about, the root's top-level folder names)."""
    root = Path(root)
    paths: List[str] = []
    for sub in ROOTS:
        d = root / sub
        if d.is_dir():
            paths += [p.relative_to(root).as_posix() for p in d.rglob("*.py")]
    if (root / "conftest.py").is_file():
        paths.append("conftest.py")
    tops = sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    return sorted(set(paths)), tops


def universe_digest(root) -> str:
    paths, tops = universe(root)
    h = hashlib.sha256(code_salt().encode())
    h.update(b"\0paths\0" + "\n".join(paths).encode("utf-8", "surrogatepass"))
    h.update(b"\0tops\0" + "\n".join(tops).encode("utf-8", "surrogatepass"))
    return h.hexdigest()


def default_dir(root) -> Optional[Path]:
    """The directory the cache lives in, or None for in-memory only (see the docstring's WHEN IT IS OFF)."""
    v = os.environ.get(ENV, "").strip()
    if v.lower() in ("0", "off", "false", "no"):
        return None
    if v:
        return Path(v)
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    try:
        r = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=os.fspath(root), capture_output=True,
                           text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    common = r.stdout.strip()
    if r.returncode != 0 or not common:
        return None
    base = Path(common)
    if not base.is_absolute():
        base = Path(root) / base
    return base / "amos-cache" / "test-index"


class Cache:
    """Per-file readings for ONE root at one universe. `get` returns an entry only for identical text."""

    def __init__(self, root, directory: Optional[Path] = None, *, use_default: bool = True) -> None:
        self.root = Path(root)
        self.directory = Path(directory) if directory is not None else (default_dir(self.root) if use_default
                                                                        else None)
        self.digest = universe_digest(self.root)
        self.entries: Dict[str, dict] = {}
        self.dirty = False
        self.hits = 0
        self.misses = 0
        self._load()

    @property
    def path(self) -> Optional[Path]:
        return self.directory / f"{self.digest[:32]}.json" if self.directory is not None else None

    def _load(self) -> None:
        p = self.path
        if p is None or not p.is_file():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return                                      # a torn or foreign file is a miss, never a reading
        if data.get("version") == VERSION and data.get("digest") == self.digest:
            self.entries = data.get("files") or {}

    def get(self, rel: str, text: str, field: str):
        e = self.entries.get(rel)
        if e is not None and e.get("sha") == text_sha(text) and field in e:
            self.hits += 1
            return e[field]
        self.misses += 1
        return None

    def put(self, rel: str, text: str, field: str, value) -> None:
        sha = text_sha(text)
        e = self.entries.get(rel)
        if e is None or e.get("sha") != sha:
            e = self.entries[rel] = {"sha": sha}
        e[field] = value
        self.dirty = True

    def save(self) -> Optional[Path]:
        """Write atomically when anything was added; prune to the newest `KEEP` universes. Never raises: a cache
        that cannot be written costs time, not a reading."""
        p = self.path
        if p is None or not self.dirty:
            return None
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            with _LOCK:
                _COUNTER[0] += 1
                n = _COUNTER[0]
            tmp = p.with_name(f".{p.stem}.{os.getpid()}.{threading.get_ident()}.{n}.tmp")
            tmp.write_text(json.dumps({"version": VERSION, "digest": self.digest, "files": self.entries},
                                      sort_keys=True, separators=(",", ":")), encoding="utf-8")
            for _ in range(5):
                try:
                    os.replace(tmp, p)
                    break
                except PermissionError:                 # Windows: a reader holds the target open
                    continue
            else:
                tmp.unlink(missing_ok=True)
                return None
            self.dirty = False
            self._prune()
            return p
        except OSError:
            return None

    def _prune(self) -> None:
        try:
            files = sorted((f for f in self.directory.glob("*.json")), key=lambda f: f.stat().st_mtime,
                           reverse=True)
            for f in files[KEEP:]:
                f.unlink(missing_ok=True)
            # a temporary left by a killed writer is never touched: another writer's may be live
        except OSError:
            pass
