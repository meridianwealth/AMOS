"""R-CL1443-1 gate 2 (pre-registration 2, section 10.1, a1f22a91): does a spawn-side reader of P-R40's stamp-class weights (O2) help, harm or starve?

Pre-registration: research/R-CL1443-1-stamp-weight-reader.md section 9 (3d80ddf1) as corrected by
section 10.1 (a1f22a91): every run starts from PLANTED weights, tier3|u stepped down to 0.9.
Prints only; writes nothing (research scripts may not write stores).

    py -3.14 scripts/mc_r_cl1443_1_stamp_reader.py

R24 = {"gate": "mc_r_cl1443_1b_stamp_reader", "plants": ["P-GATE"], "healthy": ["O2"],
       "seeds": [1443, 20261218, 7], "criteria": ["a", "b", "c", "d"]}

SAME PATH: every P-R40 step is the SHIPPED `boundary_learning.step_weights` (CL-1412's by-class arms,
comparator d, `focus_allocator.D_PROB`) on arms this world measures; the try order is the shipped rule of
`creation_feedback.prior_order` (a stable sort by weight, descending), with O2's one change: the cell's
try-weight is multiplied by its row's class weight, and a class with no weight on record reads 1.0.

THE WORLD (chosen a priori; the shapes are the live table's, measured 2026-12-18):
  * four stamp classes in the live table's proportions 71 / 16 / 11 / 3 (research/data/R-CL1443/);
  * one capped arm queue per sweep: QUEUE cells drawn in those proportions, CAP tried, 1 sweep a day,
    21-day phases (the slice's phase_days), PHASES phases;
  * the shadow arm: the ratified slice fraction 0.0404 of the tries, drawn at the shadow rate;
  * every R-CL-30 label weight is 0.5 (UNMEASURED: 76 of 79 1d labels on the live table), so only the
    class weight can reorder, which isolates O2;
  * worlds: ZERO (every class and the shadow at BASE) and MIXED (class tier1 at LIFT x BASE, the rest and
    the shadow at BASE).
"""
from __future__ import annotations

import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.prospecting.boundary_learning import step_weights  # noqa: E402

CLASSES = {"unmeasured|u": 71, "tier1|u": 16, "tier2|u": 11, "tier3|u": 3}
QUEUE, CAP, DAYS, PHASES = 60, 20, 21, 24
SLICE = 0.0404
BASE, LIFT = 0.015, 2.0
SEEDS = (1443, 20261218, 7)
LABEL_W = 0.5
GATE_BELOW = 0.95          # P-GATE only: the RED reader refuses a class whose weight falls below this


def planted_weights() -> dict:
    """Pre-registration 2: a world in which tier3|u was demoted one phase before the run."""
    w = {c: {"weight": 1.0, "initial": 1.0, "phases_below_shadow": 0} for c in CLASSES}
    w["tier3|u"] = {"weight": 0.9, "initial": 1.0, "phases_below_shadow": 1}
    return w


def o2_weight(label_w: float, class_weights: dict, cls: str) -> float:
    """O2: the try-weight times the class's P-R40 weight; no record reads 1.0."""
    return label_w * float((class_weights.get(cls) or {}).get("weight", 1.0))


def p_gate_weight(label_w: float, class_weights: dict, cls: str) -> float:
    """RED plant: the same reader made a GATE (a class below GATE_BELOW gets weight 0 and, past the cap,
    is never tried)."""
    w = float((class_weights.get(cls) or {}).get("weight", 1.0))
    return 0.0 if w < GATE_BELOW else label_w * w


