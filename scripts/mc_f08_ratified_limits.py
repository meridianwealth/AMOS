r"""R-F08-2's two ratified limits (ledger addendum 715), gated on the SHIPPED module; and CL-254's re-measure.

    py -3.14 scripts/mc_f08_ratified_limits.py [--seed 20261015] [--plant NAME] [--only I1,I2,...] [--write]

Run exactly as `artifacts/f08_ratified_limits_2026-10-15/preregistration.md` (sha1 in `prereg_sha1.txt`) fixed it
before any number was read. The module is `adaptive_apex/research/cross_rule_door.py`.

  I1  limit (i) keeps the family at alpha: a block of k earlier looks, counted by `effective_looks` at the visible
      grid's `rho_floor`, crosses the per-look threshold no more often than the share the door allotted it.
  I2  limit (i) recovers at least half the power 30 raw earlier looks cost in the break test's A3 world.
  I3  limit (ii) sorts drift from timing: `drift_explanation` explains >= 0.80 of drift-only rules and <= 0.10 of
      timing rules on a flat instrument.
  I4  determinism: two short runs, one digest.
  C1  CL-254 (a MEASUREMENT, not a gate): B2's world with the shipped door's bar, caps 2, 3, 4 and 8.

Plants (each must go RED): pr_count, max_pair (I1); share_zero (I3).
Writes JSON records under `artifacts/f08_ratified_limits_2026-10-15/` through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import sys
import zlib

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from adaptive_apex.research import cross_rule_door as X  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "f08_ratified_limits_2026-10-15")
SIM = os.path.join(REPO, "artifacts", "breaktest_provisionals_2026-10-14", "f08", "sim.py")
ALPHA, FIXED, T = 0.05, 10, 750
PLANTS = ("pr_count", "max_pair", "share_zero")


def _rng(seed, name):
    return np.random.default_rng([seed, zlib.crc32(name.encode())])


# ------------------------------------------------------------------ I1
_EFF_CACHE: dict = {}


def _u_eff(k, rho, plant):
    """The door's count for one block, as the shipped module computes it. The
    gate caches on rho rounded DOWN to 0.001 (a lower rho only widens the
    count), so the bound tested is never looser than the module's."""
    if plant == "pr_count":
        return min(float(k), max(1.0, k / (1 + (k - 1) * rho * rho)))
    key = (k, math.floor(rho * 1000) / 1000)
    if key not in _EFF_CACHE:
        _EFF_CACHE[key] = X.effective_looks(ALPHA, FIXED, [key])[1][0]
    return _EFF_CACHE[key]


def _family(world, n_members, rng, reps):
    """reps x members x T returns, and how members split grid / looks."""
    kind = world["kind"]
    z = rng.standard_normal
    if kind == "equi":
        r = world["rho"]
        x = math.sqrt(r) * z((reps, 1, T)) + math.sqrt(1 - r) * z((reps, n_members, T))
    elif kind == "cluster":
        c = rng.integers(0, 2, size=n_members)
        G = z((reps, 2, T))
        x = (math.sqrt(0.3) * z((reps, 1, T)) + math.sqrt(0.6) * G[:, c, :]
             + math.sqrt(0.1) * z((reps, n_members, T)))
    elif kind == "hetero":
        lam = rng.uniform(0.6, 0.98, size=n_members)
        x = (lam[None, :, None] * z((reps, 1, T))
             + np.sqrt(1 - lam ** 2)[None, :, None] * z((reps, n_members, T)))
    elif kind == "limit":       # grid tighter than the looks: the assumption fails
        g = math.sqrt(0.9) * z((reps, 1, T)) + math.sqrt(0.1) * z((reps, 5, T))
        k = n_members - 5
        lk = math.sqrt(0.3) * z((reps, 1, T)) + math.sqrt(0.7) * z((reps, k, T))
        return np.concatenate([g, lk], axis=1) * 0.01
    else:
        raise ValueError(kind)
    return x * 0.01


def _max_pair_floor(grid):
    rs = []
    keys = list(grid)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            rs.append(X._pearson(grid[keys[i]], grid[keys[j]]))
    return max(0.0, min(max(rs), 0.999))


