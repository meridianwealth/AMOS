r"""MC gate for the `G09` coverage finding: no targeted row may vanish.

    python scripts/mc_cost_coverage.py [--worlds 800] [--seed 20260926]
    python scripts/mc_cost_coverage.py --plant-drop-unpriceable
    python scripts/mc_cost_coverage.py --plant-absent-as-zero
    python scripts/mc_cost_coverage.py --plant-conflate-share-price

WHY THIS GATE EXISTS AT ALL
=============================
`--plant-drop-unpriceable` is **what addendum 363 step 8's pin literally asks
for** — *"a row without a cost block is not passed to creation"* — and measured
against the live estate that drops 120 of 120. This gate is the standing record
of why that is refused: a coverage report that omits what it cannot price reads
as full coverage, and the estate's own rule is that an absent figure is declared,
never dropped and never zeroed.

INVARIANTS
============
  I1  EVERY row gets exactly one verdict, in the order given. **No row is ever
      dropped** — this is the one that matters.
  I2  an ABSENT verdict carries the registry's own message, naming the identity
      it looked for, and carries NO cost numbers at all
  I3  NEEDS_SHARE_PRICE is never reported as ABSENT: a registered per-share
      schedule with no price given is a missing INPUT, not a missing schedule,
      and conflating them would send someone to register what is registered
  I4  the tally sums to the row count, and `report_line` says ZERO out loud when
      nothing is priceable
  I5  a PRICED row has a point at every grid size, and a floor at each

PLANTS — each must go RED
==========================
  --plant-drop-unpriceable    filter the unpriceable rows out (step 8's pin)
  --plant-absent-as-zero      report an unpriceable row at 0.0 bps
  --plant-conflate-share-price  report NEEDS_SHARE_PRICE as ABSENT
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402
from adaptive_apex.prospecting import cost_coverage as cc                # noqa: E402

AS_OF = dt.date(2026, 9, 26)
#: The rows a world may draw as REGISTERED are the schedules that COVER `AS_OF`,
#: not every schedule the registry has ever held. *Dated 2026-10-16 (F12,
#: addendum 772):* SPY.US, EURUSD.FOREX and XAUUSD.FOREX were registered that
#: day effective that day; drawn undated, SPY's per-share row was labelled
#: NEEDS_SHARE_PRICE while the registry correctly answered `CostScheduleAbsent`
#: for 2026-09-26, and I3 went RED on a true answer. The label was wrong, not
#: the mechanism; the invariants I1–I5 are unchanged.
REGISTERED = [(s.instrument_id, s.venue, s.needs_share_price)
              for s in build_default_registry().schedules
              if s.effective_from <= AS_OF
              and (s.effective_to is None or AS_OF < s.effective_to)]


def world(rng: random.Random) -> dict:
    """A targeting table mixing registered rows, per-share rows and unknowns."""
    rows, expect = [], []
    for _ in range(rng.randrange(1, 25)):
        pick = rng.random()
        if pick < 0.35:
            inst, venue, per_share = rng.choice(REGISTERED)
            give_price = rng.random() < 0.5
            rows.append({"instrument": inst, "venue": venue,
                         "asset_class": "crypto" if venue == "kraken" else "equity"})
            if per_share and not give_price:
                expect.append(cc.NEEDS_SHARE_PRICE)
            else:
                expect.append(cc.PRICED)
            if per_share and give_price:
                rows[-1]["_price"] = 10.0
        else:
            rows.append({"instrument": f"UNK{rng.randrange(10**6)}-USD",
                         "venue": rng.choice(["kraken", "ibkr"]),
                         "asset_class": rng.choice(["crypto", "equity"])})
            expect.append(cc.ABSENT)
    prices = {r["instrument"]: r.pop("_price") for r in rows if "_price" in r}
    return {"rows": rows, "expect": expect, "prices": prices}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"rows": 0, cc.PRICED: 0, cc.ABSENT: 0, cc.NEEDS_SHARE_PRICE: 0,
               "zero_worlds": 0}

    for _ in range(worlds):
        w = world(rng)
        cov = cc.coverage_for(w["rows"], as_of=AS_OF, share_prices=w["prices"])
        counted["rows"] += len(w["rows"])

        # ---- I1: one verdict per row, in order, none dropped
        if len(cov) != len(w["rows"]):
            fails["I1"].append(("dropped rows", len(cov), len(w["rows"])))
            continue
        for got, row in zip(cov, w["rows"]):
            if (got.instrument, got.venue) != (row["instrument"], row["venue"]):
                fails["I1"].append(("order", got.instrument, row["instrument"]))

        for got, want in zip(cov, w["expect"]):
            counted[got.status] = counted.get(got.status, 0) + 1
            # ---- I3: the two absences are not conflated
            if want == cc.NEEDS_SHARE_PRICE and got.status == cc.ABSENT:
                fails["I3"].append((got.instrument, "share price read as absent"))
            if want == cc.ABSENT and got.status != cc.ABSENT:
                fails["I2"].append((got.instrument, "unpriceable not ABSENT",
                                    got.status))
            # ---- I2: an absence carries a reason and no numbers
            if got.status != cc.PRICED:
                if not got.reason:
                    fails["I2"].append((got.instrument, "no reason given"))
                if got.points_bps or got.floors_bps:
                    fails["I2"].append((got.instrument, "carries cost numbers"))
                if got.status == cc.ABSENT and got.instrument not in got.reason:
                    fails["I2"].append((got.instrument, "reason omits identity"))
            else:
                # ---- I5: a point and a floor at every grid size
                for size in cc.SIZE_GRID_USD:
                    if size not in (got.points_bps or {}):
                        fails["I5"].append((got.instrument, "missing size", size))
                    if size not in (got.floors_bps or {}):
                        fails["I5"].append((got.instrument, "missing floor", size))

        # ---- I4: the tally is complete and ZERO is said out loud
        t = cc.tally(cov)
        if t["targeted"] != len(w["rows"]):
            fails["I4"].append(("targeted", t["targeted"], len(w["rows"])))
        if (t[cc.PRICED] + t[cc.ABSENT] + t[cc.NEEDS_SHARE_PRICE]
                != t["targeted"]):
            fails["I4"].append(("statuses do not sum", t))
        line = cc.report_line(cov)
        if t[cc.PRICED] == 0:
            counted["zero_worlds"] += 1
            if "ZERO" not in line:
                fails["I4"].append(("zero not said out loud", line[:90]))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=800)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-drop-unpriceable", action="store_true")
    ap.add_argument("--plant-absent-as-zero", action="store_true")
    ap.add_argument("--plant-conflate-share-price", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    real = cc.coverage_for
    if a.plant_drop_unpriceable:
        planted.append("drop-unpriceable")
        cc.coverage_for = lambda rows, **kw: [c for c in real(rows, **kw)
                                              if c.priceable]
    if a.plant_absent_as_zero:
        planted.append("absent-as-zero")

        def zeroed(rows, **kw):
            import dataclasses
            out = []
            for c in real(rows, **kw):
                if not c.priceable:
                    c = dataclasses.replace(
                        c, status=cc.PRICED,
                        points_bps={s: 0.0 for s in cc.SIZE_GRID_USD},
                        floors_bps={s: 0.0 for s in cc.SIZE_GRID_USD})
                out.append(c)
            return out
        cc.coverage_for = zeroed
    if a.plant_conflate_share_price:
        planted.append("conflate-share-price")

        def conflated(rows, **kw):
            import dataclasses
            return [dataclasses.replace(c, status=cc.ABSENT)
                    if c.status == cc.NEEDS_SHARE_PRICE else c
                    for c in real(rows, **kw)]
        cc.coverage_for = conflated

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC cost coverage — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['rows']} rows: {c[cc.PRICED]} priced, {c[cc.ABSENT]} absent, "
          f"{c[cc.NEEDS_SHARE_PRICE]} awaiting a share price; "
          f"{c['zero_worlds']} all-zero worlds")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c[cc.NEEDS_SHARE_PRICE] == 0:
        print("  WARNING: no share-price case drawn — I3 says nothing")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
