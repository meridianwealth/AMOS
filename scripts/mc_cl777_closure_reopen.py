"""F216 / CL-777, R-CL777-1 step 4 gate: a closed cell's reopen figure is the round trip at which its benched reading is
exactly 1.0, and the reader returns a closure when, and only when, the registered round trip is under that figure.

    py -3.14 scripts/mc_cl777_closure_reopen.py [--seed N] [--plant never|always|wrongmarket|sqrt|nofigure] [--write]

Reads the shipped register, the committed bench records and seeded draws. No store, no rule, no return of a rule.
Pre-registration: `research/R-CL777-1-cell-closure-ask.md`, "Step 4: pre-registration" (3ae47044).

DETERMINISM: every draw is seeded by argument; no clock is read.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import random
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402

R24 = {
    "red": ["--plant never: a reader that returns nothing breaks J3",
            "--plant always: a reader that returns every figured closure breaks J3 and J4",
            "--plant wrongmarket: crypto figures read against the fx round trip breaks J3",
            "--plant sqrt: the figure taken as r over the square root of R breaks J2",
            "--plant nofigure: a wave 4 closure stripped of its number breaks J5"],
    "green": ["J1-J5 on the shipped register, the committed bench records and the same seeded draws"],
    "same_path": "each plant swaps exactly one reader, figure or entry; draws, seeds and checks are shared",
    "seeds": {"fixed": [20261120, 777], "fresh": "the run day's ordinal"},
}
WAVE4_DATED = "2026-11-20"
W3 = os.path.join("artifacts", "rule_programme_wave3_2026-11-18", "bench")
W4 = os.path.join("artifacts", "rule_programme_wave4_2026-11-20", "bench")
BENCH_TAIL, BENCH_WARMUP, FX_1H_FIRST_BAR = 6000, 252, 64 * 24
#: (market, interval) -> the records whose SMALLEST reading the figure stands on, and whether the 1h dead-span
#: correction wave 4 pre-registered applies. fx 15m stands on the 1h reading (the hold is a span of hours).
BASIS = {
    ("crypto", "4h"): ((W3, "abnormal_fall_subday__crypto__4h"),),
    ("crypto", "8h"): ((W3, "abnormal_fall_subday__crypto__8h"),),
    ("fx", "1h"): ((W4, "abnormal_day_momentum__fx__1h"),),
    ("fx", "15m"): ((W4, "abnormal_day_momentum__fx__1h"),),
    ("fx", "4h"): ((W4, "abnormal_rise_fx__fx__4h"), (W4, "abnormal_day_momentum__fx__4h")),
}
CORRECTED = {("fx", "1h"), ("fx", "15m")}


def _record(folder: str, name: str) -> dict:
    with open(os.path.join(REPO, folder, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


def basis(cell) -> dict:
    """The benched reading and round trip a closure's figure stands on."""
    readings, trips = [], []
    for folder, name in BASIS[cell]:
        rec = _record(folder, name)
        r = rec["median_cost_sharpe"]
        if cell in CORRECTED:
            r *= math.sqrt((BENCH_TAIL - BENCH_WARMUP) / (BENCH_TAIL - FX_1H_FIRST_BAR))
        readings.append(r)
        trips.append(statistics.median(v["round_trip_bps"] for v in rec["instruments"].values()))
    return {"reading": min(readings), "round_trip_bps": statistics.median(trips)}


def wave4(prog):
    return [c for c in prog.closed if c.dated == WAVE4_DATED]


def figures(prog) -> dict:
    out = {}
    for c in prog.closed:
        for iv, bps in dict(getattr(c, "reopen_under_bps", {}) or {}).items():
            out[(c.market, iv)] = float(bps)
    return out


def programme(plant):
    prog = rp.load(REPO)
    if plant == "nofigure":
        closed = tuple(dataclasses.replace(c, reopen_under_bps={}) if (c.market == "fx" and "4h" in c.intervals) else c
                       for c in prog.closed)
        prog = dataclasses.replace(prog, closed=closed)
    if plant == "sqrt":
        def bent(c):
            new = {iv: (basis((c.market, iv))["round_trip_bps"] / math.sqrt(basis((c.market, iv))["reading"])
                        if (c.market, iv) in BASIS else v) for iv, v in dict(c.reopen_under_bps).items()}
            return dataclasses.replace(c, reopen_under_bps=new)
        prog = dataclasses.replace(prog, closed=tuple(bent(c) for c in prog.closed))
    return prog


