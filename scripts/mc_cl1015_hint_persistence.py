"""MC gate for F233 / CL-1015: how should an earlier close's turn (a HINT) be re-proved, so that a red which went
green and red again is not blamed on the old turn, without giving back CL-878's saving on the common case?

THE QUESTION. `red_cause.find_turn` (CL-878) accepts a hint k once its pair (k-1 green, k red) reproduces twice. It
probes nothing between k and the head. Measured (research/R-CL987-CL1015-turn-persistence.md, "Measured"): 11 hinted
causes on the record, 21 to 907 states between hint and head, none probed; F122 -264 re-proved state 792 (vault
a2502085) for a red the I30 drift of 2026-11-29..12-01 caused, after the 792 drift had been cleared.

ARMS, on ONE world per draw (common random numbers: each arm re-seeds the flake stream identically):
  B    bisection, no hint (the shipped find_turn with hint=None)
  T    TODAY: the shipped find_turn with the hint (CL-878)
  S    the hint NARROWS bisection: probe hint-1; green -> bisect (hint-1, n] and confirm the pair; else plain B
  P1   T, then one persistence probe at the midpoint of (hint, n); green -> bisect from it to n; red -> the hint
  P2   T, then two persistence probes at the thirds of (hint, n), nearest the head first; any green -> bisect from
       the highest green to n; all red -> the hint
  G    T, then GALLOP back from the head: probe n-1, n-2, n-4, n-8, ... while above the hint; the first green g
       sends bisection over (g, the last red probed]; all red down to the hint -> the hint (exponential search,
       Bentley and Yao 1976: the probes are densest where the newest turn would be)
  SHIP (only with --shipped, after the build) the shipped find_turn with the hint, which must equal the chosen arm

WORLDS. States 0..n, state 0 green and state n red; each probe reads the true colour flipped with prob. `flake`.
  W1  one turn k uniform in 1..n (CL-878's world); the hint is CORRECT (k), WRONG (uniform, != k) or NEAR (k+-1)
  W2  RE-TURN: k1 < f < k2 <= n, red on [k1, f) and [k2, n], green elsewhere; the hint is k1 (a real past turn,
      proved by an earlier close). The truth is k2, the turn of TODAY's red. k1 uniform in 1..n-2, f uniform in
      k1+1..n-1, k2 uniform in f+1..n (chosen a priori: the record gives one such history, F122's, too few to fit)
  W2R RECENT RE-TURN: as W2, but k2 uniform in the window's last tenth, n - ceil(n/10) + 1..n; k1 uniform in
      1..n - ceil(n/10) - 1; f uniform in k1+1..k2-1 (chosen a priori from F122's one history: its I30 red was
      written in the last 3 of about 14 days of the window)
A returned turn is WRONG when it is not the truth (k on W1, k2 on W2 and W2R). UNKNOWN/ENV is not wrong (it names nothing).

PRE-REGISTERED (the note's "Pre-registration", committed with this file before any scored run):
  C1  the PLANT: T's wrong rate on W2 at flake 0 is 1.0 in every n (today always names k1).
  C2  an arm FIXES CL-1015 when its wrong rate on W2 AND on W2R <= B's on the same world + 2 combined SE + 0.005,
      in every (n, flake).
  C3  an arm does not move CL-878's guarantees (must NOT move): in every W1 cell (n, flake, hint kind) its wrong
      rate <= B's + 2 combined SE + 0.005, and on WRONG and NEAR hints its max probes <= B's max + HINT_PROBES + 2
      (CL-878's H3 with the persistence probes' room).
  C4  an arm keeps CL-878's saving: on W1 with a CORRECT hint at flake 0, mean probes <= 0.6 x B's at every n >= 200.
  SELECTION: the arm built is the cheapest (mean probes on W1 CORRECT, flake 0, summed over n) among S, P1, P2, G that
  pass C2, C3 and C4. If none passes C4, the cheapest passing C2 and C3 is built and C4's loss is reported as the
  finding (a cost CL-878 had counted as saved). If none passes C2 and C3, nothing is built and the row goes back.
  C5  (--shipped only) the shipped find_turn's returns equal the chosen arm's on every world of every cell.

*(Dated note, 2026-12-02, session A5, after the build: T read the SHIPPED find_turn, so once S shipped, T was S and C1
failed by construction on the shipped run (run 3, every seed: C1 FAIL, C5 PASS). T is now `arm_T`, a frozen copy of
the hinted branch at 347b573d, which is what runs 1 and 2 scored as T. No criterion, world, seed or arm's rule moved;
the fix is committed alone.)*

Run: py -3.14 scripts/mc_cl1015_hint_persistence.py [--seed N ...] [--shipped ARM] [--write PATH]
Exit 0 when C1 holds and an arm is selected (and C5 holds with --shipped); 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import red_cause as RC  # noqa: E402

R24 = {
    "red": [
        "C1: TODAY's find_turn (T) given a real past turn as its hint, on a re-turn world (red, green, red) at "
        "flake 0, names the past turn in every world: wrong rate 1.0.",
    ],
    "green": [
        "C2 to C4: the selected arm is no worse than plain bisection on re-turn worlds, does not move CL-878's "
        "W1 guarantees, and keeps its saving where it can; C5 the shipped find_turn equals it world for world.",
    ],
    "same_path": (
        "One world per draw (turns and per-probe flake draws fixed by the seed); every arm reads the same red_at, "
        "and B, T and SHIP are the SHIPPED red_cause.find_turn."),
    "seeds": {
        "fixed": [987, 1015],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: Window sizes in states. DERIVED FROM DATA: the record's located windows run 18 to 916 commits (CL-878 note) and
#: the hinted causes' heads 397 to 1,699 (this row's measurement); 50, 200, 600 and 1,200 span both.
SIZES = (50, 200, 600, 1200)
#: Flake rates. Chosen a priori to match CL-878's and CL-599's gates (0, 0.02, 0.10).
FLAKES = (0.0, 0.02, 0.10)
#: Worlds per cell. Chosen a priori: 2,000 gives a standard error under 0.011 on any rate.
WORLDS = 2000
ARMS = ("S", "P1", "P2", "G")


class Probe:
    """red_at(i) over a world's true colours, each read flipped with prob. `flake` from a seeded stream."""

    def __init__(self, colour, flake, seed):
        self.colour, self.flake, self.rng, self.n = colour, flake, random.Random(seed), 0

    def __call__(self, i):
        self.n += 1
        c = self.colour(i)
        return (not c) if self.rng.random() < self.flake else c


