"""MC gate — F08 / CL-77, R-CL77-1: can the ruled phase-end BHY discover at the sweep's real m, by O2c?
Session A8, 2026-12-04. Pre-registration: research/R-CL77-1-phase-end-bhy-reach-four-steps.md section 4
(commit a0d6fa32), C4 amended in section 5 of the same note before this file was committed; both before this file.

    py -3.14 scripts/mc_cl77_bhy_reach.py                       # fixed seed 20261204
    py -3.14 scripts/mc_cl77_bhy_reach.py --seed 20261205       # fresh seed
    py -3.14 scripts/mc_cl77_bhy_reach.py --plant-no-continue   # must go RED (C3), exit 1
    py -3.14 scripts/mc_cl77_bhy_reach.py --plant-restated      # must go RED (C4), exit 1
    py -3.14 scripts/mc_cl77_bhy_reach.py --plant-from-draw-1   # must go RED (C2), exit 1
    py -3.14 scripts/mc_cl77_bhy_reach.py --quick               # smoke, never a verdict of record

O2c (the reference the build is tested against): draws 1-999 exactly as `screen_core.calibrated_p` draws them;
g999 >= h=10 -> p = (g999+1)/1000; else the SAME stream continues to the h-th exceedance at draw L (p = h/L)
or the cap N (p = (g+1)/(N+1)). A look stopped at its cap keeps its generator state and its frame, and is
resumed at phase end to `look_ledger.draws_needed(m_final)`.
WORLDS (a priori, the pre-registration's): a phase is m = 100 looks, 50 on_off_calibrated and 50 direction;
n = 500 bars of Student-t(5) returns, sigma 0.01, AR(1) phi 0.05; positions a Markov +1/-1 chain, mean run
20; 10 EDGES per phase (5 per statistic): on_off adds 0.3 sigma on +1 bars, direction sets the position's
sign to the return's sign with probability 0.58. I3/I4: 60 worlds per seed. I1: 20,000 null looks.
CRITERIA: C1 I1 share of p <= t within the upper binomial 99% band of t (t = 0.01, 0.001); C2 the first-999 p
equals `screen_core.calibrated_p` bit for bit; C3 BHY FDR <= 0.05 + the upper 99% MC half-width AND (exact
McNemar p > 0.01 on discordant edges, or O2c >= the oracle); C4 (amended) every topped-up p equals the look's
straight O2c p bit for bit, and the discovery set equals the straight O2c set, in every world. GREEN = all four (exit 0); any failing -> RED (exit 1).
FEASIBILITY (o4e): null_looks_I1 and edge_looks_I3 are counted from the worlds as generated, before any p is
scored, and handed to `prereg_feasibility.require_inputs`.
Deterministic: one SeedSequence child per world and per I1 look; no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from scipy.stats import binom, binomtest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import look_ledger as LL  # noqa: E402
from adaptive_apex.research import screen_core as SC  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-no-continue: O2c stops at 999 draws (the core today); BHY discovers nothing, C3's power fails -> RED (exit 1)",
            "--plant-restated: I4's top-up resumes on a back-adjusted frame (x1.01, +1e-5); C4's discovery sets differ -> RED (exit 1)",
            "--plant-from-draw-1: Besag & Clifford from draw 1 (O2a) replaces the 999-draw p; C2's identity fails -> RED (exit 1)"],
    "green": ["unplanted: I1 valid at t = 0.01 and 0.001 (C1), the 999-draw p identical (C2), BHY FDR within band and power not below the oracle (C3), top-up identical (C4); exit 0"],
    "same_path": "screen_core.resample_indices, screen_core.direction_statistic, screen_core.on_off, screen_core.calibrated_p, look_ledger.phase_end_control, look_ledger.draws_needed",
    "seeds": {"fixed": [20261204], "fresh": [20261205]},
}
OUT = os.path.join("artifacts", "mc_cl77_bhy_reach.json")
H = 10
FIRST = 999
M, EDGES_PER_STAT = 100, 5
N_BARS, SIGMA, PHI, RUN = 500, 0.01, 0.05, 20
ONOFF_SHIFT, DIR_HIT = 0.3, 0.58
Q = LL.PHASE_FDR_LEVEL


def world_look(rng, statistic, edge):
    """One look's (returns, positions)."""
    z = rng.standard_t(5, size=N_BARS) * SIGMA / math.sqrt(5 / 3)
    r = np.empty(N_BARS)
    prev = 0.0
    for i in range(N_BARS):
        prev = PHI * prev + z[i]
        r[i] = prev
    on, pos = bool(rng.random() < 0.5), np.empty(N_BARS)
    for i in range(N_BARS):
        if rng.random() < 1 / RUN:
            on = not on
        pos[i] = 1.0 if on else -1.0
    if edge and statistic == "on_off_calibrated":
        r = r + ONOFF_SHIFT * SIGMA * (pos > 0)
    elif edge and statistic == "direction":
        hit = rng.random(N_BARS) < DIR_HIT
        s = np.where(r > 0, 1.0, -1.0)
        pos = np.where(hit, s, -s)
    return r, pos


