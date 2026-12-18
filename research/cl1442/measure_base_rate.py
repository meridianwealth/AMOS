"""CL-1442 dated return to step 3 (read-only): how often does an adjusted
daily series move |z| >= 8 (the break reading's line) on a bar that is NOT a
split record's? That rate is what a record bar would show with no vendor error
at all, so it prices a cut taken on the reading alone (O2'): expected false
cuts = rate x records read. It is an UPPER bound on the genuine rate: the
non-record bars also carry vendor errors no record names.

Same files and z as measure_options.py (robust sd over the 60 bars before,
floor 1e-4); bars within 3 of a record date are excluded.

Usage: py -3.14 research/cl1442/measure_base_rate.py CACHE_DIR OUT.json
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from measure_adjusted_split_breaks import rows, splits

K, BARS, FLOOR = 8.0, 60, 1e-4


def main(cache, out):
    tot = hit = files = 0
    per_era = {}
    tails = []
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
        s = rows(os.path.join(cache, name), col)
        if len(s) < BARS + 2:
            continue
        files += 1
        dates = [d for d, _ in s]
        px = np.array([v for _, v in s])
        lr = np.diff(np.log(px))                    # lr[k] = move into bar k+1
        rec_bars = set()
        for d, _r in splits(cache, stem):
            i = next((k for k, x in enumerate(dates) if x >= d), None)
            if i is not None:
                rec_bars.update(range(i - 3, i + 4))
        w = np.lib.stride_tricks.sliding_window_view(lr[:-1], BARS)  # w[j] = lr[j..j+59]
        med = np.median(w, axis=1)
        mad = np.median(np.abs(w - med[:, None]), axis=1)
        sd = np.maximum(1.4826 * mad, FLOOR)
        m = lr[BARS:]                               # move into bar j+BARS+1
        z = m / sd
        bars = np.arange(BARS + 1, BARS + 1 + len(z))
        keep = np.array([b not in rec_bars for b in bars])
        zk, bk = z[keep], bars[keep]
        big = np.abs(zk) >= K
        tot += len(zk)
        hit += int(big.sum())
        for b, zz in zip(bk[big], zk[big]):
            tails.append((name, dates[b], round(float(zz), 1)))
        for b, flag in zip(bk, big):
            era = dates[b][:3] + "0s"
            e = per_era.setdefault(era, [0, 0])
            e[0] += 1
            e[1] += int(flag)
    rate = hit / tot if tot else None
    res = {"files": files, "bars": tot, "z_ge_8": hit, "rate": rate,
           "per_era": {k: {"bars": v[0], "z_ge_8": v[1], "rate": v[1] / v[0]} for k, v in sorted(per_era.items())},
           "sample_tails": tails[:200]}
    json.dump(res, open(out, "w"), indent=1)
    print("files", files, "non-record bars", tot, "|z|>=8:", hit, "rate", rate)
    for k, v in res["per_era"].items():
        print(k, v)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
