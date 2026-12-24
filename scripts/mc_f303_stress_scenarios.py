"""F303 / CL-1310, CL-1311 gate: does the timing-luck record tell a calendar effect from a calendar
alignment, and does the crisis replay report each window's path exactly? (session A7, 2026-12-24)

Runs the SHIPPED `timing_luck.reading` over the SHIPPED `run_specifications.single_returns`
(seasonality, d 3, the registered candidate) and the SHIPPED `stress_replay.replay`.

  py -3.14 scripts/mc_f303_stress_scenarios.py --fresh YYYYMMDD --out artifacts/R-F303/gate.json
  add --plant-same-calendar or --plant-whole-series to run that leg's RED plant

Pre-registered in research/R-F303-stress-scenarios.md section 9; the R24 literal governs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs                                    # noqa: E402
from adaptive_apex.research import stress_replay as SR             # noqa: E402
from adaptive_apex.research import timing_luck as TL               # noqa: E402

R24 = {
    "red": [
        "--plant-same-calendar: timing_luck.lagged returns the series unshifted (the rule judged "
        "on one calendar only, CL-1310's fault); MUST breach G1(b)",
        "--plant-whole-series: the replay reads every judged date as inside every window (a "
        "path that is not the window's, CL-1311's fault); MUST breach G2(a)"],
    "green": [
        "G1 (a) NULL world (iid normal daily returns, no calendar effect): the share of "
        "replicates whose holdout base alignment is the best of its 21 offsets "
        "(base_share_at_or_below == 1) <= 1/21 + 2 se_R; "
        "(b) EFFECT world (0.003 added to the last trading day and the first three of each "
        "month): the share of replicates SWEPT with holdout base_share_at_or_below >= 18/21 "
        "is >= 0.80; (c) every lagged series labels every bar with a date <= its own, on "
        "every offset of every replicate",
        "G2 (a) on random series, random truncation and a random boundary, every window's "
        "coverage, judgement_window, strategy and buy-and-hold total_log and max_drawdown equal "
        "an independent recomputation (abs 1e-9) on every window of every replicate"],
    "reported_not_gated": [
        "NULL and EFFECT worlds: the median holdout Sharpe spread across offsets and the "
        "distribution of the base's share"],
    "same_path": "timing_luck.reading over run_specifications.single_returns; stress_replay.replay",
    "seeds": {"fixed": [303], "fresh": "the run day"},
    "replicates": {"G1": 200, "G2": 200},
}


def _weekdays(start: str, n: int) -> list:
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(rng, n, premium):
    dates = _weekdays("2012-01-02", n)
    turn = set()
    for i in range(1, n):
        if dates[i][:7] != dates[i - 1][:7]:
            turn.update(range(i - 1, min(n, i + 3)))
    px, out = 100.0, []
    for i, d in enumerate(dates):
        px *= math.exp(rng.gauss(0.0002, 0.01) + (premium if i in turn else 0.0))
        out.append((d, px))
    return out


def g1(seed: int, reps: int, plant: bool) -> dict:
    rng = random.Random(seed)
    if plant:
        TL.lagged = lambda series, k: list(series)              # the fault: one calendar
    out = {}
    lead_violations = 0
    for name, prem in (("NULL", 0.0), ("EFFECT", 0.003)):
        top, high, swept, spreads, shares = 0, 0, 0, [], []
        for _ in range(reps):
            s = _world(rng, 1500, prem)
            dates = [s[i][0] for i in range(rs.WARMUP, len(s))]
            rec = TL.reading(
                family="seasonality", interval="1d", series=s,
                step=lambda x: rs.single_returns({"W.US": x}, "seasonality", {"d": 3}, 0.001),
                first_index=rs.WARMUP, dates=dates, dev_end_date=dates[int(len(dates) * 0.6)])
            for k in TL.offsets_for(21):
                lag = TL.lagged(s, k)
                lead_violations += sum(1 for a, b in zip(lag, s) if a[0] > b[0])
            h = rec.get("holdout") or {}
            if rec["state"] == "SWEPT" and h.get("state") == "MEASURED":
                swept += 1
                shares.append(h["base_share_at_or_below"])
                spreads.append(h["sharpe_spread"])
                top += h["base_share_at_or_below"] == 1.0
                high += h["base_share_at_or_below"] >= 18 / 21
        se = math.sqrt((1 / 21) * (20 / 21) / reps)
        spreads.sort()
        out[name] = {"reps": reps, "swept": swept, "top_rate": top / reps,
                     "high_rate": high / reps, "line_a": 1 / 21 + 2 * se,
                     "median_spread": spreads[len(spreads) // 2] if spreads else None,
                     "share_deciles": [sorted(shares)[int(q * (len(shares) - 1))]
                                       for q in (0.1, 0.5, 0.9)] if shares else None}
    a = out["NULL"]["top_rate"] <= out["NULL"]["line_a"]
    b = out["EFFECT"]["high_rate"] >= 0.80
    c = lead_violations == 0
    return {"worlds": out, "lead_violations": lead_violations,
            "a": a, "b": b, "c": c, "green": a and b and c}


def _ref_path(rets):
    eq, peak, mdd = 0.0, 0.0, 0.0
    for r in rets:
        eq += r
        peak = max(peak, eq)
        mdd = max(mdd, 1 - math.exp(eq - peak))
    return eq, mdd


def g2(seed: int, reps: int, plant: bool) -> dict:
    rng = random.Random(seed + 1)
    if plant:
        orig = SR.replay

        def whole(**kw):
            ws = [w._replace(start="0000-01-01", end="9999-12-31") for w in SR.WINDOWS]
            rec = orig(**{**kw, "windows": ws})
            for row, w in zip(rec["windows"], SR.WINDOWS):
                row.update(start=w.start, end=w.end)
            return rec
        replay = whole
    else:
        replay = SR.replay
    full = _weekdays("2005-01-03", 5000)
    mismatches, checked = 0, 0
    for _ in range(reps):
        a = rng.randrange(0, 3000)
        b = rng.randrange(a + 400, len(full))
        px, closes = 100.0, []
        for d in full[a:b]:
            px *= math.exp(rng.gauss(0.0, 0.015))
            closes.append((d, px))
        on = [rng.random() < 0.6 for _ in closes]
        dated = [(closes[i][0], math.log(closes[i][1] / closes[i - 1][1]) if on[i - 1] else 0.0)
                 for i in range(1, len(closes))]
        bound = dated[rng.randrange(0, len(dated))][0]
        rec = replay(dated=dated, closes=closes, dev_end_date=bound, asset_class="equity")
        first, last = dated[0][0], dated[-1][0]
        cl = dict(closes)
        prev = {closes[i][0]: closes[i - 1][0] for i in range(1, len(closes))}
        for row, w in zip(rec["windows"], SR.WINDOWS):
            checked += 1
            ins = [(d, r) for d, r in dated if w.start <= d <= w.end]
            ok = True
            if not ins:
                ok = row["coverage"] == "NONE"
            else:
                cov = "FULL" if first <= w.start and last >= w.end else "PARTIAL"
                dev = sum(d < bound for d, _ in ins)
                jw = "development" if dev == len(ins) else "holdout" if dev == 0 else "straddles"
                st = _ref_path([r for _, r in ins])
                bh = _ref_path([math.log(cl[d] / cl[prev[d]]) for d, _ in ins if d in prev])
                ok = (row["coverage"] == cov and row["judgement_window"] == jw
                      and abs(row["strategy"]["total_log"] - st[0]) < 1e-9
                      and abs(row["strategy"]["max_drawdown"] - st[1]) < 1e-9
                      and abs(row["buy_and_hold"]["total_log"] - bh[0]) < 1e-9
                      and abs(row["buy_and_hold"]["max_drawdown"] - bh[1]) < 1e-9)
            mismatches += not ok
    return {"checked": checked, "mismatches": mismatches, "a": mismatches == 0,
            "green": mismatches == 0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--plant-same-calendar", action="store_true")
    ap.add_argument("--plant-whole-series", action="store_true")
    a = ap.parse_args()
    seeds = R24["seeds"]["fixed"] + ([a.fresh] if a.fresh else [])
    rep = {"R24": R24, "plants": [p for p, on in (("same-calendar", a.plant_same_calendar),
                                                  ("whole-series", a.plant_whole_series)) if on],
           "runs": {}}
    for s in seeds:
        rep["runs"][str(s)] = {"G1": g1(s, R24["replicates"]["G1"], a.plant_same_calendar),
                               "G2": g2(s, R24["replicates"]["G2"], a.plant_whole_series)}
    rep["green"] = all(r["G1"]["green"] and r["G2"]["green"] for r in rep["runs"].values())
    text = json.dumps(rep, indent=1, default=str)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
