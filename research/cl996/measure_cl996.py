"""CL-996 measurement: run I1, I4 and I5 of scripts/mc_cl577_rule_programme.py on this tree, with full detail."""
import json, os, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
import scripts.mc_cl577_rule_programme as g
out = {}
for k, f in (("I1", g.i1_causal), ("I4", g.i4_scope), ("I5", g.i5_register)):
    try:
        ok, res = f(None)
        out[k] = {"ok": ok, "res": res}
    except Exception as e:
        out[k] = {"error": repr(e)}
print(json.dumps(out, indent=1, default=str))
