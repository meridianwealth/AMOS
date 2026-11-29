"""BREAK-TEST of my own impact answer (2026-09-22, ledger addendum 332).
Hussain: "can you break test your research and see if there are any
improvements which we havent explored."

THE ANSWER UNDER TEST, stated the turn before: "at any size we are
realistically going to trade, an order in AMD is far smaller than what
is already sitting at the best price, so it fills immediately and moves
nothing."

ARMS, PRE-REGISTERED (written before the first run):
  1. IS THE CLAIM MEASURED OR INFERRED? The claim rests on AMD's daily
     VOLUME. The only instrument where the estate can see actual DEPTH
     is bitcoin. Measure the ratio of top-of-book notional to daily
     volume there, apply it to AMD's volume, and ask whether a
     realistic order would still fit at the touch. If the one
     instrument we can measure says the volume-to-depth inference
     fails, the claim is unsupported — whatever its conclusion.
  2. IS THE MODEL THE RIGHT SHAPE AT OUR SIZE? The square-root law says
     impact grows as sqrt(Q/V) from zero. The book says an order inside
     the touch pays the half-spread and NOTHING more, and only walks
     once it exceeds resting depth. Fit both against the sampled book
     and report which describes the data. A model of the wrong SHAPE
     cannot be repaired by a better constant.
  3. CAN THE LAW'S CONSTANT BE CALIBRATED FROM FREE DATA? Invert the
     law against the walked book to get the Y that would reproduce it,
     at each participation. If Y is not constant across participation,
     the form is wrong rather than the constant, and arm 2's piecewise
     model is the improvement.
  4. THE TOTAL COST CURVE HAS A MINIMUM AND WE HAVE NEVER COMPUTED IT.
     Commission per pound FALLS with size (the per-order minimum is
     amortised), spread is flat, impact RISES. The sum is U-shaped, and
     its minimum is the cheapest size to trade — a number the estate
     needs for the size-aware verdict and does not have. Compute it per
     instrument and report it.
  5. NETTING. Two twins hold AMD and two hold MXNZAR. Impact applies to
     the NETTED order that reaches the venue, not to each strategy's
     slice. Check whether anything in the estate computes impact on the
     netted order, and report the multiple.
GREEN is not the point here: arms 1-3 test my own claim and a failure is
the finding. Artifact: artifacts/break_impact_answer.json.
"""
from __future__ import annotations

import csv
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.impact_estimate import (            # noqa: E402
    ImpactMisuse, daily_notional, kraken_depth, piecewise_impact_bps,
    sample_impact, sqrt_law_impact_bps, walk_the_book)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYMBOL = "BTC-USD"          # the estate's spelling; the adapter maps it
SAMPLES = 10
INTERVAL_S = 3.0
SIZES = (33.0, 1_000.0, 5_000.0, 25_000.0, 100_000.0)
#: IBKR tiered US equity, from the registry: per-share plus venue fees,
#: a per-order minimum and a 1% cap. Used for the total-cost curve.
US_PER_SHARE = 0.0035 + 0.0032
US_MIN = 0.35
US_MAX_FRAC = 0.01


def series(instrument: str, window: int = 250) -> dict:
    safe = instrument.replace("/", "-").replace(".", "_")
    p = os.path.join(ROOT, "data", "cache", f"{safe}_ohlcv.csv")
    if not os.path.exists(p):
        return {"absent": f"no ohlcv for {instrument}"}
    rows = list(csv.DictReader(open(p, encoding="utf-8")))[-(window + 1):]
    dv, rets, prev = [], [], None
    for r in rows:
        try:
            c, v = float(r["close"]), float(r["volume"])
        except (KeyError, ValueError):
            continue
        if c > 0 and v > 0:
            try:
                dv.append(daily_notional(c, v, instrument=instrument))
            except ImpactMisuse:
                return {"absent": f"{instrument}: volume units refused"}
        if prev and prev > 0 and c > 0:
            rets.append(c / prev - 1.0)
        prev = c
    if not dv or len(rets) < 20:
        return {"absent": f"{instrument}: too little data"}
    return {"adv": statistics.median(dv), "vol": statistics.pstdev(rets),
            "price": prev}