def i1(seed, reps, plant):
    worlds = {}
    for k in (6, 30):
        for r in (0.2, 0.45, 0.85, 0.95):
            worlds[f"equi{r}_k{k}"] = {"kind": "equi", "rho": r, "k": k}
        worlds[f"cluster_k{k}"] = {"kind": "cluster", "k": k}
        worlds[f"hetero_k{k}"] = {"kind": "hetero", "k": k}
        worlds[f"LIMIT_grid_tighter_k{k}"] = {"kind": "limit", "k": k, "reported_only": True}
    out, ok = {}, True
    for name, w in worlds.items():
        rng = _rng(seed, "I1" + name)
        k = w["k"]
        n = k + 5
        cross = 0
        shares = []
        done = 0
        while done < reps:
            b = min(100, reps - done)
            x = _family(w, n, rng, b)
            for i in range(b):
                if w["kind"] == "limit":
                    gi, li = np.arange(5), np.arange(5, n)
                else:
                    perm = rng.permutation(n)
                    gi, li = perm[:5], perm[5:]
                grid = {f"g{j}": x[i, g].tolist() for j, g in enumerate(gi)}
                rho = _max_pair_floor(grid) if plant == "max_pair" else X.rho_floor(grid)
                if rho is None:
                    u = float(k)
                else:
                    u = _u_eff(k, rho, plant)
                total = FIXED + u
                a = ALPHA / total
                q = X._N.inv_cdf(1 - a)
                L = x[i, li]
                t = L.mean(1) / L.std(1, ddof=1) * math.sqrt(T)
                cross += bool((t > q).any())
                shares.append(u * a)
            done += b
        rate = cross / reps
        share = float(np.mean(shares))
        se = math.sqrt(max(rate * (1 - rate), 1e-12) / reps)
        holds = rate <= share + 2 * se
        if not w.get("reported_only"):
            ok &= holds
        out[name] = {"crossing_rate": round(rate, 4), "allotted_share": round(share, 5),
                     "se": round(se, 5), "holds": holds,
                     "reported_only": bool(w.get("reported_only"))}
    return ok, out


# ------------------------------------------------------------------ I2
def _load_sim():
    spec = importlib.util.spec_from_file_location("bt_f08_sim", SIM)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def i2(seed, cells):
    S = _load_sim()
    calib = {}
    for s in (0.0, 0.5, 1.0, 1.5):
        a = S.run_world("calib", S.CENTRAL, seed + 99, 1000, s, judged_only=True)
        calib[s] = float(a[:, 6].mean())
    s_pick = min(calib, key=lambda s: abs(calib[s] - 2.6))
    w = dict(S.CENTRAL)
    rng = np.random.default_rng([seed, zlib.crc32(b"I2_A3")])
    K = 30
    arms = ("RECORD", "GATE_noprior", "GATE_raw30", "GATE_eff30")
    tp = dict.fromkeys(arms, 0)
    fp = dict.fromkeys(arms, 0)
    effs = []
    for _ in range(cells):
        P, r, edge = S.draw_cell(w, rng)
        dev = r[:, :, :S.T_DEV]
        held = r[:, S.CAND, S.T_DEV:]
        cd = dev[:, S.CAND, :]
        tdev = cd.mean(1) / cd.std(1, ddof=1) * math.sqrt(S.T_DEV)
        reach = tdev > s_pick
        if not reach.any():
            continue
        D = dev.reshape(P * S.G, S.T_DEV).T
        C = S.boot_counts(S.T_DEV, rng)
        t, Z = S.spa_core(D, C)
        cands = [j * S.G + S.CAND for j in range(P)]
        for j in np.where(reach)[0]:
            if not S.g1_mintrl(held[j]):
                continue
            own = list(range(j * S.G, j * S.G + S.G))
            if S.p_global(t, Z, own) > ALPHA:
                continue
            wide = own + [c for c in cands if c not in own]
            pc = S.p_cand(t, Z, wide, j * S.G + S.CAND)
            grid = {f"g{g}": dev[j, g].tolist() for g in range(S.G)}
            rho = X.rho_floor(grid)
            u = float(K) if rho is None else _u_eff(K, rho, None)
            effs.append(u)
            res = {"RECORD": True,
                   "GATE_noprior": True if P == 1 else pc <= ALPHA,
                   "GATE_raw30": pc <= X.split_level(ALPHA, len(wide), K),
                   "GATE_eff30": pc <= ALPHA * len(wide) / (len(wide) + u)}
            for arm, p in res.items():
                if edge[j]:
                    tp[arm] += p
                else:
                    fp[arm] += p
    loss = {a: (1 - tp[a] / tp["RECORD"]) if tp["RECORD"] else None for a in arms}
    bound = loss["GATE_noprior"] + 0.5 * (loss["GATE_raw30"] - loss["GATE_noprior"])
    ok = loss["GATE_eff30"] is not None and loss["GATE_eff30"] <= bound
    return ok, {"cells": cells, "screen_s": s_pick, "calibration": calib, "TP": tp, "FP": fp,
                "power_loss_vs_RECORD": {a: round(v, 4) for a, v in loss.items()},
                "bound_for_eff30": round(bound, 4),
                "mean_effective_looks": round(float(np.mean(effs)), 3) if effs else None}


