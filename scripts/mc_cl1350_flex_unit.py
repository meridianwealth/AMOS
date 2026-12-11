"""MC gate for F79 / CL-1350: does a Flex fill's price unit, DERIVED from the
statement row's own cash fields, book every world in pounds, and refuse only
where the row cannot state it?

    py -3.14 scripts/mc_cl1350_flex_unit.py                      # healthy, fixed + fresh seeds
    py -3.14 scripts/mc_cl1350_flex_unit.py --plant-default-unit # RED: the pre-F79 unit 1.0
    py -3.14 scripts/mc_cl1350_flex_unit.py --plant-cash-mismatch

Each world is one IBKR round trip on a GBP line, BUY then SELL, stated EITHER
in pence (tradePrice in GBX, proceeds / netCash / ibCommission in pounds, the
shape IBKR's Client Portal and what-ifs showed on this account, R-CL277) OR
in pounds, at random. It runs through the real `fill_backfill.parse_flex` ->
`fill_backfill.hold` -> `venue_book.read_book`, and the booked P&L is checked
against the oracle in pounds: quantity x (sell - buy) - both commissions.

Criteria (fixed before the first run; research/R-CL1145-venue-fill-fields.md):
  (a) WRONG = 0: no world reads MEASURED with a P&L more than GBP 0.01 off the
      oracle (healthy, every seed);
  (b) no world whose two notionals are both >= GBP 1.00 is refused (healthy);
      refusals below that are reported, not failed (cents rounding of proceeds
      exceeds the 1% ratio tolerance only on a notional under about GBP 0.50);
  (c) --plant-default-unit must give WRONG > 0 in every seed;
  (d) --plant-cash-mismatch (netCash 10p off proceeds + commission) must give
      MEASURED = 0 in every seed.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.connectors import fill_backfill as fb          # noqa: E402
from adaptive_apex.connectors import fill_capture as fc           # noqa: E402
from adaptive_apex.testing import venue_book as vb                # noqa: E402

R24 = {
    "red": ["--plant-default-unit: parse_flex states unit 1.0 on every row (the pre-F79 VenueFill "
            "default); criterion (c) WRONG > 0 in every seed",
            "--plant-cash-mismatch: netCash 10p off proceeds + commission; criterion (d) "
            "MEASURED = 0 in every seed"],
    "green": ["healthy (F79): criteria (a) WRONG = 0 and (b) no refusal at notionals >= GBP 1 "
              "in every world of every seed"],
    "same_path": "the real parse_flex -> hold -> read_book over the same seeded worlds; the plants "
                 "only replace flex_price_unit or offset netCash",
    "seeds": {"fixed": [1350, 7], "fresh": "the run day as YYYYMMDD"},
}

ACCOUNT = "U0000001"
WORLDS = 300


def _runs():
    d, out = date(2026, 10, 9), []
    while d <= date(2026, 11, 10):
        out.append({"venue": "ibkr", "status": fc.OK, "captured_at": f"{d}T00:00:00Z",
                    "captured_on": d.isoformat()})
        d += timedelta(days=1)
    return out


def _exec(fid, bs, qty, px_stated, proceeds, comm, hhmm, net_offset):
    return {"accountId": ACCOUNT, "currency": "GBP", "assetCategory": "STK", "symbol": "ISUS",
            "conid": "1", "dateTime": f"20261105;{hhmm}", "tradeDate": "20261105",
            "quantity": str(qty if bs == "BUY" else -qty), "tradePrice": repr(px_stated),
            "ibCommission": repr(-comm), "buySell": bs, "ibExecID": fid,
            "levelOfDetail": "EXECUTION", "proceeds": repr(proceeds),
            "netCash": repr(round(proceeds - comm + net_offset, 2))}


def _flex(trades):
    rows = "".join("<Trade " + " ".join(f'{k}="{v}"' for k, v in t.items()) + " />"
                   for t in trades)
    return (f'<FlexQueryResponse queryName="amos" type="AF"><FlexStatements count="1">'
            f'<FlexStatement accountId="{ACCOUNT}" fromDate="20261101" toDate="20261110" '
            f'period="Custom" whenGenerated="20261111;101010"><Trades>{rows}</Trades>'
            f"</FlexStatement></FlexStatements></FlexQueryResponse>").encode()


def world(rng, tmp, runs, flat, *, net_offset):
    pence = rng.random() < 0.5
    p1 = round(rng.uniform(0.0005, 200.0), 4)              # pounds, to 0.01p
    # notional at most GBP 5,000, the Stage-1 size R-CL1350 names: the book
    # floors equity at 0 (CapitalState), so a loss past the GBP 10,000
    # bankroll is not a P&L the oracle can be compared with. (Run 1 drew
    # quantity first, up to 2,000 at up to GBP 200: every WRONG it counted
    # was such a world; recorded in research/data/R-CL1145/mc_run.txt.)
    qty = rng.randint(1, max(1, int(5000 / p1)))
    p2 = round(p1 * rng.uniform(0.9, 1.1), 4)
    c1, c2 = round(rng.uniform(1, 20), 2), round(rng.uniform(1, 20), 2)
    scale = 100.0 if pence else 1.0
    trades = [_exec("E1", "BUY", qty, round(p1 * scale, 6), round(-qty * p1, 2), c1, "100000",
                    net_offset),
              _exec("E2", "SELL", qty, round(p2 * scale, 6), round(qty * p2, 2), c2, "110000",
                    net_offset)]
    held = Path(tmp) / f"held_{rng.random()}.jsonl"
    fb.hold(held, fb.parse_flex(_flex(trades), account_id=ACCOUNT), captured_on="2026-11-10")
    rows = [json.loads(l) for l in held.read_text(encoding="utf-8").splitlines() if l.strip()]
    r = vb.read_book("ibkr", "2026-11-10", fills=rows, runs=runs)
    oracle = qty * (p2 - p1) - c1 - c2
    small = min(qty * p1, qty * p2) < 1.0
    if r.state != vb.MEASURED:
        return "REFUSED", small, pence
    return ("WRONG" if abs((r.equity_gbp - flat) - oracle) > 0.01 else "RIGHT"), small, pence


def run(seed, *, plant_default_unit=False, plant_cash_mismatch=False):
    rng = random.Random(seed)
    runs = _runs()
    flat = vb.read_book("ibkr", "2026-11-10", fills=[], runs=runs).equity_gbp
    real = fb.flex_price_unit
    if plant_default_unit:
        fb.flex_price_unit = lambda t, q, px: 1.0
    out = {"seed": seed, "RIGHT": 0, "WRONG": 0, "REFUSED": 0, "REFUSED_GE_1GBP": 0,
           "WRONG_PENCE": 0, "worlds": WORLDS}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(WORLDS):
                v, small, pence = world(rng, tmp, runs, flat,
                                        net_offset=0.10 if plant_cash_mismatch else 0.0)
                out[v] += 1
                if v == "REFUSED" and not small:
                    out["REFUSED_GE_1GBP"] += 1
                if v == "WRONG" and pence:
                    out["WRONG_PENCE"] += 1
    finally:
        fb.flex_price_unit = real
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant-default-unit", action="store_true")
    ap.add_argument("--plant-cash-mismatch", action="store_true")
    ap.add_argument("--fresh", type=int, default=None, help="fresh seed (default: the run day)")
    a = ap.parse_args(argv)
    fresh = a.fresh or int(datetime.now(timezone.utc).strftime("%Y%m%d"))
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    ok = True
    for s in seeds:
        o = run(s, plant_default_unit=a.plant_default_unit,
                plant_cash_mismatch=a.plant_cash_mismatch)
        if a.plant_default_unit:
            o["criterion"], passed = "(c) WRONG > 0", o["WRONG"] > 0
        elif a.plant_cash_mismatch:
            o["criterion"], passed = "(d) MEASURED = 0", o["RIGHT"] + o["WRONG"] == 0
        else:
            o["criterion"] = "(a) WRONG = 0 and (b) REFUSED_GE_1GBP = 0"
            passed = o["WRONG"] == 0 and o["REFUSED_GE_1GBP"] == 0
        o["held"] = passed
        ok &= passed
        print(json.dumps(o))
    print("GATE", "HOLDS" if ok else "FAILS")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