def run(world: str, reader, seed: int) -> dict:
    rng = random.Random(seed)
    pop = [c for c, n in CLASSES.items() for _ in range(n)]
    rate = {c: BASE for c in CLASSES}
    if world == "MIXED":
        rate["tier1|u"] = BASE * LIFT
    weights: dict = planted_weights()
    passes, tries = 0, {c: 0 for c in CLASSES}
    steps = 0
    for ph in range(PHASES):
        by_class = {c: {"passes": 0, "attempts": 0} for c in CLASSES}
        s_p = s_n = 0
        for _ in range(DAYS):
            cells = [(rng.random(), rng.choice(pop)) for _ in range(QUEUE)]
            if reader is None:
                order = cells
            else:
                ws = [reader(LABEL_W, weights, c) for _, c in cells]
                idx = sorted(range(len(cells)), key=lambda i: -ws[i])
                order = [cells[i] for i in idx if ws[i] > 0] if reader is p_gate_weight else [cells[i] for i in idx]
            for _, c in order[:CAP]:
                hit = rng.random() < rate[c]
                by_class[c]["attempts"] += 1
                by_class[c]["passes"] += hit
                passes += hit
                tries[c] += 1
            n_sh = sum(1 for _ in range(CAP) if rng.random() < SLICE / (1 - SLICE))
            s_n += n_sh
            s_p += sum(1 for _ in range(n_sh) if rng.random() < BASE)
        table = {"passes": sum(v["passes"] for v in by_class.values()),
                 "attempts": sum(v["attempts"] for v in by_class.values())}
        arm = {"phase": ph, "table": table, "shadow": {"passes": s_p, "attempts": s_n},
               "by_class": by_class}
        weights, rep = step_weights(weights, classes={c: 1 for c in CLASSES},
                                    slice_report={"n_floor": 384, "arms": arm})
        steps += rep.get("stepped", 0)
    return {"passes": passes, "tries": tries, "steps": steps,
            "weights": {c: round(v["weight"], 4) for c, v in weights.items()}}


def main() -> int:
    out = {}
    verdict = {}
    for world in ("ZERO", "MIXED"):
        for seed in SEEDS:
            off = run(world, None, seed)
            on = run(world, o2_weight, seed)
            red = run(world, p_gate_weight, seed)
            out[(world, seed)] = (off, on, red)
            print(f"{world} seed {seed}: OFF passes {off['passes']} | O2 passes {on['passes']} steps {on['steps']} "
                  f"weights {on['weights']} | P-GATE passes {red['passes']} tries {red['tries']}")
            print(f"    tries OFF {off['tries']} | O2 {on['tries']}")
    # (a) inert twin: all weights 1.0 -> O2's order equals the shipped order
    rng = random.Random(0)
    cells = [(rng.random(), rng.choice(list(CLASSES))) for _ in range(200)]
    shipped = sorted(range(200), key=lambda i: -LABEL_W)
    o2 = sorted(range(200), key=lambda i: -o2_weight(LABEL_W, {}, cells[i][1]))
    verdict["a"] = shipped == o2
    # (b) MIXED: O2 genuine passes >= OFF's, mean over seeds, and on >= 2 of 3 seeds
    gains = [out[("MIXED", s)][1]["passes"] - out[("MIXED", s)][0]["passes"] for s in SEEDS]
    verdict["b"] = statistics.mean(gains) >= 0 and sum(g >= 0 for g in gains) >= 2
    # (c) ZERO: O2 within 5% of OFF on every seed
    verdict["c"] = all(abs(out[("ZERO", s)][1]["passes"] - out[("ZERO", s)][0]["passes"])
                       <= 0.05 * out[("ZERO", s)][0]["passes"] for s in SEEDS)
    # (d) no starvation: every class's O2 try share >= 0.5 x its OFF share, every world and seed
    def starve_ok(i):
        ok = True
        for k, (off, on, red) in out.items():
            arm = (off, on, red)[i]
            for c in CLASSES:
                if off["tries"][c] and arm["tries"][c] < 0.5 * off["tries"][c]:
                    ok = False
        return ok
    verdict["d"] = starve_ok(1)
    red_d = starve_ok(2)
    print("criteria O2:", verdict)
    print("P-GATE (d):", red_d, "-> RED-AS-EXPECTED" if not red_d else "-> plant NOT caught")
    steps_total = sum(out[k][1]["steps"] for k in out)
    print("O2 P-R40 steps taken over all worlds/seeds:", steps_total)
    print("OUTCOME:", "PASS" if all(verdict.values()) and not red_d else "FAIL")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
