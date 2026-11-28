import sys, os, subprocess, json, shutil
S = os.path.dirname(os.path.abspath(__file__))
P = sys.executable
mode, dur = sys.argv[1], sys.argv[2]
log = os.path.join(S, f"partB_{mode}.jsonl")
import glob
for f in glob.glob(log + "*"): os.remove(f)
avread = sys.argv[3] if len(sys.argv) > 3 else "avread"
roles = ["guard:creation", "guard:tester", "guard:fabric", "accept", "writer", "gitstatus"] + ([avread] if avread != "none" else [])
if mode == "harsh":
    roles = [r for r in roles if r != "avread"] + ["avexcl", "avexcl_store"]
procs = [subprocess.Popen([P, os.path.join(S, "partB_worker.py"), r, str(240 + i), dur, log + "." + str(i)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i, r in enumerate(roles)]
outs = []
for p in procs:
    o, e = p.communicate()
    outs.append(o.strip() or ("ERR " + e[-400:]))
print("\n".join(outs))
rows = [json.loads(l) for f in glob.glob(log + ".*") for l in open(f)]
waits = sorted(r["wait"] for r in rows); holds = sorted(r["hold"] for r in rows if r["hold"] is not None)
def q(v, p): return v[min(len(v)-1, int(p*len(v)))] if v else None
res = {"mode": mode, "acquisitions": len(rows),
       "wait_p50": q(waits,.5), "wait_p99": q(waits,.99), "wait_p999": q(waits,.999), "wait_max": waits[-1],
       "hold_p50": q(holds,.5), "hold_p99": q(holds,.99), "hold_p999": q(holds,.999), "hold_max": holds[-1],
       "false_timeout_if_T": {str(T): sum(1 for w in waits if w > T) for T in (0.1, 0.5, 1, 5, 30, 120)},
       "outs": {}}
for r in rows: res["outs"][r["out"]] = res["outs"].get(r["out"], 0) + 1
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(S, f"partB_{mode}_summary.json"), "w"), indent=1)
