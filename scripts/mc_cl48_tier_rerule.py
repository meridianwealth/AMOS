r"""CL-48 link 1 — once the tier floor is met, may the loop APPLY the re-ruled split?

    py -3.14 scripts/mc_cl48_tier_rerule.py --seed 20261016 [--reps 2000]
    py -3.14 scripts/mc_cl48_tier_rerule.py --seed 20261016 --plant no_test
    py -3.14 scripts/mc_cl48_tier_rerule.py --real

THE QUESTION (Hussain via amos-assistant, 2026-10-16, addendum 763's dated
note): `adaptive_apex/research/creation_feedback.py` `tier_rerule` RECORDS the
re-ruled 50/35/15 split. Once every tier holds 30 tries (R-CL14-FLOOR, addendum
702, RULED and held fixed), should the loop present the split first (A), apply
it at the floor (B), or apply it only under a pre-registered test with a
cooldown (C)?

THE PRE-REGISTRATION GOVERNS. Every input, world, invariant and plant is fixed
in `artifacts/mc_cl48_tier_rerule/preregistration.md` (its sha1 is beside it),
written before this script first ran. This docstring restates nothing from it.

FIDELITY. The re-ruling arithmetic is the build's own: this script calls
`adaptive_apex.research.tier_budget.re_rule` with the build's shrinkage
(`creation_feedback.TIER_SHRINKAGE`) and the RULED floor
(`creation_feedback.TIER_MIN_FORWARD`), read from the modules, never copied.
Only the floor_5 plant passes another floor, and it exists to read RED.

WHAT IS ASSUMED, AND IS NOT TRUE TODAY. Each phase's tries are spent exactly
by the current split. No allocator in the estate does this
(`hunt_allocation.py`: *"tier split R-CL-14 reported only"*). The gate measures
what each option WOULD do once such an allocator exists.

READ-ONLY. `--real` reads `data/loop_state/bg_progress.jsonl` through
`creation_feedback.tier_counts` and writes nothing to `data/`.

DETERMINISM. Seeded generators keyed on (seed, world, pace, option); no clock.
Records are written under `artifacts/mc_cl48_tier_rerule/` through
`gate_report.write_record`, so an existing record is never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import gammaln
from scipy.stats import chi2

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import creation_feedback as cf  # noqa: E402
from adaptive_apex.research.tier_budget import (  # noqa: E402
    OPENING_SPLIT, TIERS, TierBudgetMisuse, re_rule)

R24 = {
    "red": [
        "--plant no_test: C applies without the homogeneity test - I1 RED (it moves in every null world)",
        "--plant floor_5: C passes a floor of 5 to re_rule - I0 RED (a split moves while UU holds 10 or 20 tries)",
        "--plant no_cooldown: C may move in consecutive phases - I3 RED",
        "--plant never_fires: C with alpha 0 - I2 RED in every cell (the base run is RED in one cell; disclosed)",
        "--assess --plant e2_is_e1: the switchback verdict replaced by the computed counterfactual - J2 RED (crowding fools it)",
        "--assess --plant never_works: WORKS never declared - J3 RED",
        "--assess --plant no_bound: WORKS on the point estimate - J1 RED (and J2, disclosed)",
    ],
    "green": [
        "I0 no option applies a split while any tier holds fewer than 30 tries",
        "I1 C moves the split in at most 5% (+2 MC SE) of equal-rate worlds over 8 phases",
        "I3 C never changes the split in consecutive phases",
        "J1 neither estimator declares WORKS in more than 5% (+2 MC SE) of null worlds",
        "J2 the switchback declares WORKS in at most 5% (+2 MC SE) of crowding worlds whose true gain is not positive",
        "J3 both estimators declare WORKS in at least 80% of uu_4x worlds at 20,000 tries a phase",
    ],
    "same_path": "plants and the clean run call the same run_world / assess_world on the same seeded generators; each plant changes one setting of option C or of the verdict",
    "seeds": {"fixed": [20261016, 7], "fresh": "1016, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_cl48_tier_rerule"
PREREG = OUT / "preregistration.md"

PRIOR = np.array([OPENING_SPLIT[t] for t in TIERS])
FLOOR = cf.TIER_MIN_FORWARD          # RULED, R-CL14-FLOOR (addendum 702)
SHRINK = cf.TIER_SHRINKAGE
BASE = 23 / 11062                    # derived from data, see preregistration
HORIZON = 8
PACES = (860, 5000, 20000)
ALPHA = 0.05
LOOK_ALPHA = ALPHA / HORIZON         # Bonferroni over the horizon's 8 looks
MATERIALITY = 1.5
COOLDOWN = 1
EPS = 1e-9

WORLDS = {
    "null":        dict(mult=(1, 1, 1)),
    "null_low":    dict(mult=(1, 1, 1), base=0.001),
    "null_high":   dict(mult=(1, 1, 1), base=0.004),
    "uu_0x":       dict(mult=(1, 1, 0)),
    "uu_half":     dict(mult=(1, 1, 0.5)),
    "uu_2x":       dict(mult=(1, 1, 2)),
    "uu_4x":       dict(mult=(1, 1, 4)),
    "kk_1.5x":     dict(mult=(1.5, 1, 1)),
    "kk_2x":       dict(mult=(2, 1, 1)),
}
FLOOR_WORLD = dict(mult=(4, 1, 1), uu_fixed=10, pace=20000)
NULLS = ("null", "null_low", "null_high")
POWER_WORLDS = ("uu_0x", "uu_4x")
POWER_PACES = (5000, 20000)

PLANTS = {
    "no_test":     dict(test=False),
    "never_fires": dict(alpha=0.0),
    "floor_5":     dict(floor=5),
    "no_cooldown": dict(cooldown=0),
}


# ------------------------------------------------------------- the test

@lru_cache(maxsize=200_000)
def homogeneity_p(k: tuple, n: tuple) -> float:
    """p-value for equal survival rates across tiers, from cumulative counts.
    Exact conditional multinomial test when any expected count is below 5,
    likelihood-ratio G against chi-square(2) otherwise (preregistration)."""
    k_arr, n_arr = np.array(k, float), np.array(n, float)
    S, N = k_arr.sum(), n_arr.sum()
    if S == 0 or S == N:
        return 1.0
    pi = n_arr / N
    exp_s, exp_f = S * pi, (N - S) * pi
    if min(exp_s.min(), exp_f.min()) >= 5.0:
        obs = np.concatenate([k_arr, n_arr - k_arr])
        exp = np.concatenate([exp_s, exp_f])
        m = obs > 0
        g = 2.0 * float((obs[m] * np.log(obs[m] / exp[m])).sum())
        return float(chi2.sf(g, 2))
    s = int(S)
    a = np.arange(s + 1)[:, None]
    b = np.arange(s + 1)[None, :]
    c = s - a - b
    ok = c >= 0
    cc = np.where(ok, c, 0)
    with np.errstate(divide="ignore"):
        lp = (gammaln(s + 1) - gammaln(a + 1) - gammaln(b + 1) - gammaln(cc + 1)
              + a * np.log(pi[0]) + b * np.log(pi[1]) + cc * np.log(pi[2]))
    lp = np.where(ok, lp, -np.inf)
    ko = [int(x) for x in k]
    lobs = lp[ko[0], ko[1]]
    return float(min(1.0, np.exp(lp[lp <= lobs + 1e-9]).sum()))


def material(k, n, m: float) -> bool:
    r = (np.asarray(k, float) + 0.5) / (np.asarray(n, float) + 1.0)
    return r.max() / r.min() >= m


def proposal(n, k, floor):
    """`re_rule`'s split from cumulative counts, or None when it refuses."""
    try:
        rr = re_rule(spawned=dict(zip(TIERS, (int(x) for x in n))),
                     survived=dict(zip(TIERS, (int(x) for x in k))),
                     minimum_forward_count=floor,
                     minimum_forward_count_provenance="gate",
                     shrinkage_weight=SHRINK,
                     shrinkage_weight_provenance="build's TIER_SHRINKAGE")
    except TierBudgetMisuse:
        return None
    return np.array([rr.split[t] for t in TIERS])


