r"""MC gate for the F14 lookahead-and-latency investigation, step 4.

Pre-registered in research/R-F14-lookahead-latency.md, "Step 4a" (commit e8fe8ef3), BEFORE this
file existed. Nothing here may differ from that section: the worlds, the readings, the thresholds
and the seeds are its, restated as constants so a reader can check them against it.

It tests four RECOMMENDATIONS, none of which is built. Each is a reference mechanism below,
standing on shipped functions pinned by blob:

  R-F14L-1  keep what a fetch replaces (daily)      -> `fingerprint.fingerprint_text`, `locate_text`
  R-F14L-2  arrival read from fetch sightings       -> `publication_lag.Sighting`, `observed_lags`
  R-F14L-3  an arrival invariant on a cell's fill   -> `execution_delay.quantile_upper_bound`
  R-F14L-4  naming a stale decision bar             -> two readings, no shipped code

    py -3.14 scripts/mc_f14_lookahead_latency.py                      # the fixed seeds
    py -3.14 scripts/mc_f14_lookahead_latency.py --seed 9057          # the fresh seed, once
    py -3.14 scripts/mc_f14_lookahead_latency.py --plant-tail-only    # I1: R-F14L-1's plant, RED

DETERMINISM: no clock is read; every instant is built from a fixed epoch and the seed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import random
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.runtime import publication_lag as pl  # noqa: E402
from adaptive_apex.runtime.execution_delay import quantile_upper_bound  # noqa: E402
from adaptive_apex.series import fingerprint as fpm  # noqa: E402

R24 = {
    "red": [
        "--plant-tail-only: the store-on-change mechanism keeps only the newest year's replaced "
        "lines; F1-a must read a rebuild mismatch (I1 RED).",
        "the arrival plants (same close, close plus an hour on a slow reader, next open on a "
        "heavy-tailed reader, the aux rows, an under-observed reader) must be FLAGGED; a reading "
        "that misses one above the pre-registered rate is overturned.",
    ],
    "green": [
        "healthy cells (next close, next open on FAST and SLOW readers) not flagged; every as-of "
        "rebuild byte-equal to the series served; the blob pins match (I2); a repeated seed "
        "reproduces (I3).",
    ],
    "same_path": (
        "Plants and healthy cells are checked by the same flag(offset, bound) on bounds read from "
        "the same sightings through publication_lag.observed_lags; the storage plant runs the same "
        "fetch sequence through fingerprint.locate_text and differs only in what it keeps."),
    "seeds": {
        "fixed": [1411, 20261119],
        "fresh": "9057, declared in the pre-registration and run once after the fixed seeds",
    },
}

PINS = {
    "adaptive_apex/series/fingerprint.py": "049ba625b1fd624d7df22232cd035b63d7e89921",
    "adaptive_apex/runtime/publication_lag.py": "c7f168af9e9fb622180edcfdbc7869ffe46a0c76",
    "adaptive_apex/runtime/execution_delay.py": "26b38f88f8220ee52500557e915f8d474d07e072",
}

REPS = 200
EPOCH = dt.datetime(2026, 1, 5, 21, 0, tzinfo=dt.timezone.utc)     # a Monday, 21:00 UTC close
HOUR = dt.timedelta(hours=1)
DAY = dt.timedelta(days=1)

# ---- arrival worlds (pre-registration: "Worlds for R-F14L-2 and R-F14L-3") ----------------
Z999 = 3.090232306167813                       # the standard normal's 99.9th percentile
SHAPES = {"FAST": (0.4, 3.75), "SLOW": (4.0, 12.5)}            # median h, 99.9th percentile h
HEAVY_SHARE, HEAVY_LO, HEAVY_HI = 0.03, 24.0, 70.0
AUX_SHAPE = (14.0, 20.0)
FETCHES = (2, 6)
WINDOWS = (35, 120)
READINGS = ("p90_upper_bound", "max_sighting")
FRESH_BARS = 2000
COVERAGE_MIN = 0.85
MISS_MAX = 0.05
FALSE_REFUSAL_MAX = 0.05
RESIDUAL_MAX = 0.02
UNDER_OBSERVED_N = 20                           # below publication_lag.min_observations() (29)

# ---- storage world (pre-registration: "Worlds for R-F14L-1") ------------------------------
YEARS = 12
BARS_PER_YEAR = 250
N_FETCHES = 70
STORE_DAYS = 35
KIND_RATES = (("SAME", 0.69), ("EXTENDED", 0.24), ("CORRECTED", 0.044),
              ("BACK_ADJUSTED", 0.009), ("RESPANNED", 0.002))
BYTES_MAX_PER_SERIES_DAY = 25_000

# ---- stale-bar world (pre-registration: "Worlds for R-F14L-4") ----------------------------
JOURNAL_DAYS = 120
HOLIDAYS = 4
STALE_ERR_MAX = 0.01
STALE_READINGS = ("calendar_now", "retrospective_vintage")

CRITERIA = {
    "L2": "coverage under p90_upper_bound below 0.85 in any stationary world overturns R-F14L-2",
    "F3-a": "a plant missed in more than 0.05 of replications overturns the reading",
    "F3-b": "a healthy cell flagged in more than 0.05 of replications overturns the reading",
    "F3-c": "a passed cell whose mean residual exceeds 0.02 overturns the reading",
    "F1-a": "any as-of rebuild differing from the series served overturns R-F14L-1",
    "F1-b": "mean kept bytes above 25 KB per series per day overturns R-F14L-1",
    "F4-a": "a stale reading with false-stale or missed-stale above 0.01 is overturned",
}


def check_pins():
    bad = {}
    for rel, want in PINS.items():
        got = subprocess.run(["git", "-C", str(ROOT), "hash-object", rel],
                             capture_output=True, text=True).stdout.strip()
        if got != want:
            bad[rel] = got
    return bad


# =============================================================================== arrival
def _lognormal(rng, median, p999):
    sigma = math.log(p999 / median) / Z999
    return median * math.exp(sigma * rng.gauss(0.0, 1.0))


def draw_lag(rng, shape):
    """One bar's TRUE arrival lag in hours."""
    if shape == "HEAVY":
        if rng.random() < HEAVY_SHARE:
            return rng.uniform(HEAVY_LO, HEAVY_HI)
        return _lognormal(rng, *SHAPES["FAST"])
    if shape == "AUX":
        return _lognormal(rng, *AUX_SHAPE)
    return _lognormal(rng, *SHAPES[shape])


