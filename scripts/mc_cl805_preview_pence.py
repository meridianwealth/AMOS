"""CL-805 simulation (F82, G38 CP-PREVIEW-PENCE): does the SHIPPED preview,
`scripts.ibkr_cost_preview.run`, size an order at the notional asked on every
listing, whatever the quote's unit, prefix or first-snapshot state — and do
its two checks (the price unit against the declared one, the venue's priced
amount against the notional) fire on every world built to trip them and on
none that is healthy?

Worlds, each one listing on a stub gateway driven through the shipped `run`:
the money price of a share (log-uniform 0.5 to 5,000), its currency, the unit
the venue quotes in (1, 10 or 100 price units per currency unit), field 31's
prefix (none, C, H), a cold first snapshot or one that never warms, a snapshot
price up to 30% away from the venue's (a previous close on a gap day), and a
notional (log-uniform 50 to 100,000). On top of a healthy world ONE fault may
be applied: the registry declares a unit 10x or 100x off the venue's, or the
venue prices a sized order 10x or 100x under its own quantity-1 answer.

The stub is the estate's reading of the venue, not IBKR's bytes; the registry
read (`declared_listing`) is replaced by the world's declaration here and is
tested on the real table in tests/test_cl805_preview_pence.py.

Research: research/R-CL805-preview-pence.md.

Run:  py -3.14 scripts/mc_cl805_preview_pence.py                  # fixed seeds
      py -3.14 scripts/mc_cl805_preview_pence.py --seed 20261120
      py -3.14 scripts/mc_cl805_preview_pence.py --plant-old-sizing
      py -3.14 scripts/mc_cl805_preview_pence.py --plant-no-size-check
      py -3.14 scripts/mc_cl805_preview_pence.py --plant-no-unit-check
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import scripts.ibkr_cost_preview as P  # noqa: E402

R24 = {
    "red": [
        "--plant-old-sizing: the sizing before CL-805 (one snapshot read, notional over "
        "the snapshot price); it must mis-size the unit-10 and unit-100 worlds and "
        "refuse the cold ones (I1 and I2 below 1.0)",
        "--plant-no-size-check: `size_check` answers OK always; the inconsistent-venue "
        "worlds must then go unseen (I4 = 0.0)",
        "--plant-no-unit-check: `unit_check` answers AGREES always; the wrong-declaration "
        "worlds must then go unseen (I3 = 0.0)",
    ],
    "green": ["healthy worlds, the same draw with no fault: every one sized within the "
              "tolerance (I1 = 1.0), none refused (I2 = 1.0), no check fires (I5 = 1.0), "
              "and the prefix's kind is on every row with a price (I6 = 1.0)"],
    "same_path": "the shipped run() over the same stub gateway, fault applied or not",
    "seeds": {"fixed": [805, 38], "fresh": "--seed"},
}
WORLDS = 2000
KIND = {"": "last", "C": "previous_close", "H": "halted"}


class _R:
    def __init__(self, body):
        self._b, self.status_code = body, 200

    def json(self):
        return self._b

    def raise_for_status(self):
        pass


class Gateway:
    def __init__(self, w):
        self.w, self.snaps = w, 0

    def post(self, url, json=None, timeout=None, **_):
        if url.endswith("auth/status"):
            return _R({"authenticated": True})
        q = json["orders"][0]["quantity"]
        amt = q * self.w["money"] / (1.0 if q == 1 else self.w["shrink"])
        return _R({"amount": {"amount": f"{amt:,.2f} {self.w['ccy']} ({q} Shares)",
                              "commission": "1.06 USD"}})

    def get(self, url, params=None, timeout=None):
        if url.endswith("accounts"):
            return _R({"accounts": ["U0"]})
        self.snaps += 1
        if self.w["cold"] == "never" or (self.w["cold"] == "first" and self.snaps == 1):
            return _R([{"conid": 1}])
        px = self.w["money"] * self.w["unit"] * self.w["drift"]
        return _R([{"31": f"{self.w['prefix']}{px:.4f}"}])


def draw(rng):
    unit = rng.choice((1.0, 10.0, 100.0))
    w = {"money": math.exp(rng.uniform(math.log(0.5), math.log(5000.0))),
         "ccy": rng.choice(("USD", "GBP", "CHF", "KRW")), "unit": unit,
         "prefix": rng.choice(("", "C", "H")),
         "cold": rng.choice(("warm", "warm", "first", "never")),
         "drift": math.exp(rng.uniform(math.log(0.7), math.log(1.3))),
         "notional": math.exp(rng.uniform(math.log(50.0), math.log(100000.0))),
         "declared": rng.choice((unit, unit, None)), "shrink": 1.0, "fault": None}
    fault = rng.choice((None, None, "wrong_unit", "shrink"))
    if fault == "wrong_unit" and w["declared"] is not None:
        w["declared"] = unit * rng.choice((0.01, 0.1, 10.0, 100.0))
        w["fault"] = fault
    elif fault == "shrink":
        w["shrink"] = rng.choice((10.0, 100.0))
        w["fault"] = fault
    return w


def old_sizing(w):
    """The sizing before CL-805, on the same world: ONE snapshot read
    (`last_price`), `qty = round(notional / px, 4)`, and what the venue would
    then price. Returns the venue's amount, or None for the old refusal
    ("no last price in the snapshot; cannot size")."""
    if w["cold"] != "warm":
        return None
    px = w["money"] * w["unit"] * w["drift"]
    return round(w["notional"] / px, 4) * w["money"]


def run(seed, plant=None):
    rng = random.Random(seed)
    P.resolve_conid = lambda *a, **k: ("1", "stub")
    real_size, real_unit = P.size_check, P.unit_check
    if plant == "no-size-check":
        P.size_check = lambda *a, **k: "OK"
    if plant == "no-unit-check":
        P.unit_check = lambda *a, **k: "AGREES"
    tmp = tempfile.mkdtemp(prefix="mc805_")
    sized = [0, 0]; unrefused = [0, 0]; unit_seen = [0, 0]; shrink_seen = [0, 0]
    quiet = [0, 0]; kind_ok = [0, 0]
    try:
        for i in range(WORLDS):
            w = draw(rng)
            if plant == "old-sizing":
                if w["fault"]:
                    continue
                got = old_sizing(w)
                unrefused[0] += got is not None; unrefused[1] += 1
                if got is not None:
                    sized[0] += abs(got / w["notional"] - 1.0) <= 0.31
                    sized[1] += 1
                continue
            P.declared_listing = lambda s, w=w: (w["declared"], w["ccy"])
            try:
                rows = P.run(on="2026-11-20", specs=[("X.LSE", w["notional"])],
                             session=Gateway(w), base="http://stub", timeout=1,
                             configured={}, out_path=os.path.join(tmp, f"{i}.jsonl"),
                             sleep=lambda s: None)
            except P.PreviewRefused:
                rows = None
            fired = P.failed_checks(rows) if rows else []
            if w["fault"] == "wrong_unit":
                if rows and w["cold"] != "never":
                    unit_seen[0] += any("price_unit_check" in f for f in fired)
                    unit_seen[1] += 1
                continue
            if w["fault"] == "shrink":
                shrink_seen[0] += bool(rows) and any("size_check" in f for f in fired)
                shrink_seen[1] += 1
                continue
            unrefused[0] += rows is not None; unrefused[1] += 1
            if rows is None:
                continue
            b = rows[0]
            allowed = P.SIZE_TOLERANCE + 0.5e-4 / b["quantity"]
            sized[0] += abs(b["ordered_amount"] / w["notional"] - 1.0) <= allowed
            sized[1] += 1
            quiet[0] += not fired; quiet[1] += 1
            if b["last_price"] is not None:
                kind_ok[0] += b["price_kind"] == KIND[w["prefix"]]; kind_ok[1] += 1
    finally:
        P.size_check, P.unit_check = real_size, real_unit
    rate = lambda c: (c[0] / c[1]) if c[1] else None                 # noqa: E731
    return {"seed": seed, "plant": plant, "worlds": WORLDS,
            "I1_healthy_sized_as_asked": rate(sized), "I2_healthy_not_refused": rate(unrefused),
            "I3_wrong_unit_named": rate(unit_seen), "I4_inconsistent_venue_named": rate(shrink_seen),
            "I5_healthy_no_check_fires": rate(quiet), "I6_prefix_kind_on_row": rate(kind_ok),
            "n": {"healthy": unrefused[1], "wrong_unit": unit_seen[1],
                  "shrink": shrink_seen[1], "priced": kind_ok[1]}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-old-sizing", action="store_true")
    g.add_argument("--plant-no-size-check", action="store_true")
    g.add_argument("--plant-no-unit-check", action="store_true")
    a = ap.parse_args(argv)
    plant = ("old-sizing" if a.plant_old_sizing else "no-size-check" if a.plant_no_size_check
             else "no-unit-check" if a.plant_no_unit_check else None)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    bad = False
    for s in seeds:
        res = run(s, plant)
        print(json.dumps(res))
        # every run is judged on the same six invariants; a plant must FAIL them
        for key in ("I1_healthy_sized_as_asked", "I2_healthy_not_refused",
                    "I3_wrong_unit_named", "I4_inconsistent_venue_named",
                    "I5_healthy_no_check_fires", "I6_prefix_kind_on_row"):
            if plant == "old-sizing" and key not in ("I1_healthy_sized_as_asked",
                                                     "I2_healthy_not_refused"):
                continue
            bad |= res[key] != 1.0
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
