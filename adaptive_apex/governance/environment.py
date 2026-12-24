"""The ENVIRONMENT a release runs in — the interpreter and the installed
distributions, recorded, pinned and compared. F108 `ENVIRONMENT-PINS`
(CL-379); gap N4 of the live/working split (research/SPLIT-breaktest.md §9
Q2), whose plan Hussain ruled as build orders in ledger addendum 859.

THE GAP, NAMED BEFORE THE BUILD (R3). A release (`release.py`) is one commit,
proven byte for byte, and its stamp names the commit, the tree and the
manifest. It names NOTHING about the interpreter or the packages the commit
runs on, and `requirements.txt` pinned nothing. The loops run on one shared
system interpreter (195 distributions across a system and a user site, no
virtual environment), so `pip install -U numpy` — or any session installing
a package for a test — changes what every standing loop computes with no
commit, no release and no record. What the system did in the gap's absence:
nothing; a release was "reproducible from a clean release manifest" (ARCH-06
§39) only in its code. `run_identity` (F107) records the versions a PROCESS
loaded, which says what ran but not what the release was gated on, and no
reader compared the two.

WHAT THIS DOES.
* `snapshot(python)` asks the TARGET interpreter itself — a child process,
  never this one's view — for its version, prefix, site directories, the
  `PYTHON*` variables that move them, and every installed distribution in
  `sys.path` order with its version, location, installer and its
  requirements already evaluated against that interpreter's own markers. A
  distribution found twice is SHADOWED: the first on the path is the one
  imports resolve to, and the later copy is named, never silently dropped.
* `closure(snapshot, roots)` walks the requirements from the DECLARED roots
  (`requirements.txt`, `requirements-dev.txt`): the set a pin must cover.
* The LOCK, `requirements.lock`, is that closure at exact versions in pip's
  constraints form (`name==version`), plus the interpreter, generated from
  the installed environment — DERIVED FROM DATA, never typed. `requirements.txt`
  applies it with `-c requirements.lock`, so `pip install -r requirements.txt`
  reproduces the pins. One source of versions: the lock; never a second copy
  in `requirements.txt` that could drift from it (R-002's shape).
* `compare(recorded, now)` reads two snapshots: SAME, DRIFT (the interpreter,
  and every distribution changed, added or removed, each flagged IN the
  locked closure or outside it), UNRECORDED (a stamp from before this fold —
  never read as SAME) or UNREADABLE. `lock_reading(lock, now)` reads the
  installed set against the pins: HELD, or BROKEN with every pin named.
* `declaration_census(root, snapshot)` reads every import under the code
  roots and says which third-party distributions are imported and not
  declared, and which are declared and imported by nothing.

WHAT IT DOES NOT DO. It installs, upgrades and removes nothing, and touches no
network: the lock carries versions, not wheel hashes, because a hash is of
the ARCHIVE pip downloads and an installed environment does not keep it
(stated gap; `pip install --require-hashes` needs a download, an outward act).
It refuses nothing by itself: the release tool decides what a reading stops
(an adopt) and the nightly only reports. It cannot see a native library
outside Python's metadata (a BLAS a wheel loads from the system), a package
importable without metadata, or a file edited inside site-packages — each is
named in the research note, not claimed. No wall clock: nothing here is
dated except by the caller.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

SCHEMA = "environment-1"
LOCK_NAME = "requirements.lock"
REQUIREMENT_FILES = ("requirements.txt", "requirements-dev.txt")
#: CL-1654: the research-only list. A distribution named here satisfies the
#: import census for files under RESEARCH_ROOTS only (the Monte Carlo gates in
#: scripts/, which no loop runs) and is NOT a lock root: `declared()` and the
#: lock never read it, so a research library's closure is never pinned and
#: never gates an adoption. Imported anywhere else it reads UNDECLARED.
RESEARCH_REQUIREMENTS = "requirements-research.txt"
RESEARCH_ROOTS = ("scripts",)
#: The code roots whose imports the declaration census reads: the package,
#: the loop and gate scripts, the tools and the tests.
CENSUS_ROOTS = ("adaptive_apex", "scripts", "tools", "tests")
#: The `PYTHON*` variables that change which distributions an interpreter
#: sees (the docs' "Command line and environment" list, the site-affecting
#: subset). Recorded because the same executable under a different value is
#: a different environment.
SITE_VARIABLES = ("PYTHONPATH", "PYTHONHOME", "PYTHONNOUSERSITE", "PYTHONUSERBASE",
                  "PYTHONSAFEPATH", "VIRTUAL_ENV")

# readings
SAME, DRIFT, UNRECORDED, UNREADABLE = "SAME", "DRIFT", "UNRECORDED", "UNREADABLE"
HELD, BROKEN, NO_LOCK = "HELD", "BROKEN", "NO_LOCK"


class EnvironmentUnreadable(RuntimeError):
    """The target interpreter could not be asked."""


def canonical(name: str) -> str:
    """PEP 503 normalised name: runs of `-`, `_`, `.` to one `-`, lowercased."""
    return re.sub(r"[-_.]+", "-", name).lower()


# --------------------------------------------------------------- the probe
#: Runs INSIDE the target interpreter. Plain `-c` (not `-I`): isolated mode
#: drops the user site, and the loops run without it, so `-I` would describe
#: an environment no loop runs in. `-P` (3.11+) only stops the cwd being
#: prepended, which no distribution lives in.
PROBE = r'''
import json, os, re, sys, site, platform
from importlib import metadata as md
def canon(n): return re.sub(r"[-_.]+", "-", n).lower()
try:
    from packaging.requirements import Requirement
except Exception:
    Requirement = None
def reqs(d):
    out, unevaluated = [], False
    for raw in (d.requires or []):
        if Requirement is not None:
            try:
                r = Requirement(raw)
                if r.marker is not None and not r.marker.evaluate({"extra": ""}):
                    continue
                out.append(canon(r.name)); continue
            except Exception:
                pass
        unevaluated = True
        m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", raw)
        if m and "extra ==" not in raw.replace("extra==", "extra =="):
            out.append(canon(m.group(1)))
    return sorted(set(out)), unevaluated
try:
    usersite = site.getusersitepackages()
except Exception:
    usersite = None
sites = []
try:
    sites = list(site.getsitepackages())
except Exception:
    pass
def where(loc):
    l = os.path.normcase(os.path.abspath(loc))
    if usersite and l.startswith(os.path.normcase(os.path.abspath(usersite))):
        return "user"
    for s in sites:
        if l.startswith(os.path.normcase(os.path.abspath(s))):
            return "system"
    return "other"
seen, shadowed, nameless = {}, [], []
for d in md.distributions():
    try:
        loc = str(d.locate_file(""))
    except Exception:
        loc = "?"
    name = d.metadata.get("Name") if d.metadata is not None else None
    if not name:
        nameless.append(loc); continue
    key = canon(name)
    entry = {"name": name, "version": d.version, "location": loc, "site": where(loc)}
    if key in seen:
        shadowed.append(dict(entry, key=key)); continue
    rq, unev = reqs(d)
    try:
        inst = (d.read_text("INSTALLER") or "").strip() or None
    except Exception:
        inst = None
    try:
        direct = d.read_text("direct_url.json") is not None
    except Exception:
        direct = False
    entry.update(requires=rq, requires_unevaluated=unev, installer=inst, direct_url=direct)
    seen[key] = entry
print(json.dumps({
    "interpreter": {
        "implementation": sys.implementation.name,
        "version": platform.python_version(),
        "hexversion": sys.hexversion,
        "build": " ".join(platform.python_build()),
        "compiler": platform.python_compiler(),
        "platform": sys.platform, "machine": platform.machine(),
        "executable": sys.executable,
        "prefix": sys.prefix, "base_prefix": sys.base_prefix,
        "in_venv": sys.prefix != sys.base_prefix,
        "user_site": usersite,
        "user_site_enabled": bool(site.ENABLE_USER_SITE),
        "site_packages": sites,
    },
    "site_variables": {k: os.environ.get(k) for k in %(VARS)r},
    "markers_evaluated": Requirement is not None,
    "distributions": seen, "shadowed": shadowed, "nameless": nameless,
}, sort_keys=True))
'''


def _probe_argv(python: str) -> List[str]:
    return [python, "-P", "-c", PROBE % {"VARS": SITE_VARIABLES}]


def snapshot(python: Optional[str] = None, *, env: Optional[dict] = None,
             timeout: float = 120.0) -> dict:
    """The environment of interpreter `python` (default: this one), read BY
    that interpreter. Raises EnvironmentUnreadable when it cannot be asked."""
    python = python or sys.executable
    argv = _probe_argv(python)
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                             env=env, cwd=os.path.dirname(os.path.abspath(python)) or None)
        if out.returncode != 0 and "-P" in argv and "unknown option" in (out.stderr or ""):
            argv = [a for a in argv if a != "-P"]
            out = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        raise EnvironmentUnreadable(f"{python}: {type(exc).__name__}: {exc}") from exc
    if out.returncode != 0:
        raise EnvironmentUnreadable(f"{python}: probe exit {out.returncode}: {(out.stderr or '')[-300:]}")
    try:
        raw = json.loads(out.stdout)
    except ValueError as exc:
        raise EnvironmentUnreadable(f"{python}: probe output is not JSON") from exc
    return finish(raw)


def finish(raw: dict) -> dict:
    """Add the schema and the digests to a probe's output (also how a test
    builds a planted snapshot)."""
    snap = dict(raw)
    snap["schema"] = SCHEMA
    snap["interpreter_digest"] = interpreter_digest(snap)
    snap["distributions_digest"] = distributions_digest(snap)
    return snap


#: The interpreter fields that make it a different interpreter. The
#: executable PATH is recorded but not in the digest: the same build at a
#: moved path computes the same; a changed version or build does not.
INTERPRETER_IDENTITY = ("implementation", "version", "hexversion", "build", "compiler",
                        "platform", "machine", "in_venv", "user_site_enabled")


def _sha(lines: Iterable[str]) -> str:
    h = hashlib.sha256()
    for ln in lines:
        h.update(ln.encode("utf-8") + b"\n")
    return h.hexdigest()


def interpreter_digest(snap: dict) -> str:
    it = snap.get("interpreter") or {}
    sv = snap.get("site_variables") or {}
    return _sha([f"{k}={it.get(k)!r}" for k in INTERPRETER_IDENTITY]
                + [f"env {k}={sv.get(k)!r}" for k in sorted(sv)])


def versions(snap: dict) -> Dict[str, str]:
    """{canonical name: version} of the distributions imports resolve to."""
    return {k: v["version"] for k, v in sorted((snap.get("distributions") or {}).items())}


def distributions_digest(snap: dict) -> str:
    return _sha([f"{k}=={v}" for k, v in versions(snap).items()]
                + [f"shadowed {s.get('key')}=={s.get('version')}@{s.get('site')}"
                   for s in sorted(snap.get("shadowed") or [], key=lambda s: (s.get("key"), s.get("version")))])


def stamp_record(snap: dict) -> dict:
    """What a release stamp keeps: the interpreter, the site variables, every
    distribution's version and site, the shadowed copies, and both digests.
    Requirements are dropped (the lock carries the closure); the record is
    for comparison, and versions are what compare."""
    return {
        "schema": SCHEMA,
        "interpreter": snap.get("interpreter"),
        "site_variables": snap.get("site_variables"),
        "distributions": {k: {"version": v["version"], "site": v.get("site")}
                          for k, v in sorted((snap.get("distributions") or {}).items())},
        "shadowed": snap.get("shadowed") or [],
        "interpreter_digest": snap.get("interpreter_digest") or interpreter_digest(snap),
        "distributions_digest": snap.get("distributions_digest") or distributions_digest(snap),
    }


# --------------------------------------------------------------- closure
def closure(snap: dict, roots: Iterable[str]) -> Tuple[Set[str], Set[str]]:
    """(installed closure of `roots`, roots and requirements NOT installed).
    Requirements are the target interpreter's own evaluated ones."""
    dists = snap.get("distributions") or {}
    seen: Set[str] = set()
    missing: Set[str] = set()
    stack = [canonical(r) for r in roots]
    while stack:
        k = stack.pop()
        if k in seen or k in missing:
            continue
        d = dists.get(k)
        if d is None:
            missing.add(k)
            continue
        seen.add(k)
        stack.extend(d.get("requires") or [])
    return seen, missing


