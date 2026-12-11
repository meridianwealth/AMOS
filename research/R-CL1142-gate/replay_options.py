"""CL-1142 / R-CL1142-1 step 1: each dual-price option, broken ALONE on the
live record, then on the same record's demand SHAPE scaled up until the
per-day ceiling binds (the live record never binds, so a scale-up is the only
way the record can say whether an option prices scarcity BEFORE the ceiling).

Run: py -3.14 research/R-CL1142-gate/replay_options.py <live repo root>
Read-only. Prints JSON.

Demand per day on the data_fetch_cost line = charged fetches + refused
fetches + FAILED fetches (EODHD: "Failed lookups are charged", CL-1425; the
404 rows certainly reached the vendor, the 'returned nothing' rows may not
have: stated, and the 'charged-only' column shows the line as ledgered).
Option constants: DUAL_STEP 0.25 and DUAL_MAX_MOVE 0.5 are the module's own
(budget_governor.py, chosen a priori, research lane); O5's 0.8 is chosen a
priori here for the break only and is NOT proposed.
"""
import json, sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.prospecting.budget_governor import DUAL_STEP, DUAL_MAX_MOVE
from adaptive_apex.prospecting.phase_calendar import phase_of, phase_started_on
import datetime as dt

Q = 100000.0
led = root / "data" / "prospecting" / "fabric_ledger.jsonl"
charged = defaultdict(float); attempted = defaultdict(float); days = set()
for e in FabricLedger.read_all(led):
    days.add(e.recorded_on[:10])
    ev = getattr(e.event, "value", str(e.event))
    c = float((e.cost_vector or {}).get("data_fetch_cost", 0) or 0)
    if c:
        charged[e.occurred_at] += c; attempted[e.occurred_at] += c
    elif ev == "ACQUISITION_FETCH" and ("-acqfetch-failed-" in e.entry_id
                                        or "-acqfetch-refused-" in e.entry_id):
        attempted[e.occurred_at] += 1.0
days = sorted(days)

def phase_elapsed(on):
    s = dt.date.fromisoformat(phase_started_on(on)); d = dt.date.fromisoformat(on)
    y, m = s.year + (s.month + 2) // 12, (s.month + 2) % 12 + 1
    e = dt.date(y, m, 1)
    return ((d - s).days + 1) / (e - s).days

def smooth(cur, raw):
    tgt = (1 - DUAL_STEP) * cur + DUAL_STEP * raw
    return max(0.0, cur + max(-DUAL_MAX_MOVE, min(DUAL_MAX_MOVE, tgt - cur)))

def run(k):
    out = {}
    for arm in ("O1_hinge_lifetime", "O2_hinge_per_day", "O3_dmd_demand",
                "O4_tick_knapsack", "O5_threshold_0p8", "O3r_dmd_cleared",
                "O7_per_day_zero"):
        price = 0.0; life = 0.0; pos = 0; first_pos = None; served_total = 0.0
        refused = 0.0; first_ref = None; served_gain_days = 0
        for on in days:
            d = attempted.get(on, 0.0) * k
            # the ceiling check each arm's caller makes, then today's price
            if arm == "O1_hinge_lifetime":
                room = max(0.0, Q - life)          # lifetime vs per-day: CL-1424
            else:
                room = Q
            # a positive price banks every look whose gain/cost (1.0 a priori
            # for an acquisition) does not clear it
            if price >= 1.0:
                served = 0.0
            else:
                served = min(d, room)
            if arm == "O4_tick_knapsack" and d > room:
                p_tick = 1.0                        # marginal item's gain/cost
            else:
                p_tick = None
            ref = d - served
            if ref > 0 and price < 1.0:
                refused += ref
                first_ref = first_ref or on
            life += served; served_total += served
            if arm == "O1_hinge_lifetime":
                pe = phase_elapsed(on)
                util = life / (Q * pe)
                price = smooth(price, max(0.0, util - 1.0))
            elif arm == "O2_hinge_per_day":
                price = smooth(price, max(0.0, served / Q - 1.0))
            elif arm == "O3_dmd_demand":
                price = max(0.0, price + max(-DUAL_MAX_MOVE, min(DUAL_MAX_MOVE,
                            DUAL_STEP * (d / Q - 1.0))))
            elif arm == "O3r_dmd_cleared":
                asked = 0.0 if price >= 1.0 else d   # a banked look never asks
                price = max(0.0, price + max(-DUAL_MAX_MOVE, min(DUAL_MAX_MOVE,
                            DUAL_STEP * (asked / Q - 1.0))))
            elif arm == "O7_per_day_zero":
                price = 0.0
            elif arm == "O4_tick_knapsack":
                price = p_tick or 0.0
            else:
                price = smooth(price, max(0.0, served / Q - 0.8))
            if price > 0:
                pos += 1; first_pos = first_pos or on
        out[arm] = {"days_price_positive": pos, "first_price_positive": first_pos,
                    "first_ceiling_refusal": first_ref,
                    "calls_refused_by_ceiling": round(refused),
                    "calls_served": round(served_total),
                    "price_before_first_refusal": bool(first_pos and (not first_ref or first_pos < first_ref))}
    return out

maxd = max(attempted.values())
res = {"days": len(days), "first": days[0], "last": days[-1],
       "max_day_attempted": maxd, "max_day_charged": max(charged.values()),
       "lifetime_attempted": sum(attempted.values()),
       "lifetime_charged": sum(charged.values()),
       "scale_to_bind": Q / maxd,
       "by_scale": {str(k): run(k) for k in (1, 10, round(Q / maxd, 1), 60, 100)}}
print(json.dumps(res, indent=1))
