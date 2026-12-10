"""CL-1247's gate, run 2 (F20): run 1's world and arms, bars as pre-registered at 0f03c661.

    py -3.14 scripts/mc_cl1247_alive_deadline_run2.py --seed <fresh> [--n 200] [--out PATH]

`timeline`, the arms and `ExclusionReplay` are IMPORTED from scripts/mc_cl1247_alive_deadline.py
(cdbfabd9), unchanged. What differs: detection is held to the same arm's k=0 level, and the change
scenario runs to day 150 (its module constant EVAL_D is set to 45 for those calls only) with ambers
counted in days 120 to 150. No clock; seeded only; nothing written but the record.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl1247_alive_deadline as G  # noqa: E402

R24 = {"plants": ["P-OUTAGE"],
       "twin": "T-HEALTHY",
       "red": ["P-OUTAGE: at k = 1 and 2, hourly and daily, detection by look 3 must be >= 0.90 x the same arm's k = 0 detection"],
       "green": ["T-HEALTHY: <= 1% false-amber looks, every cadence",
                 "C-SLOWER: change at day 60, <= 5% amber looks in days 120-150"],
       "same_path": "run 1's timeline and arms, imported unchanged; only the bars and the change window differ",
       "seeds": {"fixed": [1247, 20261210], "fresh": "passed as --seed, distinct from 1247, 20261210 and 58123 (pre-registered at 0f03c661)"}}

FIXED_SEEDS = (1247, 20261210)
USED = (58123,)
RATIO = 0.90
WINDOW_FROM = 120


def run_seed(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    res = {}
    for cad in G.CADENCES:
        for k in (0, 1, 2):
            cell = {}
            for scen in ("P-OUTAGE", "T-HEALTHY", "C-SLOWER"):
                tally = {arm: [0, 0] for arm in ("A0", "A1", "A2")}
                for _ in range(n):
                    if scen == "C-SLOWER":
                        old = G.EVAL_D
                        G.EVAL_D = 45
                        try:
                            o = G.timeline(rng, cad, k, scen)
                        finally:
                            G.EVAL_D = old
                    else:
                        o = G.timeline(rng, cad, k, scen)
                    for arm, flags in o.items():
                        if scen == "P-OUTAGE":
                            tally[arm][0] += int(any(f for _, f in flags[:G.DETECT_BY_LOOK])); tally[arm][1] += 1
                        elif scen == "T-HEALTHY":
                            tally[arm][0] += sum(f for _, f in flags); tally[arm][1] += len(flags)
                        else:
                            late = [f for d, f in flags if d >= WINDOW_FROM]
                            tally[arm][0] += sum(late); tally[arm][1] += len(late)
                cell[scen] = {arm: (t[0] / t[1] if t[1] else None) for arm, t in tally.items()}
            res[f"{cad}/k{k}"] = cell
    return res


def adoptable(res: dict, arm: str) -> dict:
    why = []
    for cad in ("hourly", "daily"):
        base = res[f"{cad}/k0"]["P-OUTAGE"][arm] or 0.0
        for k in (1, 2):
            v = res[f"{cad}/k{k}"]["P-OUTAGE"][arm] or 0.0
            if v < RATIO * base:
                why.append(f"detect {cad}/k{k} {v:.3f} < {RATIO} x {base:.3f}")
    for key, cell in res.items():
        v = cell["T-HEALTHY"][arm]
        if v is not None and v > G.BAR_FALSE:
            why.append(f"false {key} {v:.4f}")
        v = cell["C-SLOWER"][arm]
        if v is not None and v > G.BAR_CHANGE:
            why.append(f"change {key} {v:.4f}")
    return {"ok": not why, "why": why}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS + USED:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS + USED}")
        return 2
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(s, a.n) for s in seeds}
    verdict = {arm: all(adoptable(per[s], arm)["ok"] for s in seeds) for arm in ("A0", "A1", "A2")}
    for s in seeds:
        print(f"== seed {s}")
        for key, cell in per[s].items():
            print("  " + key.ljust(10) + "  ".join(
                f"{scen}: " + " ".join(f"{arm}={'-' if v is None else f'{v:.3f}'}" for arm, v in cell[scen].items())
                for scen in cell))
        for arm in ("A0", "A1", "A2"):
            ad = adoptable(per[s], arm)
            print(f"  {arm}: {'ADOPTABLE' if ad['ok'] else 'NOT: ' + '; '.join(ad['why'][:6])}")
    pick = "A1" if verdict["A1"] else ("A2" if verdict["A2"] else None)
    print("VERDICT:", f"ADOPT {pick}" if pick else "ADOPT NEITHER (CL-1247 stays open; no third run)")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"gate": "mc_cl1247_alive_deadline_run2", "prereg": "0f03c661", "seeds": seeds,
                                 "n": a.n, "per_seed": {str(k): v for k, v in per.items()},
                                 "adoptable": verdict, "verdict": pick}, indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
