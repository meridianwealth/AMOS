"""R-CL1114-1 section 22: S4's barred rows under a candidate - are the applications exact?
argv: candidate path, seeds... Design read on SEEN seeds."""
import sys, importlib.util, math, collections
ROOT = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, ROOT)
import adaptive_apex.series as pkg
spec = importlib.util.spec_from_file_location("adaptive_apex.series.split_adjust", sys.argv[1])
m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
pkg.split_adjust = m
from adaptive_apex.data_vendors import market_data as md
md.NON_US_ADJUSTED_DEFAULT = False
spec = importlib.util.spec_from_file_location("gate", ROOT + r"\scripts\mc_f70_data_acts.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
sa = g.sa
for seed in map(int, sys.argv[2:]):
    s = g.part_s(seed)
    small = [r for r in s["rows"] if r["state"] == "RAW" and r["off"] <= 3
             and r["z_nominal"] < 0.25 * sa.NOISE_K
             and (r.get("shape") != "intraday" or abs(math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]
    bad = [r for r in small if r["verdict"] == sa.APPLIED or r["changed"]]
    c = collections.Counter((r["shape"], r["ratio"], r["verdict"], bool(r["exact"])) for r in bad)
    print(seed, "small", len(small), "applied_or_changed", len(bad), dict(c))
