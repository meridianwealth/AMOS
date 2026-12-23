"""Read CL-1087's 14-night trial (pre-registration: research/R-CL1087-machine-speed-baseline.md section 4) on the live
probe store. Usage: py -3.14 research/data/R-F257-reclose/read_cl1087_trial.py <live tree>"""
import json, statistics, sys, datetime as dt
live = sys.argv[1]
rows = [json.loads(l) for l in open(f"{live}/data/health/machine_probe.jsonl", encoding="utf-8") if l.strip()]
start, nights = dt.date(2026, 12, 8), 14       # first nightly after the build landed 2026-12-07
window = [str(start + dt.timedelta(d)) for d in range(nights)]
seen = {r["run_on"]: r for r in rows}
inwin = [seen[d] for d in window if d in seen]
print(f"window {window[0]}..{window[-1]}: {len(inwin)} of {nights} nights carry a probe line; missing:",
      [d for d in window if d not in seen])
print("H1 (>= 12 of 14):", "PASS" if len(inwin) >= 12 else "FAIL")
base = {k: statistics.median(r[k] for r in rows[:7]) for k in ("cpu_s", "file_s")}
print("baseline (first 7):", base)
out = 0
for r in rows:
    c, f = r["cpu_s"] / base["cpu_s"], r["file_s"] / base["file_s"]
    flag = "" if max(abs(c - 1), abs(f - 1)) <= 0.10 else "  OUTSIDE +-10%"
    w = "in-window" if r["run_on"] in window else "after"
    out += bool(flag) and w == "in-window"
    print(f"  {r['run_on']} {w:9s} CPU {c:.3f}x FILE {f:.3f}x slots {r['load']['slots_held']}{flag}")
print("in-window nights outside +-10%:", out)
