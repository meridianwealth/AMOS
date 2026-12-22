"""R-CL1468-1 round 2, step 1 (F118 / CL-1468, session A4, 2026-12-22): does a WORKING disk-load reading move, and
does J5's ratio follow it?

    py -3.14 research/cl1468/disk_j5_sampler.py [CYCLES] [KINDS, e.g. natural,disk or natural,mem,cpu] > OUT.jsonl

Step 1b (same day): the loads 'mem' (two numpy processes copying 256 MB arrays: memory bandwidth) and 'cpu' (two
spin loops) are added as KINDS beside 'disk'; each kind's load is two processes.

Each cycle runs two J5 pairs of the shipped arms (15 s each, ABBA order as the gate's): one NATURAL (the machine as
found) and one with an injected DISK load (2 processes, each rewriting a 64 MB file with fsync in a loop in its own
temp folder). During every arm, `typeperf` samples PhysicalDisk(_Total) % Idle Time and Avg. Disk Queue Length once a
second; psutil samples CPU. One JSON line per pair. Research only: prints; writes only temp files it removes.
psutil's disk_io_counters read times are NOT used: on this machine they barely move (section 8 of the note).
"""
import csv
import importlib.util
import io
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

DISK_BURNER = r"""
import os, sys, time
d = sys.argv[1]
buf = os.urandom(64 * 1024 * 1024)
p = os.path.join(d, 'blob.bin')
while True:
    with open(p, 'wb') as fh:
        fh.write(buf); fh.flush(); os.fsync(fh.fileno())
    with open(p, 'rb') as fh:
        while fh.read(8 * 1024 * 1024):
            pass
"""
MEM_BURNER = r"""
import numpy as np
a = np.ones(64 * 1024 * 1024 // 8 * 4)      # 256 MB, far beyond any cache
b = np.empty_like(a)
while True:
    np.copyto(b, a); np.copyto(a, b)
"""
CPU_BURNER = "while True: pass"
LOADS = {"disk": DISK_BURNER, "mem": MEM_BURNER, "cpu": CPU_BURNER}
COUNTERS = [r"\PhysicalDisk(_Total)\% Idle Time", r"\PhysicalDisk(_Total)\Avg. Disk Queue Length"]


def _cl351():
    spec = importlib.util.spec_from_file_location("_mc_cl351", ROOT / "scripts" / "mc_cl351_cache_pair_journal.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sampled(fn, secs):
    """Run fn() while typeperf samples the disk once a second; return (fn's result, disk busy share, mean queue)."""
    tp = subprocess.Popen(["typeperf", *COUNTERS, "-sc", str(int(secs) + 2), "-si", "1"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    out = fn()
    text, _ = tp.communicate(timeout=120)
    rows = [r for r in csv.reader(io.StringIO(text)) if len(r) == 3 and r[0][:1].isdigit()]
    idle = [float(r[1]) for r in rows if r[1].strip()]
    q = [float(r[2]) for r in rows if r[2].strip()]
    busy = round(1 - statistics.mean(idle) / 100.0, 3) if idle else None
    return out, busy, (round(statistics.mean(q), 3) if q else None)


def pair(m, K, i):
    import psutil
    d = tempfile.mkdtemp(prefix="rcl1468d-")
    try:
        psutil.cpu_percent(interval=None)
        if i % 2 == 0:
            b, bd, bq = sampled(lambda: K.arm_contend_journal(d, 15.0, "defer"), 15)
            s, sd, sq = sampled(lambda: m.arm_shared(d, 15.0), 15)
        else:
            s, sd, sq = sampled(lambda: m.arm_shared(d, 15.0), 15)
            b, bd, bq = sampled(lambda: K.arm_contend_journal(d, 15.0, "defer"), 15)
        cpu = round(psutil.cpu_percent(interval=None) / 100.0, 3)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return {"shared": s["publishes"], "build": b["publishes"], "deferred": s["deferred"],
            "ratio": round(s["publishes"] / max(1, b["publishes"]), 3), "cpu_busy": cpu,
            "disk_busy_shared": sd, "disk_busy_build": bd, "queue_shared": sq, "queue_build": bq}


def main():
    cycles = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    kinds = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("natural", "disk")
    m = _cl351()
    from adaptive_apex.runtime import kill_trial as K
    i = 0
    for c in range(cycles):
        for kind in (kinds if c % 2 == 0 else tuple(reversed(kinds))):
            procs, dirs = [], []
            if kind != "natural":
                for _ in range(2):
                    dd = tempfile.mkdtemp(prefix="rcl1468burn-")
                    dirs.append(dd)
                    procs.append(subprocess.Popen([sys.executable, "-c", LOADS[kind], dd]))
                time.sleep(3)
            try:
                r = pair(m, K, i)
            finally:
                for p in procs:
                    p.kill()
                for p in procs:
                    p.wait(timeout=30)
                for dd in dirs:
                    shutil.rmtree(dd, ignore_errors=True)
            r.update(cycle=c, kind=kind, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     burners_left=[p.pid for p in procs if p.poll() is None])
            print(json.dumps(r), flush=True)
            i += 1


if __name__ == "__main__":
    main()
