import sys, os, subprocess, time, json
S = os.path.dirname(os.path.abspath(__file__)); P = sys.executable
repo = os.path.join(S, "scratchrepo")
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.governance import live_stores as LS
floors = os.path.join(LS.home(repo), "floors.json")
def call(*a, cap=None):
    try:
        r = subprocess.run([P, os.path.join(S, "partC_caller.py"), *a], capture_output=True, text=True, timeout=cap)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"err": r.stderr[-300:]}
    except subprocess.TimeoutExpired:
        return {"what": a[0], "T": a[1], "result": f"STILL BLOCKED at the {cap}s cap; killed"}
res = {}
# 1. floors current, then plant a store that went BACKWARDS
res["baseline"] = call("verdict", "30", "creation,tester,fabric")
p = os.path.join(repo, "data/loop_state/bg_passes.jsonl")
data = open(p, "rb").read(); open(p, "wb").write(data[: len(data) // 2])
res["planted_unwedged"] = call("verdict", "30", "creation")
# 2. wedge
ready = os.path.join(S, "holder.ready")
if os.path.exists(ready): os.remove(ready)
h = subprocess.Popen([P, os.path.join(S, "partC_holder.py"), floors, ready])
while not os.path.exists(ready): time.sleep(0.05)
mode = sys.argv[1]
if mode == "a":
    res["guard_T5_ensure"] = call("guard", "5", "creation,tester,fabric")
    res["guard_T30_ensure"] = call("guard", "30", "creation,tester,fabric")
    res["accept_T30"] = call("accept", "30")
else:
    res["guard_T120"] = call("guard", "120", "creation")
    res["guard_Tinf"] = call("guard", "inf", "creation", cap=200)
# 3. kill the holder; how long until the lock is free?
t0 = time.perf_counter(); h.kill(); h.wait(); tk = time.perf_counter()
from adaptive_apex.governance import locked_append as LA
with LA.pair_lock(floors, timeout=60, poll=0.0005):
    t1 = time.perf_counter()
res["release_after_kill_s"] = round(t1 - tk, 4)
res["after_release"] = call("verdict", "30", "creation")
open(p, "wb").write(data)          # restore the planted store
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(S, f"partC_{mode}.json"), "w"), indent=1)
