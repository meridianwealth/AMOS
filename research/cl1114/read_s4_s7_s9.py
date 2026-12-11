"""Scratch: run mc_f70_data_acts S/S7/S9 parts with the O2'' draft split_adjust injected; list failing rows."""
import sys, importlib.util, json, collections, math
ROOT = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, ROOT)
mode = sys.argv[1]  # draft | head
seed = int(sys.argv[2])
if mode != "head":
    import adaptive_apex.series as pkg
    spec = importlib.util.spec_from_file_location("adaptive_apex.series.split_adjust", sys.argv[3])
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
    pkg.split_adjust = m
from adaptive_apex.data_vendors import market_data as md
md.NON_US_ADJUSTED_DEFAULT = False
spec = importlib.util.spec_from_file_location("gate", ROOT + r"\scripts\mc_f70_data_acts.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
sa = g.sa
print("by_witness_step present:", hasattr(sa, "BY_WITNESS_STEP"))
s = g.part_s(seed); js = g.judge_s(s)
print("S4", js["S4"])
small = [r for r in s["rows"] if r["state"] == "RAW" and r["off"] <= 3 and r["z_nominal"] < 0.25 * sa.NOISE_K
         and (r.get("shape") != "intraday" or abs(math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]
bad4 = [r for r in small if r["verdict"] == sa.APPLIED or r["changed"]]
print(" S4 small", len(small), "bad", len(bad4), collections.Counter((r["shape"], r["ratio"], r["verdict"]) for r in bad4))
s7 = g.part_s7(seed); j7 = g.judge_s7(s7)
print("S7", j7["S7"], {k: v for k, v in j7["_counts"].items()})
rows = s7["rows"]
adj = [r for r in rows if r["state"] == "ADJ"]
need = sa.WITNESS_GAP + 3
adjbad = [r for r in adj if r["verdict"] == sa.APPLIED or r["values_changed"] or (r["verdict"] == sa.PENDING and r["n"] - r["lag"] >= need)]
print(" S7a bad", len(adjbad), collections.Counter((r["ratio"], r["variant"], r["verdict"], r["by"]) for r in adjbad).most_common(12))
seen = [r for r in rows if r["state"] == "RAW" and r["ref"] == sa.APPLIED]
def safe(r):
    if r["verdict"] == sa.APPLIED: return r["bar"] == r["ref_bar"] and r["exact"] is True
    if r["verdict"] == sa.PENDING: return r["kept"] <= r["ref_index"]
    return False
jumps = [r for r in seen if not safe(r)]
print(" S7b jumps", len(jumps), collections.Counter((r["ratio"], r["variant"], r["verdict"], r["by"], r["n"], r["lag"]) for r in jumps).most_common(15))
print(" S7c wrongadj", collections.Counter((r["ratio"], r["variant"], r["by"]) for r in seen if r["verdict"] == sa.ALREADY_ADJUSTED).most_common(10))
for r in jumps[:4]: print("  ex", r)
s9 = g.part_s9(seed); j9 = g.judge_s9(s9)
print("S9", j9["S9"], j9["_counts"])
rows = s9["rows"]
raw_un = [r for r in rows if r["state"] == "RAW" and r["ref"] == sa.APPLIED and r["unrescaled_now"] and r["discernible"]]
young = [r for r in raw_un if r["n"] < sa.WITNESS_GAP + 3]
bad = [r for r in young if not ((r["verdict"] == sa.APPLIED and r["exact"]) or r["verdict"] == sa.PENDING)]
print(" S9a bad", len(bad), collections.Counter((r["ratio"], r["u"], r["n"], r["verdict"], r["by"]) for r in bad).most_common(15))
adjb = [r for r in rows if r["state"] == "ADJ" and (r["verdict"] == sa.APPLIED or r["changed"] and r["verdict"] != sa.PENDING)]
print(" S9b bad", len(adjb), collections.Counter((r["ratio"], r["u"], r["verdict"], r["by"]) for r in adjb).most_common(10))
twb = [r for r in rows if r["u"] == 0 and r["by"] == sa.BY_WITNESS_UNRESCALED]
print(" S9c bad", len(twb))
