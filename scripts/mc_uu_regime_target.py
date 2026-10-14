"""(2026-10-14, R-UU-PUBLISHED-CHECK §3. Output: artifacts/mc_uu_regime_target_2026-10-14.json, seed 20261013; prints JSON to stdout.)

Does 'look where it is predictable NOW' carry into the next quarter? Read-only, seeded.

Per daily series and calendar quarter (2018Q1..2026Q3): Ljung-Box Q over lags 1..5 on
returns standardised by trailing 20-day vol (so a volatile quarter does not inflate it),
signed lag-1 autocorrelation, and the instrument's own trailing-252d vol tertile.
"""
import glob, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "2018-01-01", "2026-09-30"


def load(p):
    d, v = [], []
    for l in open(p, encoding="utf-8").read().splitlines()[1:]:
        a = l.split(",")
        try:
            x = float(a[1])
        except Exception:
            continue
        if x > 0:
            d.append(a[0]); v.append(x)
    return np.array(d), np.array(v)


def lb(z, K=5):
    z = z - z.mean(); n = len(z); den = (z * z).sum()
    if den <= 0:
        return np.nan, np.nan
    rho = np.array([(z[k:] * z[:-k]).sum() / den for k in range(1, K + 1)])
    return n * (n + 2) * np.sum(rho ** 2 / (n - np.arange(1, K + 1))), rho[0]


