"""MC for F208 / CL-729, the FRESH step 4: `fhK|300` (A2's `fh|300` with the prior-data conflict
remedy K) against `fh|300`, `post|300` and the shipped `hit|24`.

Pre-registration: section 4 of `research/R-CL729-fresh-four-steps.md`, committed before this script
exists; this script is committed alone after it and is not edited between that commit and its run.

It imports A2's two gates unchanged: the first (`scripts/mc_cl729_index_terms.py`) for the State,
the depletion truth, the fh fit and the yields, the second (`scripts/mc_cl729_step1_refined.py`) for
its six worlds, so those six are draw for draw A2's worlds at the same seed. One world is new:

  edge   A2's mixed_wide, then one equity patch (drawn AFTER the world, from the equity patches with
         at least 150 prior attempts, else the one with the most) is moved to the top of its class's
         hit range (hit = min(0.95, the class's mean hit + 0.20)) with its true base rate set to the
         class parameter m (0.0029). Derived from data: HK's hit 0.815 against equity's 0.61 on
         2026-12-02, and its 0 passes in 233 (step 1, F5). It is F2's scenario.

K (remedy K, the note's section 3.2 item 2): at the boundary fit (t = 0, frozen for the phase), a
patch with n > 0 whose synthetic rate syn_p = m_c exp(beta (h_p - h_c)) exceeds its class's pooled
pass rate r_c, and whose own pass count k_p has Poisson P(X <= k_p | syn_p n_p) < K_LEVEL, takes r_c
(floored 1e-5) as its prior mean for the phase. Every other patch is fh exactly.

Run:  py -3.14 scripts/mc_cl729_fresh_step4.py --run-on YYYY-MM-DD --prereg <sha of the
      pre-registration commit>        (fresh seed = int(sha[:8], 16))
      add --k-level 0 for the twin check: K never fires, so fhK must equal fh in every world.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import math
import multiprocessing as mp
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.prospecting import attention_index as AI  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M = _load("mc_cl729_first", "scripts/mc_cl729_index_terms.py")
R = _load("mc_cl729_second", "scripts/mc_cl729_step1_refined.py")

ARTIFACT = REPO / "artifacts" / "cl729_fresh" / "gate_step4.json"

R24 = {
    "red": ["the shipped index (hit yield, depletion 24) in mixed_wide: VoO at least MATERIAL below the best variant's -> the plant",
            "the twin check: with --k-level 0, fhK|300 and fh|300 must read the same VoO in every world, else the K arm is not the fh arm plus K"],
    "green": ["a chosen variant: VoO >= shipped + MATERIAL in mixed, confounded AND mixed_wide, and >= shipped - NO_LOSS in aligned, mixed_flat, sparse_class AND edge, on every seed"],
    "same_path": "every variant reads the identical world draws (hits and passes pre-drawn per patch per attempt)",
    "seeds": {"fixed": [1729, 2208], "fresh": "int(first 8 hex of the pre-registration commit sha, 16)"},
}

VARIANTS = ("hit|24", "post|300", "fh|300", "fhK|300")
SHIPPED = "hit|24"
KINDS = ("confounded", "aligned", "mixed", "mixed_flat", "mixed_wide", "sparse_class", "edge")
SIMPLICITY = ["post|300", "fh|300", "fhK|300"]
GAIN_KINDS = ("mixed", "confounded", "mixed_wide")
LOSS_KINDS = ("aligned", "mixed_flat", "sparse_class", "edge")
K_LEVEL = 0.05          # chosen a priori: the conventional prior-predictive level (Evans & Moshonov 2006)
EDGE_LIFT = 0.20        # derived from data: HK hit 0.815 against equity 0.61 (2026-12-02)
EDGE_MIN_PRIOR = 150    # chosen a priori: the zero-pass report's floor in A2's second gate
CLASSES, N0, MATERIAL, NO_LOSS, K, T, ATTEMPTS = M.CLASSES, M.N0, M.MATERIAL, M.NO_LOSS, M.K, M.T, M.ATTEMPTS


def _world(kind, rng):
    if kind != "edge":
        return R._world(kind, rng)
    w = R._world("mixed_wide", rng)
    eq = [p for p in w["pats"] if w["cls"][p] == "equity"]
    pool = [p for p in eq if w["prior"][p] >= EDGE_MIN_PRIOR] or [max(eq, key=lambda p: w["prior"][p])]
    p = sorted(pool)[rng.randrange(len(pool))]
    mean_h = sum(w["h"][q] for q in eq) / len(eq)
    w["h"][p] = min(0.95, mean_h + EDGE_LIFT)
    w["v0"][p] = min(CLASSES["equity"][2], 0.5 * w["h"][p])
    w["edge_patch"] = p
    return w


def _pois_cdf(k, lam):
    if lam <= 0:
        return 1.0
    term, tot = math.exp(-lam), 0.0
    for j in range(k + 1):
        if j:
            term *= lam / j
        tot += term
    return tot


def fit_k(w, st, level):
    """A2's fh fit, and the set K flags at the same boundary."""
    mc, beta, cp0, hy0 = M.fit_fh(w, st)
    flagged = {}
    for p in w["pats"]:
        n, c = st.n[p], w["cls"][p]
        if n <= 0:
            continue
        syn = max(mc[c], 1e-5) * math.exp(beta * (hy0[p] - cp0[c]["hit"]))
        rc = cp0[c]["pass"]
        if syn > rc and _pois_cdf(st.passes[p], syn * n) < level:
            flagged[p] = max(rc, 1e-5)
    return mc, beta, cp0, hy0, flagged


