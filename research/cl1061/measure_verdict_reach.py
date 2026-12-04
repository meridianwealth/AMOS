"""CL-1061 own-measurement leg (session A13, F10): how far does the corrected
cost door REACH on the recorded verdicts, beyond the door count A3 measured?

Reads data/loop_state/bg_failures.jsonl (live tree, read only). For every row
with a recorded cost_speed_limit value and threshold, the corrected ratio is the
recorded one divided by sqrt(BARS_PER_YEAR[iv]/252) (the door's value carries
1/vol_ann, the only term the fix moves). Counts, per interval:
  read            rows with a cost door reading
  pass_now        recorded ratio <= 1
  pass_fixed      corrected ratio <= 1
  sole_blocker    rows whose ONLY failing G1 door is cost_speed_limit and whose
                  corrected ratio passes (the upper bound on G1 verdicts the
                  fix can flip; G2, G3 and KC4 are read off the row too)
  sole_and_kc4    sole_blocker rows that also record kc4_pass True
"""
import collections, json, math, sys
from pathlib import Path

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
P = LIVE / "data" / "loop_state" / "bg_failures.jsonl"
BPY = {"15m": 4 * 24 * 365, "1h": 24 * 365, "4h": 6 * 365, "8h": 3 * 365, "1d": 252}  # loop_background.BARS_PER_YEAR
out = collections.defaultdict(lambda: collections.Counter())
for line in P.read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        r = json.loads(line)
    except ValueError:
        continue
    iv = r.get("interval")
    c = (r.get("g1_door_values") or {}).get("cost_speed_limit") or {}
    if iv not in BPY or c.get("value") is None or not c.get("threshold"):
        continue
    ratio = float(c["value"]) / float(c["threshold"])
    fixed = ratio / math.sqrt(BPY[iv] / 252)
    k = out[iv]
    k["read"] += 1
    k["pass_now"] += ratio <= 1
    k["pass_fixed"] += fixed <= 1
    doors = r.get("g1_doors") or {}
    others = [d for d, s in doors.items() if d != "cost_speed_limit" and s != "PASSED"]
    if fixed <= 1 and ratio > 1 and not others:
        k["sole_blocker"] += 1
        k["sole_and_kc4"] += bool(r.get("kc4_pass"))
res = {"store": str(P), "rows": {iv: dict(v) for iv, v in sorted(out.items())}}
(Path(__file__).with_suffix(".out.json")).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print(json.dumps(res, indent=1))