# ------------------------------------------------------------------ I3
def _markov(rng, n, f, stay=0.95):
    p_up = (1 - stay) * f / (1 - f) if f < 1 else 1.0     # stationary long share f
    p_dn = 1 - stay
    s = np.empty(n)
    cur = 1.0 if rng.random() < f else 0.0
    for t in range(n):
        s[t] = cur
        if cur == 1.0:
            cur = 0.0 if rng.random() < p_dn else 1.0
        else:
            cur = 1.0 if rng.random() < min(p_up, 1.0) else 0.0
    return s


def i3(seed, reps, plant):
    d = 0.6 / math.sqrt(252) * 0.01
    out = {}
    old = X.DRIFT_SHARE_MIN
    if plant == "share_zero":
        X.DRIFT_SHARE_MIN = 0.0
    try:
        for name, drift, timing in (("drift_only", d, False), ("timing_flat", 0.0, True),
                                    ("timing_drifting", d, True)):
            rng = _rng(seed, "I3" + name)
            hits = kept = drawn = 0
            # the class's own domain: a refusal is a rule that reached the judge
            # (development t above the break test's screen, 0.5) — change record
            while kept < reps:
                drawn += 1
                x = drift + 0.01 * rng.standard_normal(T)
                if timing:
                    pos = (rng.random(T) < 0.5 + 0.1 * np.sign(x)).astype(float)
                else:
                    pos = _markov(rng, T, rng.uniform(0.5, 0.95))
                c = pos * x
                sd = c.std(ddof=1)
                if sd <= 0 or c.mean() / sd * math.sqrt(T) <= 0.5:
                    continue
                kept += 1
                hits += X.drift_explanation(c.tolist(), x.tolist())["explains"]
            out[name] = round(hits / reps, 4)
            out[name + "_drawn"] = drawn
    finally:
        X.DRIFT_SHARE_MIN = old
    ok = out["drift_only"] >= 0.80 and out["timing_flat"] <= 0.10
    return ok, {"explains_share": out, "rule": "drift_only >= 0.80 and timing_flat <= 0.10"}


# ------------------------------------------------------------------ C1 (CL-254)
def _door_crit(k, others, seed, draws=400_000):
    rng = np.random.default_rng([seed, k, others])
    H = rng.standard_normal(draws)
    F = rng.standard_normal(draws)
    th = (math.sqrt(0.2) * H[:, None] + math.sqrt(0.25) * F[:, None]
          + math.sqrt(0.55) * rng.standard_normal((draws, k))) if others else \
         (math.sqrt(0.45) * F[:, None] + math.sqrt(0.55) * rng.standard_normal((draws, k)))
    m = th.max(1)
    if others:
        ot = math.sqrt(0.2) * H[:, None] + math.sqrt(0.8) * rng.standard_normal((draws, others))
        m = np.maximum(m, ot.max(1))
    return float(np.quantile(np.maximum(m, 0.0), 0.95))


