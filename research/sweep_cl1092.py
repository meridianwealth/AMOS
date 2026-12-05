"""F118 / CL-1092: the red-gate sweep's first table. For each failing node of a promotion record
(promotion_acts.jsonl row, default the newest promotion_fail), print its verdict, its tail, and every
register row that names it (status first word), plus the row its own name cites (mc_clNNN -> CL-NNN).
Read-only.

    py -3.14 research/sweep_cl1092.py [--row 27] [--live LIVE_TREE] [--vault VAULT] > out.jsonl
"""
import argparse
import json
import os
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--row", type=int, default=None)
ap.add_argument("--live", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
ap.add_argument("--vault", default=os.path.expanduser("~/Documents/AMOS-vault"))
a = ap.parse_args()
rows = [json.loads(l) for l in open(Path(a.live) / "data/governance/promotion_acts.jsonl", encoding="utf-8") if l.strip()]
idx = a.row if a.row is not None else max(i for i, r in enumerate(rows) if r.get("kind") == "promotion_fail")
ev = rows[idx]["event"]
rec = ev["record"]
runs = rec["mc"]["runs"]
reg = [ln for ln in open(Path(a.vault) / "05-build/open-items.md", encoding="utf-8").read().split("\n")
       if ln.startswith("| **CL-")]


def status(ln):
    s = ln.rstrip().rstrip("|").split("|")[-1]
    s = re.sub(r"~~[^~]*~~", "", s).strip()
    return (s.split() or ["?"])[0].strip("*`")


def rid(ln):
    return re.match(r"\| \*\*(CL-\d+)\*\*", ln).group(1)


for node in ev["new_failures"]:
    out = {"node": node}
    if node.startswith("gate:"):
        g = node[5:]
        r = runs.get(g, {})
        out.update(verdict=r.get("verdict"), tail=(r.get("tail") or "")[-240:])
        base = os.path.basename(g)[:-3]
        names = [f"{rid(ln)}:{status(ln)}" for ln in reg if base in ln]
        m = re.match(r"mc_cl(\d+)", base)
        own = None
        if m:
            own = next((f"{rid(ln)}:{status(ln)}" for ln in reg if rid(ln) == f"CL-{m.group(1)}"), "absent")
        out.update(own_row=own, named_by=names)
    else:
        t = node.split(":", 1)[-1]
        f = rec["sealed"]["lanes"]["hermetic"]["failing"].get(t) or {}
        out.update(verdict="TEST", tail=(f.get("message") or "")[:240])
        base = t.split("::")[0].split("/")[-1][:-3]
        out.update(named_by=[f"{rid(ln)}:{status(ln)}" for ln in reg if base in ln])
    print(json.dumps(out))
