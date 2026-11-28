"""R-F77-4 STALE_DAYS: real calendar staleness of cached daily series (read-only)."""
import os, sys, csv, json, datetime as dt, bisect, collections
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(REPO, "data", "cache")
KS = (3, 5, 7, 10, 14)
START, END = dt.date(2016, 1, 1), dt.date(2026, 10, 13)
TODAY = dt.date(2026, 10, 14)


def dates_of(path, col="date"):
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                out.append(dt.date.fromisoformat(r[col][:10]))
            except Exception:
                pass
    return sorted(set(out))


def gaps(ds, nights):
    res = []
    for D in nights:
        i = bisect.bisect_left(ds, D)
        res.append((D, (D - ds[i - 1]).days if i else None))
    return res


def klass(stem):
    return stem.rsplit("_", 1)[-1]


def main():
    nights = [START + dt.timedelta(i) for i in range((END - START).days + 1)]
    rec_nights = [dt.date(y, 10, 13) + dt.timedelta(j) for y in range(2016, 2026) for j in range(31)]
    by = collections.defaultdict(lambda: {"series": 0, "nights": 0, "over": collections.Counter(),
                                          "rec_nights": 0, "rec_over": collections.Counter(),
                                          "max": (0, None, None), "worst": []})
    today_lag = collections.defaultdict(list)
    names = sorted(n for n in os.listdir(CACHE) if n.endswith("_daily.csv"))
    for n in names:
        stem = n[:-10]
        try:
            ds = dates_of(os.path.join(CACHE, n))
        except Exception:
            continue
        if not ds:
            continue
        k = klass(stem)
        today_lag[k].append(((TODAY - ds[-1]).days, stem, ds[-1].isoformat()))
        if ds[0] > START or ds[-1] < dt.date(2026, 10, 8):
            continue                      # healthy over the whole window only
        b = by[k]; b["series"] += 1
        for D, g in gaps(ds, nights):
            b["nights"] += 1
            for kk in KS:
                if g > kk: b["over"][kk] += 1
            if g > b["max"][0]:
                b["max"] = (g, stem, D.isoformat())
        for D, g in gaps(ds, rec_nights):
            b["rec_nights"] += 1
            for kk in KS:
                if g > kk: b["rec_over"][kk] += 1
        # worst gaps of this series (> 7)
        prev = None
        for d in ds:
            if prev and d >= START and (d - prev).days > 6:
                b["worst"].append(((d - prev).days, stem, prev.isoformat(), d.isoformat()))
            prev = d
    out = {}
    for k, b in sorted(by.items()):
        w = sorted(b["worst"], reverse=True)
        # a record night D after bar prev and before next bar d has gap D-prev; the
        # largest such gap is (d - prev) when D = d. Distribution of interior gaps:
        hol = collections.Counter((x[2][5:7]) for x in w)
        out[k] = {"healthy_series": b["series"], "nights": b["nights"],
                  "P_gap_gt_k": {kk: round(b["over"][kk] / b["nights"], 6) for kk in KS},
                  "record_nights": b["rec_nights"],
                  "record_nights_P_gt_k": {kk: round(b["rec_over"][kk] / max(b["rec_nights"], 1), 6) for kk in KS},
                  "max_gap": b["max"],
                  "bar_gaps_over_6d": len(w), "bar_gaps_over_6d_by_start_month": dict(sorted(hol.items())),
                  "worst5": w[:5]}
    lag = {}
    for k, v in sorted(today_lag.items()):
        vs = sorted(x[0] for x in v)
        lag[k] = {"series": len(vs), "lag_median": vs[len(vs) // 2],
                  "share_lag_gt_k": {kk: round(sum(x > kk for x in vs) / len(vs), 4) for kk in KS},
                  "max": max(v)}
    # the five reference series, through the record's own reader
    from scripts.mc_family_collinearity import _cached_series, CL18_STEMS
    ref = {}
    for label, stem in sorted(CL18_STEMS.items()):
        s = _cached_series(stem, CACHE)
        ds = sorted(set(dt.date.fromisoformat(str(r[0])[:10]) for r in s))
        dd = dates_of(os.path.join(CACHE, f"{stem}_daily.csv"))
        row = {"reader_last": ds[-1].isoformat(), "daily_last": dd[-1].isoformat()}
        for D in (dt.date(2026, 10, 13), dt.date(2026, 10, 14), dt.date(2027, 10, 13)):
            i = bisect.bisect_left(ds, D)
            row[f"reader_gap_on_{D}"] = (D - ds[i - 1]).days
        g = [x for _D, x in gaps(dd, nights)]
        row["daily_P_gap_gt_k_2016_2026"] = {kk: round(sum(x > kk for x in g) / len(g), 6) for kk in KS}
        row["daily_max_gap"] = max(g)
        rg = [x for _D, x in gaps(dd, rec_nights)]
        row["daily_record_nights_max_gap"] = max(rg)
        prev = None; worst = []
        for d in dd:
            if prev and d >= START and (d - prev).days > 4:
                worst.append(((d - prev).days, prev.isoformat(), d.isoformat()))
            prev = d
        row["daily_bar_gaps_over_4d"] = sorted(worst, reverse=True)[:6]
        ref[label] = row
    res = {"by_class": out, "today_lag_vs_2026_10_14": lag, "reference": ref}
    json.dump(res, open(os.path.join(HERE, "r4_results.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
