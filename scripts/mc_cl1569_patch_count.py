"""R-CL1569-1 step 4 gate (F359 / CL-1569): which effective patch count, and which partition,
may P-R15 and P-R20 read on patch baskets now that the tail linkage 0.85 cuts nothing?

Pre-registration: research/R-CL1569-1-fabric-linkage-scope.md section 4, commit 692650c31,
committed before this file existed. This gate implements that section and nothing else; the
nearest-correlation repair and the Li & Ji / Nyholt formulas live HERE ONLY until Hussain rules.

    py -3.14 scripts/mc_cl1569_patch_count.py <live root> <universe json> [--draws 8]

Reads the live cache read-only (the W-OURS world and the reported live reading). Writes nothing;
the caller keeps stdout as the record.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import secrets
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.compliance.shortlist import clusters as shortlist_clusters  # noqa: E402
from adaptive_apex.research.family_collinearity import participation_ratio  # noqa: E402
from adaptive_apex.research.tail_correlation import tail_clusters, tail_correlations  # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402

R24 = {
    "PREREG": "692650c31",
    "M": 48, "N_DAYS": 2600, "LATE_FROM": 36, "LATE_START": 1300, "T_DF": 4, "SCALE": 0.01,
    "WORLDS": {
        "W-IND": None,
        "W-B4": (4, 12, 0.60, 0.10),
        "W-B12": (12, 4, 0.80, 0.15),
        "W-B24": (24, 2, 0.70, 0.20),
        "W-FAC": ("equi", 0.30),
        "W-OURS": "live",
    },
    "PARTITION_WORLDS": ("W-IND", "W-B4", "W-B12", "W-B24"),
    "TRUTH_DRAWS": 200_000, "ALPHA_P": 0.05 / 48,
    "FIXED_SEED": 20261223, "DRAWS": 8,
    "COUNT_BAND": math.log(1.5), "P_IND": 0.9, "P_BLOC": 0.8,
    "HIGHAM_TOL": 1e-9, "HIGHAM_MAXIT": 1000,
    "C0_LINKAGE": 0.85, "P3_LINKAGE": 0.70,
}
M = R24["M"]
IDS = [f"p{i:02d}" for i in range(M)]


# ---- the sources' formulas and Higham's repair (gate only) ----------------------------------
def nearest_corr(a: np.ndarray) -> np.ndarray:
    """Higham (2002) Algorithm 3.3, W = I: Dykstra-corrected alternating projections onto the
    PSD cone (S) and the unit-diagonal set (U). Returns `a` unchanged if already a correlation
    matrix."""
    a = (a + a.T) / 2
    if np.allclose(np.diag(a), 1.0) and np.linalg.eigvalsh(a)[0] >= -1e-12:
        return a
    y, ds = a.copy(), np.zeros_like(a)
    for _ in range(R24["HIGHAM_MAXIT"]):
        r = y - ds
        w, v = np.linalg.eigh(r)
        x = (v * np.maximum(w, 0)) @ v.T
        ds = x - r
        y_new = x.copy()
        np.fill_diagonal(y_new, 1.0)
        if np.linalg.norm(y_new - y, np.inf) / max(np.linalg.norm(y_new, np.inf), 1e-300) <= R24["HIGHAM_TOL"]:
            y = y_new
            break
        y = y_new
    return (y + y.T) / 2


def li_ji(ev) -> float:
    return float(sum((1.0 if abs(l) >= 1 else 0.0) + (abs(l) - math.floor(abs(l))) for l in ev))


def nyholt(ev) -> float:
    ev = np.asarray(ev, float)
    return float(1 + (len(ev) - 1) * (1 - ev.var(ddof=1) / len(ev)))


# ---- worlds and truth ------------------------------------------------------------------------
def planted(spec):
    """(Sigma, planted blocs or None)."""
    if spec is None:
        return np.eye(M), tuple((p,) for p in IDS)
    if spec[0] == "equi":
        s = np.full((M, M), spec[1]); np.fill_diagonal(s, 1.0)
        return s, None
    k, size, within, between = spec
    s = np.full((M, M), between)
    blocs = []
    for b in range(k):
        idx = list(range(b * size, (b + 1) * size))
        s[np.ix_(idx, idx)] = within
        blocs.append(tuple(IDS[i] for i in idx))
    np.fill_diagonal(s, 1.0)
    return s, tuple(blocs)


def factor(sigma: np.ndarray) -> np.ndarray:
    """A square root F with F F' = Sigma, by eigen-decomposition. Correction 1 (first run, exit 1
    before any line was printed): Cholesky refuses the Higham-repaired live matrix, which is PSD but
    SINGULAR, as Higham's Theorem 2.5 says the nearest correlation matrix generally is."""
    w, v = np.linalg.eigh((sigma + sigma.T) / 2)
    return v * np.sqrt(np.maximum(w, 0.0))