# --------------------------------------------------------------- requirements
_REQ_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def read_requirements(path) -> List[str]:
    """The distribution names a requirements file declares (comments, blank
    lines and `-c`/`-r` option lines skipped)."""
    names: List[str] = []
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return names
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if not s or s.startswith("-"):
            continue
        m = _REQ_NAME.match(s)
        if m:
            names.append(canonical(m.group(1)))
    return names


def declared(root) -> Dict[str, List[str]]:
    return {f: read_requirements(Path(root) / f) for f in REQUIREMENT_FILES}


# --------------------------------------------------------------- the lock
LOCK_HEADER = (
    "# GENERATED by `py -3.14 tools/environment.py lock --write` — never hand-edit.\n"
    "# F108 ENVIRONMENT-PINS (CL-379). The installed closure of the names the\n"
    "# requirements files declare, at the versions this machine's loop interpreter\n"
    "# HAS (derived from data, not chosen). Applied by `-c requirements.lock` in\n"
    "# requirements.txt. Versions only, no hashes: an installed environment keeps\n"
    "# no archive hash (adaptive_apex/governance/environment.py states the gap).\n"
)


def render_lock(snap: dict, roots: Sequence[str]) -> str:
    inside, missing = closure(snap, roots)
    vers = versions(snap)
    it = snap.get("interpreter") or {}
    lines = [LOCK_HEADER.rstrip("\n"),
             f"# interpreter: {it.get('implementation')} {it.get('version')}",
             f"# interpreter-digest: {interpreter_digest(snap)}",
             f"# roots: {', '.join(sorted(canonical(r) for r in roots))}"]
    absent_roots = sorted(m for m in missing if m in {canonical(r) for r in roots})
    absent_deps = sorted(m for m in missing if m not in {canonical(r) for r in roots})
    lines.append(f"# declared, NOT installed: {', '.join(absent_roots) or 'none'}")
    lines.append(f"# required by an installed root, NOT installed: {', '.join(absent_deps) or 'none'}")
    lines.extend(f"{k}=={vers[k]}" for k in sorted(inside))
    return "\n".join(lines) + "\n"