def _bisect(lo, hi, probe, probes):
    """Plain bisection between a green lo and a red hi, then the confirming pair (find_turn's own tail)."""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r = probe(mid)
        probes.append(mid)
        if r is None:
            return None
        lo, hi = (lo, mid) if r else (mid, hi)
    if probe(lo) is not False or probe(hi) is not True:
        return None
    return hi


def arm_S(n, hint, probe):
    """Head, start, then probe hint-1: green narrows bisection to (hint-1, n]; else plain bisection."""
    pr = []
    if probe(n) is not True:
        return None
    if probe(0) is not False:
        return None
    if 1 <= hint <= n and probe(hint - 1) is False:
        return _bisect(hint - 1, n, probe, pr)
    return _bisect(0, n, probe, pr)


def arm_P(n, hint, probe, m):
    """TODAY's hint pair (twice), then m persistence probes in (hint, n), highest first; a green one sends
    bisection from it to the head."""
    if probe(n) is not True or probe(0) is not False:
        return None
    if not (1 <= hint <= n):
        return _bisect(0, n, probe, [])
    if not (probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False and probe(hint) is True):
        return _bisect(0, n, probe, [])
    gap = n - hint
    pts = sorted({hint + round(j * gap / (m + 1)) for j in range(1, m + 1)} - {hint, n}, reverse=True)
    for s in pts:
        if probe(s) is False:
            return _bisect(s, n, probe, [])
    return hint