def m_true(sigma: np.ndarray, rng: np.random.Generator) -> float:
    from statistics import NormalDist
    z_crit = NormalDist().inv_cdf(1 - R24["ALPHA_P"])
    L = factor(sigma)
    hits, left = 0, R24["TRUTH_DRAWS"]
    while left:
        n = min(left, 20_000)
        z = rng.standard_normal((n, M)) @ L.T
        hits += int((z.max(axis=1) > z_crit).sum())
        left -= n
    fwer = hits / R24["TRUTH_DRAWS"]
    return math.log(1 - fwer) / math.log(1 - R24["ALPHA_P"])


DAYS = []
_d = dt.date(2010, 1, 4)
while len(DAYS) < R24["N_DAYS"]:
    if _d.weekday() < 5:
        DAYS.append(_d.isoformat())
    _d += dt.timedelta(days=1)


def history(sigma: np.ndarray, rng: np.random.Generator) -> dict:
    L = factor(sigma)
    n = R24["N_DAYS"]
    g = rng.standard_normal((n, M)) @ L.T
    w = np.sqrt(R24["T_DF"] / rng.chisquare(R24["T_DF"], size=(n, 1)))
    r = g * w * R24["SCALE"]
    out = {}
    for i, p in enumerate(IDS):
        start = R24["LATE_START"] if i >= R24["LATE_FROM"] else 0
        out[p] = {DAYS[t]: float(r[t, i]) for t in range(start, n)}
    return out


# ---- the estimators, through the estate's code where it exists ---------------------------------
def pair_matrices(series: dict):
    keys = sorted(series)
    ix = {k: i for i, k in enumerate(keys)}
    full, tail = np.eye(len(keys)), np.eye(len(keys))
    for x in tail_correlations(series):
        i, j = ix[x.symbol_a], ix[x.symbol_b]
        full[i, j] = full[j, i] = x.full_sample_correlation
        if x.correlation is not None:  # R-CL-25: an unmeasured pair asserts no link
            tail[i, j] = tail[j, i] = x.correlation
    return full, tail


def estimate(series: dict) -> tuple:
    full, tail = pair_matrices(series)
    ev_full = np.linalg.eigvalsh(nearest_corr(full))[::-1]
    ev_tail = np.linalg.eigvalsh(nearest_corr(tail))[::-1]
    onc = cluster_trials(series).clusters
    counts = {
        "C0": len(tail_clusters(series, linkage=R24["C0_LINKAGE"])),
        "C1": li_ji(ev_full),
        "C2": li_ji(ev_tail),
        "C3": nyholt(ev_full),
        "C4": participation_ratio(list(ev_full)),
        "C5": len(onc),
    }
    parts = {
        "P0": tail_clusters(series, linkage=R24["C0_LINKAGE"]),
        "P1": shortlist_clusters(series),
        "P2": onc,
        "P3": tail_clusters(series, linkage=R24["P3_LINKAGE"]),
    }
    return counts, parts


def mates(blocs) -> dict:
    out = {}
    for b in blocs:
        for p in b:
            out[p] = frozenset(set(b) - {p})
    return out


def exact_share(est, truth) -> float:
    me, mt = mates(est), mates(truth)
    return sum(1 for p in IDS if me.get(p) == mt[p]) / M


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


# ---- live baskets (read-only) ---------------------------------------------------------------
def live_baskets(root: Path, universe: Path) -> dict:
    from adaptive_apex.prospecting.diversification import basket_returns
    from adaptive_apex.prospecting.emission import cache_only_series_provider
    from adaptive_apex.prospecting.universe_graph import load
    snap = load(str(universe))
    prov = cache_only_series_provider(root / "data" / "cache")
    ps = {}
    for n in snap.all_nodes:
        s = prov(n)
        if s and len(s) > 1:
            ps.setdefault(n.patch_id, {})[n.instrument] = s
    return {p: b for p, m in ps.items() if (b := basket_returns(m))}


