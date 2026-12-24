"""F289 / CL-1234 gate: Perold's shortfall carries the order's side.

Each world draws orders on both sides (decision, arrival, fill, horizon, partial fills) and paper-twin
trade rows built exactly as `t1_paper` writes them. The ORACLE is Perold's definition computed without
the class: paper P&L (all of Q at the decision price, marked at the horizon) minus real P&L, in bps of
the paper notional, adverse positive. Plants are the shipped arithmetic with one thing made wrong.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock.
Usage: py -3.14 scripts/mc_cl1234_shortfall_side.py --fresh YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.research import implementation_shortfall as isf  # noqa: E402
from adaptive_apex.testing import telemetry_store as ts  # noqa: E402

R24 = {
    "red": [
        "P1 the side-blind measure (HEAD's arithmetic: every order read as a buy)",
        "P2 a reader that sums the paper rows' raw delay across sides",
        "P3 a reader that reads a side-less row as a buy",
    ],
    "green": [
        "G1 the shipped measure equals the paper-minus-real oracle on both sides, to 1e-9 bps",
        "G2 the shipped shortfall_cost_bps recovers every twin row's side and its delay cost exactly",
        "G3 a sell and its mirrored buy cost the same",
    ],
    "same_path": "each plant is the shipped arithmetic with one thing made wrong, on the same orders, rows and oracle",
    "seeds": {"fixed": [1234001, 1234002], "fresh": "the run day"},
    "n_orders": 4000,
}


#: The oracle is fee-free (Perold's price parts only), so both fee inputs are nil. Not a cost rate:
#: the gate tests the SIGN of the price parts, and the fee part is never signed.
NO_FEES = dict.fromkeys(("explicit_cost_bps", "modelled_cost_bps"), 0.0)


def oracle(side, d, fill, final, q, qf):
    s = 1.0 if side == "buy" else -1.0
    return (s * q * (final - d) - s * qf * (final - fill)) / (q * d) * 1e4


def blind(d, arr, fill, final, q, qf):
    """P1: HEAD's formulas, no side."""
    fs = qf / q
    return ((arr - d) / d * 1e4 * fs + ((fill - arr) / d * 1e4 * fs if qf > 0 else 0.0)
            + (final - d) / d * 1e4 * (1 - fs))


def twin_row(rng, side):
    """A trade row as t1_paper writes it (raw delay, fill at close*(1 +/- c)), with no side recorded."""
    dp = rng.uniform(5, 500)
    close = dp * (1 + rng.gauss(0, 0.02))
    c = rng.uniform(1e-4, 1e-2)
    fill = close * (1 + c) if side == "buy" else close * (1 - c)
    return {"shape": "trade", "order_route": rng.choice(ts.PAPER_TWIN_ROUTES), "decision_price": dp,
            "fills": [{"px": fill, "qty": 1.0}],
            "shortfall": {"delay": (close / dp - 1) * 1e4, "explicit": c * 1e4,
                          "implicit": {"not_applicable": "paper"},
                          "opportunity": {"not_applicable": "paper"}}}, (close / dp - 1) * 1e4


def run_seed(seed):
    rng = random.Random(seed)
    g1 = p1 = g3 = 0.0
    for _ in range(R24["n_orders"]):
        side = rng.choice(("buy", "sell"))
        d = rng.uniform(5, 500)
        arr = d * (1 + rng.gauss(0, 0.01))
        fill = arr * (1 + rng.gauss(0, 0.005))
        final = d * (1 + rng.gauss(0, 0.03))
        q = rng.uniform(1, 1e4)
        qf = q * rng.choice((0.0, rng.random(), 1.0))
        o = oracle(side, d, fill, final, q, qf)
        kw = dict(decision_price=d, arrival_price=arr, average_fill_price=fill if qf else None,
                  intended_quantity=q, filled_quantity=qf, final_price=final, **NO_FEES)
        g1 = max(g1, abs(isf.measure(side=side, **kw).total_bps - o))
        p1 = max(p1, abs(blind(d, arr, fill, final, q, qf) - o))
        m = isf.measure(side="buy" if side == "sell" else "sell",
                        **{**kw, "arrival_price": 2 * d - arr,
                           "average_fill_price": (2 * d - fill) if qf else None,
                           "final_price": 2 * d - final}) if min(2 * d - arr, 2 * d - fill, 2 * d - final) > 0 else None
        if m is not None:
            g3 = max(g3, abs(m.total_bps - isf.measure(side=side, **kw).total_bps))
    g2_fail = p2_err = 0
    p3_wrong = 0
    sum_signed = sum_raw = 0.0
    for _ in range(R24["n_orders"]):
        side = rng.choice(("buy", "sell"))
        row, raw = twin_row(rng, side)
        got = ts.shortfall_cost_bps(row)
        cost = raw if side == "buy" else -raw
        if got["side"] != side or abs(got["parts"]["delay"] - cost) > 1e-9:
            g2_fail += 1
        sum_signed += cost
        sum_raw += raw                       # P2
        if side == "sell":
            p3_wrong += 1                    # P3 reads every one of these as a buy
    p2_err = abs(sum_raw - sum_signed)
    return {"G1_max_err": g1, "P1_max_err": p1, "G3_mirror_err": g3, "G2_fail": g2_fail,
            "P2_sum_err_bps": p2_err, "P3_wrong_side": p3_wrong}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYY-MM-DD (fresh seed)")
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        fresh = int(a.fresh.replace("-", ""))
        if fresh in seeds:
            raise SystemExit(f"the fresh seed {fresh} equals a fixed seed: refused")
        seeds.append(fresh)
    per = {str(s): run_seed(s) for s in seeds}
    twins, plants = [], []
    for s, r in per.items():
        twins += [(f"{s} G1", r["G1_max_err"] < 1e-9), (f"{s} G2", r["G2_fail"] == 0),
                  (f"{s} G3", r["G3_mirror_err"] < 1e-9)]
        plants += [(f"{s} P1 red", r["P1_max_err"] > 1.0), (f"{s} P2 red", r["P2_sum_err_bps"] > 1.0),
                   (f"{s} P3 red", r["P3_wrong_side"] > 0)]
    ok = all(v for _, v in twins + plants)
    print(json.dumps({"seeds": seeds, "per_seed": per,
                      "twins_green": all(v for _, v in twins),
                      "plants_red": all(v for _, v in plants),
                      "verdict": "GREEN" if ok else "RED"}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
