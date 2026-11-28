"""CL-246 (F76): ONE admission setting, chosen by an expected loss that counts what the later stages catch.

    py -3.14 scripts/mc_cl246_loss.py                    # fixed seeds, writes the record
    py -3.14 scripts/mc_cl246_loss.py --seed 7           # a fresh seed
    py -3.14 scripts/mc_cl246_loss.py --plant-no-downstream   # see R24

**WHAT IT IS FOR.** Hussain's direction (relayed by amos-assistant, 2026-11-13): he will not choose between
two figures; derive ONE balanced setting where admission takes a known, calculated risk that the later stages
are measured to mitigate. This is that calculation. It extends `scripts/mc_cl246_screen_leg.py` (addendum
1205), whose worlds, readings and SPA power curves it reuses unchanged, by the stages after admission and a
loss. It ADOPTS NOTHING: the setting it names is a recommendation carried to him.

**THE UNIT IS A CONFIRMATION THAT REACHES MONEY**, per family arriving, over the 13-week horizon:
  F(s)  fake confirmations reaching money per NULL arrival
        = looks after its admission week x P0 (a null look's final-pass rate) x D0 (the downstream pass)
  R(s)  real confirmations LOST per REAL arrival, against an ideal admission (week 0, no fakes in any pool)
        = C_ideal - C(s),  C = f x looks after admission x Q (reach the judge) x SPA power(s) x D1
  L(s)  = pi0 x w x F(s) + (1 - pi0) x R(s)

**THE STAGES, AS BUILT (each read in code or measured by its own gate; R4-routed 2026-11-13):**
  P0 0.000183  a look's final-pass rate in the live hunt, every family together (`bg_hunt_allocation.jsonl`'s
               `pool_yield_per_cell`: 23 FINAL PASS rows over 125,693 charged rows). An UPPER BOUND for a null
               look: it counts every pass as a fake. Half of it is the sensitivity arm.
  Q  0.052     the share of looks that reach the judge (6,575 judged of 125,693 charged, the progress store)
  D0 arm A     0.602  T1's forward stop-out catches 0.398 of losing dead edges within five years
                      (research/R-CL199-forward-stopout.md:87), and the T2 gate tests no returns
                      (`promotion_judge`: "No returns anywhere (T-R11)"), so the rest reach money
     arm B     0.602 x 0.0245 = 0.0147  as A, then G6-2's single look at 1,260 bars, false confirm 1.90-2.45%
                      (research/R-CL666-reentrant-time-limit.md:406-408), the upper end taken. G6-2 is NOT on the
                      money path today (`testing/scheduler.allocate` has no production caller): arm B is the
                      pipeline once it is wired, and says so
  D1 arm A     0.961  T1 falsely retires 3.4-4.4% of real edges (R-CL199:87), the middle taken
     arm B     0.961 x 0.40 = 0.384  G6-2's power at annual Sharpe 0.56-0.90 is 36-45% (R-CL666 §6), middle
  SPA power    the shipped KC4 curve from `mc_cl246_screen_leg` at the fakes one pool is expected to carry

**WEIGHTS (R1), each with its basis, each varied:**
  w   1 central: a fake slot's loss and a real slot's gain are of one size in annual Sharpe. The judge's cost
      ceiling runs to about 0.33 SR/yr (the cost_speed_limit door's ceiling on judged rows), and a half-edge
      real slot carries about 0.28-0.45 (half of R-CL666's 0.56-0.90). Chosen a priori from those two
      measured magnitudes. Varied over 0.5, 1, 2 and 4: 4 prices a drawdown aversion the estate has not ruled.
  pi0 0.75 central: the share of arriving families with no edge. A priori: 0 confirmations among 14 timing
      strategies at T1, and 23 passes in about 125,700 looks. Varied over 0.5, 0.75 and 0.9.

**THE SELECTION RULE, fixed before any loss was computed:** for each arm, the setting with the least L at the
central weights, at the HALF edge (Andrews-Kitagawa-McCloskey 2024: the passes the edge is sized from are
winners), averaged over the edge shares 0.05, 0.10 and 0.25 and over both fixed seeds. FLATNESS: every
setting within 10% of that least L is named. ROBUSTNESS: the argmin at each of the 12 (w, pi0) pairs.

INVARIANTS:
  I1  MONOTONE IN STRICTNESS: along each family of readings (literal, BHY, BH) and each marking scheme, F does
      not rise as the reading tightens.
  I2  DOWNSTREAM IS COUNTED: in arm B, F at the ruled literal@0.05 is under 1/20 of arm A's.
  I3  THE IDEAL IS A BOUND: R >= 0 for every setting.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from scripts import mc_cl246_screen_leg as G  # noqa: E402

R24 = {
    "red": [
        "--plant-no-downstream: D0 = D1 = 1 in both arms (the stages after admission ignored). I2 RED - "
        "arm B's fake count stops being smaller than arm A's, which proves the downstream terms are live.",
        "--plant-loose-first: the readings' order reversed inside each family before F is read. I1 RED.",
    ],
    "green": ["the base point: I1-I3 on the fixed seeds, the record written"],
    "same_path": "the worlds, readings and SPA curves are mc_cl246_screen_leg's, unchanged",
    "seeds": {"fixed": [20261113, 20261114], "fresh": "--seed, any value; a repeat reproduces exactly"},
}

P0 = 0.000183
Q = 6575 / 125693
STAGES = {"A_as_built": {"D0": 1 - 0.398, "D1": 1 - 0.039},
          "B_g62_wired": {"D0": (1 - 0.398) * 0.0245, "D1": (1 - 0.039) * 0.40}}
W_GRID = (0.5, 1.0, 2.0, 4.0)
PI_GRID = (0.5, 0.75, 0.9)
W0, PI0 = 1.0, 0.75
FLAT = 0.10
LITERAL = (0.00001, 0.00003, 0.0001, 0.0003, 0.001, 0.005, 0.05)
FDR_Q = (0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.30)
OUT = os.path.join(REPO, "artifacts", "cl246_screen_leg_2026-11-13")
PLANT = None


def readings():
    return ([(f"literal@{a}", "literal", a) for a in LITERAL]
            + [(f"bhy@{q}", "bhy", q) for q in FDR_Q] + [(f"bh@{q}", "bh", q) for q in FDR_Q])


def _after(weeks):
    """Looks-weeks left after admission at 0-based week `weeks` (-1 = never admitted)."""
    return np.where(weeks >= 0, G.HORIZON_WEEKS - 1 - weeks, 0)


def _power(curve, k):
    ks = sorted(int(x) for x in curve)
    return float(np.interp(k, ks, [curve[str(x)] if str(x) in curve else curve[x] for x in ks]))


def losses(seed, inp, spa_curves, n_fam=600):
    """{arm: {setting: {"F":..,"R": {f_label: ..}}}} on one seed."""
    rng = np.random.default_rng(seed)
    rho, rd, L = inp["cell_rho"], readings(), inp["looks_per_week"]
    null = G.admitted_week(G.p_of(G.family_z(rng, n_fam, inp, rho, 0.0, 1.0)), rd)
    real = {}
    for f in G.EDGE_SHARES:
        for label, scale in G.EDGE_SCALES:
            real[(f, label)] = G.admitted_week(G.p_of(G.family_z(rng, n_fam, inp, rho, f, scale)), rd)
    out = {}
    for arm, st in STAGES.items():
        d0, d1 = (1.0, 1.0) if PLANT == "no-downstream" else (st["D0"], st["D1"])
        rows = {}
        for name, _k, _l in rd:
            for s in G.SCHEMES:
                wk0 = null[name][s]
                fake_rate = float(np.mean(wk0 >= 0))
                F = float(np.mean(_after(wk0))) * L * P0 * d0
                k_pool = inp["arrival_per_week"] * G.HORIZON_WEEKS * PI0 * fake_rate * inp["instrument_share"]
                R = {}
                for (f, label), d in real.items():
                    curve = spa_curves[f"rho0.0_{label}"]
                    p_now, p_ideal = _power(curve, k_pool), _power(curve, 0)
                    c = float(np.mean(_after(d[name][s]))) * L * f * Q * p_now * d1
                    c_ideal = (G.HORIZON_WEEKS - 1) * L * f * Q * p_ideal * d1
                    R[f"f{f}_{label}"] = c_ideal - c
                rows[f"{name}|{s}"] = {"F": F, "R": R, "fake_rate": fake_rate}
        out[arm] = rows
    return out


def score(rows, w, pi0, edge="half"):
    out = {}
    for k, v in rows.items():
        r = np.mean([v["R"][f"f{f}_{edge}"] for f in G.EDGE_SHARES])
        out[k] = pi0 * w * v["F"] + (1 - pi0) * r
    return out


def choose(per_seed, arm):
    """The pre-registered rule over the seeds given."""
    keys = list(per_seed[0][arm])
    mean = {k: float(np.mean([score(s[arm], W0, PI0)[k] for s in per_seed])) for k in keys}
    best = min(mean, key=mean.get)
    flat = sorted((k for k in keys if mean[k] <= mean[best] * (1 + FLAT)), key=mean.get)
    robust = {}
    for w in W_GRID:
        for pi in PI_GRID:
            m = {k: float(np.mean([score(s[arm], w, pi)[k] for s in per_seed])) for k in keys}
            robust[f"w{w}_pi{pi}"] = min(m, key=m.get)
    return best, mean, flat, robust


def invariants(per_seed):
    res = {}
    ok = True
    for s in per_seed:
        for arm, rows in s.items():
            for fam in ("literal", "bhy", "bh"):
                levels = [n for n, k, _l in readings() if k == fam]
                if PLANT == "loose-first":
                    levels = levels[::-1]
                for sch in G.SCHEMES:
                    Fs = [rows[f"{n}|{sch}"]["F"] for n in levels]
                    ok &= all(b >= a - 1e-12 for a, b in zip(Fs, Fs[1:]))
    res["I1"] = {"green": ok}
    a = np.mean([s["A_as_built"]["literal@0.05|weekly"]["F"] for s in per_seed])
    b = np.mean([s["B_g62_wired"]["literal@0.05|weekly"]["F"] for s in per_seed])
    res["I2"] = {"green": b < a / 20, "A": a, "B": b}
    res["I3"] = {"green": all(min(v["R"].values()) >= -1e-9 for s in per_seed for rows in s.values()
                              for v in rows.values())}
    return res


PREREG = """# CL-246 — the admission setting by expected loss (pre-registration)

