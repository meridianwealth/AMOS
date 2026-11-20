"""CL-869 (F235): does every decision reader see the order journal as it stands,
and what does each alternative to reading on read cost?

A Kraken journal is appended day by day for 60 days (2 orders per leg per
day). Two worlds:
  * U_fast  — every fill 20-40 s after its bar close (the venue proves FAST
    once 29 fills per leg are in the window, about day 15);
  * D_degrade — FAST for 30 days, then every fill 25-35 MINUTES after its
    bar close (a venue that got slow).
Each day the morning orders land and every reader reads, then the afternoon
orders land and every reader reads again (120 reader-reads a rep):
  * SHIPPED — `execution_delay.reading(live_dir, as_of=day)`, the build;
  * HAND    — the record a session ran by hand on day 20, kept (today's state);
  * LOOP    — refreshed daily by a loop that dies on a random day in 10..50
    and is not noticed (Google SRE: runs are skipped by design; C-grade
    anecdotes: silent death for weeks);
  * TTL7    — HAND's record, read as absent once older than 7 days (an
    a-priori bound, design C; 7 is NOT proposed, it is one point of a sweep);
  * TRUTH   — `execution_delay.report` over the rows held in memory, never
    through the file or the memo: the independent computation.
A reader-day is WRONG when its declared-horizon verdict differs from TRUTH's,
and UNSAFE when it releases more than TRUTH (APPLIES or JUDGED where TRUTH
WAITS, or a measured Kraken delay lower than TRUTH's).

Usage:  py -3.14 scripts/mc_cl869_delay_on_read.py [--reps 20] [--seed N] [--no-write]
        add --plant-hand-run | --plant-memo-on-day-only
Writes `artifacts/mc_cl869_delay_on_read.json`. Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as _dt
import json
import os
import sys
import tempfile

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.runtime import execution_delay as ed  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

R24 = {
    "red": [
        "--plant-hand-run: the readers read the day-20 hand-run record, the shipped state before CL-869 - G1 fails (SHIPPED disagrees with TRUTH)",
        "--plant-memo-on-day-only: the reading memoised on the day alone, so a row appended later that day is not seen - G1 fails",
    ],
    "green": [
        "G1 SHIPPED's verdict and measured Kraken delay equal TRUTH's on every reader-day of every rep, both worlds (0 disagreements)",
        "G2 in D_degrade, HAND is UNSAFE on at least one reader-day in every rep (the exposure the row names is real, not argued)",
        "G3 SHIPPED is never UNSAFE",
    ],
    "same_path": "every reader reads the same journal file the same day; plants change only how SHIPPED reads it",
    "seeds": {"fixed": [869, 870], "fresh": "the run day"},
}

ART = os.path.join(REPO, "artifacts", "mc_cl869_delay_on_read.json")
DAYS = 60
PER_DAY = 2
HAND_DAY = 20
WORLDS = ("U_fast", "D_degrade")
START = calendar.timegm((2026, 9, 1, 0, 0, 0))
TTLS = (1, 3, 7, 14, 30)


def _day(i: int) -> str:
    return _dt.datetime.fromtimestamp(START + 86400 * i, _dt.timezone.utc).strftime("%Y-%m-%d")


def _delay(world: str, day: int, rng) -> float:
    if world == "D_degrade" and day >= 30:
        return float(rng.uniform(1500.0, 2100.0))
    return float(rng.uniform(20.0, 40.0))


def _append_day(log, rows, world, day, rng, clock, ks=range(PER_DAY)):
    for k in ks:
        for leg in (ed.ENTRY, ed.EXIT):
            bar = START + 86400.0 * day + 3600.0 * (2 * k + (leg == ed.EXIT))
            cid = f"{leg}-{day}-{k}"
            clock["t"] = bar + 6.0
            rows.append(log.append(oel.SUBMIT_INTENT, ts_origin=bar + 5.0, durable=False,
                                   client_order_id=cid, venue="kraken", path=leg,
                                   side="BUY", bar_close=bar, clock_skew_s=0.0,
                                   decision_price=100.0))
            fill = bar + _delay(world, day, rng)
            clock["t"] = fill + 1.0
            rows.append(log.append(oel.FILL, ts_origin=fill, durable=False,
                                   client_order_id=cid, price=100.0))


def _view(rec):
    """(verdict, measured Kraken seconds or None) — what a reader decides on."""
    if rec is None:
        return (ed.WAITS_ON_EXECUTION, None)
    v = ((rec.get("horizon_rule") or {}).get("kraken") or {}).get("verdict") or ed.WAITS_ON_EXECUTION
    return (v, fc.measured_latency_s(rec, "kraken")[0])


_RANK = {ed.WAITS_ON_EXECUTION: 0, ed.JUDGED_AT_MEASURED_DELAY: 1, ed.HORIZON_RULE_APPLIES: 2}


def _unsafe(got, truth) -> bool:
    if _RANK.get(got[0], 0) > _RANK.get(truth[0], 0):
        return True
    return got[1] is not None and (truth[1] is None or got[1] < truth[1])


def _truth(rows, day):
    rep = ed.report(rows, as_of_s=ed.day_end_s(_day(day)))
    rep["as_of"] = _day(day)
    return rep


def one_rep(world: str, rng, plant: str) -> dict:
    death = int(rng.integers(10, 51))
    memo = {}
    with tempfile.TemporaryDirectory() as td:
        live = os.path.join(td, "data", "live")
        os.makedirs(live)
        clock = {"t": START}
        log = oel.OrderEventLog(os.path.join(live, "order_events.jsonl"),
                                clock=lambda: clock["t"], run_id="mc")
        rows, hand, loop_rec = [], None, None
        tally = {p: {"wrong": 0, "unsafe": 0} for p in ("SHIPPED", "HAND", "LOOP")}
        tally.update({f"TTL{t}": {"wrong": 0, "unsafe": 0} for t in TTLS})
        for day in range(DAYS):
            # each day: the morning orders land, every reader reads, the
            # afternoon orders land, every reader reads again. A memo keyed on
            # the day alone would hand the second read the first's answer.
            for half in (0, 1):
                _append_day(log, rows, world, day, rng, clock, ks=(half,))
                truth = _view(_truth(rows, day))
                if plant == "hand_run":
                    shipped = hand
                elif plant == "memo_on_day_only":
                    if _day(day) not in memo:
                        memo[_day(day)] = ed.reading(live, as_of=_day(day))
                    shipped = memo[_day(day)]
                else:
                    shipped = ed.reading(live, as_of=_day(day))
                if half == 1 and day == HAND_DAY:
                    hand = _truth(rows, day)
                if day < death:
                    loop_rec = _truth(rows, day) if half == 1 else loop_rec
                readers = {"SHIPPED": shipped, "HAND": hand, "LOOP": loop_rec}
                for t in TTLS:
                    readers[f"TTL{t}"] = hand if hand is not None and day - HAND_DAY <= t else None
                for name, rec in readers.items():
                    got = _view(rec)
                    tally[name]["wrong"] += got != truth
                    tally[name]["unsafe"] += _unsafe(got, truth)
    return {"death_day": death, "tally": tally}


def run(reps: int, seed: int, plant: str) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for w in WORLDS:
        reps_out = [one_rep(w, rng, plant) for _ in range(reps)]
        names = reps_out[0]["tally"].keys()
        out[w] = {n: {"wrong_days_mean": round(float(np.mean([r["tally"][n]["wrong"] for r in reps_out])), 2),
                      "unsafe_days_mean": round(float(np.mean([r["tally"][n]["unsafe"] for r in reps_out])), 2),
                      "reps_with_unsafe": int(sum(r["tally"][n]["unsafe"] > 0 for r in reps_out)),
                      "reps_with_wrong": int(sum(r["tally"][n]["wrong"] > 0 for r in reps_out))}
                  for n in names}
    return {"by_world": out, "reps": reps}


def judge(res: dict) -> dict:
    bw, reps = res["by_world"], res["reps"]
    g1 = all(bw[w]["SHIPPED"]["reps_with_wrong"] == 0 for w in WORLDS)
    g2 = bw["D_degrade"]["HAND"]["reps_with_unsafe"] == reps
    g3 = all(bw[w]["SHIPPED"]["reps_with_unsafe"] == 0 for w in WORLDS)
    return {"G1": g1, "G2": g2, "G3": g3, "green": g1 and g2 and g3}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true", help="seed from --run-day")
    ap.add_argument("--run-day", default=None, help="YYYY-MM-DD, threaded (S8)")
    ap.add_argument("--no-write", action="store_true")
    for p in ("hand-run", "memo-on-day-only"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p.replace("-", "_") for p in ("hand-run", "memo-on-day-only")
                  if getattr(a, f"plant_{p.replace('-', '_')}")), "")
    seed = a.seed
    if a.fresh:
        if not a.run_day:
            ap.error("--fresh needs --run-day")
        seed = int(_dt.date.fromisoformat(a.run_day).strftime("%Y%m%d"))
    res = run(a.reps, seed, plant)
    verdict = judge(res)
    out = {"R24": R24, "seed": seed, "plant": plant or None, "verdict": verdict, **res}
    print(json.dumps({"seed": seed, "plant": plant or None, **verdict,
                      "by_world": res["by_world"]}, indent=1))
    if not a.no_write and not plant:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, default=str), ART)
    if plant:
        return 0 if not verdict["green"] else 1
    return 0 if verdict["green"] else 1


if __name__ == "__main__":
    sys.exit(main())
