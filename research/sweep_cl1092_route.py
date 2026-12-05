"""F118 / CL-1092: route a promotion's failing nodes through the CL-958 router against TODAY's register
(red_routing.route with release_promotion.live_open_rows), and print one JSON line per node: node, kind,
key, owner, age. Read-only.

    py -3.14 research/sweep_cl1092_route.py [--row 27] [--live LIVE] > out.jsonl
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import red_routing as RR  # noqa: E402
from adaptive_apex.health import release_promotion as RP  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--row", type=int, default=None)
ap.add_argument("--live", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
a = ap.parse_args()
rows = [json.loads(l) for l in open(Path(a.live) / "data/governance/promotion_acts.jsonl", encoding="utf-8") if l.strip()]
fails = [r for r in rows if r.get("kind") == "promotion_fail"]
idx = a.row if a.row is not None else max(i for i, r in enumerate(rows) if r.get("kind") == "promotion_fail")
ev = rows[idx]["event"]


def source_of(path):
    try:
        return (ROOT / path).read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return ""


attempts = [(r.get("event") or {}).get("new_failures") or [] for r in reversed(fails)]
for r in RR.route(ev["new_failures"], ev["record"], open_rows=RP.live_open_rows(a.live, a.live),
                  source_of=source_of, failed_attempts=attempts):
    print(json.dumps({"node": r.node, "kind": r.kind, "key": r.key, "owner": r.owner, "age": r.age}))
