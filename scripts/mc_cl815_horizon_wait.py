"""CL-815 (F131): does T2's new condition (g) hold the cells addendum 665 says wait?

Ledger addendum 665 (2026-10-09, ratified): at bar sizes of an hour or less a
cell waits on faster execution while its venue's bar-close-to-fill delay is 15
minutes or more, and the 60-minute horizon applies once it is under about 5.
`fill_convention.horizon_wait_reason` reads the verdict
`execution_delay.horizon_rule_state` writes. This gate draws synthetic journals
from `scripts/mc_f63_execution_delay.py`'s worlds (one owner of the worlds),
summarises BOTH legs through `execution_delay.summarise` and `report`'s own
verdict, and asks of each (world, n, bar) how often (g) holds the cell.

Usage:  py -3.14 scripts/mc_cl815_horizon_wait.py [--reps 300] [--seed N] [--no-write]
        add --plant-ignore | --plant-lift-on-measure | --plant-fast-ignored
Writes `artifacts/mc_cl815_horizon_wait.json`. Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.runtime import execution_delay as ed  # noqa: E402
import mc_f63_execution_delay as f63  # noqa: E402

R24 = {
    "red": [
        "--plant-ignore: (g) reads nothing, the shipped state before CL-815 - a truly SLOW world's 15m and 1h cells pass T2",
        "--plant-lift-on-measure: (g) lifts once the delay is MEASURED, R-CL517-2's (f) wording - a SLOW world measured SLOW passes",
        "--plant-fast-ignored: (g) reads only WAITS_ON_EXECUTION - a FAST world's 15m cell is never held for finer data",
    ],
    "green": [
        "I1 on every draw, (g) is exactly addendum 665's table applied to the owner's verdict (0 disagreements)",
        "I2 a truly SLOW world's 15m and 1h cells are released at most 6.5% of draws from n = 60",
        "I3 a 4h or 1d cell is never held by (g)",
        "I4 a truly FAST world (A_fast) holds its 15m cell for finer data and releases its 1h cell, each at least 90% of draws from n = 60",
    ],
    "same_path": "plants and twins read the same summarised legs and the same owner verdict; each plant changes only how (g) reads that verdict",
    "seeds": {"fixed": [20261119, 20261120], "fresh": "the run day"},
}

ART = os.path.join(REPO, "artifacts", "mc_cl815_horizon_wait.json")
NS = (10, 29, 60, 120, 250)
BARS = ("15m", "1h", "4h", "1d")
WORLDS = ("A_fast", "F_between", "E_hourly", "I_under", "C_tail", "D_censor")
TOL = 0.065


def record_of(entry, exit_) -> dict:
    """Both legs of one draw, through the owner's own summary and verdict."""
    legs = []
    for path, sample in ((ed.ENTRY, entry), (ed.EXIT, exit_)):
        for leg in f63.legs_of(sample):
            leg.path = path
            leg.client_order_id = f"{path}-{leg.client_order_id}"
            leg.venue = "kraken"
            legs.append(leg)
    summ = ed.summarise(legs, as_of_s=2_000_000.0)
    return {"as_of": "mc", "summaries": {f"{v}/{p}": s.as_dict() for (v, p), s in summ.items()},
            "horizon_rule": {"kraken": ed.horizon_rule_state(summ, "kraken")}}


def ruled(verdict: str, bar: str) -> bool:
    """Addendum 665's table, written from the ruling's words, not from the code."""
    bar_s = {"15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}[bar]
    if bar_s > 3600:
        return False
    if verdict == ed.JUDGED_AT_MEASURED_DELAY:
        return False
    if verdict == ed.HORIZON_RULE_APPLIES:
        return bar_s < 3600
    return True


def held(rec: dict, bar: str, plant: str) -> bool:
    row = {"instrument": "BTC-USD.CC", "interval": bar}
    if plant == "ignore":
        return False
    if plant == "lift_on_measure":
        return fc.measured_latency_s(rec, "kraken")[0] is None and fc.interval_seconds(bar) <= 3600
    if plant == "fast_ignored":
        v = rec["horizon_rule"]["kraken"]["verdict"]
        return v == ed.WAITS_ON_EXECUTION and fc.interval_seconds(bar) <= 3600
    return fc.horizon_wait_reason(row, rec) is not None


def run(reps: int, seed: int, plant: str) -> dict:
    rng = np.random.default_rng(seed)
    truth = {w: f63.truth(w) for w in WORLDS}
    table, disagree = {}, 0
    for w in WORLDS:
        for n in NS:
            cnt = {b: 0 for b in BARS}
            for _ in range(reps):
                rec = record_of(f63.draw(w, n, rng), f63.draw(w, n, rng))
                v = rec["horizon_rule"]["kraken"]["verdict"]
                for b in BARS:
                    h = held(rec, b, plant)
                    cnt[b] += h
                    disagree += h != ruled(v, b)
            table[f"{w}/{n}"] = {b: round(cnt[b] / reps, 4) for b in BARS}
    return {"truth": truth, "held_rate": table, "disagreements": disagree}


def judge(res: dict) -> dict:
    t, tr = res["held_rate"], res["truth"]
    slow = [w for w in WORLDS if tr[w]["slow"]]
    fast = [w for w in WORLDS if tr[w]["fast"]]
    big = [n for n in NS if n >= 60]
    i2 = [(w, n, b, t[f"{w}/{n}"][b]) for w in slow for n in big for b in ("15m", "1h")
          if 1 - t[f"{w}/{n}"][b] > TOL]
    i3 = [(k, b) for k, row in t.items() for b in ("4h", "1d") if row[b] > 0]
    i4 = [(w, n) for w in fast for n in big
          if t[f"{w}/{n}"]["15m"] < 0.90 or 1 - t[f"{w}/{n}"]["1h"] < 0.90]
    out = {"I1": res["disagreements"] == 0, "I2": not i2, "I3": not i3, "I4": not i4,
           "I2_breaks": i2[:6], "I3_breaks": i3[:6], "I4_breaks": i4[:6],
           "slow_worlds": slow, "fast_worlds": fast}
    out["green"] = all(out[k] for k in ("I1", "I2", "I3", "I4"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true", help="seed from --run-day")
    ap.add_argument("--run-day", default=None, help="YYYY-MM-DD, threaded (S8)")
    ap.add_argument("--no-write", action="store_true")
    for p in ("ignore", "lift-on-measure", "fast-ignored"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p.replace("-", "_") for p in ("ignore", "lift-on-measure", "fast-ignored")
                  if getattr(a, f"plant_{p.replace('-', '_')}")), "")
    seed = a.seed
    if a.fresh:
        if not a.run_day:
            ap.error("--fresh needs --run-day")
        seed = int(_dt.date.fromisoformat(a.run_day).strftime("%Y%m%d"))
    res = run(a.reps, seed, plant)
    verdict = judge(res)
    out = {"R24": R24, "seed": seed, "reps": a.reps, "plant": plant or None,
           "verdict": verdict, **res}
    print(json.dumps({"seed": seed, "plant": plant or None, **{k: verdict[k] for k in
                      ("I1", "I2", "I3", "I4", "green", "I2_breaks", "I4_breaks")},
                      "disagreements": res["disagreements"]}, default=str))
    if not a.no_write and not plant:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, default=str), ART)
    if plant:
        return 0 if not verdict["green"] else 1
    return 0 if verdict["green"] else 1


if __name__ == "__main__":
    sys.exit(main())