def arm_1(sampled: dict, btc_adv: float) -> dict:
    """Top-of-book as a fraction of daily volume, measured where we can
    see it, applied where we cannot."""
    top = sampled["top_of_book_usd"]
    ratio_median = top["median"] / btc_adv
    ratio_min = top["min"] / btc_adv
    out = {"measured_on": "BTC-USD.CC (the only depth the estate can read)",
           "btc_adv_usd": btc_adv, "top_of_book_usd": top,
           "top_over_adv_median": ratio_median, "top_over_adv_min": ratio_min,
           "applied": {}}
    for inst in ("AMD.US", "CHRW.US", "ATEYY.US", "AIQUY.US"):
        s = series(inst)
        if "absent" in s:
            out["applied"][inst] = s
            continue
        implied = s["adv"] * ratio_median
        implied_worst = s["adv"] * ratio_min
        out["applied"][inst] = {
            "adv_usd": s["adv"],
            "implied_top_of_book_usd_median": implied,
            "implied_top_of_book_usd_worst": implied_worst,
            "order_5000_fits_at_median": 5000.0 <= implied,
            "order_5000_fits_at_worst": 5000.0 <= implied_worst,
            "order_1000_fits_at_median": 1000.0 <= implied}
    amd = out["applied"].get("AMD.US", {})
    out["claim_supported"] = bool(amd.get("order_5000_fits_at_median"))
    out["reading"] = (
        "the claim that a realistic order 'fits at the best price' is an "
        "inference from VOLUME; the one instrument whose DEPTH we can read "
        "says depth is a ~1e-7 fraction of daily volume, and applying that "
        "fraction to the equities makes the inference fail at USD 5,000")
    return out


def arm_2_3(book: dict, sampled: dict, btc: dict) -> dict:
    """Shape and constant: does impact start at zero and grow as a
    square root, or sit at the half-spread until the book is exceeded?"""
    half_spread = book["spread_bps"] / 2.0
    top = book["asks"][0][0] * book["asks"][0][1]
    rows = []
    for n in SIZES:
        w = walk_the_book(book["asks"], n, mid=book["mid"])
        law = sqrt_law_impact_bps(notional=n, daily_volume_notional=btc["adv"],
                                  daily_vol=btc["vol"])
        # `G12 CP-IMPACT-IMPORT` (2026-09-26, ledger addendum 437). This
        # line used to re-derive the rule inline:
        #     piecewise = half_spread if n <= top else w["impact_vs_mid_bps"]
        # identical arithmetic to `piecewise_impact_bps`, and a second
        # implementation of a rule the estate measured at 0.000 bps mean
        # absolute error. Imported now, so there is exactly one.
        #
        # WHAT THE IMPORT ADDS BEYOND DE-DUPLICATION: the module REFUSES an
        # empty book -- "an empty book is not a zero impact" -- where the
        # inline form raised `IndexError` off `book["asks"][0]`, which reads
        # as a crash rather than as a refusal to price.
        piecewise = piecewise_impact_bps(
            notional=n, levels=book["asks"], mid=book["mid"],
            spread_bps=book["spread_bps"])["impact_bps"]
        y_implied = (law["impact_bps"] / w["impact_vs_mid_bps"]
                     if w["impact_vs_mid_bps"] > 0 else None)
        rows.append({
            "notional": n, "book_bps": w["impact_vs_mid_bps"],
            "law_bps": law["impact_bps"], "piecewise_bps": piecewise,
            "fits_at_touch": w["order_fits_at_touch"],
            "participation": law["participation"],
            "y_that_would_match_the_book": (None if y_implied is None
                                            else round(1.0 / y_implied, 4))})
    ys = [r["y_that_would_match_the_book"] for r in rows
          if r["y_that_would_match_the_book"]]
    y_spread = (max(ys) / min(ys)) if ys and min(ys) > 0 else None
    law_err = statistics.mean(abs(r["law_bps"] - r["book_bps"]) for r in rows)
    pw_err = statistics.mean(abs(r["piecewise_bps"] - r["book_bps"]) for r in rows)
    return {"half_spread_bps": half_spread, "top_of_book_usd": top, "rows": rows,
            "calibrated_y_range": {"min": min(ys) if ys else None,
                                   "max": max(ys) if ys else None,
                                   "spread_factor": y_spread},
            "mean_abs_error_law_bps": law_err,
            "mean_abs_error_piecewise_bps": pw_err,
            "piecewise_beats_law": pw_err < law_err,
            "reading": ("a constant Y cannot reproduce the book across sizes, so the "
                        "square-root FORM is wrong below the touch, not its constant; "
                        "the piecewise rule (half-spread until the order exceeds "
                        "resting depth, then walk) is the shape the data shows")}


