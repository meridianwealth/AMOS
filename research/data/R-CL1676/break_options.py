"""R-CL1676-1 step 1: each option broken ALONE on our stores (read-only).

Reads artifacts/mc_cl554_suite_time/replay_test-select-5.json (the shipped `tests` arm's misses),
the live data/governance/promotion_acts.jsonl through the gate's own nightly_events(), and
tests/live_state_tests.json. Writes nothing; prints the table the note quotes."""
import json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import mc_cl554_suite_time as G  # noqa: E402

rec = json.loads((REPO / "artifacts/mc_cl554_suite_time/replay_test-select-5.json").read_text(encoding="utf-8"))
live = json.loads((REPO / "tests/live_state_tests.json").read_text(encoding="utf-8"))
L = set()
def walk(x):
    if isinstance(x, str) and x.startswith("tests/"): L.add(x.split("::")[0])
    elif isinstance(x, dict):
        for k, v in x.items():
            if k.startswith("tests/"): L.add(k.split("::")[0])
            walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)
walk(live)
night = G.nightly_events()
co_missed = {(m["commit"], m["test"]) for m in rec["co_change"]["tests"]["missed"]}
missed = {(m["commit"], m["test"]) for m in rec["arms"]["tests"]["missed"]} - co_missed
co = rec["co_change"]["tests"]
print(f"nightly pairs {len(night)}, events {sum(len(e['tests']) for e in night)}")
rows = []
for e in night:
    for t in e["tests"]:
        rows.append({"pair": e["from"][:10] + ".." + e["commit"][:10], "test": t, "live": t in L,
                     "span": len(e["changed"]), "hit": (e["commit"][:10], t) not in missed})
def arm(rs, label):
    n = co["n"] + len(rs); h = co["hits"] + sum(r["hit"] for r in rs)
    lb = G._lower_bound(h, n)
    print(f"  {label}: n {n}, hits {h}, recall {h/n:.4f}, lower {lb:.4f}, passes 0.95/0.90: {h/n >= 0.95 and lb >= 0.90}")
print("the shipped `tests` arm, pooled as each option reads it:")
arm(rows, "O1 as ruled (co-change + every live nightly event)")
arm([], "O2 co-change only (nightly read beside, never pooled)")
arm([r for r in rows if not r["live"]], "O4a nightly less live-lane tests")
spans = sorted(r["span"] for r in rows); med = spans[len(spans)//2]
arm([r for r in rows if not r["live"] and r["span"] <= med], f"O4b nightly less live-lane, pair span <= median {med} files")
print("per pair: span files, events, missed, live")
from collections import defaultdict
pp = defaultdict(lambda: [0, 0, 0, 0])
for r in rows:
    p = pp[r["pair"]]; p[0] = r["span"]; p[1] += 1; p[2] += (not r["hit"]); p[3] += r["live"]
for k, v in sorted(pp.items(), key=lambda kv: -kv[1][0]):
    print(f"  {k} span {v[0]} events {v[1]} missed {v[2]} live {v[3]}")

# O4c: nightly events only on pairs whose diff touches code a selector reads (.py under the roots)
code = {e["from"][:10] + ".." + e["commit"][:10] for e in night
        if any(p.endswith(".py") and p.startswith(("adaptive_apex/", "scripts/", "tools/")) or p == "conftest.py"
               for p in e["changed"])}
arm([r for r in rows if r["pair"] in code], f"O4c nightly on code-touching pairs only ({len(code)} of {len(night)} pairs)")
arm([r for r in rows if r["pair"] in code and not r["live"]], "O4d O4c less live-lane tests")
print("O3 (freeze the nightly stream at a snapshot) pools the same events as O1 today: its verdict is O1's")