def arm_G(n, hint, probe):
    """TODAY's hint pair (twice), then gallop back from the head toward the hint."""
    if probe(n) is not True or probe(0) is not False:
        return None
    if not (1 <= hint <= n):
        return _bisect(0, n, probe, [])
    if not (probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False and probe(hint) is True):
        return _bisect(0, n, probe, [])
    red, step = n, 1
    while n - step > hint:
        s = n - step
        r = probe(s)
        if r is None:
            return None
        if r is False:
            return _bisect(s, red, probe, [])
        red, step = s, step * 2
    return hint


def arm_T(n, hint, probe):
    """CL-878's hinted branch as it stood before this row's build (red_cause at 347b573d), frozen here so that C1
    stays a plant on TODAY's rule after the build ships S. Without a budget, as every arm here runs."""
    if probe(n) is not True or probe(0) is not False:
        return None
    if 1 <= hint <= n and probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False \
            and probe(hint) is True:
        return hint
    return _bisect(0, n, probe, [])


def run_shipped(n, hint, probe):
    r = RC.find_turn(n, probe, max_probes=10 ** 6, hint=hint)
    return r.get("turn")


def colour_w1(k):
    return lambda i: i >= k


def colour_w2(k1, f, k2):
    return lambda i: (k1 <= i < f) or i >= k2


def cell(n, flake, rng, worlds, ship=None):
    """Every arm on the same worlds. Returns {world kind: {arm: [(wrong, probes)]}}."""
    out = {}
    kinds = ("W1_CORRECT", "W1_WRONG", "W1_NEAR", "W2", "W2R")
    for kind in kinds:
        res = {a: [] for a in ("B", "T") + ARMS + (("SHIP",) if ship else ())}
        for _ in range(worlds):
            if kind == "W2":
                k1 = rng.randint(1, n - 2)
                f = rng.randint(k1 + 1, n - 1)
                k2 = rng.randint(f + 1, n)
                colour, truth, hint = colour_w2(k1, f, k2), k2, k1
            elif kind == "W2R":
                tenth = math.ceil(n / 10)
                k2 = rng.randint(n - tenth + 1, n)
                k1 = rng.randint(1, n - tenth - 1)
                f = rng.randint(k1 + 1, k2 - 1)
                colour, truth, hint = colour_w2(k1, f, k2), k2, k1
            else:
                k = rng.randint(1, n)
                colour, truth = colour_w1(k), k
                if kind == "W1_CORRECT":
                    hint = k
                elif kind == "W1_WRONG":
                    hint = rng.randint(1, n - 1)
                    hint = hint + 1 if hint >= k else hint      # uniform over 1..n without k
                else:
                    hint = min(n, max(1, k + rng.choice((-1, 1))))
            seed = rng.getrandbits(64)
            for a in res:
                p = Probe(colour, flake, seed)
                if a == "B":
                    t = RC.find_turn(n, p, max_probes=10 ** 6).get("turn")
                elif a == "T":
                    t = arm_T(n, hint, p)
                elif a == "SHIP":
                    t = run_shipped(n, hint, p)
                elif a == "S":
                    t = arm_S(n, hint, p)
                elif a == "G":
                    t = arm_G(n, hint, p)
                else:
                    t = arm_P(n, hint, p, 1 if a == "P1" else 2)
                res[a].append((t is not None and t != truth, p.n, t))
        out[kind] = res
    return out


def rate(xs):
    w = sum(1 for x in xs if x[0])
    r = w / len(xs)
    return r, math.sqrt(max(r * (1 - r), 1e-12) / len(xs))


