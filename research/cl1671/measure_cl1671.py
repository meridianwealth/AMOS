"""CL-1671 own measurement (read-only): manifest rows with and without a recorded
reservation, and the three measured replays of 2026-12-24 through row_for + reading."""
import collections, json, pathlib, sys
sys.path.insert(0, ".")
from adaptive_apex.research import replay_record as rr
live = pathlib.Path(sys.argv[1])
rows = rr.manifest_rows(live)
c = collections.Counter()
first_res = None
for r in rows:
    res = (r.get("inputs") or {}).get("reservation")
    k = "reservation_recorded" if isinstance(res, dict) and res.get("supplied") else (
        "reservation_key_unsupplied" if "reservation" in (r.get("inputs") or {}) else "reservation_absent")
    c[k] += 1
    if k == "reservation_recorded":
        first_res = min(filter(None, (first_res, r.get("run_on"))), default=None)
out = {"manifest_rows": len(rows), "by_reservation": dict(c), "first_run_on_with_reservation": first_res}
reps = []
for f in sorted(pathlib.Path("research/cl1294/replay").glob("*.json")):
    reps.append(rr.row_for(json.load(open(f, encoding="utf-8")), on="2026-12-24", today_release="measured"))
out["replays"] = [{k: r.get(k) for k in ("strategy_id", "cause", "verdict_agrees", "reproduces_values", "replayed")} for r in reps]
print(json.dumps(out, indent=1, default=str))
