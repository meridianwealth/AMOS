"""F77 / CL-248 — does the yearly breadth record get TAKEN, once per period, on time,
and does the alarm sound only when it should?

Drives the REAL decisions in `adaptive_apex/health/breadth_schedule.py` (`status`,
`judge`) night by night over 30 simulated years per world, and the real nightly
entry point `breadth_record_receipt` on a temporary estate for the wiring check.
Every design alternative is the same path with ONE switch thrown.

WORLDS (R1 — each figure's basis):
  measured  the nightly missed 1 of 40 nights from 2026-09-04 to 2026-10-14 and
            never two in a row (derived from data: data/health/harness_ledger.jsonl,
            one receipt day per night); the take never failed (one take, 22 s).
  stressed  chosen a priori, the failure the record must survive: four times the
            miss rate, two multi-day outages a year (mean 10 days — today's crash
            is the shape), 5% of takes fail, and a session runs the tool by hand
            on about one day in four years' worth of days (rate 0.25 / year).
  broken    the measured world whose take ALWAYS fails (the tool broke).
  salami    the measured world with a manual record every month and a true
            effective-rank decline of 0.30 a year — three times R5's 0.10 floor.

THE GRACE IS CHOSEN BY A RULE FIXED BEFORE THE RUN: the smallest of
(1, 3, 7, 14, 30) days with ZERO false RED in `measured` and at most one per 100
periods in `stressed`; `breadth_schedule.GRACE_DAYS` must equal the pick (I4).
A false RED is a RED night in a world whose take is not broken.

INVARIANTS
  I1 ONCE      no period ever holds two SCHEDULED records, in any world
  I2 ANCHORED  every scheduled record lies inside its own period: the record's
               date never drifts out of the year it is for
  I3 TAKEN     no period passes without a record (measured, stressed)
  I4 GRACE     the pre-registered rule picks breadth_schedule.GRACE_DAYS
  I5 DETECTS   broken: every broken period reaches RED (ERROR first when the night
               the period opens or the next one runs), and its first RED comes
               no later than GRACE + 1 + the world's own longest run of missed
               nights (a RED needs a night that runs; no slack beyond that)
  I6 NEVER-FALL a 0.30 / year decline reads FALL on at least 80% of yearly
               comparisons (salami), against R5's own rule (FALL_Z, FALL_FLOOR)
  I7 GUARDS    the real entry point never takes in a copy, never for a past day,
               and DOES take in shadow while capping the colour
  I8 WIRING    the real entry point on a temporary estate makes the same takes and
               the same colours as the pure simulation, night by night
  I9 DETERMINISTIC  two runs on one seed give identical figures

PLANTS — each must turn its invariant RED:
  --plant-chained          due = newest + 365 days (the tool's old rule)        -> I2
  --plant-manual-baseline  a hand-run record becomes the next comparison's base -> I6
  --plant-manual-scheduled a hand-run record counts as the period's record      -> I1
  --plant-no-red           a lapse never reads RED (CL-248's own defect)        -> I5
  --plant-take-in-copy     the live-tree guard removed                          -> I7
  --plant-backdated        the past-day guard removed                           -> I7
  --plant-shadow-blocks    shadow suppresses the take, not only the colour      -> I7
REPORTED, NOT PLANTS (each is a design alternative the measurement did not
refute as a defect, so calling it a plant would make the gate claim more than
it showed):
  --plant-weekly-only      take only on Sundays (the weekly tier): slower, still
                           takes every period
  --plant-no-grace         RED from the first unrecorded night: three to four times
                           the one-day grace's false-RED rate when stressed (0.69 to
                           1.26 per 100 periods), over the rule's bound on one seed
                           of three, so a cost but not a failure on every seed. The
                           first run used it as a plant and it read RED only through
                           I4's grace mismatch, which made the plant free; dropped on
                           2026-10-14, recorded in the research note.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import breadth_schedule as bs  # noqa: E402
from adaptive_apex.research import breadth_admission as ba  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402

R24 = {
    "red": ["--plant-chained: due chained from the newest record drifts out of its period (I2)",
            "--plant-manual-baseline: monthly hand records make a 0.30/yr decline invisible (I6)",
            "--plant-manual-scheduled: a hand record counts as the period's, two in one period (I1)",
            "--plant-no-red: a lapsed record never reads RED (I5)",
            "--plant-take-in-copy: an estate copy takes the record (I7)",
            "--plant-backdated: a past run day takes a record behind the newest (I7)",
            "--plant-shadow-blocks: shadow suppresses the take (I7)"],
    "green": ["the proposal on measured, stressed, broken and salami worlds: I1-I9 hold"],
    "same_path": "breadth_schedule.status and judge, and breadth_record_receipt, with one switch thrown",
    "seeds": {"fixed": [11, 7], "fresh": "the run day"},
}

ANCHOR = _dt.date(2026, 10, 13)
YEARS = 30
WORLDS = 60
GRACES = (1, 3, 7, 14, 30)
#: The paired sd of a record-to-record delta: the median of the five reference
#: series' sds in artifacts/breadth/breadth_2026-10-13.json (derived from data).
SD_PAIR = 0.0807
DECLINE = 0.30
OUT = os.path.join(REPO, "artifacts", "mc_f77_breadth_schedule.json")

MODELS = {
    "measured": dict(p_miss=1 / 40, outage_rate=0.0, outage_mean=1, p_fail=0.0, manual_rate=0.0),
    "stressed": dict(p_miss=0.10, outage_rate=2.0, outage_mean=10, p_fail=0.05, manual_rate=0.25),
    "broken": dict(p_miss=1 / 40, outage_rate=0.0, outage_mean=1, p_fail=1.0, manual_rate=0.0),
    "salami": dict(p_miss=1 / 40, outage_rate=0.0, outage_mean=1, p_fail=0.0, manual_rate=12.0),
}
#: The wiring replay's world: stressed with no hand records, which the real
#: estate replay cannot see (never a judged world).
WIRING_MODEL = dict(MODELS["stressed"], manual_rate=0.0)


def _chained_status(dates, run_on):
    st = bs.status(dates, run_on)
    if st.state != bs.NOT_DUE and st.state != bs.DUE:
        return st
    newest = _dt.date.fromisoformat(max(dates))
    day = _dt.date.fromisoformat(run_on)
    due = newest + _dt.timedelta(365)
    if day >= due:
        return bs.Status(bs.DUE, run_on, anchor=st.anchor, period=st.period, period_opens=due.isoformat(),
                         newest=newest.isoformat(), next_due=due.isoformat(), days_open=(day - due).days)
    return bs.Status(bs.NOT_DUE, run_on, anchor=st.anchor, period=st.period, newest=newest.isoformat(),
                     next_due=due.isoformat())


def run_world(model, seed: int, *, plant: str = "", grace: int = None, years: int = YEARS) -> dict:
    m = MODELS[model] if isinstance(model, str) else model
    streak, max_streak = 0, 0
    rng = random.Random(seed)
    sched = [ANCHOR.isoformat()]           # scheduled records (the ones status reads)
    manual = []                            # off-schedule records
    end = bs.add_years(ANCHOR, years)
    out_left = 0
    reds, false_reds, errors = 0, 0, 0
    first_error, first_red = {}, {}
    nights = []
    old_grace = bs.GRACE_DAYS
    if grace is not None:
        bs.GRACE_DAYS = grace
    if plant == "no-grace":
        bs.GRACE_DAYS = 0
    try:
        d = ANCHOR + _dt.timedelta(1)
        while d < end:
            iso = d.isoformat()
            if out_left > 0:
                out_left -= 1
                ran = False
            elif m["outage_rate"] and rng.random() < m["outage_rate"] / 365:
                n = 1
                while rng.random() > 1 / m["outage_mean"]:
                    n += 1
                out_left, ran = n - 1, False
            else:
                ran = rng.random() >= m["p_miss"]
            if m["manual_rate"] and rng.random() < m["manual_rate"] / 365:
                st_m = bs.status(sched, iso)
                if plant == "manual-scheduled" or st_m.state == bs.DUE:
                    sched.append(iso)          # a hand catch-up fills its period; the plant counts any
                else:
                    manual.append(iso)
            if not ran:
                streak += 1
                max_streak = max(max_streak, streak)
                d += _dt.timedelta(1)
                continue
            streak = 0
            st = (_chained_status if plant == "chained" else bs.status)(sched, iso)
            took = None
            if st.state == bs.DUE and (plant != "weekly-only" or d.weekday() == 6):
                ok = rng.random() >= m["p_fail"]
                if ok and iso not in sched:
                    sched.append(iso)
                took = (ok, "planted take" if ok else "planted failure")
            outcome, _det = bs.judge(st, live=True, newest_record={}, took=took, tracked=True)
            if plant == "no-red" and outcome == "RED":
                outcome = "ERROR"           # CL-248's own defect: a lapse that never alarms
            nights.append((iso, st.state, outcome, bool(took and took[0])))
            if st.state == bs.DUE:
                k = (st.period_opens)
                if outcome == "ERROR":
                    errors += 1
                    first_error.setdefault(k, st.days_open)
                if outcome == "RED":
                    reds += 1
                    first_red.setdefault(k, st.days_open)
                    if model != "broken":
                        false_reds += 1
            d += _dt.timedelta(1)
        red_bound = bs.GRACE_DAYS + 1 + max_streak
    finally:
        bs.GRACE_DAYS = old_grace
    # per-period reading, against the ANCHORED periods
    periods = {}
    for s in sched:
        k = bs.period_of(ANCHOR, _dt.date.fromisoformat(s))
        periods.setdefault(k, []).append(s)
    n_periods = bs.period_of(ANCHOR, end - _dt.timedelta(1)) + 1
    lateness = []
    outside = 0
    for k in range(1, n_periods):
        recs = sorted(periods.get(k, []))
        if recs:
            lateness.append((_dt.date.fromisoformat(recs[0]) - bs.add_years(ANCHOR, k)).days)
    # I2 for the chained plant: a record whose k-th scheduled place is not its own period
    for i, s in enumerate(sorted(sched)):
        if bs.period_of(ANCHOR, _dt.date.fromisoformat(s)) != i:
            outside += 1
    # never-fall against the baseline the policy uses
    nf_fall, nf_n = 0, 0
    if model == "salami":
        nrng = random.Random(seed + 1)
        rank = lambda day: -DECLINE * (_dt.date.fromisoformat(day) - ANCHOR).days / 365.25
        thr = max(ba.FALL_Z * SD_PAIR, ba.FALL_FLOOR)
        ordered = sorted(sched[1:])
        for s in ordered:
            pool = sched + (manual if plant == "manual-baseline" else [])
            prev = max(p for p in pool if p < s)
            delta = rank(s) - rank(prev) + nrng.gauss(0, SD_PAIR)
            nf_n += 1
            nf_fall += delta < -thr
    return {"periods": n_periods - 1, "missed": sum(1 for k in range(1, n_periods) if not periods.get(k)),
            "doubles": sum(1 for k, v in periods.items() if len(v) > 1),
            "outside": outside, "lateness": lateness, "reds": reds, "false_reds": false_reds,
            "errors": errors, "first_error": first_error, "first_red": first_red,
            "max_miss_streak": max_streak,
            "red_in_bound": all(v <= red_bound for v in first_red.values()),
            "nf_fall": nf_fall, "nf_n": nf_n, "nights": nights}


def summarise(model: str, seeds, **kw) -> dict:
    rows = [run_world(model, s, **kw) for s in seeds]
    late = [x for r in rows for x in r["lateness"]]
    periods = sum(r["periods"] for r in rows)
    out = {"worlds": len(rows), "periods": periods,
           "missed": sum(r["missed"] for r in rows), "doubles": sum(r["doubles"] for r in rows),
           "outside": sum(r["outside"] for r in rows),
           "lateness_mean": round(statistics.fmean(late), 3) if late else None,
           "lateness_p99": sorted(late)[int(0.99 * (len(late) - 1))] if late else None,
           "lateness_max": max(late) if late else None,
           "false_red_per_100_periods": round(100 * sum(r["false_reds"] for r in rows) / max(periods, 1), 3),
           "red_nights": sum(r["reds"] for r in rows)}
    if model == "broken":
        fe = [v for r in rows for v in r["first_error"].values()]
        fr = [v for r in rows for v in r["first_red"].values()]
        # a period is broken-and-due when it read ERROR or RED: when its first
        # two nights both miss, the first night that runs is already past the
        # grace and reads RED with no ERROR (found by running: counting ERROR
        # keys alone made I5 fail on every seed, 2026-10-14)
        due_periods = sum(len(set(r["first_error"]) | set(r["first_red"])) for r in rows)
        out.update(broken_periods=due_periods, first_error_max=max(fe) if fe else None,
                   first_red_max=max(fr) if fr else None, red_reached=len(fr),
                   red_in_bound=all(r["red_in_bound"] for r in rows),
                   max_miss_streak=max(r["max_miss_streak"] for r in rows))
    if model == "salami":
        n = sum(r["nf_n"] for r in rows)
        out.update(nf_comparisons=n, nf_fall_share=round(sum(r["nf_fall"] for r in rows) / max(n, 1), 4))
    return out


# ---- the real entry point, on a temporary estate ---------------------------------


def _estate(dates):
    root = tempfile.mkdtemp(prefix="mc_f77_")
    os.makedirs(os.path.join(root, *bs.RECORD_REL))
    for d in dates:
        with open(bs.record_path(root, d), "w", encoding="utf-8") as fh:
            json.dump({"as_of": d, "never_fall": "HOLDS"}, fh)
    return root


def guards(plant: str = "") -> dict:
    """I7: copy, past day, shadow — the real entry point, a counting runner."""
    calls = []

    def runner(repo, day):
        calls.append(day)
        with open(bs.record_path(repo, day), "x", encoding="utf-8") as fh:
            json.dump({"as_of": day, "never_fall": "HOLDS"}, fh)
        return True, "taken"
    res = {}
    orig_status = bs.status
    try:
        if plant == "backdated":
            def _no_guard(dates, run_on):
                st = orig_status([x for x in dates if x <= run_on] or dates[:1], run_on)
                return st if st.state != bs.BACKDATED else bs.Status(bs.DUE, run_on, period=0,
                                                                         period_opens=run_on, days_open=0)
            bs.status = _no_guard
        # an estate copy: due, not live
        root = _estate(["2026-10-13"])
        r, _ = bs.breadth_record_receipt("2027-10-20", root, live=(plant == "take-in-copy"),
                                         runner=runner, tracker=lambda *_: True)
        res["copy_took"] = "2027-10-20" in calls
        # a past run day (the benchmark's planted 2026-10-03)
        calls.clear()
        r, _ = bs.breadth_record_receipt("2026-10-03", root, live=True, runner=runner,
                                         tracker=lambda *_: True)
        res["past_took"] = bool(calls)
        res["past_outcome"] = r.outcome
        # shadow: due and live, so it must take, and cap the colour
        calls.clear()
        root2 = _estate(["2026-10-13"])
        sh_runner = (lambda repo, day: (False, "suppressed in shadow")) if plant == "shadow-blocks" else runner
        r, _ = bs.breadth_record_receipt("2027-10-20", root2, live=True, shadow=True,
                                         runner=lambda repo, day: (calls.append(day), sh_runner(repo, day))[1]
                                         if plant == "shadow-blocks" else runner(repo, day),
                                         tracker=lambda *_: True)
        res["shadow_took"] = os.path.exists(bs.record_path(root2, "2027-10-20"))
        # shadow caps a RED: a lapsed period whose take fails
        r, _ = bs.breadth_record_receipt("2027-11-30", _estate(["2026-10-13"]), live=True, shadow=True,
                                         runner=lambda *_: (False, "planted"), tracker=lambda *_: True)
        res["shadow_red_capped"] = r.outcome == "SKIPPED" and "would read RED" in r.detail
    finally:
        bs.status = orig_status
    return res


def wiring(seed: int, years: int = 3) -> dict:
    """I8: the real entry point makes the pure simulation's takes and colours."""
    sim = run_world(WIRING_MODEL, seed, years=years)
    rng = random.Random(seed)
    root = _estate([ANCHOR.isoformat()])
    # replay the SAME nights: the pure run's ran-nights and take results, through the real entry point
    mismatches = 0
    for iso, state, outcome, took_ok in sim["nights"]:
        def runner(repo, day, ok=took_ok):
            if ok:
                with open(bs.record_path(repo, day), "x", encoding="utf-8") as fh:
                    json.dump({"as_of": day, "never_fall": "HOLDS"}, fh)
                return True, "taken"
            return False, "planted failure"
        r, st = bs.breadth_record_receipt(iso, root, live=True, runner=runner, tracker=lambda *_: True)
        if st.state != state or r.outcome != outcome:
            mismatches += 1
    # hand records the pure run made are not in the real estate; stressed has manual rate > 0,
    # so compare only on a world with none
    return {"nights": len(sim["nights"]), "mismatches": mismatches, "rng": rng.random() > -1}