@dataclass
class Lock:
    pins: Dict[str, str]
    interpreter: Optional[str] = None           # "cpython 3.14.3"
    interpreter_digest: Optional[str] = None
    roots: List[str] = field(default_factory=list)
    not_installed: List[str] = field(default_factory=list)


def read_lock(path) -> Optional[Lock]:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    return parse_lock(text)


def parse_lock(text: str) -> Lock:
    """A lock from its text (what `render_lock` writes)."""
    lk = Lock(pins={})
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# interpreter: "):
            lk.interpreter = s[len("# interpreter: "):].strip()
        elif s.startswith("# interpreter-digest: "):
            lk.interpreter_digest = s.split(":", 1)[1].strip()
        elif s.startswith("# roots: "):
            lk.roots = [x.strip() for x in s[len("# roots: "):].split(",") if x.strip()]
        elif s.startswith("# declared, NOT installed: "):
            v = s.split(":", 1)[1].strip()
            lk.not_installed = [] if v == "none" else [x.strip() for x in v.split(",")]
        elif s and not s.startswith("#"):
            name, sep, ver = s.partition("==")
            if not sep:
                raise ValueError(f"lock line is not an exact pin: {s!r}")
            lk.pins[canonical(name.strip())] = ver.strip()
    return lk


@dataclass
class LockReading:
    status: str                                    # HELD | BROKEN | NO_LOCK
    differ: Dict[str, Tuple[str, Optional[str]]] = field(default_factory=dict)  # name: (pinned, installed)
    interpreter: Optional[Tuple[str, str]] = None  # (pinned, now) when they differ
    unpinned_in_closure: List[str] = field(default_factory=list)

    def summary(self) -> str:
        if self.status == HELD:
            return "every pin is what is installed"
        if self.status == NO_LOCK:
            return "no lock file"
        parts = [f"{k} pinned {a}, installed {b or 'ABSENT'}" for k, (a, b) in sorted(self.differ.items())]
        if self.interpreter:
            parts.insert(0, f"interpreter pinned {self.interpreter[0]}, running {self.interpreter[1]}")
        if self.unpinned_in_closure:
            parts.append(f"in the closure, unpinned: {', '.join(self.unpinned_in_closure)}")
        return "; ".join(parts)


