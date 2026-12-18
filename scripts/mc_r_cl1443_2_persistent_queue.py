"""R-CL1443-1 round 2 gate: O2r (sort by class weight) and O2p (draw in proportion to class weight) in a
PERSISTENT queue, the live loop's shape (untried cells stay queued; tried cells leave).

Pre-registration: research/R-CL1443-1-stamp-weight-reader.md section 15 (round 2), committed at 72331a09. Prints only; writes nothing.

    py -3.14 scripts/mc_r_cl1443_2_persistent_queue.py

R24 = {"gate": "mc_r_cl1443_2_persistent_queue", "plants": ["P-GATE"], "healthy": ["O2r", "O2p"],
       "seeds": [1443, 20261218, 7], "criteria": ["F", "a", "b", "c", "d"]}

SAME PATH: every P-R40 step is the SHIPPED `boundary_learning.step_weights`; O2p's draw is the SHIPPED
`queue_ab.pp_select` (seeded Gumbel keys, proportional without replacement).
"""
from __future__ import annotations

import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.prospecting.boundary_learning import step_weights  # noqa: E402
from adaptive_apex.research.queue_ab import pp_select  # noqa: E402

CLASSES = {"unmeasured|u": 71, "tier1|u": 16, "tier2|u": 11, "tier3|u": 3}
ARRIVALS, CAP_LO, CAP_HI, DAYS, PHASES = 24, 12, 36, 21, 24
SLICE = 0.0404
BASE, LIFT = 0.015, 2.0
SEEDS = (1443, 20261218, 7)
GATE_BELOW = 0.95
LIVE_DEFER = (0.09, 0.34)   # measured, research/data/R-CL1443/live_queue_2026-12-18.txt


def planted_weights() -> dict:
    w = {c: {"weight": 1.0, "initial": 1.0, "phases_below_shadow": 0} for c in CLASSES}
    w["tier3|u"] = {"weight": 0.9, "initial": 1.0, "phases_below_shadow": 1}
    return w


def _cw(weights, cls):
    return float((weights.get(cls) or {}).get("weight", 1.0))


def pick(arm: str, queue: list, cap: int, weights: dict, day_key: str) -> list:
    """The cells tried this sweep. queue is a list of (cell_id, cls) in arrival order (FIFO = shipped)."""
    if arm == "OFF":
        return queue[:cap]
    if arm == "O2r":
        idx = sorted(range(len(queue)), key=lambda i: -_cw(weights, queue[i][1]))
        return [queue[i] for i in idx[:cap]]
    if arm == "O2p":
        if all(_cw(weights, c) == 1.0 for _, c in queue):
            return queue[:cap]
        return pp_select(queue, [_cw(weights, c) for _, c in queue], cap,
                         run_on=day_key, arm="sim", tier="0.5")
    if arm == "P-GATE":
        kept = [q for q in queue if _cw(weights, q[1]) >= GATE_BELOW]
        return kept[:cap]
    raise ValueError(arm)


