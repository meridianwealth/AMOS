"""SCRATCH SWEEP — what harness scratch sits in the system temp folder, and
(only on the operator's word) remove it. CL-664 (F161).

    py -3.14 tools/scratch_sweep.py                       # report by prefix, writes nothing
    py -3.14 tools/scratch_sweep.py --dead-roots          # also sweep dead-owner roots (ag-, as-)
    py -3.14 tools/scratch_sweep.py --apply --older-than-hours 24 --prefix mc-hc- [--prefix ...]

Since CL-664 a gate run (release_gates) and a pytest session (conftest) make
their scratch under one owned root and remove it, so NEW litter stops at those
two doors. The folders made before, and by anything run outside them (a gate run
by hand from a shell), stay until removed here.

`--apply` deletes only folders whose names start with a named `--prefix`, whose
mtime is older than `--older-than-hours`, and which carry no owner record of a
live process. It is the operator's act: the report is the default, and nothing
is removed without both flags. A folder this account cannot read (made by an
elevated task) is counted as UNREADABLE and left.

CL-1041 (F267): every report also lists the FOREIGN entries, at the top of the
temp folder and inside pytest's `pytest-of-<user>`, that this account cannot
open, with when each was made and who owns it. One whose owner this account
cannot even ask is PRIVILEGED: no ordinary session can name its maker or remove
it, and its removal is the operator's elevated act. The report removes nothing.
"""

from __future__ import annotations

import argparse
import collections
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance import scratch  # noqa: E402

_SUFFIX = re.compile(r"^(.*[-_])[a-z0-9_]{8}$")


def prefix_of(name: str) -> str:
    m = _SUFFIX.match(name)
    return m.group(1) if m else "(other)"


def report(base: Path) -> dict:
    by = collections.Counter()
    newest = {}
    for e in os.scandir(base):
        if not e.is_dir(follow_symlinks=False):
            continue
        p = prefix_of(e.name)
        by[p] += 1
        try:
            newest[p] = max(newest.get(p, 0.0), e.stat(follow_symlinks=False).st_mtime)
        except OSError:
            pass
    return {"base": str(base), "folders": sum(by.values()),
            "by_prefix": [{"prefix": p, "n": n,
                           "newest": time.strftime("%Y-%m-%d %H:%M", time.localtime(newest.get(p, 0)))}
                          for p, n in by.most_common()]}


def apply(base: Path, prefixes, older_than_hours: float, now: float) -> dict:
    cutoff = now - older_than_hours * 3600
    out = {"removed": 0, "kept_young": 0, "kept_live": 0, "unreadable": 0, "left": 0}
    for e in os.scandir(base):
        if not e.is_dir(follow_symlinks=False) or not e.name.startswith(tuple(prefixes)):
            continue
        try:
            if e.stat(follow_symlinks=False).st_mtime > cutoff:
                out["kept_young"] += 1
                continue
            os.listdir(e.path)
        except PermissionError:
            out["unreadable"] += 1
            continue
        except OSError:
            continue
        rec = scratch.owner(e.path)
        if rec is not None and scratch._alive(rec) is not False:
            out["kept_live"] += 1
            continue
        left = scratch.remove_tree(e.path)
        out["left" if left else "removed"] += 1
    return out


#: CL-1041 (F267): the classes a FOREIGN entry falls into, by what the owner query returns.
#: PRIVILEGED: this account can neither read the entry nor ask who owns it. On this estate that is the
#: signature of a process of a higher integrity or another principal (measured 2026-12-03 on the four
#: pytest-of-info entries of 2026-11-29 04:26-04:27: listing, readlink and the owner query all refused
#: with WinError 5, while the readable siblings answered ADAPTIVE_APEX\\info). LOCKED: the entry is
#: unreadable but its owner answers, so the owner (who can always rewrite the DACL) can remove it.
PRIVILEGED = "privileged"
LOCKED = "locked"