def lock_reading(lock: Optional[Lock], snap: dict) -> LockReading:
    """The installed environment against the pins. A pin broken in either
    direction (upgraded, downgraded, removed) reads BROKEN; so does the
    interpreter, and a closure member the lock does not pin (a new
    dependency an upgrade pulled in)."""
    if lock is None:
        return LockReading(NO_LOCK)
    vers = versions(snap)
    differ = {k: (v, vers.get(k)) for k, v in lock.pins.items() if vers.get(k) != v}
    it = snap.get("interpreter") or {}
    now_i = f"{it.get('implementation')} {it.get('version')}"
    interp = (lock.interpreter, now_i) if lock.interpreter and lock.interpreter != now_i else None
    inside, _ = closure(snap, lock.roots) if lock.roots else (set(), set())
    unpinned = sorted(inside - set(lock.pins))
    ok = not differ and interp is None and not unpinned
    return LockReading(HELD if ok else BROKEN, differ, interp, unpinned)


# --------------------------------------------------------------- comparison
@dataclass
class Reading:
    status: str                                    # SAME | DRIFT | UNRECORDED | UNREADABLE
    interpreter_changed: Dict[str, Tuple[object, object]] = field(default_factory=dict)
    changed: Dict[str, Tuple[str, str]] = field(default_factory=dict)
    added: Dict[str, str] = field(default_factory=dict)
    removed: Dict[str, str] = field(default_factory=dict)
    shadowing_changed: bool = False
    locked_names: Set[str] = field(default_factory=set)
    reason: str = ""
    shadow_keys: Set[str] = field(default_factory=set)

    def in_lock(self) -> List[str]:
        """The drifted names inside the locked closure — the ones a pin covers
        — including a name whose SHADOWED copies changed (which copy loads is
        then no longer the recorded fact) and a name newly pulled into the
        closure by a requirement (found by the gate: 200 of 1,100 worlds a
        seed read neither before this was added)."""
        names = set(self.changed) | set(self.added) | set(self.removed) | self.shadow_keys
        return sorted(names & self.locked_names)

    def summary(self, limit: int = 8) -> str:
        if self.status != DRIFT:
            return self.reason or self.status
        parts = []
        if self.interpreter_changed:
            parts.append("interpreter " + ", ".join(f"{k} {a!r}->{b!r}" for k, (a, b)
                                                     in sorted(self.interpreter_changed.items())))
        ch = [f"{k} {a}->{b}" for k, (a, b) in sorted(self.changed.items())]
        if ch:
            parts.append(f"{len(ch)} changed ({', '.join(ch[:limit])}{' ...' if len(ch) > limit else ''})")
        if self.added:
            parts.append(f"{len(self.added)} added ({', '.join(sorted(self.added)[:limit])})")
        if self.removed:
            parts.append(f"{len(self.removed)} removed ({', '.join(sorted(self.removed)[:limit])})")
        if self.shadowing_changed:
            parts.append("shadowed copies changed")
        il = self.in_lock()
        parts.append(f"inside the lock: {', '.join(il) if il else 'none'}")
        return "; ".join(parts)