def stat_of(statistic, pos):
    if statistic == "direction":
        return lambda rr: SC.direction_statistic(rr, pos)

    def f(rr):
        o = SC.on_off(rr, pos)
        if not o.sufficient:
            raise SC.ScreenRefused("a side has no sample in this draw")
        return o.difference
    return f


def draw(rng, f, r, obs):
    """One null draw on the shipped resample; a refused draw is an exceedance (calibrated_p's rule)."""
    try:
        return float(f(r[SC.resample_indices(rng, len(r), model=SC.NULL_BLOCK)])) >= obs
    except SC.ScreenRefused:
        return True


class Stream:
    """One look's seeded null stream, run once; every estimator is read off the same draws."""

    def __init__(self, f, r, seed, upto):
        self.obs = float(f(r))
        rng = np.random.default_rng(seed)
        self.hits = np.zeros(upto, dtype=bool)
        for i in range(upto):
            self.hits[i] = draw(rng, f, r, self.obs)
        self.cum = np.cumsum(self.hits)

    def g(self, k):
        return int(self.cum[k - 1]) if k else 0

    def first999(self):
        return (self.g(FIRST) + 1) / (FIRST + 1)

    def o2c(self, cap, from_draw_1=False, no_continue=False):
        if no_continue:
            return self.first999(), False
        if not from_draw_1 and self.g(FIRST) >= H:
            return (self.g(FIRST) + 1) / (FIRST + 1), False
        idx = np.nonzero(self.hits[:cap])[0]
        if len(idx) >= H:
            return H / (int(idx[H - 1]) + 1), False
        return (self.g(cap) + 1) / (cap + 1), True

    def oracle(self, n):
        return (self.g(n) + 1) / (n + 1)


def o2c_live(f, r, seed, cap):
    """O2c as a build would RUN it (not read off a stream): returns (p, capped, saved state, frame, g)."""
    obs = float(f(r))
    rng = np.random.default_rng(seed)
    g = 0
    for i in range(1, cap + 1):
        g += draw(rng, f, r, obs)
        if i == FIRST and g >= H:
            return (g + 1) / (FIRST + 1), False, None, None, g
        if i > FIRST and g >= H:
            return H / i, False, None, None, g
    return (g + 1) / (cap + 1), True, json.loads(json.dumps(rng.bit_generator.state)), (r.copy(), obs), g


def top_up(f, saved, frame, g, from_cap, to_cap, restated=False):
    r, obs = frame
    if restated:
        r = r * 1.01 + 1e-5
    rng = np.random.default_rng()
    rng.bit_generator.state = saved
    for i in range(from_cap + 1, to_cap + 1):
        g += draw(rng, f, r, obs)
        if g >= H:
            return H / i
    return (g + 1) / (to_cap + 1)