def _yield(y, w, st, cp, fit):
    if y in ("hit", "post", "fh"):
        return M._yield(y, w, st, cp, fit[:4] if fit else None)
    mc, beta, cp0, _hy0, flagged = fit
    tot_n = sum(st.n.values())
    pool_hit = sum(st.hits.values()) / tot_n
    out = {}
    for p in w["pats"]:
        n, c = st.n[p], w["cls"][p]
        hy = st.hits[p] / n if n else cp0[c]["hit"]
        syn = flagged[p] if p in flagged else max(mc[c], 1e-5) * math.exp(beta * (hy - cp0[c]["hit"]))
        out[p] = (syn * N0 + st.passes[p]) / (N0 + n)
    return out, pool_hit


def _run(kind, seed, wi, variant, level):
    y, d = variant.split("|")
    AI.DEPLETION_SCALE = float(d)
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    st = M.State(w)
    fit = None
    if y == "fh":
        fit = M.fit_fh(w, st)
    elif y == "fhK":
        fit = fit_k(w, st, level)
    edge = w.get("edge_patch")
    r = {"oracle": 0.0, "captured_v": 0.0, "passes": 0, "beta": fit[1] if fit else None,
         "zero_pass_focus": 0, "focus_slots": 0, "edge_focus": 0,
         "flagged": len(fit[4]) if y == "fhK" else None,
         "edge_flagged": (edge in fit[4]) if (y == "fhK" and edge) else None}
    for t in range(T):
        tick = (dt.date(2026, 1, 1) + dt.timedelta(days=t)).isoformat()
        cp = M._class_pool(w, st)
        raw, pool_hit = _yield(y, w, st, cp, fit)
        tot_n = sum(st.n.values())
        pool_raw = sum(raw[p] * st.n[p] for p in w["pats"]) / tot_n
        scale = pool_hit / pool_raw if pool_raw > 0 else 0.0
        wl = max(2, tot_n)
        idx = []
        for p in w["pats"]:
            ev = AI.PatchEvidence(patch_id=p, looks=st.n[p], finds=raw[p] * scale * st.n[p],
                                  spend=float(st.n[p]), trials_in_cluster=st.n[p])
            idx.append((p, AI.attention_index(ev, pool_yield_per_cost=pool_hit, window_looks=wl).value))
        idx.sort(key=lambda q: (-q[1], q[0]))
        focus = [p for p, _ in idx[:K]]
        rest = sorted(p for p, _ in idx[K:])
        shadow = [rest[sum(ord(ch) for ch in tick) % len(rest)]] if rest else []
        cur = {p: M._v(w, p, st.n[p]) for p in w["pats"]}
        r["oracle"] += sum(sorted(cur.values(), reverse=True)[:K])
        r["captured_v"] += sum(cur[p] for p in focus)
        r["focus_slots"] += len(focus)
        r["zero_pass_focus"] += sum(1 for p in focus if st.passes[p] == 0 and st.n[p] >= 150)
        r["edge_focus"] += int(edge in focus) if edge else 0
        for p in focus + shadow:
            for _ in range(ATTEMPTS):
                r["passes"] += st.step(w, p)
    AI.DEPLETION_SCALE = 24.0
    return r