def compare(recorded: Optional[dict], now: Optional[dict], *,
            lock: Optional[Lock] = None) -> Reading:
    """`recorded` (a stamp's `environment`) against `now` (a snapshot or a
    stamp record). A stamp with no environment reads UNRECORDED — never SAME:
    the absence of a record is not evidence of no drift (R4 clause (c))."""
    if not recorded:
        return Reading(UNRECORDED, reason="the release recorded no environment (built before F108)")
    if not now:
        return Reading(UNREADABLE, reason="the running environment could not be read")
    ri, ni = recorded.get("interpreter") or {}, now.get("interpreter") or {}
    ichg = {k: (ri.get(k), ni.get(k)) for k in INTERPRETER_IDENTITY if ri.get(k) != ni.get(k)}
    rsv, nsv = recorded.get("site_variables") or {}, now.get("site_variables") or {}
    for k in sorted(set(rsv) | set(nsv)):
        if rsv.get(k) != nsv.get(k):
            ichg[f"env {k}"] = (rsv.get(k), nsv.get(k))
    rv = {k: (v["version"] if isinstance(v, dict) else v)
          for k, v in (recorded.get("distributions") or {}).items()}
    nv = {k: (v["version"] if isinstance(v, dict) else v)
          for k, v in (now.get("distributions") or {}).items()}
    changed = {k: (rv[k], nv[k]) for k in set(rv) & set(nv) if rv[k] != nv[k]}
    added = {k: nv[k] for k in set(nv) - set(rv)}
    removed = {k: rv[k] for k in set(rv) - set(nv)}

    def _sh(x):
        return sorted((s.get("key"), s.get("version"), s.get("site")) for s in (x.get("shadowed") or []))
    shchg = _sh(recorded) != _sh(now)
    shkeys = {k for k, _, _ in set(_sh(recorded)) ^ set(_sh(now))}
    locked = set(lock.pins) if lock else set()
    if lock and lock.roots and any(isinstance(v, dict) and "requires" in v
                                   for v in (now.get("distributions") or {}).values()):
        # the closure as it stands NOW: a name an upgrade pulled in is locked
        # in effect even though the lock (written before) never named it
        locked |= closure(now, lock.roots)[0]
    if not (ichg or changed or added or removed or shchg):
        return Reading(SAME, locked_names=locked, reason="interpreter and every distribution as recorded")
    return Reading(DRIFT, ichg, changed, added, removed, shchg, locked, shadow_keys=shkeys)


