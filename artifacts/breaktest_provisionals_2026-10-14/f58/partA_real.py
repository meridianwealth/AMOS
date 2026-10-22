"""Part A: hold time of Floors.observe on the REAL guarded stores (read-only), floor file in scratch."""
import sys, os, time, json, subprocess, threading
sys.path.insert(0, os.path.dirname(__file__))
import instr
S = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(S, "partA_floor_home")
os.makedirs(root, exist_ok=True)
log = os.path.join(S, "partA.jsonl")
if os.path.exists(log): os.remove(log)
instr.install(log, "real")
from adaptive_apex.governance import store_floor as SF, live_stores as LS
stop = False
gs_runs = [0]
def gitstatus():
    while not stop:
        subprocess.run(["git", "-C", instr.REPO, "--no-optional-locks", "status", "--porcelain", "-uno"],
                       capture_output=True)
        gs_runs[0] += 1
mode = sys.argv[1] if len(sys.argv) > 1 else "quiet"
th = None
if mode == "gitstatus":
    th = threading.Thread(target=gitstatus, daemon=True); th.start()
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
for i in range(N):
    for loop, rels in LS.GUARDED.items():
        SF.Floors(instr.REPO, root).observe(rels)
stop = True
rows = [json.loads(l) for l in open(log)]
holds = sorted(r["hold"] for r in rows if r["hold"] is not None)
waits = sorted(r["wait"] for r in rows)
def q(v, p): return v[min(len(v)-1, int(p*len(v)))]
print(json.dumps({"mode": mode, "n": len(rows), "git_status_runs": gs_runs[0],
  "hold_p50": q(holds,.5), "hold_p99": q(holds,.99), "hold_p999": q(holds,.999), "hold_max": holds[-1],
  "wait_max": waits[-1], "outs": sorted({r['out'] for r in rows})}, indent=1))
