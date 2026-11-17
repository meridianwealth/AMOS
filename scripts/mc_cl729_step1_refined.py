"""MC for F183 / CL-729, after STEP 1 (break-test each index option alone): the refined set.
Pre-registration: section 13.5 of `research/R-CL729-index-terms.md`, written and committed before
the first run. The first gate (`scripts/mc_cl729_index_terms.py`, section 8) skipped step 1. The
breaks found on the store in section 13.2 give three refinements and two worlds the first gate
lacked.

REFINEMENTS (each answers a measured break; none adds an a-priori number):
  E  exposure: a pass-RATE yield is a history average, and the index applies depletion to it again
     (B2). The direct rate is taken over the depletion-normalised exposure
     E_p = S ln(1 + n_p / S), S the variant's depletion scale, so index = v0_hat x depletion(n)
     is the CURRENT marginal rate (Charnov's local rate; a Poisson offset).
  C  two-level class means: a class mean is itself shrunk toward the global pool, its weight
     tau2 / (tau2 + var_c), tau2 by method of moments across classes (B3: commodity's 0 in 878 is
     not a rate of 0).
  A  prior strength derived, not fixed: rate ~ Gamma(shape alpha, mean syn_p), so the strength in
     attempts is alpha / syn_p; alpha by negative-binomial marginal likelihood on the history at
     t = 0, given the Poisson-fitted means (two-step), on the grid ALPHAS (B5: a 10x tilt
     outweighed 0 passes in 190 attempts).

VARIANTS: hit|24 (SHIPPED), post|300, fh|300 (the first gate's choice), postR|300 (E+C), surR|300
(C on pass-per-hit), fhE|300, fhC|300, fhA|300 (each refinement alone), fhR|300 (E+C+A).

WORLDS: the first gate's four, plus
  mixed_wide    mixed, with the within-class hit spread of the live store (H slope and noise
                x WIDE; the live equity hit yields span 0.48-0.81, sd 0.10 unweighted)
  sparse_class  mixed, with commodity's true mean equal to equity's (0.0029) and its history
                10-150 attempts per patch, so it mostly shows 0 passes (B3's scenario)

Run:  py -3.14 scripts/mc_cl729_step1_refined.py --run-on YYYY-MM-DD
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
from adaptive_apex.prospecting import focus_allocator as FA  # noqa: E402

_spec = importlib.util.spec_from_file_location("mc_cl729_first", REPO / "scripts" / "mc_cl729_index_terms.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ARTIFACT = REPO / "artifacts" / "mc_cl729_step1_refined.json"

R24 = {
    "red": ["the shipped index (hit yield, depletion 24) in mixed_wide: VoO at least MATERIAL below the best variant's -> the plant"],
    "green": ["a chosen variant: VoO >= shipped + MATERIAL in mixed, confounded AND mixed_wide, and >= shipped - NO_LOSS in aligned, mixed_flat AND sparse_class"],
    "same_path": "every variant reads the identical world draws (hits and passes pre-drawn per patch per attempt)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

VARIANTS = ("hit|24", "post|300", "fh|300", "postR|300", "surR|300", "fhE|300", "fhC|300", "fhA|300", "fhR|300")
SHIPPED = "hit|24"
KINDS = ("confounded", "aligned", "mixed", "mixed_flat", "mixed_wide", "sparse_class")
SIMPLICITY = ["post|300", "fh|300", "postR|300", "surR|300", "fhE|300", "fhC|300", "fhA|300", "fhR|300"]
WIDE = 1.6                     # derived from data: live equity hit sd ~0.10 against the mixed world's ~0.06
SPARSE_HISTORY = (10, 150)     # chosen a priori: short enough that 0.0029 x n mostly shows 0 passes
ALPHAS = (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 1e6)   # a grid, not a choice: the fit picks one
CLASSES, N0, MATERIAL, NO_LOSS, K, T, ATTEMPTS = M.CLASSES, M.N0, M.MATERIAL, M.NO_LOSS, M.K, M.T, M.ATTEMPTS


def _world(kind, rng):
    """The first gate's `_world`, with the two new kinds. Same draw order as the first gate for its
    own kinds, so those worlds are the first gate's worlds."""
    if kind not in ("mixed_wide", "sparse_class"):
        return M._world(kind, rng)
    classes = dict(CLASSES)
    if kind == "sparse_class":
        n, s, _m = classes["commodity"]
        classes["commodity"] = (n, s, CLASSES["equity"][2])
    slope = M.H_SLOPE * (WIDE if kind == "mixed_wide" else 1.0)
    noise = M.H_NOISE * (WIDE if kind == "mixed_wide" else 1.0)
    pats, cls, v0, h = [], {}, {}, {}
    for c, (n, s, m) in classes.items():
        for i in range(n):
            p = f"{c[:2]}{i:02d}"
            pats.append(p); cls[p] = c
            v0[p] = m * math.exp(rng.gauss(0.0, M.SIGMA))
            a = s * M.H_CONC
            h[p] = rng.betavariate(a, M.H_CONC - a)
    for c, (_n, s, _m) in classes.items():
        ps = [p for p in pats if cls[p] == c]
        lv = [math.log(v0[p]) for p in ps]
        mu = sum(lv) / len(lv)
        sd = (sum((x - mu) ** 2 for x in lv) / len(lv)) ** 0.5 or 1.0
        for p, x in zip(ps, lv):
            h[p] = min(0.99, max(0.05, s + slope * (x - mu) / sd + rng.gauss(0.0, noise)))
    for p in pats:
        v0[p] = min(v0[p], 0.5 * h[p])
    prior = {}
    for p in pats:
        lo, hi = SPARSE_HISTORY if (kind == "sparse_class" and cls[p] == "commodity") else M.HISTORY
        prior[p] = int(math.exp(rng.uniform(math.log(lo), math.log(hi))))
    n_max = {p: prior[p] + ATTEMPTS * T for p in pats}
    u = {p: [(rng.random(), rng.random()) for _ in range(n_max[p])] for p in pats}
    return {"kind": kind, "pats": pats, "cls": cls, "v0": v0, "h": h, "prior": prior, "u": u}


