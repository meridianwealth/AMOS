r"""GATE for fault `CL-207` — a published cost block's round trip is a ROUND TRIP.

Cluster `F10-LOOP-COST-INPUT`, last open row, folded 2026-10-13.

    py -3.14 scripts/mc_cl207_cost_block_unit.py
    py -3.14 scripts/mc_cl207_cost_block_unit.py --record artifacts/<dir>/result.json

THE DEFECT THIS GATE EXISTS TO KEEP OUT
========================================
`prospecting/cost_coverage.coverage_for` asked the registry for `side="BUY"`
alone and `cost_block` published that ONE LEG as `round_trip_bps` and
`round_trip`. Measured on HEAD before the fix, against T2's own dial at USD
1,000 as of 2026-10-12: CHFZAR.FOREX 20.85 against 41.71, BTC-USD and XRP-USD
80.0 against 160.0, ISUS 20.0 against 40.0, AMD.US 3.78 against 7.7782.

WHY THE PLANTS MATTER MORE THAN THE INVARIANTS HERE
====================================================
The obvious fix — `2 x BUY` — is WRONG, and a gate that only asked "is the
round trip bigger than one leg" would pass it. Part B measures the error:
doubling the buy leg understates the round trip by up to 17.9% because SEC
Section 31 and FINRA TAF are SELL-only, always in the permissive direction.
Each plant must turn at least one invariant RED and the verdict says **how many
plants actually ran**, because a gate once claimed "GREEN with every plant RED"
having run none.

WHAT CANNOT BE PLANTED, SAID RATHER THAN FAKED
===============================================
Two of the fix's properties — that a round-trip band is RESOLVED only when both
legs are, and that `unmeasured` is the union over both legs — cannot be planted
against the live registry, because all ten registered schedules agree on
`resolved` and on `unmeasured` across both legs at every grid size (Part B
measures and reports that agreement). A plant that cannot change the answer is
not a plant. Those two are pinned structurally instead, in
`tests/test_cost_block_round_trip_unit.py`.

DETERMINISM: no clock (`AS_OF` is fixed), no randomness, no network. Every
figure comes from `execution/cost_registry.build_default_registry()`.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.execution.cost_surface import surface
from adaptive_apex.governance import gate_report
from adaptive_apex.prospecting import cost_coverage as cc
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

#: The day every figure is resolved at — the day `CL-207` was measured, so this
#: gate and the fault row price the same thing. `R1 — chosen a priori`.
AS_OF = dt.date(2026, 10, 12)

#: Stated inputs for the per-share (IBKR tiered) schedules, which refuse
#: without a price. Not quotes: every verdict here is a RELATIONSHIP between
#: two readers handed the same input.
SHARE_PRICES = {"AMD.US": 160.0, "CHRW.US": 100.0,
                "AIQUY.US": 30.0, "ATEYY.US": 12.0}

ARTIFACT = "artifacts/cl207_cost_block_unit_2026-10-13/result.json"


def _rows(reg):
    # F118 / CL-421 (2026-10-28, a sec 46.3 builder repair predicted in its own
    # earlier commit): only the pairs a schedule COVERS at AS_OF. A schedule
    # registered after the pinned date (EURUSD.FOREX, SPY.US and XAUUSD.FOREX,
    # effective 2026-10-16) is not a block this world can price: listing it
    # raised CostScheduleAbsent before any invariant ran. The set is exactly
    # the landing commit's (e5250932).
    return [{"instrument": i, "venue": v, "asset_class": "registered"}
            for i, v in sorted({(s.instrument_id, s.venue)
                                for s in reg.schedules
                                if s.effective_from <= AS_OF
                                and (s.effective_to is None or AS_OF < s.effective_to)})]


def _blocks(reg, size):
    return cc.publish_cost_blocks(_rows(reg), as_of=AS_OF, notional_usd=size,
                                  share_prices=SHARE_PRICES, registry=reg)


# ------------------------------------------------------------- the invariants

def invariants(reg) -> list:
    """Six checks over every registered schedule at every grid size.

    Each returns (id, ok, detail). A check that could not run returns ok=None
    and says why — never True.
    """
    out = []
    sizes = list(cc.SIZE_GRID_USD)

    # I1 — the block agrees with T2's own oracle, exactly.
    bad, n = [], 0
    for size in sizes:
        for (inst, _v), b in _blocks(reg, size).items():
            d = resolve_cost_dial(instrument=inst, on=AS_OF, notional_usd=size,
                                  registry=reg,
                                  share_price_usd=SHARE_PRICES.get(inst))
            if not isinstance(d, CostDial):
                bad.append(f"{inst}@{size:.0f}: T2 refused a PRICED block")
                continue
            n += 1
            want = d.at_notional["total_round_trip_bps"]
            if b["round_trip_bps"] is None or abs(b["round_trip_bps"] - want) > 1e-9:
                bad.append(f"{inst}@{size:.0f}: {b['round_trip_bps']} vs {want}")
    out.append(("I1_agrees_with_t2_dial", not bad and n > 0,
                f"{n} cells checked; {len(bad)} disagree" + (f" {bad[:4]}" if bad else "")))

    # I2 — the round trip is the two legs summed, and both legs are published.
    bad, n = [], 0
    for size in sizes:
        for (inst, _v), b in _blocks(reg, size).items():
            if b["buy_bps"] is None or b["sell_bps"] is None:
                bad.append(f"{inst}@{size:.0f}: a leg is not published")
                continue
            n += 1
            if abs(b["buy_bps"] + b["sell_bps"] - b["round_trip_bps"]) > 1e-9:
                bad.append(f"{inst}@{size:.0f}: legs do not sum")
    out.append(("I2_legs_sum_and_are_published", not bad and n > 0,
                f"{n} cells; {len(bad)} bad" + (f" {bad[:4]}" if bad else "")))

    # I3 — it is not ONE leg (the fault itself).
    bad, n = [], 0
    for size in sizes:
        for (inst, _v), b in _blocks(reg, size).items():
            n += 1
            if b["buy_bps"] is not None and abs(
                    b["round_trip_bps"] - b["buy_bps"]) <= 1e-9:
                bad.append(f"{inst}@{size:.0f}: round trip == BUY leg")
    out.append(("I3_not_one_leg", not bad and n > 0,
                f"{n} cells; {len(bad)} halved" + (f" {bad[:4]}" if bad else "")))

    # I4 — it is not the buy leg DOUBLED, wherever the legs differ.
    bad, asym = [], 0
    for size in sizes:
        for (inst, _v), b in _blocks(reg, size).items():
            if b["buy_bps"] is None or abs(b["buy_bps"] - b["sell_bps"]) <= 1e-9:
                continue
            asym += 1
            if abs(b["round_trip_bps"] - 2.0 * b["buy_bps"]) <= 1e-9:
                bad.append(f"{inst}@{size:.0f}: round trip == 2 x BUY")
    out.append(("I4_not_the_buy_leg_doubled",
                (not bad and asym >= 8) if asym else None,
                f"{asym} asymmetric-leg cells; {len(bad)} doubled"
                + (f" {bad[:4]}" if bad else "")))

    # I5 — the fraction and the bps are one quantity.
    bad, n = [], 0
    for size in sizes:
        for (inst, _v), b in _blocks(reg, size).items():
            n += 1
            if b["round_trip"] is None or abs(
                    b["round_trip"] - b["round_trip_bps"] / 1e4) > 1e-15:
                bad.append(f"{inst}@{size:.0f}: fraction drifts from bps")
    out.append(("I5_fraction_equals_bps", not bad and n > 0,
                f"{n} cells; {len(bad)} drifted" + (f" {bad[:4]}" if bad else "")))

    # I6 — a correct round trip is still NOT a band (G08 untouched).
    bad, n = [], 0
    for (inst, _v), b in _blocks(reg, cc.BLOCK_NOTIONAL_USD).items():
        n += 1
        if b["can_answer_r6"] or b["width_bps"] is not None \
                or cc.band_from_block(b) is not None:
            bad.append(f"{inst}: a registry point is being read as a band")
    out.append(("I6_priced_block_supports_no_band", not bad and n > 0,
                f"{n} blocks; {len(bad)} leaked" + (f" {bad[:4]}" if bad else "")))

    # I7 — EACH PUBLISHED LEG IS THE REGISTRY'S OWN FIGURE FOR THAT SIDE.
    # Added after RUNNING this gate: the `buy_leg_doubled` plant also wrote the
    # buy figure into `sell_points_bps`, so the published legs were internally
    # consistent and I4 skipped the row as "symmetric". I1 still caught it, but
    # I4's claim — *not the buy leg doubled* — was weaker than it read, which is
    # a false invariant and the thing this programme has been bitten by
    # eighteen times. The legs are now checked AGAINST THE REGISTRY, not
    # against each other.
    bad, n = [], 0
    for size in sizes:
        for (inst, venue), b in _blocks(reg, size).items():
            legs = {s: surface(instrument_id=inst, venue_id=venue,
                               account_class="retail_spot", side=s,
                               size_usd=size, as_of=AS_OF, known_by=None,
                               share_price_usd=SHARE_PRICES.get(inst),
                               registry=reg, fee_state_root=None).point_bps
                    for s in ("BUY", "SELL_TO_CLOSE")}
            n += 1
            if b["buy_bps"] is None or abs(b["buy_bps"] - legs["BUY"]) > 1e-9:
                bad.append(f"{inst}@{size:.0f}: BUY {b['buy_bps']} vs "
                           f"{legs['BUY']}")
            if b["sell_bps"] is None or abs(
                    b["sell_bps"] - legs["SELL_TO_CLOSE"]) > 1e-9:
                bad.append(f"{inst}@{size:.0f}: SELL {b['sell_bps']} vs "
                           f"{legs['SELL_TO_CLOSE']}")
    out.append(("I7_each_leg_is_the_registrys_own_figure", not bad and n > 0,
                f"{n} cells; {len(bad)} wrong" + (f" {bad[:4]}" if bad else "")))

    # I8 — the round-trip FLOOR is the two legs' floors summed, never one
    # doubled. Added after running this gate found `round_trip_floor_doubled`
    # going GREEN: a plant no invariant can catch is not a plant, and the floor
    # is part of the mechanism (`R-CL207-3`), so it is gated rather than
    # excused.
    bad, asym = [], 0
    for size in sizes:
        for c in cc.coverage_for(_rows(reg), as_of=AS_OF,
                                 share_prices=SHARE_PRICES, registry=reg):
            if c.status != cc.PRICED:
                continue
            sell = surface(instrument_id=c.instrument, venue_id=c.venue,
                           account_class="retail_spot", side="SELL_TO_CLOSE",
                           size_usd=size, as_of=AS_OF, known_by=None,
                           share_price_usd=SHARE_PRICES.get(c.instrument),
                           registry=reg, fee_state_root=None)
            want = c.floors_bps[size] + sell.worst_case_floor_bps
            if abs(c.round_trip_floors_bps[size] - want) > 1e-9:
                bad.append(f"{c.instrument}@{size:.0f}: "
                           f"{c.round_trip_floors_bps[size]} vs {want}")
            if abs(sell.worst_case_floor_bps - c.floors_bps[size]) > 1e-9:
                asym += 1
    out.append(("I8_round_trip_floor_is_the_legs_summed",
                (not bad and asym >= 8) if asym else None,
                f"{asym} asymmetric-floor cells; {len(bad)} wrong"
                + (f" {bad[:4]}" if bad else "")))
    return out


def _verdict(items) -> str:
    if any(ok is False for _n, ok, _d in items):
        return "RED"
    if any(ok is None for _n, ok, _d in items):
        return "INCONCLUSIVE"
    return "GREEN"


# ------------------------------------------------------------------ the plants

def _plant_rows(fn):
    """Wrap `coverage_for` so each PRICED row comes back mutated by `fn`."""
    real = cc.coverage_for

    def patched(*a, **kw):
        return [fn(c) if c.status == cc.PRICED else c for c in real(*a, **kw)]
    return real, patched


def _plant_block(fn):
    real = cc.cost_block

    def patched(c, **kw):
        b = real(c, **kw)
        return fn(c, b)
    return real, patched


def _one_leg(c):
    """The HEAD defect: the round trip is the BUY leg."""
    return dataclasses.replace(c, round_trip_bps_by_size=dict(c.points_bps))


def _doubled(c):
    """The obvious fix, which is wrong wherever the legs differ."""
    return dataclasses.replace(
        c, round_trip_bps_by_size={k: 2.0 * v for k, v in c.points_bps.items()},
        sell_points_bps=dict(c.points_bps))


def _doubled_honest_legs(c):
    """The doubling WITHOUT also faking the sell leg — the variant I4 is for.
    Kept alongside `_doubled` because the two fail different invariants, and
    running the gate is what showed they are not the same plant."""
    return dataclasses.replace(
        c, round_trip_bps_by_size={k: 2.0 * v for k, v in c.points_bps.items()})


def _legs_do_not_sum(c):
    """A round trip that is neither leg nor their sum."""
    return dataclasses.replace(
        c, round_trip_bps_by_size={k: v + 1.0
                                   for k, v in c.round_trip_bps_by_size.items()})


def _floor_doubled(c):
    """The round-trip floor taken as the buy floor doubled."""
    return dataclasses.replace(
        c, round_trip_floors_bps={k: 2.0 * v for k, v in c.floors_bps.items()})


def _fraction_halved(_c, b):
    """Unit drift between the two published fields."""
    if b["round_trip"] is not None:
        b = dict(b)
        b["round_trip"] = b["round_trip"] / 2.0
    return b


def _band_leak(_c, b):
    """A registry POINT published as a zero-width band — G08's own error."""
    if b["round_trip_bps"] is not None:
        b = dict(b)
        b["can_answer_r6"] = True
        b["width_bps"] = 0.0
    return b


