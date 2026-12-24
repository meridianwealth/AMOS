"""Why mc_cl536_t2_unknown_order's first sends are refused before the venue (session A8, 2026-12-24).

py -3.14 research/data/R-CL536-STALE/probe_refusals.py

Loads the gate unchanged, wraps t2_live_run._live_order_held to tally every non-PLACED answer
by (venue, state, why), and runs the gate's own `run` on seed 135 over 40 worlds. Writes nothing.
"""
import collections
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("g", str(ROOT / "scripts" / "mc_cl536_t2_unknown_order.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
orig = g.t2._live_order_held
why = collections.Counter()


def wrap(*a, **k):
    r = orig(*a, **k)
    if isinstance(r, dict) and r.get("state") != "PLACED":
        why[(a[2], str(r.get("state")), str(r.get("why"))[:160])] += 1
    return r


g.t2._live_order_held = wrap
g.run([135], n=40)
for k, n in why.most_common(8):
    print(n, k)