def c1(seed):
    K, R, RHO, U, SHIFT, REPS = 8, 6, 0.45, 0.30, 2.5, 2000

    def run(cap, crit, edge, rng):
        looked = np.arange(cap)
        fw = pw = fe = 0
        for _ in range(REPS):
            e_var = rng.integers(K) if edge else -1
            failed = np.zeros(K, dtype=bool)
            any_false = hit = False
            for _r in range(R):
                f = rng.standard_normal()
                stat = math.sqrt(RHO) * f + math.sqrt(1 - RHO) * rng.standard_normal(K)
                if edge:
                    stat[e_var] += SHIFT
                judged = rng.random(K) < U
                for v in looked:
                    if failed[v] or not judged[v]:
                        continue
                    if stat[v] > crit:
                        if v == e_var:
                            hit = True
                        else:
                            any_false = True
                    else:
                        failed[v] = True
            fw += any_false
            pw += hit
        return fw / REPS, pw / REPS

    def se(p):
        return math.sqrt(max(p * (1 - p), 1e-12) / REPS)

    out = {}
    for wname, others in (("W1_theme_only", 0), ("W2_theme_plus_6_rules", 6)):
        rows = {}
        for cap in (2, 3, 4, 8):
            crit = _door_crit(cap, others, seed)
            rng = np.random.default_rng([seed, zlib.crc32(f"C1{wname}{cap}".encode())])
            fwer, _ = run(cap, crit, False, rng)
            fwe1, pow1 = run(cap, crit, True, rng)
            rows[cap] = {"door_crit_z": round(crit, 4), "fwer_null": round(fwer, 4),
                         "power_one_edge": round(pow1, 4), "false_pass_with_edge": round(fwe1, 4)}
        dec = {}
        a = rows[2]
        for cap in (3, 4, 8):
            b = rows[cap]
            fg = b["fwer_null"] - a["fwer_null"]
            pg = b["power_one_edge"] - a["power_one_edge"]
            stays = (fg > 2 * se(a["fwer_null"])) or (pg < fg)
            dec[cap] = {"fwer_cost": round(fg, 4), "power_gain": round(pg, 4),
                        "D-B2": "two stays" if stays else f"widen to {cap}"}
        out[wname] = {"caps": rows, "D-B2_vs_two": dec}
    return out


# ------------------------------------------------------------------ driver
def run(seed, reps_i1, cells_i2, reps_i3, plant, only):
    res = {}
    if not only or "I1" in only:
        ok, d = i1(seed, reps_i1, plant)
        res["I1"] = {"ok": ok, "detail": d}
    if (not only or "I2" in only) and plant is None:
        ok, d = i2(seed, cells_i2)
        res["I2"] = {"ok": ok, "detail": d}
    if not only or "I3" in only:
        ok, d = i3(seed, reps_i3, plant)
        res["I3"] = {"ok": ok, "detail": d}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261015)
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--only", default="")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    only = [s for s in a.only.split(",") if s]
    res = run(a.seed, 2000, 4000, 2000, a.plant, only)
    if not a.plant and (not only or "I4" in only):
        dig = lambda r: hashlib.sha256(json.dumps(r, sort_keys=True, default=str).encode()).hexdigest()
        d1 = dig(run(a.seed, 20, 0, 20, None, ["I1", "I3"]))
        _EFF_CACHE.clear()
        d2 = dig(run(a.seed, 20, 0, 20, None, ["I1", "I3"]))
        res["I4"] = {"ok": d1 == d2, "detail": {"digest": d1, "rerun": d2}}
    c1_out = c1(a.seed) if (not a.plant and (not only or "C1" in only)) else None
    for k, v in res.items():
        print(k, "GREEN" if v["ok"] else "RED", json.dumps(v["detail"], default=str)[:900])
    if c1_out:
        print("C1 (CL-254, measurement)", json.dumps(c1_out, default=str))
    red = [k for k, v in res.items() if not v["ok"]]
    print(f"VERDICT: {'RED ' + ','.join(red) if red else 'GREEN'} ({len(res)} invariants run"
          f"{', plant ' + a.plant if a.plant else ''})")
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        tag = f"gate_seed{a.seed}{'_' + a.plant if a.plant else ''}{'_' + '-'.join(only) if only else ''}.json"
        print("wrote", GR.write_record(json.dumps(
            {"seed": a.seed, "plant": a.plant, "only": only, "results": res, "C1_CL254": c1_out},
            indent=1, default=str), os.path.join(OUT, tag)))
    if a.plant:
        return 0 if red else 1          # a plant that does not go RED is a broken gate
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