#: (name, where, fn, what it must break). `where` is "rows" or "block".
PLANTS = [
    ("one_leg_the_head_defect", "rows", _one_leg,
     "I1 (half T2's figure) and I3 (round trip == BUY leg)"),
    ("buy_leg_doubled", "rows", _doubled,
     "I1 on the US equities and I7 (it writes the BUY figure into the SELL "
     "leg, which is why I4 alone could not see it)"),
    ("legs_do_not_sum", "rows", _legs_do_not_sum,
     "I1 and I2 (the published legs no longer add to the published total)"),
    ("buy_leg_doubled_without_faking_the_sell_leg", "rows", _doubled_honest_legs,
     "I1 and I4 (the legs still differ, so the doubling is visible as one)"),
    ("round_trip_floor_doubled", "rows", _floor_doubled,
     "I8 (the round-trip floor taken as the buy floor doubled)"),
    ("fraction_halved", "block", _fraction_halved,
     "I5 (the bps and the fraction stop being one quantity)"),
    ("point_published_as_a_zero_width_band", "block", _band_leak,
     "I6 (a point estimate read as a band, G08)"),
]


def run_plants(reg) -> list:
    out = []
    for name, where, fn, expect in PLANTS:
        if where == "rows":
            real, patched = _plant_rows(fn)
            cc.coverage_for = patched
        else:
            real, patched = _plant_block(fn)
            cc.cost_block = patched
        try:
            items = invariants(reg)
        finally:
            if where == "rows":
                cc.coverage_for = real
            else:
                cc.cost_block = real
        red = [n for n, ok, _d in items if ok is False]
        out.append({"plant": name, "verdict": _verdict(items), "ran": True,
                    "invariants_red": red, "expected": expect})
    return out


