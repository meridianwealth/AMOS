"""R-CL1468-2 step 3 (F118 / CL-1468, session A4, 2026-12-22): how often is the estate free of HEAVY jobs?

    py -3.14 research/cl1468/estate_census_sampler.py [MINUTES] [EVERY_S] > OUT.jsonl

Every EVERY_S seconds, one JSON line: the python processes whose command line names a heavy job (a pytest run, a
`scripts/mc_*.py` gate, a close or release build, `run_specifications`), counted by kind, with their summed CPU
percent over a 1 s window, plus the machine's CPU busy share. Standing loops and sessions themselves are counted apart
as `other_python`. Read only; prints. The census excludes this sampler's own process.
"""
import json
import os
import re
import sys
import time

import psutil

HEAVY = {
    "pytest": re.compile(r"(-m\s+pytest|pytest(\.exe)?\b|xdist)", re.I),
    "gate": re.compile(r"scripts[\\/]+mc_\w+\.py", re.I),
    "close_or_release": re.compile(r"close_queue|close_runner|release\.py|promotion|gate_copy|handoff_check", re.I),
    "specs": re.compile(r"run_specifications", re.I),
}


def census():
    me = os.getpid()
    procs = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if p.info["pid"] == me or "python" not in (p.info["name"] or "").lower():
                continue
            cmd = " ".join(p.info["cmdline"] or [])
            p.cpu_percent(None)
            procs.append((p, cmd))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    psutil.cpu_percent(None)
    time.sleep(1.0)
    busy = psutil.cpu_percent(None) / 100.0
    out = {k: 0 for k in HEAVY}
    cpu = {k: 0.0 for k in HEAVY}
    other = 0
    for p, cmd in procs:
        try:
            c = p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        kind = next((k for k, rx in HEAVY.items() if rx.search(cmd)), None)
        if kind is None:
            other += 1
        else:
            out[kind] += 1
            cpu[kind] += c
    return {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "busy": round(busy, 3),
            "heavy": out, "heavy_cpu_pct": {k: round(v, 1) for k, v in cpu.items()},
            "heavy_total": sum(out.values()), "other_python": other}


def main():
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    every = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    end = time.time() + minutes * 60
    while time.time() < end:
        t0 = time.time()
        print(json.dumps(census()), flush=True)
        time.sleep(max(0.0, every - (time.time() - t0)))


if __name__ == "__main__":
    main()
