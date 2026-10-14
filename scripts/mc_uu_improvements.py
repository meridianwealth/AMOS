r"""The UU finder as ruled (CL-34) against the finder with the 2026-10-13/14 improvements folded in — simulated.

    py -3.14 scripts/mc_uu_improvements.py [--reps 30] [--workers 16] [--seed 20261014]

THE QUESTION (Hussain, 2026-10-14, in session): *"can we run a simulation against the current unknown unknown
finder and the one with these improvements folded in to analyse performance"*. The improvements came from three
questions the same session researched: a published-effect check before and after the blind look, targeting by
current conditions, and how the finder spreads its looks.

LEG 1 — FILING, on planted worlds where the truth is known. The worlds, the battery, the residual rule and the
attribution are `scripts/mc_uu_none_path.py`'s, unchanged, so the CURRENT arm reproduces 7d's measurement. Per
cell the battery and the attribution run ONCE and both arms read them (a paired comparison); only the residual
vocabulary and the filing differ.

  CURRENT     residual on the five in-vocabulary clusters; NONE lanes by rule A (residual) and rule B (top
              cluster outside the vocabulary); a PARTNER-led lead is held as microstructure-suspect.
  IMPROVED    the residual ALSO strips the clusters a published, replicated effect names (improvement 1); a lead
              whose top cluster is a published effect is filed PUBLISHED with its citation and routed to the known
              tiers, never to the sitting as a new shape and never on UU's proposer budget (improvements 2, 5).
              Two catalogues are run, because the VOL citation is weaker than the others:
                IMPROVED-A  PARTNER (Lo & MacKinlay 1990; Hou 2007), VOLUME (Llorente, Michaely, Saar & Wang 2002;
                            Bianchi, Babiak & Dickerson 2022) — grade A only
                IMPROVED-AV the same plus VOL (a volatility-conditioned mean; graded B here, the mapping is ours)

  The worlds' truths, chosen BEFORE the run: published-outside = LEADLAG, VOLUME-REV (and VOL-COND under AV);
  novel = CYCLE-11, TWO-LAG, SKEW-COND (and VOL-COND under A); in-vocabulary = TREND, REVERT-OU, TOM, BREAKOUT,
  DOW, AR1; null = NULL, GARCH, BOUNCE, REAL.

LEG 2 — THE QUEUE, on real crypto (improvements 6, 7). Every quarter 2018..2026 the coins whose own-return
dependence is significant (Ljung-Box Q over lags 1..5 on vol-standardised returns above chi-square(5)'s 95%
point) are the leads; a fixed budget of B leads is followed up. P-ORDER takes the strongest Q first (CL-34 as
ruled); TRAIT-ORDER takes the highest score of a ridge on the coin's traits against Bitcoin (beta, vol, Q now,
Q last quarter, return, zero-return share), fitted walk-forward on quarters whose outcome was known before the
decision. Outcome: the lead is still significant NEXT quarter. Q is a proxy for the finder's battery, which needs
1,860 bars and cannot be re-run per quarter — stated, not hidden.

Seeded; no clock; writes one JSON record under `artifacts/` and refuses to overwrite one (append-only).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import scripts.mc_uu_finder as F  # noqa: E402
import scripts.mc_uu_none_path as NP  # noqa: E402

VOCAB = NP.VOCAB_ALL
CATALOGUES = {"IMPROVED-A": ("PARTNER", "VOLUME"), "IMPROVED-AV": ("PARTNER", "VOLUME", "VOL"),
              "IMPROVED-A-CONFIRMED": ("PARTNER", "VOLUME")}
#: v2 (same day, after v1's run): a top-cluster match alone mis-routed 10-15% of NOVEL leads as published, because
#: attribution on a novel structure is noisy. CONFIRMED routes a lead PUBLISHED only when the residual, with the
#: published clusters stripped too, no longer fires — the published effect EXPLAINS the structure; where the
#: residual still fires, something beyond the published effect remains and the lead is NONE-WEAK (second look).
CONFIRM = ("IMPROVED-A-CONFIRMED",)
CITATIONS = {"PARTNER": "Lo & MacKinlay 1990; Hou 2007", "VOLUME": "Llorente et al. 2002; Bianchi et al. 2022",
             "VOL": "volatility-conditioned mean (grade B, mapping ours)"}
WORLDS = NP.NULLS + NP.IN_VOCAB + ("CYCLE-11", "TWO-LAG", "SKEW-COND", "VOL-COND", "VOLUME-REV", "LEADLAG")


def truth(world, arm):
    if world in NP.NULLS:
        return "null"
    if world in NP.IN_VOCAB:
        return "shape"
    cat = () if arm == "CURRENT" else CATALOGUES[arm]
    published = {"LEADLAG": "PARTNER", "VOLUME-REV": "VOLUME", "VOL-COND": "VOL"}
    if arm == "CURRENT":
        return "published" if world in ("LEADLAG", "VOLUME-REV") else "novel"   # scored on the A truths
    return "published" if world in published and published[world] in cat else "novel"


def file_lead(fired, top, pr, arm):
    if not fired:
        return "NO LEAD", False
    cat = () if arm == "CURRENT" else CATALOGUES[arm]
    if top in cat and (arm not in CONFIRM or pr > 0.05):
        return "PUBLISHED", False
    if top in cat:
        return "NONE-WEAK", False
    known = VOCAB + cat
    a, b = pr <= 0.05, top not in known
    lane = "NONE-STRONG" if (a and b) else ("NONE-WEAK" if (a or b) else "SHAPE")
    eligible = lane in ("SHAPE", "NONE-STRONG") and not (arm == "CURRENT" and top == "PARTNER")
    return lane, eligible


def run_cell(args):
    name, k, seed = args
    bases = NP._bases()
    rng = np.random.default_rng([seed, WORLDS.index(name), k])
    r, partner, vol = NP.world(rng, bases, name)
    _, pb = F.battery_p(r, partner, vol, rng, draws=NP.K)
    fired = pb <= 0.05
    _, imp, top, _, _ = F.attribute(r, partner, vol, rng)
    out = {"world": name, "rep": k, "p_batt": pb, "top": top}
    for arm in ("CURRENT",) + tuple(CATALOGUES):
        cat = () if arm == "CURRENT" else CATALOGUES[arm]
        pr = None
        if fired and (top not in cat or arm in CONFIRM):
            e = NP.project_residual(r, partner, vol, VOCAB + cat, seed=int(rng.integers(0, 2 ** 31)))
            pr, _ = NP.residual_battery_p(e, rng)
        lane, eligible = file_lead(fired, top, pr if pr is not None else 1.0, arm)
        out[arm] = {"lane": lane, "eligible": eligible, "p_resid": pr}
    return out


def score_leg1(rows):
    res = {}
    for arm in ("CURRENT",) + tuple(CATALOGUES):
        by = {"null": [], "shape": [], "published": [], "novel": []}
        for r in rows:
            by[truth(r["world"], arm)].append(r)
        def share(rs, pred):
            f = [x for x in rs if x[arm]["lane"] != "NO LEAD"]
            return (round(sum(pred(x) for x in f) / len(f), 3), len(f)) if f else (None, 0)
        new = lambda x: x[arm]["lane"].startswith("NONE")
        elig = [x for x in rows if x[arm]["eligible"]]
        res[arm] = {
            "null_any_lead": round(np.mean([x[arm]["lane"] != "NO LEAD" for x in by["null"]]), 3),
            "published_filed_as_NEW_shape": share(by["published"], new),
            "published_routed_PUBLISHED": share(by["published"], lambda x: x[arm]["lane"] == "PUBLISHED"),
            "novel_filed_NEW_any": share(by["novel"], new),
            "novel_filed_NONE_STRONG": share(by["novel"], lambda x: x[arm]["lane"] == "NONE-STRONG"),
            "in_vocab_false_NEW": share(by["shape"], new),
            "in_vocab_lost_to_PUBLISHED": share(by["shape"], lambda x: x[arm]["lane"] == "PUBLISHED"),
            "proposer_budget_share_on_published_or_null": round(
                sum(truth(x["world"], arm) in ("published", "null") for x in elig) / max(len(elig), 1), 3),
            "proposer_eligible_leads": len(elig)}
        res[arm]["per_world_lane_share"] = {
            w: {ln: round(np.mean([x[arm]["lane"] == ln for x in rows if x["world"] == w]), 3)
                for ln in ("NO LEAD", "SHAPE", "NONE-WEAK", "NONE-STRONG", "PUBLISHED")} for w in WORLDS}
    return res


# ------------------------------------------------------------------------------------------------ leg 2
# Leg 2's panel: 3-month windows per coin (LB5 on vol-standardised returns, return, vol, beta to BTC,
# zero-return share), built from the daily cache exactly as the 2026-10-14 reshuffle measurement did.
REPO = os.path.dirname(HERE)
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
    end = np.where(w)[0][-1]
    zl = s["z"][max(0, end - 1499):end + 1]; zl = zl[np.isfinite(zl)]
    qlong = lb(zl) if len(zl) >= 1400 else np.nan
    return {"Q": lb(s["z"][w]), "Qlong": qlong, "ret": float(r.sum()), "vol": float(r.std()), "beta": beta, "zero": zs}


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


def leg2(budget_per_quarter=(5, 10, 20)):
    """v2: leads = coins whose LONG-window dependence (1,500 bars, the finder's test span) is significant at the
    quarter's end — the finder's firing, by proxy. Three orders spend the budget: RULED (long-window strength,
    CL-34's p-order), CURRENT-Q (this quarter's strength, improvement 6) and TRAIT (improvement 7)."""
    S, W, months = build(3)
    rows = []
    for m in months:
        if m not in W or m + 3 not in W:
            continue
        names = sorted(n for n in set(W[m]) & set(W[m + 3]) if np.isfinite(W[m][n]["Qlong"]))
        if len(names) < 15:
            continue
        X = feats(W, m, names)
        rows.append({"m": m, "X": X, "y": rank01(np.array([W[m + 3][n]["Q"] for n in names])),
                     "q": np.array([W[m][n]["Q"] for n in names]),
                     "ql": np.array([W[m][n]["Qlong"] for n in names]),
                     "hit": np.array([W[m + 3][n]["Q"] for n in names]) > 11.07})
    out = {}
    for B in budget_per_quarter:
        got = {"RULED": [], "CURRENT_Q": [], "TRAIT": []}; base = []; leads = []
        for t in rows:
            train = [u for u in rows if u["m"] + 5 < t["m"]]
            idx = np.where(t["ql"] > 11.07)[0]
            if len(train) < 8 or len(idx) <= B:
                continue
            w = ridge(np.vstack([u["X"] for u in train]), np.concatenate([u["y"] for u in train]), 10.0)
            score = np.column_stack([np.ones(len(t["q"])), t["X"]]) @ w
            for key, s in (("RULED", t["ql"]), ("CURRENT_Q", t["q"]), ("TRAIT", score)):
                got[key].append(t["hit"][idx[np.argsort(-s[idx])][:B]].mean())
            base.append(t["hit"][idx].mean()); leads.append(len(idx))
        rec = {"quarters": len(base), "leads_median": int(np.median(leads)) if leads else 0,
               "all_leads_still_predictable_next_q": round(float(np.mean(base)), 3) if base else None}
        for key, v in got.items():
            rec[key] = round(float(np.mean(v)), 3) if v else None
        for key in ("CURRENT_Q", "TRAIT"):
            d = np.array(got[key]) - np.array(got["RULED"])
            if len(d) > 1:
                rec[f"{key}_minus_RULED"] = round(float(d.mean()), 3)
                rec[f"{key}_minus_RULED_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 3)
        out[f"budget_{B}"] = rec
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--leg", default="both", choices=("1", "2", "both"))
    a = ap.parse_args(argv)
    path = os.path.join(HERE, "..", "artifacts", f"mc_uu_improvements_v2_seed{a.seed}_reps{a.reps}_leg{a.leg}.json")
    if os.path.exists(path):
        raise SystemExit(f"refused: {os.path.normpath(path)} exists; change --seed or --reps")
    out = {"inputs": {"seed": a.seed, "reps": a.reps, "K": NP.K, "vocab": VOCAB, "catalogues": CATALOGUES,
                      "citations": CITATIONS, "worlds": WORLDS}}
    if a.leg in ("1", "both"):
        cells = [(w, k, a.seed) for w in WORLDS for k in range(a.reps)]
        with ProcessPoolExecutor(a.workers) as ex:
            rows = list(ex.map(run_cell, cells, chunksize=1))
        out["leg1"] = score_leg1(rows)
        out["leg1_rows"] = rows
    if a.leg in ("2", "both"):
        out["leg2"] = leg2()
    with open(path, "x", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != "leg1_rows"}, indent=1, default=str))
    print("wrote", os.path.normpath(path))


if __name__ == "__main__":
    main()