def sightings_hours(rng, shape, fetches_per_day, days):
    """Observed lags (hours) of `days` daily bars under our fetch schedule, read through the
    SHIPPED `publication_lag.observed_lags`."""
    closes = [EPOCH + i * DAY for i in range(days)]
    arrive = [c + draw_lag(rng, shape) * HOUR for c in closes]
    polls = sorted(EPOCH + rng.uniform(0.0, (days + 4) * 24.0) * HOUR
                   for _ in range(fetches_per_day * (days + 4)))
    rows = []
    for p in polls:
        lo = max(0, int((p - EPOCH) / DAY) - 4)
        held = tuple(closes[i] for i in range(lo, min(days, lo + 6)) if arrive[i] <= p)
        rows.append(pl.Sighting("src", "SYM", "1d", p, held))
    return [s / 3600.0 for s in pl.observed_lags(rows).get("src", [])]


def bound(sample, reading):
    """The reader's arrival bound in hours, or None for UNMEASURED. Both readings share the
    shipped floor: fewer sightings than `min_observations()` is not a measurement."""
    if len(sample) < pl.min_observations():
        return None
    if reading == "p90_upper_bound":
        return quantile_upper_bound(sample, pl.LAG_QUANTILE)
    return max(sample)


def flag(offset_h, b):
    """The invariant: a cell is flagged iff its fill is before its reader's bound; an
    UNMEASURED reader is flagged as unmeasured, never passed as zero."""
    if b is None:
        return "UNMEASURED"
    return "FLAGGED" if offset_h < b else "PASSED"


#: (name, fill offset h, reader shape, plant?) exactly as the pre-registration's table.
CELLS = (
    ("next_close", 24.0, "FAST", False), ("next_close", 24.0, "SLOW", False),
    ("next_open", 17.5, "FAST", False), ("next_open", 17.5, "SLOW", False),
    ("next_open", 17.5, "HEAVY", True),
    ("same_close", 0.0, "FAST", True), ("same_close", 0.0, "SLOW", True),
    ("same_close", 0.0, "HEAVY", True),
    ("close_plus_1h", 1.0, "SLOW", True),
    ("aux_next_morning_declared", 0.0, "AUX", True),
)


