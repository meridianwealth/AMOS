"""CL-1442 own-measurement leg 2 (read-only): which split-date breaks in vendor
adjusted series are NEW against an earlier kept vintage of the same file, and
which the vendor has always served. Reads data/cache/vintages/kept/<stem>_<kind>.<digest>.csv
beside the current file, with the reading of measure_adjusted_split_breaks.py
(|z| >= 8, z in the series' own robust daily sigma over the 60 bars before).

Usage: py -3.14 research/cl1442/measure_break_vintages.py CACHE_DIR OUT.json
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from measure_adjusted_split_breaks import rows, splits, reading


def z_at(path, col, sp):
    s = rows(path, col)
    return {d: (reading(s, d, r) or {}).get("z") for d, r in sp}


def main(cache, out):
    kept = os.path.join(cache, "vintages", "kept")
    res = []
    for name in sorted(os.listdir(kept)):
        stem_kind, digest, ext = name.rsplit(".", 2)
        if stem_kind.endswith("_daily"):
            stem, col, cur = stem_kind[:-6], "value", stem_kind + ".csv"
            side = os.path.join(cache, stem_kind + ".provenance.json")
            try:
                if json.load(open(side, encoding="utf-8")).get("field") != "adjusted_close":
                    continue
            except Exception:
                continue
        elif stem_kind.endswith("_ohlcv"):
            stem, col, cur = stem_kind[:-6], "adjusted_close", stem_kind + ".csv"
        else:
            continue
        sp = splits(cache, stem)
        if not sp or not os.path.exists(os.path.join(cache, cur)):
            continue
        old = z_at(os.path.join(kept, name), col, sp)
        new = z_at(os.path.join(cache, cur), col, sp)
        for d in old:
            o, n = old[d], new.get(d)
            if o is None or n is None:
                continue
            if (abs(n) >= 8) != (abs(o) >= 8):
                res.append({"kept": name, "record": d, "z_kept": o, "z_now": n,
                            "kept_mtime": os.path.getmtime(os.path.join(kept, name))})
    json.dump(res, open(out, "w"), indent=1)
    print(len(res), "records whose break state differs between a kept vintage and the current file")
    for r in res:
        print(r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
