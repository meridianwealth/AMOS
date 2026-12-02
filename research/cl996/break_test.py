"""CL-996 break test (F142-RULE-BREADTH#1). Run from the tree root; reads the committed register only.

A. Attack the claim "a ruled register change cannot red I5": reopen a closed cell (drop the 1h crypto closure)
   (a control run keeps the register as committed). The new I5 must stay GREEN. The OBVIOUS fix (re-pin today's
   states: 15 cells FULL or CLOSED, owed empty) must red on the same changes.
B. Vary the world: one of five series missing, then all present but the listing record missing.
"""
import copy, json, os, sys
import yaml
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
import scripts.mc_cl577_rule_programme as g
from adaptive_apex.research import rule_programme as rp
from adaptive_apex.series import range_input as ri

doc = yaml.safe_load(open(os.path.join(REPO, rp.REGISTER), encoding="utf-8"))
today = {(c.interval, c.market): c.state for c in rp.coverage(rp.programme_from(doc))}

def reopen_1h_crypto(d):
    d = copy.deepcopy(d)
    for c in d.get("closed_cells") or []:
        if c["market"] == "crypto" and "1h" in c["intervals"]:
            c["intervals"] = [i for i in c["intervals"] if i != "1h"]
            for k in list((c.get("reopen_under_bps") or {})):
                if k == "1h":
                    del c["reopen_under_bps"][k]
    return d

def raise_target(d):
    d = copy.deepcopy(d); d["target_designed_per_cell"] = 2  # unchanged target, a control
    return d

out = {}
for name, f in (("control", raise_target), ("reopen_1h_crypto", reopen_1h_crypto)):
    d = f(doc)
    real = rp.load
    rp.load = lambda root=".", _d=d: rp.programme_from(_d)
    try:
        ok, res = g.i5_register(None)
    finally:
        rp.load = real
    prog = rp.programme_from(d)
    obvious = {(c.interval, c.market): c.state for c in rp.coverage(prog)} == today and not rp.owed(prog)
    out[name] = {"new_I5": ok, "owed": res["owed"], "unaccounted": res["unaccounted"], "obvious_fix_I5": obvious}

real_bars, real_venues = g._bars, ri._venues
g._bars = lambda s, n=1500: [] if s == "XOM.US" else [("d", 1.0)] * 300
ri._venues = lambda: {"SPY": {}}
out["world_one_series_missing"] = g.absent_world()
g._bars = lambda s, n=1500: [("d", 1.0)] * 300
ri._venues = lambda: {}
out["world_listing_missing"] = g.absent_world()
g._bars, ri._venues = real_bars, real_venues
print(json.dumps(out, indent=1))
