"""Break test of R-F08-2: GATE vs RECORD, per prereg.md. Read-only on the repo; writes only beside this file."""
import json, math, os, random, sys, time, zlib
import numpy as np

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
from adaptive_apex.research import hansen_spa as HS            # noqa: E402
from adaptive_apex.research import cross_rule_door as XRD      # noqa: E402
from adaptive_apex.research.deflated_sharpe import minimum_track_record_length  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
ALPHA, BLOCK = HS.KC4_SIGNIFICANCE_LEVEL, HS.KC4_BLOCK_LENGTH
DRAWS = 199
G, CAND = 5, 1
T_DEV, T_HELD = 750, 375
RHO_W = 0.85


def boot_counts(T, rng):
    q = 1.0 / BLOCK
    i = rng.integers(0, T, size=DRAWS)
    C = np.zeros((DRAWS, T)); rows = np.arange(DRAWS)
    for _ in range(T):
        C[rows, i] += 1
        jump = rng.random(DRAWS) < q
        i = np.where(jump, rng.integers(0, T, size=DRAWS), (i + 1) % T)
    return C


def spa_core(D, C):
    T = D.shape[0]; mu = D.mean(0); B = C @ D / T
    var = ((B - mu) ** 2).mean(0) - ((B - mu).mean(0)) ** 2
    om = np.sqrt(T * np.maximum(var, 0.0)); om_safe = np.where(om > 0, om, np.inf)
    t = math.sqrt(T) * mu / om_safe
    thr = -(0.25 * T ** -0.25) * om
    g = np.where(mu >= thr, mu, 0.0)
    return t, math.sqrt(T) * (B - g) / om_safe


def p_global(t, Z, cols):
    stat = max(0.0, float(t[cols].max()))
    return float((np.maximum(0.0, Z[:, cols].max(1)) >= stat).mean())


def p_cand(t, Z, cols, c):
    tc = float(t[c])
    return float((np.maximum(0.0, Z[:, cols].max(1)) >= max(0.0, tc)).mean())


def parity(seed):
    """Vectorised arithmetic vs the estate's spa_test (KC4) and cross_rule_door.evaluate (door) on the same draws."""
    rng = np.random.default_rng(seed); out = []
    for P, T in ((3, 200), (6, 300), (8, 250)):
        D = rng.standard_normal((T, P * G)) * 0.01 + 0.0008 * rng.random(P * G)
        s = 4000 + P
        cand = D[:, CAND]; own = {f"g{j}": list(D[:, j]) for j in range(G) if j != CAND}
        res = HS.spa_test(candidate="c", candidate_returns=list(cand), pool_returns=own,
                          block_length=BLOCK, resamples=200, seed=s)
        others = {f"r{k}": list(D[:, k * G + CAND]) for k in range(1, P)}
        v = XRD.evaluate(candidate="c", candidate_dev=list(cand), own_grid_dev=own,
                         rules=XRD.RulePool(others), alpha=ALPHA, block_length=BLOCK,
                         resamples=200, seed=s, policy="GATE")
        r = random.Random(s); C = np.zeros((200, T))
        for b in range(200):
            for j in HS._stationary_bootstrap_indices(T, BLOCK, r):
                C[b, j] += 1
        t, Z = spa_core(D, C)
        ownc = list(range(G)); wide = ownc + [k * G + CAND for k in range(1, P)]
        pg, pc = p_global(t, Z, ownc), p_cand(t, Z, wide, CAND)
        out.append({"P": P, "kc4_estate": res.p_consistent, "kc4_vec": pg,
                    "door_estate": v.p_candidate, "door_vec": pc, "level_estate": v.level})
    ok = all(abs(o["kc4_estate"] - o["kc4_vec"]) < 1e-9 and abs(o["door_estate"] - o["door_vec"]) < 1e-9
             for o in out)
    return ok, out


