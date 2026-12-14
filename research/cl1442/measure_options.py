"""CL-1442 step 1 (read-only): each option broken alone on the live cache.
A BREAK is a vendor split record whose date the ADJUSTED series crosses with
|z| >= 8 (split_adjust.NOISE_K, reused; z in the series' own robust daily sigma
over SIGMA_BARS = 60 bars before, the same window split_adjust uses), sigma
floored at 1e-4 so a flat stretch cannot make any move a break.
O1 refuse the series; O2 serve from the newest break's bar (cut, declared);
O3 serve the newest kept vintage with no break (else as O1).

Usage: py -3.14 research/cl1442/measure_options.py CACHE_DIR OUT.json
"""
import json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from measure_adjusted_split_breaks import rows, splits

K, BARS, FLOOR = 8.0, 60, 1e-4


def breaks(series, sp):
    dates = [x[0] for x in series]
    out = []
    for d, ratio in sp:
        i = next((k for k, x in enumerate(dates) if x >= d), None)
        if i is None or i < BARS + 1:
            continue
        lr = [math.log(series[k][1] / series[k - 1][1]) for k in range(i - BARS, i)]
        med = statistics.median(lr)
        sig = max(1.4826 * statistics.median(abs(x - med) for x in lr), FLOOR)
        z = math.log(series[i][1] / series[i - 1][1]) / sig
        if abs(z) >= K:
            out.append((i, dates[i], round(z, 1)))
    return out


def main(cache, out):
    kept = os.path.join(cache, "vintages", "kept")
    kept_names = os.listdir(kept) if os.path.isdir(kept) else []
    res = []
    for name in sorted(os.listdir(cache)):
        if name.endswith("_daily.csv"):
            stem, col = name[:-10], "value"
            try:
                side = json.load(open(os.path.join(cache, name[:-4] + ".provenance.json"), encoding="utf-8"))
            except Exception:
                continue
            if side.get("field") != "adjusted_close":
                continue
        elif name.endswith("_ohlcv.csv"):
            stem, col = name[:-10], "adjusted_close"
        else:
            continue
        sp = splits(cache, stem)
        if not sp:
            continue
        s = rows(os.path.join(cache, name), col)
        b = breaks(s, sp)
        if not b:
            continue
        cut = max(i for i, _, _ in b)
        clean = None
        for k in sorted(n for n in kept_names if n.startswith(name[:-4] + ".")):
            ks = rows(os.path.join(kept, k), col)
            # clean only where the vintage READS every broken record's date
            # (>= BARS+1 bars before it) and finds no break there
            need = [d for _, d, _ in b]
            kd = [x[0] for x in ks]
            reads = all(sum(1 for x in kd if x < d) >= BARS + 1 for d in need)
            if ks and reads and not breaks(ks, [(d, r) for d, r in sp if d in need]):
                clean = k
        res.append({"file": name, "bars": len(s), "breaks": b,
                    "O2_bars_lost": cut, "O2_served_from": s[cut][0],
                    "O2_frac_lost": round(cut / len(s), 3), "O3_clean_vintage": clean})
    json.dump(res, open(out, "w"), indent=1)
    files = len(res)
    print(files, "adjusted files with >= 1 break (O1 refuses each)")
    print("O2 bars lost: median frac", statistics.median(r["O2_frac_lost"] for r in res) if res else None,
          "| <=10y kept (served_from >= 2016):", sum(r["O2_served_from"] >= "2016" for r in res))
    print("O3 clean vintage exists:", sum(bool(r["O3_clean_vintage"]) for r in res))
    for r in res:
        print(r["file"], len(r["breaks"]), r["O2_served_from"], r["O2_frac_lost"], r["O3_clean_vintage"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