def run(seed, worlds, n_i1, plants):
    root = np.random.SeedSequence(seed)
    w_kids, i1_kids = root.spawn(2)
    w_seqs, i1_seqs = w_kids.spawn(worlds), i1_kids.spawn(n_i1)
    n_full = LL.draws_needed(M)
    n_under = LL.draws_needed(33)
    plan = [("on_off_calibrated", k < EDGES_PER_STAT) for k in range(M // 2)] + \
           [("direction", k < EDGES_PER_STAT) for k in range(M // 2)]
    feas = pf.require_inputs({"null_looks_I1": pf.times_entry(n_i1),
                              "edge_looks_I3": pf.times_entry(worlds * 2 * EDGES_PER_STAT)})
    feas["read_before_scoring"] = True
    res = {"feasibility": feas, "draws_full": n_full, "draws_under": n_under, "m": M}

    # I1 — validity on null looks
    below = {0.01: 0, 0.001: 0}
    for j, ss in enumerate(i1_seqs):
        rng = np.random.default_rng(ss)
        stat = "direction" if j % 2 else "on_off_calibrated"
        r, pos = world_look(rng, stat, False)
        f = stat_of(stat, pos)
        cs = int(rng.integers(0, 2 ** 62))
        if plants["from_draw_1"] or plants["no_continue"]:
            p, _ = Stream(f, r, cs, n_full).o2c(n_full, from_draw_1=plants["from_draw_1"],
                                                no_continue=plants["no_continue"])
        else:
            p = o2c_live(f, r, cs, n_full)[0]
        for t in below:
            below[t] += p <= t
    c1 = {}
    for t, k in below.items():
        hi = float(binom.ppf(0.995, n_i1, t) / n_i1)
        c1[str(t)] = {"share": k / n_i1, "count": k, "band99_upper": hi, "holds": bool(k / n_i1 <= hi)}
    res["C1"] = {"looks": n_i1, "by_t": c1, "holds": all(v["holds"] for v in c1.values())}

    # I2, I3, I4 — the phases
    mism2, fdp_o2c, fdp_or, disc_edges = 0, [], [], {"o2c": 0, "oracle": 0}
    only = {"o2c": 0, "oracle": 0}
    mism4, mism4p, capped_under = 0, 0, 0
    for w, ss in enumerate(w_seqs):
        rng = np.random.default_rng(ss)
        looks_o2c, looks_or, looks_i4, truth = [], [], [], {}
        for k, (stat, edge) in enumerate(plan):
            r, pos = world_look(rng, stat, edge)
            f = stat_of(stat, pos)
            cs = int(rng.integers(0, 2 ** 62))
            tid = f"W{w}-L{k}"
            truth[tid] = edge
            st = Stream(f, r, cs, n_full)
            shipped = SC.calibrated_p(f, r, seed=cs, draws=FIRST).p_value
            mine = st.o2c(n_full, from_draw_1=True)[0] if plants["from_draw_1"] else st.first999()
            mism2 += mine != shipped
            p_c, _ = st.o2c(n_full, from_draw_1=plants["from_draw_1"], no_continue=plants["no_continue"])
            p_straight = st.o2c(n_full)[0]
            looks_o2c.append(LL.Look(tid, p_c, shape=stat))
            looks_or.append(LL.Look(tid, st.oracle(n_full), shape=stat))
            # I4: run live at the under-forecast cap, then top up at phase end
            p4, capped, saved, frame, g = o2c_live(f, r, cs, n_under)
            if capped:
                capped_under += 1
                p4 = top_up(f, saved, frame, g, n_under, n_full, restated=plants["restated"])
                mism4p += p4 != p_straight
            looks_i4.append(LL.Look(tid, p4, shape=stat))
        ctl = {name: LL.phase_end_control(lk, phase=f"W{w}")
               for name, lk in (("o2c", looks_o2c), ("oracle", looks_or), ("i4", looks_i4))}
        for name, fd in (("o2c", fdp_o2c), ("oracle", fdp_or)):
            d = set(ctl[name].discoveries)
            fd.append(sum(1 for x in d if not truth[x]) / max(len(d), 1))
            disc_edges[name] += sum(1 for x in d if truth[x])
        d_c, d_o = set(ctl["o2c"].discoveries), set(ctl["oracle"].discoveries)
        only["o2c"] += sum(1 for x in d_c - d_o if truth[x])
        only["oracle"] += sum(1 for x in d_o - d_c if truth[x])
        mism4 += len(set(ctl["i4"].discoveries) ^ d_c)
    res["C2"] = {"looks": worlds * M, "mismatches": mism2, "holds": mism2 == 0}
    fd = np.array(fdp_o2c)
    half = float(2.576 * fd.std(ddof=1) / math.sqrt(len(fd))) if len(fd) > 1 else float("inf")
    b, c = only["o2c"], only["oracle"]
    mp = float(binomtest(b, b + c, 0.5).pvalue) if b + c else 1.0
    edges = worlds * 2 * EDGES_PER_STAT
    res["C3"] = {"fdr_o2c": float(fd.mean()), "fdr_oracle": float(np.mean(fdp_or)), "half_width99": half,
                 "power_o2c": disc_edges["o2c"] / edges, "power_oracle": disc_edges["oracle"] / edges,
                 "discordant_o2c_only": b, "discordant_oracle_only": c, "mcnemar_exact_p": mp,
                 "holds": bool(fd.mean() <= Q + half and (mp > 0.01 or disc_edges["o2c"] >= disc_edges["oracle"])
                               and disc_edges["oracle"] > 0)}
    res["C4"] = {"mismatched_looks": mism4, "mismatched_p": mism4p,
                 "looks_capped_at_under_forecast": capped_under,
                 "holds": mism4 == 0 and mism4p == 0}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-no-continue", action="store_true")
    ap.add_argument("--plant-restated", action="store_true")
    ap.add_argument("--plant-from-draw-1", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    plants = {"no_continue": a.plant_no_continue, "restated": a.plant_restated, "from_draw_1": a.plant_from_draw_1}
    worlds, n_i1 = (4, 600) if a.quick else (60, 20_000)
    try:
        res = run(a.seed, worlds, n_i1, plants)
    except pf.Infeasible as exc:
        print(json.dumps({"verdict": "INFEASIBLE", "feasibility": exc.args[0] if exc.args else None},
                         indent=2, default=str))
        return 3
    res.update({"seed": a.seed, "plants": plants, "quick": a.quick, "R24": R24, "worlds": worlds,
                "prereg": "research/R-CL77-1-phase-end-bhy-reach-four-steps.md section 4, a0d6fa32"})
    ok = all(res[c]["holds"] for c in ("C1", "C2", "C3", "C4"))
    code = 0 if ok else 1
    res["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    out = a.out or (OUT if (a.seed == 20261204 and not any(plants.values()) and not a.quick) else None)
    if out:
        write_record(text + "\n", os.path.join(REPO, out) if not os.path.isabs(out) else out)
    return code


if __name__ == "__main__":
    sys.exit(main())