def run(seed: int, plant: str = "") -> dict:
    seeds = [seed * 1000 + i for i in range(WORLDS)]
    res = {"seed": seed, "plant": plant or None, "worlds": WORLDS, "years": YEARS,
           "anchor": ANCHOR.isoformat(), "grace": bs.GRACE_DAYS}
    world_plant = plant if plant in ("chained", "no-grace", "manual-baseline",
                                     "manual-scheduled", "weekly-only", "no-red") else ""
    for model in MODELS:
        res[model] = summarise(model, seeds, plant=world_plant)
    # I4: the grace sweep on the proposal only (the rule reads the real policy;
    # a plant's I4 is its own false-RED rate)
    pick = None
    if not plant:
        sweep = {}
        for g in GRACES:
            sweep[g] = {"measured": summarise("measured", seeds, grace=g)["false_red_per_100_periods"],
                        "stressed": summarise("stressed", seeds, grace=g)["false_red_per_100_periods"]}
        res["grace_sweep"] = sweep
        pick = next((g for g in GRACES if sweep[g]["measured"] == 0 and sweep[g]["stressed"] <= 1.0), None)
        res["grace_pick"] = pick
    res["guards"] = guards(plant if plant in ("take-in-copy", "backdated", "shadow-blocks") else "")
    res["wiring"] = wiring(seed)
    inv = {}
    worlds = ("measured", "stressed", "broken", "salami")
    inv["I1_ONCE"] = all(res[w]["doubles"] == 0 for w in worlds)
    inv["I2_ANCHORED"] = all(res[w]["outside"] == 0 for w in ("measured", "stressed", "salami"))
    inv["I3_TAKEN"] = res["measured"]["missed"] == 0 and res["stressed"]["missed"] == 0
    effective_red = res["stressed"]["false_red_per_100_periods"] <= 1.0 and res["measured"]["false_red_per_100_periods"] == 0
    inv["I4_GRACE"] = effective_red and (bool(plant) or pick == bs.GRACE_DAYS)
    b = res["broken"]
    inv["I5_DETECTS"] = (b["broken_periods"] > 0 and b["red_reached"] == b["broken_periods"]
                         and b["red_in_bound"])
    inv["I6_NEVER_FALL"] = res["salami"]["nf_fall_share"] >= 0.80
    g = res["guards"]
    inv["I7_GUARDS"] = (not g["copy_took"] and not g["past_took"] and g["shadow_took"]
                        and g["shadow_red_capped"])
    inv["I8_WIRING"] = res["wiring"]["mismatches"] == 0 and res["wiring"]["nights"] > 0
    res["invariants"] = inv
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default=OUT)
    for p in ("chained", "no-grace", "manual-baseline", "manual-scheduled", "weekly-only", "no-red",
              "take-in-copy", "backdated", "shadow-blocks"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    plants = [p for p in ("chained", "no-grace", "manual-baseline", "manual-scheduled", "weekly-only", "no-red",
                          "take-in-copy", "backdated", "shadow-blocks")
              if getattr(a, "plant_" + p.replace("-", "_"))]
    if plants:
        r = run(a.seed, plants[0])
        bad = [k for k, v in r["invariants"].items() if not v]
        print(json.dumps({"plant": plants[0], "failed": bad,
                          "weekly_lateness": r["measured"]["lateness_max"]}, indent=1))
        return 1 if bad else 0
    first = run(a.seed)
    again = run(a.seed)
    strip = lambda r: json.dumps({k: v for k, v in r.items() if k != "wiring"}, sort_keys=True, default=str)
    first["invariants"]["I9_DETERMINISTIC"] = strip(first) == strip(again)
    plants_run = {}
    for p in ("chained", "no-grace", "manual-baseline", "manual-scheduled", "weekly-only", "no-red",
              "take-in-copy", "backdated", "shadow-blocks"):
        r = run(a.seed, p)
        plants_run[p] = {"failed": [k for k, v in r["invariants"].items() if not v],
                         "measured_lateness_max": r["measured"]["lateness_max"],
                         "measured_lateness_mean": r["measured"]["lateness_mean"]}
    first["plants"] = plants_run
    want = {"chained": "I2_ANCHORED", "manual-baseline": "I6_NEVER_FALL", "no-red": "I5_DETECTS",
            "manual-scheduled": "I1_ONCE", "take-in-copy": "I7_GUARDS", "backdated": "I7_GUARDS",
            "shadow-blocks": "I7_GUARDS"}
    red = {p: w in plants_run[p]["failed"] for p, w in want.items()}
    first["plants_red"] = red
    ok = all(first["invariants"].values()) and all(red.values())
    first["verdict"] = (f"{'GREEN' if ok else 'RED'}: {sum(first['invariants'].values())} of "
                        f"{len(first['invariants'])} invariants hold; {sum(red.values())} of {len(red)} "
                        f"plants RED on their invariant ({len(plants_run)} switches run; weekly-only "
                        f"and no-grace reported as alternatives, not plants)")
    for m in MODELS:
        first[m].pop("nights", None)
    text = json.dumps(first, indent=1, default=str)
    # F66 second fold (CL-235, with prod-f77's agreement): every --out goes through
    # write_record, so one under artifacts/ can never replace a record; resolved
    # from the cwd as open() did, and written plainly outside the artifacts folder.
    gate_report.write_record(text, os.path.abspath(a.out))
    print(first["verdict"])
    print(json.dumps({k: first[k] for k in ("grace_sweep", "grace_pick", "invariants", "plants_red")},
                     indent=1, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
