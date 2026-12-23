"""R-CL1524 step 4 gate (F345/F360 / CL-1524, session A13, 2026-12-23): replay a COMMIT-TIME refusal of a
colliding R24 seed declaration over the repository's own history. Pre-registered in
research/R-CL1524-fresh-collapsed-four-steps.md section 4 (e909d204), committed alone before its results.

    py -3.14 scripts/mc_cl1524_collision_guard.py [--seed N] [--out PATH]

Read-only: git log / git show over scripts/mc_*.py; nothing is written but --out.
The candidate guard lives here only; it is not the build.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import os
import random
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from adaptive_apex.governance import r24_seeds as S  # noqa: E402

R24 = {
    "red": ["P1: mc_f67_rule_forms.py at a6f10c97 (2026-12-21) refused, naming 2026-12-21..2026-12-31",
            "P2: fixed [20270105], fresh run day YYYYMMDD, committed 2027-01-01, refused"],
    "green": ["T1: fixed [1459, 14591], fresh run day, admitted on any day",
              "T2: fixed [20261001], fresh run day, committed 2026-12-23, admitted (past collision = a replay, O1's)"],
    "same_path": "adaptive_apex/governance/r24_seeds.py collision_days / collision_on / r24_of_source, the functions "
                 "release_gates and r24_conformance already call",
    "seeds": {"fixed": [1524, 15241], "fresh": "--seed, a value the operator chooses at run time"},
}

LATE = ["mc_cl106_cited_owners.py", "mc_cl1348_absent_node.py", "mc_cl946_batched_close.py",
        "mc_cl946_window_batch.py", "mc_f67_rule_forms.py", "mc_r_cl1091_1_census_trigger.py",
        "mc_rcl616_7_stop_switch.py"]


def refuse(decl, commit_day: str):
    return [d for d in S.collision_days(decl) if d >= commit_day]


def git(*a) -> str:
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def history(path: str):
    out = []
    for line in git("log", "--format=%H %ad", "--date=short", "--", path).splitlines():
        sha, day = line.split()
        out.append((sha, day))
    return list(reversed(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = "the run day as YYYYMMDD"
    plants = {
        "P1": None,
        "P2": refuse({"seeds": {"fixed": [20270105], "fresh": fresh}}, "2027-01-01"),
        "T1": [d for day in ("2026-01-01", "2026-12-23", "2027-06-30")
               for d in refuse({"seeds": {"fixed": [1459, 14591], "fresh": fresh}}, day)],
        "T2": refuse({"seeds": {"fixed": [20261001], "fresh": fresh}}, "2026-12-23"),
    }
    src = git("show", "a6f10c97:scripts/mc_f67_rule_forms.py")
    plants["P1"] = refuse(S.r24_of_source(src), "2026-12-21")
    verdict_plants = {"P1": plants["P1"][:1] == ["2026-12-21"] and "2026-12-31" in plants["P1"],
                      "P2": bool(plants["P2"]), "T1": not plants["T1"], "T2": not plants["T2"]}

    refusals, late_caught, k2_bad, scanned, decls_colliding_ever = [], set(), [], 0, set()
    for p in sorted(glob.glob(os.path.join(ROOT, "scripts", "mc_*.py"))):
        rel = "scripts/" + os.path.basename(p)
        prev_seeds = object()
        for sha, day in history(rel):
            text = git("show", f"{sha}:{rel}")
            if not text:
                continue
            d = S.r24_of_source(text)
            if not isinstance(d, dict):
                continue
            seeds = json.dumps(d.get("seeds"), sort_keys=True, default=str)
            if seeds == prev_seeds:
                continue                      # the guard reads a NEW or CHANGED declaration only
            prev_seeds = seeds
            scanned += 1
            if S.collision_days(d):
                decls_colliding_ever.add(rel)
            r = refuse(d, day)
            if r:
                refusals.append({"gate": rel, "commit": sha[:10], "day": day, "days": r})
                if os.path.basename(p) in LATE:
                    late_caught.add(os.path.basename(p))
                for x in r:
                    if not S.collision_on(d, x):
                        k2_bad.append({"gate": rel, "commit": sha[:10], "day": x})
    k1 = {"caught": sorted(late_caught), "of": len(LATE), "missed": sorted(set(LATE) - late_caught)}
    k3_gates = sorted({r["gate"] for r in refusals})
    k3_share = len(set(k3_gates) & decls_colliding_ever) / max(1, len(decls_colliding_ever))
    boot = {}
    for seed in R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else []):
        rng = random.Random(seed)
        pool = sorted(decls_colliding_ever)
        caught = set(k3_gates)
        vals = sorted(sum(1 for _ in range(len(pool)) if rng.choice(pool) in caught) / max(1, len(pool))
                      for _ in range(2000))
        boot[str(seed)] = [round(vals[50], 3), round(vals[1949], 3)]
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    green = all(verdict_plants.values()) and not k1["missed"] and not k2_bad
    rep = {"R24": R24, "run_on": _dt.date.today().isoformat(), "plants": plants, "plant_verdicts": verdict_plants,
           "scanned_declaration_versions": scanned, "refusals": len(refusals), "K1": k1,
           "K2_false_refusals": k2_bad, "K3": {"gates_refused": len(k3_gates),
                                               "colliding_declarations_ever": len(decls_colliding_ever),
                                               "share_caught_at_writing": round(k3_share, 3),
                                               "bootstrap_95": boot},
           "refusal_rows": refusals, "VERDICT": "GREEN" if green else "RED"}
    print(json.dumps({k: v for k, v in rep.items() if k != "refusal_rows"}, indent=1, default=str))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rep, indent=1, default=str), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
