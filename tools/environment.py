r"""ENVIRONMENT — what interpreter and packages the estate runs on, the lock
that pins them, and whether either has moved. F108 (CL-379).

    py -3.14 tools/environment.py snapshot [--python EXE] [--json]
    py -3.14 tools/environment.py lock     [--python EXE] [--write]
    py -3.14 tools/environment.py check    [--python EXE] [--release ID|PATH]
    py -3.14 tools/environment.py census
    py -3.14 tools/environment.py mark     [--python EXE] [--write]

  snapshot  the target interpreter's own account of itself: version, sites,
            every distribution in path order, shadowed copies.
  lock      the installed closure of the declared names at exact versions;
            prints the would-be `requirements.lock`, and with `--write`
            replaces it (commit it through the route — it is code). Run it
            after a DELIBERATE upgrade, never to make a check pass.
  check     the installed environment against the committed lock (HELD /
            BROKEN), and against the environment the current release (or
            `--release`) recorded at build (SAME / DRIFT / UNRECORDED).
            Exit 0 only when both hold.
  census    third-party imports no requirements file declares, and declared
            names nothing imports.
  mark      the PEP 668 marker (CL-385, R-CL385-1 part C): reads MARKED,
            STALE, UNMARKED or VENV for the target interpreter; `--write`
            writes the estate's marker into its stdlib directory, so pip
            refuses an install there and says why. Reversible by deleting
            the one file. `check` reports the marker too, and never fails on it.

`--python` defaults to the interpreter the release's own manager records
(the scheduled task's), else this one. Reads only and installs nothing,
except `lock --write` and `mark --write`, which each write one file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import environment as E     # noqa: E402
from adaptive_apex.governance import live_root as LR      # noqa: E402


def _roots(root: Path):
    return [n for names in E.declared(root).values() for n in names]


def _release_stamp(ref):
    live = LR.live_root()
    if ref:
        p = Path(ref)
        if not p.is_absolute() and not p.exists():
            p = LR.releases_dir(live) / ref
        return p.name, LR.stamp(p)
    cur = (LR.release_state(live) or {}).get("current")
    if not cur:
        return None, None
    return cur, LR.stamp(LR.releases_dir(live) / cur)


def _python(a):
    if a.python:
        return a.python
    return sys.executable


def cmd_snapshot(a) -> int:
    s = E.snapshot(_python(a))
    if a.json:
        print(json.dumps(s, indent=1, sort_keys=True))
        return 0
    it = s["interpreter"]
    print(f"{it['implementation']} {it['version']} at {it['executable']} "
          f"(venv {it['in_venv']}; user site {'on' if it['user_site_enabled'] else 'off'})")
    sites = {}
    for v in s["distributions"].values():
        sites[v["site"]] = sites.get(v["site"], 0) + 1
    print(f"  {len(s['distributions'])} distributions {sites}; shadowed {len(s['shadowed'])}; "
          f"nameless {len(s['nameless'])}")
    print(f"  interpreter digest {s['interpreter_digest'][:16]}  distributions digest "
          f"{s['distributions_digest'][:16]}")
    return 0


def cmd_lock(a) -> int:
    s = E.snapshot(_python(a))
    text = E.render_lock(s, _roots(REPO))
    if not a.write:
        sys.stdout.write(text)
        return 0
    from adaptive_apex.runtime.durable_replace import write_texts
    write_texts([(str(REPO / E.LOCK_NAME), text)], newline="\n")
    print(f"wrote {E.LOCK_NAME}: {sum(1 for l in text.splitlines() if l and not l.startswith('#'))} pins")
    return 0


def cmd_check(a) -> int:
    s = E.snapshot(_python(a))
    lock = E.read_lock(REPO / E.LOCK_NAME)
    lr = E.lock_reading(lock, s)
    print(f"LOCK {lr.status}: {lr.summary()}")
    rid, st = _release_stamp(a.release)
    if st is None:
        print("RELEASE: none current" if rid is None else f"RELEASE {rid}: no stamp")
        rr_ok = rid is None
    else:
        rr = E.compare(st.get("environment"), E.stamp_record(s), lock=lock)
        print(f"RELEASE {rid} {rr.status}: {rr.summary()}")
        rr_ok = rr.status == E.SAME
    try:
        stdlib, venv = E.stdlib_of(_python(a))
        mr = E.marker_reading(stdlib, in_venv=venv)
        print(f"MARKER {mr.status}: {mr.path or 'a virtual environment (exempt)'}")
    except E.EnvironmentUnreadable as e:
        print(f"MARKER UNREADABLE: {e}")
    return 0 if lr.status == E.HELD and rr_ok else 1


def cmd_census(a) -> int:
    s = E.snapshot(sys.executable)
    c = E.declaration_census(REPO, s)
    for mod, files in c.undeclared.items():
        print(f"UNDECLARED {mod}: {len(files)} file(s), e.g. {files[:3]}")
    print(f"DECLARED, IMPORTED BY NOTHING: {', '.join(c.unused) or 'none'}")
    print(f"UNMAPPED imports: {', '.join(c.unmapped) or 'none'}")
    return 0 if not c.undeclared else 1


def cmd_mark(a) -> int:
    stdlib, venv = E.stdlib_of(_python(a))
    mr = E.marker_reading(stdlib, in_venv=venv)
    if not a.write or mr.status in (E.MARKED, E.VENV):
        print(f"MARKER {mr.status}: {mr.path or 'a virtual environment (exempt)'}")
        return 0 if mr.status in (E.MARKED, E.VENV) else 1
    p = E.write_marker(stdlib)
    now = E.marker_reading(stdlib).status
    print(f"wrote {p} (was {mr.status}); reads {now}")
    return 0 if now == E.MARKED else 1


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("snapshot", cmd_snapshot), ("lock", cmd_lock), ("check", cmd_check),
                     ("census", cmd_census), ("mark", cmd_mark)):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        if name != "census":
            p.add_argument("--python")
    sub.choices["snapshot"].add_argument("--json", action="store_true")
    sub.choices["lock"].add_argument("--write", action="store_true")
    sub.choices["mark"].add_argument("--write", action="store_true")
    sub.choices["check"].add_argument("--release")
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
