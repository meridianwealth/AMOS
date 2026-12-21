"""F265 / CL-1489 measurement, READS ONLY: for every QUEUED close on the live record, the rows a cancel would name
stale under the raw register reading (before the fix) and under the fold-aware reading (after), beside the runner's
own `stale_reader`. Writes nothing. py -3.14 research/measure_cl1489_cancel_reading.py"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

from adaptive_apex.governance import close_queue as CQ

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("_m1489", ROOT / "tools" / "close_queue.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

jobs = [j for j in CQ.fold(CQ.read(mod._live() / CQ.RECORD_REL)).values() if j.state == CQ.QUEUED]
noted = mod._fold_noted()
runner = mod.stale_reader(time.monotonic, noted=noted)
n_raw = n_fixed = n_disagree_before = n_disagree_after = 0
for j in sorted(jobs, key=lambda j: j.id):
    raw, _ = mod._cancel_register(j.cluster)
    fixed, _ = mod._cancel_reading(j.cluster, noted=noted)
    run = runner(j.cluster)
    n_raw += bool(raw)
    n_fixed += bool(fixed)
    n_disagree_before += sorted(raw or []) != sorted(run or [])
    n_disagree_after += sorted(fixed or []) != sorted(run or [])
    if raw or fixed or run:
        print(f"{j.id}  raw={raw}  fixed={fixed}  runner={run}")
print(f"QUEUED closes: {len(jobs)}; a cancel names rows stale: raw {n_raw}, fixed {n_fixed}; "
      f"cancel disagrees with the runner: before {n_disagree_before}, after {n_disagree_after}")
