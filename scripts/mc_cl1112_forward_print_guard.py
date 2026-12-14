"""R-CL1112-1 gate (F18 / CL-1112, CL-1128, session A14, 2026-12-14): the forward print guard against
planted worlds. Pre-registered in research/R-CL1112-1128-forward-print-guard.md section 4 (0d3a098f)
BEFORE this file was committed. Writes no file; prints the record and a verdict. Deterministic per
seed (`random.Random(seed)` only, no clock).

    py -3.14 scripts/mc_cl1112_forward_print_guard.py --seed 1112
    py -3.14 scripts/mc_cl1112_forward_print_guard.py --seed 20261214

Exit 0 when K1-K5 are GREEN and every plant reads RED on its criterion; 1 otherwise.

The rule's figures are the GATE'S OWN copies of the owners' values (config/outlier_policy.yaml k 10,
half_window 25, min_side 12, granularity 2; print_repair.REFUTE 0.5; config/system.yaml outlier_sigma
6.0 and runtime/data_integrity WINDOW 200, MIN_OBSERVATIONS 20): a gate fixed before the build may not
import a module the build edits. The build's test pins the module's figures equal to the policy file.
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

R24 = "R-CL1112-1"

K, HW, MS, GT = 10.0, 25, 12, 2.0
REFUTE = 0.5
SIG, LWIN, LMIN = 6.0, 200, 20

N_BARS, BURN, GAP = 400, 60, 30
VOL = {"equity": 0.015, "fx": 0.005, "crypto": 0.035}
SIZES = (0.10, 0.25, 0.50, 1.00, -0.20, -0.50)
SCORED = tuple(m for m in SIZES if abs(m) >= 0.25)
P_H1 = 0.5
WORLDS = 200
POLICIES = ("O0", "O3", "G", "O2", "O4", "P-NOCAP")
S11_SIZES = (0.10, 0.25, 0.50, 1.00)
S11_BOOKS = 1500
Z95 = 1.959963984540054


def t_draw(rng: random.Random, df: int = 4) -> float:
    z = rng.gauss(0, 1)
    c = sum(rng.gauss(0, 1) ** 2 for _ in range(df))
    return z / math.sqrt(c / df) * math.sqrt((df - 2) / df)


def median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def tick(seq: Sequence[float]) -> float:
    st = [abs(b - a) for a, b in zip(seq, seq[1:]) if b != a]
    return min(st) if st else 0.0


def world(rng: random.Random, klass: str, size: float):
    """(true closes, served closes, {bar: 1h day return} where available, {bar: kind})."""
    vol = VOL[klass]
    logs = [0.0]
    for _ in range(N_BARS - 1):
        logs.append(logs[-1] + vol * t_draw(rng))
    kinds: Dict[int, str] = {}
    used: List[int] = []

    def pick() -> int:
        while True:
            i = rng.randrange(BURN, N_BARS - 5)
            if all(abs(i - u) >= GAP for u in used):
                used.append(i)
                return i
    for _ in range(2):
        i = pick()
        mv = rng.choice((-1, 1)) * rng.uniform(math.log(1.12), math.log(1.30))
        for j in range(i, N_BARS):
            logs[j] += mv
        kinds[i] = "REAL"
    true = [math.exp(x) for x in logs]
    served = list(true)
    for _ in range(2):
        i = pick()
        served[i] = true[i] * (1 + size)
        kinds[i] = "PRINT"
    if rng.random() < 0.25:
        i = pick()
        for j in range(i, i + 3):
            served[j] = true[j] * 1.30
        kinds[i] = "LEVEL"
    h1: Dict[int, float] = {}
    for i in range(1, N_BARS):
        if rng.random() < P_H1:
            h1[i] = math.log(true[i] / true[i - 1]) + rng.gauss(0, vol * 0.1)
    for i, k in kinds.items():               # the common mode: the 1h file shows the bad level too
        if k == "LEVEL" and i in h1:
            h1[i] = math.log(served[i] / served[i - 1])
    return true, served, h1, kinds


def ret_flag(logs_prev: Sequence[float], x: float) -> Optional[bool]:
    rets = [b - a for a, b in zip(logs_prev, logs_prev[1:])][-HW:]
    if len(rets) < MS:
        return None
    med = median(rets)
    sc = sum(abs(v - med) for v in rets) / len(rets)
    if sc <= 0:
        return None
    t = tick(list(logs_prev)[-HW:])
    return abs((x - logs_prev[-1]) - med) > K * sc + (GT * t if t > 0 else 0.0)


def lvl_flag(prev: Sequence[float], x: float) -> Optional[bool]:
    w = list(prev)[-LWIN:]
    if len(w) < LMIN:
        return None
    sd = statistics.pstdev(w)
    return None if sd == 0 else abs(x - statistics.fmean(w)) / sd > SIG


def confirms(h1: Optional[float], jump: float) -> Optional[bool]:
    if h1 is None:
        return None
    return not (abs(h1) < REFUTE * abs(jump) or h1 * jump < 0)


def apply(policy: str, served: Sequence[float], h1: Mapping[int, float]):
    """(marked closes, quarantined bars, bars stepped late). Each bar judged on the past only."""
    out = list(served)
    q: List[int] = []
    late = 0
    if policy == "O0":
        return out, q, late
    slogs = [math.log(p) for p in served]
    for i in range(1, len(served)):
        prev_q = bool(q) and q[-1] == i - 1
        if policy == "G":
            f = lvl_flag(out[:i], served[i])
        elif policy == "P-NOCAP":
            f = ret_flag([math.log(p) for p in out[max(0, i - HW - 1):i]], slogs[i])
        else:
            f = ret_flag(slogs[max(0, i - HW - 1):i], slogs[i])
        if not f:
            continue
        if prev_q and policy != "P-NOCAP":
            continue
        c = confirms(h1.get(i), slogs[i] - math.log(out[i - 1]))
        if policy == "O2":
            c = False
        if policy == "O4" and c is None:
            late += 1
            continue
        if c:
            continue
        out[i] = out[i - 1]
        q.append(i)
    return out, q, late


def longest_run(q: Sequence[int]) -> int:
    best = run = 0
    prev = None
    for i in q:
        run = run + 1 if prev is not None and i == prev + 1 else 1
        best = max(best, run)
        prev = i
    return best


def mark_error(true, marked) -> float:
    return sum(abs(math.log(marked[i] / marked[i - 1]) - math.log(true[i] / true[i - 1]))
               for i in range(1, len(true)))


def paper(seed: int) -> dict:
    rng = random.Random(seed)
    res = {}
    for klass in VOL:
        for size in SIZES:
            acc = {p: {"err": 0.0, "booked": 0, "prints": 0, "real": 0, "real_alt_read": 0,
                       "real_alt_unread": 0, "level_caught": 0, "levels": 0, "late": 0,
                       "run": 0, "q": 0} for p in POLICIES}
            for _ in range(WORLDS):
                true, served, h1, kinds = world(rng, klass, size)
                for p in POLICIES:
                    marked, q, late = apply(p, served, h1)
                    a, qs = acc[p], set(q)
                    a["err"] += mark_error(true, marked)
                    a["late"] += late
                    a["q"] += len(q)
                    a["run"] = max(a["run"], longest_run(q))
                    for i, k in kinds.items():
                        if k == "PRINT":
                            a["prints"] += 1
                            a["booked"] += int(marked[i] == served[i])
                        elif k == "REAL":
                            a["real"] += 1
                            if i in qs:
                                a["real_alt_read" if i in h1 else "real_alt_unread"] += 1
                        elif k == "LEVEL":
                            a["levels"] += 1
                            a["level_caught"] += int(i in qs)
            res[(klass, size)] = acc
    return res


def _lower(bk, hd, legs, drop=frozenset()) -> float:
    ex = []
    for t in range(63):
        pairs = [(bk[l][t], hd[l][t]) for l in range(legs) if (l, t) not in drop]
        ex.append((sum(p[0] for p in pairs) / len(pairs), sum(p[1] for p in pairs) / len(pairs)))
    hm = statistics.fmean(e[1] for e in ex)
    xs = [e[0] - (e[1] if hm > 0 else 0.0) for e in ex]
    return statistics.fmean(xs) - Z95 * statistics.stdev(xs) / math.sqrt(len(xs))


def s1_1(seed: int) -> dict:
    rng = random.Random(seed + 7)
    out = {}
    legs = 47
    for size in S11_SIZES:
        err = {"O0": 0.0, "O3 only": 0.0, "O3+O6": 0.0, "P-ONEDATE": 0.0}
        flips = {k: 0 for k in err}
        books = tries = 0
        while books < S11_BOOKS and tries < 60000:
            tries += 1
            mu = rng.uniform(-0.0008, 0.0008)
            book = [[rng.gauss(mu, 0.015) for _ in range(63)] for _ in range(legs)]
            hold = [[r + rng.gauss(0, 0.004) - mu for r in leg] for leg in book]
            clean = _lower(book, hold, legs)
            if not (-0.0004 < clean <= 0):
                continue
            books += 1
            l, t = rng.randrange(legs), rng.randrange(5, 60)
            bk = [list(x) for x in book]
            hd = [list(x) for x in hold]
            for side in (bk, hd):
                r0, r1 = side[l][t], side[l][t + 1]
                side[l][t] = (1 + r0) * (1 + size) - 1
                side[l][t + 1] = (1 + r1) / (1 + size) - 1
            bq = [list(x) for x in book]
            bq[l][t] = 0.0
            bq[l][t + 1] = (1 + book[l][t]) * (1 + book[l][t + 1]) - 1
            got = {"O0": _lower(bk, hd, legs),
                   "O3 only": _lower(bq, hd, legs),
                   "O3+O6": _lower(bq, hd, legs, frozenset({(l, t), (l, t + 1)})),
                   "P-ONEDATE": _lower(bk, hd, legs, frozenset({(l, t)}))}
            for k, v in got.items():
                err[k] += abs(v - clean)
                flips[k] += int((v > 0) != (clean > 0))
        out[size] = {"books": books, **{f"err {k}": err[k] / max(books, 1) for k in err},
                     **{f"flips {k}": flips[k] for k in flips}}
    return out


def verdict(pp: dict, ss: dict) -> Tuple[dict, dict]:
    """(criteria GREEN?, plants RED?)."""
    def worse(p, q, key, cells):          # p not better than q somewhere
        return any(pp[c][p][key] >= pp[c][q][key] for c in cells)
    scored = [(k, m) for k in VOL for m in SCORED]
    k = {
        "K1 O3 mark error < O0 at |m|>=0.25": not worse("O3", "O0", "err", scored),
        "K2 O3 alters 0 real moves with a 1h reading": all(pp[c]["O3"]["real_alt_read"] == 0 for c in pp),
        "K3 O3 books fewer prints than O0 at |m|>=0.25": not worse("O3", "O0", "booked", scored),
        "K4 S1-1 |error| O3+O6 <= half O0 at m>=0.25":
            all(ss[m]["err O3+O6"] <= 0.5 * ss[m]["err O0"] for m in ss if m >= 0.25),
        "K5 O3 quarantine run 1, 0 bars late":
            all(pp[c]["O3"]["run"] <= 1 and pp[c]["O3"]["late"] == 0 for c in pp),
    }
    plants = {
        "P-NO1H (O2) RED on K2": any(pp[c]["O2"]["real_alt_read"] > 0 for c in pp),
        "P-NOCAP RED on K5": any(pp[c]["P-NOCAP"]["run"] > 1 for c in pp),
        "P-HOLD (O4) RED on K5": any(pp[c]["O4"]["late"] > 0 for c in pp),
        "P-ONEDATE RED on K4": any(ss[m]["err P-ONEDATE"] > 0.5 * ss[m]["err O0"] for m in ss if m >= 0.25),
        "P-LEVELG (G) RED on K3": worse("G", "O0", "booked", scored),
    }
    return k, plants


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    print(f"{R24} gate, seed {a.seed}, {WORLDS} worlds a cell, {S11_BOOKS} S1-1 books a size")
    pp = paper(a.seed)
    for (klass, size), acc in pp.items():
        print(f"[{klass} m={size:+.2f}]")
        for p, v in acc.items():
            print(f"   {p:<8} err {v['err']:9.3f}  booked {v['booked']}/{v['prints']}  real altered "
                  f"read {v['real_alt_read']} unread {v['real_alt_unread']} of {v['real']}  level "
                  f"{v['level_caught']}/{v['levels']}  late {v['late']}  run {v['run']}  q {v['q']}")
    ss = s1_1(a.seed)
    print("S1-1 (marginal books, clean lower in (-4bps, 0]): mean |lower - clean| and sign flips")
    for m, v in ss.items():
        print(f"   m={m:+.2f}: " + ", ".join(f"{k} {x:.6f}" if isinstance(x, float) else f"{k} {x}"
                                          for k, x in v.items()))
    k, plants = verdict(pp, ss)
    for name, ok in k.items():
        print(f"{'GREEN' if ok else 'RED  '} {name}")
    for name, red in plants.items():
        print(f"{'RED (as required)' if red else 'GREEN (PLANT NOT CAUGHT)'} {name}")
    ok = all(k.values()) and all(plants.values())
    print("VERDICT:", "GREEN" if ok else "NOT GREEN")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
