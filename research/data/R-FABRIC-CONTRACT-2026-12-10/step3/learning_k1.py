"""Read-only: K1 inputs. Hand-offs in the fabric ledger, their join to the
tester registry / telemetry, and how many would mature under the router's
63-period/30-fill proxy today. Streams every file; writes nothing."""
import json, sys, collections
D = sys.argv[1]  # .../data

handoff = {}
hand_stage = collections.Counter()
ready = collections.Counter()
with open(f"{D}/prospecting/fabric_ledger.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"hand_off"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") == "LOOK" and r.get("stage") == "hand_off" and r.get("strategy_id") and r.get("patch_id"):
            handoff[r["strategy_id"]] = r["patch_id"]
            eid = r.get("entry_id", "")
            ready["not-ready" if eid.endswith("not-ready") else ("ready" if "ready" in eid else "other")] += 1
print("hand_off LOOK rows with sid+patch:", sum(ready.values()), dict(ready))
print("distinct handed-off strategy ids:", len(handoff))

reg = set()
with open(f"{D}/tester/registry.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            try:
                reg.add(json.loads(line).get("strategy_id"))
            except ValueError:
                pass
print("tester registry ids:", len(reg), "of which handed off by fabric:", len(reg & set(handoff)))

periods = collections.defaultdict(set)
fills = collections.Counter()
with open(f"{D}/tester/telemetry.jsonl", encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        sid = str(r.get("strategy_id"))
        if r.get("shape") == "trade" and r.get("fills"):
            fills[sid] += sum(float(f.get("qty", 1.0)) for f in r["fills"])
        elif r.get("shape") == "period":
            periods[sid].add(str(r.get("period_end")))
tel = set(periods) | set(fills)
print("telemetry strategy ids:", len(tel), "of which handed off:", len(tel & set(handoff)))
both = [s for s in tel if len(periods[s]) >= 63 and fills[s] >= 30]
print("telemetry ids meeting 63 periods AND >=30 fills:", len(both),
      "of which handed off:", len([s for s in both if s in handoff]))
top = sorted(tel & set(handoff), key=lambda s: -len(periods[s]))[:8]
for s in top:
    print("  handed-off in telemetry:", s, handoff[s], len(periods[s]), "periods", fills[s], "fills")