def target_split(rates):
    """`re_rule` at the TRUE rates, from huge noiseless counts."""
    big = 10**9
    return proposal([big] * 3, [round(big * r) for r in rates], 0)


# ------------------------------------------------------------- one world

def run_world(option, mult, base, pace, reps, rng, uu_fixed=None, cfg=None):
    cfg = {"test": True, "alpha": LOOK_ALPHA, "floor": FLOOR,
           "cooldown": COOLDOWN, "materiality": MATERIALITY, **(cfg or {})}
    rates = np.array(mult, float) * base
    out = dict(moved=0, moved_by4=0, survivors=[], final=[], floor_breach=0,
               consecutive=0, first_move=[], n_changes=[])
    for _ in range(reps):
        split = PRIOR.copy()
        n = np.zeros(3, int)
        k = np.zeros(3, int)
        moved = moved4 = breach = consec = False
        last_change = -10
        first = None
        changes = 0
        pending = None                      # A-lag's proposal from last phase
        total = 0
        for ph in range(1, HORIZON + 1):
            tries = np.rint(split * pace).astype(int)
            if uu_fixed is not None:
                tries[2] = uu_fixed
            surv = rng.binomial(tries, rates)
            n += tries
            k += surv
            total += int(surv.sum())
            new = None
            if option == "B":
                new = proposal(n, k, cfg["floor"])
            elif option == "A_lag":
                new, pending = pending, proposal(n, k, cfg["floor"])
            elif option == "C":
                if ph - last_change > cfg["cooldown"]:
                    p = proposal(n, k, cfg["floor"])
                    if p is not None:
                        fire = material(k, n, cfg["materiality"])
                        if fire and cfg["test"]:
                            fire = homogeneity_p(tuple(int(x) for x in k),
                                                 tuple(int(x) for x in n)) < cfg["alpha"]
                        if fire:
                            new = p
            if new is not None and np.abs(new - split).max() > EPS:
                if n.min() < FLOOR:
                    breach = True
                if ph - last_change == 1:
                    consec = True
                split = new
                last_change = ph
                changes += 1
                if first is None:
                    first = ph
            if np.abs(split - PRIOR).max() > EPS:
                moved = True
                if ph <= 4:
                    moved4 = True
        out["moved"] += moved
        out["moved_by4"] += moved4
        out["floor_breach"] += breach
        out["consecutive"] += consec
        out["survivors"].append(total)
        out["final"].append(split)
        out["first_move"].append(first)
        out["n_changes"].append(changes)
    tgt = target_split(rates) if rates.sum() > 0 else PRIOR
    fin = np.array(out["final"])
    near = float((np.abs(fin - tgt).max(axis=1) <= 0.05).mean())
    fm = [f for f in out["first_move"] if f is not None]
    return {
        "p_moved": out["moved"] / reps,
        "p_moved_by4": out["moved_by4"] / reps,
        "p_near_target_ph8": near,
        "target_split": [round(float(x), 4) for x in tgt],
        "mean_final_split": [round(float(x), 4) for x in fin.mean(axis=0)],
        "mean_survivors": float(np.mean(out["survivors"])),
        "floor_breaches": out["floor_breach"],
        "reps_with_consecutive_changes": out["consecutive"],
        "median_first_move_phase": (float(np.median(fm)) if fm else None),
        "mean_changes": float(np.mean(out["n_changes"])),
        "sd_final_split": [round(float(x), 4) for x in fin.std(axis=0)],
    }