def _job(a):
    return a, _run(*a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--prereg", required=True, help="the pre-registration commit's sha")
    ap.add_argument("--worlds", type=int, default=60)
    ap.add_argument("--k-level", type=float, default=K_LEVEL)
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = int(args.prereg[:8], 16)
    seeds = [1729, 2208, fresh]
    jobs = [(k, s, wi, v, args.k_level) for k in KINDS for s in seeds for wi in range(args.worlds) for v in VARIANTS]
    with mp.Pool() as pool:
        out = pool.map(_job, jobs, chunksize=4)
    shipped_ok = AI.DEPLETION_SCALE == 24.0
    table = {}
    for (k, s, _wi, v, _l), r in out:
        table.setdefault((k, s, v), []).append(r)
    summary = {}
    for (k, s, v), rs in sorted(table.items()):
        betas = sorted(r["beta"] for r in rs if r["beta"] is not None)
        row = {
            "worlds": len(rs),
            "voo": round(sum(r["captured_v"] for r in rs) / sum(r["oracle"] for r in rs), 4),
            "passes": sum(r["passes"] for r in rs),
            "beta_median": round(betas[len(betas) // 2], 2) if betas else None,
            "zero_pass_focus_share": round(sum(r["zero_pass_focus"] for r in rs) / sum(r["focus_slots"] for r in rs), 4),
        }
        if k == "edge":
            row["edge_focus_share"] = round(sum(r["edge_focus"] for r in rs) / (len(rs) * T), 4)
        if v == "fhK|300":
            row["flagged_mean"] = round(sum(r["flagged"] for r in rs) / len(rs), 3)
            if k == "edge":
                row["edge_flagged_share"] = round(sum(1 for r in rs if r["edge_flagged"]) / len(rs), 3)
        summary[f"{k}|{s}|{v}"] = row
    voo = lambda k, s, v: summary[f"{k}|{s}|{v}"]["voo"]
    twin = all(abs(voo(k, s, "fhK|300") - voo(k, s, "fh|300")) < 1e-12 for k in KINDS for s in seeds)
    verdict = {}
    for s in seeds:
        best = max(voo("mixed_wide", s, v) for v in VARIANTS if v != SHIPPED)
        e = {"plant_shipped_red": voo("mixed_wide", s, SHIPPED) <= best - MATERIAL}
        for v in VARIANTS:
            if v == SHIPPED:
                continue
            g = {f"{k}_gain": round(voo(k, s, v) - voo(k, s, SHIPPED), 4) for k in GAIN_KINDS}
            g.update({f"{k}_loss": round(voo(k, s, SHIPPED) - voo(k, s, v), 4) for k in LOSS_KINDS})
            g["passes_rule"] = (all(g[f"{k}_gain"] >= MATERIAL for k in GAIN_KINDS)
                                and all(g[f"{k}_loss"] <= NO_LOSS for k in LOSS_KINDS))
            e[v] = g
        e["fhK_minus_fh"] = {k: round(voo(k, s, "fhK|300") - voo(k, s, "fh|300"), 4) for k in KINDS}
        verdict[str(s)] = e
    qualifying = sorted(v for v in VARIANTS if v != SHIPPED and all(verdict[str(s)][v]["passes_rule"] for s in seeds))
    mean_voo = {v: round(sum(voo(k, s, v) for k in KINDS for s in seeds) / (len(KINDS) * len(seeds)), 4) for v in VARIANTS}
    chosen = None
    if qualifying:
        top = max(mean_voo[v] for v in qualifying)
        near = [v for v in qualifying if mean_voo[v] >= top - 0.01]
        chosen = min(near, key=SIMPLICITY.index)
    plant = all(verdict[str(s)]["plant_shipped_red"] for s in seeds)
    green = shipped_ok and plant and chosen is not None
    body = json.dumps({"gate": "mc_cl729_fresh_step4", "run_on": args.run_on, "prereg": args.prereg,
                       "R24": R24, "seeds": seeds, "worlds_per_kind": args.worlds, "k_level": args.k_level,
                       "constants": {"K_LEVEL": K_LEVEL, "EDGE_LIFT": EDGE_LIFT, "EDGE_MIN_PRIOR": EDGE_MIN_PRIOR,
                                     "N0": N0, "MATERIAL": MATERIAL, "NO_LOSS": NO_LOSS},
                       "shipped_path": shipped_ok, "twin_fhK_equals_fh": twin, "summary": summary,
                       "verdict": verdict, "mean_voo": mean_voo, "qualifying": qualifying, "chosen": chosen,
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    for key, row in summary.items():
        print(key, row)
    print("mean VoO:", mean_voo)
    print("twin fhK == fh:", twin)
    print("qualifying:", qualifying, "chosen:", chosen)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
