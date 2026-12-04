"""CL-1072 step 1 measurement: how the evidence branch moves, per data area.

Read-only over the live tree's `evidence/live-stores` (git plumbing; no
working tree, index or ref is touched). Prints, per snapshot, its date and
which data areas (the folder under data/) changed sha256 against its parent,
then a per-day summary and per-area sizes at the tip, so the export's trigger
and retention options can be broken on what the branch actually does.

    py -3.14 research/measure_cl1072_export_options.py <live tree>
"""
from __future__ import annotations

import collections
import json
import subprocess
import sys


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True).stdout


def area(rel: str) -> str:
    return rel.split("/")[1] if rel.count("/") >= 2 else "(root)"


def main(repo: str) -> None:
    commits = git(repo, "rev-list", "--reverse", "refs/heads/evidence/live-stores").decode().split()
    prev = {}
    per_day = collections.defaultdict(lambda: [0, set()])
    area_moves = collections.Counter()
    rows = []
    for c in commits:
        m = json.loads(git(repo, "show", f"{c}:MANIFEST.json"))
        stores = m["stores"]
        changed = sorted({area(p) for p, e in stores.items()
                          if prev.get(p, {}).get("sha256") != e["sha256"]})
        for a in changed:
            area_moves[a] += 1
        d = m["taken_on"]
        per_day[d][0] += 1
        per_day[d][1] |= set(changed)
        rows.append((c[:10], d, m.get("reason", "")[:28], len(changed), ",".join(changed)))
        prev = stores
    print(f"snapshots: {len(commits)}")
    print("per snapshot: commit, taken_on, reason, areas changed, which")
    for r in rows:
        print("  ", *r)
    print("per day: snapshots, distinct areas changed")
    for d in sorted(per_day):
        n, s = per_day[d]
        print(f"   {d} {n:3d} {len(s):3d} {','.join(sorted(s))}")
    print("area: snapshots in which it changed")
    for a, n in area_moves.most_common():
        print(f"   {a:14s} {n}")
    tip = commits[-1]
    m = json.loads(git(repo, "show", f"{tip}:MANIFEST.json"))
    size = collections.Counter()
    cnt = collections.Counter()
    for p, e in m["stores"].items():
        size[area(p)] += e["bytes"]
        cnt[area(p)] += 1
    print(f"tip {tip[:12]} ({m['taken_on']}): area, stores, bytes")
    for a, b in size.most_common():
        print(f"   {a:14s} {cnt[a]:4d} {b:>14,}")
    print(f"   total {sum(cnt.values())} stores {sum(size.values()):,} bytes")


if __name__ == "__main__":
    main(sys.argv[1])
