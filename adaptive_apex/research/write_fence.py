"""A WRITE FENCE for a harness that runs production code on planted inputs:
while armed, every Python-level write outside a declared allowlist of roots is
REFUSED at its site and RECORDED — CL-85 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `loop_sandbox.redirect_loop_paths`
(I06, 2026-10-03) moves every path the LOOP MODULE binds into a scratch
folder, and it works: a planted `judge_survivor` traced end to end through
every door to PASSED made 18 writes, all inside the scratch (measured
2026-10-09, `scripts/mc_f22_harness_hygiene.py`, arm TRACE). But it is a
DENYLIST BY NAME — it can only move what the loop module's namespace holds.
A path any OTHER module binds, or builds inside a function, is written live
and nothing says so; the harness then contaminates the store it measures,
which is CL-85's mechanism, with no record. Nothing proved a planted run
hermetic; the sandbox's own docstring says "a path the loop builds inside a
function from a literal ... is not seen".

**WHAT THIS DOES.** `arm(roots)` installs, once per process, a PEP 578 audit
hook that refuses — raises `PermissionError` at the write site — every
write-capable `open`, `os.rename`/`os.replace` destination, `os.remove`,
`os.rmdir`, `os.mkdir`, `os.truncate` and `shutil` copy/move/rmtree target
outside the allowed roots, and records it. Default-deny: Saltzer & Schroeder's
fail-safe defaults (A, 1975), "base access decisions on permission rather
than exclusion". A refusal the code under test SWALLOWS (the loop wraps its
live regime-lag write in `except Exception: pass`) is still on the record, so
`disarm()` returns every refusal and the harness marks that verdict
non-hermetic. Planted on the real judge: a leak from a non-loop module, a
leak swallowed by a bare except, and an `os.replace` into the live tree were
each refused and recorded with no live file created; the honest run was
refused nothing and its verdict did not move.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It covers every module, not
the one CL-85 named; it records the refused path and event; it counts the
child processes it cannot see; and any harness can arm it.

**THE CONTRARY SOURCE, CARRIED AS LIMITS.** PEP 578 (A, normative) states
audit hooks are NOT a sandbox: C code that writes without raising an event,
`ctypes`, and CHILD PROCESSES are not mediated. So `subprocesses` is counted
and returned — a run that launched one cannot claim hermeticity for it — and
the fence is a tripwire on Python-level writes, never a security boundary.
PolDet (Gyori et al., ISSTA 2015, A) found 194 of 324 flagged polluting tests
relevant: a refusal is a LEAD to read, not a confirmed defect.

**ONE NAMED EXEMPTION.** A `.pyc` written into a `__pycache__` folder is the
interpreter caching bytecode for a changed module, not estate state; CPython
ignores a failed cache write, but refusing it would put a false lead on the
record of every run after any code change. It is allowed and counted.

**OPT-IN COORDINATION (CL-233, F22 third fold, 2026-10-16).** A harness that
reads the LIVE market cache through `locked_append.pair_lock` makes two
writes the default refuses: it opens the cache file's `.rwlock` sidecar in
`a+b` mode (an advisory lock: content-free, and inside a folder the estate
rules disposable) and calls `os.mkdir` on the cache folder, which already
exists (`os.makedirs(exist_ok=True)`, a no-op). Measured on the weekly
counterfactual worker: refusing them read 12 of 12 sampled cells as
`no_data`, so the fence, armed strictly, destroyed the measurement it was
guarding. `arm(roots, coordination=True)` allows exactly those two shapes
and COUNTS them; nothing else is relaxed, and the strict default every other
harness arms (the no-op gate's I5 reads `hermetic` from it) is unchanged.

**ONE FOLDER, MANY SPELLINGS (CL-417, F22, 2026-10-28).** A root was read by
its spelling only, so every spelling Windows routes through the SMB
redirector (an admin share by any host name, `\\\\?\\UNC`, `GLOBALROOT\\Device\\
Mup`, a mapped drive) of a folder INSIDE a root was refused: 7 of 13
spellings of one folder, measured, and a permanent false red in the sealed
lane, while `suite_store_guard` (CL-392) read the same folder by identity. A
write the spellings refuse is now re-spelt under its root by folder identity
(`_respelt`), confirmed by the root's name and its parent's identity
(`_same_place`), and re-read by the ordinary rule, so a junction on the way
out is still refused; it is counted under `identity`. Graded against
Windows' own answer by `scripts/mc_cl417_fence_identity.py`;
`research/R-CL417-fence-identity.md` carries the sources and the limits.

`pool_witness` (CL-88) guards ONE file — the live trial pool — by identity in
the re-judge workers; this is its allowlist complement and reuses its
write-mode test. Both hooks can be installed in one process; each is
irremovable once added (PEP 578), so this one is armed and disarmed by state.
Determinism: no clock, no randomness.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Dict, Iterable, List, Tuple

from adaptive_apex.research.pool_witness import _allowed_child, _argv, _writes

_LOCK = threading.Lock()
_STATE: Dict[str, object] = {
    "installed": False, "armed": False, "roots": (),
    "refused": [], "allowed": 0, "bytecode": 0,
    "read_only_children": 0, "unmediated": [],
    "coordination": False, "coordinated": 0, "identity": 0,
}

_DEVICES = {os.path.normcase(os.devnull), os.path.normcase("\\\\.\\nul")}


_LITERAL = "\\\\?\\"          # Win32's long-path prefix: the rest is NOT normalised
_DEVICE = "\\\\.\\"           # the device prefix: the rest IS normalised


def _unprefix(p: str, prefix: str = _LITERAL) -> str:
    """CL-391 (F22, 2026-10-26): `p` without its Win32 prefix, but ONLY when
    the two spellings name one file; otherwise `p` unchanged.

    The fence compared a prefixed target against unprefixed roots, so a write
    inside a root read outside it (prod-18's sealed runner: pytest's own tmp
    lock). A blind strip is not the fix. Win32 passes the rest of a `\\\\?\\`
    path to the file system LITERALLY (Microsoft, "Naming Files, Paths, and
    Namespaces"): `root.` is another folder and `..` is an error, while
    `os.path.abspath` normalises both away (measured, CPython 3.14), so
    `\\\\?\\C:\\root.\\x` stripped would read inside `C:\\root` and write
    outside it. The stripped form is accepted only when it is already in
    Win32's normal form (`abspath` returns it unchanged), because then the
    normalisation the unprefixed spelling undergoes changes nothing. Only the
    drive (`X:\\`) and `UNC\\` forms are stripped; a volume GUID, GLOBALROOT
    or a device name (`\\\\.\\nul`) keeps its prefix, which reads outside
    every root and is refused, the safe direction."""
    if os.name != "nt" or not p.startswith(prefix):
        return p
    rest = p[4:]
    if rest[:4].upper() == "UNC\\":
        cand = "\\\\" + rest[4:]
    elif len(rest) >= 3 and rest[0].isalpha() and rest[1:3] == ":\\":
        cand = rest
    else:
        return p
    return cand if os.path.abspath(cand) == cand else p


def _exact(p: str) -> bool:
    """A prefixed spelling with no `.`, `..` or empty component and no forward
    slash: its components are the folders Win32 walks, one by one."""
    rest = p[4:]
    return "/" not in rest and not any(c in ("", ".", "..") for c in rest.split("\\")[1:])


def _literal(p: str) -> str:
    """A long-path-prefixed spelling NOT in normal form, read as Win32 opens
    it: the parent resolved by the file system itself (`realpath` on the
    prefixed parent is the final path of the folder Win32 reaches, junctions
    included), the last name kept as written (`name ` and `name.` are names
    there). A `.`, `..` or empty component, or a forward slash, is not
    resolved at all: Win32 refuses such a path (measured), and reading it
    lexically would name a file it never opens."""
    if not _exact(p):
        return os.path.normcase(p)
    parent, name = os.path.split(p)
    try:
        parent = _unprefix(os.path.realpath(parent, strict=True))
    except OSError:
        pass
    return os.path.normcase(os.path.join(parent, name))


def _norm(path) -> str:
    """Absolute, case-normalised, with the PARENT's links resolved (the file
    itself may not exist yet). A long-path-prefixed spelling is read as the
    file Win32 will open (CL-391): stripped when it names the same file
    (`_unprefix`), else read literally (`_literal`), because normalising it
    would name a file Win32 does not open."""
    p = os.fsdecode(os.fspath(path))
    if os.name == "nt" and p.startswith(_LITERAL):
        q = _unprefix(p)
        if q == p:
            return _literal(p)
        p = q
    parent, name = os.path.split(os.path.abspath(p))
    try:
        parent = os.path.realpath(parent)
    except OSError:
        pass
    # `abspath` and `realpath` return the prefix for a `//?/` input and may
    # for a long path; their output is normalised, so stripping it is exact
    out = _unprefix(_unprefix(os.path.join(parent, name)), _DEVICE)
    return os.path.normcase(out)


def _inside(p: str, roots: Tuple[str, ...]) -> bool:
    if os.name == "nt" and p.startswith(_LITERAL):
        # a literal target (CL-391) is compared with each root's literal
        # spelling, and only when it has no `.`/`..` left (`_exact`), so a
        # prefix match is a containment; any other is outside every root
        if not _exact(p):
            return False
        roots = tuple(r if r.startswith(_LITERAL) else
                      _LITERAL + "unc\\" + r[2:] if r.startswith("\\\\") else _LITERAL + r
                      for r in roots)
    return any(p == r or p.startswith(r.rstrip(os.sep) + os.sep) for r in roots)


def _identity(path):
    """(volume, file id) of an EXISTING folder, following junctions; None when
    it cannot be read or the file system reports no id (`st_ino` 0)."""
    try:
        s = os.stat(path)
    except (OSError, ValueError):
        return None
    return (s.st_dev, s.st_ino) if s.st_ino else None


def _same_place(d: str, root: str, ident) -> bool:
    """A folder whose identity equals a root's is taken for that root only
    when two independent readings agree as well: it carries the root's own
    NAME, and its parent has the root's parent's identity, which differs from
    its own. One id comparison alone is not trusted (a constant or colliding
    id, e.g. a sibling, would pass it); a false match now needs a same-named
    folder under a parent of the same id, i.e. the root itself. A root with
    no parent (a drive or a share's top) needs the name only."""
    if os.path.normcase(os.path.basename(d)) != os.path.normcase(os.path.basename(root)):
        return False
    up_r = os.path.dirname(root)
    if up_r == root:
        return True
    pu = _identity(up_r)
    return pu is not None and pu != ident and _identity(os.path.dirname(d)) == pu


def _respelt(p: str, roots: Tuple[str, ...]):
    """CL-417 (F22, 2026-10-28): `p` re-spelt under the allowed root it lies
    in, found by the IDENTITY of the folders it passes through, or None.

    The fence compared spellings only, so every spelling Windows routes
    through the SMB redirector (`\\\\localhost\\c$\\...` by any host name,
    `\\\\?\\UNC\\...`, `GLOBALROOT\\Device\\Mup`, a mapped drive) read outside
    a root it was inside: `realpath` returns the redirector's own spelling,
    which no string rule maps to the drive (`GetFinalPathNameByHandle`).
    `suite_store_guard._by_identity` (CL-392) already reads one folder by its
    identity, so the two owners disagreed about what one file is.

    Walks up from the write's folder (already `realpath`-resolved by `_norm`)
    to the first folder whose identity is a root's. An identity match alone
    is NOT trusted, because Windows file ids can be zero or unstable on some
    file systems (bpo-33935, bpo-40095), so a false match must not open the
    fence: `_same_place` also requires the root's name and its parent's
    identity. The target is re-spelt as that root's own spelling plus the walked
    tail. That folder must have the write's folder's identity, and the
    re-spelt path is then read by `_norm` and `_inside` exactly as a plain
    write is, so a junction on the tail is resolved locally and a write
    landing outside is still refused. Called only on the refusal path; a
    write the spellings already allow never reaches it."""
    if os.name == "nt" and p.startswith(_LITERAL) and not _exact(p):
        return None
    parent, name = os.path.split(p)
    here = _identity(parent)
    if here is None:
        return None
    ids: Dict[tuple, str] = {}
    for r in roots:
        i = _identity(r)
        if i is not None:
            ids.setdefault(i, r)
    d, tail, i = parent, [], here
    for _ in range(64):
        if i is not None and i in ids:
            if not _same_place(d, ids[i], i):
                return None
            folder = os.path.join(ids[i], *reversed(tail))
            if _identity(folder) != here:
                return None
            q = _norm(os.path.join(folder, name))
            return q if _inside(q, roots) else None
        up, leaf = os.path.split(d)
        if up == d or not leaf:
            return None
        tail.append(leaf)
        d, i = up, _identity(up)
    return None


def _target(event: str, args) -> object:
    if event == "open":
        path, mode, flags = (tuple(args) + (None, None, None))[:3]
        if path is None or isinstance(path, int) or not _writes(mode, flags):
            return None
        return path
    if event in ("os.rename", "os.replace", "shutil.copyfile", "shutil.move",
                 "shutil.copytree"):
        return args[1]
    if event in ("os.remove", "os.rmdir", "os.mkdir", "os.truncate",
                 "shutil.rmtree"):
        return args[0]
    return None


_PYC_TMP = __import__("re").compile(r"\.pyc\.\d+$")


def _bytecode_write(event: str, p: str) -> bool:
    """The module docstring's ONE NAMED EXEMPTION, as CPython actually writes
    it (CL-289, F22 third fold, 2026-10-16). `importlib._bootstrap_external`
    `_write_atomic` opens `<name>.pyc.<id(path)>` with O_EXCL|O_CREAT and
    os.replace's it onto the `.pyc`, and `SourceFileLoader.set_data` calls
    `_os.mkdir` for a missing `__pycache__`. The exemption used to test only
    the final `.pyc` name, so the first fenced import of any changed module
    was recorded as a refused write and every harness read non-hermetic on
    the first run after a code change (measured: the no-op gate in a fresh
    worktree, I5 RED on `...freshness.cpython-314.pyc.<id>`). It now covers
    all three shapes, in both modes, counted under `bytecode`; it was briefly
    a coordination-only allowance (CL-290) and is now this one rule."""
    if os.path.basename(p) == "__pycache__":
        return event == "os.mkdir"
    if os.path.basename(os.path.dirname(p)) != "__pycache__":
        return False
    return p.endswith(".pyc") or bool(_PYC_TMP.search(p))


def _coordination_write(event: str, args, p: str) -> bool:
    """CL-233: a pair-lock sidecar opened for locking, or a mkdir of a folder
    that already exists. Neither changes estate content. (The interpreter's
    bytecode write was allowed here for CL-290 and is now `_bytecode_write`,
    in both modes - CL-289.)"""
    if event == "open":
        mode = (tuple(args) + (None, None))[1]
        # the audit event carries FileIO's normalised mode: `open(p, "a+b")`
        # arrives as "a+" (measured, CPython 3.14)
        return p.endswith(".rwlock") and str(mode or "") in ("a+", "a+b", "ab+")
    if event == "os.mkdir":
        return os.path.isdir(p)
    return False


#: CL-660 (F106, 2026-11-11): `tempfile` audits each candidate name BEFORE its
#: mkdir or open, and outside the loop that, on Windows, reads a PermissionError
#: as a name collision and retries up to TMP_MAX (2147483647 there, measured on
#: CPython 3.14). A refusal raised at the `os.mkdir` or `os.open` inside that
#: loop therefore never ended the call: a fenced `mkdtemp` or `mkstemp` outside
#: the roots hung. The name is judged here instead, by the ordinary rule; an
#: allowed name is not counted, because the write that follows it is.
_TEMPFILE_EVENTS = ("tempfile.mkdtemp", "tempfile.mkstemp")


def _tempfile_name(event: str, args) -> None:
    try:
        p = _norm(args[0])
    except (TypeError, ValueError, IndexError):
        return
    roots = _STATE["roots"]
    if p in _DEVICES or _inside(p, roots) or _respelt(p, roots) is not None:
        return
    with _LOCK:
        _STATE["refused"].append((event, p))
    raise PermissionError(f"write fence (CL-85): {event} outside the allowed "
                          f"roots refused: {p}")


def _hook(event: str, args) -> None:
    if not _STATE["armed"]:
        return
    if event in _TEMPFILE_EVENTS:
        _tempfile_name(event, args)
        return
    if event == "subprocess.Popen":
        # A child is NOT mediated (PEP 578). One on `pool_witness`'s measured
        # read-only list (`git rev-parse`, which the judge stamps its code
        # hash with) is counted; any other voids the hermetic claim by argv.
        argv = args[1] if len(args) > 1 else args[0]
        with _LOCK:
            if _allowed_child(argv):
                _STATE["read_only_children"] += 1
            else:
                try:
                    _STATE["unmediated"].append(" ".join(_argv(argv))[:200])
                except (TypeError, ValueError):
                    _STATE["unmediated"].append(repr(argv)[:200])
        return
    target = _target(event, args)
    if target is None or isinstance(target, int):
        return
    try:
        p = _norm(target)
    except (TypeError, ValueError):
        return
    if p in _DEVICES or _inside(p, _STATE["roots"]):
        _STATE["allowed"] += 1
        return
    if _bytecode_write(event, p):
        _STATE["bytecode"] += 1
        return
    if _STATE["coordination"] and _coordination_write(event, args, p):
        with _LOCK:
            _STATE["coordinated"] += 1
        return
    if _respelt(p, _STATE["roots"]) is not None:
        with _LOCK:
            _STATE["allowed"] += 1
            _STATE["identity"] += 1
        return
    with _LOCK:
        _STATE["refused"].append((event, p))
    raise PermissionError(f"write fence (CL-85): {event} outside the allowed "
                          f"roots refused: {p}")


def arm(roots: Iterable, coordination: bool = False) -> None:
    """Refuse every write outside `roots` until `disarm()`. Resets the
    record. The hook is installed once per process and stays.
    `coordination=True` (CL-233) also allows, and counts, a pair-lock
    sidecar and a mkdir of an existing folder; the default refuses both."""
    roots = tuple(_norm(r) for r in roots)
    if not roots:
        raise ValueError("a write fence needs at least one allowed root")
    with _LOCK:
        if not _STATE["installed"]:
            sys.addaudithook(_hook)
            _STATE["installed"] = True
        _STATE.update(roots=roots, refused=[], allowed=0, bytecode=0,
                      read_only_children=0, unmediated=[], armed=True,
                      coordination=bool(coordination), coordinated=0,
                      identity=0)


def disarm() -> Dict[str, object]:
    """Stop refusing and return the record: `refused` [(event, path)],
    `unmediated` [argv of each child not on the read-only list], counts of
    `allowed` writes, `bytecode` cache writes, `coordinated` lock and
    no-op mkdir events (CL-233; 0 unless armed with coordination),
    `identity` writes allowed only once re-spelt under their root by folder
    identity (CL-417; also counted in `allowed`), `read_only_children`, and
    `hermetic` — True only when nothing was refused AND no unmediated child
    ran."""
    with _LOCK:
        _STATE["armed"] = False
        refused: List[Tuple[str, str]] = list(_STATE["refused"])
        unmediated: List[str] = list(_STATE["unmediated"])
        return {"refused": refused, "unmediated": unmediated,
                "allowed": _STATE["allowed"], "bytecode": _STATE["bytecode"],
                "read_only_children": _STATE["read_only_children"],
                "coordinated": _STATE["coordinated"],
                "identity": _STATE["identity"],
                "hermetic": not refused and not unmediated}


def armed() -> bool:
    return bool(_STATE["armed"])
