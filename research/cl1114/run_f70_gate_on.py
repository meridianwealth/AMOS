import sys, importlib.util
ROOT = r"C:\dev\AdaptiveApex\wt-A7"; sys.path.insert(0, ROOT)
if sys.argv[1] != "head":
    import adaptive_apex.series as pkg
    spec = importlib.util.spec_from_file_location("adaptive_apex.series.split_adjust", sys.argv[1])
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); pkg.split_adjust = m
from adaptive_apex.data_vendors import market_data as md
md.NON_US_ADJUSTED_DEFAULT = False
spec = importlib.util.spec_from_file_location("gate", ROOT + r"\scripts\mc_f70_data_acts.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
for seed in map(int, sys.argv[2:]):
    r = g.run(seed); print(seed, {k: v for k, v in r["ok"].items()})
