"""The shipped step on the real cache and a COPY of the pool, for two families. Writes only
under C:/t/f17/m10. Measures the time one sweep would pay."""
import json, os, shutil, sys, time
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/scripts")
import run_specifications as rs
from adaptive_apex.research import family_convention as fc
REPO = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
os.makedirs("C:/t/f17/m10", exist_ok=True)
pool = "C:/t/f17/m10/pool.jsonl"
shutil.copyfile("C:/t/f17/m/kc4_pool.jsonl", pool)
rec = "C:/t/f17/m10/rec.jsonl"
if os.path.exists(rec):
    os.remove(rec)
for fam in ("ma_cross", "stretch_reversion", "log_corridor"):
    t = time.time()
    g = {fam: rs.GRIDS[fam]}
    row = fc.step(repo=REPO, run_on="2026-11-04", grids=g, single=rs.SINGLE, warmup=rs.WARMUP, pool_path=pool, record_path=rec, versions={})
    print(fam, round(time.time() - t, 1), "s", json.dumps({k: row.get(k) for k in ("state", "t", "best", "mean_diff", "years", "instruments", "version", "applied", "reason", "proposal_id")}))