def run_arrival(rng):
    out = {}
    for f in FETCHES:
        for d in WINDOWS:
            samples, fresh = {}, {}
            tallies = {}
            for _ in range(REPS):
                for shape in ("FAST", "SLOW", "HEAVY", "AUX"):
                    samples[shape] = sightings_hours(rng, shape, f, d)
                    fresh[shape] = [draw_lag(rng, shape) for _ in range(FRESH_BARS)]
                drift_fresh = [draw_lag(rng, "SLOW") for _ in range(FRESH_BARS)]
                for reading in READINGS:
                    t = tallies.setdefault(reading, {"cov": {}, "cells": {}, "plants": {}})
                    for shape in ("FAST", "SLOW", "HEAVY"):
                        b = bound(samples[shape], reading)
                        cov = (sum(1 for x in fresh[shape] if b is not None and x <= b)
                               / FRESH_BARS)
                        t["cov"].setdefault(shape, []).append(cov)
                    b_fast = bound(samples["FAST"], reading)
                    t["cov"].setdefault("DRIFT", []).append(
                        sum(1 for x in drift_fresh if b_fast is not None and x <= b_fast)
                        / FRESH_BARS)
                    t["cells"].setdefault("drift_close_plus_1h_miss", []).append(
                        0 if flag(1.0, b_fast) != "PASSED" else 1)
                    for name, off, shape, plant in CELLS:
                        b = bound(samples[shape], reading)
                        word = flag(off, b)
                        key = f"{name}|{shape}"
                        c = t["cells"].setdefault(key, {"plant": plant, "flagged": 0, "passed": 0,
                                                        "unmeasured": 0, "residual": []})
                        c["flagged" if word == "FLAGGED" else
                          "passed" if word == "PASSED" else "unmeasured"] += 1
                        if word == "PASSED":
                            c["residual"].append(
                                sum(1 for x in fresh[shape] if x > off) / FRESH_BARS)
                    # the two UNMEASURED plants
                    u = t["plants"]
                    u.setdefault("aux_undeclared", [0, 0])
                    u["aux_undeclared"][0] += flag(0.0, None) == "UNMEASURED"
                    u["aux_undeclared"][1] += 1
                    u.setdefault("under_observed", [0, 0])
                    short = samples["FAST"][:UNDER_OBSERVED_N]
                    u["under_observed"][0] += flag(24.0, bound(short, reading)) == "UNMEASURED"
                    u["under_observed"][1] += 1
            world = {}
            for reading, t in tallies.items():
                cells = {}
                for key, c in t["cells"].items():
                    if isinstance(c, list):
                        cells[key] = round(sum(c) / len(c), 4)
                        continue
                    n = c["flagged"] + c["passed"] + c["unmeasured"]
                    cells[key] = {
                        "plant": c["plant"],
                        "miss": round(c["passed"] / n, 4) if c["plant"] else None,
                        "false_refusal": (None if c["plant"] else
                                          round((c["flagged"] + c["unmeasured"]) / n, 4)),
                        "residual": (round(sum(c["residual"]) / len(c["residual"]), 5)
                                     if c["residual"] else None),
                    }
                world[reading] = {
                    "coverage": {k: round(sum(v) / len(v), 4) for k, v in t["cov"].items()},
                    "cells": cells,
                    "unmeasured_plants_flagged": {k: round(v[0] / v[1], 4)
                                                  for k, v in t["plants"].items()},
                }
            out[f"f{f}|D{d}"] = world
    return out


# =============================================================================== storage
def _series(rng):
    lines, px, day = [], 100.0, dt.date(2014, 1, 1)
    for _ in range(YEARS * BARS_PER_YEAR):
        day += dt.timedelta(days=1)
        while day.weekday() >= 5:
            day += dt.timedelta(days=1)
        px *= math.exp(rng.gauss(0.0, 0.01))
        lines.append(f"{day.isoformat()},{px:.4f}")
    return lines


def _next_line(rng, lines):
    day = dt.date.fromisoformat(lines[-1][:10]) + dt.timedelta(days=1)
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    px = float(lines[-1].split(",")[1]) * math.exp(rng.gauss(0.0, 0.01))
    return f"{day.isoformat()},{px:.4f}"


def _kind(rng):
    u, acc = rng.random(), 0.0
    for name, p in KIND_RATES:
        acc += p
        if u < acc:
            return name
    return "SAME"


