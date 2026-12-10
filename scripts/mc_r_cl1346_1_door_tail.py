"""Gate for R-CL1346-1 (F18 / CL-1346, session A2): which one-sided p of the creation door is valid in BHY's tail
on the estate's own door series: door_p (A), the capped batch-means t (E1), or the aggregated door (E2)?
Pre-registered in `research/R-CL1346-1-door-p-tail.md` section 5 (commit eebb71a0) BEFORE this file existed.

Imports no estate module: A, E1 and E2 are implemented here exactly as section 4 states them, so a build cannot
move what this measures. Reads `research/cl1346_runs/rebuilt.json.gz` (both hashes checked). Prints to stdout;
writes nothing.

    py -3.14 scripts/mc_r_cl1346_1_door_tail.py            # seeds 1346 (fixed) then 20261210 (fresh)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.signal import lfilter
from scipy.special import ndtr
from scipy.stats import t as tdist

REPO = Path(__file__).resolve().parents[1]
INPUT = REPO / "research" / "cl1346_runs" / "rebuilt.json.gz"
GZ_SHA = "c8aff9be831a60811f3b26e5547604890e3b0bbd1573bda4798d56dd0525e851"
JSON_SHA16 = "0f089d248b8b9947"

R24 = {
    "red": ["t(2.5) plant: door_p over-rejects above 1.5x at 1e-4 (the defect, planted)",
            "store null: door_p over-rejects at 2e-5 (step 1: 27.7x daily)"],
    "green": ["IID normal twin: A, E1, E2 within [0.7, 1.3] at 1e-3",
              "E2 at most 1.5x at 1e-4 on t(2.5) and AR(1), and valid on the store null"],
    "same_path": "the candidates' p functions, one implementation each, applied to every world",
    "seeds": {"fixed": [1346], "fresh": [20261210]},
}
SEEDS = (1346, 20261210)
L = 20
R_NULL = 50_000
R_POW = 5_000
R_CTRL = 2_000_000
N_CTRL = 2_000
ALPHAS = (1e-2, 1e-3, 1e-4, 2e-5)
AGG = 64            # E2: about 64 aggregated observations
K_CAP = 100.0       # E1: p = 1 above this raw kurtosis
K_BM = 8            # E1: batch-means blocks
BPY = {"1d": 252, "4h": 6 * 365, "8h": 3 * 365, "1h": 24 * 365, "15m": 96 * 365}
CANDS = ("A", "E1", "E2")


# ------------------------------------------------------------------ the candidates (section 4, exactly)
def _moments(X):
    n = X.shape[1]
    m = X.mean(axis=1)
    D = X - m[:, None]
    v0 = (D * D).mean(axis=1)
    sd1 = np.sqrt(v0 * n / (n - 1))
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = np.where(sd1 > 0, m / sd1, 0.0)
        s0 = np.sqrt(v0)
        Z = D / np.where(s0 > 0, s0, 1.0)[:, None]
        Z2 = Z * Z
        sk = np.where(s0 > 0, (Z2 * Z).mean(axis=1), 0.0)
        ku = np.where(s0 > 0, (Z2 * Z2).mean(axis=1), 3.0)
    return sr, sk, ku, n


def _psr_p(sr, sk, ku, n):
    """1 - PSR(SR, 0): `deflated_sharpe.probabilistic_sharpe` with NON-excess kurtosis; variance <= 0 -> no reject."""
    denom = 1.0 - sk * sr + (ku - 1.0) / 4.0 * sr * sr
    with np.errstate(divide="ignore", invalid="ignore"):
        z = sr * math.sqrt(n - 1) / np.sqrt(denom)
    return np.where(denom > 0, ndtr(-z), 1.0)


def p_all(X):
    sr, sk, ku, n = _moments(X)
    a = _psr_p(sr, sk, ku, n)
    m = n // K_BM
    B = X[:, n - K_BM * m:].reshape(X.shape[0], K_BM, m).mean(axis=2)
    mb, sb = B.mean(axis=1), B.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(sb > 0, mb / (sb / math.sqrt(K_BM)), 0.0)
    e1 = np.where(ku > K_CAP, 1.0, tdist.sf(t, K_BM - 1))
    g = n // AGG
    if g < 2:
        e2 = a
    else:
        Y = X[:, n - AGG * g:].reshape(X.shape[0], AGG, g).sum(axis=2)
        e2 = _psr_p(*_moments(Y))
    return {"A": a, "E1": e1, "E2": e2}


# ------------------------------------------------------------------ draws
def _cbb(rng, draws, n, Lb):
    nb = -(-n // Lb)
    starts = rng.integers(0, n, size=(draws, nb))
    return ((starts[:, :, None] + np.arange(Lb)[None, None, :]) % n).reshape(draws, nb * Lb)[:, :n]


def _count(gen, R, n, alphas):
    cnt = {c: [0] * len(alphas) for c in CANDS}
    step = max(1, 1_500_000 // n)
    done = 0
    while done < R:
        c = min(step, R - done)
        ps = p_all(gen(c))
        for k, p in ps.items():
            for j, a in enumerate(alphas):
                cnt[k][j] += int(np.sum(p <= a))
        done += c
    return cnt


def run_cell(args):
    seed, ci, x, bpy = args
    x = np.asarray(x, dtype=float)
    n = len(x)
    xc = x - x.mean()
    rng0 = np.random.default_rng([seed, ci, 1])
    null = _count(lambda c: xc[_cbb(rng0, c, n, L)], R_NULL, n, ALPHAS)
    pw = None
    if bpy == 252:
        drift = x.std(ddof=1) / math.sqrt(bpy)
        rng1 = np.random.default_rng([seed, ci, 3])
        pw = _count(lambda c: (xc + drift)[_cbb(rng1, c, n, L)], R_POW, n, (1e-3, 2e-5))
    return ci, null, pw


def run_ctrl(args):
    seed, name, job, R = args
    rng = np.random.default_rng([seed, 9000 + {"normal": 0, "t2.5": 1, "ar1": 2}[name], job])

    def gen(c):
        if name == "normal":
            return rng.standard_normal((c, N_CTRL))
        if name == "t2.5":
            return rng.standard_t(2.5, size=(c, N_CTRL))
        e = rng.standard_normal((c, N_CTRL + 200))
        return lfilter([1.0], [1.0, -0.3], e, axis=1)[:, 200:]
    return name, _count(gen, R, N_CTRL, ALPHAS)


# ------------------------------------------------------------------ scoring
def _load():
    raw = INPUT.read_bytes()
    gz = hashlib.sha256(raw).hexdigest()
    body = gzip.decompress(raw)
    js = hashlib.sha256(body).hexdigest()[:16]
    if gz != GZ_SHA or js != JSON_SHA16:
        raise SystemExit(f"REFUSED: input hash mismatch (gz {gz[:16]}, json {js})")
    reb = json.loads(body.decode("utf-8"))
    cells = []
    for i, r in enumerate(reb):
        if not r.get("ok") or r.get("n_rebuilt", 0) < 30:
            continue
        xs = r["series"]
        if max(xs) == min(xs):
            continue
        n = len(xs)
        art = (r["max_abs_bar"] > 0.5
               or abs(r["sr_rebuilt"] - (r["sharpe_per_bar"] or 0.0)) * math.sqrt(n) > 0.5
               or not r["n_match"])
        cells.append((i, r, art))
    return cells


def _ratio(counts, R, j, a):
    return sum(c[j] for c in counts) / (len(counts) * R * a)


def _cb_upper(counts, R, j, a, seed):
    rng = np.random.default_rng([seed, 77])
    arr = np.array([c[j] for c in counts], dtype=float)
    k = len(arr)
    rs = [arr[rng.integers(0, k, k)].sum() / (k * R * a) for _ in range(1000)]
    return float(np.percentile(rs, 97.5))


def one_seed(seed, cells, pool):
    print(f"\n===== seed {seed} =====")
    jobs = sorted([(seed, i, r["series"], BPY[r["interval"]]) for i, r, _ in cells], key=lambda j: -len(j[2]))
    res = {ci: (nu, pw) for ci, nu, pw in pool.imap_unordered(run_cell, jobs)}
    meta = {i: (r["interval"], art) for i, r, art in cells}
    valid = {}
    for grp in ("daily", "intraday"):
        ids = [i for i in res if (meta[i][0] == "1d") == (grp == "daily")]
        print(f"-- {grp}: cells {len(ids)}, R {R_NULL} each (CBB L {L})")
        for cand in CANDS:
            counts = [res[i][0][cand] for i in ids]
            parts, ok = [], True
            for j, a in enumerate(ALPHAS):
                r = _ratio(counts, R_NULL, j, a)
                up = _cb_upper(counts, R_NULL, j, a, seed)
                parts.append(f"{a:g}: {r:6.2f} (cb97.5 {up:6.2f})")
                if a in (1e-4, 2e-5):
                    ok &= r <= 1.5 and up <= 3.0
            clean = [res[i][0][cand] for i in ids if not meta[i][1]]
            cr = _ratio(clean, R_NULL, 3, 2e-5) if clean else float("nan")
            print(f"   {cand:3s} " + " | ".join(parts) + f" | clean cells 2e-5 {cr:.2f} | valid {ok}")
            valid[(grp, cand)] = ok
    pw = {}
    dids = [i for i in res if res[i][1] is not None]
    for cand in CANDS:
        tot = len(dids) * R_POW
        p3 = sum(res[i][1][cand][0] for i in dids) / tot
        p5 = sum(res[i][1][cand][1] for i in dids) / tot
        pw[cand] = p5
        print(f"   power daily SR 1.0 ({len(dids)} cells x {R_POW}): {cand} p<=1e-3 {p3:.3f}  p<=2e-5 {p5:.3f}")
    ctrl = {}
    for name in ("normal", "t2.5", "ar1"):
        jobsc = [(seed, name, j, R_CTRL // 16) for j in range(16)]
        tot = {c: [0] * len(ALPHAS) for c in CANDS}
        for _, cnt in pool.imap_unordered(run_ctrl, jobsc):
            for c in CANDS:
                tot[c] = [x + y for x, y in zip(tot[c], cnt[c])]
        R = (R_CTRL // 16) * 16
        ctrl[name] = {c: [tot[c][j] / (R * a) for j, a in enumerate(ALPHAS)] for c in CANDS}
        print(f"   control {name} (n {N_CTRL}, {R} draws): " + "; ".join(
            f"{c} " + "/".join(f"{v:.2f}" for v in ctrl[name][c]) for c in CANDS) + "  (ratios at 1e-2/1e-3/1e-4/2e-5)")
    plant = ctrl["t2.5"]["A"][2] > 1.5
    twin = all(0.7 <= ctrl["normal"][c][1] <= 1.3 for c in CANDS)
    e2_ctrl = ctrl["t2.5"]["E2"][2] <= 1.5 and ctrl["ar1"]["E2"][2] <= 1.5
    v = lambda c: valid[("daily", c)] and valid[("intraday", c)]          # noqa: E731
    e2_pow = pw["E2"] >= 0.5 * pw["A"]
    if v("E2") and e2_ctrl and e2_pow:
        adopt = "E2"
    elif v("E1"):
        adopt = "E1"
    else:
        adopt = "E3"
    print(f"   plant t(2.5) door_p > 1.5 at 1e-4: {plant}; twin in [0.7,1.3]: {twin}; E2 controls: {e2_ctrl}; "
          f"E2 valid {v('E2')}, E1 valid {v('E1')}; E2 power >= half of A: {e2_pow}")
    print(f"   ADOPT {adopt}")
    return plant and twin, adopt


def main() -> int:
    cells = _load()
    print(f"cells {len(cells)} (artefact-flagged {sum(1 for c in cells if c[2])}); input hashes OK")
    with Pool(16) as pool:
        out = [one_seed(s, cells, pool) for s in SEEDS]
    (ok1, a1), (ok2, a2) = out
    if not (ok1 and ok2) or a1 != a2:
        print(f"\nRED: plant/twin {ok1}/{ok2}, adoption fixed {a1} fresh {a2}")
        return 1
    if a1 == "E2":
        print("\nGREEN: E2 adopted on both seeds")
        return 0
    print(f"\nAMBER: {a1} adopted on both seeds")
    return 2


if __name__ == "__main__":
    sys.exit(main())
