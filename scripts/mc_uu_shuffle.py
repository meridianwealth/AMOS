"""(2026-10-14, R-UU-PUBLISHED-CHECK §4. Output: artifacts/mc_uu_shuffle_2026-10-14.json, seed 20261013; prints JSON to stdout.)

Can the whole-market regime predict the RESHUFFLE of crypto's most-predictable 20%? Read-only, seeded.

Windows of 3 calendar months (step 3 = quarterly, step 1 = monthly-stepped). For each coin and window:
LB5 on vol-standardised returns (Q), return, vol, beta to BTC, zero-return share (stale-price proxy).
Market regime at the END of window t, trailing information only:
  R1 BTC window return > 0; R2 BTC vol above its trailing median; R3 cross-section return dispersion
  above trailing median; R4 market-wide mean Q above trailing median.
Part A: does the reshuffle (rank corr / top-20% stay rate, t -> t+1) differ by regime?
Part B: walk-forward, predict next window's Q-rank: A naive (last Q rank), B pooled ridge on coin
features, C regime-relative ridge (features x regime). Score: top-20% hit rate and rank corr.
Part C: is persistence a stale-price (illiquid) effect? split by zero-return share.
"""
import glob, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M0, M1 = 2018 * 12, 2026 * 12 + 8          # months Jan-2018 .. Sep-2026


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
    return d, np.array(v)


def lb(z, K=5):
    z = z - z.mean(); n = len(z); den = (z * z).sum()
    if den <= 0 or n < 20:
        return np.nan
    rho = np.array([(z[k:] * z[:-k]).sum() / den for k in range(1, K + 1)])
    return n * (n + 2) * np.sum(rho ** 2 / (n - np.arange(1, K + 1)))


def rank01(x):
    return (np.argsort(np.argsort(x)) + 0.5) / len(x) - 0.5


def spearman(a, b):
    return np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1]


def series(p):
    d, px = load(p)
    r = np.diff(np.log(px)); d = d[1:]
    ok = np.isfinite(r) & (np.abs(r) < 0.5)
    d = [x for x, o in zip(d, ok) if o]; r = r[ok]
    if len(r) < 300:
        return None
    sd = np.array([np.nan] * 20 + [r[i - 20:i].std() for i in range(20, len(r))])
    with np.errstate(all="ignore"):
        z = r / sd
    mon = np.array([int(x[:4]) * 12 + int(x[5:7]) - 1 for x in d])
    return {"d": np.array(d), "r": r, "z": z, "mon": mon}


def window_stats(s, m, btc_by_date):
    w = (s["mon"] >= m) & (s["mon"] <= m + 2) & np.isfinite(s["z"])
    if w.sum() < 60:
        return None
    r = s["r"][w]
    tr = (s["mon"] > m + 2 - 12) & (s["mon"] <= m + 2)
    zs = float(np.mean(np.abs(s["r"][tr]) < 1e-12))
    b = np.array([btc_by_date.get(x, np.nan) for x in s["d"][w]]); ok = np.isfinite(b)
    beta = np.cov(r[ok], b[ok])[0, 1] / max(np.var(b[ok]), 1e-12) if ok.sum() > 30 else np.nan
    return {"Q": lb(s["z"][w]), "ret": float(r.sum()), "vol": float(r.std()), "beta": beta, "zero": zs}


def build(step):
    files = sorted(glob.glob(os.path.join(REPO, "data", "cache", "*_CC_daily.csv")))
    S = {os.path.basename(p)[:-10]: series(p) for p in files}
    S = {k: v for k, v in S.items() if v}
    btc = S["BTC-USD_CC"]; btc_by_date = dict(zip(btc["d"], btc["r"]))
    months = list(range(M0, M1 - 1, step))
    W = {}
    for m in range(M0 - 36, M1 - 1):
        row = {}
        for k, s in S.items():
            st = window_stats(s, m, btc_by_date)
            if st and np.isfinite(st["Q"]) and np.isfinite(st["beta"]):
                row[k] = st
        W[m] = row
    return S, W, months


def regimes(W, m):
    """Regime at the END of window m from window m and trailing windows only (never later)."""
    hist = [x for x in range(m - 36, m - 2, 1) if x in W and len(W[x]) >= 20]
    cur = W[m]
    if "BTC-USD_CC" not in cur or len(hist) < 12:
        return None
    btcv = lambda x: W[x]["BTC-USD_CC"]["vol"] if "BTC-USD_CC" in W[x] else np.nan
    disp = lambda x: float(np.std([v["ret"] for v in W[x].values()]))
    mq = lambda x: float(np.mean([v["Q"] for v in W[x].values()]))
    hv = np.array([btcv(x) for x in hist]); hv = hv[np.isfinite(hv)]
    return {"R1_btc_up": cur["BTC-USD_CC"]["ret"] > 0,
            "R2_btc_vol_high": cur["BTC-USD_CC"]["vol"] > np.median(hv),
            "R3_dispersion_high": disp(m) > np.median([disp(x) for x in hist]),
            "R4_market_predictability_high": mq(m) > np.median([mq(x) for x in hist])}


def feats(W, m, names):
    c = W[m]
    F = np.column_stack([rank01(np.array([c[n][k] for n in names])) for k in ("Q", "ret", "vol", "beta", "zero")])
    prev = [n for n in names]
    pq = np.array([W[m - 3][n]["Q"] if (m - 3) in W and n in W[m - 3] else np.nan for n in prev])
    pq = np.where(np.isfinite(pq), pq, np.nanmedian(pq) if np.isfinite(pq).any() else 0.0)
    return np.column_stack([F, rank01(pq)])


