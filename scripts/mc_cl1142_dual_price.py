"""Gate for R-CL1142-1 (F245 / CL-1142): how a budget line's dual price is
computed, by the line's period — pre-registered in
research/R-CL1142-1-dual-price-four-steps.md section 6, committed before this
script.

  py -3.14 scripts/mc_cl1142_dual_price.py [--root <live tree>] [--out PATH]
  py -3.14 scripts/mc_cl1142_dual_price.py --seed N          # a fresh seed
  ... --plant-carried-price | --plant-lifetime-spend | --plant-skip-day

Arms on a RENEWING (per-day) line: O7r (price 0 by construction), O3r (a
carried demand-fed integrator), O2 (the SHIPPED update_dual_price fed today's
realised spend, elapsed 1), O1 (the SHIPPED rule fed lifetime realised spend
over the quarter, the ceiling compared to lifetime spend). On a PHASE line:
the SHIPPED rule replayed per completed day over the calendar quarter (O7r
clause 2). Every look's gain/cost is 1.0, so a price >= 1 banks the day.
Deterministic: random.Random(seed) only; no clock.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.prospecting.budget_governor import (                   # noqa: E402
    DUAL_MAX_MOVE, DUAL_STEP, BudgetGovernor, BudgetLine, Envelope)
from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES            # noqa: E402
from adaptive_apex.prospecting.phase_calendar import phase_started_on       # noqa: E402
from adaptive_apex.governance import prereg_feasibility as PF               # noqa: E402

R24 = {
    "red": [
        "--plant-carried-price: O7r's renewing price replaced by O3r's carried price; I1 must fail",
        "--plant-lifetime-spend: the phase replay fed lifetime spend, not the phase's; I4 must fail",
        "--plant-skip-day: the stepped object misses one day's update; I6r must fail "
        "(section 8's amendment: I6 re-registered as I6r and I6s)",
    ],
    "green": ["no plant: I1, I4, I5, I6r, I6s hold on every seed; I7 is reported and is not a bar"],
    "same_path": "the shipped BudgetGovernor.update_dual_price and phase_calendar over the same "
                 "drawn world (common random numbers) for every arm",
    "seeds": {"fixed": [1142, 20261211], "fresh": "--seed"},
}
WORLDS, DAYS = 2000, 120
START = _dt.date(2027, 1, 1)
Q = 100000.0                 # the envelope's per-day ceiling
B = 1000.0                   # a phase line's ceiling (the envelope's pilot_capital figure)


def _gov(line: str, ceiling: float) -> BudgetGovernor:
    lines = {k: BudgetLine(ceiling=None, unit="u", basis="gate") for k in BUDGET_TYPES}
    lines[line] = BudgetLine(ceiling=ceiling, unit="u", basis="gate")
    return BudgetGovernor(Envelope(phase="gate", logged_on="gate", lines=lines))


def _date(t: int) -> str:
    return (START + _dt.timedelta(days=t)).isoformat()


def _quarter(t: int):
    """(first day index of t's quarter, the quarter's length in days)."""
    s = _dt.date.fromisoformat(phase_started_on(_date(t)))
    y, m = s.year + (s.month + 2) // 12, (s.month + 2) % 12 + 1
    e = _dt.date(y, m, 1)
    return (s - START).days, (e - s).days


def _loguni(r, lo, hi):
    return math.exp(r.uniform(math.log(lo), math.log(hi)))


# -- worlds -------------------------------------------------------------------

def draw_world(r: random.Random, kind: str, regime: str):
    if kind == "renewing":
        b = _loguni(r, 0.001, 0.5) * Q
        d = [min(0.9 * Q, b * math.exp(r.gauss(0.0, 0.5))) for _ in range(DAYS)]
        if regime == "SUSTAINED":
            s, L, m = r.randint(10, 80), r.randint(5, 30), r.uniform(1.1, 2.0)
            for t in range(s, min(DAYS, s + L)):
                d[t] = m * Q
        elif regime == "SPIKE":
            d[r.randint(5, DAYS - 1)] = r.uniform(1.2, 3.0) * Q
        return d
    rho = [B / _quarter(t)[1] for t in range(DAYS)]
    d = [min(0.9, r.uniform(0.05, 0.9) * math.exp(r.gauss(0.0, 0.3))) * rho[t] for t in range(DAYS)]
    if regime == "OVER-PACE":
        s, L, k = r.randint(5, 40), r.randint(5, 30), r.uniform(1.2, 2.5)
        for t in range(s, min(DAYS, s + L)):
            d[t] = k * rho[t]
    return d


# -- the renewing arms --------------------------------------------------------

def run_renewing(d, arm: str):
    """Returns (served per day, price per day)."""
    g = _gov("data_fetch_cost", Q)
    price, life, served, prices = 0.0, 0.0, [], []
    for t, asked in enumerate(d):
        prices.append(price)
        room = max(0.0, Q - life) if arm == "O1" else Q
        s = 0.0 if price >= 1.0 else min(asked, room)
        served.append(s)
        life += s
        if arm in ("O7r",):
            price = 0.0
        elif arm == "O3r":
            cleared = 0.0 if price >= 1.0 else asked
            price = max(0.0, price + max(-DUAL_MAX_MOVE, min(DUAL_MAX_MOVE,
                                                             DUAL_STEP * (cleared / Q - 1.0))))
        elif arm == "O2":
            price = g.update_dual_price("data_fetch_cost", spend=s, phase_elapsed=1.0)
        elif arm == "O1":
            q0, qn = _quarter(t)
            price = g.update_dual_price("data_fetch_cost", spend=life,
                                        phase_elapsed=(t - q0 + 1) / qn)
    return served, prices


# -- the phase replay (O7r clause 2) ------------------------------------------

def replay_phase_price(spend_by_day, t: int, *, lifetime: bool = False) -> float:
    """The price a governor built for day t reads: a FRESH replay of the
    shipped rule over the completed days of t's quarter, strictly before t."""
    g = _gov("pilot_capital", B)
    q0, qn = _quarter(t)
    p = 0.0
    cum = sum(spend_by_day[:q0]) if lifetime else 0.0
    for j in range(q0, t):
        cum += spend_by_day[j]
        p = g.update_dual_price("pilot_capital", spend=cum, phase_elapsed=(j - q0 + 1) / qn)
    return p


