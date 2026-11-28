"""F12 re-judge targets (pre-registered, R-F12-station-four-step.md section 11).

Reads the live failure store READ-ONLY and prints the frozen target list: every
row judged on the STATION (`judged_object.kind == "station"`) with run_on on or
before 2026-11-16 that either PASSED gate 1 or FAILED exactly one gate-1 door.
No clock, no randomness, no writes.

    py -3.14 research/f12_station_open/rejudge_targets.py <path to bg_failures.jsonl>
"""
import json
import sys

CUTOFF = "2026-11-16"


def targets(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (r.get("judged_object") or {}).get("kind") != "station":
                continue
            if str(r.get("run_on", "")) > CUTOFF:
                continue
            doors = r.get("g1_doors") or {}
            fails = sorted(k for k, v in doors.items() if v == "FAILED")
            if r.get("g1_state") == "PASSED":
                why = "g1_pass"
            elif len(fails) == 1:
                why = "one_door:" + fails[0]
            else:
                continue
            out.append({"strategy_id": r["strategy_id"], "instrument": r["instrument"],
                        "family": r["family"], "interval": r["interval"],
                        "run_on": r["run_on"], "why": why,
                        "cost_source": (r.get("cost") or {}).get("source"),
                        "round_trip_bps": (r.get("cost") or {}).get("round_trip_bps"),
                        "g1_state": r.get("g1_state")})
    return out


if __name__ == "__main__":
    t = targets(sys.argv[1])
    for x in t:
        print(json.dumps(x, sort_keys=True))
    print(f"# {len(t)} targets", file=sys.stderr)