# --------------------------------------------------------------- declarations
def imported_modules(root, roots: Sequence[str] = CENSUS_ROOTS) -> Dict[str, Set[str]]:
    """{top-level module: files importing it} for absolute imports under the
    code roots that are neither the standard library nor first-party."""
    root = Path(root)
    first = {r for r in roots} | {p.stem for r in roots for p in (root / r).glob("*.py")}
    first |= {"research", "conftest"}
    std = set(getattr(sys, "stdlib_module_names", ()))
    out: Dict[str, Set[str]] = {}
    for r in roots:
        for dp, dn, fn in os.walk(root / r):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for f in fn:
                if not f.endswith(".py"):
                    continue
                p = Path(dp) / f
                try:
                    tree = ast.parse(p.read_text(encoding="utf-8"))
                except (SyntaxError, UnicodeDecodeError, OSError):
                    continue
                for n in ast.walk(tree):
                    if isinstance(n, ast.Import):
                        mods = [a.name for a in n.names]
                    elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                        mods = [n.module]
                    else:
                        continue
                    for m in mods:
                        t = m.split(".")[0]
                        if t in std or t in first or t.startswith("_"):
                            continue
                        out.setdefault(t, set()).add(p.relative_to(root).as_posix())
    return out


#: Top-level module -> distribution where the snapshot cannot say (the
#: distribution is not installed, so no metadata maps it). Each is a fact of
#: the package's own documentation, a priori.
KNOWN_MODULE_DIST = {"yaml": "pyyaml", "sklearn": "scikit-learn", "hmmlearn": "hmmlearn",
                     "statsmodels": "statsmodels"}


