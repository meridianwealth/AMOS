"""LANDED IMPORTS — does the tree the commit route is about to land still
import what it lands? F21 / CL-533 (2026-11-12, session A5).

THE GAP, NAMED BEFORE THE BUILD (R3). The route proves BYTES: blob bases,
reverts, live-store classes, claims, the in-place census (CL-103, CL-275, F21's
revert refusal). It never asked whether the tree it lands still IMPORTS what
those bytes feed. A tool run in the shared tree executes every session's
UNCOMMITTED code, so its output can be correct by every byte rule and still
land onto a HEAD that cannot read it. Measured: 0cd79a38 landed a
`tools/fold_clusters.py` whose `Cluster(..., founded_on=...)` HEAD's `Cluster`
did not accept, and `import tools.fold_clusters` raised TypeError at HEAD for 8
commits, while the shared tree, which held the uncommitted half, read healthy
(research/R-F21-governance-tooling-ninth.md §9).

WHAT THIS DOES. Before landing, the WOULD-BE tree (the expected HEAD with the
planned blobs, built in a private index the way `safe_commit.land` builds it)
is exported to scratch with `git archive`. Every landed LIBRARY module, and
every library module whose IMPORT-TIME edges (`test_select.import_time_edges`,
function bodies stripped) reach one, is imported in an isolated interpreter
(`-I`, scrubbed environment, cwd the export). A landed `.py` that is not a
library module is COMPILED only. A module that fails there is REFUSED when it
imports (or compiles) at the expected HEAD too, or did not exist there; one
that fails at HEAD as well is INHERITED and printed, never refused (the
regressions-only rule of `commit_guard.census_regressions`).

A LIBRARY module is one under `adaptive_apex/`, or a file under `tools/` or
`scripts/` whose text carries a `__main__` guard. An unguarded script RUNS when
imported, so it is never imported here.

WHAT IT DOES NOT DO.
  * It sees what fails AT IMPORT. A failure only when a function is called is
    the suite's and the promotion gate's (ARCH-06 §28.D).
  * It exports the code roots and `config/`. ~~a module that reads another tracked
    file at import reads it from the export only if it is under those roots.~~
    *(struck 2026-11-20, F21 / CL-907: that limit was printed as `inherited`,
    so a real break of such a module landed.)* A module that fails on a file
    outside them is CARRIED: the file is exported when the tree tracks it and
    the module is imported again (`_carry`); a file no commit carries (an
    untracked store) makes the module NOT MEASURED (`Reading.unmeasured`),
    never inherited and never refused. A module that reads a tracked
    DIRECTORY, or fails without naming the file, is read as before.
  * A check that runs past BUDGET_S reads UNMEASURED and refuses nothing: a
    slow check must never block a landing (chosen a priori, research §10).
  * Its reverse set is ONE step of import-time edges. A module two steps away
    breaks only through a module one step away, which is imported, and
    importing it imports the chain.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.governance import git_env

#: The roots exported and searched. `config/` is exported because modules read
#: it at import; it holds no Python the check imports.
CODE_ROOTS = ("adaptive_apex", "tools", "scripts")
EXPORT_ROOTS = CODE_ROOTS + ("config",)

#: Chosen a priori (research §10): measured median 8 s, max 13 s over 80 .py
#: commits; 120 s is an order of magnitude past that.
BUDGET_S = 120.0

NOT_RELEVANT, CLEAN, REFUSED, UNMEASURED = "NOT_RELEVANT", "CLEAN", "REFUSED", "UNMEASURED"

_GUARD = re.compile(r"""^if\s+__name__\s*==\s*["']__main__["']\s*:""", re.M)

#: CL-764: the reading goes to a FILE named by argv[1], never to stdout. An
#: imported module may rebind or close `sys.stdout` (two scripts wrapped
#: `sys.stdout.buffer` at import; the second rebinding closed the buffer), and
#: the importer then died writing its reading, read as a time-out. The file is
#: opened only after every import, by a path no imported module knows.
#: CL-907: an OSError's `filename` is written beside the failure (the key
#: FILES_KEY, which no module name can be), so the path a module could not
#: read is taken from the exception, never parsed from its text.
FILES_KEY = " files"
_IMPORTER = r"""
import importlib, json, sys, traceback
out = {}
files = {}
for m in sys.argv[2:]:
    try:
        importlib.import_module(m)
        out[m] = "OK"
    except BaseException as e:
        out[m] = (type(e).__name__ + ": " + str(e))[:240]
        if isinstance(e, OSError) and isinstance(getattr(e, "filename", None), str):
            files[m] = e.filename
out[" files"] = files
with open(sys.argv[1], "w", encoding="utf-8") as fh:
    fh.write(json.dumps(out))
"""

#: CL-764: why a run gave no reading. A time-out and a dead importer are
#: different facts and the route must never print one as the other.
TIMED_OUT = "timed out"
NO_READING = "no reading"


@dataclass
class Reading:
    state: str
    refused: List[Tuple[str, str]] = field(default_factory=list)    # (path, why)
    inherited: List[Tuple[str, str]] = field(default_factory=list)
    #: CL-907: modules the check could NOT see — each reads at import a file
    #: no commit carries (an untracked store). Never refused, never inherited.
    unmeasured: List[Tuple[str, str]] = field(default_factory=list)
    checked: int = 0
    seconds: float = 0.0
    note: str = ""


def in_code_roots(rel: str) -> bool:
    return rel.endswith(".py") and rel.split("/", 1)[0] in CODE_ROOTS


def is_library(rel: str, text: str) -> bool:
    if not in_code_roots(rel):
        return False
    return rel.startswith("adaptive_apex/") or bool(_GUARD.search(text))


def module_name(rel: str) -> str:
    mod = rel[:-3].replace("/", ".")
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def _git(repo, *args, env=None, check=True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace",
                       env=env if env is not None else git_env.scrubbed())
    if check and r.returncode != 0:
        raise RuntimeError(f"git {args[0]} exited {r.returncode}: {r.stderr.strip()[:200]}")
    return r


def would_be_tree(repo, expected: str, planned: Dict[str, Tuple[str, Optional[str]]]) -> str:
    """The tree `safe_commit.land` would write: `expected` with each planned
    path set to its (mode, blob), or removed when the blob is None. Built in a
    PRIVATE index, so nothing in any working tree or shared index moves."""
    tmp = tempfile.mkdtemp(prefix="landed_imports_idx_")
    try:
        env = git_env.scrubbed(GIT_INDEX_FILE=os.path.join(tmp, "index"))
        _git(repo, "read-tree", expected, env=env)
        for path, (mode, blob) in sorted(planned.items()):
            if blob is None:
                _git(repo, "update-index", "--force-remove", "--", path, env=env)
            else:
                _git(repo, "update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", env=env)
        return _git(repo, "write-tree", env=env).stdout.strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def export(repo, treeish: str, dest: Path) -> Path:
    """The code roots (and `config/`) of `treeish` as plain files under
    `dest`, by `git archive` with a pathspec: no worktree is registered and no
    other path is extracted (the whole tree carries tracked records that the
    check never reads). `git_env.archive_tree` is the same act for a whole
    tree; it is not edited here because every test selects it (CL-554)."""
    import tarfile
    have = set(_git(repo, "ls-tree", "--name-only", treeish).stdout.split())
    roots = [r for r in EXPORT_ROOTS if r in have]
    dest.mkdir(parents=True, exist_ok=True)
    if not roots:
        return dest
    p = subprocess.Popen(["git", "-C", str(repo), "archive", "--format=tar", treeish, "--", *roots],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=git_env.scrubbed())
    try:
        with tarfile.open(fileobj=p.stdout, mode="r|") as tar:
            tar.extractall(dest, filter="data")
        # tarfile stops at the end-of-archive marker; git may still be writing
        # the trailing padding, and closing the pipe then makes it exit 141
        # (found by the gate's first run, on a tree of a few files)
        while p.stdout.read(1 << 16):
            pass
    finally:
        p.stdout.close()
    if p.wait() != 0:
        raise RuntimeError(f"git archive {treeish} exited {p.returncode}")
    return dest


def export_paths(repo, treeish: str, paths: Sequence[str], dest: Path) -> Path:
    """CL-907: the named tracked FILES of `treeish` added to an export under
    `dest`, by the same `git archive` with the paths as the pathspec."""
    import tarfile
    if not paths:
        return dest
    p = subprocess.Popen(["git", "-C", str(repo), "archive", "--format=tar", treeish, "--", *sorted(paths)],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=git_env.scrubbed())
    try:
        with tarfile.open(fileobj=p.stdout, mode="r|") as tar:
            tar.extractall(dest, filter="data")
        while p.stdout.read(1 << 16):
            pass
    finally:
        p.stdout.close()
    if p.wait() != 0:
        raise RuntimeError(f"git archive {treeish} (carried paths) exited {p.returncode}")
    return dest


def tracked(repo, treeish: str, paths: Sequence[str]) -> set:
    """The subset of `paths` that are files in `treeish`."""
    if not paths:
        return set()
    out = _git(repo, "ls-tree", "-r", "--name-only", treeish, "--", *sorted(paths)).stdout
    return set(out.split("\n")) & set(paths)


def read_under(root: Path, filename: str) -> Optional[str]:
    """The export-relative POSIX path of a file an OSError named, or None when
    it lies outside the export (a path no commit could carry)."""
    base = os.path.normpath(os.path.abspath(str(root)))
    f = os.path.normpath(filename if os.path.isabs(filename) else os.path.join(base, filename))
    if not os.path.normcase(f).startswith(os.path.normcase(base) + os.sep):
        return None
    return f[len(base) + 1:].replace(os.sep, "/")


def _carry(repo, treeish: str, root: Path, status: Dict[str, str], files: Dict[str, str],
           deadline: float, also: Sequence[str] = ()) -> Tuple[Optional[Dict[str, str]], str, Dict[str, str]]:
    """CL-907: CARRY what a failing module reads. A module failing on a file
    under the export that is TRACKED in `treeish` gets that file exported and
    is imported again, until no new tracked path is named (each round adds at
    least one, so it ends) or the budget is spent. `also` names paths to carry
    first when `treeish` tracks them. Returns (status, why, {module: the
    untracked export-relative path it still fails on})."""
    carried = set()
    first = [p for p in also if p]
    if first:
        have = tracked(repo, treeish, first)
        if have:
            export_paths(repo, treeish, sorted(have), root)
            carried |= have
            again = [r for r, w in status.items() if w != "OK"]
            got, why = run_importer(root, again, deadline - time.monotonic(), files) if again else ({}, "")
            if got is None:
                return None, why, {}
            status.update(got)
    while True:
        want = {}
        for r, w in status.items():
            if w == "OK" or r not in files:
                continue
            rel = read_under(root, files[r])
            if rel is not None and rel not in carried:
                want[r] = rel
        have = tracked(repo, treeish, sorted(set(want.values()))) if want else set()
        if not have:
            break
        export_paths(repo, treeish, sorted(have), root)
        carried |= have
        again = sorted(r for r, rel in want.items() if rel in have)
        for r in again:
            files.pop(r, None)
        left = deadline - time.monotonic()
        got, why = run_importer(root, again, left, files) if left > 0 else (None, TIMED_OUT)
        if got is None:
            return None, why, {}
        status.update(got)
    unseen = {}
    for r, w in status.items():
        if w != "OK" and r in files:
            rel = read_under(root, files[r])
            if rel is not None and rel not in carried and not (root / rel).exists():
                unseen[r] = rel
    return status, "", unseen


def _library_texts(root: Path) -> Dict[str, str]:
    out = {}
    for sub in CODE_ROOTS:
        d = root / sub
        if not d.is_dir():
            continue
        for p in d.rglob("*.py"):
            rel = p.relative_to(root).as_posix()
            try:
                out[rel] = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
    return out


def targets(root: Path, landed: Sequence[str]) -> Tuple[List[str], List[str]]:
    """(library modules to import, landed non-library .py files to compile)."""
    from adaptive_apex.governance import test_select as TS
    texts = _library_texts(root)
    libs = {r for r, s in texts.items() if is_library(r, s)}
    landed_libs = {r for r in landed if r in libs}
    compile_only = sorted(r for r in landed if in_code_roots(r) and r in texts and r not in libs)
    if not landed_libs:
        return [], compile_only
    # a cheap textual pre-filter before the AST: a file can have an import
    # edge to a landed module only if its text names the module's last part
    stems = {r: r.rsplit("/", 1)[-1][:-3] for r in landed_libs}
    stems = {r: (s if s != "__init__" else r.rsplit("/", 2)[-2]) for r, s in stems.items()}
    words = set(stems.values())
    rev = set()
    for rel in libs - landed_libs:
        src = texts[rel]
        if not any(w in src for w in words):
            continue
        if TS.import_time_edges(root, rel, src) & landed_libs:
            rev.add(rel)
    return sorted(landed_libs | rev), compile_only


def import_status(root: Path, rels: Sequence[str], budget_s: float) -> Optional[Dict[str, str]]:
    """{path: "OK" | the exception} from ONE isolated interpreter rooted at
    the export, or None when it ran past the budget or gave no reading
    (`run_importer` says which)."""
    return run_importer(root, rels, budget_s)[0]


def run_importer(root: Path, rels: Sequence[str], budget_s: float,
                 files: Optional[Dict[str, str]] = None) -> Tuple[Optional[Dict[str, str]], str]:
    """CL-764: (the reading, "") or (None, why): `TIMED_OUT`, or `NO_READING`
    with the importer's exit code and the tail of its stderr. CL-907: when
    `files` is given it is filled {path: the file an OSError named}."""
    if not rels:
        return {}, ""
    env = {k: v for k, v in git_env.scrubbed().items() if not k.upper().startswith("PYTHON")}
    env["AMOS_NO_LIVE_CLAUDE"] = "1"
    mods = [module_name(r) for r in rels]
    fd, out_path = tempfile.mkstemp(prefix="landed_imports_reading_", suffix=".json")
    os.close(fd)
    try:
        try:
            r = subprocess.run([sys.executable, "-I", "-c",
                                f"import sys; sys.path.insert(0, {str(root)!r})\n" + _IMPORTER,
                                out_path, *mods],
                               cwd=str(root), env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=budget_s)
        except subprocess.TimeoutExpired:
            return None, TIMED_OUT
        import json
        try:
            with open(out_path, encoding="utf-8") as fh:
                got = json.loads(fh.read() or "null")
        except (OSError, ValueError):
            got = None
        if not isinstance(got, dict):
            tail = " ".join((r.stderr or "").strip().splitlines()[-2:])[:240]
            return None, f"{NO_READING}: the importer exited {r.returncode}" + (f" ({tail})" if tail else "")
        named = got.get(FILES_KEY) or {}
        if files is not None:
            files.update({rel: named[module_name(rel)] for rel in rels if module_name(rel) in named})
        return {rel: got.get(module_name(rel), "no reading") for rel in rels}, ""
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass


#: F255 / CL-936: the one path the standing census does not import, with its
#: reason. Each entry is a path prefix; the census reads the rest of the package.
CENSUS_EXCLUDED = {
    "adaptive_apex/research/design_sims/": (
        "design simulations that RUN at import: two batches of ten took 43.5 s and "
        "19.4 s on d8509846 against about 1 s per 120 elsewhere; three print non-cp1252 "
        "characters into a pipe (CL-907's residue). The modules the estate reads are "
        "imported by tests/test_design_sim_stations.py and tests/test_cl134_salted_hash_seeds.py"),
}

#: Paths per isolated interpreter. Chosen a priori: CL-907's measurement script
#: used 120, and one command line of all 1,685 library paths exceeds Windows'
#: limit (WinError 206, measured 2026-11-20).
CENSUS_BATCH = 120


def census(root, prefix: str = "adaptive_apex/", budget_s: float = BUDGET_S) -> Dict[str, str]:
    """F255 / CL-936: {path: why} for every library module under `prefix` that
    does not import, read in the route's own isolated interpreter
    (`run_importer`), CENSUS_BATCH paths at a time. Empty means every module
    outside CENSUS_EXCLUDED imported.

    The gap it closes: `check` reads only what a landing touches and prints a
    HEAD failure as inherited, so a module nothing lands near can be broken at
    HEAD for good (runtime/attribution.py, from the initial commit to
    2026-11-20). A batch that gives no reading (`TIMED_OUT`, `NO_READING`)
    names every module in it with that reason: never read as clean. Files are
    enumerated from disk, never by `pkgutil.walk_packages`, which ignores a
    package's ImportError by default."""
    root = Path(root)
    texts = _library_texts(root)
    rels = sorted(r for r, s in texts.items()
                  if r.startswith(prefix) and is_library(r, s)
                  and not any(r.startswith(x) for x in CENSUS_EXCLUDED))
    out: Dict[str, str] = {}
    for i in range(0, len(rels), CENSUS_BATCH):
        batch = rels[i:i + CENSUS_BATCH]
        got, why = run_importer(root, batch, budget_s)
        if got is None:
            out.update({r: why for r in batch})
            continue
        out.update({r: v for r, v in got.items() if v != "OK"})
    return out


def compile_status(root: Path, rels: Sequence[str]) -> Dict[str, str]:
    out = {}
    for rel in rels:
        p = root / rel
        if not p.is_file():
            continue
        try:
            compile(p.read_text(encoding="utf-8", errors="replace"), rel, "exec")
            out[rel] = "OK"
        except SyntaxError as e:
            out[rel] = f"SyntaxError: {e.msg} (line {e.lineno})"
    return out


def check(repo, expected: str, planned: Dict[str, Tuple[str, Optional[str]]], *,
          budget_s: float = BUDGET_S) -> Reading:
    """The reading for one landing. `planned` is {path: (mode, blob or None)}."""
    landed = sorted(p for p in planned if in_code_roots(p))
    if not landed:
        return Reading(NOT_RELEVANT)
    t0 = time.monotonic()
    work = Path(tempfile.mkdtemp(prefix="landed_imports_"))
    try:
        tree = would_be_tree(repo, expected, planned)
        new = export(repo, tree, work / "new")
        libs, comp = targets(new, [p for p in landed if planned[p][1] is not None])
        deadline = t0 + budget_s
        left = deadline - time.monotonic()
        files_new: Dict[str, str] = {}
        now, why = run_importer(new, libs, left, files_new) if left > 0 else (None, TIMED_OUT)
        unseen: Dict[str, str] = {}
        if now is not None and any(r in files_new for r, w in now.items() if w != "OK"):
            # CL-907: a module failing on a file the export does not carry
            # gets that file, when the tree tracks it, and is read again
            now, why, unseen = _carry(repo, tree, new, now, files_new, deadline)
        if now is None:
            # CL-764: say WHICH: a dead importer is not a slow one
            return Reading(UNMEASURED, checked=len(libs), seconds=time.monotonic() - t0,
                           note=(f"the import check ran past its {budget_s:.0f} s budget; nothing refused"
                                 if why == TIMED_OUT else
                                 f"the import check gave {why}; nothing refused"))
        now.update(compile_status(new, comp))
        reading = Reading(CLEAN, checked=len(now))
        # CL-907: a file untracked in the new tree but tracked at HEAD is one
        # this commit DELETES: that module failing is a real break, compared at
        # HEAD below; a file tracked in neither is one no commit carries, and
        # the module is NOT MEASURED, never inherited
        deleted = tracked(repo, expected, sorted(set(unseen.values()))) if unseen else set()
        for r, rel in sorted(unseen.items()):
            if rel not in deleted:
                reading.unmeasured.append((r, f"reads {rel} at import, which no commit carries"))
        skip = {r for r, _ in reading.unmeasured}
        failing = {r: why for r, why in now.items() if why != "OK" and r not in skip}
        if failing:
            old = export(repo, expected, work / "old")
            fl = [r for r in failing if r not in comp and (old / r).is_file()]
            left = deadline - time.monotonic()
            files_old: Dict[str, str] = {}
            before, why = run_importer(old, fl, left, files_old) if (fl and left > 0) else ({}, "")
            unseen_old: Dict[str, str] = {}
            if before and any(r in files_old for r, w in before.items() if w != "OK"):
                carried_new = [read_under(new, f) for f in files_new.values()]
                before, why, unseen_old = _carry(repo, expected, old, before, files_old, deadline,
                                                 also=sorted(set(deleted) | {c for c in carried_new if c}))
            if before is None:
                return Reading(UNMEASURED, checked=len(now), seconds=time.monotonic() - t0,
                               note=("the HEAD side of the import check ran past its budget; nothing refused"
                                     if why == TIMED_OUT else
                                     f"the HEAD side of the import check gave {why}; nothing refused"))
            before.update(compile_status(old, [r for r in failing if r in comp]))
            for r, why in sorted(failing.items()):
                if r in unseen_old:
                    reading.unmeasured.append((r, f"fails in the tree this commit lands ({why[:120]}); "
                                                  f"at HEAD it reads {unseen_old[r]} at import, which no "
                                                  f"commit carries"))
                elif before.get(r, "OK") != "OK":
                    reading.inherited.append((r, why))
                else:
                    reading.refused.append((r, why))
            if reading.refused:
                reading.state = REFUSED
        reading.seconds = time.monotonic() - t0
        return reading
    finally:
        shutil.rmtree(work, ignore_errors=True)


def reasons(reading: Reading, allow: Sequence[str] = ()) -> List[str]:
    """Refusals for the route, one per module that imports at HEAD and fails
    in the tree being landed; `allow` names modules (paths) the committer
    accepts as broken, recorded in the message by the caller."""
    return [f"{r}: imports at HEAD and FAILS in the tree this commit lands ({why}) — "
            f"the bytes may be right and the module they feed is not in the commit "
            f"(CL-533); land the other half too, or name it with --allow-import-break {r}"
            for r, why in reading.refused if r not in set(allow)]


def describe(reading: Reading) -> List[str]:
    if reading.state == NOT_RELEVANT:
        return []
    head = f"  landed-tree imports (CL-533): {reading.state}, {reading.checked} module(s), {reading.seconds:.1f} s"
    out = [head + (f" — {reading.note}" if reading.note else "")]
    out += [f"    inherited (fails at HEAD too, not refused): {r} ({why[:120]})" for r, why in reading.inherited]
    # CL-907: the check's blind spot is said as such, never as a HEAD failure
    out += [f"    not measured (the check cannot see it, not refused): {r} ({why[:200]})"
            for r, why in reading.unmeasured]
    return out
