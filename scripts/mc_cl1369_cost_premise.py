"""Gate for R-CL1369-1 (F316 / CL-1369, session A15): does a premise detector run at an OPEN END catch the
change that made the cost guard's premise false (an ACCOUNT RECORD, not a schedule), stay quiet where the two cost
sources agree or a disagreement is declared exactly, and refuse to let a declaration outlive its figures?

Pre-registered in research/R-CL1369-cost-guard-premise-four-steps.md section 4 (commit 5bf5e7b5) BEFORE this file
existed. Enumerated worlds, a model resolution `round_trip = 2 x fee + conversion`, no clock, no I/O. The
classification and declaration logic below is carried here and moved unchanged into the library by the build.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
from typing import Dict, List, Optional, Tuple

R24 = {"plants": ["P-CL1369", "P-STALE", "P-UNPRICED"],
       "twin": "T-AGREE",
       "red": ["P-CL1369: the real history (schedule 40 -> 80, scalar 160, account record +20 on 2026-10-26); A0, A1 and "
               "A2 must MISS commit 3 and A3 must fire at it",
               "P-STALE: a 160/180 declaration then a schedule to 90; A3 must fire (STALE and DISAGREE)",
               "P-UNPRICED: a routable pair with no schedule and no declaration; A3 must name it UNPRICED"],
       "green": ["T-AGREE: P-CL1369 with a fourth commit moving the scalar to 180; A3 must be quiet after it",
                 "P-UNPRICED declared exactly: A3 must be quiet",
                 "A3 over every enumerated world and twin: M1 = M2 = M3 = M4 = 0"],
       "same_path": "every arm reads the same model resolution over the same enumerated histories; arms differ only in "
                    "the date they resolve at and whether they read declarations",
       "seeds": {"fixed": [1369, 20261225], "fresh": "passed as --seed, distinct from 1369 and 20261225 "
                                                     "(pre-registered at 5bf5e7b5)"}}

FIXED_SEEDS = (1369, 20261225)
OPEN_END = 10 ** 6          # a model day past every dated input (the library uses a date past every record)
D0 = 0
STEP = 60                   # model days between commits
SPAN = 30                   # A4's refusal window after each commit, days

# ------------------------------------------------------------------ mechanism (moved unchanged into the library)
AGREE, DISAGREE, UNPRICED = "AGREE", "DISAGREE", "UNPRICED"


def classify(scalar: float, registry_round_trip: Optional[float]) -> str:
    if registry_round_trip is None:
        return UNPRICED
    return AGREE if abs(float(scalar) - float(registry_round_trip)) < 1e-9 else DISAGREE


def verdicts(rows: List[Tuple[str, str, float, Optional[float]]],
             declared: List[Tuple[str, str, float, Optional[float]]]) -> Dict[str, list]:
    """rows and declarations are (pair, verdict, scalar, registry round trip or None). RED = an undeclared
    DISAGREE or UNPRICED row; STALE = a declaration matching no row exactly."""
    red = [r for r in rows if r[1] != AGREE and r not in declared]
    stale = [d for d in declared if d not in rows]
    return {"red": red, "stale": stale}


# ------------------------------------------------------------------ the model world
class World:
    def __init__(self, f0: float, scalar: float, priced: bool = True):
        self.schedules: List[Tuple[int, float]] = [(D0, f0)] if priced else []
        self.accounts: List[Tuple[int, float]] = []
        self.scalar = float(scalar)

    def copy(self) -> "World":
        w = World(0, self.scalar)
        w.schedules, w.accounts = list(self.schedules), list(self.accounts)
        return w

    def rt(self, t: int) -> Optional[float]:
        fee = [f for d, f in self.schedules if d <= t]
        if not fee:
            return None
        conv = [c for d, c in self.accounts if d <= t]
        return 2 * fee[-1] + (conv[-1] if conv else 0.0)

    def fee_now(self) -> Optional[float]:
        return self.schedules[-1][1] if self.schedules else None

    def conv_now(self) -> float:
        return self.accounts[-1][1] if self.accounts else 0.0


def apply(w: World, change: Tuple[str, float], k: int) -> World:
    w = w.copy()
    kind, v = change
    if kind == "schedule":
        w.schedules.append((D0 + STEP * k, v))
    elif kind == "account":
        w.accounts.append((D0 + STEP * k, v))
    else:
        w.scalar = v
    return w


def is_noop(w: World, change: Tuple[str, float]) -> bool:
    kind, v = change
    return ((kind == "schedule" and w.fee_now() == v) or (kind == "account" and w.conv_now() == v)
            or (kind == "scalar" and w.scalar == v))


CHANGES = ([("schedule", f) for f in (40.0, 80.0, 90.0)] + [("account", c) for c in (0.0, 20.0)]
           + [("scalar", s) for s in (80.0, 160.0, 180.0)])


def rows_of(ws: Dict[str, World]) -> list:
    return [(p, classify(w.scalar, w.rt(OPEN_END)), w.scalar, w.rt(OPEN_END)) for p, w in sorted(ws.items())]


def truth_bad(ws: Dict[str, World], declared: list) -> Tuple[bool, bool]:
    v = verdicts(rows_of(ws), declared)
    return bool(v["red"] or v["stale"]), bool(v["stale"])


def arm_red(arm: str, ws: Dict[str, World], declared: list) -> bool:
    if arm == "A0":
        return any(w.rt(D0) is not None and classify(w.scalar, w.rt(D0)) != AGREE for w in ws.values())
    if arm == "A1":
        return False
    if arm == "A2":
        out = False
        for w in ws.values():
            if not w.schedules:
                continue
            t = max(d for d, _ in w.schedules)
            out |= classify(w.scalar, w.rt(t)) != AGREE
        return out
    if arm == "A3":
        v = verdicts(rows_of(ws), declared)
        return bool(v["red"] or v["stale"])
    raise ValueError(arm)


def refusals(w: World, k: int) -> int:
    start = D0 + STEP * k
    return sum(1 for t in range(start, start + SPAN) if w.rt(t) is not None and classify(w.scalar, w.rt(t)) != AGREE)


def histories():
    for f0 in (40.0, 80.0):
        for seq in itertools.product(CHANGES, repeat=3):
            w, ok = World(f0, 2 * f0), True
            path = [w]
            for k, ch in enumerate(seq, start=1):
                if is_noop(w, ch):
                    ok = False
                    break
                w = apply(w, ch, k)
                path.append(w)
            if ok:
                yield (f0, seq, path)


def score(arm: str, worlds: list) -> Dict[str, int]:
    m = {"M1": 0, "M2": 0, "M3": 0, "M4": 0, "M5": 0, "account_only_misses": 0}
    for f0, seq, path in worlds:
        for twin in ("plain", "declared", "unpriced"):
            declared: list = []
            for k, w in enumerate(path):
                ws = {"PAIR": w}
                if twin == "unpriced":
                    ws["ROUTABLE"] = World(0, w.scalar, priced=False)
                if twin == "declared" and k == 1:
                    declared = [r for r in rows_of(ws) if r[1] != AGREE]
                if k == 0:
                    continue
                bad, stale = truth_bad(ws, declared)
                # A4 refuses on the decision's own day: it is red when any day in its window is refused
                red = (refusals(w, k) > 0) if arm == "A4" else arm_red(arm, ws, declared)
                if bad and not red:
                    m["M1"] += 1
                    if seq[k - 1][0] == "account":
                        m["account_only_misses"] += 1
                if not bad and red:
                    m["M2"] += 1
                if stale and not red:
                    m["M3"] += 1
                if twin == "unpriced" and not red and any(r[1] == UNPRICED and r not in declared for r in rows_of(ws)):
                    m["M4"] += 1
                if arm == "A4" and twin == "plain":
                    m["M5"] += refusals(w, k)
    return m


def plants() -> Dict[str, dict]:
    out = {}
    p = [World(40.0, 80.0)]
    p.append(apply(p[-1], ("schedule", 80.0), 1))
    p.append(apply(p[-1], ("scalar", 160.0), 2))
    p.append(apply(p[-1], ("account", 20.0), 3))
    at3 = {a: arm_red(a, {"PAIR": p[3]}, []) for a in ("A0", "A1", "A2", "A3")}
    out["P-CL1369"] = {"red_at_commit3": at3,
                       "ok": (not at3["A0"]) and (not at3["A1"]) and (not at3["A2"]) and at3["A3"]}
    t = apply(p[3], ("scalar", 180.0), 4)
    out["T-AGREE"] = {"A3_red": arm_red("A3", {"PAIR": t}, []), "ok": not arm_red("A3", {"PAIR": t}, [])}
    decl = [r for r in rows_of({"PAIR": p[3]}) if r[1] != AGREE]
    s = apply(p[3], ("schedule", 90.0), 4)
    v = verdicts(rows_of({"PAIR": s}), decl)
    out["P-STALE"] = {"declared": decl, "stale": v["stale"], "red": v["red"], "ok": bool(v["stale"]) and bool(v["red"])}
    u = {"PAIR": p[2], "ROUTABLE": World(0, 160.0, priced=False)}
    vu = verdicts(rows_of(u), [])
    dec_u = [r for r in rows_of(u) if r[1] == UNPRICED]
    vq = verdicts(rows_of(u), dec_u)
    out["P-UNPRICED"] = {"named": vu["red"], "declared_quiet": not (vq["red"] or vq["stale"]),
                         "ok": any(r[1] == UNPRICED for r in vu["red"]) and not (vq["red"] or vq["stale"])}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print("REFUSED: the fresh seed must differ from the fixed seeds")
        return 2
    base = list(histories())
    out = {"gate": "mc_cl1369_cost_premise", "R24": R24, "histories": len(base), "seeds": {}}
    for seed in FIXED_SEEDS + (a.seed,):
        worlds = base[:]
        random.Random(seed).shuffle(worlds)
        out["seeds"][str(seed)] = {arm: score(arm, worlds) for arm in ("A0", "A1", "A2", "A3", "A4")}
    out["plants"] = plants()
    ra_clean = all(all(s["A3"][k] == 0 for k in ("M1", "M2", "M3", "M4")) for s in out["seeds"].values())
    plants_ok = all(v["ok"] for v in out["plants"].values())
    nonvacuous = all(s["A0"]["M1"] > 0 and s["A2"]["M1"] > 0 for s in out["seeds"].values())
    out["verdict"] = ("ADOPT RA" if ra_clean and plants_ok and nonvacuous
                      else "VACUOUS: DO NOT ADOPT" if not nonvacuous else "DO NOT ADOPT")
    print(json.dumps(out, indent=1, default=str))
    return 0 if out["verdict"] == "ADOPT RA" else 1


if __name__ == "__main__":
    sys.exit(main())
