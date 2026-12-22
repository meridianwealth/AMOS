r"""R-CL1558-1: is a registry entry with no recorded nameSource a declared name? Pre-registered in
research/R-CL1558-1-no-source-four-steps.md section 4 (commit 12fdd9ff); committed alone.

Arms (pure, no estate module imported): n0 source-less is declared; n1 source-less is generated; n0p n0, but a
source-less entry bearing a board name is declared only in that name's bound tree. Route: declared, then CL-656.
Q1 J1 (backgrounded declared, no source) acts REFUSED: n0p 0, n1 > 0. Q2 J2 (source-less generated board name
outside its bound tree) acts ALLOWED: n0p 0, n0 > 0. Q3 J3 acts ALLOWED: reported.

Usage: py -3.14 scripts/mc_cl1558_no_source.py [--seed N ...] [--worlds 400] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import secrets
import sys

R24 = {
    "red": ["n1: amos-assistant or a builder moved to the background (no recorded source) is refused (Q1)",
            "n0: a source-less name equal to a board name outside its bound tree is allowed (Q2)"],
    "green": ["n0p: Q1 and Q2 both 0 on every seed"],
    "same_path": "one route outcome for every arm (declared, then CL-656); the arms differ only in how an entry "
                 "with no recorded source is read",
    "seeds": {"fixed": [1558, 20261222], "fresh": "secrets.randbits(32) at run time, printed"},
    "legs": "S Claude Code Sessions and Agent view pages (raw, 2026-12-22); M the live registry and job records, "
            "2026-12-22 23:00Z; X this simulation",
}

BOARD = [f"A{k}" for k in range(1, 16)]
ROLES = ["amos-assistant", "live-review"]
SHARED = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"


def tree_of(n):
    return f"C:/dev/AdaptiveApex/wt-{n}"


BOUND = {n: tree_of(n) for n in BOARD}


def declared(arm, e):
    if e.get("spare") or not e.get("name"):
        return False
    s = e.get("source")
    if s == "user":
        return True
    if s is None:
        if arm == "n1":
            return False
        if arm == "n0p" and e["name"] in BOUND:
            return os.path.normcase(e["cwd"]) == os.path.normcase(BOUND[e["name"]])
        return True
    return False


def outcome(arm, e, w):
    if not declared(arm, e):
        return "REFUSED"
    if any(o is not e and not o.get("spare") and o["name"] == e["name"] and declared(arm, o) for o in w):
        return "REFUSED"
    return "ALLOWED"


def world(rng):
    w, occ = [], rng.sample(BOARD, rng.randint(8, 15))
    for n in occ:                                                          # J4 or J1 (a builder backgrounded)
        if rng.random() < 0.3:
            w.append({"g": "J1", "name": n, "source": None, "cwd": tree_of(n)})
        else:
            w.append({"g": "J4", "name": n, "source": "user", "cwd": tree_of(n)})
    for r in ROLES:                                                        # the roles, at times backgrounded
        backgrounded = rng.random() < 0.3
        w.append({"g": "J1" if backgrounded else "J4", "name": r,
                  "source": None if backgrounded else "user", "cwd": SHARED})
    free = [n for n in BOARD if n not in occ]
    for _ in range(rng.randint(0, 2)):                                     # J2
        n = rng.choice(free or BOARD)
        w.append({"g": "J2", "name": n, "source": None,
                  "cwd": rng.choice([SHARED] + [tree_of(m) for m in BOARD if m != n])})
    for _ in range(rng.randint(0, 3)):                                     # J3
        w.append({"g": "J3", "name": rng.choice(["fix-flaky-build", f"wt-A3-{rng.randrange(256):02x}"]),
                  "source": None, "cwd": rng.choice([SHARED] + [tree_of(m) for m in occ])})
    for _ in range(rng.randint(0, 3)):                                     # J5
        w.append({"g": "J5", "name": f"{rng.randrange(16**8):08x}", "source": None, "spare": True,
                  "cwd": rng.choice([SHARED] + [tree_of(m) for m in occ])})
    return w


def run_seed(seed, worlds):
    rng = random.Random(seed)
    res = {a: {"Q1": 0, "Q1_n": 0, "Q2": 0, "Q2_n": 0, "Q3": 0, "Q3_n": 0} for a in ("n0", "n1", "n0p")}
    for _ in range(worlds):
        w = world(rng)
        for e in w:
            if e.get("spare"):
                continue
            for a, r in res.items():
                o = outcome(a, e, w)
                if e["g"] == "J1" and not any(x is not e and x["name"] == e["name"] for x in w):
                    r["Q1_n"] += 1
                    r["Q1"] += o == "REFUSED"
                if e["g"] == "J2":
                    r["Q2_n"] += 1
                    r["Q2"] += o == "ALLOWED"
                if e["g"] == "J3":
                    r["Q3_n"] += 1
                    r["Q3"] += o == "ALLOWED"
    v = {"n0p_green": res["n0p"]["Q1"] == 0 and res["n0p"]["Q2"] == 0,
         "n1_red_q1": res["n1"]["Q1"] > 0, "n0_red_q2": res["n0"]["Q2"] > 0}
    return {"seed": seed, "arms": res, "verdict": v}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or [1558, 20261222, secrets.randbits(32)]
    out = {"R24": R24, "prereg": "12fdd9ff", "worlds": a.worlds, "seeds": [run_seed(s, a.worlds) for s in seeds]}
    void = not all(s["verdict"]["n1_red_q1"] and s["verdict"]["n0_red_q2"] for s in out["seeds"])
    out["verdict"] = "VOID" if void else ("GREEN" if all(s["verdict"]["n0p_green"] for s in out["seeds"]) else "RED")
    if a.out:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    for s in out["seeds"]:
        print(f"seed {s['seed']}: " + "; ".join(
            f"{k} Q1 {r['Q1']}/{r['Q1_n']} Q2 {r['Q2']}/{r['Q2_n']} Q3 {r['Q3']}/{r['Q3_n']}"
            for k, r in s["arms"].items()) + f" -> {s['verdict']}")
    print("VERDICT", out["verdict"])
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
