"""F283 / CL-1134, CL-1401, CL-1137 gate 2 (pre-registration 2, 54613e71, section 4.1: a creation
series the shipped calculator refuses cannot pass, so it is REDRAWN and counted; nothing else changes) — R-CL1134-1 (PROVISIONAL): which maturation rule
credits the return router without bias, and does the vindication reader carry patch quality?

Pre-registered in research/R-CL1134-router-maturation-legs.md section 4 (commit 7440e7f4),
before this script and before any code. Criteria (a)-(e) and the RED are that section's, verbatim
in substance:
  (a) zero-edge world: O5's credited mean within 0.5 bp/day of the truth at year 5 AND year 7;
  (b) mixed world: the same for O5;
  (c) O1, O3 and O4 each breach 0.5 bp/day at year 7 in at least one world; O2's count reported;
  (d) Q13: 0 credits from a strategy whose triple-penance leg is withheld (every 3rd), and an
      outcome planted one day before max(leg ends) is REFUSED by the shipped MaturedOutcome guard;
  (e) the multiplier is exactly 1.0 with no matured outcome; mixed world, year 7: mean Spearman
      (multiplier, q) >= 0.3.
  RED --plant-proxy: O1 as the shipped rule must fail (b) on at least one seed.

SAME PATH: research.drawdown_limit.calculate (the triple-penance leg),
research.holdout_discipline.mintrl_at_target at RETRY_TARGET_SHARPE_ANNUAL (the MinTRL leg),
prospecting.return_router.MaturedOutcome + ReturnRouter (every O5 credit is constructed through
the guard and routed through a hand_off LOOK join).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.research.drawdown_limit import (  # noqa: E402
    DrawdownLimitMisuse, calculate)
from adaptive_apex.research.holdout_discipline import (  # noqa: E402
    RETRY_TARGET_SHARPE_ANNUAL, mintrl_at_target)
from adaptive_apex.prospecting.return_router import (  # noqa: E402
    MaturedOutcome, ReturnRouter, RouterMisuse)
from adaptive_apex.prospecting.fabric_ledger import FabricEntry, FabricEvent  # noqa: E402

R24 = {
    "red": ["--plant-proxy: O1 (63 periods AND 30 fills, legs stubbed) as the shipped rule; (b) must fail"],
    "green": ["healthy (O5 + F1 + Rd3, R-CL1134-1): criteria (a)-(e) hold for every seed"],
    "same_path": "drawdown_limit.calculate, holdout_discipline.mintrl_at_target, "
                 "return_router.MaturedOutcome / ReturnRouter",
    "seeds": {"fixed": [1134, 1401], "fresh": "the run day as YYYYMMDD"},
}

SD = 0.01
YEARS = 7
T = YEARS * 252
WORLDS = 8
PATCHES = 20
BOUND_BP = 0.5
BASE = _dt.date(2020, 1, 1)
RULES = ("O1", "O2", "O3", "O4", "O5")
REDRAWS = [0]
_COST0 = {k: 0.0 for k in ("tokens", "data_fetch_cost", "compute", "test_budget_trials",
                          "calendar_time", "pilot_capital", "human_attention")}


def _day(d: int) -> str:
    return (BASE + _dt.timedelta(days=int(d))).isoformat()


def _spearman(x, y):
    n = len(x)
    if n < 3:
        return None

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2.0
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    return None if sxx == 0 or syy == 0 else sxy / math.sqrt(sxx * syy)


def multiplier(n_matured: int, n_positive: int) -> float:
    """Rd3: Beta(1,1) posterior mean of 'a matured find was real' over its prior mean."""
    return ((n_positive + 1) / (n_matured + 2)) / 0.5


def world(rng, kind, withhold_every=0):
    qs = [0.0] * PATCHES if kind == "zero" else [rng.uniform(0.1, 0.9) for _ in range(PATCHES)]
    mt = mintrl_at_target(252, 0.0, 3.0, RETRY_TARGET_SHARPE_ANNUAL)
    credits = {r: [] for r in RULES}       # (mature_day, patch, contribution, sid)
    truth = []
    legs_withheld = set()
    guard = {"constructed": 0, "refused_plant": 0, "plants": 0}
    sid_n = 0
    for p in range(PATCHES):
        t = 0
        while True:
            t += int(rng.expovariate(1 / 120))
            if t > 4 * 252:
                break
            sid_n += 1
            sid = f"S{sid_n}"
            real = rng.random() < qs[p]
            sr_true = rng.uniform(0.5, 1.5) if real else -0.2
            sr_c = max(0.3, max(sr_true, 0.0) + 0.8 + rng.gauss(0, 0.3))
            mu_c = sr_c / math.sqrt(252) * SD
            while True:
                dev = [rng.gauss(mu_c, SD) for _ in range(504)]
                try:
                    lim = calculate(dev)
                    break
                except DrawdownLimitMisuse:
                    REDRAWS[0] += 1
            tp = lim.time_under_water_limit_bars
            ddlim = lim.binding_loss
            withheld = bool(withhold_every) and sid_n % withhold_every == 0
            if withheld:
                legs_withheld.add(sid)
            window = int(math.ceil(max(tp, mt)))
            bh = rng.random() < 0.5
            mu = sr_true / math.sqrt(252) * SD
            n = T - t
            eq = peak = 0.0
            retired = None
            rets = []
            fills = 0
            o1 = o4 = None
            s1 = s2 = 0.0
            for d in range(n):
                r = 0.0 if retired is not None else rng.gauss(mu, SD)
                rets.append(r)
                if retired is None:
                    s1 += r
                    s2 += r * r
                    eq += r
                    peak = max(peak, eq)
                    if (bh and d == 0) or (not bh and d % 10 == 0):
                        fills += 1
                    if peak - eq > ddlim:
                        retired = d
                if o1 is None and retired is None and d + 1 >= 63 and fills >= 30:
                    o1 = (t + d, sum(rets[:63]) / 63)
                if o4 is None and retired is None and d >= 30 and d % 21 == 0:
                    k = d + 1
                    m = s1 / k
                    v = s2 / k - m * m
                    if m > 0 and v > 0:
                        sr = m / math.sqrt(v)
                        need = 1 + (1 + 0.5 * sr ** 2) * (1.6448536269514722 / sr) ** 2
                        tp_own = 1.6448536269514722 ** 2 * v / (m * m)
                        if k >= max(need, tp_own):
                            o4 = (t + d, m)
            if o1:
                credits["O1"].append((o1[0], p, o1[1], sid))
            if o4:
                credits["O4"].append((o4[0], p, o4[1], sid))
            if window <= n:
                itt = sum(rets[:window]) / window
                truth.append(itt)
                if not withheld:
                    tp_end, mt_end = _day(t + math.ceil(tp)), _day(t + math.ceil(mt))
                    mo = MaturedOutcome(strategy_id=sid, contribution=itt,
                                        matured_on=_day(t + window),
                                        triple_penance_horizon_end=tp_end,
                                        min_trl_forward_end=mt_end,
                                        membership={f"P{p}": 1.0})
                    guard["constructed"] += 1
                    credits["O5"].append((t + window, p, itt, sid, mo))
                    if guard["plants"] < 3:
                        guard["plants"] += 1
                        try:
                            MaturedOutcome(strategy_id=sid + "-plant", contribution=itt,
                                           matured_on=_day(t + window - 1),
                                           triple_penance_horizon_end=tp_end,
                                           min_trl_forward_end=_day(t + window),
                                           membership={f"P{p}": 1.0})
                        except RouterMisuse:
                            guard["refused_plant"] += 1
                if retired is None or retired >= window:
                    credits["O2"].append((t + window, p, itt, sid))
            if retired is not None and retired < min(window, n):
                credits["O3"].append((t + retired, p, sum(rets[:retired + 1]) / (retired + 1), sid))
            elif window <= n:
                credits["O3"].append((t + window, p, sum(rets[:window]) / window, sid))
    return qs, credits, truth, legs_withheld, guard


def route_o5(credits_o5, by_day):
    """Every O5 credit routed through the shipped router, joined to a hand_off LOOK."""
    rows = [c for c in credits_o5 if c[0] <= by_day]
    entries = [FabricEntry(entry_id=f"H-{c[3]}", event=FabricEvent.LOOK,
                           recorded_on=_day(0), occurred_at=_day(0) + "T00:00:00",
                           patch_id=f"P{c[1]}", stage="hand_off", strategy_id=c[3],
                           cost_vector=_COST0, expected_value=0.0,
                           ev_basis="gate", findings="gate", reason="gate")
               for c in rows]
    router = ReturnRouter()
    for c in rows:
        router.route(c[4], entries)
    return router.apply_at_boundary(boundary_on=_day(by_day)) if router.pending() else {}


def run_seed(seed, shipped):
    rng = random.Random(seed)
    res = {}
    for kind in ("mixed", "zero"):
        agg = {r: {5: [], 7: []} for r in RULES}
        truth_all, sp, sp_e1, withheld_credits = [], [], True, 0
        guard_tot = {"constructed": 0, "refused_plant": 0, "plants": 0}
        routed = 0
        for w in range(WORLDS):
            qs, cr, truth, withheld, guard = world(rng, kind, withhold_every=3 if kind == "mixed" else 0)
            truth_all += truth
            for k in guard_tot:
                guard_tot[k] += guard[k]
            withheld_credits += sum(1 for c in cr["O5"] if c[3] in withheld)
            for r in RULES:
                for y in (5, 7):
                    agg[r][y] += [c[2] for c in cr[r] if c[0] <= y * 252]
            routed += len(route_o5(cr["O5"], T))
            # Rd3 at year 7, on the rule under test's matured outcomes
            src = cr["O1" if shipped == "O1" else "O5"]
            n_m = [0] * PATCHES
            n_p = [0] * PATCHES
            for c in src:
                if c[0] <= T:
                    n_m[c[1]] += 1
                    n_p[c[1]] += 1 if c[2] > 0 else 0
            mult = [multiplier(a, b) for a, b in zip(n_m, n_p)]
            if any(n_m[i] == 0 and mult[i] != 1.0 for i in range(PATCHES)):
                sp_e1 = False
            s = _spearman(mult, qs) if kind == "mixed" else _spearman(mult, list(range(PATCHES)))
            if s is not None:
                sp.append(s)
        t = sum(truth_all) / len(truth_all)
        rows = {}
        for r in RULES:
            rows[r] = {}
            for y in (5, 7):
                xs = agg[r][y]
                m = (sum(xs) / len(xs)) if xs else None
                rows[r][f"y{y}"] = {"n": len(xs), "mean_bp": None if m is None else round(m * 1e4, 3),
                                    "bias_bp": None if m is None else round((m - t) * 1e4, 3)}
        res[kind] = {"truth_bp": round(t * 1e4, 3), "n_truth": len(truth_all), "rules": rows,
                     "spearman_mean": round(sum(sp) / len(sp), 3) if sp else None,
                     "multiplier_exactly_1_when_unmatured": sp_e1,
                     "withheld_credits": withheld_credits, "guard": guard_tot,
                     "patches_routed": routed}
    return res


def _within(row):
    return row["bias_bp"] is not None and abs(row["bias_bp"]) <= BOUND_BP


def criteria(res, shipped):
    s = shipped
    mixed, zero = res["mixed"], res["zero"]
    return {
        "a": _within(zero["rules"][s]["y5"]) and _within(zero["rules"][s]["y7"]),
        "b": _within(mixed["rules"][s]["y5"]) and _within(mixed["rules"][s]["y7"]),
        "c": all(not (_within(mixed["rules"][r]["y7"]) and _within(zero["rules"][r]["y7"]))
                 for r in ("O1", "O3", "O4")),
        "d": (mixed["withheld_credits"] == 0
              and mixed["guard"]["refused_plant"] == mixed["guard"]["plants"] > 0),
        "e": (mixed["multiplier_exactly_1_when_unmatured"] and zero["multiplier_exactly_1_when_unmatured"]
              and (mixed["spearman_mean"] or 0) >= 0.3),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--plant-proxy", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    shipped = "O1" if a.plant_proxy else "O5"
    per = []
    for s in seeds:
        REDRAWS[0] = 0
        r = run_seed(s, shipped)
        per.append({"seed": s, "result": r, "criteria": criteria(r, shipped),
                    "creation_redraws": REDRAWS[0]})
    if a.plant_proxy:
        outcome = ("RED-AS-EXPECTED" if any(not p["criteria"]["b"] for p in per) else "RED-MISSED")
    else:
        outcome = "PASS" if all(all(p["criteria"].values()) for p in per) else "FAIL"
    out = {"gate": "mc_r_cl1134_1b_maturation", "preregistration": ["7440e7f4", "54613e71"], "shipped": shipped,
           "seeds": seeds, "worlds_per_seed": WORLDS, "patches": PATCHES, "bound_bp": BOUND_BP,
           "mintrl_target_annual": RETRY_TARGET_SHARPE_ANNUAL, "r24": R24, "per_seed": per,
           "outcome": outcome}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, a.out)
    print(json.dumps({"outcome": outcome, "criteria": {p["seed"]: p["criteria"] for p in per}}))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