def run_phase(d, *, lifetime=False, skip_day=None):
    """Steps a phase world day by day. Each day's price is the fresh replay;
    beside it, ONE object stepped once per completed day, accumulating spend
    by += in day order as the replay does (I6r, section 8), and a second
    stepped with section 6's sum() (I6s: rounding only)."""
    spent, prices, stepped_prices, summed_prices = [], [], [], []
    g = _gov("pilot_capital", B)
    g2 = _gov("pilot_capital", B)
    life = 0.0
    acc = 0.0
    for t, asked in enumerate(d):
        q0, qn = _quarter(t)
        if t == q0:
            g = _gov("pilot_capital", B)            # the phase restarts its price
            g2 = _gov("pilot_capital", B)
            if not lifetime:
                acc = 0.0
        price = replay_phase_price(spent, t, lifetime=lifetime)
        prices.append(price)
        stepped_prices.append(g.dual_prices["pilot_capital"])
        summed_prices.append(g2.dual_prices["pilot_capital"])
        s = 0.0 if price >= 1.0 else min(asked, max(0.0, B - life))
        spent.append(s)
        life += s
        acc += s
        if skip_day is None or t != skip_day:
            g.update_dual_price("pilot_capital", spend=acc, phase_elapsed=(t - q0 + 1) / qn)
        cum = sum(spent[:t + 1]) if lifetime else sum(spent[q0:t + 1])
        g2.update_dual_price("pilot_capital", spend=cum, phase_elapsed=(t - q0 + 1) / qn)
    return spent, prices, stepped_prices, summed_prices


def first_over_pace(spent, d):
    """First day (index) on which the cumulative phase spend exceeds the pace."""
    for t in range(DAYS):
        q0, qn = _quarter(t)
        if sum(spent[q0:t + 1]) > B * (t - q0 + 1) / qn:
            return t
    return None


# -- the live record (reported only) ------------------------------------------

def record_arm(root):
    if not root:
        return {"read": False}
    from adaptive_apex.prospecting.fabric_ledger import FabricLedger
    days = {}
    for e in FabricLedger.read_all(Path(root) / "data" / "prospecting" / "fabric_ledger.jsonl"):
        on = e.recorded_on[:10]
        days.setdefault(on, 0.0)
        ev = getattr(e.event, "value", str(e.event))
        c = float((e.cost_vector or {}).get("data_fetch_cost", 0) or 0)
        if c:
            days[on] += c
        elif ev == "ACQUISITION_FETCH" and ("-acqfetch-failed-" in e.entry_id
                                            or "-acqfetch-refused-" in e.entry_id):
            days[on] += 1.0
    d = [days[k] for k in sorted(days)]
    served, prices = run_renewing(d, "O7r")
    return {"read": True, "days": len(d), "demand": sum(d), "served": sum(served),
            "days_price_positive": sum(1 for p in prices if p > 0), "max_day": max(d)}


# -- one seed -----------------------------------------------------------------

