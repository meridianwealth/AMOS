"""MC for F183: the tenure of an APPLIED shadow promotion, re-done under the
ruled comparator d (CL-718, addendum 1248). F170 (A8, addendum 1221) chose a
one-tick tenure on a raw-yield comparator; Hussain sent it back for the four
steps. Pre-registration: section 6 of `research/R-F183-tenure-under-d.md`;
every policy, world and rule here is copied from it, written before the run.

POLICIES (one promotion per tick at most; comparator d = posterior
P(v_shadow > v_weakest) >= 0.80 on class-shrunk pass posteriors, N0 500):
  none          promotions recorded, never applied (the PLANT: applied share 0)
  one_tick      AS BUILT (F170): applied at the next tick, then the index governs
  rechallenge   holds while d still says the holder beats the weakest
                index-focused patch (the entry test, re-run each tick)
  mvt           holds while the holder's posterior pass mean >= the fabric's
                pooled pass rate (P-R3 on the costly rung)
  exposure      holds EXPOSE ticks unconditionally (enough attempts to learn
                the holder), then as `rechallenge`

INDEX: the shipped index (hit|24) and CL-729's recommended fh|300, both from
`scripts/mc_cl729_index_terms.py` (same worlds, same rescale).

WORLDS (from mc_cl729_index_terms): confounded, aligned, mixed (the live-like
world), and mixed_break: mixed in which each patch, with probability
BREAK_P, has its true rate redrawn from its class at a uniform tick (a
breakpoint invisible to rung 1; F170's LIMIT L2).

SCORE: value over oracle (VoO) as CL-729; also the applied share, the share of
slot-ticks held by a patch whose true v is below the fabric's mean true v
(barren share), promotions, and focus churn (slots changed per tick).

Run:  py -3.14 scripts/mc_f183_tenure_under_d.py --run-on YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import multiprocessing as mp
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
for _p in (str(REPO), str(REPO / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.prospecting import attention_index as AI  # noqa: E402
from adaptive_apex.prospecting import focus_allocator as FA  # noqa: E402
import mc_cl729_index_terms as M  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f183_tenure_under_d.json"

R24 = {
    "red": ["`none` (promotion never applied): applied share below 1 -> the plant"],
    "green": ["one_tick stands unless a holding policy gains >= MATERIAL and > 2 x the across-seed sd of its gain over one_tick in mixed AND mixed_break under BOTH indices, losing <= NO_LOSS in confounded and aligned"],
    "same_path": "every policy reads the identical world draws (hits and passes pre-drawn per patch per attempt)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

POLICIES = ("none", "one_tick", "rechallenge", "mvt", "exposure")
HOLDING = ("rechallenge", "mvt", "exposure")
INDICES = ("hit|24", "fh|300")
KINDS = ("confounded", "aligned", "mixed", "mixed_break")
K, T, ATTEMPTS = M.K, M.T, M.ATTEMPTS
N0 = M.N0                     # 500, as CL-718's d
PROB = 0.80                   # d's posterior bar, as ruled (CL-718)
EXPOSE = 5                    # a priori: 5 ticks x 6 attempts = 30 attempts, about one N0/16 of evidence
BREAK_P = 0.5                 # a priori: half the patches break once inside a phase
MATERIAL = 0.05               # a priori, as F170 / A8 / CL-729; sensitivity reported at 0.01-0.03
NO_LOSS = 0.02                # a priori, as F170 / A8 / CL-729
SENSITIVITY = (0.01, 0.02, 0.03, 0.05)


def _world(kind, rng):
    w = M._world("mixed" if kind == "mixed_break" else kind, rng)
    w["kind"] = kind
    w["bp"], w["v1"] = {}, {}
    if kind == "mixed_break":
        for p in w["pats"]:
            if rng.random() < BREAK_P:
                _n, _s, m = M.CLASSES[w["cls"][p]]
                w["bp"][p] = rng.randrange(1, T)
                w["v1"][p] = min(m * math.exp(rng.gauss(0.0, M.SIGMA)), 0.5 * w["h"][p])
    w["t"] = 0
    return w


def _v(w, p, n):
    v0 = w["v1"][p] if p in w["bp"] and w["t"] >= w["bp"][p] else w["v0"][p]
    return v0 / (1.0 + n / M.DEPL_TRUE)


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


def _post(w, st, cp, p):
    m = max(cp[w["cls"][p]]["pass"], 1e-4)
    return m * N0 + st.passes[p], (1 - m) * N0 + st.n[p] - st.passes[p]


def _d_beats(w, st, cp, s, k):
    a1, b1 = _post(w, st, cp, s)
    a2, b2 = _post(w, st, cp, k)
    m1, m2 = a1 / (a1 + b1), a2 / (a2 + b2)
    v1 = a1 * b1 / ((a1 + b1) ** 2 * (a1 + b1 + 1))
    v2 = a2 * b2 / ((a2 + b2) ** 2 * (a2 + b2 + 1))
    z = (m1 - m2) / math.sqrt(v1 + v2) if v1 + v2 > 0 else 0.0
    return 0.5 * (1 + math.erf(z / math.sqrt(2))) >= PROB


def _ranking(index, w, st, fh):
    y, d = index.split("|")
    AI.DEPLETION_SCALE = float(d)
    cp = M._class_pool(w, st)
    raw, pool_hit = M._yield(y, w, st, cp, fh)
    tot = sum(st.n.values())
    pool_raw = sum(raw[p] * st.n[p] for p in w["pats"]) / tot
    scale = pool_hit / pool_raw if pool_raw > 0 else 0.0
    idx = []
    for p in w["pats"]:
        ev = AI.PatchEvidence(patch_id=p, looks=st.n[p], finds=raw[p] * scale * st.n[p],
                              spend=float(st.n[p]), trials_in_cluster=st.n[p])
        idx.append((p, AI.attention_index(ev, pool_yield_per_cost=pool_hit,
                                          window_looks=max(2, tot)).value))
    AI.DEPLETION_SCALE = 24.0
    idx.sort(key=lambda q: (-q[1], q[0]))
    return [p for p, _ in idx], cp


def _run(kind, seed, wi, index, policy):
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    st = State(w)
    fh = M.fit_fh(w, st) if index.startswith("fh") else None
    holders = {}                 # patch -> tick it entered
    pending = None
    prev_focus = None
    r = {"oracle": 0.0, "captured_v": 0.0, "promos": 0, "applied": 0, "due": 0,
         "barren_slot_ticks": 0, "slot_ticks": 0, "churn": 0}
    for t in range(T):
        w["t"] = t
        tick = (dt.date(2026, 1, 1) + dt.timedelta(days=t)).isoformat()
        order, cp = _ranking(index, w, st, fh)
        # end holds by policy (a holder is judged against the weakest index-focused non-holder)
        base = [p for p in order if p not in holders][:K - len(holders)]
        weakest = base[-1] if base else order[K - 1]
        for p, since in list(holders.items()):
            keep = False
            if policy == "rechallenge":
                keep = _d_beats(w, st, cp, p, weakest)
            elif policy == "mvt":
                a, b = _post(w, st, cp, p)
                pooled = sum(st.passes.values()) / sum(st.n.values())
                keep = a / (a + b) >= pooled
            elif policy == "exposure":
                keep = (t - since < EXPOSE) or _d_beats(w, st, cp, p, weakest)
            if not keep:
                del holders[p]
        if pending is not None:
            r["due"] += 1
            if policy != "none":
                holders[pending] = t
        focus = [p for p in holders if p in w["pats"]]
        focus += [p for p in order if p not in focus][:K - len(focus)]
        focus = focus[:K]
        if pending is not None and pending in focus:
            r["applied"] += 1
        pending = None
        rest = sorted(p for p in w["pats"] if p not in focus)
        shadow = rest[sum(ord(ch) for ch in tick) % len(rest)] if rest else None
        if shadow is not None:
            idx_focus = [p for p in focus if p not in holders] or focus
            wk = max(idx_focus, key=order.index)    # the weakest index-focused patch
            if _d_beats(w, st, cp, shadow, wk):
                pending = shadow
                r["promos"] += 1
        cur = {p: _v(w, p, st.n[p]) for p in w["pats"]}
        mean_v = sum(cur.values()) / len(cur)
        r["oracle"] += sum(sorted(cur.values(), reverse=True)[:K])
        r["captured_v"] += sum(cur[p] for p in focus)
        r["slot_ticks"] += len(focus)
        r["barren_slot_ticks"] += sum(1 for p in focus if cur[p] < mean_v)
        if prev_focus is not None:
            r["churn"] += len(set(focus) - set(prev_focus))
        prev_focus = focus
        for p in focus + ([shadow] if shadow else []):
            for _ in range(ATTEMPTS):
                st.step(w, p)
        if policy == "one_tick":
            holders = {}         # a one-tick holder leaves when its tick ends (F170 as built)
    return r


def _job(a):
    return a, _run(*a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = args.seeds or [7, 11, fresh]
    jobs = [(k, s, wi, ix, pol) for k in KINDS for s in seeds for wi in range(args.worlds)
            for ix in INDICES for pol in POLICIES]
    with mp.Pool() as pool:
        out = pool.map(_job, jobs, chunksize=4)
    table = {}
    for (k, s, _wi, ix, pol), r in out:
        table.setdefault((k, s, ix, pol), []).append(r)
    summary = {}
    for (k, s, ix, pol), rs in sorted(table.items()):
        g = lambda f: sum(r[f] for r in rs)
        summary[f"{k}|{s}|{ix}|{pol}"] = {
            "voo": round(g("captured_v") / g("oracle"), 4),
            "applied_share": round(g("applied") / g("due"), 4) if g("due") else None,
            "promotions": g("promos"),
            "barren_share": round(g("barren_slot_ticks") / g("slot_ticks"), 4),
            "churn_per_tick": round(g("churn") / (len(rs) * (T - 1)), 3),
        }
    voo = lambda k, s, ix, pol: summary[f"{k}|{s}|{ix}|{pol}"]["voo"]
    plant_red = all((summary[f"{k}|{s}|{ix}|none"]["applied_share"] or 0.0) < 1.0
                    for k in KINDS for s in seeds for ix in INDICES)
    gains = {}
    for pol in HOLDING:
        for ix in INDICES:
            for k in KINDS:
                ds = [voo(k, s, ix, pol) - voo(k, s, ix, "one_tick") for s in seeds]
                gains[f"{pol}|{ix}|{k}"] = {"per_seed": [round(x, 4) for x in ds],
                                           "mean": round(statistics.mean(ds), 4),
                                           "sd": round(statistics.pstdev(ds), 4)}

    def qualifies(pol, mat):
        for ix in INDICES:
            for k in ("mixed", "mixed_break"):
                g = gains[f"{pol}|{ix}|{k}"]
                if not (min(g["per_seed"]) >= mat and g["mean"] > 2 * g["sd"]):
                    return False
            for k in ("confounded", "aligned"):
                if -min(gains[f"{pol}|{ix}|{k}"]["per_seed"]) > NO_LOSS:
                    return False
        return True

    qualifying = [p for p in HOLDING if qualifies(p, MATERIAL)]
    sensitivity = {str(m): [p for p in HOLDING if qualifies(p, m)] for m in SENSITIVITY}
    green = plant_red
    body = json.dumps({"gate": "mc_f183_tenure_under_d", "run_on": args.run_on, "R24": R24,
                       "seeds": seeds, "worlds_per_kind": args.worlds,
                       "constants": {"K": K, "T": T, "ATTEMPTS": ATTEMPTS, "N0": N0, "PROB": PROB,
                                     "EXPOSE": EXPOSE, "BREAK_P": BREAK_P, "MATERIAL": MATERIAL,
                                     "NO_LOSS": NO_LOSS, "SENSITIVITY": SENSITIVITY},
                       "plant_red": plant_red, "summary": summary, "gains_over_one_tick": gains,
                       "qualifying_at_material": qualifying, "sensitivity": sensitivity,
                       "verdict": (f"holding policy {qualifying} replaces one_tick" if qualifying
                                   else "one_tick stands"),
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    for key, row in summary.items():
        print(key, row)
    for key, g in gains.items():
        print("gain", key, g)
    print("plant red:", plant_red, "| qualifying:", qualifying, "| sensitivity:", sensitivity)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
