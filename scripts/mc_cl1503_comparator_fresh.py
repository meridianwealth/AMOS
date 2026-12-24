"""MC gate for F357 / CL-1503 (R-CL1503-1): when is a comparator close too old to stand for a leg's bar date?

Pre-registered in research/R-F357-book-input-records.md section 4 (commit c4d9c29f), before this gate existed.
Arms (pure functions of bar dates and closes, nothing built): O1 today's `leg_comparator_returns` (carry with no
age limit); O2 a fixed k = 3 calendar-day age limit; O3' a close counts for bar d only when dated after the leg's
previous bar. Each arm's comparator is scored through the SHIPPED `s42_instruments.book_series` and `book_gaps`.

    py -3.14 scripts/mc_cl1503_comparator_fresh.py [--seed N ...] [--worlds N]
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import random
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adaptive_apex.health import s42_instruments as S  # noqa: E402

R24 = {"plants": ["one leg's comparator series stops at a bar drawn inside the window while its bar path "
                  "keeps marking"],
       "twin": "the same worlds with no stop: holidays (1-5 trading days, no close and no bar) on 5-day "
               "calendars, 7-day calendars, and leg bar gaps up to 9 days over daily closes",
       "red": ["O1 leaves book_gaps empty on planted worlds (H1)", "O2 k=3 refuses healthy worlds (H4)"],
       "green": ["O3' names every stale leg-date and reads the hold as a hold (H2)",
                 "O3' refuses no healthy world (H3)"],
       "same_path": "the shipped s42_instruments.book_series and book_gaps over each arm's comparator",
       "seeds": {"fixed": [1503, 20261224], "fresh": "passed as a third --seed and recorded"}}

N_LEGS, N_DATES, K_DAYS = 10, 63, 3
START = date(2026, 1, 5)
START_AFTER = "2026-01-04"
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1503_comparator_fresh.json")


def _calendar(rng: random.Random, crypto: bool) -> list:
    days, d = [], START
    while len(days) < N_DATES + 40:
        if crypto or d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    if not crypto:
        for _ in range(rng.randint(0, 3)):
            i, n = rng.randrange(1, len(days) - 6), rng.randint(1, 5)
            del days[i:i + n]
    return [x.isoformat() for x in days[:N_DATES + 1]]


def _world(rng: random.Random, planted: bool):
    legs, comps_in = {}, {}
    stop_leg = rng.randrange(N_LEGS) if planted else None
    for j in range(N_LEGS):
        crypto = rng.random() < 0.5
        cal = _calendar(rng, crypto)
        mu = rng.uniform(-0.004, 0.004)
        px, p = {}, 100.0
        for d in cal:
            p *= 1.0 + rng.gauss(mu, 0.01)
            px[d] = p
        bars = list(cal)
        if not crypto and rng.random() < 1 / 3:     # a leg that skips bars over a daily close
            i = rng.randrange(1, len(bars) - 10)
            del bars[i:i + rng.randint(1, 6)]
        closes = dict(px)
        stop = None
        if j == stop_leg:
            stop = bars[rng.randrange(2, len(bars) - 2)]
            closes = {d: v for d, v in px.items() if d <= stop}
        sid = f"L{j}"
        legs[sid] = [(d, px[d] / px[q] - 1.0) for q, d in zip(bars, bars[1:])]
        comps_in[sid] = (bars, closes, stop)
    return legs, comps_in, stop_leg


def arm_o1(bars, closes):
    return S.leg_comparator_returns(bars, [closes])


def _fresh_comp(bars, closes, ok):
    ks = sorted(closes)
    out, prev = {}, None
    for d in bars:
        if prev is not None:
            ia, ib = bisect.bisect_right(ks, prev), bisect.bisect_right(ks, d)
            if ia and ib and ok(ks[ib - 1], prev, d) and closes[ks[ia - 1]] > 0:
                out[d] = closes[ks[ib - 1]] / closes[ks[ia - 1]] - 1.0
        prev = d
    return out


def arm_o2(bars, closes):
    return _fresh_comp(bars, closes,
                       lambda kd, p, d: (date.fromisoformat(d) - date.fromisoformat(kd)).days <= K_DAYS)


def arm_o3(bars, closes):
    return _fresh_comp(bars, closes, lambda kd, p, d: kd > p)


ARMS = {"O1": arm_o1, "O2_k3": arm_o2, "O3'": arm_o3}


def run(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    tally = {a: {"healthy_refused": 0, "planted_unrecorded": 0, "planted_all_named": 0,
                 "planted_max_abs_excess": 0.0} for a in ARMS}
    for planted in (False, True):
        for _ in range(worlds):
            legs, cin, stop_leg = _world(rng, planted)
            for a, fn in ARMS.items():
                comps = {sid: fn(b, c) for sid, (b, c, _) in cin.items()}
                gaps = S.book_gaps(legs, comps, start_after=START_AFTER)
                if not planted:
                    tally[a]["healthy_refused"] += bool(gaps)
                    continue
                sid = f"L{stop_leg}"
                stop = cin[sid][2]
                stale = [d for d, _ in legs[sid] if d > stop and d > START_AFTER]
                named = {d for d, ids in gaps.items() if sid in ids}
                tally[a]["planted_unrecorded"] += not gaps
                tally[a]["planted_all_named"] += set(stale) <= named
                ser = S.book_series(legs, comps, start_after=START_AFTER)
                ex = abs(sum(b - c for _, b, c in ser) / len(ser)) if ser else 0.0
                tally[a]["planted_max_abs_excess"] = max(tally[a]["planted_max_abs_excess"], ex)
    w = float(worlds)
    t1, t3 = tally["O1"], tally["O3'"]
    return {"seed": seed, "worlds": worlds, "tally": tally,
            "H1": t1["planted_unrecorded"] / w >= 0.99,
            "H2": t3["planted_all_named"] == worlds and t3["planted_max_abs_excess"] <= 1e-12,
            "H3": t3["healthy_refused"] == 0,
            "H4": tally["O2_k3"]["healthy_refused"] / w >= 0.01}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=2000)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + [s for s in (a.seed or []) if s not in R24["seeds"]["fixed"]]
    res = [run(s, a.worlds) for s in seeds]
    verdict = {h: all(r[h] for r in res) for h in ("H1", "H2", "H3", "H4")}
    doc = {"gate": "mc_cl1503_comparator_fresh", "prereg": "c4d9c29f", "R24": R24, "seeds": seeds,
           "results": res, "verdict": verdict}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(doc, indent=1, sort_keys=True) + "\n", OUT)
    for r in res:
        print(r["seed"], {h: r[h] for h in ("H1", "H2", "H3", "H4")}, json.dumps(r["tally"]))
    print("VERDICT", verdict)
    return 0 if all(verdict.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