def _mutate(rng, lines, kind):
    new = list(lines)
    if kind == "EXTENDED":
        new.append(_next_line(rng, new))
    elif kind == "CORRECTED":
        years = sorted({ln[:4] for ln in new})
        year = years[-1] if rng.random() < 0.9 else rng.choice(years[:-1])
        idx = [i for i, ln in enumerate(new) if ln[:4] == year]
        for i in rng.sample(idx, min(len(idx), rng.randint(1, 3))):
            d, v = new[i].split(",")
            new[i] = f"{d},{float(v) * (1.0 + rng.choice((-1, 1)) * 0.003):.4f}"
    elif kind == "BACK_ADJUSTED":
        cut = rng.randrange(BARS_PER_YEAR, len(new) - 1)
        for i in range(cut):
            d, v = new[i].split(",")
            new[i] = f"{d},{float(v) * 0.5:.4f}"
    elif kind == "RESPANNED":
        first_year = new[0][:4]
        new = [ln for ln in new if ln[:4] != first_year]
    return new


def _text(lines):
    return "date,value\n" + "\n".join(lines) + "\n"


def run_storage(rng, tail_only=False):
    mismatches = rebuilds = 0
    kept_bytes = []
    kinds_seen = {}
    for _ in range(REPS):
        lines = _series(rng)
        served = [list(lines)]
        kept = [None]
        for _f in range(N_FETCHES):
            kind = _kind(rng)
            new = _mutate(rng, lines, kind)
            change = fpm.locate_text(fpm.fingerprint_text(_text(lines)), _text(new))
            kinds_seen[change.kind] = kinds_seen.get(change.kind, 0) + 1
            block = None
            if change.history_differs:
                if change.kind == "RESPANNED":
                    block = {"*": list(lines)}
                else:
                    years = list(change.changed_years)
                    if tail_only:                                   # THE PLANT
                        years = [y for y in years if y == lines[-1][:4]]
                    block = {y: [ln for ln in lines if ln[:4] == y] for y in years}
            kept.append(block)
            served.append(list(new))
            lines = new
        kept_bytes.append(sum(len(ln) + 1 for b in kept if b for ls in b.values() for ln in ls))
        # the as-of reader: walk back from the current file, undoing one fetch at a time
        state = list(served[-1])
        for k in range(N_FETCHES, 0, -1):
            block = kept[k]
            if block:
                if "*" in block:
                    state = list(block["*"])
                else:
                    for y, old in block.items():
                        head = [ln for ln in state if ln[:4] < y]
                        tail = [ln for ln in state if ln[:4] > y]
                        state = head + list(old) + tail
            want = served[k - 1]
            last = want[-1][:10]
            got = [ln for ln in state if ln[:10] <= last]
            rebuilds += 1
            if got != want:
                mismatches += 1
            state = got
    per_series_day = sum(kept_bytes) / len(kept_bytes) / STORE_DAYS
    return {"rebuilds": rebuilds, "mismatches": mismatches,
            "kept_bytes_per_series_day": round(per_series_day, 1),
            "change_kinds_located": dict(sorted(kinds_seen.items()))}


# =============================================================================== stale bar
def run_stale(rng):
    tally = {r: {"false_stale": 0, "missed_stale": 0, "fresh": 0, "stale": 0}
             for r in STALE_READINGS}
    for _ in range(REPS):
        days = [EPOCH.date() + dt.timedelta(days=i) for i in range(JOURNAL_DAYS)]
        weekdays = [d for d in days if d.weekday() < 5]
        holidays = set(rng.sample(weekdays[5:-5], HOLIDAYS))
        sessions = [d for d in weekdays if d not in holidays]

        def close(d):
            return dt.datetime.combine(d, dt.time(21, 0), dt.timezone.utc)

        def open_(d):
            return dt.datetime.combine(d, dt.time(14, 30), dt.timezone.utc)

        for i in range(1, len(sessions) - 1):
            s = sessions[i]
            if rng.random() < 0.5:
                send = close(s) + rng.uniform(0.0, 6.0) * HOUR
            else:
                send = open_(sessions[i + 1]) - rng.uniform(0.0, 6.0) * HOUR
            state = rng.choice(("late_vendor", "slow_venue", "both", "neither"))
            truly_stale = state in ("late_vendor", "both")
            decision_bar = sessions[i - 1] if truly_stale else s
            # the vendor serves s's bar after the send when late, well before it otherwise
            arrived = send + rng.uniform(0.5, 30.0) * HOUR if truly_stale else close(s) + 0.2 * HOUR
            # calendar_now: weekdays only, no holiday table
            cal = any(d > decision_bar and d.weekday() < 5 and close(d) <= send for d in days)
            # retrospective_vintage: a later fetch (two a day, three days on) shows a newer bar
            # whose close is at or before the send
            fetches = sorted(send + rng.uniform(0.0, 72.0) * HOUR for _ in range(6))
            retro = any(arrived <= f and close(s) <= send and s > decision_bar for f in fetches)
            for name, said in (("calendar_now", cal), ("retrospective_vintage", retro)):
                t = tally[name]
                t["stale" if truly_stale else "fresh"] += 1
                if said and not truly_stale:
                    t["false_stale"] += 1
                if truly_stale and not said:
                    t["missed_stale"] += 1
    return {name: {"false_stale_rate": round(t["false_stale"] / max(1, t["fresh"]), 5),
                   "missed_stale_rate": round(t["missed_stale"] / max(1, t["stale"]), 5),
                   "fresh": t["fresh"], "stale": t["stale"]}
            for name, t in tally.items()}