def reader(plant):
    if plant == "never":
        return lambda prog, reg: ()
    if plant == "always":
        return lambda prog, reg: rp.reopen_due(prog, {m: 0.0 for m in rp.MARKETS})
    if plant == "wrongmarket":
        return lambda prog, reg: rp.reopen_due(prog, {**reg, "crypto": reg.get("fx"), "fx": reg.get("crypto")})
    return rp.reopen_due


def j1_linear(seed):
    rng, worst = random.Random(seed), 0.0
    for _ in range(2000):
        f, e, vol, r = rng.uniform(3, 300), rng.uniform(0.002, 0.9), rng.uniform(0.03, 1.2), rng.uniform(5, 250)
        big = rb.cost_sharpe(f, r, vol, e)
        worst = max(worst, abs(rb.cost_sharpe(f, r / big, vol, e) - 1.0))
    return worst < 1e-9, {"draws": 2000, "worst_gap": worst}


def j2_flip_point(prog):
    figs, out, ok = figures(prog), {}, True
    for cell in BASIS:
        b, fig = basis(cell), figs.get(cell)
        if fig is None:
            out["|".join(cell)] = "no figure"
            ok = False
            continue
        at, above = b["reading"] * fig / b["round_trip_bps"], b["reading"] * (fig + 0.1) / b["round_trip_bps"]
        out["|".join(cell)] = {"figure_bps": fig, "reading_at_figure": round(at, 4),
                               "reading_at_figure_plus_0.1": round(above, 4)}
        ok = ok and at <= 1.0 < above
    return ok, out


def j3_reader(seed, prog, read):
    figs, rng, wrong, n = figures(prog), random.Random(seed + 3), 0, 2000
    if not figs:
        return False, {"figures": 0}
    for _ in range(n):
        cell = rng.choice(sorted(figs))
        reg = {m: rng.uniform(0.2, 1.5) * figs[cell] if m == cell[0] else 1e9 for m in rp.MARKETS}
        got = {(o.market, o.interval) for o in read(prog, reg)}
        want = {c for c, f in figs.items() if reg[c[0]] < f}
        wrong += got != want
    return wrong == 0, {"draws": n, "wrong": wrong}


def j4_nothing_due_today(prog, read):
    reg = {"fx": basis(("fx", "4h"))["round_trip_bps"], "crypto": basis(("crypto", "4h"))["round_trip_bps"],
           "equity": 1e9}
    due = sorted(f"{o.market} {o.interval}" for o in read(prog, reg))
    return not due, {"registered": reg, "due": due}


def j5_every_wave4_closure_is_readable(prog):
    figs = figures(prog)
    missing = sorted(f"{c.market} {iv}" for c in wave4(prog) for iv in c.intervals if (c.market, iv) not in figs)
    want = sorted((c.market, iv) for c in prog.closed for iv in c.intervals if (c.market, iv) not in figs)
    named = sorted(tuple(x) for x in rp.unread_closures(prog))
    return not missing and named == want and len(wave4(prog)) >= 3, {
        "wave4_without_a_figure": missing, "unread_named": [" ".join(x) for x in named],
        "unread_expected": [" ".join(x) for x in want]}


def run(seed, plant):
    prog, read = programme(plant), reader(plant)
    checks = {"J1": j1_linear(seed), "J2": j2_flip_point(prog), "J3": j3_reader(seed, prog, read),
              "J4": j4_nothing_due_today(prog, read), "J5": j5_every_wave4_closure_is_readable(prog)}
    return {k: v[0] for k, v in checks.items()}, {k: v[1] for k, v in checks.items()}


PLANTS = ["never", "always", "wrongmarket", "sqrt", "nofigure"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant)
    digest = hashlib.sha1(json.dumps(res, sort_keys=True, default=str).encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res[k], default=str)[:260]}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "result": res,
                                             "preregistration": "3ae47044"}, indent=1, sort_keys=True, default=str),
                                 os.path.join(REPO, "artifacts", "rule_programme_wave4_2026-11-20",
                                              f"closure_reopen_gate_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