def run(world: str, arm: str, seed: int) -> dict:
    rng = random.Random(seed)
    pop = [c for c, n in CLASSES.items() for _ in range(n)]
    rate = {c: BASE for c in CLASSES}
    if world == "MIXED":
        rate["tier1|u"] = BASE * LIFT
    weights = planted_weights()
    queue: list = []
    nid = 0
    passes, tries = 0, {c: 0 for c in CLASSES}
    run_n = defer_n = 0
    steps = 0
    for ph in range(PHASES):
        by_class = {c: {"passes": 0, "attempts": 0} for c in CLASSES}
        s_p = s_n = 0
        for d in range(DAYS):
            for _ in range(ARRIVALS):
                queue.append((nid, rng.choice(pop)))
                nid += 1
            cap = rng.randint(CAP_LO, CAP_HI)
            chosen = pick(arm, queue, cap, weights, f"{seed}-{ph}-{d}")
            ids = {q[0] for q in chosen}
            queue = [q for q in queue if q[0] not in ids]
            run_n += len(chosen)
            defer_n += len(queue)
            for _, c in chosen:
                hit = rng.random() < rate[c]
                by_class[c]["attempts"] += 1
                by_class[c]["passes"] += hit
                passes += hit
                tries[c] += 1
            n_sh = sum(1 for _ in range(cap) if rng.random() < SLICE / (1 - SLICE))
            s_n += n_sh
            s_p += sum(1 for _ in range(n_sh) if rng.random() < BASE)
        table = {"passes": sum(v["passes"] for v in by_class.values()),
                 "attempts": sum(v["attempts"] for v in by_class.values())}
        arm_rep = {"phase": ph, "table": table, "shadow": {"passes": s_p, "attempts": s_n},
                   "by_class": by_class}
        weights, rep = step_weights(weights, classes={c: 1 for c in CLASSES},
                                    slice_report={"n_floor": 384, "arms": arm_rep})
        steps += rep.get("stepped", 0)
    return {"passes": passes, "tries": tries, "steps": steps, "defer": defer_n / max(run_n, 1),
            "backlog": len(queue), "weights": {c: round(v["weight"], 4) for c, v in weights.items()}}


def main() -> int:
    out = {}
    for world in ("ZERO", "MIXED"):
        for seed in SEEDS:
            res = {a: run(world, a, seed) for a in ("OFF", "O2r", "O2p", "P-GATE")}
            out[(world, seed)] = res
            print(f"{world} seed {seed}: " + " | ".join(
                f"{a} passes {r['passes']} tier3 {r['tries']['tier3|u']} steps {r['steps']}"
                for a, r in res.items()))
            print(f"    OFF deferred/run {res['OFF']['defer']:.3f} backlog {res['OFF']['backlog']}; "
                  f"tries OFF {res['OFF']['tries']}")
    defer = [out[k]["OFF"]["defer"] for k in out]
    feasible = LIVE_DEFER[0] <= statistics.mean(defer) <= LIVE_DEFER[1]
    print(f"(F) OFF mean deferred/run {statistics.mean(defer):.3f}, live range {LIVE_DEFER}: "
          f"{'FEASIBLE' if feasible else 'NOT FEASIBLE'}")

    def crit(arm):
        v = {}
        v["a"] = pick(arm, [(i, c) for i, c in enumerate(CLASSES)], 2, {}, "x") == \
            pick("OFF", [(i, c) for i, c in enumerate(CLASSES)], 2, {}, "x")
        gains = [out[("MIXED", s)][arm]["passes"] - out[("MIXED", s)]["OFF"]["passes"] for s in SEEDS]
        v["b"] = statistics.mean(gains) >= 0 and sum(g >= 0 for g in gains) >= 2
        v["c"] = all(abs(out[("ZERO", s)][arm]["passes"] - out[("ZERO", s)]["OFF"]["passes"])
                     <= 0.05 * out[("ZERO", s)]["OFF"]["passes"] for s in SEEDS)
        v["d"] = all(out[k][arm]["tries"][c] >= 0.5 * out[k]["OFF"]["tries"][c]
                     for k in out for c in CLASSES if out[k]["OFF"]["tries"][c])
        return v

    verdicts = {a: crit(a) for a in ("O2r", "O2p", "P-GATE")}
    for a, v in verdicts.items():
        print(f"criteria {a}: {v}")
    red = not verdicts["P-GATE"]["d"]
    print("RED P-GATE (d):", "RED-AS-EXPECTED" if red else "plant NOT caught")
    if not feasible or not red:
        print("OUTCOME: VOID")
    elif all(verdicts["O2p"].values()):
        print("OUTCOME: ADOPT O2p (O2r recorded above)")
    elif all(verdicts["O2r"].values()):
        print("OUTCOME: ADOPT O2r (the alternative)")
    else:
        print("OUTCOME: DROP BOTH")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
