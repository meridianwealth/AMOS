"""F50 / CL-1239: the forward judge's exit record over the LIVE stores, read-only (write=False).

Usage: py -3.14 research/cl1239/replay_exit.py LIVE_ROOT ON OUT_JSON
"""
import collections, json, sys
sys.path.insert(0, ".")
from adaptive_apex.testing.forward_judge import run_cycle
from adaptive_apex.governance import gate_report

root, on, out = sys.argv[1], sys.argv[2], sys.argv[3]
r = run_cycle(root, on=on, write=False)
ex = {sid: rec.get("exit") or {} for sid, rec in r["strategies"].items()}
res = {"on": on, "strategies": len(ex),
       "exit_states": dict(collections.Counter(e.get("state") for e in ex.values())),
       "sequential_states": dict(collections.Counter((e.get("sequential") or {}).get("state") for e in ex.values())),
       "decided_by": dict(collections.Counter(str(e.get("decided_by")) for e in ex.values())),
       "verdicts": r["counts"], "events_written": r["events_written"]}
gate_report.write_record(json.dumps(res, indent=1, sort_keys=True), out)
print(json.dumps(res, indent=1, sort_keys=True))
