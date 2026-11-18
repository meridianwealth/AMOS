"""MC for F183 / CL-718: which quantity the shadow challenge should compare.
Pre-registration: section 7 of `research/R-F183-shadow-comparator.md`; every
comparator, world and decision rule here is copied from it, and was written
before the first run.

WHAT IS SCORED. The comparator's own DECISIONS, against the world's truth,
not only the hits it buys: a one-tick tenure (F170, addendum 1221) bounds what
any comparator can move in outcomes, so outcome deltas alone would read every
comparator as equal. Per challenge the truth is the shadow's and the weakest
focused patch's CURRENT true pass rate per attempt (v), the costly outcome
the screen's presence hit stands in for.

  precision   share of promotions whose shadow truly beats the weakest
              (v_shadow > v_weakest)
  recall      share of challenges where the shadow truly beats the weakest by
              the 20% margin that ended in a promotion
  drained     share of promotions to a patch whose depletion <= 0.05
  passes      true passes captured by the focus over the run / oracle's
              (oracle = top-K by current v each tick)

COMPARATORS (each compares shadow vs the weakest focused patch, both sides
measured the same way, the pre-registered 20% margin unless stated):
  a   raw hit yield (finds/spend) - LIVE, pre-registered
  b   hit yield x depletion 1/(1+trials/24)
  c   hierarchical posterior-mean PASS rate per attempt: Beta prior centred on
      the patch's CLASS pooled pass rate, strength N0 attempts
  d   posterior probability P(v_shadow > v_weakest) >= PROB under c's
      posteriors (normal approximation, deterministic); no margin
  e   surrogate index: shrunk hit yield x the CLASS's pooled P(pass | hit)
      (rung-1 evidence calibrated to the costly rung by class)

WORLDS (P patches in 4 classes; class screen base rate s_c and class mean
pass rate m_c from M3/M4, derived from data):
  measured   v_p = m_c x lognormal(0, SIGMA); h_p ~ Beta around s_c. The
             proxy is anti-aligned with v across classes, as live (M4)
  aligned    the same v; h_p rises with v's rank (h = 0.35 + 0.6 rank/P):
             the world where raw yield IS the right comparator
  depleting  measured, and v DECAYS with in-cluster trials,
             v(n) = v0 / (1 + n/DEPL_TRUE): depletion's best case
The plant (must read RED): `a` in `measured` has precision below c's.
The coverage twin: in `aligned`, no refined comparator may lose more than
NO_LOSS precision to `a`.

The allocator's index and focus are the shipped `attention_index` and the
F170 mirror's top-K-with-one-tick-application (`mc_f170_promotion_tenure`
verified that mirror against the shipped allocator, 3,240 ticks, 0
mismatches); comparator `a` is additionally checked tick for tick against
`focus_allocator.allocate_attention` on SHIPPED worlds.

RE-POINTED 2026-11-18 (session A8, F87; R-F118-2's route, ledger addendum 936,
citing CL-718's re-ruling, ledger note 13089836, built f78a2f37): the shipped
allocator now decides the shadow challenge on comparator d, so the shipped-path
mirror checks `d`, not `a`, tick for tick (patch ids carried to the allocator as
`class/id`, its `class_of` convention, with each patch's judged passes and
attempts). The oracle, the worlds, the comparators and every threshold are
unchanged; before the re-point the mirror read 514 mismatches in 1,620 ticks
against the d-deciding allocator, 0 at the research (f98b5b4d).

Run:  py -3.14 scripts/mc_f183_shadow_comparator.py --run-on YYYY-MM-DD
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
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.prospecting import focus_allocator as FA  # noqa: E402
from adaptive_apex.prospecting.attention_index import (  # noqa: E402
    DEPLETION_SCALE, PatchEvidence, attention_index)

ARTIFACT = REPO / "artifacts" / "mc_f183_shadow_comparator.json"

R24 = {
    "red": ["a (raw hit yield, live) in the measured world: precision below c's -> the plant"],
    "green": ["the chosen comparator: precision >= a's + MATERIAL in measured AND depleting, and >= a's - NO_LOSS in aligned (the coverage twin)"],
    "same_path": "every comparator reads the identical world draws (hits and passes pre-drawn per patch per attempt)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

COMPARATORS = ("a", "b", "c", "d", "e")
KINDS = ("measured", "aligned", "depleting")
# class: (n_patches, screen base rate s_c [M3/M4 class yield], mean pass rate m_c [M4])
CLASSES = {"crypto": (4, 0.882, 0.0004), "equity": (20, 0.606, 0.0029),
           "forex": (2, 0.744, 0.0049), "commodity": (4, 0.685, 0.0010)}
#   commodity m_c: 0 passes in 871 live; 0.0010 chosen a priori (half the
#   pooled rate) because a zero-rate class would make every comparator agree.
K, T = 8, 90                  # a priori, as F170: live k 8, 94 ticks
ATTEMPTS = 6                  # per focused patch per tick: live ~17,000 attempts / 94 ticks / ~30 patches
HISTORY = (10, 2000)          # log-uniform prior attempts, as F170 (live 39 .. ~2,800)
SIGMA = 1.0                   # a priori: patch spread inside a class (semis 0.018 vs equity 0.0029 is ~1.8 sd)
H_CONC = 20.0                 # a priori: Beta concentration of h_p around s_c
DEPL_TRUE = 300.0             # a priori: trials at which TRUE v halves in the depleting world
N0 = 500.0                    # a priori: prior strength (attempts) of the class prior in c/d
PROB = 0.80                   # a priori: d's posterior-probability bar
MARGIN = FA.SHADOW_MARGIN     # 0.20, pre-registered
MATERIAL = 0.05               # a priori, as F87/F170
NO_LOSS = 0.02                # a priori, as F170
#: the comparator the shipped allocator decides on, mirrored tick for tick: `a` at the research
#: (f98b5b4d); `d` since CL-718's re-ruling (ledger note 13089836), re-pointed by R-F118-2 (addendum 936)
SHIPPED_COMPARATOR = "d"


def _tick_id(t):
    return (dt.date(2026, 1, 1) + dt.timedelta(days=t)).isoformat()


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
    for p in pats:
        v0[p] = min(v0[p], 0.5 * h[p])
    prior = {p: int(math.exp(rng.uniform(math.log(HISTORY[0]), math.log(HISTORY[1]))))
             for p in pats}
    # pre-drawn uniforms: attempt j of patch p -> (u_hit, u_pass); the same for every comparator
    n_max = {p: prior[p] + ATTEMPTS * T for p in pats}
    u = {p: [(rng.random(), rng.random()) for _ in range(n_max[p])] for p in pats}
    return {"kind": kind, "pats": pats, "cls": cls, "v0": v0, "h": h, "prior": prior, "u": u}


def _v(w, p, n):
    """True pass rate per attempt of patch p after n in-cluster trials."""
    if w["kind"] == "depleting":
        return w["v0"][p] / (1.0 + n / DEPL_TRUE)
    return w["v0"][p]


def _attempt(w, p, j):
    uh, up = w["u"][p][j]
    hit = uh < w["h"][p]
    ok = hit and up < _v(w, p, j) / w["h"][p]
    return hit, ok


class State:
    def __init__(self, w):
        self.n = {p: 0 for p in w["pats"]}
        self.hits = {p: 0 for p in w["pats"]}
        self.passes = {p: 0 for p in w["pats"]}
        for p in w["pats"]:
            for _ in range(w["prior"][p]):
                self.step(w, p)

    def step(self, w, p):
        hit, ok = _attempt(w, p, self.n[p])
        self.n[p] += 1
        self.hits[p] += hit
        self.passes[p] += ok
        return ok


def _evidence(w, st):
    return [PatchEvidence(patch_id=p, looks=st.n[p], finds=float(st.hits[p]),
                          spend=float(st.n[p]), trials_in_cluster=st.n[p])
            for p in w["pats"]]


def _class_rates(w, st):
    out = {}
    for c in CLASSES:
        ps = [p for p in w["pats"] if w["cls"][p] == c]
        n = sum(st.n[p] for p in ps)
        hi = sum(st.hits[p] for p in ps)
        pa = sum(st.passes[p] for p in ps)
        out[c] = {"pass": pa / n if n else 0.0, "pass_per_hit": pa / hi if hi else 0.0}
    return out


def _post(w, st, cr, p):
    """c's posterior on v_p: Beta(alpha, beta), prior mean the class pooled pass rate
    (floored at one pass per 10,000 attempts so a zero class keeps a proper prior)."""
    m = max(cr[w["cls"][p]]["pass"], 1e-4)
    a = m * N0 + st.passes[p]
    b = (1 - m) * N0 + st.n[p] - st.passes[p]
    return a, b


def _score(comp, w, st, cr, pool, p):
    y = st.hits[p] / st.n[p] if st.n[p] else 0.0
    if comp == "a":
        return y
    if comp == "b":
        return y / (1.0 + st.n[p] / DEPLETION_SCALE)
    if comp == "c":
        a, b = _post(w, st, cr, p)
        return a / (a + b)
    if comp == "e":
        wgt = st.n[p] / (st.n[p] + 8.0)  # the index's own shrinkage K
        shr = wgt * y + (1 - wgt) * pool
        return shr * cr[w["cls"][p]]["pass_per_hit"]
    raise ValueError(comp)


def _beats(comp, w, st, cr, pool, s, k):
    if comp == "d":
        a1, b1 = _post(w, st, cr, s)
        a2, b2 = _post(w, st, cr, k)
        m1, m2 = a1 / (a1 + b1), a2 / (a2 + b2)
        v1 = a1 * b1 / ((a1 + b1) ** 2 * (a1 + b1 + 1))
        v2 = a2 * b2 / ((a2 + b2) ** 2 * (a2 + b2 + 1))
        z = (m1 - m2) / math.sqrt(v1 + v2) if v1 + v2 > 0 else 0.0
        return 0.5 * (1 + math.erf(z / math.sqrt(2))) >= PROB
    ys, yk = _score(comp, w, st, cr, pool, s), _score(comp, w, st, cr, pool, k)
    return ys > yk * (1 + MARGIN) and st.n[s] > 0


def _run(kind, seed, wi, comp, shipped):
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    st = State(w)
    pending = None
    r = {"challenges": 0, "promos": 0, "true_promos": 0, "true_beats": 0, "recalled": 0,
         "drained_promos": 0, "passes": 0, "oracle": 0.0, "captured_v": 0.0, "mismatch": 0}
    led = gov = tmp = None
    if shipped:
        from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
        from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES, FabricLedger
        tmp = tempfile.TemporaryDirectory()
        led = FabricLedger(pathlib.Path(tmp.name) / "fabric.jsonl")
        gov = BudgetGovernor(Envelope.load(REPO / "data" / "prospecting" / "envelope_phase1.json"))
        zero = {kk: 0.0 for kk in BUDGET_TYPES}
    for t in range(T):
        tick = _tick_id(t)
        ev = _evidence(w, st)
        tf = sum(e.finds for e in ev)
        ts = sum(e.spend for e in ev)
        pool = tf / ts if ts else 0.0
        wl = max(2, sum(e.looks for e in ev))
        idx = sorted(((e, attention_index(e, pool_yield_per_cost=pool, window_looks=wl).value)
                      for e in ev), key=lambda q: -q[1])
        by = {e.patch_id: q for e, q in idx}
        focus = [e.patch_id for e, _ in idx[:K]]
        if pending is not None:  # F170: applied at the next tick, one tick
            pr, dp = pending
            if pr not in focus:
                focus[focus.index(dp) if dp in focus else -1] = pr
        rest = [e.patch_id for e, _ in idx if e.patch_id not in focus]
        cr = _class_rates(w, st)
        promoted = None
        if rest:
            n_sh = max(1, int(FA.SHADOW_SLICE * len(focus)))
            rs = sorted(rest)
            off = sum(ord(c) for c in tick) % len(rs)
            weakest = focus[-1]
            for i in range(min(n_sh, len(rs))):
                s = rs[(off + i) % len(rs)]
                r["challenges"] += 1
                vs, vk = _v(w, s, st.n[s]), _v(w, weakest, st.n[weakest])
                truly = vs > vk * (1 + MARGIN)
                r["true_beats"] += truly
                if _beats(comp, w, st, cr, pool, s, weakest) and promoted is None:
                    promoted = (s, weakest)
                    r["promos"] += 1
                    r["true_promos"] += vs > vk
                    r["recalled"] += truly
                    r["drained_promos"] += 1.0 / (1.0 + st.n[s] / DEPLETION_SCALE) <= 0.05
        if shipped and comp == SHIPPED_COMPARATOR:
            sid = {p: f"{w['cls'][p]}/{p}" for p in w["pats"]}
            ev_shipped = [PatchEvidence(patch_id=sid[e.patch_id], looks=e.looks, finds=e.finds,
                                        spend=e.spend, trials_in_cluster=e.trials_in_cluster,
                                        passes=st.passes[e.patch_id], pass_attempts=st.n[e.patch_id])
                          for e in ev]
            res = FA.allocate_attention(
                evidence=ev_shipped, governor=gov, spend_so_far=dict(zero), ledger=led,
                on=tick, tick_id=tick, top_k=K, rotation_seed=sum(ord(c) for c in tick))
            want = tuple(sid[q] for q in promoted) if promoted else (None, None)
            r["mismatch"] += (list(res.focus) != [sid[q] for q in focus]
                              or (res.promoted, res.displaced) != want)
        pending = promoted
        cur = {p: _v(w, p, st.n[p]) for p in w["pats"]}
        r["oracle"] += sum(sorted(cur.values(), reverse=True)[:K]) * ATTEMPTS
        r["captured_v"] += sum(cur[p] for p in focus) * ATTEMPTS
        for p in focus:
            for _ in range(ATTEMPTS):
                r["passes"] += st.step(w, p)
    if tmp is not None:
        tmp.cleanup()
    return r


def _job(a):
    return a, _run(*a)


def summarise(out):
    table = {}
    for (k, s, wi, comp, _sh), r in out:
        table.setdefault((k, s, comp), []).append(r)
    summary = {}
    for (k, s, comp), rs in sorted(table.items()):
        g = lambda f: sum(r[f] for r in rs)
        summary[f"{k}|{s}|{comp}"] = {
            "worlds": len(rs), "challenges": g("challenges"), "promotions": g("promos"),
            "precision": round(g("true_promos") / g("promos"), 4) if g("promos") else None,
            "recall": round(g("recalled") / g("true_beats"), 4) if g("true_beats") else None,
            "drained_share": round(g("drained_promos") / g("promos"), 4) if g("promos") else None,
            "value_over_oracle": round(g("captured_v") / g("oracle"), 5),
            "passes": g("passes"),
        }
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=60)
    ap.add_argument("--shipped", type=int, default=2)
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = args.seeds or [7, 11, fresh]
    jobs = [(k, s, wi, c, wi < args.shipped and c == SHIPPED_COMPARATOR)
            for k in KINDS for s in seeds for wi in range(args.worlds) for c in COMPARATORS]
    with mp.Pool() as pool:
        out = pool.map(_job, jobs, chunksize=2)
    mism = sum(r["mismatch"] for (_k, _s, _w, _c, sh), r in out if sh)
    shipped_ticks = T * sum(1 for (_k, _s, _w, _c, sh), _ in out if sh)
    summary = summarise(out)
    prec = lambda k, s, c: summary[f"{k}|{s}|{c}"]["precision"] or 0.0
    verdict = {}
    for s in seeds:
        v = {"plant_a_red": prec("measured", s, "a") < prec("measured", s, "c")}
        for c in ("b", "c", "d", "e"):
            v[c] = {
                "measured_gain": round(prec("measured", s, c) - prec("measured", s, "a"), 4),
                "depleting_gain": round(prec("depleting", s, c) - prec("depleting", s, "a"), 4),
                "aligned_loss": round(prec("aligned", s, "a") - prec("aligned", s, c), 4),
            }
            v[c]["passes_rule"] = (v[c]["measured_gain"] >= MATERIAL
                                   and v[c]["depleting_gain"] >= MATERIAL
                                   and v[c]["aligned_loss"] <= NO_LOSS)
        verdict[str(s)] = v
    qualifying = sorted(c for c in ("b", "c", "d", "e")
                        if all(verdict[str(s)][c]["passes_rule"] for s in seeds))
    green = mism == 0 and all(verdict[str(s)]["plant_a_red"] for s in seeds) and bool(qualifying)
    body = json.dumps({"gate": "mc_f183_shadow_comparator", "run_on": args.run_on,
                       "R24": R24, "seeds": seeds, "worlds_per_kind": args.worlds,
                       "constants": {"CLASSES": CLASSES, "K": K, "T": T, "ATTEMPTS": ATTEMPTS,
                                     "HISTORY": HISTORY, "SIGMA": SIGMA, "H_CONC": H_CONC,
                                     "DEPL_TRUE": DEPL_TRUE, "N0": N0, "PROB": PROB,
                                     "MARGIN": MARGIN, "MATERIAL": MATERIAL, "NO_LOSS": NO_LOSS},
                       "shipped_path": {"ticks": shipped_ticks, "mismatches": mism},
                       "summary": summary, "verdict": verdict, "qualifying": qualifying,
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    print(f"shipped-path ticks {shipped_ticks}, mismatches {mism}")
    for key, row in summary.items():
        print(key, row)
    for key, v in verdict.items():
        print(key, v)
    print("qualifying:", qualifying)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
