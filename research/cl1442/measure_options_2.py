"""CL-1442 dated return to step 3 (read-only): O2'' (candidate_adjusted_breaks_2)
on the live cache, both arms - (a) cut CONFIRMED and UNREFERENCED breaks, (b)
cut CONFIRMED only - beside O2' (every break cut), on the same 32 files.

Usage: py -3.14 research/cl1442/measure_options_2.py CACHE_DIR OPTIONS.json OUT.json
"""
import json, os, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from measure_adjusted_split_breaks import rows, splits
from measure_second_reference import session_closes
import candidate_adjusted_breaks_2 as c2


def main(cache, options, out):
    kept = os.path.join(cache, "vintages", "kept")
    kept_names = os.listdir(kept) if os.path.isdir(kept) else []
    res = []
    for f in json.load(open(options, encoding="utf-8")):
        name = f["file"]
        stem = name[:-10]
        col = "value" if name.endswith("_daily.csv") else "adjusted_close"
        s = rows(os.path.join(cache, name), col)
        recs = splits(cache, stem)
        intr = None
        for iv in ("1h", "15m"):
            p = os.path.join(cache, f"{stem}_{iv}.csv")
            if os.path.exists(p):
                intr = session_closes(p)
                break
        vint = [rows(os.path.join(kept, k), col)
                for k in sorted(n for n in kept_names if n.startswith(name[:-4] + "."))]
        row = {"file": name, "bars": len(s), "O2p_served_from": f["O2_served_from"],
               "O2p_frac_lost": f["O2_frac_lost"]}
        for arm, flag in (("a", True), ("b", False)):
            c2.CUT_UNREFERENCED = flag
            r = c2.read(s, recs, intr, vint)
            again = c2.read(c2.cut(s, r), recs, intr, vint)
            row[arm] = {"state": r.state, "served_from": r.served_from,
                        "frac_lost": round(r.withheld / len(s), 3),
                        "breaks": [(b.date, b.z, b.state, b.by) for b in r.breaks],
                        "served_breaks": [(b.date, b.state) for b in again.breaks]}
        res.append(row)
    c2.CUT_UNREFERENCED = True
    json.dump(res, open(out, "w"), indent=1)
    for arm in ("a", "b"):
        cutn = [r for r in res if r[arm]["state"] == "CUT"]
        lost = [r[arm]["frac_lost"] for r in res]
        served_false = sum(len([b for b in r[arm]["served_breaks"] if b[1] != "REFUTED"]) for r in res)
        print(f"arm ({arm}): files cut {len(cutn)}/{len(res)}; frac lost median {statistics.median(lost)};"
              f" breaks left in served series (not refuted): {served_false};"
              f" files keeping < 10y (served_from >= 2016): {sum(1 for r in cutn if r[arm]['served_from'] >= '2016')}")
    print("O2': files cut", len(res), "frac lost median", statistics.median(r["O2p_frac_lost"] for r in res))
    for r in res:
        print(r["file"], "O2'", r["O2p_served_from"], r["O2p_frac_lost"], "| a", r["a"]["served_from"],
              r["a"]["frac_lost"], "| b", r["b"]["served_from"], r["b"]["frac_lost"],
              "|", [(d, st[0], by) for d, z, st, by in r["a"]["breaks"]])


if __name__ == "__main__":
    main(*sys.argv[1:4])
