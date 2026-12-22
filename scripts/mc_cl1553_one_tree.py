r"""R-CL643-1 / CL-1553, second gate: one builder in one worktree (Hussain's condition, 2026-12-22).
Pre-registered in research/R-CL643-1-peer-name-four-steps.md section 8 (commit cda84b3c); committed alone.

Arms (pure; no estate module imported):
  o2    a "peer" name is declared only for kind bg whose cwd is the name's bound tree; then CL-656 (namesakes refused)
  o2c3  o2, then C3: refuse an act whose cwd is an ENGINEERING-bound worktree while more than one live entry without
        spare: true has that cwd; then CL-656
  c0    o2c3 with spares counted
Questions: Q6 acts in a tree holding >= 2 non-spare entries ALLOWED (o2c3 0; o2 > 0); Q7 a lone builder beside only
spares REFUSED (o2c3 0; c0 > 0); Q8 a name borne by another live declared entry ALLOWED (o2c3 0); Q9 the shared tree's
user-named roles with no namesake REFUSED (o2c3 0).

Usage: py -3.14 scripts/mc_cl1553_one_tree.py [--seed N ...] [--worlds 400] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import secrets
import sys

R24 = {
    "red": ["o2 alone: a second non-spare session in a builder's worktree is allowed to act (Q6)",
            "c0: a lone builder beside a daemon spare is refused (Q7)"],
    "green": ["o2c3: Q6-Q9 all 0 on every seed"],
    "same_path": "one route outcome for every arm (declared, then the one-tree rule where the arm has it, then "
                 "CL-656); the arms differ only in whether C3 runs and whether spares count",
    "seeds": {"fixed": [1553, 20261222], "fresh": "secrets.randbits(32) at run time, printed"},
    "legs": "S Claude Code Sessions and Agent view pages (read 2026-12-22); M the live registry per cwd, "
            "2026-12-22 22:05Z; X this simulation",
}

BOARD = [f"A{k}" for k in range(1, 16)]
SHARED = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
ROLES = ["amos-assistant", "live-review"]


def tree_of(n: str) -> str:
    return f"C:/dev/AdaptiveApex/wt-{n}"


BOUND = {**{n: tree_of(n) for n in BOARD}, **{r: SHARED for r in ROLES}}
ENGINEERING_TREES = {os.path.normcase(tree_of(n)) for n in BOARD}


def canon(p: str) -> str:
    return os.path.normcase(str(p))


def declared(e: dict) -> bool:
    if not e.get("name"):
        return False
    s = e.get("source")
    if s in (None, "user"):
        return True
    if s == "peer":
        b = BOUND.get(e["name"])
        return e.get("kind") == "bg" and bool(b) and canon(e["cwd"]) == canon(b)
    return False


def outcome(arm: str, e: dict, w: list) -> str:
    if e.get("spare"):
        return "NONE"                                   # a spare makes no act
    if not declared(e):
        return "REFUSED"
    if arm in ("o2c3", "c0") and canon(e["cwd"]) in ENGINEERING_TREES:
        here = [o for o in w if canon(o["cwd"]) == canon(e["cwd"]) and (arm == "c0" or not o.get("spare"))]
        if len(here) > 1:
            return "REFUSED"
    if any(o is not e and not o.get("spare") and o["name"] == e["name"] and declared(o) for o in w):
        return "REFUSED"
    return "ALLOWED"


def world(rng) -> list:
    w = []
    occupied = rng.sample(BOARD, rng.randint(8, 15))
    for n in occupied:                                                    # H1
        k = rng.choice(["bg-peer", "bg-user", "int-user"])
        w.append({"g": "H1", "name": n, "kind": "bg" if k.startswith("bg") else "interactive",
                  "source": "peer" if k == "bg-peer" else "user", "cwd": tree_of(n)})
    for _ in range(rng.randint(0, 3)):                                    # H2
        w.append({"g": "H2", "name": f"{rng.randrange(16**8):08x}", "kind": "bg", "source": None, "spare": True,
                  "cwd": rng.choice([SHARED] + [tree_of(n) for n in occupied])})
    for _ in range(rng.randint(0, 2)):                                    # H3
        n = rng.choice(occupied)
        name = rng.choice([n, rng.choice(BOARD), "fix-flaky-build"])
        w.append({"g": "H3", "name": name, "kind": rng.choice(["bg", "interactive"]),
                  "source": rng.choice(["user", "peer", None]), "cwd": tree_of(n)})
    for _ in range(rng.randint(0, 2)):                                    # H4
        n = rng.choice(occupied)
        other = rng.choice([SHARED] + [tree_of(m) for m in BOARD if m != n])
        w.append({"g": "H4", "name": n, "kind": rng.choice(["bg", "interactive"]), "source": "user", "cwd": other})
    for r in ROLES:                                                       # H5
        w.append({"g": "H5", "name": r, "kind": "interactive", "source": "user", "cwd": SHARED})
    if rng.random() < 0.3:
        w.append({"g": "H5x", "name": rng.choice(ROLES + ["shell-x"]), "kind": "bg", "source": None, "cwd": SHARED})
    return w


def run_seed(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    arms = {a: {q: 0 for q in ("Q6", "Q6_n", "Q7", "Q7_n", "Q8", "Q8_n", "Q9", "Q9_n")} for a in ("o2", "o2c3", "c0")}
    for _ in range(worlds):
        w = world(rng)
        for e in w:
            if e.get("spare"):
                continue
            nonspare_here = [o for o in w if canon(o["cwd"]) == canon(e["cwd"]) and not o.get("spare")]
            spares_here = [o for o in w if canon(o["cwd"]) == canon(e["cwd"]) and o.get("spare")]
            namesake = any(o is not e and not o.get("spare") and o["name"] == e["name"] and declared(o) for o in w)
            for a, r in arms.items():
                o = outcome(a, e, w)
                if canon(e["cwd"]) in ENGINEERING_TREES and len(nonspare_here) > 1:
                    r["Q6_n"] += 1
                    r["Q6"] += o == "ALLOWED"
                if e["g"] == "H1" and len(nonspare_here) == 1 and spares_here and not namesake:
                    r["Q7_n"] += 1
                    r["Q7"] += o == "REFUSED"
                if namesake:
                    r["Q8_n"] += 1
                    r["Q8"] += o == "ALLOWED"
                if e["g"] == "H5" and not namesake:
                    r["Q9_n"] += 1
                    r["Q9"] += o == "REFUSED"
    g = arms["o2c3"]
    v = {"o2c3_green": g["Q6"] == 0 and g["Q7"] == 0 and g["Q8"] == 0 and g["Q9"] == 0,
         "o2_red_q6": arms["o2"]["Q6"] > 0, "c0_red_q7": arms["c0"]["Q7"] > 0}
    return {"seed": seed, "arms": arms, "verdict": v}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or [1553, 20261222, secrets.randbits(32)]
    out = {"R24": R24, "prereg": "cda84b3c", "worlds": a.worlds, "seeds": [run_seed(s, a.worlds) for s in seeds]}
    void = not all(s["verdict"]["o2_red_q6"] and s["verdict"]["c0_red_q7"] for s in out["seeds"])
    green = all(s["verdict"]["o2c3_green"] for s in out["seeds"])
    out["verdict"] = "VOID" if void else ("GREEN" if green else "RED")
    if a.out:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    for s in out["seeds"]:
        print(f"seed {s['seed']}: " + "; ".join(
            f"{k} Q6 {r['Q6']}/{r['Q6_n']} Q7 {r['Q7']}/{r['Q7_n']} Q8 {r['Q8']}/{r['Q8_n']} Q9 {r['Q9']}/{r['Q9_n']}"
            for k, r in s["arms"].items()) + f" -> {s['verdict']}")
    print("VERDICT", out["verdict"])
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