Written by scripts/mc_cl246_loss.py BEFORE any loss was computed. Read before it: the admission table of
addendum 1205 (fake rates, misses, SPA curves, on seeds 20261113 and 20261114) and the downstream rates
named in the module docstring. Not read before it: any value of F, R or L.

Loss L = pi0 * w * F + (1 - pi0) * R, in confirmations reaching money per arrival; F and R as the module
states. Central weights w = 1, pi0 = 0.75; varied w in {0.5, 1, 2, 4}, pi0 in {0.5, 0.75, 0.9}.
Two arms: A (the pipeline as built: judge, T1 stop-out, a T2 gate with no returns test) and B (A, then
G6-2's single look, false confirm 0.0245 and power 0.40 — not on the money path today).

Selection rule, per arm: least L at the central weights, at the HALF edge, averaged over edge shares
0.05/0.10/0.25 and seeds 20261113 and 20261114, over 7 literal levels, 11 BHY and 11 BH levels and three
marking schemes (99 settings). Flatness: every setting within 10% of the least L. Robustness: the argmin
at each of the 12 weight pairs. A fresh seed (7) is reported, not used to choose.

ONE recommendation is carried: the arm-A choice if it is also within 10% of the least L in arm B, else both
are carried with the precondition (G6-2 wired) named. No setting is adopted by this measurement.
"""


def main() -> int:
    global PLANT
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-no-downstream", action="store_true")
    ap.add_argument("--plant-loose-first", action="store_true")
    a = ap.parse_args()
    PLANT = "no-downstream" if a.plant_no_downstream else "loose-first" if a.plant_loose_first else None
    from adaptive_apex.governance import gate_report as GR
    pre = os.path.join(OUT, "loss_preregistration.md")
    GR.write_record(PREREG, pre)
    if open(pre, "rb").read().replace(b"\r\n", b"\n") != PREREG.encode("utf-8"):
        print("REFUSED: the loss pre-registration on disk differs from the one this script carries")
        return 2
    seeds = a.seed or R24["seeds"]["fixed"]
    per_seed = []
    for s in seeds:
        rec = json.load(open(os.path.join(OUT, f"result_seed{s}.json"), encoding="utf-8")) \
            if os.path.exists(os.path.join(OUT, f"result_seed{s}.json")) else None
        if rec is None:
            inp = G.estate_inputs(G._live_root(), G.AS_OF)
            spa = G.spa_power(s, inp)
            spa = json.loads(json.dumps(spa, default=str))
        else:
            inp, spa = rec["inputs"], rec["spa"]
        per_seed.append(losses(s, inp, spa["curves"]))
    inv = invariants(per_seed)
    inv = json.loads(json.dumps(inv, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    green = all(v["green"] for v in inv.values())
    for k, v in inv.items():
        print(f"  {k}: {'GREEN' if v['green'] else 'RED'} { {x: y for x, y in v.items() if x != 'green'} }")
    out = {"seeds": seeds, "plant": PLANT, "invariants": inv, "arms": {}}
    for arm in STAGES:
        best, mean, flat, robust = choose(per_seed, arm)
        v = [s[arm][best] for s in per_seed]
        out["arms"][arm] = {
            "best": best, "loss": mean[best], "flat_within_10pct": flat,
            "robust_argmin": robust,
            "best_fake_rate": float(np.mean([x["fake_rate"] for x in v])),
            "best_F_fake_to_money_per_null_arrival": float(np.mean([x["F"] for x in v])),
            "best_R_lost_per_real_arrival": {k: float(np.mean([x["R"][k] for x in v])) for k in v[0]["R"]},
            "loss_by_setting": dict(sorted(mean.items(), key=lambda kv: kv[1])),
            "F_by_setting": {k: float(np.mean([s[arm][k]["F"] for s in per_seed])) for k in mean}}
        print(f"  {arm}: best {best} loss {mean[best]:.4g}; flat (10%) {flat[:8]}{' ...' if len(flat) > 8 else ''}")
        print(f"     robust argmins: {sorted(set(robust.values()))}")
    if PLANT is None and seeds == R24["seeds"]["fixed"]:
        GR.write_record(json.dumps(out, indent=1, sort_keys=True), os.path.join(OUT, "loss_result.json"))
    elif PLANT is None:
        GR.write_record(json.dumps(out, indent=1, sort_keys=True),
                        os.path.join(OUT, f"loss_result_seed{'_'.join(map(str, seeds))}.json"))
    print(("GREEN" if green else "RED") + (f" (plant {PLANT})" if PLANT else ""))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
