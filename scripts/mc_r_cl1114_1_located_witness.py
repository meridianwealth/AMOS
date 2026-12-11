r"""R-CL1114-1 gate: step 3's O2' (the located witness step, placed by date, consulted only where
HEAD serves the raw jump, guarded on series HEAD reads split-adjusted) against the
pre-registration in research/R-CL1114-1-located-witness.md section 9 (commit ca64c03e).

    py -3.14 scripts/mc_r_cl1114_1_located_witness.py --seed 20261211 --out artifacts/mc_r_cl1114_1/run1.json
    py -3.14 scripts/mc_r_cl1114_1_located_witness.py --seed 20261212 --out artifacts/mc_r_cl1114_1/run2.json

`series/split_adjust.py` is loaded from the pre-registration's commit (git show), so a build landed
later cannot reach what is scored; `witness_step` and the O2' composition are this gate's OWN copy.
The live cache is read in place, read-only. Deterministic for a seed; no clock in a figure.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import subprocess
import sys
import types
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

R24 = "R-CL1114-1 four-step gate: C1 live replay, C2 adjusted, C3 raw applied, C4 guard, C5 bar"

HERE = Path(__file__).resolve().parents[1]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(HERE))
PREREG = "ca64c03e6380b95d090c822a932628a8623ba9cf"

RATIOS = (1.02, 1.04, 1.05, 1.1, 1.2, 1.25, 0.95)
Q_NOISE = (0.0, 0.0003, 0.0012, 0.0047)
N_WORLDS = 200
DAYS, BARS, EVENT, SECOND = 320, 7, 250, 120
BAR_SD, GAP_SD, DIV_EVERY = 0.004, 0.008, 63
C3_NEED, C3_MARGIN = 0.95, 1.5
BY_STEP = "witness_step"


def shipped_split_adjust():
    src = subprocess.run(["git", "-C", str(HERE), "show",
                          f"{PREREG}:adaptive_apex/series/split_adjust.py"],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("split_adjust_at_prereg")
    mod.__file__ = "split_adjust_at_prereg.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


from adaptive_apex.series.seam_repair import Record, apply_at  # noqa: E402

#: loaded in `main` (git show of the pre-registration's commit), never at import, so the module
#: imports in a tree without that history (safe_commit's landed-tree check, CL-533)
SA = None
RAWSET = ()


def load_shipped():
    global SA, RAWSET
    if SA is None:
        SA = shipped_split_adjust()
        RAWSET = (SA.UNDISCRIMINATED, SA.NOT_THE_RATIO)
    return SA


# ---------------------------------------------------------------- O2', the gate's own copy
def witness_step(dates, px, witness, effective_date, e):
    """('RAW', bar) / ('ADJUSTED', None) / (None, None) - section 8 item 2."""
    last = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)
    if i is None or i < 1:
        return None, None
    q = [math.log(last[d] / witness[d]) for d in days]
    steps = [q[k] - q[k - 1] for k in range(max(1, i - SA.SIGMA_BARS), i)]
    if len(steps) < SA.MIN_RETURNS:
        return None, None
    m = statistics.median(steps)
    sd = 1.4826 * statistics.median(abs(s - m) for s in steps)
    st = q[i] - q[i - 1]
    others = [abs(q[k] - q[k - 1]) for k in range(max(1, i - SA.MATCH_WIN),
                                                   min(len(q), i + SA.MATCH_WIN + 1)) if k != i]
    if (abs(st - e) <= SA.WITNESS_TOL * abs(e) and abs(st) >= SA.WITNESS_PLACE_K * sd
            and all(abs(st) > o for o in others)):
        j = next(k for k, d in enumerate(dates) if d[:10] == days[i])
        return "RAW", j
    if abs(st) <= SA.WITNESS_TOL * abs(e):
        return "ADJUSTED", None
    return None, None


def o2_adjust(symbol, dated, records, witness):
    """HEAD's `adjust`, then O2' where section 8 item 1 allows it."""
    head = SA.adjust(symbol, dated, records, witness=witness)
    if (not witness or not any(r.verdict in RAWSET for r in head.readings)
            or any(r.verdict == SA.ALREADY_ADJUSTED and r.by in (SA.BY_WITNESS, SA.BY_WITNESS_SEAM)
                   for r in head.readings)):
        return head
    s = [(d, float(p)) for d, p in dated]
    dates = [d for d, _ in s]
    px = [p for _, p in s]
    out = SA.Adjustment(symbol, s)
    for rec in sorted(records, key=lambda r: r.effective_date):
        reading, bj = SA.read_record(px, dates, rec, witness)
        if bj is None and reading.verdict in RAWSET:
            v, j = witness_step(dates, px, witness, rec.effective_date, math.log(rec.factor))
            if v == "RAW":
                reading, bj = replace(reading, verdict=SA.APPLIED, bar=dates[j], by=BY_STEP), j
            elif v == "ADJUSTED":
                reading = replace(reading, verdict=SA.ALREADY_ADJUSTED, by=BY_STEP)
        if bj is not None:
            px = apply_at(px, bj, rec.factor)
            drop = set(SA.misplaced_prints(dates, px, bj, math.log(rec.factor)))
            if drop:
                reading = replace(reading, dropped=tuple(dates[j] for j in sorted(drop)))
                dates = [d for j, d in enumerate(dates) if j not in drop]
                px = [p for j, p in enumerate(px) if j not in drop]
        out.readings.append(reading)
    cut = min((dates.index(r.bar) for r in out.readings if r.verdict == SA.PENDING), default=None)
    if out.applied or cut is not None:
        out.series = list(zip(dates, px))[:cut]
    return out


# ---------------------------------------------------------------- planted worlds
def weekdays(n):
    d, out = date(2024, 1, 1), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def world(rng, kind, ratio, s_q):
    """(dated bars, witness, records, event first-bar timestamp)."""
    f = 1.0 / ratio
    days = weekdays(DAYS)
    events = {}                                   # day index -> list of (kind, factor)
    for k in range(DIV_EVERY // 2, DAYS, DIV_EVERY):
        events.setdefault(k, []).append(("div", 1.0 - rng.uniform(0.005, 0.03)))
    events.setdefault(EVENT, []).append(("split", f))
    if kind == "W1b":
        events[EVENT] = [x for x in events[EVENT] if x[0] != "div"] + [
            ("div", 1.0 - rng.uniform(0.005, 0.03))]
    if kind in ("W3", "W3g"):
        events[EVENT] = [x for x in events[EVENT] if x[0] != "div"] + [
            ("div", 1.0 - abs(math.log(f)) * (1.0 + rng.uniform(-0.5, 0.5)))]
    if kind == "W3g":
        events.setdefault(SECOND, []).append(("split", 1.0 / 1.5))
    p, raw, close = 100.0, [], {}
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0.0, GAP_SD))
        for _kind, fac in events.get(k, []):
            p *= fac
        for b in range(BARS):
            if b:
                p *= math.exp(rng.gauss(0.0, BAR_SD))
            raw.append((k, f"{d} {13 + b:02d}:30", p))
        close[k] = p * math.exp(rng.gauss(0.0, s_q))

    def after(k, kinds):
        out = 1.0
        for kk, evs in events.items():
            if kk > k:
                for kd, fac in evs:
                    if kd in kinds:
                        out *= fac
        return out
    witness = {days[k]: close[k] * after(k, ("div", "split")) for k in range(DAYS)}
    kinds = {"W2": ("div", "split"), "W3": ("split",), "W3g": ("split",)}.get(kind, ())
    bars = [(t, v * after(k, kinds)) for k, t, v in raw]
    if kind == "W5":
        # an after-hours bar on the session before the event carrying the raw
        # post-split price of the event's first bar
        bars.append((f"{days[EVENT - 1]} 20:00", raw[EVENT * BARS][2]))
        bars.sort(key=lambda x: x[0])
    rec_day = EVENT
    if kind == "W4":
        rec_day = EVENT + (1 if rng.random() < 0.5 else -1)
    recs = [Record("PLANT.XX", days[rec_day], "2026-12-11", f, "split", "plant", "B")]
    if kind == "W3g":
        recs.append(Record("PLANT.XX", days[SECOND], "2026-12-11", 1.0 / 1.5, "split", "plant", "B"))
    return bars, witness, recs, f"{days[EVENT]} 13:30", days[EVENT]


def score_cell(seed, ratio, s_q):
    rng = random.Random(f"{seed}|{ratio}|{s_q}")
    e = math.log(1.0 / ratio)
    res = {}
    for kind in ("W1a", "W1b", "W2", "W3", "W3g", "W4", "W5"):
        if kind in ("W3", "W3g") and ratio < 1:
            continue
        n = step_apply = wrong_bar = applied_any = head_applied = 0
        for _ in range(N_WORLDS):
            bars, wit, recs, ev_bar, ev_day = world(rng, kind, ratio, s_q)
            a = o2_adjust("PLANT.XX", bars, recs, wit)
            h = SA.adjust("PLANT.XX", bars, recs, witness=wit)
            mine = [r for r in a.readings if r.effective_date == recs[0].effective_date][0]
            hmine = [r for r in h.readings if r.effective_date == recs[0].effective_date][0]
            n += 1
            head_applied += hmine.verdict == SA.APPLIED
            applied_any += mine.verdict == SA.APPLIED
            if mine.by == BY_STEP and mine.verdict == SA.APPLIED:
                step_apply += 1
                wrong_bar += mine.bar != ev_bar
        res[kind] = {"n": n, "applied": applied_any, "head_applied": head_applied,
                     "step_applied": step_apply, "step_wrong_bar": wrong_bar}
    c3_counts = abs(e) >= C3_MARGIN * SA.WITNESS_PLACE_K * math.sqrt(2) * s_q
    return {"ratio": ratio, "s_q": s_q, "e": round(e, 5), "c3_counts": c3_counts, "worlds": res}


# ---------------------------------------------------------------- live replay
def live_replay():
    from adaptive_apex.data_vendors import market_data as md, split_records as sr
    md.CACHE = LIVE / "data" / "cache"
    sr.SPLITS_DIR = md.CACHE / "splits"
    rows, moved, raw_ok, raw_bad, n_series = [], [], 0, [], 0
    for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
        safe = sp.name[:-len("_splits.csv")]
        sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
        if not sr.applies_to(sym):
            continue
        _, recs = sr.records_for(sym)
        if not recs:
            continue
        for iv in ("1h", "15m"):
            p = md.CACHE / f"{safe}_{iv}.csv"
            if not p.exists():
                continue
            raw = md._read_cached(p, lambda rr: [(x["date"], float(x["value"])) for x in rr])
            w = sr.adjusted_daily_witness(sym, raw)
            if not raw or not w:
                continue
            n_series += 1
            h = SA.adjust(sym, raw, recs, witness=w)
            a = o2_adjust(sym, raw, recs, w)
            for hr, ar in zip(h.readings, a.readings):
                if hr.verdict not in RAWSET:
                    if (hr.verdict, hr.bar) != (ar.verdict, ar.bar):
                        moved.append([sym, iv, hr.effective_date, hr.verdict, ar.verdict])
                    continue
                if ar.by == BY_STEP and ar.verdict == SA.APPLIED:
                    last = {}
                    for t, v in a.series:
                        last[t[:10]] = v
                    days = sorted(x for x in last if (w.get(x) or 0) > 0)
                    d = ar.bar[:10]
                    i = days.index(d)
                    st = math.log(last[days[i]] / w[days[i]]) - math.log(last[days[i - 1]] / w[days[i - 1]])
                    rec = next(x for x in recs if x.effective_date == ar.effective_date)
                    ok = abs(st) <= SA.WITNESS_TOL * abs(math.log(rec.factor))
                    raw_ok += ok
                    if not ok:
                        raw_bad.append([sym, iv, ar.effective_date, round(st, 5)])
                rows.append([sym, iv, hr.effective_date, hr.verdict, ar.verdict, ar.by])
    return {"series": n_series, "head_raw_records": rows, "moved": moved,
            "step_applied_seam_gone": raw_ok, "step_applied_seam_left": raw_bad,
            "step_applied": sum(1 for r in rows if r[5] == BY_STEP and r[4] == SA.APPLIED)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    load_shipped()
    cells = [score_cell(a.seed, r, s) for r in RATIOS for s in Q_NOISE]
    live = None if a.no_live else live_replay()
    c1 = (live is not None and not live["moved"] and not live["step_applied_seam_left"]
          and live["step_applied"] > 0)
    c2 = all(c["worlds"]["W2"]["step_applied"] == 0 for c in cells)
    c3_fail = [[c["ratio"], c["s_q"], c["worlds"]["W1a"]["applied"]] for c in cells
               if c["c3_counts"] and c["worlds"]["W1a"]["applied"] < C3_NEED * N_WORLDS]
    c4 = all(c["worlds"]["W3g"]["step_applied"] == 0 for c in cells if "W3g" in c["worlds"])
    c5 = all(c["worlds"][k]["step_wrong_bar"] == 0 for c in cells for k in ("W1b", "W4", "W5"))
    rec = {"r24": R24, "prereg": PREREG, "seed": a.seed, "n_worlds": N_WORLDS,
           "cells": cells, "live": live,
           "w3_single_record_step_applied": [[c["ratio"], c["s_q"], c["worlds"]["W3"]["step_applied"]]
                                             for c in cells if "W3" in c["worlds"]],
           "c3_failing_cells": c3_fail}
    rec["verdict"] = {"C1_live": "PASS" if c1 else "FAIL", "C2_adjusted": "PASS" if c2 else "FAIL",
                      "C3_raw": "PASS" if not c3_fail else "FAIL",
                      "C4_guard": "PASS" if c4 else "FAIL", "C5_bar": "PASS" if c5 else "FAIL"}
    print("VERDICT", json.dumps(rec["verdict"]), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0 if all(v == "PASS" for v in rec["verdict"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