def _expo(n, use_e):
    if not use_e or n == 0:
        return float(n)
    s = AI.DEPLETION_SCALE
    return s * math.log1p(n / s)


def _two_level(k_by, x_by):
    """{class: two-level mean}: each class's k/x shrunk toward the pooled sum k / sum x, weight
    tau2 / (tau2 + g/x_c), tau2 by method of moments across classes (floored at 0)."""
    tk, tx = sum(k_by.values()), sum(x_by.values())
    g = tk / tx if tx else 0.0
    cs = [c for c in x_by if x_by[c] > 0]
    if not cs or g <= 0:
        return {c: (k_by[c] / x_by[c] if x_by[c] else 0.0) for c in x_by}
    tau2 = max(0.0, sum(x_by[c] * (k_by[c] / x_by[c] - g) ** 2 for c in cs) / tx - g * len(cs) / tx)
    out = {}
    for c in x_by:
        if not x_by[c]:
            out[c] = g
            continue
        vs = g / x_by[c]
        b = tau2 / (tau2 + vs) if tau2 + vs > 0 else 0.0
        out[c] = b * k_by[c] / x_by[c] + (1 - b) * g
    return out


def fit_fh2(w, st, use_e, use_c, use_a):
    """The first gate's Poisson fit of beta (golden section on [-40, 40], m_c profiled), on the
    exposure E (if use_e) instead of n; then C shrinks the profiled m_c two-level; then A fits alpha
    by NB marginal likelihood given the fitted means. Returns (mc, beta, cp, hy, alpha)."""
    cp = M._class_pool(w, st)
    hy = {p: st.hits[p] / st.n[p] if st.n[p] else cp[w["cls"][p]]["hit"] for p in w["pats"]}
    X = {p: _expo(st.n[p], use_e) for p in w["pats"]}

    def prof(beta):
        ll, mc, ex_by = 0.0, {}, {}
        for c in CLASSES:
            ps = [p for p in w["pats"] if w["cls"][p] == c]
            ex = [X[p] * math.exp(beta * (hy[p] - cp[c]["hit"])) for p in ps]
            k = sum(st.passes[p] for p in ps)
            m = k / sum(ex) if sum(ex) > 0 else 0.0
            mc[c], ex_by[c] = m, sum(ex)
            for p, e in zip(ps, ex):
                lam = m * e
                if lam > 0:
                    ll += st.passes[p] * math.log(lam) - lam
        return ll, mc, ex_by

    lo, hi = -40.0, 40.0
    g = (math.sqrt(5) - 1) / 2
    for _ in range(80):
        a, b = hi - g * (hi - lo), lo + g * (hi - lo)
        if prof(a)[0] < prof(b)[0]:
            lo = a
        else:
            hi = b
    beta = (lo + hi) / 2
    _ll, mc, ex_by = prof(beta)
    if use_c:
        k_by = {c: sum(st.passes[p] for p in w["pats"] if w["cls"][p] == c) for c in CLASSES}
        mc = _two_level(k_by, ex_by)
    alpha = None
    if use_a:
        best = None
        for al in ALPHAS:
            ll = 0.0
            for p in w["pats"]:
                c = w["cls"][p]
                syn = max(mc[c], 1e-5) * math.exp(beta * (hy[p] - cp[c]["hit"]))
                rate = al / syn                       # gamma rate in attempts
                k, x = st.passes[p], X[p]
                ll += (math.lgamma(al + k) - math.lgamma(al) + al * math.log(rate / (rate + x))
                       + (k * math.log(x / (rate + x)) if k else 0.0))
            if best is None or ll > best[0]:
                best = (ll, al)
        alpha = best[1]
    return mc, beta, cp, hy, alpha