def g1_mintrl(h):
    sr = h.mean() / h.std(ddof=1)
    if sr <= 0:
        return False
    d = h - h.mean(); m2 = (d ** 2).mean()
    sk = (d ** 3).mean() / m2 ** 1.5; ku = (d ** 4).mean() / m2 ** 2
    try:
        return len(h) >= minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=sk, kurtosis=ku)
    except Exception:
        return False


def draw_cell(w, rng):
    P = w["P"] if isinstance(w["P"], int) else int(rng.integers(w["P"][0], w["P"][1] + 1))
    T = T_DEV + T_HELD; rb = w["rho_b"]
    f = rng.standard_normal(T); u = rng.standard_normal((P, T)); e = rng.standard_normal((P, G, T))
    r = (math.sqrt(rb) * f[None, None, :] + math.sqrt(max(RHO_W - rb, 0.0)) * u[:, None, :]
         + math.sqrt(1 - max(RHO_W, rb)) * e) * 0.01
    if rb > RHO_W:          # near-duplicates: within-grid at least as tight as between
        r = (math.sqrt(rb) * f[None, None, :] + math.sqrt(1 - rb) * e) * 0.01
    edge = rng.random(P) < w["pi"]
    mu = np.where(edge, w["sr"] / math.sqrt(252) * 0.01, 0.0)
    drift = w.get("drift", 0.0) / math.sqrt(252) * 0.01
    r = r + mu[:, None, None] + drift
    return P, r, edge


def run_world(name, w, seed, n_cells, screen_s, strict=False, judged_only=False):
    rng = np.random.default_rng([seed, zlib.crc32(name.encode())])
    recs = []   # per cell: TP_R, FP_R, TP_G, FP_G, drift_R, drift_G, judged
    for _ in range(n_cells):
        P, r, edge = draw_cell(w, rng)
        dev = r[:, :, :T_DEV]; held = r[:, CAND, T_DEV:]
        cd = dev[:, CAND, :]
        tdev = cd.mean(1) / cd.std(1, ddof=1) * math.sqrt(T_DEV)
        reach = tdev > screen_s
        if judged_only:
            recs.append((0, 0, 0, 0, 0, 0, int(reach.sum()))); continue
        tp_r = fp_r = tp_g = fp_g = dr_r = dr_g = 0
        if reach.any():
            D = dev.reshape(P * G, T_DEV).T
            C = boot_counts(T_DEV, rng)
            t, Z = spa_core(D, C)
            cands = [j * G + CAND for j in range(P)]
            for j in np.where(reach)[0]:
                h = held[j]
                g1 = (h.mean() / h.std(ddof=1) * math.sqrt(len(h)) > 2.3263) if strict else g1_mintrl(h)
                if not g1:
                    continue
                own = list(range(j * G, j * G + G))
                if p_global(t, Z, own) > ALPHA:
                    continue
                rec_pass = True
                if P == 1 and w.get("prior", 0) == 0:
                    gate_pass = True        # door stands aside
                else:
                    wide = own + [c for c in cands if c not in own]
                    level = XRD.split_level(ALPHA, len(wide), w.get("prior", 0))
                    gate_pass = p_cand(t, Z, wide, j * G + CAND) <= level
                if w.get("drift", 0) > 0 and not edge[j]:
                    dr_r += rec_pass; dr_g += gate_pass
                elif edge[j]:
                    tp_r += rec_pass; tp_g += gate_pass
                else:
                    fp_r += rec_pass; fp_g += gate_pass
        recs.append((tp_r, fp_r, tp_g, fp_g, dr_r, dr_g, int(reach.sum())))
    return np.array(recs)


