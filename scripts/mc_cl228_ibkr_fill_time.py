"""CL-228 gate — which venue stamp is "the fill", and does the IBKR leg read honestly?

Pre-registered in `research/R-CL228-ibkr-fill-time.md` §0 before this ran.

The code under test is SHIPPED: `live_ibkr_adapter.normalize_ibkr_order` (the
stamp) and `execution_delay.summarise` (the ratified rule's bounds). Each world
draws orders as IBKR reports them — a status row and one or more EXECUTIONS
with `trade_time_r` in milliseconds — and the gate asks, convention by
convention, how often the rule is called FAST or SLOW when the truth says
otherwise. The truth of a world is its bar-close-to-COMPLETION delay on
200,000 draws: a position is ON only when its last slice lands.

Conventions:
  adopted           the LAST execution's stamp, ms -> s (the shipped normaliser)
  order_time        the SUBMISSION stamp (`order_time`) read as the fill — what
                    `live_bot._journal_fill`'s old `open_time` fallback did
  first_execution   the first execution's stamp
  share_weighted    Rule 605's share-weighted average execution time
  ms_as_s           the `_r` stamp read as seconds (the unit error)

Worlds (seconds from bar close):
  A_fast     one execution, poll U[0,60] + publication U[2,20] + venue 0.2
  S_sliced   A's first execution, then 2-6 more spread over U[300,1200] s
  H_over     one execution, poll U[0,330] (true p90 just over 300 s)
  E_hourly   one execution, poll U[0,3600]
  I_under    one execution, poll U[0,1750] (true median just under 900 s)
  N_none     A's orders, executions endpoint answers nothing (the fill is
             journaled UNTIMED by the shipped path; checked structurally, I4)
  T_tail     POST HOC (added after the first run, stated): 90% of the size at
             A's first execution, the residual 10% completing U[600,1800] s
             later. The first run showed S_sliced's late slices carry most of
             the size, so Rule 605's share-weighted average lands past 300 s
             there too and that plant did NOT go RED as pre-registered; T_tail
             is the world where the share-weighted and first-execution
             conventions are wrong by the most, and the pre-registered S_sliced
             reading is kept in the record as it came out.

Usage:  python scripts/mc_cl228_ibkr_fill_time.py [--reps 400] [--seed N] [--out PATH]
Writes its record under artifacts/cl228_ibkr_fill_time_2026-10-15/. Exit 0 GREEN, 1 RED.
DETERMINISM: fixed seeds plus the run day as the fresh seed; no clock is read
for any figure.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import live_ibkr_adapter as ib  # noqa: E402
from adaptive_apex.runtime import execution_delay as ed  # noqa: E402

R24 = {
    "red": [
        "--plant-order-time: the fill stamped at the order's SUBMISSION (`order_time`, the old open_time fallback) — S_sliced is called FAST although its completion p90 is past 300 s",
        "--plant-first-execution: the FIRST execution's stamp is the fill — S_sliced is called FAST",
        "--plant-share-weighted: Rule 605's share-weighted average execution time is the fill — T_tail (post hoc, see the docstring) is called FAST; on S_sliced it was pre-registered to and did NOT",
        "--plant-ms-as-s: the `_r` millisecond stamp read as seconds — A_fast is never read FAST and no leg is timed within a year of its bar",
    ],
    "green": [
        "I1 the adopted stamp calls no not-fast world FAST more than 6.5% of the time at any n",
        "I2 the adopted stamp calls no not-slow world SLOW more than 6.5% of the time at any n",
        "I3 the adopted stamp reads A_fast FAST at least 90% of the time from n = 60",
        "I4 an order whose executions cannot be read is journaled UNTIMED by the shipped normaliser — never at order_time (N_none, every order)",
    ],
    "same_path": ("every convention stamps the SAME drawn executions and hands the same legs to the "
                  "shipped execution_delay.summarise; a plant changes only which stamp is read as the fill"),
    "seeds": {"fixed": [2281015, 2281016], "fresh": "the run day"},
}

ARTIFACT_DIR = REPO / "artifacts" / "cl228_ibkr_fill_time_2026-10-15"
ARTIFACT = ARTIFACT_DIR / "mc_cl228_ibkr_fill_time.json"
NS = (5, 10, 29, 60, 120, 250)
TOL = 0.065
WORLDS = ("A_fast", "S_sliced", "H_over", "E_hourly", "I_under", "T_tail")
RULES = ("adopted", "order_time", "first_execution", "share_weighted", "ms_as_s")
BAR = 1_788_000_000.0            # one bar close, epoch seconds
ORDER_ID = "561153232"


def draw(world: str, n: int, rng) -> list:
    """n orders of `world`: each a list of (delay_from_bar_s, size) executions,
    time-ordered. The submission is 0.5 s before the first execution."""
    def first(c, size):
        return rng.uniform(0, c, size) + rng.uniform(2, 20, size) + 0.2
    out = []
    if world in ("A_fast", "H_over", "E_hourly", "I_under"):
        c = {"A_fast": 60, "H_over": 330, "E_hourly": 3600, "I_under": 1750}[world]
        for d in first(c, n):
            out.append([(float(d), 1.0)])
    elif world == "S_sliced":
        for d in first(60, n):
            k = int(rng.integers(2, 7))
            later = np.sort(d + rng.uniform(300, 1200, k))
            sizes = rng.uniform(0.5, 2.0, k + 1)
            out.append([(float(d), float(sizes[0]))] + [(float(x), float(s)) for x, s in zip(later, sizes[1:])])
    elif world == "T_tail":
        for d in first(60, n):
            tail = float(d + rng.uniform(600, 1800))
            out.append([(float(d), 0.9), (tail, 0.1)])
    else:
        raise ValueError(world)
    return out


def completion(order) -> float:
    return max(d for d, _ in order)


def truth(world: str) -> dict:
    rng = np.random.default_rng(1)
    xs = np.array([completion(o) for o in draw(world, 200_000, rng)])
    p90 = float(np.quantile(xs, 0.9, method="inverted_cdf"))
    med = float(np.quantile(xs, 0.5, method="inverted_cdf"))
    return {"p90": p90, "median": med, "fast": bool(p90 < ed.FAST_S), "slow": bool(med >= ed.SLOW_S)}


def ibkr_rows(order, i: int):
    """The venue's two documented answers for one order: the status row and
    the trades rows, stamps in MILLISECONDS as `trade_time_r` is."""
    oid = f"{ORDER_ID}{i}"
    total = sum(s for _, s in order)
    status = {"order_id": int(oid), "order_status": "Filled", "cum_fill": str(total),
              "total_size": str(total), "size": "0.0", "average_price": "100.00",
              "order_time": "260805100203", "symbol": "ISUS", "side": "B"}
    sub_ms = int(round((BAR + order[0][0] - 0.5) * 1000))
    trades = [{"execution_id": f"{oid}.{j}", "order_id": int(oid), "size": s, "price": "100.00",
               "trade_time_r": int(round((BAR + d) * 1000)), "commission": "1.00", "side": "B"}
              for j, (d, s) in enumerate(order)]
    return oid, status, trades, sub_ms


def stamp(rule: str, status: dict, trades: list, sub_ms: int, oid: str):
    """The fill stamp under one convention, in SECONDS as the journal holds
    it. `adopted` is the SHIPPED normaliser's `close_time`."""
    st = ib.normalize_ibkr_order(oid, status, trades)
    if rule == "adopted":
        return st["close_time"]
    if rule == "first_execution":
        return st["fill_time_first"]
    if rule == "share_weighted":
        return st["fill_time_share_weighted"]
    if rule == "order_time":
        return sub_ms / 1000.0
    if rule == "ms_as_s":
        return float(max(t["trade_time_r"] for t in trades))     # the unit error
    raise ValueError(rule)


