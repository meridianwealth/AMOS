"""MC gate for R-VERIFY-DESIGN-2026-12-10 (step 4): which post-build verification design lets the fewest faults
escape, at what verifier cost, and does the recommendation H4 beat every single option and Hussain's pipeline H1?

Pre-registered in `research/R-VERIFY-DESIGN-2026-12-10.md` section 4, committed at 70bbe8bf BEFORE this file was
written. Every constant below is that section's deciding input, copied with its basis; nothing here is tuned after a
run. Read-only: it writes no store and no file; it prints one JSON object (the record) and a verdict line.

    py -3.14 scripts/mc_verify_design.py --run-on 2026-12-10
    py -3.14 scripts/mc_verify_design.py --run-on 2026-12-10 --builds 200   # a quick smoke, not a scored run

DETERMINISM (S8): no wall clock; the fresh seed is the run day's ordinal, passed in. Randomness is numpy's PCG64 from
`SeedSequence((seed, world_index, design_index))`, never Python's salted hash.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import itertools
import json
import sys
from typing import Dict, List, Tuple

import numpy as np

R24 = {
    "red": [
        "placebo: a layer with detection 0 added to H1 must NOT reduce H1's escapes by the material margin "
        "(10% relative AND 0.5 per 100 builds) in any world; a reduction reads RED (the simulation credits a layer "
        "that does nothing)",
        "shared blindness: a same-model reading with RHO = 1 must catch NO SPEC fault in any world; a catch reads "
        "RED (the blindness parameter is not applied)",
    ],
    "green": [
        "H1 itself, the placebo's twin, through the same path",
        "a same-model reading with RHO = 0, the blindness plant's twin: it catches SPEC faults at its P_READ rate",
    ],
    "same_path": "every design, plant and twin runs through `simulate(design, world, builds, rng)`: one Poisson "
                 "draw of faults per build, one kind per fault, the design's layers applied in order with the same "
                 "skim, calibration, shared-blindness and wave rules",
    "seeds": {"fixed": [7, 20261210], "fresh": "the run day's ordinal (--run-on)"},
}

# ---------------------------------------------------------------- deciding inputs (section 4, verbatim bases)
LAMBDAS = (1.0, 2.0, 4.0)            # chosen a priori; only relative results are read
SHARE_WIRING = 0.06                  # derived from data: 11 of 177 audit rows are K03
SHARE_SPECS = (0.15, 0.30, 0.45)     # chosen a priori
RHOS = (0.5, 0.8)                    # chosen a priori around Kim et al.'s 60% shared-error agreement
P_READ = 0.22                        # derived from data: capture-recapture detection 0.17 and 0.27
P_DEPTH = 0.35                       # derived from data: depth found new faults in 12 of 21 breadth-clear contracts, discounted
P_O2 = P_DEPTH                       # chosen a priori: no measured yield for line-by-line reading
TRACES = (1.0, 1.3)                  # chosen a priori (Inozemtseva: coverage a weak predictor)
P_A1S = (0.4, 0.6)                   # chosen a priori below AgentCoder's 0.9 test accuracy
P_MUT_INFO = 0.73 * 0.3              # Just et al. 73% coupling x a priori 0.3 action rate
P_REACH = 0.95                       # chosen a priori
SKIMS = (0.0, 0.2)                   # chosen a priori around Cemri et al.'s 8.2% + 9.1%
WAVE_EVERY = 20                      # chosen a priori
P_WAVE = 1.0 - (1.0 - P_READ) ** 3   # three reading roles
COST = {"breadth": 25.0, "depth": 29.0, "read": 23.5, "line": 58.0, "spec_tests": 25.0, "plants": 10.0,
        "mutation": 0.0, "reach": 0.0, "wave": 5400.0 / WAVE_EVERY}
BUILDS = 2000
MEDIAN_BUILD_MIN = 70.0              # derived from data: median build active minutes (D1 section F)
MATERIAL_REL, MATERIAL_ABS = 0.10, 0.5   # chosen a priori (per 100 builds)
SHARE_OF = 0.90                      # the rule's "at least 90% of worlds"

WIRING, SPEC, SLIP = 0, 1, 2

# A layer: (name, kind of check, {kind: p}, cost key, same_model, reading)
def read_layer(name, p, cost, trace=False):
    return {"name": name, "p": {WIRING: p, SPEC: p, SLIP: p}, "cost": cost, "same_model": True, "reading": True,
            "trace": trace}

def exec_layer(name, p_by_kind, cost, same_model=True):
    return {"name": name, "p": p_by_kind, "cost": cost, "same_model": same_model, "reading": False, "trace": False}

def designs(p_a1: float) -> Dict[str, dict]:
    A1 = exec_layer("spec_tests", {WIRING: p_a1, SPEC: 0.0, SLIP: p_a1}, "spec_tests")
    A2 = exec_layer("mutation_info", {WIRING: 0.0, SPEC: 0.0, SLIP: P_MUT_INFO}, "mutation")
    A3 = exec_layer("reach", {WIRING: P_REACH, SPEC: 0.0, SLIP: 0.0}, "reach")
    breadth = read_layer("breadth", P_READ, "breadth")
    h1_depth = read_layer("depth_line", P_O2, "line")
    h2_depth = read_layer("depth_line_trace", P_O2, "line", trace=True)
    d = {
        "O1": {"layers": [breadth, read_layer("depth", P_DEPTH, "depth")], "calib": False, "wave": False},
        "O2": {"layers": [read_layer("line", P_O2, "line")], "calib": False, "wave": False},
        "O3": {"layers": [read_layer("peer", P_READ, "read")], "calib": False, "wave": False},
        "O4": {"layers": [], "calib": False, "wave": True},
        "A1": {"layers": [A1], "calib": False, "wave": False},
        "A2": {"layers": [A2], "calib": False, "wave": False},
        "A3": {"layers": [A3], "calib": False, "wave": False},
        "H1": {"layers": [breadth, h1_depth], "calib": False, "wave": False},
        "H2": {"layers": [breadth, h2_depth], "calib": True, "wave": False},
        "H3": {"layers": [A1, A3, A2], "calib": False, "wave": False},
        "H4": {"layers": [A1, A3, A2, breadth, h2_depth], "calib": True, "wave": True},
    }
    d["H5"] = {"layers": [A1, A3, A2, dict(breadth, diverse=True), dict(h2_depth, diverse=True)],
               "calib": True, "wave": True}
    return d


def simulate(design: dict, w: dict, builds: int, rng: np.random.Generator) -> dict:
    """One design in one world. Returns escapes per 100 builds, mean builds a caught fault lived, minutes/build."""
    n = rng.poisson(w["lam"], size=builds)
    total = int(n.sum())
    build_of = np.repeat(np.arange(builds), n)
    u = rng.random(total)
    sw = w.get("wiring", SHARE_WIRING)
    kind = np.where(u < sw, WIRING, np.where(u < sw + w["spec"], SPEC, SLIP))
    alive = np.ones(total, dtype=bool)
    minutes = np.zeros(builds)
    for L in design["layers"]:
        rho = w["rho"] / 3.0 if L.get("diverse") else w["rho"]
        p = np.array([L["p"][WIRING], L["p"][SPEC], L["p"][SLIP]])[kind]
        if L.get("trace"):
            p = np.where(kind == SLIP, np.minimum(1.0, p * w["trace"]), p)
        blind = np.zeros(total, dtype=bool)
        if L["same_model"] and L.get("rho_override") is None:
            blind = (kind == SPEC) & (rng.random(total) < rho)
        if L.get("rho_override") is not None:
            blind = (kind == SPEC) & (rng.random(total) < L["rho_override"])
        minutes += COST[L["cost"]]
        if L["reading"]:
            skim_b = rng.random(builds) < w["skim"]
            if design["calib"]:
                minutes += COST["plants"]
                rerun = skim_b.copy()
                minutes[rerun] += COST[L["cost"]]           # a caught skim is re-run once
                skim_b = rerun & (rng.random(builds) < w["skim"])
            skimmed = skim_b[build_of]
        else:
            skimmed = np.zeros(total, dtype=bool)
        caught = alive & ~blind & ~skimmed & (rng.random(total) < p)
        alive &= ~caught
    lived = np.zeros(total)
    caught_by_wave = np.zeros(total, dtype=bool)
    if design["wave"]:
        minutes += COST["wave"]
        blind = (kind == SPEC) & (rng.random(total) < w["rho"])
        caught_by_wave = alive & ~blind & (rng.random(total) < P_WAVE)
        lived[caught_by_wave] = (WAVE_EVERY - 1 - (build_of[caught_by_wave] % WAVE_EVERY)) + 1
        alive &= ~caught_by_wave
    escapes = int(alive.sum()) + int(caught_by_wave.sum())
    caught_any = ~alive
    return {"faults_per_100": 100.0 * total / builds,
            "escapes_per_100": 100.0 * escapes / builds,
            "never_caught_per_100": 100.0 * int(alive.sum()) / builds,
            "mean_lived_caught": float(lived[caught_any].mean()) if caught_any.any() else 0.0,
            "minutes_per_build": float(minutes.mean())}


def worlds() -> List[dict]:
    return [dict(lam=l, spec=s, rho=r, trace=t, p_a1=a, skim=k)
            for l, s, r, t, a, k in itertools.product(LAMBDAS, SHARE_SPECS, RHOS, TRACES, P_A1S, SKIMS)]


def material(better: float, worse: float) -> bool:
    return (worse - better) >= MATERIAL_ABS and worse > 0 and (worse - better) / worse >= MATERIAL_REL


def run(seed: int, builds: int) -> dict:
    W = worlds()
    names = list(designs(0.4).keys())
    res = {n: [] for n in names}
    plants = {"placebo_red": 0, "blind_red": 0, "blind_twin_catches": 0}
    for wi, w in enumerate(W):
        D = designs(w["p_a1"])
        for di, nm in enumerate(names):
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence((seed, wi, di))))
            res[nm].append(simulate(D[nm], w, builds, rng))
        # plants, same path
        h1 = res["H1"][-1]["escapes_per_100"]
        placebo = dict(D["H1"]); placebo["layers"] = D["H1"]["layers"] + [exec_layer("placebo", {0: 0.0, 1: 0.0, 2: 0.0}, "reach")]
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence((seed, wi, names.index("H1")))))  # H1's own stream
        pe = simulate(placebo, w, builds, rng)["escapes_per_100"]
        if material(pe, h1):
            plants["placebo_red"] += 1
        for rho_o, key in ((1.0, "blind_red"), (0.0, "blind_twin_catches")):
            L = read_layer("plant_read", P_READ, "read"); L["rho_override"] = rho_o
            ww = dict(w, spec=1.0, wiring=0.0, skim=0.0)
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence((seed, wi, 901 if rho_o else 902))))
            r = simulate({"layers": [L], "calib": False, "wave": False}, ww, builds, rng)
            if r["escapes_per_100"] < r["faults_per_100"]:   # caught at least one SPEC fault (actual count, no slack)
                plants[key] += 1
    # decision rule
    nW = len(W)
    singles = ["O1", "O2", "O3", "O4", "A1", "A2", "A3", "H1"]
    beat_all = sum(all(material(res["H4"][i]["escapes_per_100"], res[s][i]["escapes_per_100"]) for s in singles)
                   for i in range(nW))
    cost_ok = sum(res["H4"][i]["minutes_per_build"] <= MEDIAN_BUILD_MIN for i in range(nW))
    skim_idx = [i for i, w in enumerate(W) if w["skim"] == 0.2]
    calib_ok = sum(material(res["H2"][i]["escapes_per_100"], res["H1"][i]["escapes_per_100"]) for i in skim_idx)
    per_single = {s: sum(material(res["H4"][i]["escapes_per_100"], res[s][i]["escapes_per_100"]) for i in range(nW))
                  for s in singles}
    summary = {nm: {k: float(np.median([r[k] for r in res[nm]])) for k in res[nm][0]} for nm in names}
    h5_gain = float(np.median([res["H4"][i]["escapes_per_100"] - res["H5"][i]["escapes_per_100"] for i in range(nW)]))
    return {"seed": seed, "worlds": nW, "builds": builds, "median_by_design": summary,
            "h4_beats_all_singles_and_h1_worlds": beat_all, "h4_cost_ok_worlds": cost_ok,
            "h4_beats_each_worlds": per_single,
            "h2_calibration_beats_h1_in_skim_worlds": calib_ok, "skim_worlds": len(skim_idx),
            "h5_minus_h4_escapes_median_gain": h5_gain, "plants": plants}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal (S8)")
    ap.add_argument("--builds", type=int, default=BUILDS)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    runs = [run(s, a.builds) for s in list(R24["seeds"]["fixed"]) + [fresh]]
    nW = runs[0]["worlds"]
    need = SHARE_OF * nW
    plants_ok = all(r["plants"]["placebo_red"] == 0 and r["plants"]["blind_red"] == 0
                    and r["plants"]["blind_twin_catches"] == nW for r in runs)
    stands = all(r["h4_beats_all_singles_and_h1_worlds"] >= need and r["h4_cost_ok_worlds"] >= need for r in runs)
    calib = all(r["h2_calibration_beats_h1_in_skim_worlds"] >= SHARE_OF * r["skim_worlds"] for r in runs)
    record = {"gate": "mc_verify_design", "run_on": a.run_on, "fresh_seed": fresh, "runs": runs,
              "plants_ok": plants_ok, "h4_stands": stands, "h2_calibration_works": calib}
    print(json.dumps(record, indent=1))
    verdict = "GREEN" if plants_ok else "RED"
    print(f"{verdict}: plants {'behave' if plants_ok else 'MISBEHAVE'}; H4 {'STANDS' if stands else 'DOES NOT STAND'} "
          f"under the pre-registered rule; H2 calibration {'WORKS' if calib else 'DOES NOT WORK'}")
    return 0 if plants_ok else 1


if __name__ == "__main__":
    sys.exit(main())
