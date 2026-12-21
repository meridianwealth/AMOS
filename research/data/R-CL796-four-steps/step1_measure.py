"""R-CL796 four steps, step 1: the live stores read for the four scoped-stop readings (read-only).

Run: py -3.14 research/data/R-CL796-four-steps/step1_measure.py <live repo root> > <out.json>
Reads: data/kill_switch*.json (every depth), data/tester/registry.jsonl, data/tester/live_orders.jsonl,
data/specifications/** instrument fields, the universe YAMLs and data/live/postonly_probe/*.jsonl. Writes nothing:
the census is printed as JSON on stdout. No clock is read.
of nobody (the output is a census of files as they are).
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.runtime.kill_switch import instrument_keys  # the shipped matcher

root = Path(sys.argv[1]); data = root / "data"

def rows(p):
    if not p.exists():
        return []
    res = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line:
            try:
                res.append(json.loads(line))
            except ValueError:
                pass
    return res

# 1. every kill-switch file on disk under data/
ks = sorted(str(p.relative_to(root)) for p in data.rglob("kill_switch*.json"))

# 2. the instrument universe the estate has judged: tester registry + every specification's instrument
inst = Counter()
for r in rows(data / "tester" / "registry.jsonl"):
    if r.get("instrument"):
        inst[r["instrument"]] += 1
spec_inst = Counter()
for p in (data / "specifications").rglob("*.json") if (data / "specifications").exists() else []:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        continue
    for k in ("instrument", "instrument_id", "symbol"):
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, str) and v.strip():
            spec_inst[v.strip()] += 1
            break
import re
yaml_inst = Counter()
for p in (data / "prospecting" / "instrument_universe_synced.yaml",
          data / "prospecting" / "instrument_universe_discovered.yaml",
          root / "config" / "instrument_universe.yaml"):
    if p.exists():
        for m in re.finditer(r"^\s*-?\s*symbol:\s*['\"]?([^'\"\s#]+)", p.read_text(encoding="utf-8", errors="replace"), re.M):
            yaml_inst[m.group(1)] += 1
universe = sorted(set(inst) | set(spec_inst) | set(yaml_inst))

# R-CL796-4: which instruments a stop written under each key would hold, by the shipped matcher
held_by = defaultdict(set)
for s in universe:
    for k in instrument_keys(s):
        held_by[k].add(s)
over = {k: sorted(v) for k, v in held_by.items() if len(v) > 1}
dotted = [s for s in universe if "." in s]
share_class = [s for s in dotted if len(s.rsplit(".", 1)[1]) == 1]   # BRK.B shape: one-letter class

# R-CL796-1/-3: the live order journal, entries against exits
lo = rows(data / "tester" / "live_orders.jsonl")
sides = Counter(str(r.get("side") or r.get("action") or "?").upper() for r in lo)
kinds = Counter(str(r.get("event") or r.get("kind") or r.get("status") or "?") for r in lo)

res = {
    "kill_switch_files": ks,
    "scoped_files": [k for k in ks if Path(k).name != "kill_switch.json"],
    "universe_n": len(universe), "tester_instruments": sorted(inst), "spec_instruments_n": len(spec_inst), "yaml_instruments_n": len(yaml_inst),
    "suffixes": dict(Counter(x.rsplit(".", 1)[1] for x in universe if "." in x)),
    "dotted_n": len(dotted), "one_letter_class": share_class,
    "keys_holding_more_than_one": over,
    "live_orders_rows": len(lo), "live_order_sides": dict(sides), "live_order_kinds": dict(kinds),
    "live_order_first": lo[0] if lo else None, "live_order_last": lo[-1] if lo else None,
}

# R-CL796-3: the probe stores, the gap between a BUY intent and the next SELL intent of the same run
probe = {}
for p in sorted((data / "live" / "postonly_probe").glob("*.jsonl")):
    ev = rows(p)
    intents = [(r.get("t"), (r.get("request") or {}).get("side"), r.get("ref")) for r in ev if r.get("kind") == "intent"]
    gaps = []
    for i, (t, side, ref) in enumerate(intents):
        if side == "BUY":
            nxt = next((t2 for t2, s2, _ in intents[i + 1:] if s2 == "SELL"), None)
            if nxt is not None and t is not None:
                gaps.append(round(nxt - t, 3))
    probe[p.name] = {"events": len(ev), "intents": dict(Counter(s for _, s, _ in intents)),
                     "buy_to_next_sell_s": gaps,
                     "kinds": dict(Counter(r.get("kind") for r in ev))}
res["probe"] = probe
print(json.dumps(res, indent=1, sort_keys=True, default=str))
