"""CL-969 measurement (F199, session A1, 2026-11-29): how often, for how long, and in which
direction the committed family fix register `config/family_fixes.json` has been STALE against
git since it was born (63191c33).

Read-only. For every commit C on the live head's history at or after the register's birth that
touches the register or one of its three sources (run_specifications GRIDS, rule_library
CANDIDATES / ADMITTED_SCOPE, shape_family_map MAP_VERSION), it reads the register AS COMMITTED
AT C and what `tools/family_fixes.py` would derive from git AT C, and classifies each family
whose (fixed_on, commit) differ:

  NEW      the register does not carry the family: a replay reads FIX_UNKNOWN (fails closed)
  CHANGED  the register carries an OLDER fix: a replay counts bars between the two fixes as
           UNSEEN although the family was designed with them visible (fails OPEN: over-admits)
  GONE     the register carries a family git no longer has (harmless to a replay)

and the wall-clock span each stale state lasted (until the next commit at which it is gone).

    py -3.14 research/measure_cl969_register_staleness.py [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import tools.family_fixes as tf  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

BIRTH = "63191c33"
SOURCES = (tf.SPECS, tf.LIBRARY, tf.MAP)
REG = "config/family_fixes.json"


def git(*a) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True, check=True,
                          env=git_env.scrubbed(), encoding="utf-8").stdout


def show(sha, path):
    try:
        return git("show", f"{sha}:{path}")
    except subprocess.CalledProcessError:
        return None


def derive_at(sha: str, changes: dict) -> dict:
    """family -> (fixed_on, commit) as `tf.derive` would read it at `sha`: the last change at or
    before `sha` of each key CURRENT at `sha`, by the tool's own extractors."""
    lib_now = tf.library_values(show(sha, tf.LIBRARY) or "")
    specs_now = tf.specs_values(show(sha, tf.SPECS) or "")
    out = {}
    for f in set(specs_now) | set(lib_now):
        src = "lib" if f in lib_now else "specs"
        hit = changes[src].get(f)
        if hit:
            out[f] = hit
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    head = git("rev-parse", "HEAD").strip()
    order = [ln.split(" ", 1) for ln in git("log", "--reverse", "--format=%H %cI", head).splitlines()]
    pos = {s: i for i, (s, _) in enumerate(order)}
    birth = git("rev-parse", BIRTH).strip()
    touching = set(git("log", "--format=%H", f"{birth}^..{head}", "--", REG, *SOURCES).split())
    # every change of every key, in history order (the tool's own _walk, but kept per commit)
    hist = {"specs": {}, "lib": {}}
    running = {"specs": {}, "lib": {}}
    snaps = []
    for path, key, ext in ((tf.SPECS, "specs", tf.specs_values), (tf.LIBRARY, "lib", tf.library_values)):
        prev = {}
        for sha, when in tf._commits(path, REPO):
            vals = ext(show(sha, path) or "")
            for k, v in vals.items():
                if prev.get(k) != v:
                    hist[key].setdefault(k, []).append((pos.get(sha, -1), when, sha))
            prev = vals
    rows = []
    for sha, when in order:
        if sha not in touching or pos[sha] < pos[birth]:
            continue
        changes = {}
        for key in ("specs", "lib"):
            changes[key] = {}
            for k, evs in hist[key].items():
                past = [e for e in evs if 0 <= e[0] <= pos[sha]]
                if past:
                    changes[key][k] = (past[-1][1][:19] + "Z" if not past[-1][1].endswith("Z") else past[-1][1],
                                       past[-1][2])
        want = derive_at(sha, changes)
        raw = show(sha, REG)
        have = (json.loads(raw).get("families", {}) if raw else {})
        stale = []
        for f in sorted(set(want) | set(have)):
            a, b = have.get(f), want.get(f)
            if not a:
                stale.append((f, "NEW"))
            elif not b:
                stale.append((f, "GONE"))
            elif (a.get("commit") != b[1]):
                stale.append((f, "CHANGED"))
        rows.append({"commit": sha[:8], "at": when, "stale": stale})
    # spans: each (family, kind) from the first commit it appears to the first after where it is gone
    spans, open_ = [], {}
    for r in rows:
        cur = {tuple(s) for s in r["stale"]}
        for s in cur - set(open_):
            open_[s] = r
        for s in [s for s in open_ if s not in cur]:
            o = open_.pop(s)
            spans.append({"family": s[0], "kind": s[1], "from": o["at"], "from_commit": o["commit"],
                          "to": r["at"], "to_commit": r["commit"]})
    for s, o in open_.items():
        spans.append({"family": s[0], "kind": s[1], "from": o["at"], "from_commit": o["commit"],
                      "to": None, "to_commit": None})
    out = {"head": head[:8], "birth": birth[:8], "commits_read": len(rows), "spans": spans,
           "per_commit": rows}
    for s in spans:
        print(f"{s['kind']:8} {s['family']:28} {s['from']} ({s['from_commit']}) -> "
              f"{s['to'] or 'STILL STALE'} ({s['to_commit']})")
    print(f"commits read: {len(rows)}; spans: {len(spans)}; "
          f"CHANGED: {sum(1 for s in spans if s['kind'] == 'CHANGED')}; "
          f"NEW: {sum(1 for s in spans if s['kind'] == 'NEW')}")
    if args.json:
        from adaptive_apex.governance.gate_report import write_record
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        write_record(json.dumps(out, indent=1) + "\n", args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