def run_seed(seed: int, worlds: dict, draws: int, lines: list) -> dict:
    rng = np.random.default_rng(seed)
    res = {}
    for name, (sigma, truth) in worlds.items():
        mt = m_true(sigma, rng)
        cnt = {c: [] for c in ("C0", "C1", "C2", "C3", "C4", "C5")}
        par = {p: [] for p in ("P0", "P1", "P2", "P3")}
        t0 = time.time()
        for _ in range(draws):
            c, p = estimate(history(sigma, rng))
            for k, v in c.items():
                cnt[k].append(v)
            if truth is not None:
                for k, v in p.items():
                    par[k].append(exact_share(v, truth))
        err = {k: med([abs(math.log(max(v, 1e-9) / mt)) for v in vs]) for k, vs in cnt.items()}
        res[name] = {"m_true": mt, "err": err, "cnt": cnt,
                     "par": {k: med(v) for k, v in par.items() if v}}
        lines.append(f"seed {seed} {name}: M_true {mt:.2f} ({time.time() - t0:.0f}s)")
        for k in cnt:
            vs = cnt[k]
            lines.append(f"  {k}: median {med(vs):6.2f} [{min(vs):6.2f}, {max(vs):6.2f}]  count error {err[k]:.3f}"
                         f"  {'PASS' if err[k] <= R24['COUNT_BAND'] else 'fail'}")
        if res[name]["par"]:
            lines.append("  partition exact-mates median: " + ", ".join(
                f"{k} {v:.3f}" for k, v in res[name]["par"].items()))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("live_root")
    ap.add_argument("universe")
    ap.add_argument("--draws", type=int, default=R24["DRAWS"])
    a = ap.parse_args(argv)
    lines = [f"R-CL1569-1 step 4 gate, pre-registration {R24['PREREG']}", f"R24 = {R24!r}"]

    live = live_baskets(Path(a.live_root), Path(a.universe))
    lkeys = sorted(live)
    lfull, _ = pair_matrices(live)
    sigma_ours = nearest_corr(lfull)
    lines.append(f"live baskets {len(lkeys)}; W-OURS Sigma repaired: min eigenvalue "
                 f"{np.linalg.eigvalsh(lfull)[0]:.3f} -> {np.linalg.eigvalsh(sigma_ours)[0]:.3e}")
    if len(lkeys) != M:
        lines.append(f"VOID: the live universe has {len(lkeys)} baskets, the pre-registration fixed M = {M}")
        print("\n".join(lines))
        return 2
    worlds = {}
    for name, spec in R24["WORLDS"].items():
        worlds[name] = (sigma_ours, None) if spec == "live" else planted(spec)

    fresh = secrets.randbits(32)
    lines.append(f"fixed seed {R24['FIXED_SEED']}, fresh seed {fresh}")
    by_seed = {s: run_seed(s, worlds, a.draws, lines) for s in (R24["FIXED_SEED"], fresh)}

    band = R24["COUNT_BAND"]
    passes = {c: all(by_seed[s][w]["err"][c] <= band for s in by_seed for w in worlds)
              for c in ("C0", "C1", "C2", "C3", "C4", "C5")}

    # plants: the run is VOID if any fails
    plants = {
        "RED C0 fails D1 on W-B12": all(by_seed[s]["W-B12"]["err"]["C0"] > band for s in by_seed),
        "GREEN C0 within band on W-IND": all(by_seed[s]["W-IND"]["err"]["C0"] <= band for s in by_seed),
        "ORACLE passes D1": all(abs(math.log(by_seed[s][w]["m_true"] / by_seed[s][w]["m_true"])) <= band
                                for s in by_seed for w in worlds),
        "CONSTANT 2 fails D1": not all(abs(math.log(2 / by_seed[s][w]["m_true"])) <= band
                                       for s in by_seed for w in worlds),
    }
    lines.append("PLANTS: " + "; ".join(f"{k} {'ok' if v else 'FAILED'}" for k, v in plants.items()))
    void = not all(plants.values())

    p1 = all(by_seed[s]["W-IND"]["par"]["P1"] >= R24["P_IND"]
             and all(by_seed[s][w]["par"]["P1"] >= R24["P_BLOC"] for w in ("W-B4", "W-B12", "W-B24"))
             for s in by_seed)
    lines.append("D1 count passes: " + ", ".join(f"{c} {'PASS' if v else 'fail'}" for c, v in passes.items()))
    if passes["C2"]:
        d2 = "RECOMMEND C2"
    elif passes["C1"]:
        d2 = "RECOMMEND C1"
    else:
        d2 = ("NO HONEST COUNT YET; C0 stays flagged. Passing: "
              + (", ".join(c for c, v in passes.items() if v) or "none"))
    lines.append(f"D2: {d2}")
    lines.append(f"D3 P1 partition: {'PASS' if p1 else 'fail'}")
    lines.append(f"D4: {'RECOMMEND P1' if p1 else 'P0 stays, its flag read as no partition'}")

    # reported, not gated: the live reading
    lc, lp = estimate(live)
    lines.append("LIVE (reported): " + ", ".join(f"{k} {v:.2f}" for k, v in lc.items()))
    big = max(lp["P1"], key=len)
    lines.append(f"LIVE P1 partition: {len(lp['P1'])} blocs; largest {len(big)}: {list(big)}")
    lines.append("VERDICT: VOID (a plant failed)" if void else "VERDICT: VALID")
    print("\n".join(lines))
    return 2 if void else 0


if __name__ == "__main__":
    raise SystemExit(main())