def run_seed(seed: int, root, plant: dict) -> dict:
    # Section 10 (o4e): the deciding inputs' decision counts, read from the
    # design alone, BEFORE any world is drawn or scored.
    n_phase = sum(1 for w in range(WORLDS) if w % 2 == 1)
    feas = PF.require_inputs({"I6r": PF.times_entry(n_phase),
                              "I6s": PF.times_entry(n_phase * DAYS)})
    r = random.Random(seed)
    renew_regimes, phase_regimes = ("SLACK", "SUSTAINED", "SPIKE"), ("SLACK", "OVER-PACE")
    i1_fail, served_tot, refused_tot, pos_days = 0, {}, {}, {}
    o3r_less = sustained_n = 0
    phase_slack_days = phase_slack_pos = 0
    i5_n = i5_ok = 0
    i6_fail = 0
    i6s_days = 0
    for w in range(WORLDS):
        if w % 2 == 0:
            regime = renew_regimes[(w // 2) % 3]
            d = draw_world(r, "renewing", regime)
            res = {a: run_renewing(d, a) for a in ("O7r", "O3r", "O2", "O1")}
            if plant["carried_price"]:
                res["O7r"] = res["O3r"]
            base = sum(res["O7r"][0])
            for a, (sv, pr) in res.items():
                key = f"{regime}/{a}"
                served_tot[key] = served_tot.get(key, 0.0) + sum(sv)
                refused_tot[key] = refused_tot.get(key, 0.0) + sum(d) - sum(sv)
                pos_days[key] = pos_days.get(key, 0) + sum(1 for p in pr if p > 0)
                if a != "O7r" and sum(sv) > base + 1e-9:
                    i1_fail += 1
            if regime == "SUSTAINED":
                sustained_n += 1
                o3r_less += sum(res["O3r"][0]) < base - 1e-9
        else:
            regime = phase_regimes[(w // 2) % 2]
            d = draw_world(r, "phase", regime)
            skip = r.randint(1, DAYS - 2) if plant["skip_day"] else None
            spent, prices, stepped, summed = run_phase(d, lifetime=plant["lifetime_spend"],
                                                       skip_day=skip)
            i6_fail += any(abs(a - b) > 0.0 for a, b in zip(prices, stepped))
            i6s_days += sum(1 for a, b in zip(prices, summed)
                            if (a > 0) != (b > 0) or (a >= 1.0) != (b >= 1.0))
            key = f"PHASE-{regime}"
            pos_days[key] = pos_days.get(key, 0) + sum(1 for p in prices if p > 0)
            if regime == "SLACK":
                phase_slack_days += DAYS
                phase_slack_pos += sum(1 for p in prices if p > 0)
            else:
                t0 = first_over_pace(spent, d)
                if t0 is not None and t0 + 3 < DAYS:
                    i5_n += 1
                    i5_ok += any(p > 0 for p in prices[t0 + 1:t0 + 4])
    i4 = phase_slack_pos / phase_slack_days if phase_slack_days else 0.0
    i5 = i5_ok / i5_n if i5_n else 0.0
    inv = {
        "I1": {"worlds_where_a_carried_arm_served_more": i1_fail, "pass": i1_fail == 0},
        "I4": {"phase_slack_price_positive_share": round(i4, 5), "pass": i4 <= 0.01},
        "I5": {"over_pace_priced_within_3_days": round(i5, 4), "worlds": i5_n, "pass": i5 >= 0.95},
        "I6r": {"worlds_replay_differs_from_stepped": i6_fail, "pass": i6_fail == 0},
        "I6s": {"days_sum_rounding_changes_sign_or_banking": i6s_days, "pass": i6s_days == 0},
    }
    return {
        "seed": seed, "worlds": WORLDS, "days": DAYS, "feasibility": feas,
        "preregistration": ["eb7e1675", "b5590be4", "2b098ddb"],
        "plant": [k for k, v in plant.items() if v] or None,
        "invariants": inv,
        "I7_reported": {
            "served": {k: round(v) for k, v in sorted(served_tot.items())},
            "refused_by_ceiling": {k: round(v) for k, v in sorted(refused_tot.items())},
            "price_positive_days": dict(sorted(pos_days.items())),
            "sustained_worlds_where_O3r_served_less_than_O7r": f"{o3r_less}/{sustained_n}",
            "live_record_through_O7r": record_arm(root),
        },
        "verdict": "PASS" if all(v["pass"] for v in inv.values()) else "FAIL",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out")
    ap.add_argument("--plant-carried-price", action="store_true")
    ap.add_argument("--plant-lifetime-spend", action="store_true")
    ap.add_argument("--plant-skip-day", action="store_true")
    a = ap.parse_args()
    plant = {"carried_price": a.plant_carried_price, "lifetime_spend": a.plant_lifetime_spend,
             "skip_day": a.plant_skip_day}
    rows = []
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        rows.append(run_seed(s, a.root, plant))
        print(json.dumps(rows[-1], sort_keys=True), flush=True)
    verdict = "PASS" if all(r["verdict"] == "PASS" for r in rows) else "FAIL"
    print(verdict)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        text = json.dumps({"gate": "scripts/mc_cl1142_dual_price.py", "R24": R24,
                           "feasibility": rows[0]["feasibility"],     # section 12: top level
                           "runs": rows, "verdict": verdict}, indent=1, sort_keys=True)
        print("record:", write_record(text + "\n", a.out))


if __name__ == "__main__":
    main()
