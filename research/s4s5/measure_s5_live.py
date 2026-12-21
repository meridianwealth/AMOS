"""S4/S5 section 46.3 note, step 1: what each S5 wording would let the live
adjusted readers serve. `adjusted_source.resolve` (CL-1442 build c02ff031) over
every stem with a live split file, the cut switch read both ways. Read-only."""
import json, pathlib, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.series import adjusted_source as A
from adaptive_apex.series import adjusted_breaks as ab
L = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache")
stems = sorted({p.name[:-len("_splits.csv")] for p in (L / "splits").glob("*_splits.csv")})
rows = []
for s in stems:
    ab.CUT_SERVED = True
    on = A.resolve(s, L)
    if not on.breaks:
        continue
    ab.CUT_SERVED = False
    off = A.resolve(s, L)
    served_subset = set(map(tuple, on.rows)) <= set(map(tuple, off.rows))
    first = on.rows[0][0] if on.rows else None
    rows.append({"stem": s, "state": on.breaks["state"], "served_from": on.breaks["served_from"],
                 "withheld": on.breaks["withheld"], "kinds": [b["state"] for b in on.breaks["breaks"]],
                 "by": [b["by"] for b in on.breaks["breaks"]],
                 "byte_identical": on.rows == off.rows, "served_subset_of_vendor": served_subset,
                 "cut_at_a_record_bar": on.breaks["state"] != "CUT" or first == on.breaks["served_from"],
                 "declared": "breaks" in on.as_record()})
cut = [r for r in rows if r["state"] == "CUT"]
res = {"stems": len(stems), "with_breaks": len(rows), "cut": len(cut),
       "A_byte_identity_red": sum(not r["byte_identical"] for r in rows),
       "B_ratio_applied_red": sum(not r["served_subset_of_vendor"] for r in rows),
       "C_undeclared_or_off_record_red": sum(not (r["served_subset_of_vendor"] and r["declared"]
                                                and r["cut_at_a_record_bar"]) for r in rows),
       "cut_by_reference": collections.Counter(r["by"][r["kinds"].index("CONFIRMED")] if "CONFIRMED" in r["kinds"] else "UNREFERENCED" for r in cut).most_common(),
       "rows": rows}
json.dump(res, open(pathlib.Path(__file__).with_suffix(".out.json"), "w", encoding="utf-8"), indent=1)
print({k: v for k, v in res.items() if k != "rows"})
