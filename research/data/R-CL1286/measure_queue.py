"""CL-1286 own-measurement leg: what a status call would act on today, read only (no command run)."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.governance import close_queue as CQ, live_root as LR, session_binding as SB
live = Path(LR.live_root(Path(__file__).resolve().parents[3]))
jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL))
by = {}
for j in jobs.values():
    by[j.state] = by.get(j.state, 0) + 1
active = [j for j in jobs.values() if j.state in CQ.ACTIVE]
stamp = live / SB.RUNNER_STAMP_REL
print("live root:", live)
print("jobs by state:", dict(sorted(by.items())))
print("active (QUEUED+RUNNING):", len(active), " pending reruns:", len(CQ.pending_reruns(jobs, time.time())))
print("runner stamp:", stamp.read_text() if stamp.exists() else "absent")
print("a status call today WOULD start a runner if the lock were free:", bool(active))