def per_series(p):
    d, px = load(p)
    if len(px) < 400:
        return None
    r = np.diff(np.log(px)); d = d[1:]
    ok = np.isfinite(r) & (np.abs(r) < 0.5); r, d = r[ok], d[ok]
    sd20 = np.array([np.nan] * 20 + [r[i - 20:i].std() for i in range(20, len(r))])
    z = r / sd20
    vol252 = np.array([np.nan] * 252 + [r[i - 252:i].std() for i in range(252, len(r))])
    out = {}
    q = np.array([s[:4] + "Q" + str((int(s[5:7]) - 1) // 3 + 1) for s in d])
    for qq in np.unique(q[(d >= START) & (d <= END)]):
        m = (q == qq) & np.isfinite(z)
        if m.sum() < 50:
            continue
        Q, r1 = lb(z[m])
        i0 = np.where(m)[0][0]
        hist = vol252[max(0, i0 - 1000):i0]; hist = hist[np.isfinite(hist)]
        cur = vol252[i0]
        tert = None if (len(hist) < 250 or not np.isfinite(cur)) else int(np.searchsorted(np.quantile(hist, [1 / 3, 2 / 3]), cur))
        out[qq] = (Q, r1, tert, len(r[m]) and float(np.sum(r[m])))
    return out


def spearman(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]


def main():
    files = sorted(glob.glob(os.path.join(REPO, "data", "cache", "*_daily.csv")))
    data = {}
    for p in files:
        nm = os.path.basename(p)[:-10]
        try:
            s = per_series(p)
        except Exception:
            s = None
        if s:
            data[nm] = s
    quarters = sorted({qq for s in data.values() for qq in s})
    cls = lambda n: "CC" if n.endswith("_CC") else ("FOREX" if n.endswith("_FOREX") else "EQ")
    res = {"series": len(data), "quarters": len(quarters)}
    rng = np.random.default_rng(20261013)
    # Q1: persistence of predictability, lookback L quarters -> next quarter
    for L in (1, 2, 4):
        rows = {"all": [], "CC": [], "FOREX": [], "EQ": []}
        hit = {"all": [], "CC": [], "FOREX": [], "EQ": []}
        sgn = []
        for i in range(L, len(quarters)):
            past, nxt = quarters[i - L:i], quarters[i]
            names = [n for n in data if nxt in data[n] and all(p in data[n] for p in past)]
            if len(names) < 30:
                continue
            for g in rows:
                nn = names if g == "all" else [n for n in names if cls(n) == g]
                if len(nn) < 20:
                    continue
                a = np.array([np.mean([data[n][p][0] for p in past]) for n in nn])
                b = np.array([data[n][nxt][0] for n in nn])
                rows[g].append(spearman(a, b))
                top = a >= np.quantile(a, 0.8)
                hit[g].append(float(np.mean(b[top] >= np.quantile(b, 0.8))))
            if L == 1:
                a = np.array([data[n][quarters[i - 1]][1] for n in names]); b = np.array([data[n][nxt][1] for n in names])
                sgn.append(np.mean(np.sign(a) == np.sign(b)))
        res[f"persist_L{L}"] = {g: {"rank_corr_mean": float(np.mean(v)) if v else None,
                                    "rank_corr_se": float(np.std(v) / np.sqrt(len(v))) if v else None,
                                    "top20_stays_top20": float(np.mean(hit[g])) if hit[g] else None,
                                    "n_quarters": len(v)} for g, v in rows.items()}
        if L == 1:
            res["lag1_sign_same_next_quarter"] = float(np.mean(sgn))
    # Q2: predictability by own vol tertile; and tertile persistence
    byt = {0: [], 1: [], 2: []}; trans = np.zeros((3, 3))
    for n, s in data.items():
        qs = sorted(s)
        for j, qq in enumerate(qs):
            Q, r1, t, _ = s[qq]
            if t is not None and np.isfinite(Q):
                byt[t].append(Q)
            if j and t is not None and s[qs[j - 1]][2] is not None:
                trans[s[qs[j - 1]][2], t] += 1
    res["meanQ_by_vol_tertile(null=5)"] = {k: [float(np.mean(v)), len(v)] for k, v in byt.items()}
    res["share_Q_over_chi2_95(11.07)_by_tertile"] = {k: float(np.mean(np.array(v) > 11.07)) for k, v in byt.items()}
    res["tertile_stays_next_quarter"] = [float(trans[i, i] / trans[i].sum()) for i in range(3)]
    # Q3: crypto cross-section mean Q by BTC's previous-quarter return sign (market state)
    btc = data.get("BTC-USD_CC", {})
    st = {"up": [], "down": []}
    for i in range(1, len(quarters)):
        pq, qq = quarters[i - 1], quarters[i]
        if pq not in btc:
            continue
        v = [data[n][qq][0] for n in data if cls(n) == "CC" and qq in data[n]]
        if len(v) >= 20:
            st["up" if btc[pq][3] > 0 else "down"].append(float(np.mean(v)))
    res["crypto_meanQ_after_btc_up_vs_down_quarter"] = {k: [float(np.mean(v)) if v else None, len(v)] for k, v in st.items()}
    # Q4: break-test — selection leak. Null GARCH-t series; select top 20% by last-quarter Q,
    # then run a full-window test whose window CONTAINS that quarter, vs a window that does not.
    from math import exp
    def chi2_sf5(x):
        # survival of chi2 df=5
        from math import sqrt, erfc, pi
        s = sqrt(x)
        return erfc(s / sqrt(2)) + sqrt(2 / pi) * exp(-x / 2) * (s + s ** 3 / 3)
    N, T, Qn = 4000, 1860, 63
    sel_in, all_in, sel_out = [], [], []
    for k in range(N):
        e = rng.standard_t(5, T + Qn) / np.sqrt(5 / 3)
        h = np.empty(T + Qn); x = np.empty(T + Qn); h[0] = 1
        for t in range(T + Qn):
            if t:
                h[t] = 0.05 + 0.10 * x[t - 1] ** 2 + 0.85 * h[t - 1]
            x[t] = np.sqrt(h[t]) * e[t]
        sd = np.array([np.nan] * 20 + [x[i - 20:i].std() for i in range(20, len(x))]); z = x / sd
        Qsel, _ = lb(z[T - Qn:T])
        Qfull_in, _ = lb(z[T - 1500:T]); Qfull_out, _ = lb(z[T:T + Qn])
        all_in.append(chi2_sf5(Qfull_in)); sel_in.append((Qsel, chi2_sf5(Qfull_in), chi2_sf5(Qfull_out)))
    qs = np.array([a for a, _, _ in sel_in]); top = qs >= np.quantile(qs, 0.8)
    pin = np.array([b for _, b, _ in sel_in]); pout = np.array([c for _, _, c in sel_in])
    res["breaktest_selection_leak"] = {
        "size_all_full_window": float(np.mean(np.array(all_in) <= 0.05)),
        "size_selected_window_contains_selection_quarter": float(np.mean(pin[top] <= 0.05)),
        "size_selected_next_quarter_only": float(np.mean(pout[top] <= 0.05)),
        "size_unselected_next_quarter_only": float(np.mean(pout[~top] <= 0.05))}
    json.dump(res, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