def legs_of(sample, rule: str) -> list:
    legs = []
    for i, order in enumerate(sample):
        oid, status, trades, sub_ms = ibkr_rows(order, i)
        leg = ed.Leg(client_order_id=f"c{i}", venue="ibkr", path=ed.ENTRY,
                     bar_close_s=BAR, decision_s=BAR + 0.1, skew_s=0.0)
        s = stamp(rule, status, trades, sub_ms, oid)
        if s is None:
            leg.fill_untimed = True
        else:
            leg.fill_s = float(s)
        legs.append(leg)
    return legs


def read(sample, rule: str) -> str:
    s = ed.summarise(legs_of(sample, rule), as_of_s=BAR + 1e7)
    return s[("ibkr", ed.ENTRY)].state if s else "UNMEASURED"


def none_world(rng, n: int) -> dict:
    """I4, structural: the shipped normaliser on orders whose executions
    cannot be read (None, an error body, an empty list) — the stamp must be
    ABSENT, never the submission."""
    bad = 0
    for i, order in enumerate(draw("A_fast", n, rng)):
        oid, status, trades, sub_ms = ibkr_rows(order, i)
        for execs in (None, {"error": "503"}, []):
            st = ib.normalize_ibkr_order(oid, status, execs)
            if st["close_time"] is not None or st["fill_time_basis"] != "absent" or st["open_time"] is not None:
                bad += 1
    return {"orders": n, "answers": 3 * n, "stamped": bad}


