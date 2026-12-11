"""CL-1114 step 1, the option step 3 adds (A7, 2026-12-11): O2' = O2 refused
on any series where another record reads ALREADY_ADJUSTED by the witness
(evidence the series may be split-adjusted). Reads measure_options.out.json
(the live-cache measurement, committed c818d8fd); argv[1] = that file."""
import json, sys, collections
d = json.load(open(sys.argv[1]))
adj = {(r["sym"], r["iv"]) for r in d["records"]
       if r["O0"][0] == "ALREADY_ADJUSTED" and r["O0"][1] == "witness"}
o2 = [r for r in d["records"] if r.get("O2") == "RAW"]
blocked = [r for r in o2 if (r["sym"], r["iv"]) in adj]
print(json.dumps({"series_guarded": sorted(map(list, adj)),
                  "o2_raw": len(o2), "o2_raw_blocked_by_guard": len(blocked),
                  "blocked": [[r["sym"], r["iv"], r["date"]] for r in blocked]}, indent=1))
