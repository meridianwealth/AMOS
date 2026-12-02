"""CL-996 measurement on the LIVE stores, read only: this tree's gate code, with its REPO and the bench
reader's REPO pointed at the live tree (the store root the promotion's estate copy takes data/ from)."""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
LIVE = sys.argv[1]
import scripts.run_rule_bench as b
import scripts.mc_cl577_rule_programme as g
b.REPO = LIVE
import adaptive_apex.data_vendors.market_data as md; md.CACHE = os.path.join(LIVE, "data", "cache")
g.REPO = LIVE
out = {"live": LIVE, "bars": {s: len(b.read_rows(s, "1d")) for s in ("SPY.US", "AAPL.US", "XOM.US", "BTC-USD.CC", "ETH-USD.CC")}}
for k, f in (("I1", g.i1_causal), ("I4", g.i4_scope), ("I5", g.i5_register)):
    try:
        ok, res = f(None)
        out[k] = {"ok": ok, "res": res}
    except Exception as e:
        out[k] = {"error": repr(e)}
print(json.dumps(out, indent=1, default=str))
