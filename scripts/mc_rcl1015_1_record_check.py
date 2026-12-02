"""MC gate for R-CL1015-1 (F233 / CL-1015): does a STORED-RECORD check (drop an earlier close's turn when the suite's
own record shows the node GREEN after it, then search the states after the hint) fix the re-turn blame without
giving back CL-878's saving where the record is silent?

Pre-registered in research/R-CL1015-1-hint-four-steps.md, section 4 (Step 4a, commit 22832726), before this file.
Worlds and arms B, T, S come from scripts/mc_cl1015_hint_persistence.py (imported, unchanged). New here:

  RECORD  every state after the hint is observed by one suite run with probability q; an observed green state reads
          GREEN; an observed red state reads GREEN with probability fg (a false green). Drawn from its own seeded
          stream, so every arm sees the same record.
  R       the record shows any GREEN after the hint -> S (bisection over the states after the hint); else T.
  SHIP    (--shipped, after the build) red_cause.find_turn(n, probe, hint=h, hint_stale=<record shows GREEN>).

q in {0, 0.016, 0.05}: 0.016 DERIVED FROM DATA (F122's node, 24 clean whole-file runs over a 1,699-state window).
fg in {0, 0.02}: chosen a priori, the gates' flake level. n in {200, 600, 1200}; flake in {0, 0.10}; 2,000 worlds.

CRITERIA (verbatim from the pre-registration):
  D1  T's wrong rate on W2 at flake 0 is 1.0 at every n (the plant).
  D2  at q = 0.05, R's wrong rate on W2 and on W2R <= S's + 2 combined SE + 0.005 in every (n, flake, fg); and at
      q = 0.016, R's wrong rate on W2R <= 0.5 x T's at flake 0, every n.
  D3  on every W1 cell (all q, fg, hint kinds), R's wrong rate <= B's + 2 combined SE + 0.005.
  D4  at q = 0 and fg = 0, R's returns and probe counts equal T's on every world; on W1 CORRECT at fg = 0, every q,
      flake 0, R's mean probes <= 0.6 x B's at n >= 200.
  D5  (--shipped) SHIP equals R on every world of every cell.

*(Dated note, 2026-12-02, session A5, after R-CL1015-1 was RULED in addendum 1527: the print kept only the first
10 reasons per seed and the record the first 40, so a seed's D3 reason could be cut, and the ruling accepts D3 only
in q = 0 cells. Every D3 reason is now printed and kept. Print only: no criterion, world, seed or arm moved.)*

Run: py -3.14 scripts/mc_rcl1015_1_record_check.py [--seed N ...] [--worlds N] [--shipped] [--write PATH]
Exit 0 when D1-D4 hold on every seed (and D5 with --shipped); 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_cl1015_hint_persistence as G  # noqa: E402
from adaptive_apex.governance import red_cause as RC  # noqa: E402

R24 = {
    "red": [
        "D1: TODAY's hint (T) on a re-turn world at flake 0 names the old turn in every world.",
    ],
    "green": [
        "D2-D4: R fixes the re-turn where the record sees a green, is never worse than bisection on single-turn "
        "worlds, and equals T exactly where the record is silent; D5 the shipped find_turn equals R.",
    ],
    "same_path": (
        "One world per draw (turns, per-probe flake draws and the record's readings fixed by the seed); B, T and S "
        "are the earlier gate's arms; SHIP is the shipped red_cause.find_turn."),
    "seeds": {
        "fixed": [1015, 10151],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

SIZES = (200, 600, 1200)
FLAKES = (0.0, 0.10)
QS = (0.0, 0.016, 0.05)
FGS = (0.0, 0.02)
WORLDS = 2000
KINDS = ("W1_CORRECT", "W1_WRONG", "W1_NEAR", "W2", "W2R")


def draw_world(kind, n, rng):
    if kind == "W2":
        k1 = rng.randint(1, n - 2)
        f = rng.randint(k1 + 1, n - 1)
        k2 = rng.randint(f + 1, n)
        return G.colour_w2(k1, f, k2), k2, k1
    if kind == "W2R":
        tenth = math.ceil(n / 10)
        k2 = rng.randint(n - tenth + 1, n)
        k1 = rng.randint(1, n - tenth - 1)
        f = rng.randint(k1 + 1, k2 - 1)
        return G.colour_w2(k1, f, k2), k2, k1
    k = rng.randint(1, n)
    if kind == "W1_CORRECT":
        h = k
    elif kind == "W1_WRONG":
        h = rng.randint(1, n - 1)
        h = h + 1 if h >= k else h
    else:
        h = min(n, max(1, k + rng.choice((-1, 1))))
    return G.colour_w1(k), k, h


def record_stale(colour, n, hint, q, fg, rng):
    """Does the record show any GREEN after the hint? One draw per state in (hint, n]."""
    stale = False
    for s in range(hint + 1, n + 1):
        if rng.random() < q:
            if not colour(s) or rng.random() < fg:
                stale = True
    return stale


def run(seed, worlds=WORLDS, shipped=False):
    rng = random.Random(seed)
    checks = {"D1": True, "D2": True, "D3": True, "D4": True, "D5": True}
    why = []
    table = {}
    for n in SIZES:
        for flake in FLAKES:
            for q in QS:
                for fg in FGS:
                    key = f"n={n} flake={flake} q={q} fg={fg}"
                    table[key] = {}
                    for kind in KINDS:
                        res = {a: [] for a in ("B", "T", "S", "R") + (("SHIP",) if shipped else ())}
                        for _ in range(worlds):
                            colour, truth, hint = draw_world(kind, n, rng)
                            stale = record_stale(colour, n, hint, q, fg, random.Random(rng.getrandbits(64)))
                            seed_w = rng.getrandbits(64)
                            for a in res:
                                p = G.Probe(colour, flake, seed_w)
                                if a == "B":
                                    t = RC.find_turn(n, p, max_probes=10 ** 6).get("turn")
                                elif a == "T":
                                    t = G.arm_T(n, hint, p)
                                elif a == "S":
                                    t = G.arm_S(n, hint, p)
                                elif a == "R":
                                    t = G.arm_S(n, hint, p) if stale else G.arm_T(n, hint, p)
                                else:
                                    t = RC.find_turn(n, p, max_probes=10 ** 6, hint=hint,
                                                     hint_stale=stale).get("turn")
                                res[a].append((t is not None and t != truth, p.n, t))
                        row = {}
                        for a, xs in res.items():
                            r, se = G.rate(xs)
                            row[a] = {"wrong": round(r, 4), "se": round(se, 4),
                                      "mean_probes": round(sum(x[1] for x in xs) / len(xs), 2)}
                        table[key][kind] = row

                        def le(a, b, extra=0.005):
                            return row[a]["wrong"] <= row[b]["wrong"] + 2 * math.hypot(row[a]["se"], row[b]["se"]) + extra

                        if kind == "W2" and flake == 0.0 and row["T"]["wrong"] != 1.0:
                            checks["D1"] = False
                            why.append(f"D1 {key}")
                        if kind in ("W2", "W2R") and q == 0.05 and not le("R", "S"):
                            checks["D2"] = False
                            why.append(f"D2a {key} {kind}")
                        if kind == "W2R" and q == 0.016 and flake == 0.0 and \
                                row["R"]["wrong"] > 0.5 * row["T"]["wrong"]:
                            checks["D2"] = False
                            why.append(f"D2b {key}")
                        if kind.startswith("W1") and not le("R", "B"):
                            checks["D3"] = False
                            why.append(f"D3 {key} {kind}")
                        if q == 0.0 and fg == 0.0 and any(x[1:] != y[1:] for x, y in zip(res["R"], res["T"])):
                            checks["D4"] = False
                            why.append(f"D4a {key} {kind}")
                        if kind == "W1_CORRECT" and fg == 0.0 and flake == 0.0 and \
                                row["R"]["mean_probes"] > 0.6 * row["B"]["mean_probes"]:
                            checks["D4"] = False
                            why.append(f"D4b {key}")
                        if shipped and any(x[2] != y[2] for x, y in zip(res["SHIP"], res["R"])):
                            checks["D5"] = False
                            why.append(f"D5 {key} {kind}")
    # every D3 reason is kept (R-CL1015-1 accepts D3 only in q = 0 cells, so each must be readable)
    return {"seed": seed, "checks": checks, "why": why[:40] + [w for w in why[40:] if w.startswith("D3 ")],
            "table": table}


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--shipped", action="store_true")
    ap.add_argument("--write")
    a = ap.parse_args(argv)
    runs = [run(s, a.worlds, a.shipped) for s in (a.seed or R24["seeds"]["fixed"])]
    ok = True
    for r in runs:
        keys = ("D1", "D2", "D3", "D4") + (("D5",) if a.shipped else ())
        print(f"seed {r['seed']}: " + ", ".join(f"{k} {'PASS' if r['checks'][k] else 'FAIL'}" for k in keys))
        for w in r["why"][:10] + [w for w in r["why"][10:] if w.startswith("D3 ")]:
            print("   ", w)
        for key, kinds in r["table"].items():
            if "flake=0.0" in key and "fg=0.0" in key:
                print(f"   {key}: W2R wrong " + ", ".join(f"{x} {kinds['W2R'][x]['wrong']}" for x in kinds["W2R"])
                      + " | W1_CORRECT probes " + ", ".join(f"{x} {kinds['W1_CORRECT'][x]['mean_probes']}"
                                                          for x in kinds["W1_CORRECT"]))
        ok &= all(r["checks"][k] for k in keys)
    print("VERDICT:", "GREEN" if ok else "RED")
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        GR.write_record(json.dumps({"r24": R24, "runs": runs}, indent=1), a.write)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
