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
