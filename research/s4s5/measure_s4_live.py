"""S4/S5 section 46.3 note, step 1: which of round 5d's live step-applied
intraday records fall inside S4's scope (|log ratio| < WITNESS_MIN_LOG, the
noise rule alone deciding on HEAD), from research/cl1114/measure_o5d.out.json
and the live split files. Read-only."""
import csv, json, math, pathlib, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.series.split_adjust import WITNESS_MIN_LOG
from adaptive_apex.data_vendors.split_records import parse_ratio
L = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache\splits")
here = pathlib.Path(__file__).resolve().parent
d = json.load(open(here.parent / "cl1114" / "measure_o5d.out.json", encoding="utf-8"))
out = []
for sym, iv, rdate, head_v, head_by, *_rest in d["full"]["applied_by_step"]:
    p = L / (sym.replace("/", "-").replace(".", "_") + "_splits.csv")
    ratio = None
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r["date"][:10] == rdate[:10]:
            ratio = parse_ratio(r["split"])
    e = abs(math.log(ratio)) if ratio else None
    out.append({"symbol": sym, "interval": iv, "record": rdate, "ratio": ratio,
                "abs_log": round(e, 4) if e is not None else None,
                "in_s4_scope": e is not None and e < WITNESS_MIN_LOG,
                "head": [head_v, head_by]})
scope = [o for o in out if o["in_s4_scope"]]
res = {"applied_by_step": len(out), "in_s4_scope": len(scope),
       "scope_ratios": collections.Counter(round(o["ratio"], 4) for o in scope).most_common(),
       "scope_head": collections.Counter(tuple(o["head"]) for o in scope).most_common(),
       "rows": out}
json.dump(res, open(here / "measure_s4_live.out.json", "w", encoding="utf-8"), indent=1)
print({k: v for k, v in res.items() if k != "rows"})