# ------------------------------------------- Part B: the measurement on record

def part_b(reg) -> dict:
    """The doubling error and the leg agreement, measured — the figures the
    research note and `R-CL207-1` rest on, so the artifact carries them rather
    than a session's transcript."""
    rows, agree = [], {"resolved_agree": 0, "unmeasured_agree": 0, "cells": 0}
    for size in cc.SIZE_GRID_USD:
        for r in _rows(reg):
            inst, venue = r["instrument"], r["venue"]
            legs = [surface(instrument_id=inst, venue_id=venue,
                            account_class="retail_spot", side=s,
                            size_usd=size, as_of=AS_OF, known_by=None,
                            share_price_usd=SHARE_PRICES.get(inst),
                            registry=reg, fee_state_root=None)
                    for s in ("BUY", "SELL_TO_CLOSE")]
            b, s_ = legs
            rt = b.point_bps + s_.point_bps
            rows.append({
                "instrument": inst, "size_usd": size,
                "buy_bps": round(b.point_bps, 6),
                "sell_bps": round(s_.point_bps, 6),
                "round_trip_bps": round(rt, 6),
                "two_x_buy_bps": round(2.0 * b.point_bps, 6),
                "doubling_error_pct": round(100.0 * (2.0 * b.point_bps - rt) / rt, 4),
                "buy_floor_bps": round(b.worst_case_floor_bps, 6),
                "sell_floor_bps": round(s_.worst_case_floor_bps, 6),
            })
            agree["cells"] += 1
            agree["resolved_agree"] += int(b.resolved == s_.resolved)
            agree["unmeasured_agree"] += int(
                tuple(b.unmeasured) == tuple(s_.unmeasured))
    worst = max(rows, key=lambda r: abs(r["doubling_error_pct"]))
    return {
        "cells": rows,
        "worst_doubling_error": {
            "instrument": worst["instrument"], "size_usd": worst["size_usd"],
            "pct": worst["doubling_error_pct"],
            "note": ("negative means 2 x BUY is BELOW the true round trip — "
                     "the permissive direction. SEC Section 31 and FINRA TAF "
                     "are SELL-only."),
        },
        "leg_band_agreement": agree,
        "why_two_properties_are_unplantable": (
            "resolved and unmeasured agree between the legs on "
            f"{agree['resolved_agree']} and {agree['unmeasured_agree']} of "
            f"{agree['cells']} cells, so a plant on either cannot change any "
            "answer. Pinned structurally in "
            "tests/test_cost_block_round_trip_unit.py instead."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", default=None,
                    help=f"write the record (default: scratch; the record is "
                         f"{ARTIFACT})")
    args = ap.parse_args(argv)

    reg = build_default_registry()
    items = invariants(reg)
    verdict = _verdict(items)
    plants = run_plants(reg)
    b = part_b(reg)

    reds = [p for p in plants if p["verdict"] == "RED"]
    ran = sum(1 for p in plants if p["ran"])
    all_red = len(reds) == len(plants)

    body = {
        "gate": "mc_cl207_cost_block_unit",
        "fault": "CL-207",
        "cluster": "F10-LOOP-COST-INPUT",
        "as_of": str(AS_OF),
        "verdict": verdict,
        "invariants": [{"id": n, "ok": ok, "detail": d} for n, ok, d in items],
        "plants": plants,
        "plants_run": ran,
        "plants_red": len(reds),
        "part_b": b,
        "summary": (
            f"{verdict}: {sum(1 for _n, ok, _d in items if ok)} of "
            f"{len(items)} invariants hold; {len(reds)} of {len(plants)} "
            f"plants RED with {ran} of {len(plants)} plants actually RUN"),
    }
    text = json.dumps(body, indent=1, sort_keys=True, default=str)
    out = gate_report.write_record(text, args.record or ARTIFACT)

    print(body["summary"])
    for n, ok, d in items:
        print(f"  {'OK  ' if ok else ('????' if ok is None else 'FAIL')} {n}: {d}")
    for p in plants:
        print(f"  plant {p['plant']:38s} {p['verdict']:12s} red={p['invariants_red']}")
    print(f"  worst doubling error: {b['worst_doubling_error']['instrument']} "
          f"at USD {b['worst_doubling_error']['size_usd']:.0f} "
          f"{b['worst_doubling_error']['pct']}%")
    print(f"  record: {out}")
    return 0 if (verdict == "GREEN" and all_red and ran == len(plants)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