def summarise(a, seed):
    tp_r, fp_r, tp_g, fp_g, dr_r, dr_g, judged = a.sum(0)
    d_true, d_false = tp_r - tp_g, fp_r - fp_g
    R = d_true / d_false if d_false > 0 else (float("inf") if d_true > 0 else float("nan"))
    rng = np.random.default_rng(seed + 1)
    Rs, dts, dfs = [], [], []
    n = len(a)
    for _ in range(2000):
        s = a[rng.integers(0, n, n)].sum(0)
        dt, df = s[0] - s[2], s[1] - s[3]
        dts.append(dt); dfs.append(df)
        Rs.append(dt / df if df > 0 else (np.inf if dt > 0 else np.nan))
    Rs = np.clip(np.array(Rs, float), -1e6, 1e6); Rs_ok = Rs[~np.isnan(Rs)]
    ci = (float(np.quantile(Rs_ok, 0.025)), float(np.quantile(Rs_ok, 0.975))) if len(Rs_ok) else (None, None)
    ppv = lambda tp, fp: (tp / (tp + fp)) if tp + fp else None
    return {"cells": int(n), "mean_judged": round(float(judged) / n, 3),
            "TP_RECORD": int(tp_r), "FP_RECORD": int(fp_r), "TP_GATE": int(tp_g), "FP_GATE": int(fp_g),
            "drift_RECORD": int(dr_r), "drift_GATE": int(dr_g),
            "dTrue": int(d_true), "dFalse": int(d_false), "R": R, "R_ci95": ci,
            "dTrue_ci95": (float(np.quantile(dts, .025)), float(np.quantile(dts, .975))),
            "dFalse_ci95": (float(np.quantile(dfs, .025)), float(np.quantile(dfs, .975))),
            "PPV_RECORD": ppv(tp_r, fp_r), "PPV_GATE": ppv(tp_g, fp_g),
            "power_loss_rel": (d_true / tp_r) if tp_r else None,
            "fp_removed_rel": (d_false / fp_r) if fp_r else None}


CENTRAL = dict(P=(5, 9), rho_b=0.45, pi=0.05, sr=1.0)


def worlds():
    W = {"central": dict(CENTRAL)}
    for pi in (0.02, 0.10, 0.25):
        W[f"pi{pi}"] = dict(CENTRAL, pi=pi)
    for sr in (0.5, 1.5):
        W[f"sr{sr}"] = dict(CENTRAL, sr=sr)
    for rb in (0.2, 0.8):
        W[f"rho{rb}"] = dict(CENTRAL, rho_b=rb)
    W["g1strict"] = dict(CENTRAL, strict=True)
    W["A1_drift"] = dict(CENTRAL, drift=0.6)
    W["A2_neardup"] = dict(CENTRAL, rho_b=0.95)
    W["A3_prior30"] = dict(CENTRAL, prior=30)
    W["B1_search22"] = dict(CENTRAL, P=22, pi=0.0)
    return W


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 314159
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    n_cells = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
    ok, par = parity(seed)
    print("parity", ok, par, flush=True)
    if not ok:
        sys.exit(1)
    # calibrate the screen threshold ONCE on the central world (judged counts only)
    calib = {}
    for s in (0.0, 0.5, 1.0, 1.5):
        a = run_world("calib", CENTRAL, seed + 99, 1000, s, judged_only=True)
        calib[s] = float(a[:, 6].mean())
    target = 2.6
    s_pick = min(calib, key=lambda s: abs(calib[s] - target))
    print("calibration", calib, "picked", s_pick, flush=True)
    res = {"seed": seed, "parity": par, "calibration": calib, "screen_s": s_pick, "worlds": {}}
    for name, w in worlds().items():
        if only and name not in only:
            continue
        t0 = time.time()
        a = run_world(name, w, seed, n_cells, s_pick, strict=w.get("strict", False))
        res["worlds"][name] = dict(summarise(a, seed), params={k: v for k, v in w.items()})
        print(name, json.dumps(res["worlds"][name]), f"{time.time() - t0:.0f}s", flush=True)
    tag = f"results_seed{seed}" + ("_" + "_".join(only) if only else "") + f"_n{n_cells}.json"
    with open(os.path.join(OUT, tag), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
