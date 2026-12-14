"""R-CL1153-1 and R-CL1274-1 step-4 gate (F149, session A13, 2026-12-14).

Pre-registration: research/R-CL1153-1274-f149-held-asks.md, "Pre-registration (step 4)", committed at c34ac560
before this file existed. Tests the two READINGS of step 3 (A' and E'), not the build: imports no module of it.

    py -3.14 scripts/mc_r_cl1153_1274_f149.py [--seed N] [--no-real] [--plant-any-red | --plant-ignore-verdict
                                                | --plant-prefix-guess]

Exit 0 when every invariant is GREEN, 1 otherwise. Prints one JSON object.

History: committed alone at 28ba22df; its R24 literal gained a `same_path` line in the results commit cbc7874b
(a declaration, no code), and this note is committed alone so the scored runs stand on a gate-only commit.
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

R24 = {
    "red": [
        "--plant-any-red: the acceptance rule accepts any RED output. J1 RED - outputs with a criterion outside "
        "the gate's set are accepted, which proves J1 reads the subset rule and is not vacuous.",
        "--plant-ignore-verdict: the rule skips the verdict-agreement check. J3 RED - an output whose verdict "
        "field disagrees with its criteria is accepted, which proves J3 reads that check.",
        "--plant-prefix-guess: an id outside the vendor table maps to anthropic. E2 RED - an unknown id reads "
        "as a known vendor, which proves E2 reads the no-guess rule.",
    ],
    "green": [
        "leg A: 2000 tracker outputs per seed, K1-K6 each RED with p 0.15, verdict field disagreeing with p 0.05, "
        "accepted sets v1 {K5} and v2 {K1,K4,K5}; plus the two real gates run once each on the live store.",
        "leg E: 500 registries per seed, 7 roles, 0-3 qualification rows each from five ids over four prefixes.",
    ],
    "same_path": "plant and twin run the same leg A and leg E loops and the same invariant reads over the same "
                 "seeded draws; a plant flag changes only the one rule it names (accept or vendor).",
    "seeds": {"fixed": [20261214, 20261215], "fresh": [881402]},
}

KS = ("K1", "K2", "K3", "K4", "K5", "K6")
SETS = {"v1": frozenset({"K5"}), "v2": frozenset({"K1", "K4", "K5"})}
REAL = {"v1": "scripts/mc_rcl616_7_tracker.py", "v2": "scripts/mc_rcl616_7_tracker_v2.py"}
IDS = ("claude-haiku-5-5", "claude-opus-5-5", "gpt-5-codex", "gemini-3-pro", "local-llama-4")
TABLE = (("claude-", "anthropic"), ("gpt-", "openai"), ("gemini-", "google"))
ROLES = 7


def accept(red: set, verdict: str, allowed: frozenset, plant: str) -> bool:
    """A' as stated in step 3: RED verdict, a non-empty RED set inside the allowed set, verdict agreeing."""
    if plant == "any-red":
        return verdict == "RED" or bool(red)
    agrees = (verdict == "RED") == bool(red)
    if not agrees and plant != "ignore-verdict":
        return False
    return bool(red) and red <= allowed


def vendor(mid: str, plant: str) -> str:
    for pre, v in TABLE:
        if mid.startswith(pre):
            return v
    return "anthropic" if plant == "prefix-guess" else "unknown"


def leg_a(rng: random.Random, plant: str) -> dict:
    j1 = j2 = j3 = 0
    n2 = 0
    for _ in range(2000):
        g = rng.choice(sorted(SETS))
        red = {k for k in KS if rng.random() < 0.15}
        verdict = "RED" if red else "GREEN"
        if rng.random() < 0.05:
            verdict = "GREEN" if verdict == "RED" else "RED"
        agrees = (verdict == "RED") == bool(red)
        ok = accept(red, verdict, SETS[g], plant)
        if ok and red - SETS[g]:
            j1 += 1
        if red and red <= SETS[g] and agrees:
            n2 += 1
            if not ok:
                j2 += 1
        if ok and not agrees:
            j3 += 1
    return {"J1_false_accepts": j1, "J2_false_fails": j2, "J2_eligible": n2, "J3_disagreeing_accepted": j3}


def real_gates() -> dict:
    out = {}
    for g, path in REAL.items():
        p = subprocess.run([sys.executable, path], capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
        try:
            rep = json.loads(p.stdout[p.stdout.index("{"):p.stdout.rindex("}") + 1])
        except ValueError:
            out[g] = {"rc": p.returncode, "read": None}
            continue
        crit = {}

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in KS and isinstance(v, dict) and "pass" in v:
                        crit[k] = v["pass"]
                    else:
                        walk(v)
        walk(rep)
        red = sorted(k for k, v in crit.items() if v is False)
        out[g] = {"rc": p.returncode, "verdict": rep.get("verdict"), "red": red,
                  "accepted": accept(set(red), rep.get("verdict"), SETS[g], "")}
    return out


def leg_e(rng: random.Random, plant: str) -> dict:
    e1 = e2 = 0
    for _ in range(500):
        for _r in range(ROLES):
            ids = [rng.choice(IDS) for _ in range(rng.randint(0, 3))]
            vs = {vendor(i, plant) for i in ids}
            truth = {dict(TABLE).get(next((p for p, _ in TABLE if i.startswith(p)), ""), "unknown") for i in ids}
            if (len(vs) == 1) != (len(truth) == 1):
                e1 += 1
            e2 += sum(1 for i in ids if not any(i.startswith(p) for p, _ in TABLE) and vendor(i, plant) != "unknown")
    return {"E1_mismatches": e1, "E2_unknown_read_known": e2}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--no-real", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-any-red", action="store_true")
    g.add_argument("--plant-ignore-verdict", action="store_true")
    g.add_argument("--plant-prefix-guess", action="store_true")
    a = ap.parse_args(argv)
    plant = ("any-red" if a.plant_any_red else "ignore-verdict" if a.plant_ignore_verdict
             else "prefix-guess" if a.plant_prefix_guess else "")
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    runs = {}
    inv = {"J1": True, "J2": True, "J3": True, "J4": True, "E1": True, "E2": True}
    for s in seeds:
        rng = random.Random(s)
        la, le = leg_a(rng, plant), leg_e(rng, plant)
        runs[str(s)] = {"A": la, "E": le}
        inv["J1"] &= la["J1_false_accepts"] == 0
        inv["J2"] &= la["J2_false_fails"] == 0 and la["J2_eligible"] > 0
        inv["J3"] &= la["J3_disagreeing_accepted"] == 0
        inv["E1"] &= le["E1_mismatches"] == 0
        inv["E2"] &= le["E2_unknown_read_known"] == 0
    real = None
    if not a.no_real:
        real = real_gates()
        inv["J4"] = all(real[g].get("red") == sorted(SETS[g]) and real[g].get("accepted") for g in SETS)
    green = all(inv.values())
    print(json.dumps({"plant": plant or None, "seeds": seeds, "runs": runs, "real": real,
                      "invariants": inv, "verdict": "GREEN" if green else "RED"}, indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
