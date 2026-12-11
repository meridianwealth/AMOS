# usage: py -3.14 -I <this> <live repo root> <code tree root>   (read only; R-CL1268-CL1290 section 2)
import csv, sys, pathlib, collections
sys.path.insert(0, sys.argv[2])
from adaptive_apex.data_vendors import split_records as sr
root = pathlib.Path(sys.argv[1]) / "data" / "cache"
by = collections.defaultdict(lambda: [0, 0, 0, 0.0])  # files, rows, rows_differ, max_rel
seen = 0
for p in sorted(root.glob("*_ohlcv.csv")):
    name = p.name[:-len("_ohlcv.csv")]
    parts = name.rsplit("_", 1)
    if len(parts) != 2: continue
    sym = parts[0].replace("_", ".") + "." + parts[1]
    if sym.upper().endswith(".US") or sr.applies_to(sym): continue
    cls = parts[1]
    with open(p, newline="", encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        if "adjusted_close" not in (r.fieldnames or []): continue
        st = by[cls]; st[0] += 1; seen += 1
        for row in r:
            try: c = float(row["close"]); a = float(row["adjusted_close"])
            except (TypeError, ValueError): continue
            st[1] += 1
            if c and abs(a - c) / abs(c) > 1e-9:
                st[2] += 1; st[3] = max(st[3], abs(a - c) / abs(c))
print("files", seen)
for k, v in sorted(by.items()):
    print(k, "files", v[0], "rows", v[1], "rows_differ", v[2], "max_rel", round(v[3], 6))