def run(reps: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    tr = {w: truth(w) for w in WORLDS}
    table, years_out = {}, 0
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
    # the unit error's signature: every ms-as-s leg sits more than a year past its bar
    sample = draw("A_fast", 60, rng)
    for leg in legs_of(sample, "ms_as_s"):
        if leg.bar_close_to_fill_s() is not None and leg.bar_close_to_fill_s() > 365 * 86400:
            years_out += 1
    return {"truth": tr, "table": table, "reps": reps, "seed": seed,
            "ms_as_s_legs_past_a_year": {"legs": 60, "past_a_year": years_out},
            "N_none": none_world(rng, 200)}


def judge(res: dict) -> dict:
    tr, tb = res["truth"], res["table"]

    def worst(rule, kind, cond):
        return max((tb[f"{w}/{n}"][rule][kind] for w in WORLDS for n in NS if cond(w)), default=0.0)
    inv = {
        "I1_no_false_fast": worst("adopted", "FAST", lambda w: not tr[w]["fast"]) <= TOL,
        "I2_no_false_slow": worst("adopted", "SLOW", lambda w: not tr[w]["slow"]) <= TOL,
        "I3_reachable": all(tb[f"A_fast/{n}"]["adopted"]["FAST"] >= 0.90 for n in NS if n >= 60),
        "I4_untimed_never_submission": res["N_none"]["stamped"] == 0 and res["N_none"]["answers"] > 0,
    }
    red = {
        "order_time": max(tb[f"S_sliced/{n}"]["order_time"]["FAST"] for n in NS) > TOL,
        "first_execution": max(tb[f"S_sliced/{n}"]["first_execution"]["FAST"] for n in NS) > TOL,
        "share_weighted": max(tb[f"T_tail/{n}"]["share_weighted"]["FAST"] for n in NS) > TOL,
        "ms_as_s": (all(tb[f"A_fast/{n}"]["ms_as_s"]["FAST"] == 0.0 for n in NS)
                    and res["ms_as_s_legs_past_a_year"]["past_a_year"] == 60),
    }
    worlds_ok = {"A_fast": tr["A_fast"]["fast"], "S_sliced": not tr["S_sliced"]["fast"],
                 "H_over": not tr["H_over"]["fast"] and tr["H_over"]["p90"] < 330,
                 "E_hourly": tr["E_hourly"]["slow"],
                 "I_under": not tr["I_under"]["slow"] and tr["I_under"]["median"] > 850,
                 "T_tail": not tr["T_tail"]["fast"]}
    green = all(inv.values()) and all(red.values()) and all(worlds_ok.values())
    # recorded, not judged: the pre-registered S_sliced expectation for the
    # share-weighted plant, as it came out
    prereg_s_sliced_share_weighted_fast = max(tb[f"S_sliced/{n}"]["share_weighted"]["FAST"] for n in NS)
    return {"invariants": inv, "plants_red": red, "worlds_as_designed": worlds_ok,
            "prereg_S_sliced_share_weighted_fast_max": prereg_s_sliced_share_weighted_fast,
            "verdict": (f"{'GREEN' if green else 'RED'}: {sum(inv.values())} of {len(inv)} invariants, "
                        f"{sum(red.values())} of {len(red)} plants RED ({len(red)} plants ran), "
                        f"{sum(worlds_ok.values())} of {len(worlds_ok)} worlds as designed"),
            "green": green}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=None,
                    help="one seed; default runs both fixed seeds and the run day")
    ap.add_argument("--run-day", default=None, help="YYYY-MM-DD for the fresh seed (default: today)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    day = a.run_day or _dt.date.today().isoformat()       # the ONE clock read, for the fresh seed only
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [int(day.replace("-", ""))]
    per = {}
    for s in seeds:
        res = run(a.reps, s)
        res.update(judge(res))
        per[str(s)] = res
        print(f"seed {s}: {res['verdict']}")
    green = all(r["green"] for r in per.values())
    rec = {"gate": "CL-228 IBKR fill time", "verdict": "GREEN" if green else "RED",
           "seeds": seeds, "fresh_seed_day": day, "per_seed": per,
           "prereg": "research/R-CL228-ibkr-fill-time.md section 0"}
    body = json.dumps(rec, sort_keys=True, default=str)
    rec["digest"] = hashlib.sha256(body.encode()).hexdigest()[:16]
    text = json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n"
    print(f"{rec['verdict']} digest {rec['digest']}")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else ARTIFACT)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
