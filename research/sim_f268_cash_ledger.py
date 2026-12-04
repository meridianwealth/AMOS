r"""Simulation leg for F268 / CL-809 (b): does the fill-based cash ledger stay
MATCHED on a healthy account at ROUNDING_PER_EVENT, and does it catch the faults
it exists for? Read-only; writes nothing. R24: plants must alarm, the healthy
twin must stay quiet, on fixed seeds AND a fresh one.

    py -3.14 research/sim_f268_cash_ledger.py              # seeds 268, 809, 20261204
    py -3.14 research/sim_f268_cash_ledger.py --seed 12345  # a fresh seed as well

WORLD (a priori, stated): 2,000 worlds x 40 fills. Venue truth keeps a quote
balance as Kraken's ledger does: each fill's cost and fee posted ROUNDED to 4
places (an assumption: UNVERIFIED for every asset, see the note section 6);
the venue's order answer carries cost and fee to 5 places, as our two real
sells do. Price ~ 60,000 +- 10%, size 0.0001..0.01, fee 0.16%..0.40% of cost;
fee in quote (fciq) on 70% of fills, in base (fcib) on 30%.

ARMS
  healthy            every fill booked, the ledger at ROUNDING_PER_EVENT
  zero tolerance     the same, compared exactly: false alarms expected
PLANTS (each must alarm: CASH_MISMATCH, or the ledger UNPRICED where it cannot know)
  unbooked fill      one venue fill the bot never books (a lost submit, a T2 fill)
  fee side wrong     one fcib fill reported to the ledger as fciq
  transfer           a 0.01 quote withdrawal at the venue
  fee unstated       one fill with no fciq/fcib: the ledger must go UNPRICED

VERDICT: GREEN when healthy has 0 alarms in every world, and every plant
alarms (or goes UNPRICED) in every world, on every seed.
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.runtime.cash_ledger import (  # noqa: E402
    PRICED, ROUNDING_PER_EVENT, UNPRICED, CashLedger,
)

WORLDS, FILLS = 2000, 40
FIXED_SEEDS = (268, 809, 20261204)


def _r(x, places):
    return round(x + 0.0, places)


def world(rng, plant, tolerance_scale=1.0):
    venue = _r(rng.uniform(500, 5000), 4)
    led = CashLedger(rounding_per_event=ROUNDING_PER_EVENT * tolerance_scale)
    led.seed(venue, currency="USD")
    plant_at = rng.randrange(FILLS)
    for i in range(FILLS):
        side = rng.choice(("buy", "sell"))
        px = 60000 * rng.uniform(0.9, 1.1)
        qty = rng.uniform(0.0001, 0.01)
        cost = _r(px * qty, 5)
        fee = _r(cost * rng.uniform(0.0016, 0.004), 5)
        fciq = rng.random() < 0.7
        if plant == "fee_side" and i == plant_at:
            fciq = False            # the venue took this fee in base ...
        flag = "fciq" if fciq else "fcib"
        fee_quote = fee if fciq else 0.0
        venue += (-_r(cost, 4) if side == "buy" else _r(cost, 4)) - _r(fee_quote, 4)
        venue = _r(venue, 4)
        if plant == "unbooked" and i == plant_at:
            continue
        if plant == "fee_side" and i == plant_at:
            flag = "fciq"           # ... and the ledger is told it was quote
        if plant == "unstated" and i == plant_at:
            flag = ""
        led.book_fill(side=side, quantity=qty, price=px,
                      status={"broker": "kraken", "notional_cost": cost, "fee": fee,
                              "oflags": flag, "order_id": f"O{i}"})
    if plant == "transfer":
        venue = _r(venue - 0.01, 4)
    if led.state == UNPRICED:
        return "UNPRICED"
    assert led.state == PRICED
    return "MISMATCH" if abs(venue - led.ledger_cash()) > led.tolerance() else "MATCHED"


def run(seed):
    out = {}
    for arm, plant, scale in (("healthy", None, 1.0), ("zero tolerance", None, 0.0),
                              ("unbooked fill", "unbooked", 1.0),
                              ("fee side wrong", "fee_side", 1.0),
                              ("transfer", "transfer", 1.0),
                              ("fee unstated", "unstated", 1.0)):
        rng = random.Random(f"{seed}:{arm}")
        counts = {"MATCHED": 0, "MISMATCH": 0, "UNPRICED": 0}
        for _ in range(WORLDS):
            counts[world(rng, plant, scale)] += 1
        out[arm] = counts
    return out


def verdict(res):
    ok = res["healthy"]["MATCHED"] == WORLDS
    for arm in ("unbooked fill", "fee side wrong", "transfer"):
        ok &= res[arm]["MISMATCH"] == WORLDS
    ok &= res["fee unstated"]["UNPRICED"] == WORLDS
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + (a.seed or [])
    green = True
    for s in seeds:
        res = run(s)
        v = verdict(res)
        green &= v
        print(f"seed {s}: " + "; ".join(
            f"{k} M{c['MATCHED']}/X{c['MISMATCH']}/U{c['UNPRICED']}" for k, c in res.items())
            + f" -> {'GREEN' if v else 'RED'}")
    print("VERDICT:", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
