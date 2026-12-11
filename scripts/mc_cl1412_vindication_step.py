"""F331 / CL-1412 gate — P-R40's per-class direction: comparator d with a
hold (R-CL1412-1, PROVISIONAL) against the raw-yield sign the step used.

THE QUESTION. Once the arms are measured (vindication_arms), what decides a
class's step? The pre-build step moved every class by the SIGN of
(class yield - shadow yield). On the 2026-Q4 arms measured from the live
stores (research/R-CL1412-vindication-inputs.md section 1: table 2 passes in
421 answered, shadow 3 in 151; classes of 7 to 181 attempts), a sign is
mostly noise. The proposal decides by comparator d (ruled for the shadow
challenge, 13089836; `focus_allocator.d_probability`, its constants
unchanged) and HOLDS below the bar either way.

SAME PATH. Both rules call the shipped `boundary_learning._step_by_class`
(d-hold) or `boundary_learning.step_weights` with the pooled-yield shape
for each class (the sign rule, the pre-build path, kept for that shape).

WORLDS. Per seed: classes sized as measured on 2026-Q4 (the class sizes
below), shadow arm 151 attempts, one base rate p0 = 0.0087 (5 passes in 572
answered, both arms pooled, 2026-Q4 — derived from data). Scenarios, each a
class-rate multiple of the shadow rate: null (1x), worse (0.2x), better
(5x). Two phases are run so P-R40's drop (two phases below) can fire.

PRE-REGISTERED CRITERIA (fixed in this docstring before the first run,
research note section 4):
  (a) null: d-hold steps at most 20% of class-phases; the sign rule's rate
      is reported beside it;
  (b) null: d-hold drops a class (two phases below) in at most 5% of
      class-worlds;
  (c) every scenario: d-hold's WRONG-direction steps are at most the sign
      rule's;
  (d) the scenario the design covers: in a world 20x the measured N
      (classes and shadow scaled), "worse" drops a class within two phases
      in at least 50% of class-worlds under d-hold (the mechanism can
      still demote when the evidence exists).
RED (--plant-sign): the sign rule run as the shipped rule must FAIL (a).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.prospecting import boundary_learning as BL  # noqa: E402

R24 = {
    "red": ["--plant-sign: the raw-yield sign (the pre-build step) as the shipped rule; criterion (a) must fail"],
    "green": ["healthy (d-hold, R-CL1412-1): criteria (a), (b), (c) and (d) hold for every seed"],
    "same_path": "boundary_learning._step_by_class (d-hold) and boundary_learning.step_weights with the "
                 "pooled-yield arm shape (sign) on the same seeded draws",
    "seeds": {"fixed": [1412, 7], "fresh": "the run day as YYYYMMDD"},
}

#: 2026-Q4 table-arm class sizes: the class shares measured over the progress
#: log's judged rows (115/60/51/37/4 of 267) scaled to the 421 answered
#: batches judgement_record gives the table arm (research note section 1).
CLASS_SIZES = [181, 95, 80, 58, 7]
SHADOW_N = 151
P0 = 5 / 572
SCENARIOS = {"null": 1.0, "worse": 0.2, "better": 5.0}


def _draw(rng, n, p):
    return sum(1 for _ in range(n) if rng.random() < p)


def _phase(rng, rule, weights, mult, scale):
    sizes = [s * scale for s in CLASS_SIZES]
    s_n = SHADOW_N * scale
    s_p = _draw(rng, s_n, P0)
    by_class = {f"c{i}": {"passes": _draw(rng, n, min(1.0, P0 * mult)),
                          "attempts": n} for i, n in enumerate(sizes)}
    t_p = sum(c["passes"] for c in by_class.values())
    t_n = sum(sizes)
    out = {}
    if rule == "dhold":
        arm = {"table": {"passes": t_p, "attempts": t_n},
               "shadow": {"passes": s_p, "attempts": s_n}, "by_class": by_class}
        before = {c: w["weight"] for c, w in weights.items()}
        BL._step_by_class(weights, arm=arm, slice_report={"n_floor": 384})
        for c, w in weights.items():
            d = w["weight"] - before[c]
            out[c] = 0 if abs(d) < 1e-12 else (1 if d > 0 else -1)
        return out
    for c, m in by_class.items():
        one = {c: weights[c]}
        before = weights[c]["weight"]
        BL.step_weights(one, classes={c: 1}, slice_report={"n_floor": 384, "arms": {
            "table_yield": m["passes"] / m["attempts"], "shadow_yield": s_p / s_n,
            "table_attempts": t_n}})
        d = weights[c]["weight"] - before
        out[c] = 0 if abs(d) < 1e-12 else (1 if d > 0 else -1)
    return out


def run(seed, worlds, rule, scale=1):
    rng = random.Random(seed)
    res = {}
    for name, mult in SCENARIOS.items():
        steps = wrong = drops = cp = 0
        truth = 0 if mult == 1.0 else (1 if mult > 1 else -1)
        for _ in range(worlds):
            weights = {f"c{i}": {"weight": 1.0, "initial": 1.0, "phases_below_shadow": 0}
                       for i in range(len(CLASS_SIZES))}
            for _phase_i in range(2):
                for c, d in _phase(rng, rule, weights, mult, scale).items():
                    cp += 1
                    steps += d != 0
                    wrong += d != 0 and d != truth
            drops += sum(1 for w in weights.values() if w["phases_below_shadow"] >= 2)
        cw = worlds * len(CLASS_SIZES)
        res[name] = {"step_rate": round(steps / cp, 4), "wrong_rate": round(wrong / cp, 4),
                     "drop_rate": round(drops / cw, 4)}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--plant-sign", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [args.fresh]
    shipped = "sign" if args.plant_sign else "dhold"
    per_seed = []
    for s in seeds:
        d = run(s, args.worlds, shipped)
        g = run(s, args.worlds, "sign")
        big = run(s, max(50, args.worlds // 4), shipped, scale=20)
        crit = {"a": d["null"]["step_rate"] <= 0.20,
                "b": d["null"]["drop_rate"] <= 0.05,
                "c": all(d[k]["wrong_rate"] <= g[k]["wrong_rate"] for k in SCENARIOS),
                "d": big["worse"]["drop_rate"] >= 0.50}
        per_seed.append({"seed": s, "shipped": d, "sign": g, "scaled_20x": big, "criteria": crit})
    ok = all(all(p["criteria"].values()) for p in per_seed)
    outcome = ("FAIL" if args.plant_sign and ok else
               "PASS" if args.plant_sign or ok else "FAIL")
    if args.plant_sign:
        outcome = "RED-AS-EXPECTED" if not all(p["criteria"]["a"] for p in per_seed) else "RED-MISSED"
    out = {"gate": "mc_cl1412_vindication_step", "rule": shipped, "seeds": seeds,
           "worlds_per_seed": args.worlds, "p0": P0, "class_sizes": CLASS_SIZES,
           "shadow_n": SHADOW_N, "per_seed": per_seed, "outcome": outcome}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if args.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, args.out)
    print(text)
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
