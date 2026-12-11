"""Step 1 of R-CL1411-1 (F330 / CL-1411, CL-1435; session A14, 2026-12-11).

Read-only replay of the LIVE fabric ledger: for every allocating tick (a tick id
with FOCUS_DECISION rows), the passive patches (indexed, not focused) and each
one's sentinel (L0) looks that tick. Each slice option picks the patches it
would have challenged; the script reports coverage and look share.

  O1  shipped: 1 patch (10% of 8 focused, floored to 1), seed = char sum of tick
  O2  1 patch, seed = tick ordinal
  O3  seed = tick ordinal; walk the rotation from the offset, take the first
      patch always, then every patch whose looks still fit inside 10% of the
      tick's L0 looks (never past it)
  O4  seed = tick ordinal; walk the rotation until the taken looks reach 10%

The tick ordinal is the number of distinct allocating tick ids before this one
in the ledger (so a missed calendar day skips no residue and a re-run of a tick
keeps its ordinal).

Usage: py -3.14 research/measure_cl1411_shadow_slice.py LEDGER [--json OUT]
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SLICE = 0.10


def read_ticks(ledger_path):
    looks = collections.defaultdict(collections.Counter)
    idx = collections.defaultdict(set)
    foc = collections.defaultdict(set)
    order = []
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            e, eid = r.get("event"), r.get("entry_id", "")
            if e == "LOOK" and r.get("stage") == "sentinel":
                looks[eid.split("-sentinel-")[0]][r["patch_id"]] += 1
            elif e == "INDEX_VALUE":
                idx[eid.split("-idx-")[0] if "-idx-" in eid
                    else r["recorded_on"]].add(r["patch_id"])
            elif e == "FOCUS_DECISION":
                t = eid.split("-focus-")[0]
                if t not in foc:
                    order.append(t)
                foc[t].add(r["patch_id"])
    ticks = []
    for i, t in enumerate(order):
        passive = sorted(idx.get(t, set()) - foc[t])
        ticks.append({"tick": t, "ordinal": i, "passive": passive,
                      "looks": dict(looks.get(t, {})),
                      "total": sum(looks.get(t, {}).values())})
    return ticks


def choose(tick, rule):
    rest = tick["passive"]
    if not rest:
        return []
    n = len(rest)
    if rule == "O1":
        return [rest[sum(ord(c) for c in tick["tick"]) % n]]
    off = tick["ordinal"] % n
    if rule == "O2":
        return [rest[off]]
    budget = SLICE * tick["total"]
    taken, used = [], 0
    for i in range(n):
        p = rest[(off + i) % n]
        lk = tick["looks"].get(p, 0)
        if rule == "O3":
            if not taken or used + lk <= budget:
                taken.append(p)
                used += lk
        elif rule == "O4":
            taken.append(p)
            used += lk
            if used >= budget:
                break
    return taken


def evaluate(ticks, rule, since=None):
    sel = [t for t in ticks if since is None or t["tick"] >= since]
    share, per_tick, challenged = [], [], set()
    for t in sel:
        c = choose(t, rule)
        challenged.update(c)
        per_tick.append(len(c))
        if t["total"]:
            share.append(sum(t["looks"].get(p, 0) for p in c) / t["total"])
    always = (set.intersection(*[set(t["passive"]) for t in sel])
              if sel else set())
    return {"rule": rule, "ticks": len(sel),
            "share_median": round(statistics.median(share), 4) if share else None,
            "share_min": round(min(share), 4) if share else None,
            "share_max": round(max(share), 4) if share else None,
            "ticks_share_ge_10pct": sum(1 for s in share if s >= SLICE - 1e-12),
            "patches_per_tick_median": statistics.median(per_tick) if per_tick else 0,
            "patches_per_tick_max": max(per_tick) if per_tick else 0,
            "always_passive": len(always),
            "always_passive_never_challenged": sorted(always - challenged)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger")
    ap.add_argument("--since", default="2026-09-18")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    ticks = read_ticks(a.ledger)
    out = {"allocating_ticks": len(ticks), "since": a.since,
           "rules": [evaluate(ticks, r, a.since) for r in ("O1", "O2", "O3", "O4")]}
    print(json.dumps(out, indent=1))
    if a.json:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1), a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
