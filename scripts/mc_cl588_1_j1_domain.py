r"""R-CL588-1 Step 4 gate (F123 / CL-588, session A2, 2026-12-02): does J1 of
`scripts/mc_cl490_whole_window.py`, read on R-CL490-2's ruled domain (D'), hold
on fresh seeds, and still fail a real rise? Pre-registered in
`research/R-CL588-1-j1-noise.md` section 5 (commit b3229e6f) BEFORE this file.

Rows come from `research/measure_rcl588_1_options.py` `immaterial_rows`
(imported): each immaterial world of the gate's own draw, driven through the
SHIPPED `run_parity` under "every_recorded", with its print tick in bp.

    py -3.14 scripts/mc_cl588_1_j1_domain.py [--worlds 40]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "red": [
        "DOMAIN-BLIND: J1 read on every immaterial world (today's O0) on seed 5 (C2)",
        "INFLATE: an alarm added to each in-domain immaterial world with probability 0.03 (C3)",
    ],
    "green": ["D': J1's 0.01 point bar on in-domain immaterial worlds, every fresh seed (C1), and on seed 5 (C2 twin)"],
    "same_path": ("plants and twin read the SAME rows, drawn once per seed through the shipped run_parity; a plant "
                  "changes only which rows J1 reads (DOMAIN-BLIND) or adds alarms (INFLATE)"),
    "seeds": {"fixed": [5], "fresh": [2026120301, 2026120302, 2026120303]},
}
BAR = 0.01
INFLATE_P = 0.03


def _measure():
    p = os.path.join(ROOT, "research", "measure_rcl588_1_options.py")
    spec = importlib.util.spec_from_file_location("measure_rcl588_1_options", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rows_for(args) -> list:
    seed, worlds = args
    return _measure().immaterial_rows(seed, worlds)


def j1(rows: list, dom, inflate: float = 0.0, seed: int = 0) -> dict:
    """J1 on `rows`: every world when `dom` is None (O0), else ticks <= dom (D')."""
    rnd = random.Random(seed)
    sel = [r for r in rows if dom is None or r["tick_bp"] <= dom]
    x = sum(bool(r["a2_alarm"]) or (inflate > 0 and rnd.random() < inflate) for r in sel)
    n = len(sel)
    return {"n": n, "x": x, "rate": (x / n) if n else None, "holds": bool(n) and x / n <= BAR}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=40)
    a = ap.parse_args(argv)
    from adaptive_apex.testing import t0_parity
    dom = t0_parity.VERDICT_DOMAIN_MAX_TICK_BP
    fresh = R24["seeds"]["fresh"]
    seeds = R24["seeds"]["fixed"] + fresh
    with ProcessPoolExecutor(max_workers=len(seeds)) as ex:
        rows = dict(zip(seeds, ex.map(rows_for, [(s, a.worlds) for s in seeds])))
    m = _measure()
    rep = {"gate": "mc_cl588_1_j1_domain", "prereg": "b3229e6f", "domain_bp": dom, "seeds": seeds, "per_seed": {}}
    for s in seeds:
        out = [r for r in rows[s] if r["tick_bp"] > dom]
        rep["per_seed"][str(s)] = {"D": j1(rows[s], dom), "O0": j1(rows[s], None),
                                   "out_of_domain": {"n": len(out), "x": sum(r["a2_alarm"] for r in out)},
                                   "INFLATE_D": j1(rows[s], dom, INFLATE_P, s)}
        print(f"seed {s}: {rep['per_seed'][str(s)]}")
    ps = rep["per_seed"]
    c1 = all(ps[str(s)]["D"]["holds"] for s in fresh)
    c2 = (not ps["5"]["O0"]["holds"]) and ps["5"]["D"]["holds"]
    c3 = sum(not ps[str(s)]["INFLATE_D"]["holds"] for s in fresh) >= 2
    c4 = dom is t0_parity.VERDICT_DOMAIN_MAX_TICK_BP and dom == 5.0
    c5 = m.immaterial_rows(fresh[0], 1) == m.immaterial_rows(fresh[0], 1)
    rep["criteria"] = {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "C5": c5}
    rep["verdict"] = "GREEN" if all(rep["criteria"].values()) else "RED"
    print(f"criteria {rep['criteria']}")
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rep, indent=1, sort_keys=True), os.path.join(ROOT, "artifacts", "mc_cl588_1_j1_domain.json"))
    print(f"VERDICT {rep['verdict']}")
    return 0 if rep["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
