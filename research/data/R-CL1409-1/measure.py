"""R-CL1409-1 step 1: measure the stores a PIN/PARK writer acts on (read-only).
Usage: py -3.14 research/data/R-CL1409-1/measure.py <live root>"""
import collections, json, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, FabricLedgerMisuse

live = Path(sys.argv[1]); P = live / "data" / "prospecting"
led = P / "fabric_ledger.jsonl"
ev = collections.Counter(); pins = []
first = last = None
with open(led, encoding="utf-8") as fh:
    for line in fh:
        if not line.strip():
            continue
        d = json.loads(line); ev[d["event"]] += 1
        first = first or d["recorded_on"]; last = d["recorded_on"]
        if d["event"] in ("PIN", "PARK"):
            pins.append(d)
print("ledger rows", sum(ev.values()), first, "->", last)
print("events", dict(ev)); print("PIN/PARK rows", len(pins))
t = json.loads((P / "targeting_table.json").read_text(encoding="utf-8"))
rows = t.get("rows", [])
pp = collections.Counter(r.get("patch_id") for r in rows)
print("table on", t.get("on"), "rows", len(rows), "patches", len(pp), "pinned", sum(1 for r in rows if r.get("pinned")),
      "manual_lane", len(t.get("manual_lane") or []))
print("rows per patch on the table: max", max(pp.values()) if pp else 0, "patches with >=3:", sum(1 for v in pp.values() if v >= 3))
# instruments per patch across the latest universe snapshot
us = sorted(P.glob("universe_u-*.json"))[-1]
u = json.loads(us.read_text(encoding="utf-8"))
nodes = u.get("nodes") or [n for b in u.get("patches", {}).values() for n in b] if isinstance(u, dict) else u
per = collections.Counter(n.get("patch_id") for n in (nodes or []) if isinstance(n, dict))
if per:
    v = sorted(per.values())
    print("universe", us.name, "nodes", sum(v), "patches", len(v), "median nodes/patch", v[len(v)//2], "max", v[-1])
# O3: a hand-typed lane row. Copy the tail of the ledger, append a typed row missing occurred_at.
tmp = Path(tempfile.mkdtemp()); cp = tmp / "fabric_ledger.jsonl"
with open(led, encoding="utf-8") as src, open(cp, "w", encoding="utf-8") as dst:
    for i, line in enumerate(src):
        if i >= 2000: break
        dst.write(line)
typed = {"entry_id": "park-hand-1", "event": "PARK", "recorded_on": "2026-12-11", "patch_id": "crypto/spot",
         "reason": "hand typed"}  # what a person types without the schema in front of them
with open(cp, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(typed) + "\n")
try:
    FabricLedger.read_all(cp); print("O3 typed row: read OK")
except FabricLedgerMisuse as e:
    print("O3 typed row: WHOLE LEDGER REFUSED:", str(e)[:200])
t0 = time.perf_counter(); n = len(FabricLedger.read_all(cp)) if False else None
shutil.rmtree(tmp)
