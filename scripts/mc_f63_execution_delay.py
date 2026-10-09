"""The F63 gate — CL-197: is the bar-close-to-fill delay MEASURED honestly?

The ratified declared-horizon rule (ledger addendum 665, 2026-10-09) turns on
"the measured bar-close-to-fill delay is under about 5 minutes" and "15
minutes or more". This gate asks whether `runtime/execution_delay.summarise`
— the REAL code, on synthetic legs — calls the estate FAST or SLOW only when
it is, at every sample size the first live months can produce, and whether the
simpler readings the threshold derivation named (a point median, a point p90)
would have.

PRE-REGISTERED (written before the first run, 2026-10-09):
* The truth of a world is its delay distribution read on 200,000 draws, with an
  order that never fills counted as never executed (infinitely slow). FAST:
  true p90 < 300 s. SLOW: true median >= 900 s.
* I1  the adopted rule calls a NOT-fast world FAST at most 6.5% of the time, in
      every world and at every n (5% plus two Monte Carlo standard errors at
      400 repetitions).
* I2  the adopted rule calls a NOT-slow world SLOW at most 6.5% of the time.
* I3  in the clearly fast world, the adopted rule reads FAST at least 90% of
      the time once n >= 60: the bound must be reachable, or it is a refusal
      dressed as a measurement.
* I4  the adopted rule never reads FAST below 29 orders (the order-statistic
      floor) — structural, so the gate checks it rather than trusts it.
* Plants must each RED on the world named for them.

The worlds (seconds; the delay is bar close to fill):
  A_fast       poll cadence U[0,60] + publication U[2,20] + venue 0.2
  B_border     poll cadence U[0,280] + publication U[2,20] + venue 0.2 (p90 just under 300)
  C_tail       A, but 15% of orders wait U[600,1800] (a stalled cycle)
  D_censor     A, but 15% of orders never fill (cancelled at 1,800 s)
  E_hourly     poll cadence U[0,3600] (the tester's hourly cycle) — SLOW
  F_between    poll cadence U[0,1200] — neither FAST nor SLOW
  H_over       poll cadence U[0,330] — true p90 just OVER 300 s: the hardest
               world for a false FAST (added after the first run showed every
               other not-fast world far from the line, so I1 was near vacuous)
  I_under      poll cadence U[0,1750] — true median just UNDER 900 s: the
               hardest world for a false SLOW
  G_no_close   E's delay, but the decision carries NO bar-close stamp (the live
               tick path today): only decision-to-fill (~0.5 s) is on record

Usage:  python scripts/mc_f63_execution_delay.py [--reps 400] [--seed N] [--no-write]
Writes `artifacts/mc_f63_execution_delay.json`. Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime import execution_delay as ed  # noqa: E402

R24 = {
    "red": [
        "--plant-point-median: FAST read off the point median of filled delays (the derivation's first-named statistic) — C_tail is called FAST although its p90 is past 300 s",
        "--plant-point-p90: FAST read off the point p90 of filled delays — C_tail at small n (the p90 is the sample maximum) and H_over at every n are called FAST on luck",
        "--plant-drop-censored: orders that never filled are dropped before the bound (Lo, MacKinlay & Zhang's survivorship) — D_censor is called FAST",
        "--plant-lower-as-exact: a decision with no bar-close stamp counts its decision-to-fill as the whole delay — G_no_close is called FAST although its true median is 30 minutes",
    ],
    "green": [
        "I1 the adopted bound calls no not-fast world FAST more than 6.5% of the time at any n",
        "I2 the adopted bound calls no not-slow world SLOW more than 6.5% of the time at any n",
        "I3 the adopted bound reads A_fast FAST at least 90% of the time from n = 60",
        "I4 the adopted bound never reads FAST below 29 orders",
    ],
    "same_path": "plants and twins hand the same synthetic legs to the same execution_delay.summarise; each plant changes one reading (the statistic, the censoring, or the bar-close stamp)",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "the run day"},
}

ART = os.path.join(REPO, "artifacts", "mc_f63_execution_delay.json")
NS = (5, 10, 29, 60, 120, 250)
TOL = 0.065
WORLDS = ("A_fast", "B_border", "C_tail", "D_censor", "E_hourly", "F_between",
          "G_no_close", "H_over", "I_under")


def draw(world: str, n: int, rng) -> list:
    """n legs of `world`: (delay or None, censored_at or None, has_close).

    Delay is bar close to fill; None with `censored_at` set is an order that
    never filled."""
    def base(c, size):
        return rng.uniform(0, c, size) + rng.uniform(2, 20, size) + 0.2
    out = []
    if world in ("A_fast", "B_border", "E_hourly", "F_between", "G_no_close",
                 "H_over", "I_under"):
        c = {"A_fast": 60, "B_border": 280, "E_hourly": 3600,
             "F_between": 1200, "G_no_close": 3600, "H_over": 330,
             "I_under": 1750}[world]
        for d in base(c, n):
            out.append((float(d), None, world != "G_no_close"))
    elif world == "C_tail":
        d = base(60, n)
        stall = rng.random(n) < 0.15
        d[stall] = rng.uniform(600, 1800, int(stall.sum()))
        out = [(float(x), None, True) for x in d]
    elif world == "D_censor":
        d = base(60, n)
        never = rng.random(n) < 0.15
        out = [(None, 1800.0, True) if nv else (float(x), None, True)
               for x, nv in zip(d, never)]
    elif world == "J_degrade":
        # time-ordered: the first 92% at A's cadence, the newest 8% at the
        # hourly one — the loop got slower and the estate has not noticed
        k = max(1, int(round(0.08 * n)))
        out = ([(float(x), None, True) for x in base(60, n - k)]
               + [(float(x), None, True) for x in base(3600, k)])
    else:
        raise ValueError(world)
    return out


def truth(world: str) -> dict:
    rng = np.random.default_rng(1)
    xs = np.array([d if d is not None else np.inf for d, _, _ in draw(world, 200_000, rng)])
    p90 = float(np.quantile(xs, 0.9, method="inverted_cdf"))
    med = float(np.quantile(xs, 0.5, method="inverted_cdf"))
    # an infinite quantile (orders that never fill) is written as the string
    # "inf": json has no infinity, and NaN would read as a number
    return {"p90": p90 if np.isfinite(p90) else "inf",
            "median": med if np.isfinite(med) else "inf",
            "fast": bool(p90 < ed.FAST_S), "slow": bool(med >= ed.SLOW_S)}


def legs_of(sample, *, plant: str = "") -> list:
    """Synthetic legs through the module's own `Leg`. The decision is taken
    at a fixed point; the bar closed `delay - venue_part` before the fill."""
    legs = []
    for i, (d, cens, has_close) in enumerate(sample):
        if plant == "drop_censored" and d is None:
            continue
        bar_close = 1_000_000.0
        decision = bar_close + (max(0.0, d - 0.5) if d is not None else 30.0)
        leg = ed.Leg(client_order_id=f"c{i}", venue="kraken", path=ed.ENTRY,
                     bar_close_s=bar_close if has_close else None,
                     decision_s=decision, skew_s=0.0)
        if plant == "lower_as_exact" and not has_close:
            leg.bar_close_s = decision
        if d is not None:
            leg.fill_s = bar_close + d
        else:
            leg.end_s = bar_close + cens
        legs.append(leg)
    return legs


def read(sample, rule: str) -> str:
    """FAST / SLOW / other, under one reading."""
    exact = [d for d, _, hc in sample if d is not None and hc]
    if rule in ("point_median", "point_p90"):
        if not exact:
            return "UNMEASURED"
        q = 0.5 if rule == "point_median" else 0.9
        v = ed._point_quantile(exact, q)
        return ed.FAST if v < ed.FAST_S else (ed.SLOW if v >= ed.SLOW_S else ed.BETWEEN)
    plant = {"drop_censored": "drop_censored", "lower_as_exact": "lower_as_exact"}.get(rule, "")
    s = ed.summarise(legs_of(sample, plant=plant), as_of_s=2_000_000.0)
    return s[("kraken", ed.ENTRY)].state if s else "UNMEASURED"


RULES = ("adopted", "point_median", "point_p90", "drop_censored", "lower_as_exact")


def degrade(reps: int, rng) -> dict:
    """POST HOC (added after the pre-registration, stated): J_degrade, where
    the PRESENT is slow and 92% of the record is fast. How often does the
    pooled bound still read FAST, and does the trailing window that `report`
    uses stop it? The window here is the newest quarter of the orders."""
    out = {}
    for n in (60, 120, 250):
        pooled = windowed = 0
        for _ in range(reps):
            sample = draw("J_degrade", n, rng)
            legs = legs_of(sample)
            for i, leg in enumerate(legs):        # decision order = draw order
                leg.decision_s = float(i)
                leg.bar_close_s = leg.decision_s
                leg.fill_s = leg.bar_close_s + sample[i][0]
            pooled += ed.summarise(legs, as_of_s=1e9)[("kraken", ed.ENTRY)].state == ed.FAST
            w = ed.summarise(legs, as_of_s=1e9, since_s=float(n - n // 4))
            windowed += w[("kraken", ed.ENTRY)].state == ed.FAST if w else 0
        out[str(n)] = {"pooled_fast": round(pooled / reps, 4),
                       "window_fast": round(windowed / reps, 4)}
    return out


def run(reps: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    tr = {w: truth(w) for w in WORLDS}
    table = {}
    for w in WORLDS:
        for n in NS:
            counts = {r: {"FAST": 0, "SLOW": 0} for r in RULES}
            for _ in range(reps):
                sample = draw(w, n, rng)
                for r in RULES:
                    st = read(sample, r)
                    if st in (ed.FAST, ed.SLOW):
                        counts[r][st] += 1
            table[f"{w}/{n}"] = {r: {k: round(v / reps, 4) for k, v in c.items()}
                                 for r, c in counts.items()}
    return {"truth": tr, "table": table, "reps": reps, "seed": seed,
            "J_degrade_post_hoc": degrade(reps, rng)}


def judge(res: dict) -> dict:
    tr, tb = res["truth"], res["table"]

    def worst(rule, kind, cond):
        return max((tb[f"{w}/{n}"][rule][kind] for w in WORLDS for n in NS if cond(w)),
                   default=0.0)
    inv = {
        "I1_no_false_fast": worst("adopted", "FAST", lambda w: not tr[w]["fast"]) <= TOL,
        "I2_no_false_slow": worst("adopted", "SLOW", lambda w: not tr[w]["slow"]) <= TOL,
        "I3_reachable": all(tb[f"A_fast/{n}"]["adopted"]["FAST"] >= 0.90 for n in NS if n >= 60),
        "I4_floor": all(tb[f"{w}/{n}"]["adopted"]["FAST"] == 0.0 for w in WORLDS for n in NS if n < 29),
    }
    red = {
        "point_median": max(tb[f"C_tail/{n}"]["point_median"]["FAST"] for n in NS) > TOL,
        "point_p90": max(tb[f"{w}/{n}"]["point_p90"]["FAST"] for w in ("C_tail", "H_over")
                         for n in NS) > TOL,
        "drop_censored": max(tb[f"D_censor/{n}"]["drop_censored"]["FAST"] for n in NS) > TOL,
        "lower_as_exact": max(tb[f"G_no_close/{n}"]["lower_as_exact"]["FAST"] for n in NS) > TOL,
    }
    worlds_ok = {"A_fast": tr["A_fast"]["fast"], "B_border": tr["B_border"]["fast"],
                 "C_tail": not tr["C_tail"]["fast"], "D_censor": not tr["D_censor"]["fast"],
                 "E_hourly": tr["E_hourly"]["slow"], "F_between": not tr["F_between"]["fast"]
                 and not tr["F_between"]["slow"], "G_no_close": tr["G_no_close"]["slow"],
                 "H_over": not tr["H_over"]["fast"] and tr["H_over"]["p90"] < 330,
                 "I_under": not tr["I_under"]["slow"] and tr["I_under"]["median"] > 850}
    green = all(inv.values()) and all(red.values()) and all(worlds_ok.values())
    return {"invariants": inv, "plants_red": red, "worlds_as_designed": worlds_ok,
            "verdict": (f"{'GREEN' if green else 'RED'}: {sum(inv.values())} of {len(inv)} "
                        f"invariants, {sum(red.values())} of {len(red)} plants RED "
                        f"({len(red)} plants ran), {sum(worlds_ok.values())} of "
                        f"{len(worlds_ok)} worlds as designed"), "green": green}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    res = run(a.reps, a.seed)
    res.update(judge(res))
    print(json.dumps({k: res[k] for k in ("verdict", "invariants", "plants_red",
                                          "worlds_as_designed", "truth")}, indent=1))
    if not a.no_write:
        os.makedirs(os.path.dirname(ART), exist_ok=True)
        with open(ART, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
    return 0 if res["green"] else 1


if __name__ == "__main__":
    sys.exit(main())
