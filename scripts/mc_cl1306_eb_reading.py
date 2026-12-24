"""MC gate for CL-1306 (F301, session A6): the empirical-Bayes week reading estimates the edges BHY
discards without bias, and its posterior calls rarely land on a true null. Pre-registered in
research/R-CL1305-stepdown-and-eb.md section 9, committed alone (d8f43153) before this file.

Runs on the SHIPPED `eb_evaluation.missed_reading` and `eb_shrink`, with BHY decided by the SHIPPED
`look_ledger.phase_end_control` at q 0.05, the week's ruled control.

Run:
  py -3.14 scripts/mc_cl1306_eb_reading.py --fresh YYYYMMDD --out artifacts/R-CL1305/eb_gate.json
  py -3.14 scripts/mc_cl1306_eb_reading.py --fresh 0 --reps 20 --smoke   (crash-only, no record)
  --plant-refused-as-missed / --plant-no-shrink run a RED plant in place of the shipped reading
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from statistics import NormalDist

HERE = pathlib.Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adaptive_apex.research import eb_evaluation as EB  # noqa: E402
from adaptive_apex.research import look_ledger as ll  # noqa: E402

R24 = {
    "red": ["--plant-refused-as-missed: every refused row counted missed (m - R); MUST breach (a) at "
            "pi1 0, m 120",
            "--plant-no-shrink: calls at raw z >= 1.645; MUST breach (b) at pi1 0.1, m 120"],
    "green": ["the shipped missed_reading and eb_shrink on the same worlds: (a) |mean(est - true missed)| "
              "<= max(1, 0.25 m pi1) in every world; (b) the share of calls on true nulls <= 0.10 in every "
              "world with at least 1 call on average"],
    "same_path": "one week's door p's, BHY by look_ledger.phase_end_control, read by the shipped "
                 "reading or by the plant",
    "seeds": {"fixed": [1306], "fresh": "the run day"},
}

N = NormalDist()
FIXED = 1306
Q = 0.05


def world_iter():
    for m in (40, 120):
        for pi1 in (0.0, 0.1, 0.3):
            for mu in (2.0, 3.0):
                if pi1 == 0.0 and mu == 3.0:
                    continue                      # mu is idle without edges: one null world per m
                yield f"m{m}_pi{pi1}_mu{mu}", m, pi1, mu


def one(rng, m, pi1, mu, plant):
    real = [rng.random() < pi1 for _ in range(m)]
    z = [rng.gauss(mu if r else 0.0, 1.0) for r in real]
    p = [1.0 - N.cdf(v) for v in z]
    fam = [f"f{i % 3}" for i in range(m)]
    c = ll.phase_end_control([ll.Look(trial_id=str(i), p_value=p[i]) for i in range(m)],
                             phase="w", q=Q)
    disc = {int(i) for i in c.discoveries}
    true_missed = sum(1 for i in range(m) if real[i] and i not in disc)
    if plant == "refused-as-missed":
        est = float(m - len(disc))
    else:
        est = EB.missed_reading(p, discoveries=len(disc), threshold=c.threshold,
                                lam=EB.PI0_LAMBDA)["missed_est"]
    if plant == "no-shrink":
        calls = [i for i in range(m) if z[i] >= 1.6448536269514722]
    else:
        sh = EB.eb_shrink(z, fam)
        calls = [i for i in range(m) if sh[i]["p_positive"] >= EB.CALL_LEVEL]
    return est - true_missed, len(calls), sum(1 for i in calls if not real[i])


def run(seed, reps, plant):
    out = {}
    for name, m, pi1, mu in world_iter():
        rng = random.Random(f"{seed}|{name}")
        bias = calls = false = 0.0
        for _ in range(reps):
            b, c, f = one(rng, m, pi1, mu, plant)
            bias += b; calls += c; false += f
        out[name] = {"m": m, "pi1": pi1, "mu": mu, "bias": bias / reps,
                     "bias_bound": max(1.0, 0.25 * m * pi1), "calls_mean": calls / reps,
                     "false_call_share": (false / calls) if calls else None}
    return out


def score(res, plant):
    a = all(abs(v["bias"]) <= v["bias_bound"] for v in res.values())
    b = all(v["false_call_share"] <= 0.10 for v in res.values()
            if v["calls_mean"] >= 1 and v["false_call_share"] is not None)
    s = {"a": a, "b": b, "pass": a and b}
    if plant == "refused-as-missed":
        v = res["m120_pi0.0_mu2.0"]
        s["red_breach"] = abs(v["bias"]) > v["bias_bound"]
    if plant == "no-shrink":
        v = res["m120_pi0.1_mu2.0"]
        s["red_breach"] = (v["false_call_share"] or 0) > 0.10
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--smoke", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-refused-as-missed", action="store_true")
    g.add_argument("--plant-no-shrink", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    plant = ("refused-as-missed" if a.plant_refused_as_missed
             else "no-shrink" if a.plant_no_shrink else None)
    seeds = [FIXED] + ([a.fresh] if a.fresh and a.fresh != FIXED else [])
    rec = {"gate": "mc_cl1306_eb_reading", "prereg": "d8f43153", "plant": plant, "reps": a.reps,
           "q": Q, "seeds": {}}
    for s in seeds:
        res = run(s, a.reps, plant)
        rec["seeds"][str(s)] = {"worlds": res, "score": score(res, plant)}
        print(s, json.dumps(rec["seeds"][str(s)]["score"]))
        for w, v in res.items():
            print(f"  {w}: {json.dumps(v)}")
    if a.smoke:
        return 0
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1), a.out)
    key = "red_breach" if plant else "pass"
    return 0 if all(v["score"][key] for v in rec["seeds"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
