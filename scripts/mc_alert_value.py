r"""What an alert channel is WORTH to a one-operator estate — awareness latency, operator time and the fatigue
bound — from the ledgers' own arrival rates, with the operator's checking habit as the stated unknown.

    python scripts/mc_alert_value.py [--reps 2000] [--artifact artifacts/mc_alert_value.json]

WHY (Hussain, 2026-10-03): "how much will it improve our productivity and efficiency? statistically calculate and
put things into relevant simulations if needed" — asked of the alerts research (addendum 536).

THE RATES, MEASURED 2026-10-03 on the estate's own records (28 days, 2026-09-04..10-01):
  work orders            1,349 in 28 days = 48/day — 1,313 of them CAPABILITY churn (date-stamped ids cut a new
                         order nightly; 554 SUPERSEDED), i.e. DIGEST material, never an alert
  non-capability orders  36 in 28 days = 1.3/day (CORRECT 4, ALIVE 5, PRODUCTIVE 12, DOUBLE_LOOP 9, ...)
  money-path orders      1 in 28 days (0.036/day)  — the P1 class
  fix-class-I (Hussain)  1 in 28 days; it waited ELEVEN days on nobody's list (owner_tasks.py's own record)
  rulings raised         ~6 a month in this session's addenda (0.2/day) — P1
  forward events         109 REAL telemetry rows since 2026-09-01; 6 trades in 22 days (CL-57) = 0.27 orders/day
  P0 today               0 recorded: the kill switch has never tripped; daemons are restarted by the 5-minute
                         elevated ensure; a stuck live position (CL-63: 25% of event orderings) needs LIVE orders,
                         which the book has not yet placed
  P0 once live           0.25 x 0.27 = 0.07/day ~ 2 a month (CL-63's share applied to the paper book's order rate)

THE MODEL. Events arrive as Poisson processes at the rates above. WITHOUT alerts, Hussain discovers an event at
his next look at the run room; looks are a Poisson process at c per day (grid 0.25, 0.5, 1, 2 — his habit, the
one unknown), so the awareness latency is Exp(mean 24/c hours). WITH alerts, a P0 is seen in 15 minutes at any
hour (page); a P1 in 15 minutes when awake and at 08:00 if it lands in quiet hours (23:00-08:00); a digest item
at the next 08:00. Operator time: a manual look costs 10 minutes (reading the report and the run room — a priori);
with alerts, the daily digest costs 2 minutes and each P0/P1 3 minutes to read and acknowledge (a priori).
Fatigue: the SRE bound is "a few" pages a day; the harness reports expected P0+P1 per day against 3.
RISK EXPOSURE of an unseen live P0: a position of GBP 10,000 at 1% daily vol left unmanaged for h hours has an
expected absolute move of 0.8 x 1% x sqrt(h/24) x 10,000 — reported as GBP of exposure-hours per month, a scale,
not a loss.

SCORE per checking cadence: mean and 90th-percentile awareness latency per class with and without alerts; the
share of P0/P1 events unseen for more than 12 hours; operator minutes per month; the fatigue ratio; the fix-
class-I wait (the 11-day item) under both.
PLANT: with alerts OFF the model must reproduce the measured 11-day wait as a plausible draw at some cadence
(c 0.25 gives a mean of 4 days and a 90th percentile near 9), and with alerts ON no class may exceed 9 hours
at the 90th percentile — if either fails the model is not describing the estate.
DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

RATES = {"P0_live": 0.07, "P1_money": 0.036, "P1_ruling": 0.20, "P1_input": 1 / 28, "digest": 48.0}   # per day
QUIET = (23, 8)
DAYS = 30


def awareness_without(rng, n, c):
    return rng.exponential(24.0 / c, n)                      # hours to the next look


def awareness_with(rng, n, cls):
    t = rng.random(n) * 24.0                                 # hour of day the event lands
    if cls.startswith("P0"):
        return np.full(n, 0.25)
    if cls.startswith("P1"):
        quiet = (t >= QUIET[0]) | (t < QUIET[1])
        to8 = np.where(t >= QUIET[0], 24 - t + QUIET[1], QUIET[1] - t)
        return np.where(quiet, to8, 0.25)
    return np.where(t < 8, 8 - t, 32 - t)                    # digest at 08:00


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed); out = {}
    print(f"ALERT VALUE — awareness latency (hours) by class, {DAYS}-day months x {a.reps} reps; measured rates per day: " + ", ".join(f"{k} {v:.3f}" for k, v in RATES.items()))
    print(f"{'cadence':>8s}{'class':>11s}{'n/month':>8s}{'no-alert mean':>15s}{'no-alert p90':>14s}{'>12h unseen':>13s}{'alert mean':>12s}{'alert p90':>11s}")
    for c in (0.25, 0.5, 1.0, 2.0):
        res = {}
        for cls, lam in RATES.items():
            n = max(int(lam * DAYS * a.reps), 20)
            w0 = awareness_without(rng, n, c); w1 = awareness_with(rng, n, cls)
            res[cls] = {"n_per_month": lam * DAYS, "no_alert_mean_h": float(w0.mean()), "no_alert_p90_h": float(np.percentile(w0, 90)),
                        "no_alert_share_over_12h": float((w0 > 12).mean()), "alert_mean_h": float(w1.mean()), "alert_p90_h": float(np.percentile(w1, 90))}
            r = res[cls]
            print(f"{c:8.2f}{cls:>11s}{lam*DAYS:8.2f}{r['no_alert_mean_h']:15.1f}{r['no_alert_p90_h']:14.1f}{r['no_alert_share_over_12h']*100:12.0f}%{r['alert_mean_h']:12.1f}{r['alert_p90_h']:11.1f}")
        # operator time per month
        looks = c * DAYS; manual = looks * 10.0
        p01 = (RATES["P0_live"] + RATES["P1_money"] + RATES["P1_ruling"] + RATES["P1_input"]) * DAYS
        with_alerts = DAYS * 2.0 + p01 * 3.0
        # exposure-hours of an unseen live P0 at GBP 10,000, 1% daily vol
        n0 = max(int(RATES["P0_live"] * DAYS * a.reps), 20)
        h0 = awareness_without(rng, n0, c); h1 = awareness_with(rng, n0, "P0_live")
        exp0 = float((0.8 * 0.01 * np.sqrt(h0 / 24) * 10000).mean() * RATES["P0_live"] * DAYS)
        exp1 = float((0.8 * 0.01 * np.sqrt(h1 / 24) * 10000).mean() * RATES["P0_live"] * DAYS)
        res["operator"] = {"looks_per_month": looks, "manual_minutes": manual, "alert_minutes": with_alerts, "saved_hours": (manual - with_alerts) / 60,
                           "pages_per_day_P0_P1": p01 / DAYS, "fatigue_bound": 3.0, "live_P0_exposure_gbp_per_month_no_alert": exp0, "with_alert": exp1}
        out[f"c{c}"] = res
        print(f"{'':8s}operator: {looks:.0f} looks/month = {manual:.0f} min manual vs {with_alerts:.0f} min with alerts -> saves {(manual-with_alerts)/60:.1f} h/month; "
              f"P0+P1 {p01/DAYS:.2f}/day against the fatigue bound of 3; live-P0 exposure GBP {exp0:.0f}/month unseen vs {exp1:.0f} alerted")
    # plants
    c025 = out["c0.25"]["P1_input"]; eleven_plausible = c025["no_alert_p90_h"] / 24 >= 8 and c025["no_alert_mean_h"] / 24 <= 5
    worst_alert_p90 = max(v[cls]["alert_p90_h"] for v in out.values() for cls in RATES if not cls.startswith("digest"))
    print(f"\nPLANT: at a look every 4 days the 11-day wait sits inside the no-alert tail (mean {c025['no_alert_mean_h']/24:.1f} d, p90 {c025['no_alert_p90_h']/24:.1f} d) -> " + ("RED" if eleven_plausible else "GREEN: FIX THE MODEL"))
    print(f"PLANT: with alerts no P0/P1 class exceeds 9 h at the 90th percentile (worst {worst_alert_p90:.1f} h, the quiet-hours P1) -> " + ("RED" if worst_alert_p90 <= 9 else "GREEN: FIX THE MODEL"))
    payload = {"seed": a.seed, "reps": a.reps, "rates_per_day": RATES, "results": out, "plant_eleven": "RED" if eleven_plausible else "GREEN", "plant_alert_p90": "RED" if worst_alert_p90 <= 9 else "GREEN"}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