def _yield(y, w, st, cp, fit):
    out = {}
    tot_n = sum(st.n.values())
    pool_hit = sum(st.hits.values()) / tot_n
    if y in ("hit", "post", "sur", "fh"):
        r, _ = M._yield(y, w, st, cp, fit[:4] if fit else None)
        return r, pool_hit
    if y in ("postR", "surR"):
        use_e = y == "postR"
        X = {p: _expo(st.n[p], use_e) for p in w["pats"]}
        k_by = {c: sum(st.passes[p] for p in w["pats"] if w["cls"][p] == c) for c in CLASSES}
        if y == "postR":
            x_by = {c: sum(X[p] for p in w["pats"] if w["cls"][p] == c) for c in CLASSES}
            m2 = _two_level(k_by, x_by)
            for p in w["pats"]:
                out[p] = (max(m2[w["cls"][p]], 1e-5) * N0 + st.passes[p]) / (N0 + X[p])
        else:
            h_by = {c: sum(st.hits[p] for p in w["pats"] if w["cls"][p] == c) for c in CLASSES}
            pph = _two_level(k_by, h_by)
            for p in w["pats"]:
                n = st.n[p]
                hy = st.hits[p] / n if n else 0.0
                wgt = n / (n + AI.SHRINKAGE_K)
                out[p] = (wgt * hy + (1 - wgt) * pool_hit) * pph[w["cls"][p]]
        return out, pool_hit
    use_e = "E" in y[2:] or y == "fhR"
    mc, beta, cp0, _hy0, alpha = fit
    for p in w["pats"]:
        n, c = st.n[p], w["cls"][p]
        hy = st.hits[p] / n if n else cp0[c]["hit"]
        syn = max(mc[c], 1e-5) * math.exp(beta * (hy - cp0[c]["hit"]))
        strength = (alpha / syn) if alpha is not None else N0
        out[p] = (syn * strength + st.passes[p]) / (strength + _expo(n, use_e))
    return out, pool_hit


def _fit_for(y, w, st):
    if y == "fh":
        return M.fit_fh(w, st) + (None,)
    if y.startswith("fh"):
        flags = y[2:]
        allr = flags == "R"
        return fit_fh2(w, st, allr or "E" in flags, allr or "C" in flags, allr or "A" in flags)
    return None


