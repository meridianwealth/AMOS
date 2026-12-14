"""CL-1442 own-measurement leg (read-only): for every cached daily file whose
values are the vendor's ADJUSTED close (`*_daily.csv` with sidecar field
adjusted_close, and the adjusted_close column of `*_ohlcv.csv`), read the log
move across each vendor split record's date and express it in units of the
series' own robust daily sigma (MAD x 1.4826 of log returns over the 60 bars
before the record). A truly adjusted series crosses a split like any other
day; a split-sized z is the field NOT being adjusted there.

Usage: py -3.14 research/cl1442/measure_adjusted_split_breaks.py CACHE_DIR OUT.json
"""
import csv, json, math, os, sys, statistics


def rows(path, col):
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                v = float(r[col])
            except (KeyError, TypeError, ValueError):
                continue
            if v > 0:
                out.append((r["date"][:10], v))
    return out


def splits(cache, stem):
    p = os.path.join(cache, "splits", f"{stem}_splits.csv")
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                a, b = r["split"].split("/")
                out.append((r["date"][:10], float(a) / float(b)))
            except Exception:
                pass
    return out


def reading(series, d, ratio):
    dates = [x[0] for x in series]
    i = next((k for k, x in enumerate(dates) if x >= d), None)
    if i is None or i < 61:
        return None
    lr = [math.log(series[k][1] / series[k - 1][1]) for k in range(i - 60, i)]
    med = statistics.median(lr)
    sig = 1.4826 * statistics.median(abs(x - med) for x in lr) or 1e-9
    move = math.log(series[i][1] / series[i - 1][1])
    return {"date": dates[i], "ratio": ratio, "log_move": round(move, 4),
            "log_ratio": round(math.log(ratio), 4) if ratio > 0 else None,
            "sigma": round(sig, 5), "z": round(move / sig, 1)}


def main(cache, out):
    res = []
    for name in sorted(os.listdir(cache)):
        if name.endswith("_daily.csv"):
            stem, col = name[:-10], "value"
            side = os.path.join(cache, name[:-4] + ".provenance.json")
            try:
                if json.load(open(side, encoding="utf-8")).get("field") != "adjusted_close":
                    continue
            except Exception:
                continue
        elif name.endswith("_ohlcv.csv"):
            stem, col = name[:-10], "adjusted_close"
        else:
            continue
        sp = splits(cache, stem)
        if not sp:
            continue
        s = rows(os.path.join(cache, name), col)
        for d, ratio in sp:
            r = reading(s, d, ratio)
            if r:
                r["file"] = name
                res.append(r)
    big = [r for r in res if abs(r["z"]) >= 8]
    json.dump({"readings": len(res), "abs_z_ge_8": big}, open(out, "w"), indent=1)
    print(len(res), "readings;", len(big), "with |z| >= 8")
    for r in sorted(big, key=lambda r: r["z"]):
        print(r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