def key_rng(seed, *parts):
    h = hashlib.sha256(repr((seed,) + parts).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


# ------------------------------------------------------------- invariants

def grade(res, reps):
    se = math.sqrt(ALPHA * (1 - ALPHA) / reps)
    inv = {}
    breaches = sum(res["floor"][o]["floor_breaches"] for o in res["floor"])
    inv["I0_floor_held"] = {"green": breaches == 0,
                            "floor_breaches_all_options": breaches}
    c = res["grid"]["C"]
    worst = max(c[w][str(p)]["p_moved"] for w in NULLS for p in PACES)
    inv["I1_null_no_false_rerule"] = {"green": worst <= ALPHA + 2 * se,
                                      "worst_false_move_rate": worst,
                                      "bound": round(ALPHA + 2 * se, 5)}
    pw = {f"{w}@{p}": (c[w][str(p)]["p_moved_by4"], c[w][str(p)]["p_near_target_ph8"])
          for w in POWER_WORLDS for p in POWER_PACES}
    inv["I2_power"] = {"green": all(a >= 0.80 and b >= 0.80 for a, b in pw.values()),
                       "by_cell (moved_by4, near_target_ph8)": pw}
    cons = sum(c[w][str(p)]["reps_with_consecutive_changes"]
               for w in WORLDS for p in PACES)
    inv["I3_cooldown"] = {"green": cons == 0, "reps_with_consecutive_changes": cons}
    return inv


def run(seed, reps, plant=None):
    cfg = PLANTS[plant] if plant else None
    options = ("C",) if plant else ("A_hold", "A_lag", "B", "C")
    grid = {}
    for o in options:
        grid[o] = {}
        for w, spec in WORLDS.items():
            grid[o][w] = {}
            for p in PACES:
                if o == "A_hold":
                    opt = "hold"
                else:
                    opt = o
                rng = key_rng(seed, w, p, o)
                grid[o][w][str(p)] = run_world(
                    opt, spec["mult"], spec.get("base", BASE), p, reps, rng,
                    cfg=cfg if o == "C" else None)
    floor = {}
    for o in options:
        rng = key_rng(seed, "floor_world", o)
        floor[o] = run_world("hold" if o == "A_hold" else o, FLOOR_WORLD["mult"],
                             BASE, FLOOR_WORLD["pace"], reps, rng,
                             uu_fixed=FLOOR_WORLD["uu_fixed"],
                             cfg=cfg if o == "C" else None)
    res = {"grid": grid, "floor": floor}
    reported = {}
    if not plant:
        for m in (1.25, 2.0):
            reported[f"C_materiality_{m}"] = {
                w: {str(p): run_world("C", WORLDS[w]["mult"],
                                      WORLDS[w].get("base", BASE), p, reps,
                                      key_rng(seed, w, p, "C", m),
                                      cfg={"materiality": m})
                    for p in PACES}
                for w in ("null", "uu_0x", "uu_4x", "kk_1.5x", "kk_2x")}
        # B's deterministic pull: B at the noiseless equal-rate target.
        reported["B_noiseless_equal_rate_target"] = [
            round(float(x), 4) for x in target_split(np.ones(3) * BASE)]
    return res, grade(res, reps), reported


# ------------------------------------------------------------- the assessment
# preregistration_addendum1.md governs this leg: E1 (computed counterfactual)
# and E2 (switchback) on a fixed applied split, over a W-phase window.

PREREG_A = OUT / "preregistration_addendum1.md"
WINDOW = 2
BLOCKS = 10
Z = 1.645
A_WORLDS = {
    "null":        dict(mult=(1, 1, 1), gamma=0.0),
    "uu_4x":       dict(mult=(1, 1, 4), gamma=0.0),
    "uu_0x":       dict(mult=(1, 1, 0), gamma=0.0),
    "kk_2x":       dict(mult=(2, 1, 1), gamma=0.0),
    "uu_2x_g0.25": dict(mult=(1, 1, 2), gamma=0.25),
    "uu_2x_g0.5":  dict(mult=(1, 1, 2), gamma=0.5),
    "uu_2x_g1.0":  dict(mult=(1, 1, 2), gamma=1.0),
}
A_PLANTS = {"no_bound": dict(z=0.0), "e2_is_e1": dict(e2_is_e1=True),
            "never_works": dict(never=True)}


def block_rates(split, r0, gamma, xref):
    x = np.maximum(split * 1.0, 1e-12)
    g = np.array([0.0, 0.0, gamma])
    return np.minimum(1.0, r0 * (xref / x) ** g)


def assess_world(spec, pace, reps, rng, cfg):
    r0 = np.array(spec["mult"], float) * BASE
    a = target_split(r0)                         # what B/C converge to
    b = PRIOR
    per_block = pace / BLOCKS
    xref = b * per_block
    ra = block_rates(a * per_block, r0, spec["gamma"], xref)
    rb = block_rates(b * per_block, r0, spec["gamma"], xref)
    true_gain = float(a @ ra - b @ rb)            # survivors per try
    na = np.rint(a * per_block).astype(int)
    nb = np.rint(b * per_block).astype(int)
    z = cfg.get("z", Z)
    w1 = w2 = 0
    est1 = []
    nblk = WINDOW * BLOCKS
    for _ in range(reps):
        # E1: every block at the applied split
        k = rng.binomial(np.tile(na, (nblk, 1)), ra).sum(axis=0)
        n = na * nblk
        rj = (k + 0.5) / (n + 1.0)
        d = a - b
        g1 = float((d * k / n).sum())
        s1 = math.sqrt(float((d**2 * rj * (1 - rj) / n).sum()))
        est1.append(g1)
        v1 = g1 - z * s1 > 0
        # E2: half the blocks applied, half baseline, seeded permutation
        assign = rng.permutation(np.r_[np.ones(nblk // 2, bool),
                                       np.zeros(nblk - nblk // 2, bool)])
        ka = rng.binomial(np.tile(na, (int(assign.sum()), 1)), ra).sum()
        kb = rng.binomial(np.tile(nb, (int((~assign).sum()), 1)), rb).sum()
        Na = na.sum() * int(assign.sum())
        Nb = nb.sum() * int((~assign).sum())
        pa, pb = (ka + 0.5) / (Na + 1), (kb + 0.5) / (Nb + 1)
        g2 = ka / Na - kb / Nb
        s2 = math.sqrt(pa * (1 - pa) / Na + pb * (1 - pb) / Nb)
        v2 = g2 - z * s2 > 0
        if cfg.get("e2_is_e1"):
            v2 = v1
        if cfg.get("never"):
            v1 = v2 = False
        w1 += v1
        w2 += v2
    return {"applied_split": [round(float(x), 4) for x in a],
            "true_gain_per_try": true_gain,
            "true_gain_per_1000_tries": round(true_gain * 1000, 4),
            "p_works_E1": w1 / reps, "p_works_E2": w2 / reps,
            "E1_mean_estimate_per_1000": round(float(np.mean(est1)) * 1000, 4),
            "E1_bias_per_1000": round((float(np.mean(est1)) - true_gain) * 1000, 4),
            "switchback_survivors_forgone": round(true_gain * WINDOW * pace / 2, 3)}


def run_assess(seed, reps, plant=None):
    cfg = A_PLANTS[plant] if plant else {}
    grid = {w: {str(p): assess_world(s, p, reps, key_rng(seed, "assess", w, p), cfg)
                for p in PACES} for w, s in A_WORLDS.items()}
    se = math.sqrt(ALPHA * (1 - ALPHA) / reps)
    bound = ALPHA + 2 * se
    inv = {}
    j1 = {f"{e}@{p}": grid["null"][str(p)][f"p_works_{e}"]
          for e in ("E1", "E2") for p in PACES}
    inv["J1_null_no_false_works"] = {"green": max(j1.values()) <= bound,
                                     "rates": j1, "bound": round(bound, 5)}
    j2 = {f"{w}@{p}": grid[w][str(p)]["p_works_E2"]
          for w in A_WORLDS if A_WORLDS[w]["gamma"] > 0 for p in PACES
          if grid[w][str(p)]["true_gain_per_try"] <= 0}
    inv["J2_interference_does_not_fool_E2"] = {
        "green": (max(j2.values()) <= bound) if j2 else True,
        "rates_where_true_gain_le_0": j2,
        "E1_rates_same_cells (reported)": {
            k_: grid[k_.split("@")[0]][k_.split("@")[1]]["p_works_E1"] for k_ in j2},
        "bound": round(bound, 5)}
    j3 = {e: grid["uu_4x"]["20000"][f"p_works_{e}"] for e in ("E1", "E2")}
    inv["J3_power"] = {"green": min(j3.values()) >= 0.80, "uu_4x@20000": j3}
    reported = {}
    if not plant:
        reported["null_split_dispersion"] = {
            o: {str(p): run_world(o, (1, 1, 1), BASE, p, reps,
                                  key_rng(seed, "disp", o, p))["sd_final_split"]
                for p in PACES} for o in ("B", "C")}
    return grid, inv, reported


# ------------------------------------------------------------- the real record

def real_record():
    rows = cf._jsonl(REPO / "data" / "loop_state" / "bg_progress.jsonl")
    spawned, survived, untiered = cf.tier_counts(rows)
    pooled = (survived["known_known"] + survived["known_unknown"]) / max(
        1, spawned["known_known"] + spawned["known_unknown"])
    cases = {}
    for uu_n, uu_k in ((30, 0), (30, 1), (300, 0), (300, 1), (1000, 2)):
        n = [spawned["known_known"], spawned["known_unknown"], uu_n]
        k = [survived["known_known"], survived["known_unknown"], uu_k]
        b = proposal(n, k, FLOOR)
        p = homogeneity_p(tuple(k), tuple(n))
        c_fires = material(k, n, MATERIALITY) and p < LOOK_ALPHA
        cases[f"UU {uu_k}/{uu_n}"] = {
            "B_applies": [round(float(x), 4) for x in b],
            "C": ("applies " + str([round(float(x), 4) for x in b])) if c_fires
                 else "holds 50/35/15",
            "A": "presents B's split; applies on his word",
            "homogeneity_p": round(p, 4),
            "P(UU at most this many survivors | UU as good as pooled KK+KU)":
                round(float(sum(math.comb(uu_n, j) * pooled**j * (1 - pooled)**(uu_n - j)
                                for j in range(uu_k + 1))), 4),
        }
    return {"spawned": spawned, "survived": survived,
            "rows_without_tier": untiered,
            "pooled_kk_ku_rate": pooled,
            "today": "re-rule REFUSES whole: unknown_unknown has 0 tries; "
                     "every option leaves spawn counts unchanged",
            "hypothetical_first_uu_tries": cases}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261016)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--plant", choices=sorted(PLANTS) + sorted(A_PLANTS))
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--assess", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    prereg_sha = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    if a.assess:
        grid, inv, reported = run_assess(a.seed, a.reps, a.plant)
        name = (f"assess_{'plant_' + a.plant if a.plant else 'gate'}"
                f"_seed{a.seed}_reps{a.reps}.json")
        path = OUT / name
        verdict = "GREEN" if all(v["green"] for v in inv.values()) else "RED"
        body = {"prereg_sha1": prereg_sha,
                "prereg_addendum1_sha1": hashlib.sha1(PREREG_A.read_bytes()).hexdigest(),
                "seed": a.seed, "reps": a.reps, "plant": a.plant,
                "verdict": verdict, "invariants": inv, "reported": reported,
                "results": grid}
        print(verdict)
        for k_, v in inv.items():
            print(f"  {k_}: {'GREEN' if v['green'] else 'RED'}  "
                  + json.dumps({x: y for x, y in v.items() if x != 'green'}))
    elif a.real:
        path = OUT / "real_record.json"
        body = {"prereg_sha1": prereg_sha, **real_record()}
    else:
        res, inv, reported = run(a.seed, a.reps, a.plant)
        name = f"{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}_reps{a.reps}.json"
        path = OUT / name
        verdict = "GREEN" if all(v["green"] for v in inv.values()) else "RED"
        body = {"prereg_sha1": prereg_sha, "seed": a.seed, "reps": a.reps,
                "plant": a.plant, "floor": FLOOR, "shrinkage": SHRINK,
                "verdict": verdict, "invariants": inv, "reported": reported,
                "results": res}
        print(verdict)
        for k_, v in inv.items():
            print(f"  {k_}: {'GREEN' if v['green'] else 'RED'}  "
                  + json.dumps({x: y for x, y in v.items() if x != 'green'}))
    # A record is never overwritten: a differing rerun goes to scratch (CL-205).
    held = gate_report.write_record(json.dumps(body, indent=1, default=float), path)
    print(f"written: {held}")


if __name__ == "__main__":
    main()
