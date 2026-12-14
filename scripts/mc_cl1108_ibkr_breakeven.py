"""CL-1108 gate: is IBKR UK crypto ever cheaper per side than Kraken at our order sizes?

Pre-registered in research/R-CL1108-ibkr-crypto-route.md section 5 (b6d18d08,
I2 corrected a80126bc before this file was written). F212 / CL-1108, session A3.

  I1 (RED arm, must hold): at the 14 real fill sizes, P(IBKR < Kraken) == 0 at k = 80 and 38
  I2 (must hold): spreads 0, cap off: simulated crossing == 1.75e4 / k within 1%, each r, k
  P1 (plant, must go RED): the USD 1.75 minimum set to 0 -> I1 fails
  P2 (plant, must go RED): the k = 38 crossing computed against 80 -> I2 fails
  Reported, no bar: P(IBKR < Kraken) at pilot sizes (log-uniform USD 100-5,000)

There is no IBKR crypto cost path in the estate (no schedule, no secType), so the
gate prices IBKR with the per-order formula the note states, not a registry read;
Kraken's taker figures are the registry's (80, v2 open) and the ruled AoP rung (38).

Run: py -3.14 scripts/mc_cl1108_ibkr_breakeven.py [--seed N] [--draws D]
"""
from __future__ import annotations

import argparse

import numpy as np

R24 = {
    "red": [
        "at the 14 real fill sizes P(IBKR < Kraken) == 0 at k = 80 and k = 38",
        "plant P1 (no minimum) makes I1 fail; plant P2 (crossing against the wrong rung) makes I2 fail",
    ],
    "green": [
        "with spreads 0 and the cap off the simulated crossing equals 1.75e4 / k within 1% for every r, k",
    ],
    "same_path": "IBKR priced by the note's per-order formula (no estate path exists); Kraken by the registry's 80 and the ruled 38",
    "seeds": {"fixed": [1108, 20261214], "fresh": "--seed N, not a fixed seed"},
}

#: derived from data: notional (USD) of every row of data/forward/fills_unattributed.jsonl
#: (live tree, 14 Kraken fills 2026-08-28 .. 2026-11-20), read 2026-12-14
REAL_FILLS = (10.49375207, 13.48, 13.48, 7.16, 7.16, 10.63, 19.69, 10.0, 10.01, 10.0,
              10.0, 0.94, 7.0, 6.06)
MIN_USD = 1.75             # B source: IBKR UK release 2024 (sells brokerage), section 2.1
RATES_BPS = (12.0, 15.0, 18.0)   # B source range, section 2.1
KRAKEN_BPS = (80.0, 38.0)  # registry BTC-USD v2 (open); AoP rung ruled in addendum 1596
SPREAD_MAX_BPS = 20.0      # chosen a priori, section 4.1: both unmeasured
PILOT_LO, PILOT_HI = 100.0, 5000.0   # chosen a priori, section 4.1
TOL = 0.01                 # pre-registered, section 5


def ibkr_bps(n, r, cap, minimum=MIN_USD):
    fee = np.maximum(minimum, r / 1e4 * n)
    fee = np.where(cap, np.minimum(fee, 0.01 * n), fee)
    return fee / n * 1e4


def draws(rng, sizes, d, minimum=MIN_USD):
    n = rng.choice(np.asarray(sizes, float), size=d) if sizes is not None else \
        np.exp(rng.uniform(np.log(PILOT_LO), np.log(PILOT_HI), size=d))
    r = rng.choice(RATES_BPS, size=d)
    cap = rng.random(d) < 0.5
    s_ib = rng.uniform(0, SPREAD_MAX_BPS, d)
    s_k = rng.uniform(0, SPREAD_MAX_BPS, d)
    ib = ibkr_bps(n, r, cap, minimum) + s_ib
    return {k: float(np.mean(ib < k + s_k)) for k in KRAKEN_BPS}


def crossing(r, k, minimum=MIN_USD):
    """Smallest N on a 1-cent grid where IBKR (spreads 0, cap off) <= k."""
    grid = np.arange(1, 1_000_000) / 100.0
    ok = ibkr_bps(grid, r, np.zeros_like(grid, bool), minimum) <= k
    return float(grid[np.argmax(ok)])


def i2(k_charged_against=None):
    worst = 0.0
    for r in RATES_BPS:
        for k in KRAKEN_BPS:
            sim = crossing(r, k)
            ref = 1.75e4 / (k_charged_against or k)
            worst = max(worst, abs(sim - ref) / ref)
    return worst


def run(seed: int, d: int) -> dict:
    rng = np.random.default_rng(seed)
    real = draws(rng, REAL_FILLS, d)
    pilot = draws(rng, None, d)
    p1 = draws(rng, REAL_FILLS, d, minimum=0.0)
    i2_err = i2()
    p2_err = i2(k_charged_against=80.0)
    i1_ok = all(v == 0.0 for v in real.values())
    return {"seed": seed, "draws": d, "I1_real_P_ibkr_cheaper": real, "I1_ok": i1_ok,
            "I2_worst_rel_err": i2_err, "I2_ok": i2_err <= TOL,
            "P1_real_P_ibkr_cheaper_no_minimum": p1, "P1_red": not all(v == 0.0 for v in p1.values()),
            "P2_worst_rel_err": p2_err, "P2_red": p2_err > TOL,
            "reported_pilot_P_ibkr_cheaper": pilot,
            "crossings_usd": {f"r{int(r)}_k{int(k)}": crossing(r, k) for r in RATES_BPS for k in KRAKEN_BPS}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--draws", type=int, default=200_000)
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or list(R24["seeds"]["fixed"]):
        r = run(s, a.draws)
        ok = ok and r["I1_ok"] and r["I2_ok"] and r["P1_red"] and r["P2_red"]
        print(r)
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