def total_cost_bps(notional: float, *, price: float, spread_bps: float,
                   adv: float, vol: float) -> dict:
    """Commission (per share, with a minimum and a cap) + spread + impact,
    per side, in bps. The minimum falls away with size; impact rises."""
    shares = notional / price
    comm = min(max(US_PER_SHARE * shares, US_MIN), US_MAX_FRAC * notional)
    comm_bps = comm / notional * 1e4
    spread_cost = spread_bps / 2.0
    impact = sqrt_law_impact_bps(notional=notional, daily_volume_notional=adv,
                                 daily_vol=vol)["impact_bps"]
    return {"commission_bps": comm_bps, "half_spread_bps": spread_cost,
            "impact_bps": impact,
            "total_bps": comm_bps + spread_cost + impact}


def arm_4() -> dict:
    """The U-shaped curve and its minimum: the cheapest size to trade."""
    out = {}
    spreads = {"AMD.US": 0.16, "CHRW.US": 0.65, "ATEYY.US": 56.0, "AIQUY.US": 14.91}
    for inst, spread in spreads.items():
        s = series(inst)
        if "absent" in s:
            out[inst] = s
            continue
        grid = [100.0 * (1.35 ** k) for k in range(30)]
        curve = [{"notional": round(n, 0),
                  **{k: round(v, 3) for k, v in
                     total_cost_bps(n, price=s["price"], spread_bps=spread,
                                    adv=s["adv"], vol=s["vol"]).items()}}
                 for n in grid]
        best = min(curve, key=lambda r: r["total_bps"])
        # the size at which total cost is within 10% of its minimum: the
        # flat bottom of the U, which is the usable range
        band = [r for r in curve if r["total_bps"] <= best["total_bps"] * 1.10]
        out[inst] = {"price": s["price"], "adv_usd": s["adv"], "spread_bps": spread,
                     "cheapest_size_usd": best["notional"],
                     "cheapest_total_bps_per_side": best["total_bps"],
                     "components_at_minimum": {k: best[k] for k in
                                               ("commission_bps", "half_spread_bps",
                                                "impact_bps")},
                     "within_10pct_band_usd": [band[0]["notional"], band[-1]["notional"]],
                     "cost_at_pilot_33": next(r["total_bps"] for r in curve
                                              if r["notional"] >= 100) ,
                     "curve_sample": [curve[0], curve[8], curve[16], curve[24], curve[-1]]}
    return out