def _run(kind, seed, wi, variant):
    y, d = variant.split("|")
    AI.DEPLETION_SCALE = float(d)
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    st = M.State(w)
    fit = _fit_for(y, w, st)
    r = {"oracle": 0.0, "captured_v": 0.0, "passes": 0, "beta": fit[1] if fit else None,
         "alpha": fit[4] if fit else None, "zero_pass_focus": 0, "focus_slots": 0}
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
    ap.add_argument("--worlds", type=int, default=60)
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = args.seeds or [7, 11, fresh]
    jobs = [(k, s, wi, v) for k in KINDS for s in seeds for wi in range(args.worlds) for v in VARIANTS]
    with mp.Pool() as pool:
        out = pool.map(_job, jobs, chunksize=4)
    shipped_ok = AI.DEPLETION_SCALE == 24.0 and FA.SHADOW_SLICE == 0.10
    table = {}
    for (k, s, _wi, v), r in out:
        table.setdefault((k, s, v), []).append(r)
    summary = {}
    for (k, s, v), rs in sorted(table.items()):
        betas = sorted(r["beta"] for r in rs if r["beta"] is not None)
        alphas = sorted(r["alpha"] for r in rs if r["alpha"] is not None)
        summary[f"{k}|{s}|{v}"] = {
            "worlds": len(rs),
            "voo": round(sum(r["captured_v"] for r in rs) / sum(r["oracle"] for r in rs), 4),
            "passes": sum(r["passes"] for r in rs),
            "beta_median": round(betas[len(betas) // 2], 2) if betas else None,
            "alpha_median": alphas[len(alphas) // 2] if alphas else None,
            "zero_pass_focus_share": round(sum(r["zero_pass_focus"] for r in rs) / sum(r["focus_slots"] for r in rs), 4),
        }
    voo = lambda k, s, v: summary[f"{k}|{s}|{v}"]["voo"]
    verdict = {}
    for s in seeds:
        best = max(voo("mixed_wide", s, v) for v in VARIANTS if v != SHIPPED)
        e = {"plant_shipped_red": voo("mixed_wide", s, SHIPPED) <= best - MATERIAL}
        for v in VARIANTS:
            if v == SHIPPED:
                continue
            g = {f"{k}_gain": round(voo(k, s, v) - voo(k, s, SHIPPED), 4) for k in ("mixed", "confounded", "mixed_wide")}
            g.update({f"{k}_loss": round(voo(k, s, SHIPPED) - voo(k, s, v), 4) for k in ("aligned", "mixed_flat", "sparse_class")})
            g["passes_rule"] = (all(g[f"{k}_gain"] >= MATERIAL for k in ("mixed", "confounded", "mixed_wide"))
                                and all(g[f"{k}_loss"] <= NO_LOSS for k in ("aligned", "mixed_flat", "sparse_class")))
            e[v] = g
        verdict[str(s)] = e
    qualifying = sorted(v for v in VARIANTS if v != SHIPPED and all(verdict[str(s)][v]["passes_rule"] for s in seeds))
    mean_voo = {v: round(sum(voo(k, s, v) for k in KINDS for s in seeds) / (len(KINDS) * len(seeds)), 4) for v in VARIANTS}
    chosen = None
    if qualifying:
        top = max(mean_voo[v] for v in qualifying)
        near = [v for v in qualifying if mean_voo[v] >= top - 0.01]
        chosen = min(near, key=SIMPLICITY.index)
    green = shipped_ok and all(verdict[str(s)]["plant_shipped_red"] for s in seeds) and chosen is not None
    body = json.dumps({"gate": "mc_cl729_step1_refined", "run_on": args.run_on, "R24": R24, "seeds": seeds,
                       "worlds_per_kind": args.worlds,
                       "constants": {"WIDE": WIDE, "SPARSE_HISTORY": SPARSE_HISTORY, "ALPHAS": ALPHAS,
                                     "N0": N0, "MATERIAL": MATERIAL, "NO_LOSS": NO_LOSS},
                       "shipped_path": shipped_ok, "summary": summary, "verdict": verdict,
                       "mean_voo": mean_voo, "qualifying": qualifying, "chosen": chosen,
                       "ask_changes": chosen not in (None, "fh|300"),
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    for key, row in summary.items():
        print(key, row)
    print("mean VoO:", mean_voo)
    print("qualifying:", qualifying, "chosen:", chosen)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