def run(seed, worlds=WORLDS, ship=None):
    rng = random.Random(seed)
    table, checks = {}, {"C1": True, "C5": True}
    passes = {a: {"C2": True, "C3": True, "C4": True} for a in ARMS}
    cost = {a: 0.0 for a in ARMS}
    for n in SIZES:
        for flake in FLAKES:
            c = cell(n, flake, rng, worlds, ship)
            key = f"n={n} flake={flake}"
            table[key] = {}
            for kind, res in c.items():
                row = {}
                for a, xs in res.items():
                    r, se = rate(xs)
                    row[a] = {"wrong": round(r, 4), "se": round(se, 4),
                              "mean_probes": round(sum(x[1] for x in xs) / len(xs), 2),
                              "max_probes": max(x[1] for x in xs)}
                table[key][kind] = row
                b = row["B"]
                for a in ARMS:
                    ok = row[a]["wrong"] <= b["wrong"] + 2 * math.hypot(row[a]["se"], b["se"]) + 0.005
                    if kind in ("W2", "W2R") and not ok:
                        passes[a]["C2"] = False
                    if kind.startswith("W1") and not ok:
                        passes[a]["C3"] = False
                    if kind in ("W1_WRONG", "W1_NEAR") and \
                            row[a]["max_probes"] > b["max_probes"] + RC.HINT_PROBES + 2:
                        passes[a]["C3"] = False
                    if kind == "W1_CORRECT" and flake == 0.0:
                        cost[a] += row[a]["mean_probes"]
                        if n >= 200 and row[a]["mean_probes"] > 0.6 * b["mean_probes"]:
                            passes[a]["C4"] = False
                if kind == "W2" and flake == 0.0 and row["T"]["wrong"] != 1.0:
                    checks["C1"] = False
                if ship:
                    same = all(x[2] == y[2] for x, y in zip(res["SHIP"], res[ship]))
                    if not same:
                        checks["C5"] = False
    full = [a for a in ARMS if all(passes[a].values())]
    part = [a for a in ARMS if passes[a]["C2"] and passes[a]["C3"]]
    chosen = (min(full, key=lambda a: (cost[a], a)) if full else
              min(part, key=lambda a: (cost[a], a)) if part else None)
    return {"seed": seed, "checks": checks, "passes": passes, "cost_w1_correct_flake0": cost,
            "chosen": chosen, "c4_lost": bool(chosen and not full), "table": table}


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--shipped", choices=ARMS)
    ap.add_argument("--write")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    runs = [run(s, a.worlds, a.shipped) for s in seeds]
    ok = True
    for r in runs:
        print(f"seed {r['seed']}: C1 {'PASS' if r['checks']['C1'] else 'FAIL'}; passes {r['passes']}; "
              f"cost {r['cost_w1_correct_flake0']}; chosen {r['chosen']}"
              + (f"; C4 LOST" if r["c4_lost"] else "")
              + (f"; C5 {'PASS' if r['checks']['C5'] else 'FAIL'}" if a.shipped else ""))
        for key, kinds in r["table"].items():
            w2, w2r = kinds["W2"], kinds["W2R"]
            print(f"   {key} W2 wrong: " + ", ".join(f"{x} {w2[x]['wrong']}" for x in w2)
                  + " | W2R wrong: " + ", ".join(f"{x} {w2r[x]['wrong']}" for x in w2r)
                  + " | W1_CORRECT probes: " + ", ".join(f"{x} {kinds['W1_CORRECT'][x]['mean_probes']}"
                                                          for x in kinds["W1_CORRECT"]))
        ok &= r["checks"]["C1"] and r["chosen"] is not None and (not a.shipped or r["checks"]["C5"])
    chosen = {r["chosen"] for r in runs}
    if len(chosen) != 1:
        print(f"the seeds disagree on the arm: {chosen}")
        ok = False
    print("VERDICT:", "GREEN" if ok else "RED")
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        GR.write_record(json.dumps({"r24": R24, "runs": runs}, indent=1), a.write)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