def module_dists(snap: dict) -> Dict[str, Set[str]]:
    """{top-level module: distributions providing it}, read from the
    snapshot's RECORD-free view: a distribution's own name and the known map.
    The probe does not ship top_level files, so this is asked in-process
    when the target is this interpreter (`packages_distributions`)."""
    out: Dict[str, Set[str]] = {}
    for mod, d in KNOWN_MODULE_DIST.items():
        out.setdefault(mod, set()).add(d)
    for k in (snap.get("distributions") or {}):
        out.setdefault(k.replace("-", "_"), set()).add(k)
    try:
        from importlib import metadata as md
        for mod, dists in md.packages_distributions().items():
            for d in dists:
                out.setdefault(mod, set()).add(canonical(d))
    except Exception:
        pass
    return out


@dataclass
class Census:
    undeclared: Dict[str, List[str]]               # module: files (imported, no declaring distribution)
    unused: List[str]                              # declared distributions no module imports
    unmapped: List[str]                            # imported modules no distribution is known to provide
    research_only: Dict[str, List[str]] = field(default_factory=dict)  # CL-1654: module: research-gate files


#: Standard-library module -> the distribution it loads as DATA, never by an
#: `import` the census could see (CL-734). `zoneinfo`: "If no system time zone
#: data is available, the library will fall back to using the first-party
#: tzdata package available on PyPI" (the zoneinfo module's own documentation,
#: primary source); Windows ships no system database, so on this estate's
#: platform tzdata IS the time-zone rules every session open, cutoff and DST
#: boundary is computed from. A use of the module requires the distribution
#: declared, and so locked. A new entry needs the module's own documentation
#: cited beside it.
IMPLIED_DISTS = {"zoneinfo": "tzdata"}


def implied_uses(root, roots: Sequence[str] = CENSUS_ROOTS) -> Dict[str, Set[str]]:
    """{stdlib module in IMPLIED_DISTS: files importing it} under the code
    roots — the uses `imported_modules` skips as standard library."""
    root = Path(root)
    out: Dict[str, Set[str]] = {}
    for r in roots:
        for dp, dn, fn in os.walk(root / r):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for f in fn:
                if not f.endswith(".py"):
                    continue
                p = Path(dp) / f
                try:
                    tree = ast.parse(p.read_text(encoding="utf-8"))
                except (SyntaxError, UnicodeDecodeError, OSError):
                    continue
                for n in ast.walk(tree):
                    if isinstance(n, ast.Import):
                        mods = [a.name for a in n.names]
                    elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                        mods = [n.module]
                    else:
                        continue
                    for m in mods:
                        t = m.split(".")[0]
                        if t in IMPLIED_DISTS:
                            out.setdefault(t, set()).add(p.relative_to(root).as_posix())
    return out


def declaration_census(root, snap: dict, *, roots: Sequence[str] = CENSUS_ROOTS) -> Census:
    imp = imported_modules(root, roots)
    md_ = module_dists(snap)
    # CL-734: a stdlib module that loads a distribution as data counts as
    # importing that distribution
    for mod, files in implied_uses(root, roots).items():
        imp.setdefault(mod, set()).update(files)
        md_[mod] = {IMPLIED_DISTS[mod]}
    decl = {d for names in declared(root).values() for d in names}
    research = set(read_requirements(Path(root) / RESEARCH_REQUIREMENTS))
    undeclared: Dict[str, List[str]] = {}
    research_only: Dict[str, List[str]] = {}
    unmapped: List[str] = []
    used: Set[str] = set()
    for mod, files in sorted(imp.items()):
        dists = md_.get(mod)
        if not dists:
            unmapped.append(mod)
            continue
        used |= dists
        if dists & decl:
            continue
        if dists & research:
            # CL-1654: covered for research gates only; every other importer
            # is still undeclared, named by file
            gate = sorted(f for f in files if f.split("/", 1)[0] in RESEARCH_ROOTS)
            other = sorted(f for f in files if f.split("/", 1)[0] not in RESEARCH_ROOTS)
            if gate:
                research_only[mod] = gate
            if other:
                undeclared[mod] = other
            continue
        undeclared[mod] = sorted(files)
    return Census(undeclared, sorted(decl - used - PLUGINS), sorted(unmapped), research_only)


