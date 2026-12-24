"""CL-1314 own measurement: every same-instrument pair in the tester registry,
both legs on paper (t1_state.jsonl), through champion_challenger.compare.
Reads the LIVE tree's stores read-only; writes the JSON beside this script."""
import json, pathlib, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from adaptive_apex.testing import champion_challenger as cc
LIVE = pathlib.Path(sys.argv[1])
reg = [json.loads(l) for l in open(LIVE / "data/tester/registry.jsonl", encoding="utf-8") if l.strip()]
t1 = []
for l in open(LIVE / "data/tester/t1_state.jsonl", encoding="utf-8"):
    try: t1.append(json.loads(l))
    except ValueError: pass
ids = [r["strategy_id"] for r in reg]
rec = cc.station_record(registry=reg, incumbents=ids, t1_rows=t1)
# one direction per unordered pair
seen, pairs = set(), []
for p in rec["pairs"]:
    k = frozenset((p["incumbent"], p["challenger"]))
    if k in seen: continue
    seen.add(k); pairs.append(p)
inst = collections.Counter((r.get("instrument") or (r.get("instruments") or [None])[0]) for r in reg)
out = {"registry_rows": len(reg), "t1_rows": len(t1),
       "instruments_with_2plus": {k: v for k, v in sorted(inst.items()) if v >= 2},
       "unordered_pairs": len(pairs),
       "tally": dict(collections.Counter(p["verdict"] for p in pairs)),
       "pairs": [{"a": p["incumbent"], "b": p["challenger"], "verdict": p["verdict"],
                  "paired_days": p.get("paired_days"),
                  "diff": round(p["test"]["difference"], 4) if "test" in p else None,
                  "ci": [round(p["test"]["lower_95"], 4), round(p["test"]["upper_95"], 4)] if "test" in p else None,
                  "rho_hint_lag": p["test"]["lag"] if "test" in p else None,
                  "days_needed": p.get("days_needed")} for p in pairs]}
dst = pathlib.Path(__file__).with_name("measure_pairs.json")
dst.write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("registry_rows","t1_rows","instruments_with_2plus","unordered_pairs","tally")}, indent=1))
for p in out["pairs"]: print(p)