def ridge(X, y, lam=1.0):
    X1 = np.column_stack([np.ones(len(X)), X])
    I = np.eye(X1.shape[1]); I[0, 0] = 0
    return np.linalg.solve(X1.T @ X1 + lam * I, X1.T @ y)


def run(step):
    S, W, months = build(step)
    trans = []
    for m in months:
        if m + 3 not in W or m not in W:
            continue
        names = sorted(set(W[m]) & set(W[m + 3]))
        reg = regimes(W, m)
        if len(names) < 30 or reg is None:
            continue
        a = np.array([W[m][n]["Q"] for n in names]); b = np.array([W[m + 3][n]["Q"] for n in names])
        top = a >= np.quantile(a, 0.8)
        trans.append({"m": m, "names": names, "reg": reg, "rho": spearman(a, b),
                      "stay": float(np.mean(b[top] >= np.quantile(b, 0.8))),
                      "X": feats(W, m, names), "y": rank01(b),
                      "zero": np.array([W[m][n]["zero"] for n in names]), "a": a, "b": b})
    out = {"step_months": step, "transitions": len(trans), "coins_median": int(np.median([len(t["names"]) for t in trans]))}
    rng = np.random.default_rng(20261013)
    # Part A — reshuffle by regime, permutation p over transitions (block of 3 if monthly-stepped)
    A = {}
    rho = np.array([t["rho"] for t in trans]); stay = np.array([t["stay"] for t in trans])
    for key in trans[0]["reg"]:
        g = np.array([t["reg"][key] for t in trans])
        if g.all() or (~g).all():
            continue
        d_obs = rho[g].mean() - rho[~g].mean()
        blk = 3 if step == 1 else 1
        nb = int(np.ceil(len(g) / blk)); perm = []
        for _ in range(2000):
            idx = np.concatenate([np.arange(i * blk, min((i + 1) * blk, len(g))) for i in rng.permutation(nb)])[:len(g)]
            gp = g[idx]
            if gp.all() or (~gp).all():
                continue
            perm.append(rho[gp].mean() - rho[~gp].mean())
        A[key] = {"rank_corr_when_true": round(float(rho[g].mean()), 3), "rank_corr_when_false": round(float(rho[~g].mean()), 3),
                  "top20_stay_true": round(float(stay[g].mean()), 3), "top20_stay_false": round(float(stay[~g].mean()), 3),
                  "n_true": int(g.sum()), "n_false": int((~g).sum()),
                  "perm_p_two_sided": round(float(np.mean(np.abs(perm) >= abs(d_obs))), 3)}
    out["A_reshuffle_by_regime"] = A
    # Part B — walk-forward prediction of next window's Q-rank
    rk = list(trans[0]["reg"])
    res = {"A_naive": [], "B_pooled": [], "C_regime_relative": []}
    hits = {k: [] for k in res}
    for i, t in enumerate(trans):
        train = [u for u in trans if u["m"] + 5 < t["m"]]           # target window ended before t starts
        if len(train) < (8 if step == 3 else 24):
            continue
        def design(u, inter):
            X = u["X"]
            if not inter:
                return X
            R = np.array([u["reg"][k] for k in rk], float) - 0.5
            return np.column_stack([X] + [X * r for r in R])
        preds = {"A_naive": t["X"][:, 0]}
        for key, inter in (("B_pooled", False), ("C_regime_relative", True)):
            Xtr = np.vstack([design(u, inter) for u in train]); ytr = np.concatenate([u["y"] for u in train])
            w = ridge(Xtr, ytr, lam=10.0)
            preds[key] = np.column_stack([np.ones(len(t["y"])), design(t, inter)]) @ w
        for key, p in preds.items():
            res[key].append(spearman(p, t["y"]))
            pt = p >= np.quantile(p, 0.8); at = t["y"] >= np.quantile(t["y"], 0.8)
            hits[key].append(float(np.mean(at[pt])))
    B = {}
    for k in res:
        B[k] = {"rank_corr": round(float(np.mean(res[k])), 4), "top20_hit": round(float(np.mean(hits[k])), 4), "n_eval": len(res[k])}
    for k in ("B_pooled", "C_regime_relative"):
        d = np.array(hits[k]) - np.array(hits["A_naive"])
        B[k]["hit_minus_naive"] = round(float(d.mean()), 4); B[k]["hit_minus_naive_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d)) * (np.sqrt(3) if step == 1 else 1)), 4)
    d = np.array(hits["C_regime_relative"]) - np.array(hits["B_pooled"])
    B["C_minus_B_hit"] = round(float(d.mean()), 4); B["C_minus_B_hit_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d)) * (np.sqrt(3) if step == 1 else 1)), 4)
    out["B_walk_forward"] = B
    # Part C — stale-price check: persistence among liquid vs illiquid halves (by zero-return share)
    liq, ill = [], []
    for t in trans:
        z = t["zero"]; lo = z <= np.median(z)
        if lo.sum() >= 15 and (~lo).sum() >= 15:
            liq.append(spearman(t["a"][lo], t["b"][lo])); ill.append(spearman(t["a"][~lo], t["b"][~lo]))
    out["C_persistence_by_staleness"] = {"liquid_half_rank_corr": round(float(np.mean(liq)), 3), "liquid_se": round(float(np.std(liq) / np.sqrt(len(liq))), 3),
                                         "illiquid_half_rank_corr": round(float(np.mean(ill)), 3), "illiquid_se": round(float(np.std(ill) / np.sqrt(len(ill))), 3),
                                         "median_zero_share": round(float(np.median(np.concatenate([t["zero"] for t in trans]))), 4)}
    return out


if __name__ == "__main__":
    json.dump([run(3), run(1)], sys.stdout, indent=1)
