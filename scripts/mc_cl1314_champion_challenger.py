"""MC gate, F305 / CL-1314: does `testing/champion_challenger.compare` keep its false-verdict rate near 5 % when the
two strategies are equally good, find a real difference, refuse a live-versus-paper comparison, and stay honest
when the station re-reads the pair every cycle — on the SHIPPED path?

Every world runs through the shipped `champion_challenger.compare`; a plant changes one thing about the policy.

THE WORLD (chosen a priori; the measured anchor is research/R-CL1314-champion-challenger.md section 4): two daily
net-return legs on one instrument, HORIZON_DAYS + 60 days long; innovations Student-t with 4 degrees of freedom
(fat tails), AR(1) with phi drawn from [0, 0.2], correlation between the legs drawn from [0.3, 0.95], daily
volatility per leg drawn from [0.5 %, 3 %]. NULL worlds: both legs have the same per-day Sharpe ratio, drawn from
[-0.05, 0.10]. ALT worlds: the challenger's per-day Sharpe exceeds the incumbent's by 0.20. MIXED worlds: the
incumbent is live and the challenger is paper, with the paper leg carrying an optimistic bias of 0.10 per-day
Sharpe the live leg would not show (the row's Wiecki citation: paper predicts live poorly); true live Sharpes equal.

INVARIANTS
  I1 size: of NULL worlds, <= 0.08 end in CHALLENGER_AHEAD or INCUMBENT_AHEAD (nominal 0.05; HAC is known to be
     liberal at small n, Ledoit & Wolf 2008, so 0.08 is the a-priori allowance).
  I2 power: of ALT worlds whose leg correlation is >= 0.7, >= 0.60 end in CHALLENGER_AHEAD.
  I3 mixed: of MIXED worlds, 0 carry any AHEAD verdict.
  I4 every read: of NULL worlds, <= 0.08 carry an AHEAD verdict at ANY of the station's daily reads from day 20 to
     the end (the verdict is fixed once formed, so later reads repeat it).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from adaptive_apex.testing import champion_challenger as CC  # noqa: E402

R24 = {
    "red": [
        "--plant-peek: a verdict is formed at every interim read (no fixed horizon; the first window of any length "
        ">= 20 days decides). I4 RED - the repeated looks inflate the false-verdict rate, which proves the fixed "
        "horizon is load-bearing.",
        "--plant-unpaired: the interval ignores the covariance between the legs (the cross terms of the HAC matrix "
        "are zeroed), as two separately-judged Sharpe ratios would. I2 RED - correlated legs lose their power, "
        "which proves the pairing is load-bearing.",
        "--plant-mixed: a live leg is compared with a paper leg as if both were one stage. I3 RED - the paper "
        "leg's optimism reads as a real lead, which proves the stage refusal is load-bearing.",
    ],
    "green": [
        "the shipped compare (paired HAC delta method, fixed horizon HORIZON_DAYS, stage refusal) over the same "
        "pre-drawn worlds; four invariants.",
    ],
    "same_path": (
        "Every arm runs the shipped champion_challenger.compare over the same pre-drawn worlds (seeded per "
        "world); a plant swaps one function of the module, or the stage label it is given, for the run."),
    "seeds": {
        "fixed": [1314, 20261224],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

H = CC.HORIZON_DAYS
LEN = H + 60
DAYS = [f"D{i:04d}" for i in range(LEN)]


def _t4(rng: random.Random) -> float:
    """A unit-variance Student-t(4) draw."""
    z = rng.gauss(0.0, 1.0)
    chi = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(4))
    return z / math.sqrt(chi / 4.0) / math.sqrt(2.0)


def legs(rng: random.Random, *, sr_a: float, sr_b: float):
    phi = rng.uniform(0.0, 0.2)
    rho = rng.uniform(0.3, 0.95)
    va, vb = rng.uniform(0.005, 0.03), rng.uniform(0.005, 0.03)
    ea = eb = 0.0
    a, b = [], []
    for _ in range(LEN):
        z1 = _t4(rng)
        z2 = rho * z1 + math.sqrt(1 - rho * rho) * _t4(rng)
        ea = phi * ea + math.sqrt(1 - phi * phi) * z1
        eb = phi * eb + math.sqrt(1 - phi * phi) * z2
        a.append(va * (sr_a + ea))
        b.append(vb * (sr_b + eb))
    return a, b, rho


def _unpaired(a, b, **_):
    """The plant: the shipped HAC delta method with the covariance between the legs zeroed."""
    return CC._orig_sharpe_difference(a, b, paired=False)


def _ahead(rec) -> bool:
    return rec["verdict"] in ("CHALLENGER_AHEAD", "INCUMBENT_AHEAD")


def run(seed: int, plant: str, n_worlds: int) -> dict:
    CC._orig_sharpe_difference = CC.sharpe_difference
    if plant == "unpaired":
        CC.sharpe_difference = _unpaired
    try:
        rng = random.Random(seed)
        tot = {"null": 0, "null_ahead": 0, "alt_hi": 0, "alt_hi_found": 0,
               "mixed": 0, "mixed_ahead": 0, "null_any_read": 0}
        for i in range(n_worlds):
            wr = random.Random(rng.randrange(2 ** 31))
            kind = ("null", "alt", "mixed")[i % 3]
            sr = wr.uniform(-0.05, 0.10)
            if kind == "null":
                a, b, rho = legs(wr, sr_a=sr, sr_b=sr)
            elif kind == "alt":
                a, b, rho = legs(wr, sr_a=sr, sr_b=sr + 0.20)
            else:
                a, b, rho = legs(wr, sr_a=sr, sr_b=sr + 0.10)   # paper optimism on the challenger
            inc = {"strategy_id": "I", "stage": "live", "returns": dict(zip(DAYS, a))}
            ch = {"strategy_id": "C", "stage": "live" if kind != "mixed" else "paper",
                  "returns": dict(zip(DAYS, b))}
            if plant == "mixed":
                ch["stage"] = "live"
            final = CC.compare(inc, ch)
            if kind == "null":
                tot["null"] += 1
                tot["null_ahead"] += _ahead(final)
                any_read = False
                for t in range(20, LEN + 1, 5):
                    ri = {**inc, "returns": dict(zip(DAYS[:t], a[:t]))}
                    rc = {**ch, "returns": dict(zip(DAYS[:t], b[:t]))}
                    rec = CC.compare(ri, rc, horizon_days=t if plant == "peek" else H)
                    if _ahead(rec):
                        any_read = True
                        break
                tot["null_any_read"] += any_read
            elif kind == "alt":
                if rho >= 0.7:
                    tot["alt_hi"] += 1
                    tot["alt_hi_found"] += final["verdict"] == "CHALLENGER_AHEAD"
            else:
                tot["mixed"] += 1
                tot["mixed_ahead"] += _ahead(final)
    finally:
        CC.sharpe_difference = CC._orig_sharpe_difference
    f = lambda k, n: (tot[k] / tot[n]) if tot[n] else float("nan")  # noqa: E731
    i1, i2, i3, i4 = f("null_ahead", "null"), f("alt_hi_found", "alt_hi"), f("mixed_ahead", "mixed"), \
        f("null_any_read", "null")
    verdict = {"I1": i1 <= 0.08, "I2": i2 >= 0.60, "I3": tot["mixed_ahead"] == 0 and tot["mixed"] > 0,
               "I4": i4 <= 0.08}
    return {"seed": seed, "plant": plant or "none", "worlds": n_worlds, **tot,
            "I1_size": round(i1, 4), "I2_power_rho07": round(i2, 4), "I3_mixed_ahead": round(i3, 4),
            "I4_any_read": round(i4, 4),
            "verdict": {k: ("GREEN" if v else "RED") for k, v in verdict.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=600)
    ap.add_argument("--plant-peek", action="store_true")
    ap.add_argument("--plant-unpaired", action="store_true")
    ap.add_argument("--plant-mixed", action="store_true")
    a = ap.parse_args(argv)
    plant = "peek" if a.plant_peek else "unpaired" if a.plant_unpaired else "mixed" if a.plant_mixed else ""
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    out = [run(s, plant, a.worlds) for s in seeds]
    for r in out:
        print(json.dumps(r, sort_keys=True))
    green = all(v == "GREEN" for r in out for v in r["verdict"].values())
    print("GATE", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
