import sys, random, tempfile, types, collections, importlib.util, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A6")
spec = importlib.util.spec_from_file_location("gh", sys.argv[1]); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
from pathlib import Path
lb, bo, ksm = g.lb, g.bo, g.ksm
ksm.time = types.SimpleNamespace(sleep=lambda s: None)
rng = random.Random(796); c = collections.Counter(); kinds = collections.Counter(); fh = 0
with tempfile.TemporaryDirectory() as td:
    for w in range(g.WORLDS):
        root = Path(td)/f"w{w}"
        gp, decs, prior, truth = g.world(rng, root)
        ready = {"status": {d["strategy_id"].split("|",1)[0]: {"state": bo.T2_READY} for d in decs}}
        rows = lb.order_step(root, decs, {"position": dict(prior)}, live_act=True, t2_status=ready,
                             kill_switch=lb._kill_switch(root), live_root_verdict={"ok": True}, send=lambda p: [])
        for r in rows:
            if r["module"]=="order" and r["state"]==bo.HELD and not truth[r["strategy_id"]]:
                fh += 1; kinds[r["kind"]] += 1
                for x in r["reasons"]: c[x.split(":")[0][:40]] += 1
print(json.dumps({"seed": 796, "worlds": g.WORLDS, "false_hold": fh, "by_kind": kinds, "reason_heads": c}))
