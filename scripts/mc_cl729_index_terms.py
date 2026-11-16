"""MC for F183 / CL-729: which terms the attention index should rank on.
Pre-registration: section 8 of `research/R-CL729-index-terms.md`; every
variant, world and decision rule here is copied from it, and was written
before the first run.

WHAT IS SCORED. The FOCUS the index chooses, against the world's truth: per
tick the true pass rate per attempt (v, the costly rung) summed over the top-K
patches by index, against the top-K by true v (value over oracle, VoO). The
shadow challenge is CL-718's object and is left out here: every variant
explores through the same seeded one-patch-per-tick rotation outside the
focus (the P-R5 slice as a rotation), so only the index differs.

INDEX VARIANTS = yield term Y x depletion scale D. Everything else is the
shipped `attention_index` (shrinkage K, exploration bonus, cap). Each Y is
rescaled so its attempt-weighted pool mean equals the rung-1 pool hit yield,
which keeps the bonus's ruled relative weight (P-R15) and the cost step's
units unchanged (chosen a priori).
  Y  hit   raw presence hit yield (rung 1)                       - SHIPPED
     post  class-shrunk posterior pass rate (CL-718's d posterior, N0)
     sur   shrunk hit yield x the class's pooled pass-per-hit (A8's e)
     fh    small-area (Fay-Herriot form) estimate: each patch's direct pass
           rate shrunk (N0) toward a synthetic rate m_c x exp(beta (h_p - h_c)),
           m_c and beta fitted by Poisson ML on the history at the phase
           boundary (t = 0) and FROZEN for the phase (P-R1: ladder weights
           phase-frozen); per-patch evidence updates every tick
  D  24    the shipped a-priori scale                              - SHIPPED
     300   the scale derived from data (M6 profile likelihood)

WORLDS (P patches in 4 classes; s_c, m_c from M4, derived from data; true v
depletes v0/(1 + n/DEPL_TRUE) in every kind but `mixed_flat`):
  confounded  h_p ~ Beta around s_c, independent of v inside a class (A8's
              `measured`)
  aligned     h_p rises with v's global rank (A8's `aligned`)
  mixed       across classes h sits at s_c; inside a class h rises with v:
              h = s_c + H_SLOPE * z(log v0 | class) + N(0, H_NOISE). The live
              world by M5 (within-class Spearman 0.65 equity, 0.74 crypto)
  mixed_flat  mixed with no true depletion: the coverage twin for D = 300
Plant (must read RED): the shipped index (hit, 24) has VoO at least MATERIAL
below the best variant's in `mixed`, on every seed.

Run:  py -3.14 scripts/mc_cl729_index_terms.py --run-on YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import datetime as dt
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

ARTIFACT = REPO / "artifacts" / "mc_cl729_index_terms.json"

R24 = {
    "red": ["the shipped index (hit yield, depletion 24) in the mixed world: VoO at least MATERIAL below the best variant's -> the plant"],
    "green": ["the chosen variant: VoO >= shipped + MATERIAL in mixed AND confounded, and >= shipped - NO_LOSS in aligned AND mixed_flat (the coverage twins)"],
    "same_path": "every variant reads the identical world draws (hits and passes pre-drawn per patch per attempt)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

YS = ("hit", "post", "sur", "fh")
DS = (24.0, 300.0)
VARIANTS = tuple(f"{y}|{int(d)}" for y in YS for d in DS)
SHIPPED = "hit|24"
KINDS = ("confounded", "aligned", "mixed", "mixed_flat")
# class: (n_patches, screen base rate s_c [M4], mean pass rate m_c [M4])
CLASSES = {"crypto": (4, 0.882, 0.0004), "equity": (20, 0.606, 0.0029),
           "forex": (2, 0.744, 0.0049), "commodity": (4, 0.685, 0.0010)}
#   commodity m_c: 0 passes in 871 live; 0.0010 a priori, as A8 (a zero class
#   makes every variant agree).
K, T = 8, 90                  # live top_k 8; one phase = a calendar quarter ~ 90 ticks
ATTEMPTS = 6                  # per focused patch per tick, as A8 (derived from data)
HISTORY = (10, 2000)          # log-uniform prior attempts, as A8 / F170
SIGMA = 1.0                   # patch spread in a class: M5 equity tau ~ 0.0037 on m 0.0029 (CV ~1.3)
H_CONC = 20.0                 # a priori, as A8
H_SLOPE = 0.04                # derived from data: calibrated (seed 'cal|1', 200 worlds, world statistics only) so the
H_NOISE = 0.04                #   mixed world's within-class Spearman(h, v) is 0.677 against M5's 0.648 / 0.738; reported per run
DEPL_TRUE = 300.0             # derived from data: M6 profile-likelihood maximum
N0 = 500.0                    # a priori, as CL-718's d (A8)
MATERIAL = 0.05               # a priori, as F87 / F170 / A8
NO_LOSS = 0.02                # a priori, as F170 / A8


def _world(kind, rng):
    pats, cls, v0, h = [], {}, {}, {}
    for c, (n, s, m) in CLASSES.items():
        for i in range(n):
            p = f"{c[:2]}{i:02d}"
            pats.append(p)
            cls[p] = c
            v0[p] = m * math.exp(rng.gauss(0.0, SIGMA))
            a = s * H_CONC
            h[p] = rng.betavariate(a, H_CONC - a)
    if kind == "aligned":
        order = sorted(pats, key=lambda p: v0[p])
        for r, p in enumerate(order):
            h[p] = 0.35 + 0.6 * r / (len(pats) - 1)
    if kind in ("mixed", "mixed_flat"):
        for c, (_n, s, _m) in CLASSES.items():
            ps = [p for p in pats if cls[p] == c]
            lv = [math.log(v0[p]) for p in ps]
            mu = sum(lv) / len(lv)
            sd = (sum((x - mu) ** 2 for x in lv) / len(lv)) ** 0.5 or 1.0
            for p, x in zip(ps, lv):
                h[p] = min(0.99, max(0.05, s + H_SLOPE * (x - mu) / sd + rng.gauss(0.0, H_NOISE)))
    for p in pats:
        v0[p] = min(v0[p], 0.5 * h[p])
    prior = {p: int(math.exp(rng.uniform(math.log(HISTORY[0]), math.log(HISTORY[1]))))
             for p in pats}
    n_max = {p: prior[p] + ATTEMPTS * T for p in pats}
    u = {p: [(rng.random(), rng.random()) for _ in range(n_max[p])] for p in pats}
    return {"kind": kind, "pats": pats, "cls": cls, "v0": v0, "h": h, "prior": prior, "u": u}


def _v(w, p, n):
    if w["kind"] == "mixed_flat":
        return w["v0"][p]
    return w["v0"][p] / (1.0 + n / DEPL_TRUE)


class State:
    def __init__(self, w):
        self.n = {p: 0 for p in w["pats"]}
        self.hits = {p: 0 for p in w["pats"]}
        self.passes = {p: 0 for p in w["pats"]}
        for p in w["pats"]:
            for _ in range(w["prior"][p]):
                self.step(w, p)

    def step(self, w, p):
        uh, up = w["u"][p][self.n[p]]
        hit = uh < w["h"][p]
        ok = hit and up < _v(w, p, self.n[p]) / w["h"][p]
        self.n[p] += 1
        self.hits[p] += hit
        self.passes[p] += ok
        return ok


def _class_pool(w, st):
    out = {}
    for c in CLASSES:
        ps = [p for p in w["pats"] if w["cls"][p] == c]
        n = sum(st.n[p] for p in ps)
        hi = sum(st.hits[p] for p in ps)
        pa = sum(st.passes[p] for p in ps)
        out[c] = {"pass": pa / n if n else 0.0, "pass_per_hit": pa / hi if hi else 0.0,
                  "hit": hi / n if n else 0.0}
    return out


def fit_fh(w, st):
    """Poisson ML of passes_p ~ n_p m_c exp(beta (h_p - h_c)), h_p the patch's
    observed hit yield and h_c its class's; m_c profiled in closed form, beta
    by a deterministic golden-section search on [-40, 40]. Returns (m_c, beta)."""
    cp = _class_pool(w, st)
    hy = {p: st.hits[p] / st.n[p] if st.n[p] else cp[w["cls"][p]]["hit"] for p in w["pats"]}

    def prof(beta):
        ll, mc = 0.0, {}
        for c in CLASSES:
            ps = [p for p in w["pats"] if w["cls"][p] == c]
            ex = [st.n[p] * math.exp(beta * (hy[p] - cp[c]["hit"])) for p in ps]
            k = sum(st.passes[p] for p in ps)
            m = k / sum(ex) if sum(ex) > 0 else 0.0
            mc[c] = m
            for p, e in zip(ps, ex):
                lam = m * e
                if lam > 0:
                    ll += st.passes[p] * math.log(lam) - lam
        return ll, mc

    lo, hi = -40.0, 40.0
    g = (math.sqrt(5) - 1) / 2
    for _ in range(80):
        a, b = hi - g * (hi - lo), lo + g * (hi - lo)
        if prof(a)[0] < prof(b)[0]:
            lo = a
        else:
            hi = b
    beta = (lo + hi) / 2
    return prof(beta)[1], beta, cp, hy


def _yield(y, w, st, cp, fh):
    """Raw yield term per patch (before rescaling)."""
    out = {}
    tot_n = sum(st.n.values())
    pool_hit = sum(st.hits.values()) / tot_n
    for p in w["pats"]:
        n, c = st.n[p], w["cls"][p]
        hy = st.hits[p] / n if n else 0.0
        if y == "hit":
            out[p] = hy
        elif y == "post":
            m = max(cp[c]["pass"], 1e-4)
            out[p] = (m * N0 + st.passes[p]) / (N0 + n)
        elif y == "sur":
            wgt = n / (n + AI.SHRINKAGE_K)
            out[p] = (wgt * hy + (1 - wgt) * pool_hit) * cp[c]["pass_per_hit"]
        elif y == "fh":
            mc, beta, cp0, _hy0 = fh
            syn = max(mc[c], 1e-5) * math.exp(beta * ((hy if n else cp0[c]["hit"]) - cp0[c]["hit"]))
            out[p] = (syn * N0 + st.passes[p]) / (N0 + n)
        else:
            raise ValueError(y)
    return out, pool_hit


def _run(kind, seed, wi, variant):
    y, d = variant.split("|")
    AI.DEPLETION_SCALE = float(d)
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    st = State(w)
    fh = fit_fh(w, st) if y == "fh" else None
    r = {"oracle": 0.0, "captured_v": 0.0, "passes": 0, "beta": fh[1] if fh else None,
         "spearman_h_v_within": _within_spearman(w)}
    for t in range(T):
        tick = (dt.date(2026, 1, 1) + dt.timedelta(days=t)).isoformat()
        cp = _class_pool(w, st)
        raw, pool_hit = _yield(y, w, st, cp, fh)
        tot_n = sum(st.n.values())
        pool_raw = sum(raw[p] * st.n[p] for p in w["pats"]) / tot_n
        scale = pool_hit / pool_raw if pool_raw > 0 else 0.0
        wl = max(2, tot_n)
        idx = []
        for p in w["pats"]:
            ev = AI.PatchEvidence(patch_id=p, looks=st.n[p], finds=raw[p] * scale * st.n[p],
                                  spend=float(st.n[p]), trials_in_cluster=st.n[p])
            idx.append((p, AI.attention_index(ev, pool_yield_per_cost=pool_hit,
                                              window_looks=wl).value))
        idx.sort(key=lambda q: (-q[1], q[0]))
        focus = [p for p, _ in idx[:K]]
        rest = sorted(p for p, _ in idx[K:])
        shadow = [rest[sum(ord(ch) for ch in tick) % len(rest)]] if rest else []
        cur = {p: _v(w, p, st.n[p]) for p in w["pats"]}
        r["oracle"] += sum(sorted(cur.values(), reverse=True)[:K])
        r["captured_v"] += sum(cur[p] for p in focus)
        for p in focus + shadow:
            for _ in range(ATTEMPTS):
                r["passes"] += st.step(w, p)
    AI.DEPLETION_SCALE = 24.0
    return r


def _within_spearman(w):
    vals = []
    for c in CLASSES:
        ps = [p for p in w["pats"] if w["cls"][p] == c]
        if len(ps) < 3:
            continue
        rv = {p: i for i, p in enumerate(sorted(ps, key=lambda p: w["v0"][p]))}
        rh = {p: i for i, p in enumerate(sorted(ps, key=lambda p: w["h"][p]))}
        n = len(ps)
        d2 = sum((rv[p] - rh[p]) ** 2 for p in ps)
        vals.append((n, 1 - 6 * d2 / (n * (n * n - 1))))
    return sum(n * s for n, s in vals) / sum(n for n, _ in vals) if vals else None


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
    # shipped-path check: the shipped variant's index values equal attention_index
    # with the module's own constants (DEPLETION_SCALE restored to 24 after each run)
    shipped_ok = AI.DEPLETION_SCALE == 24.0 and FA.SHADOW_SLICE == 0.10
    table = {}
    for (k, s, _wi, v), r in out:
        table.setdefault((k, s, v), []).append(r)
    summary = {}
    for (k, s, v), rs in sorted(table.items()):
        betas = [r["beta"] for r in rs if r["beta"] is not None]
        summary[f"{k}|{s}|{v}"] = {
            "worlds": len(rs),
            "voo": round(sum(r["captured_v"] for r in rs) / sum(r["oracle"] for r in rs), 4),
            "passes": sum(r["passes"] for r in rs),
            "beta_median": round(sorted(betas)[len(betas) // 2], 2) if betas else None,
            "within_class_spearman_h_v": round(sum(r["spearman_h_v_within"] for r in rs) / len(rs), 3),
        }
    voo = lambda k, s, v: summary[f"{k}|{s}|{v}"]["voo"]
    verdict = {}
    for s in seeds:
        best_mixed = max(voo("mixed", s, v) for v in VARIANTS if v != SHIPPED)
        e = {"plant_shipped_red": voo("mixed", s, SHIPPED) <= best_mixed - MATERIAL}
        for v in VARIANTS:
            if v == SHIPPED:
                continue
            g = {
                "mixed_gain": round(voo("mixed", s, v) - voo("mixed", s, SHIPPED), 4),
                "confounded_gain": round(voo("confounded", s, v) - voo("confounded", s, SHIPPED), 4),
                "aligned_loss": round(voo("aligned", s, SHIPPED) - voo("aligned", s, v), 4),
                "mixed_flat_loss": round(voo("mixed_flat", s, SHIPPED) - voo("mixed_flat", s, v), 4),
            }
            g["passes_rule"] = (g["mixed_gain"] >= MATERIAL and g["confounded_gain"] >= MATERIAL
                                and g["aligned_loss"] <= NO_LOSS and g["mixed_flat_loss"] <= NO_LOSS)
            e[v] = g
        verdict[str(s)] = e
    qualifying = sorted(v for v in VARIANTS if v != SHIPPED
                        and all(verdict[str(s)][v]["passes_rule"] for s in seeds))
    mean_voo = {v: round(sum(voo(k, s, v) for k in KINDS for s in seeds) / (len(KINDS) * len(seeds)), 4)
                for v in VARIANTS}
    simplicity = ["hit|300", "post|24", "post|300", "sur|24", "sur|300", "fh|24", "fh|300"]
    chosen = None
    if qualifying:
        top = max(mean_voo[v] for v in qualifying)
        near = [v for v in qualifying if mean_voo[v] >= top - 0.01]
        chosen = min(near, key=simplicity.index)
    green = shipped_ok and all(verdict[str(s)]["plant_shipped_red"] for s in seeds) and chosen is not None
    body = json.dumps({"gate": "mc_cl729_index_terms", "run_on": args.run_on, "R24": R24,
                       "seeds": seeds, "worlds_per_kind": args.worlds,
                       "constants": {"CLASSES": CLASSES, "K": K, "T": T, "ATTEMPTS": ATTEMPTS,
                                     "HISTORY": HISTORY, "SIGMA": SIGMA, "H_CONC": H_CONC,
                                     "H_SLOPE": H_SLOPE, "H_NOISE": H_NOISE, "DEPL_TRUE": DEPL_TRUE,
                                     "N0": N0, "MATERIAL": MATERIAL, "NO_LOSS": NO_LOSS},
                       "shipped_path": shipped_ok, "summary": summary, "verdict": verdict,
                       "mean_voo": mean_voo, "qualifying": qualifying, "chosen": chosen,
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    for key, row in summary.items():
        print(key, row)
    for key, v in verdict.items():
        print(key, json.dumps(v))
    print("mean VoO:", mean_voo)
    print("qualifying:", qualifying, "chosen:", chosen)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