#: Declared distributions no `import` names because they load as plugins:
#: pytest-xdist is reached by `-n` (tools/release.py SUITE_ARGV). A priori.
PLUGINS = frozenset({"pytest-xdist"})


# --------------------------------------------------------------- the marker (CL-385, R-CL385-1 part C)
#: PEP 668 / the PyPA "Externally Managed Environments" spec: a file of this
#: name in the interpreter's stdlib directory makes pip refuse to install,
#: upgrade or uninstall into the base environment AND its user site, unless
#: the act is named. Measured on a throwaway copy of the loop interpreter with
#: pip 26.0.1 (research/R-CL385-release-interpreter-isolation.md section 4.2,
#: E1 to E10). It is a GUARD against the ordinary act, not a lock: the four
#: bypasses below install anyway, and the message names each, so taking one is
#: a choice made knowingly. F108 still detects what any of them changes.
MARKER_NAME = "EXTERNALLY-MANAGED"
MARKED, STALE, UNMARKED, VENV = "MARKED", "STALE", "UNMARKED", "VENV"
MARKER_LINES = (
    "AMOS: this interpreter runs the standing loops. Do not install, upgrade or remove packages",
    "here (CL-385, R-CL385-1, ruled by Hussain, ledger f86869d0).",
    "To change what the loops run on: edit requirements.txt, run",
    "`py -3.14 tools/environment.py lock --write`, commit, and build a release with",
    "`py -3.14 tools/release.py build`.",
    "For a test or a tool of your own: `py -3.14 -m venv <dir>` and install into that.",
    "Not prevented, and each is a deliberate act that F108 reports at the next adopt or night:",
    "--break-system-packages, PIP_BREAK_SYSTEM_PACKAGES=1, --target, --prefix.",
)


def marker_text() -> str:
    """The marker file's text: pip reads the `Error` key of the
    `[externally-managed]` section (configparser; continuation lines indented)."""
    return "[externally-managed]\nError=" + "\n  ".join(MARKER_LINES) + "\n"


@dataclass
class MarkerReading:
    status: str
    path: Optional[Path] = None


def marker_reading(stdlib, *, in_venv: bool = False) -> MarkerReading:
    """MARKED (the file holds exactly `marker_text()`), STALE (a marker with
    other text: someone else's, or an older estate message), UNMARKED (no
    file: any pip writes this interpreter) or VENV (a virtual environment,
    which the spec exempts; never read as a missing barrier)."""
    if in_venv:
        return MarkerReading(VENV)
    p = Path(stdlib) / MARKER_NAME
    try:
        text = p.read_text(encoding="utf-8")
    except FileNotFoundError:
        return MarkerReading(UNMARKED, p)
    return MarkerReading(MARKED if text.replace("\r\n", "\n") == marker_text() else STALE, p)


def stdlib_of(python: str) -> Tuple[Path, bool]:
    """(the stdlib directory pip looks in, whether it is a venv), asked of
    the TARGET interpreter itself, the way pip asks it."""
    code = ("import json,sys,sysconfig;print(json.dumps([sysconfig.get_path('stdlib'),"
            "sys.prefix!=sys.base_prefix]))")
    r = subprocess.run([python, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise EnvironmentUnreadable(r.stderr.strip()[-300:])
    s, v = json.loads(r.stdout)
    return Path(s), bool(v)


def write_marker(stdlib) -> Path:
    """Write the marker into `stdlib` (crash-safe replace). Reversible by
    deleting the one file."""
    from adaptive_apex.runtime.durable_replace import write_texts
    p = Path(stdlib) / MARKER_NAME
    write_texts([(str(p), marker_text())], newline="\n")
    return p
