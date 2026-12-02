r"""R-CL790-1 and R-CL794-1 Step 4 gate (F203 / CL-790, CL-794, session A15, 2026-12-02).
Pre-registered in `research/R-F203-arch-ratifications.md` section 14 (commit 0a755870) BEFORE
this file.

Arm E: does ARCH-06 S28 D5 (the lower of the stage and environment ceilings), applied to the
SHIPPED resolver, change exactly the 25 cells step 1 measured while every stage 0-3 still
reaches its own ceiling and Stage 3 reaches A4 in CONTROLLED? Arm B: can each of the five
SHIPPED order-only oracles give a true verdict once the system orders (RED fails, GREEN
passes)? Both arms are deterministic; a seed only shuffles the read order.

    py -3.14 scripts/mc_f203_arch_readings.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "red": [
        "E-DERIVED: an environment's ceiling taken from the first stage admitting it (addendum 531's route; CONTROLLED -> A3) must fail E2",
        "B-ORDER-BLIND: each oracle replaced by one that ignores the record and passes must fail B2",
    ],
    "green": ["the shipped resolver under S28 D5's stated table (E1-E3) and the five shipped oracles (B1-B3), on every seed"],
    "same_path": ("plants and twins read the SAME cells (the shipped STAGE_RULES through the shipped resolve) and the SAME "
                  "worlds (measure_f203_oracle_plants.worlds); a plant changes only the environment table or the oracle"),
    "seeds": {"fixed": [203], "fresh": [2026120203, 2026120204]},
}
RANK = ["A0", "A1", "A2", "A3", "A4", "A5"]


def _load(name):
    p = os.path.join(ROOT, "research", f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def arm_e(env_table: dict, seed: int) -> dict:
    from adaptive_apex.governance import authority as au
    m = au.AuthorityModel(gate_evidence={})
    cells = [(s, e) for s, r in au.STAGE_RULES.items() for e in r.environments]
    random.Random(seed).shuffle(cells)
    above, reach, s3c = 0, {}, None
    for stage, env in cells:
        r = m.resolve(au.AuthorityRequest(program_stage=stage, environment=env,
                                          authority_requested=au.AuthorityClass.A0))
        code = r.max_authority.value
        capped = min(code, env_table[env.value], key=RANK.index)
        above += RANK.index(code) > RANK.index(min(code, R24_D5[env.value], key=RANK.index))
        reach[stage] = max(reach.get(stage, "A0"), capped, key=RANK.index)
        if stage == 3 and env.value == "CONTROLLED":
            s3c = capped
    own = {s: r.max_authority.value for s, r in au.STAGE_RULES.items()}
    return {"E1_cells_above_d5": above, "E1": above == 25,
            "reach": dict(sorted(reach.items())),
            "E2": all(reach[s] == own[s] for s in (0, 1, 2, 3)),
            "E3": s3c == "A4", "stage3_controlled": s3c}


def arm_b(worlds: dict, seed: int, blind: bool = False) -> dict:
    ids = list(worlds)
    random.Random(seed).shuffle(ids)
    out = {}
    for sid in ids:
        oracle, none, red, green = worlds[sid]
        f = (lambda r: _OK) if blind else oracle
        out[sid] = {"none": bool(f(none).passed), "red": bool(f(red).passed), "green": bool(f(green).passed)}
    b1 = all(out[s]["none"] == (s != "G2-4") for s in out)
    b2 = all(not out[s]["red"] for s in out)
    b3 = all(out[s]["green"] for s in out)
    return {"per": dict(sorted(out.items())), "B1": b1, "B2": b2, "B3": b3}


def main() -> int:
    global R24_D5, _OK
    from adaptive_apex.governance.console import utf8_stdio
    from adaptive_apex.scenarios.run_record import OracleResult
    utf8_stdio()
    _OK = OracleResult.ok()
    step1 = _load("measure_f203_step1")
    plants = _load("measure_f203_oracle_plants")
    R24_D5 = dict(step1.D5_ENV_MAX)
    derived = dict(R24_D5, CONTROLLED="A3")
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    rep = {"gate": "mc_f203_arch_readings", "prereg": "0a755870", "seeds": seeds, "per_seed": {}}
    for s in seeds:
        w = plants.worlds()
        rep["per_seed"][str(s)] = {"E": arm_e(R24_D5, s), "E_DERIVED": arm_e(derived, s),
                                   "B": arm_b(w, s), "B_ORDER_BLIND": arm_b(w, s, blind=True)}
        print(f"seed {s}: {json.dumps(rep['per_seed'][str(s)], sort_keys=True)}")
    ps = [rep["per_seed"][str(s)] for s in seeds]
    strip = lambda d: json.dumps(d, sort_keys=True)  # noqa: E731
    crit = {k: all(p["E"][k] for p in ps) for k in ("E1", "E2", "E3")}
    crit.update({k: all(p["B"][k] for p in ps) for k in ("B1", "B2", "B3")})
    crit["X1"] = len({strip({k: p[k] for k in ("E", "B")}) for p in ps}) == 1
    crit["plant_E_DERIVED_red"] = all(not p["E_DERIVED"]["E2"] for p in ps)
    crit["plant_B_ORDER_BLIND_red"] = all(not p["B_ORDER_BLIND"]["B2"] for p in ps)
    rep["criteria"] = crit
    rep["verdict"] = "GREEN" if all(crit.values()) else "RED"
    print(f"criteria {crit}")
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rep, indent=1, sort_keys=True), os.path.join(ROOT, "artifacts", "mc_f203_arch_readings.json"))
    print(f"VERDICT {rep['verdict']}")
    return 0 if rep["verdict"] == "GREEN" else 1


R24_D5: dict = {}
_OK = None

if __name__ == "__main__":
    sys.exit(main())