# =============================================================================== verdicts
def verdicts(res):
    v = {}
    arr = res["arrival"]
    cov = [w["p90_upper_bound"]["coverage"][s] for w in arr.values()
           for s in ("FAST", "SLOW", "HEAVY")]
    v["L2"] = {"fires": min(cov) < COVERAGE_MIN, "worst_coverage": min(cov)}
    for reading in READINGS:
        miss = fr = resid = 0.0
        for w in arr.values():
            r = w[reading]
            for c in r["cells"].values():
                if not isinstance(c, dict):
                    continue
                if c["miss"] is not None:
                    miss = max(miss, c["miss"])
                if c["false_refusal"] is not None:
                    fr = max(fr, c["false_refusal"])
                if c["residual"] is not None:
                    resid = max(resid, c["residual"])
            for share in r["unmeasured_plants_flagged"].values():
                miss = max(miss, round(1.0 - share, 4))
        v[f"F3-a|{reading}"] = {"fires": miss > MISS_MAX, "worst_miss": miss}
        v[f"F3-b|{reading}"] = {"fires": fr > FALSE_REFUSAL_MAX, "worst_false_refusal": fr}
        v[f"F3-c|{reading}"] = {"fires": resid > RESIDUAL_MAX, "worst_residual": resid}
    st = res["storage"]
    v["F1-a"] = {"fires": st["mismatches"] > 0, "mismatches": st["mismatches"]}
    v["F1-b"] = {"fires": st["kept_bytes_per_series_day"] > BYTES_MAX_PER_SERIES_DAY,
                 "kept_bytes_per_series_day": st["kept_bytes_per_series_day"]}
    for name, s in res["stale"].items():
        worst = max(s["false_stale_rate"], s["missed_stale_rate"])
        v[f"F4-a|{name}"] = {"fires": worst > STALE_ERR_MAX, "worst_error": worst}
    return v


def run(seed, tail_only=False):
    res = {"seed": seed}
    res["arrival"] = run_arrival(random.Random(seed))
    res["storage"] = run_storage(random.Random(seed + 1), tail_only=tail_only)
    res["stale"] = run_stale(random.Random(seed + 2))
    res["verdicts"] = verdicts(res)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-tail-only", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    bad = check_pins()
    if bad:
        print(f"I2 RED: blob pins differ: {bad}")
        return 2
    seeds = a.seed or R24["seeds"]["fixed"]
    record = {"gate": "mc_f14_lookahead_latency", "r24": R24, "pins": PINS, "criteria": CRITERIA,
              "seeds": seeds, "plant_tail_only": bool(a.plant_tail_only), "runs": []}
    ok = True
    for sd in seeds:
        res = run(sd, tail_only=a.plant_tail_only)
        again = run_storage(random.Random(sd + 1), tail_only=a.plant_tail_only)
        res["i3_reproduces"] = again == res["storage"]
        record["runs"].append(res)
        fired = sorted(k for k, x in res["verdicts"].items() if x["fires"])
        print(f"seed {sd}: I2 GREEN, I3 {'GREEN' if res['i3_reproduces'] else 'RED'}; "
              f"criteria that FIRE: {fired or 'none'}")
        for k, x in sorted(res["verdicts"].items()):
            print(f"    {k:34s} {x}")
        ok = ok and res["i3_reproduces"]
    if a.plant_tail_only:
        red = all(r["verdicts"]["F1-a"]["fires"] for r in record["runs"])
        print(f"I1 (plant): F1-a {'RED as required' if red else 'did NOT fire: the plant is not seen'}")
        ok = ok and red
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(record, indent=1, sort_keys=True) + "\n", a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
