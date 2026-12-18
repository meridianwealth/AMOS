"""CL-1442 dated return to step 3 (read-only): for every BREAK step 1 found
(measure_options.out.json: a vendor split record whose first bar on or after
its date moves |z| >= 8 in the adjusted series' own robust sd), which SECOND
reference can tell a vendor error from a genuine move on that bar?

K1 RATIO   the move is the record's own raw jump: |m - e| <= RESID_K * sd and
           |e| >= NOISE_MIN_LOG (split_adjust's noise rule, conditions 3-4,
           ruled under F70 and planted on adjusted worlds: 0 of 1,680 touched).
K2 INTRADAY the cached raw-or-adjusted intraday series (`_1h`, else `_15m`)
           reads the same session: m_int = log(last bar of the record bar's
           date / last bar of the date before). A correct adjusted daily
           agrees with one of the intraday's two possible states: raw
           (m = m_int - e) or adjusted (m = m_int), each within WITNESS_TOL
           * |e| (the witness's ruled 25% share). Neither -> the vendor's
           daily move is not the session's: CONFIRMED. Read only where
           |e| >= WITNESS_MIN_LOG (the witness's own floor).
K3 VINTAGE a kept vintage of the same file that reads the record bar (>= 61
           bars before) with |z| < 8: the vendor's own earlier print of the
           same session disagrees -> CONFIRMED.

e is the raw jump a split writes: -log(ratio), ratio = a/b of the record.

Usage: py -3.14 research/cl1442/measure_second_reference.py CACHE_DIR OPTIONS.json OUT.json
"""
import csv, json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from measure_adjusted_split_breaks import rows, splits

K, BARS, FLOOR = 8.0, 60, 1e-4
RESID_K, NOISE_MIN_LOG = 2.0, math.log(1.5)
WITNESS_TOL, WITNESS_MIN_LOG = 0.25, 0.1


def zat(series, i):
    lr = [math.log(series[k][1] / series[k - 1][1]) for k in range(i - BARS, i)]
    med = statistics.median(lr)
    sd = max(1.4826 * statistics.median(abs(x - med) for x in lr), FLOOR)
    m = math.log(series[i][1] / series[i - 1][1])
    return m, sd


def session_closes(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                v = float(r["value"])
            except (KeyError, TypeError, ValueError):
                continue
            if v > 0:
                out[r["date"][:10]] = v        # ascending file: last bar wins
    return out


def main(cache, options, out):
    kept = os.path.join(cache, "vintages", "kept")
    kept_names = os.listdir(kept) if os.path.isdir(kept) else []
    res = []
    for f in json.load(open(options, encoding="utf-8")):
        name = f["file"]
        daily = name.endswith("_daily.csv")
        stem = name[:-10]
        col = "value" if daily else "adjusted_close"
        s = rows(os.path.join(cache, name), col)
        dates = [x[0] for x in s]
        sp = splits(cache, stem)
        intr = None
        for iv in ("1h", "15m"):
            p = os.path.join(cache, f"{stem}_{iv}.csv")
            if os.path.exists(p):
                intr = (iv, session_closes(p))
                break
        for i, bdate, z in f["breaks"]:
            assert dates[i] == bdate, (name, i, bdate)
            recs = [r for d, r in sp if d <= bdate and d > dates[i - 1]]
            ratio = recs[-1] if recs else None
            e = -math.log(ratio)
            m, sd = zat(s, i)
            row = {"file": name, "bar": bdate, "z": z, "ratio": ratio,
                   "m": round(m, 4), "e": round(e, 4), "sd": round(sd, 5)}
            # K1
            row["K1"] = abs(e) >= NOISE_MIN_LOG and abs(m - e) <= RESID_K * sd
            row["K1_resid_sd"] = round(abs(m - e) / sd, 2)
            # K2
            row["K2"] = None
            if intr and abs(e) >= WITNESS_MIN_LOG:
                c = intr[1]
                prev = dates[i - 1]
                if bdate in c and prev in c:
                    mi = math.log(c[bdate] / c[prev])
                    tol = WITNESS_TOL * abs(e)
                    raw_ok = abs(m - (mi - e)) <= tol
                    adj_ok = abs(m - mi) <= tol
                    row.update(K2=not (raw_ok or adj_ok), K2_interval=intr[0],
                               K2_m_int=round(mi, 4), K2_raw_ok=raw_ok, K2_adj_ok=adj_ok)
                else:
                    row["K2_note"] = f"{intr[0]} does not hold {prev} and {bdate}"
            # K3
            vint = []
            for k in sorted(n for n in kept_names if n.startswith(name[:-4] + ".")):
                ks = rows(os.path.join(kept, k), col)
                kd = [x[0] for x in ks]
                j = next((q for q, d in enumerate(kd) if d >= bdate), None)
                if j is None or j < BARS + 1 or kd[j] != bdate or kd[j - 1] != dates[i - 1]:
                    continue
                km, ksd = zat(ks, j)
                vint.append({"vintage": k, "z": round(km / ksd, 1)})
            row["K3_vintages"] = vint
            row["K3"] = any(abs(v["z"]) < K for v in vint) if vint else None
            row["confirmed_by"] = [k for k in ("K1", "K2", "K3") if row[k]]
            res.append(row)
    json.dump(res, open(out, "w"), indent=1)
    n = len(res)
    conf = [r for r in res if r["confirmed_by"]]
    print(n, "breaks;", len(conf), "confirmed by a second reference;", n - len(conf), "unconfirmed")
    for k in ("K1", "K2", "K3"):
        print(k, "confirms", sum(bool(r[k]) for r in res), "| readable",
              sum(r[k] is not None for r in res) if k != "K1" else n)
    print("K2 readable but not confirming:", [(r["file"], r["bar"], r["K2_m_int"], r["m"], r["e"])
                                             for r in res if r["K2"] is False])
    files = {}
    for r in res:
        files.setdefault(r["file"], []).append(r)
    print("files:", len(files), "| with >=1 confirmed:", sum(any(x["confirmed_by"] for x in v) for v in files.values()),
          "| all breaks confirmed:", sum(all(x["confirmed_by"] for x in v) for v in files.values()))
    for r in res:
        print(r["file"], r["bar"], r["z"], r["ratio"], "m", r["m"], "e", r["e"],
              "resid_sd", r["K1_resid_sd"], "K2", r["K2"], r.get("K2_m_int"), "K3", r["K3"],
              [v["z"] for v in r["K3_vintages"]], "->", r["confirmed_by"] or "UNCONFIRMED")


if __name__ == "__main__":
    main(*sys.argv[1:4])