def owner_of(path: str):
    """The account that owns `path`, as (name, None), or (None, error code) when the query is refused.

    Windows only reads the owner through the security descriptor, which needs READ_CONTROL on the
    object; an entry made under an elevated token with Python's owner-only 0o700 mode refuses it. Off
    Windows the owner is the stat uid, which needs no access to the entry itself."""
    if os.name != "nt":
        try:
            import pwd
            return pwd.getpwuid(os.lstat(path).st_uid).pw_name, None
        except (OSError, KeyError) as e:
            return None, getattr(e, "errno", None) or str(e)
    import ctypes
    import ctypes.wintypes as w
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    get = adv.GetNamedSecurityInfoW
    get.argtypes = [w.LPCWSTR, ctypes.c_int, w.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    get.restype = w.DWORD
    sid, sd = ctypes.c_void_p(), ctypes.c_void_p()
    # SE_FILE_OBJECT = 1, OWNER_SECURITY_INFORMATION = 1
    rc = get(str(path), 1, 1, ctypes.byref(sid), None, None, None, ctypes.byref(sd))
    if rc:
        return None, int(rc)
    try:
        name, dom = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
        nl, dl, use = w.DWORD(256), w.DWORD(256), w.DWORD()
        if not adv.LookupAccountSidW(None, sid, name, ctypes.byref(nl), dom, ctypes.byref(dl), ctypes.byref(use)):
            return None, ctypes.get_last_error()
        return (dom.value + "\\" + name.value) if dom.value else name.value, None
    finally:
        ctypes.WinDLL("kernel32").LocalFree(sd)


def _refused(path: str, is_link: bool) -> bool:
    """True when this account is DENIED the entry: a link whose target it cannot read, or a folder it
    cannot list. Files are not judged: a file another process holds open refuses with the same
    exception (a sharing violation, not a foreign owner), which the 2026-12-03 live run showed as a
    false LOCKED on every busy .tmp file. Only access-denied counts (WinError 5, or EACCES off Windows)."""
    try:
        if is_link:
            os.readlink(path)
        elif os.path.isdir(path):
            os.listdir(path)
        else:
            return False
        return False
    except PermissionError as e:
        w = getattr(e, "winerror", None)
        return w == 5 if w is not None else True
    except OSError:
        return False


def pytest_root(base: Path) -> Path:
    """pytest's own per-user folder under `base` (`_pytest/tmpdir.py`: `pytest-of-<getuser()>`)."""
    import getpass
    try:
        user = getpass.getuser()
    except Exception:
        user = "unknown"
    return Path(base) / f"pytest-of-{re.sub(r'[^0-9A-Za-z_.-]', '_', user) or 'unknown'}"


def foreign_entries(base: Path, *, refused=_refused, owner=owner_of) -> list:
    """Every entry this account cannot open, at the top of `base` and one level into pytest's
    per-user folder, each with its kind, its mtime, its owner or the refusal, and its class.

    Reads only; removes nothing. The removal of a PRIVILEGED entry is an act at the privilege that
    made it, which is the operator's (CL-1041); this names the entry, when it was made, and that no
    ordinary session can say who made it. `refused` and `owner` are seams for the planted tests."""
    out = []
    roots = [Path(base)]
    pr = pytest_root(base)
    if pr.is_dir():
        roots.append(pr)
    for root in roots:
        try:
            it = list(os.scandir(root))
        except OSError:
            continue
        for e in it:
            if root == Path(base) and e.path == str(pr):
                continue
            try:
                link = e.is_symlink()
            except OSError:
                link = False
            if not refused(e.path, link):
                continue
            try:
                made = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(e.stat(follow_symlinks=False).st_mtime))
            except OSError:
                made = None
            who, err = owner(e.path)
            out.append({"path": e.path, "kind": "link" if link else ("dir" if e.is_dir(follow_symlinks=False) else "file"),
                        "made": made, "owner": who, "owner_refused": err,
                        "class": LOCKED if who else PRIVILEGED})
    out.sort(key=lambda r: (r["made"] or "", r["path"]))
    return out


def foreign_lines(rows: list, *, each: int = 20) -> list:
    """The report's lines for `foreign_entries`: up to `each` entries one per line, the rest grouped by
    class and name prefix with their count and first and last made time; then what the operator may
    do. Grouped because the first live run found 13,521 of them (2026-12-03)."""
    if not rows:
        return ["FOREIGN: none (every entry here opens for this account)"]
    lines = [f"FOREIGN: {len(rows)} entr{'y' if len(rows) == 1 else 'ies'} this account cannot open"]
    if len(rows) <= each:
        for r in rows:
            who = r["owner"] or f"owner query refused (error {r['owner_refused']})"
            lines.append(f"  {r['class'].upper():10s} {r['kind']:4s} made {r['made']}  {who}  {r['path']}")
    else:
        groups = collections.defaultdict(list)
        for r in rows:
            groups[(r["class"], os.path.basename(os.path.dirname(r["path"])), prefix_of(os.path.basename(r["path"])))].append(r)
        for (klass, parent, pfx), rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            made = sorted(r["made"] or "" for r in rs)
            lines.append(f"  {klass.upper():10s} {len(rs):7d}  {parent}\\{pfx:28s} made {made[0]} .. {made[-1]}")
        hours = collections.Counter(int(r["made"][11:13]) for r in rows if r["class"] == PRIVILEGED and r["made"])
        if hours:
            lines.append("  PRIVILEGED by hour made: " + " ".join(f"{h:02d}h:{n}" for h, n in sorted(hours.items())))
    priv = [r for r in rows if r["class"] == PRIVILEGED]
    if priv:
        lines.append(f"  {len(priv)} PRIVILEGED: made by a process this account cannot name, holding a privilege it "
                     f"lacks; no session can remove them. Removing them is the operator's act, from an elevated "
                     f"shell; the made times are the window to look for that process in.")
    return lines


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default=None)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--dead-roots", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--prefix", action="append", default=[])
    ap.add_argument("--older-than-hours", type=float, default=None)
    a = ap.parse_args(argv)
    base = Path(a.base) if a.base else Path(tempfile.gettempdir())
    r = report(base)
    print(f"{r['folders']} folders under {r['base']}")
    for row in r["by_prefix"][:a.top]:
        print(f"  {row['n']:8d}  {row['prefix']:30s} newest {row['newest']}")
    for line in foreign_lines(foreign_entries(base)):
        print(line)
    if a.dead_roots:
        for pfx in (scratch.GATE_PREFIX, scratch.SUITE_PREFIX):
            print(pfx, {k: len(v) for k, v in scratch.sweep(base, pfx).items()})
    if a.apply:
        if not a.prefix or a.older_than_hours is None:
            print("REFUSED: --apply needs at least one --prefix and --older-than-hours")
            return 2
        print(apply(base, a.prefix, a.older_than_hours, time.time()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
