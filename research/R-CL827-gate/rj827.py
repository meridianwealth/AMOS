"""CL-827 own measurement (scratch): re-judge AZN.US stoch_rsi S-BG-22042 on
a named release's OWN code, inputs rebuilt as the loop built them, fenced."""
import json, os, sys, tempfile, pathlib
root, arm = sys.argv[1], sys.argv[2]
# The result is PRINTED (redirect it); the script writes no file. The first run took an
# output path and wrote it into the release roots after the chdir below; moved out, both
# releases re-VERIFIED (note section 2).
sys.path.insert(0, root); sys.path.insert(0, os.path.join(root, "scripts"))
os.chdir(root)
scratch = tempfile.mkdtemp(prefix="rj827_")
import counterfactual_cost_rejudge as cf
cf._init_worker(scratch, 14.02, "RJ827", "2026-11-02")
W = cf._W
assert W["proven"], "isolation not proven"
lb, rs = W["lb"], W["rs"]
sym, iv, family, run_on = "AZN.US", "1d", "stoch_rsi", "2026-11-02"
spec = W["universe"][sym]
series = W["get_bars"](spec, interval=iv, fetched_on=run_on, refresh=False)
series = [b for b in series if b[0] <= run_on]
from adaptive_apex.series import fingerprint as fp
digest = fp.judged_data_block(series, source=None, prior_rows=None)["consumed"]["digest"]
labels = W["labels"]([{"ts": d, "close": p} for d, p in series])
candidate = rs.GRIDS[family][1]
fn = rs.SINGLE[family]
pos = flips = n = 0
for i in range(rs.WARMUP, len(series)):
    nxt = fn(series, i, candidate, pos); flips += nxt != pos; pos, n = nxt, n + 1
trips = (flips / n if n else 0.0) or lb.TURNOVER.get(family, 0.02)
from adaptive_apex.research import write_fence
write_fence.arm(cf._fence_roots(scratch), coordination=True)
kw = dict(interval=iv, bars_per_year=lb.BARS_PER_YEAR[iv],
          judged_object=getattr(lb, "JUDGED_OBJECT", "candidate"))
if arm == "F":
    kw["fill_plan"] = lb._judge_fill_plan(sym, series, iv, run_on, continuous=True)
sid = f"S-RJ827-{arm}"
try:
    eff = [e for e, f in dict(lb.EFFECTS).items() if f == family][0]
    shape = (lb.KU_HYPS[eff][0] if eff in getattr(lb, "KU_HYPS", {})
             else lb.known_knowns.by_name(eff).shape)
    st = lb.spawn(lb.POOL, strategy_id=sid, spawned_on=run_on, shape=shape,
                  convention_cutoff="2026-08-25", instrument=sym, bar_size=iv, origin="mechanism-cited",
                  origin_reference="CL-827 scratch re-judge (scratch pool, never counted)",
                  mechanism_stated=True, route="harness",
                  e_fields={**lb.E_COMMON, **lb.E_FIELDS[family]})
    W["pool_ids"].add(sid)
    final, row = lb.judge_survivor(sid, family, sym, series, labels, 14.02e-4, trips, candidate,
                                   run_on, W["pool_ids"], "CL-827 re-judge", **kw)
finally:
    fence = write_fence.disarm()
dv = row.get("g1_door_values") or {}
res = {"root": root, "arm": arm, "digest": digest, "bars": len(series), "trips": trips,
       "hermetic": fence["hermetic"], "g1_state": row.get("g1_state"), "final": final,
       "doors": {k: [v.get("state"), v.get("value"), v.get("threshold")] for k, v in dv.items() if isinstance(v, dict)},
       "held_perf": {k: (row.get("performance") or {}).get("holdout", {}).get(k) for k in ("n","mean","sd","sharpe","skewness","kurtosis")},
       "dev_perf": {k: (row.get("performance") or {}).get("development", {}).get(k) for k in ("n","mean","sd","sharpe")}}
print(json.dumps(res, indent=1, default=str))
