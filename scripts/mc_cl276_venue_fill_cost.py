"""CL-276 gate — a venue fill's realised cost reaches T2 in the paper sample's
unit, and reaches T-R8 and the CL-258 venue reading as one input.

Pre-registered in `research/R-CL276-venue-fill-cost.md` §0 before this ran.
Planted books and fills only (the live path is closed behind R-CL-21); the
code under test is the SHIPPED `exchange_rate_wire.realised_fill_cost` /
`live_costs` / `live_shortfalls`, `t2_live_run._reference_quote` /
`_venue_fidelity`, `containment.fidelity_digest` and `alerts.rules.
cost_fidelity` (its status read redirected in memory). Nothing here writes a
file except the record, through `write_record`.

Legs (§0): J1 recovery, J2 T-R2 is not the cost, J3 the reference, J4 no
silence, J5 end to end into the CL-258 alert, J6 one input to T-R8.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.testing import exchange_rate_wire as xw  # noqa: E402
from adaptive_apex.testing import containment as ct  # noqa: E402
from adaptive_apex.testing.t2_live_gate import shortfall_vs_twin  # noqa: E402
from adaptive_apex.alerts import rules  # noqa: E402
import t2_live_run as t2  # noqa: E402

R24 = {
    "red": [
        "J2 a reader that takes T-R2's live-minus-twin as the cost",
        "J3 a reference that uses the last price while the venue gave a bid and an ask",
        "J4 a reader that reads a fill with no fee, or no fill, as a zero cost",
        "J5 the venue reading read against the DEPLOYED all-in instead of the pilot's",
    ],
    "green": [
        "J1 the shipped realised_fill_cost recovers the planted cost to 1e-9 bps",
        "J3 the shipped _reference_quote: the midpoint, exact",
        "J4 the shipped live_costs: every row without a cost counted with its reason",
        "J5 the shipped _venue_fidelity at 1x the registry: never decisive, never pages",
    ],
    "same_path": ("each plant is the shipped reader with one thing made wrong, on the same "
                  "planted books, fills and oracle as its twin"),
    "seeds": {"fixed": [2761017, 2761018], "fresh": "the run day"},
}

ARTIFACT_DIR = REPO / "artifacts" / "cl276_venue_fill_cost_2026-10-15"
ARTIFACT = ARTIFACT_DIR / "mc_cl276_venue_fill_cost.json"
FILLS = 2000
WORLDS = 200


class _Dial:
    def __init__(self, total, flat):
        self.at_notional = {"total_round_trip_bps": total, "flat_round_trip_bps": flat}


def _book(rng):
    mid = rng.uniform(5.0, 60000.0)
    half = mid * rng.uniform(0.2, 40.0) / 1e4            # half-spread, 0.2..40 bps
    last = mid + rng.choice((-1.0, 1.0)) * half * rng.uniform(0.0, 1.0)
    return mid, half, last


def _fill(rng, mid, half, side):
    """A planted fill with a KNOWN true cost: half-spread + impact + fee."""
    impact_bps = rng.uniform(0.0, 15.0)
    fee_bps = rng.uniform(0.0, 40.0)
    qty = rng.uniform(0.0001, 50.0)
    sgn = 1.0 if side == "buy" else -1.0
    px = mid + sgn * (half + mid * impact_bps / 1e4)
    fee = fee_bps / 1e4 * px * qty
    truth = fee_bps + (half / mid) * 1e4 + impact_bps
    return px, qty, fee, truth


def run_seed(seed: int) -> dict:
    rng = random.Random(seed)
    r = {"J1_max_err": 0.0, "J2_plant_red": 0, "J3_twin_err": 0.0, "J3_plant_red": 0,
         "J3_plant_opps": 0, "J3_last_bias_bps": [], "J4_fail": 0, "J4_plant_red": 0,
         "J5_fail": 0, "J5_plant_red": 0, "J5_plant_opps": 0, "J6_fail": 0}
    for _ in range(FILLS):
        mid, half, last = _book(rng)
        side = rng.choice(("buy", "sell"))
        px, qty, fee, truth = _fill(rng, mid, half, side)
        got = xw.realised_fill_cost(side=side, fill_px=px, filled_qty=qty, fee=fee,
                                    reference_px=mid)["cost_bps"]
        r["J1_max_err"] = max(r["J1_max_err"], abs(got - truth))
        # J2: T-R2's explicit + implicit, with the twin charging a class rate
        c = rng.choice((5.51, 6.2, 80.0)) / 1e4
        twin = mid * (1 + c) if side == "buy" else mid * (1 - c)
        tr2 = shortfall_vs_twin(decision_price=mid, live_fill=px, twin_fill=twin,
                                fees_bps=fee / (px * qty) * 1e4, filled_qty=qty,
                                ordered_qty=qty, close_after=mid, side=side)
        r["J2_plant_red"] += abs((tr2["explicit"] + tr2["implicit"]) - truth) > 1e-6
        # J3: the shipped reference vs a last-price plant
        ref, basis = t2._reference_quote({"bid": mid - half, "ask": mid + half, "last": last})
        r["J3_twin_err"] = max(r["J3_twin_err"], abs(ref - mid))
        if abs(last - mid) > 1e-12 * mid:
            r["J3_plant_opps"] += 1
            bad = xw.realised_fill_cost(side=side, fill_px=px, filled_qty=qty, fee=fee,
                                        reference_px=last)["cost_bps"]
            r["J3_plant_red"] += abs(bad - truth) > 1e-6
            r["J3_last_bias_bps"].append(bad - truth)
    # J4: rows without a cost
    rows = [{"strategy_id": "S", "fill": None, "fill_why": "no fill within 30 s"},
            {"strategy_id": "S", "reference_px": 100.0, "fill": {"filled": True,
             "avg_fill_price": 100.0, "filled_quantity": 1.0}},
            {"strategy_id": "S", "fill": {"filled": False}},
            {"order": {}, "result": {}}]
    costs, gaps = xw.live_costs(rows)
    r["J4_fail"] += bool(costs) or len(gaps) != 4
    plant = {"S": [0.0] * 3}                                 # a reader that zero-fills
    r["J4_plant_red"] += plant != costs
    # J5 + J6: end to end, per world
    for _ in range(WORLDS):
        total = rng.uniform(4.0, 60.0)
        flat = total * rng.choice((0.0, 0.3, 0.8))
        truth_x = rng.choice((1.0, 3.0))
        n = rng.choice((40, 120))
        live_rows = []
        for _ in range(n):
            mid = rng.uniform(10.0, 1000.0)
            # the venue's true cost per fill: the flat (contractual) + the
            # uncertain part scaled by the truth multiple, with noise
            per_fill = flat / 2 + (total - flat) / 2 * truth_x + rng.gauss(0, 0.3)
            fee_bps = flat / 2
            slip = per_fill - fee_bps
            px = mid * (1 + slip / 1e4)
            live_rows.append({"strategy_id": "S", "side": "buy", "reference_px": mid,
                              "fill": {"filled": True, "avg_fill_price": px,
                                       "filled_quantity": 1.0,
                                       "fee": fee_bps / 1e4 * px}})
        by_sid, without = xw.live_shortfalls(live_rows)
        costs, _ = xw.live_costs(live_rows)
        r["J6_fail"] += by_sid != costs or without != 0
        blk = t2._venue_fidelity(costs["S"], [], _Dial(total, flat))
        status = {"S": {"state": "HOLDING_AT_T1", "pool": {"own": {}},
                        "cost": {"fidelity_venue": blk}}}
        real = rules._read_json
        try:
            rules._read_json = lambda p: {"as_of": "planted", "status": status}
            cands, _ = rules.cost_fidelity("planted")
        finally:
            rules._read_json = real
        unc = blk["uncertain"]["state"]
        if truth_x == 3.0 and flat < total:
            r["J5_fail"] += not (unc == ct.UNDERSTATED and any(":uncertain:" in c.key for c in cands))
        if truth_x == 1.0:
            r["J5_fail"] += bool(cands) or blk["all_in"]["state"] in ct.DECISIVE_STATES
            # plant: read against a DEPLOYED all-in (here 0.4x the pilot's: a
            # bigger size dilutes the flat) — a correct venue reads wrong
            if flat > 0:
                r["J5_plant_opps"] += 1
                bad = t2._venue_fidelity(costs["S"], [], _Dial(total * 0.4, flat * 0.1))
                r["J5_plant_red"] += bad["all_in"]["state"] in ct.DECISIVE_STATES
    b = sorted(r.pop("J3_last_bias_bps"))
    r["J3_last_bias_bps_p50_abs"] = round(sorted(abs(x) for x in b)[len(b) // 2], 4) if b else None
    r["J3_last_bias_bps_max_abs"] = round(max(abs(x) for x in b), 4) if b else None
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYY-MM-DD (fresh seed)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        fresh = int(a.fresh.replace("-", ""))
        if fresh in seeds:
            raise SystemExit(f"the fresh seed {fresh} equals a fixed seed: refused")
        seeds.append(fresh)
    per = {str(s): run_seed(s) for s in seeds}
    twins = []
    for s, r in per.items():
        twins += [("J1 recovery to 1e-9 bps", r["J1_max_err"] < 1e-9),
                  ("J3 midpoint exact", r["J3_twin_err"] < 1e-9),
                  ("J4 counted", r["J4_fail"] == 0),
                  ("J5 end to end", r["J5_fail"] == 0),
                  ("J6 one input", r["J6_fail"] == 0)]
    plants = {
        "J2": {"opportunities": FILLS * len(seeds),
               "red": sum(r["J2_plant_red"] for r in per.values())},
        "J3": {"opportunities": sum(r["J3_plant_opps"] for r in per.values()),
               "red": sum(r["J3_plant_red"] for r in per.values())},
        "J4": {"opportunities": len(seeds), "red": sum(r["J4_plant_red"] for r in per.values())},
        "J5": {"opportunities": sum(r["J5_plant_opps"] for r in per.values()),
               "red": sum(r["J5_plant_red"] for r in per.values())},
    }
    for v in plants.values():
        v["RED"] = v["opportunities"] > 0 and v["red"] == v["opportunities"]
    green = all(ok for _, ok in twins) and all(v["RED"] for v in plants.values())
    rec = {"gate": "CL-276 venue fill cost", "verdict": "GREEN" if green else "RED",
           "seeds": seeds, "per_seed": per,
           "twins": [{"leg": n, "ok": ok} for n, ok in twins], "plants": plants,
           "prereg": "research/R-CL276-venue-fill-cost.md section 0"}
    body = json.dumps(rec, sort_keys=True)
    rec["digest"] = hashlib.sha256(body.encode()).hexdigest()[:16]
    text = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    print(f"{rec['verdict']}: twins {sum(ok for _, ok in twins)}/{len(twins)}, plants RED "
          f"{sum(v['RED'] for v in plants.values())}/4, digest {rec['digest']}")
    for n, ok in twins:
        if not ok:
            print("  TWIN FAILED:", n)
    for k, v in plants.items():
        print(f"  {k}: {v['red']}/{v['opportunities']} RED")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else ARTIFACT)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
