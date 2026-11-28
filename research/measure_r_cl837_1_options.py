r"""R-CL837-1, step 1: each option for the live-state tests a builder's set holds, broken on the
nightly promotion's own record of the live lane. Read-only; prints, writes nothing.

    py -3.14 research/measure_r_cl837_1_options.py

THE STORE. `data/governance/promotion_acts.jsonl` under the live root: every promotion_fail row
carries the sealed record of the commit it read, and the record's `lanes.live.failing` names each
live-state node that failed that night. The promotion that passed writes no row there, so a night
with no row is read from `data/governance/promotion_runs/<date>.log` for its counts only.

WHAT IT DERIVES.
  * an EPISODE: a node red on consecutive recorded nights. Its window is the commits between the
    last recorded night it was not red (or absent) and the first night it was; an episode on the
    first recorded night has no window (left-censored) and is counted apart.
  * for each window commit, whether the builder's focused set (`test_select.direct` plus changed
    tests) and the closure set hold the node's FILE, by today's index (LIMIT below).
  * repeat readings: nights that read the SAME commit; any node that differs between them moved
    with the stores, not the code.

LIMIT, STATED: the index is today's, applied to past changes (as in
`research/measure_cl837_live_lane_reach.py`). A node's episode window is bounded by recorded
nights, not by the commit that broke it, so "some window commit's set holds it" is reach, not
proof of cause.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env, suite_lanes as LN, test_select as TS  # noqa: E402

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
ACTS = LIVE / "data" / "governance" / "promotion_acts.jsonl"
RUNS = LIVE / "data" / "governance" / "promotion_runs"


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed()).stdout


def changed(commit: str) -> list:
    return [x for x in git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).splitlines() if x.strip()]


def nights():
    out = []
    for ln in ACTS.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        rec = ((r.get("event") or {}).get("record") or {}).get("sealed") or {}
        live = ((rec.get("lanes") or {}).get("live")) or {}
        if "failing" not in live:
            continue
        out.append({"t": r["t"], "commit": rec.get("commit") or r["event"].get("commit"),
                    "counts": live.get("counts"), "failing": set(live["failing"])})
    return out


def logged_counts():
    rx = re.compile(r"live: RAN (\{.*\})")
    out = {}
    for f in sorted(RUNS.glob("*.log")):
        m = rx.search(f.read_text(encoding="utf-8", errors="replace"))
        if m:
            out[f.stem] = m.group(1)
    return out


def main() -> int:
    idx = TS.index_for(str(REPO))
    man = LN.load(REPO)
    ns = nights()
    print(f"promotion_fail rows with a live-lane record: {len(ns)}, {ns[0]['t']} .. {ns[-1]['t']}")
    for n in ns:
        print(f"  {n['t']}  {n['commit'][:10]}  {n['counts']}")
    lc = logged_counts()
    later = {d: c for d, c in lc.items() if d > ns[-1]["t"]}
    print(f"nights after the last row, from the run logs (counts only): {later}")

    # repeat readings of one commit
    print("\nREPEAT READINGS (the same commit read on more than one night)")
    by_c = {}
    for n in ns:
        by_c.setdefault(n["commit"], []).append(n)
    pairs = flips = node_pairs = 0
    for c, group in by_c.items():
        for a, b in zip(group, group[1:]):
            pairs += 1
            node_pairs += len(a["failing"] | b["failing"])
            d = a["failing"] ^ b["failing"]
            flips += len(d)
            print(f"  {c[:10]} {a['t']} -> {b['t']}: {len(a['failing'])} and {len(b['failing'])} red, "
                  f"{len(d)} node(s) differ {sorted(d)}")
    print(f"  {pairs} repeat pair(s); {flips} node flip(s) over {node_pairs} red node-pair reading(s)")

    # episodes
    print("\nEPISODES (a node red on consecutive recorded nights)")
    nodes = sorted(set().union(*(n["failing"] for n in ns)))
    eps = []
    for node in nodes:
        i = 0
        while i < len(ns):
            if node in ns[i]["failing"]:
                j = i
                while j + 1 < len(ns) and node in ns[j + 1]["failing"]:
                    j += 1
                eps.append((node, i, j))
                i = j + 1
            else:
                i += 1
    cache = {}

    def sets(c):
        if c not in cache:
            p = changed(c)
            foc = set(TS.direct(p, idx)) | {x for x in p if x in idx.closures}
            clo = set(TS.select(p, index=idx)["tests"])
            cache[c] = (p, foc, clo)
        return cache[c]

    rows = []
    for node, i, j in eps:
        f = node.split("::", 1)[0]
        cleared = j + 1 < len(ns)
        last = ns[j]["t"]
        if i == 0:
            rows.append((node, ns[i]["t"], last, cleared, None, None, None, None, f in {k.split('::')[0] for k in man}))
            continue
        win = git("rev-list", "--no-merges", f"{ns[i - 1]['commit']}..{ns[i]['commit']}").split()
        foc_hit = [c for c in win if f in sets(c)[1]]
        clo_hit = [c for c in win if f in sets(c)[2]]
        touch = [c for c in win if f in sets(c)[0]]
        rows.append((node, ns[i]["t"], last, cleared, len(win), foc_hit, clo_hit, touch,
                     node in man or f in {k.split('::')[0] for k in man}))
    censored = [r for r in rows if r[4] is None]
    open_ = [r for r in rows if r[4] is not None]
    for r in rows:
        node, first, last, cleared, nwin, foc, clo, touch, declared = r
        if nwin is None:
            print(f"  CENSORED  {node}\n      red {first}..{last}{' (cleared after)' if cleared else ' (still red at the last row)'}")
        else:
            print(f"  {node}\n      red {first}..{last}{' (cleared after)' if cleared else ' (still red at the last row)'}; "
                  f"window {nwin} commit(s); focused holds it in {len(foc)}, closure in {len(clo)}, "
                  f"the test file itself changed in {len(touch)} {[c[:8] for c in touch][:4]}")
    reach_f = sum(1 for r in open_ if r[5])
    reach_c = sum(1 for r in open_ if r[6])
    none = [r[0] for r in open_ if not r[6]]
    print(f"\n  {len(rows)} episode(s): {len(censored)} left-censored, {len(open_)} with a window")
    print(f"  of those with a window: a window commit's FOCUSED set holds the node in {reach_f}; the CLOSURE set in "
          f"{reach_c}; no window commit's closure set holds it in {len(none)}: {none}")
    wsum = sum(r[4] for r in open_)
    fsum = sum(len(r[5]) for r in open_)
    print(f"  window commits in all {wsum}; window commits whose focused set holds the episode's node {fsum}")
    nights_red = {r[0] + r[1]: sum(1 for k in range(len(ns)) if ns[k]['t'] >= r[1] and ns[k]['t'] <= r[2]) for r in rows}
    print(f"  recorded red nights per episode: {sorted(nights_red.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