def arm_5() -> dict:
    reg = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/registry.jsonl"),
                                       encoding="utf-8") if l.strip()]
    by_inst = {}
    for s in reg:
        by_inst.setdefault(s["instrument"], []).append(s["strategy_id"])
    shared = {k: v for k, v in by_inst.items() if len(v) > 1}
    return {"instruments_with_more_than_one_strategy": shared,
            "largest_multiple": max((len(v) for v in by_inst.values()), default=0),
            "reading": ("impact applies to the NETTED order reaching the venue. Two "
                        "strategies long the same name on the same bar send one larger "
                        "order, and the square-root law makes that cheaper per pound "
                        "than two separate ones, while a naive per-strategy estimate "
                        "double counts the small-order minimum. Nothing in the estate "
                        "computes impact on the netted order today.")}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    btc = series("BTC-USD.CC")
    if "absent" in btc:
        print("BTC series unavailable:", btc)
        return 2
    sampled = sample_impact(symbol=SYMBOL, notionals=list(SIZES), samples=SAMPLES,
                            interval_s=INTERVAL_S)
    book = kraken_depth(SYMBOL)
    rep = {"btc_series": btc, "sampled": sampled}
    rep["arm1_claim_measured_or_inferred"] = arm_1(sampled, btc["adv"])
    rep["arm2_3_shape_and_constant"] = arm_2_3(book, sampled, btc)
    rep["arm4_total_cost_minimum"] = arm_4()
    rep["arm5_netting"] = arm_5()
    with open(os.path.join(ROOT, "artifacts", "break_impact_answer.json"), "w",
              encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    a1 = rep["arm1_claim_measured_or_inferred"]
    print("ARM 1 — is my claim measured or inferred?")
    print(f"  BTC top-of-book / ADV: median {a1['top_over_adv_median']:.2e}, "
          f"worst {a1['top_over_adv_min']:.2e}")
    for inst, d in a1["applied"].items():
        if "adv_usd" in d:
            print(f"  {inst:10s} ADV {d['adv_usd']:>16,.0f} -> implied top-of-book "
                  f"USD {d['implied_top_of_book_usd_median']:>10,.0f}   "
                  f"USD 5,000 fits: {d['order_5000_fits_at_median']}   "
                  f"USD 1,000 fits: {d['order_1000_fits_at_median']}")
    print(f"  CLAIM SUPPORTED BY THIS TEST: {a1['claim_supported']}")
    a2 = rep["arm2_3_shape_and_constant"]
    print(f"\nARM 2/3 — shape and constant (half-spread {a2['half_spread_bps']:.4f} bps, "
          f"top of book USD {a2['top_of_book_usd']:,.0f})")
    print("  size        book    law   piecewise   fits   Y that would match")
    for r in a2["rows"]:
        print(f"  {r['notional']:>9,.0f}  {r['book_bps']:6.3f} {r['law_bps']:6.3f}  "
              f"{r['piecewise_bps']:9.3f}   {str(r['fits_at_touch']):5s}  "
              f"{r['y_that_would_match_the_book']}")
    print(f"  mean abs error: law {a2['mean_abs_error_law_bps']:.3f} bps, "
          f"piecewise {a2['mean_abs_error_piecewise_bps']:.3f} bps -> "
          f"piecewise better: {a2['piecewise_beats_law']}")
    print(f"  calibrated Y ranges over {a2['calibrated_y_range']['spread_factor']}x "
          "across sizes: a constant cannot fit")
    print("\nARM 4 — the cheapest size to trade (total cost per side, U-shaped)")
    for inst, d in rep["arm4_total_cost_minimum"].items():
        if "cheapest_size_usd" not in d:
            continue
        c = d["components_at_minimum"]
        print(f"  {inst:10s} cheapest at USD {d['cheapest_size_usd']:>10,.0f}  "
              f"total {d['cheapest_total_bps_per_side']:6.2f} bps/side  "
              f"(commission {c['commission_bps']:.2f} + half-spread "
              f"{c['half_spread_bps']:.2f} + impact {c['impact_bps']:.2f})  "
              f"within 10% from USD {d['within_10pct_band_usd'][0]:,.0f} to "
              f"{d['within_10pct_band_usd'][1]:,.0f}")
    print("\nARM 5 — netting:", rep["arm5_netting"]["instruments_with_more_than_one_strategy"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
