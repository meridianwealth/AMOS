"""MC for F91 / CL-843: who receives a reopen when the closer no longer runs.
Pre-registration: the STEP 4 section of `research/R-CL843-reopen-onto-stopped-closer.md`,
committed in 8cf6e5e0 before this file was written. Every world, policy, measure and bar below is
copied from it.

POLICIES (the closer is the session the nightly reopens onto):
  i     never release; a closer that never acts again is cleared by hand after a lag drawn from
        the 13 observed hand clear-ups (step 1, A; derived from data)
  ii    release in the reopen's own nightly when the guarded registry reads the closer STOPPED
  ii_c  record the guarded reading at the reopen; release at a LATER nightly only when the recorded
        reading was STOPPED, this nightly's is MEASURED and STOPPED, and the closer made no act
        since the reopen's day began (any act refutes; activity can only PREVENT a release)

The registry reads a session LIVE exactly while its process is up; a reading is MEASURED only when
some entry is LIVE (the guard as built, `assignment_health.stopped_holder_findings`).

MEASURES
  FR  false releases / reopens onto closers who are not retired (they act again)
  ST  nightlies from the reopen to the release, for reopens landing after the closer retired
      (censored at day 60: counted as the nightlies left)

Run:  py -3.14 scripts/mc_cl843_reopen_release.py --run-on YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_cl843_reopen_release.json"

R24 = {
    "red": ["stopburst: single-read (ii) releases a returning closer's reopen (FR(ii) > 0) -> the B4 plant",
            "away: (ii-c) releases a returning closer's reopen (FR(ii-c) > 0) -> the B15 plant, its rate reported"],
    "green": ["steady and rulingwait: FR(ii-c) == 0 (the twins)",
              "mixed: FR(ii-c) <= 0.02, FR(ii-c) <= 0.1 x FR(ii), median ST(ii-c) <= 2, every seed"],
    "same_path": "every policy reads the identical pre-drawn world (process intervals, silences, nightly hours, reopens, activity draws)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

N_SESS = 12            # derived from data: 12 names in the registry (step 1, C)
DAYS = 60              # a priori: ~60 reopens a world, near the board's 63
P_REOPEN = 0.08        # derived from data: 63 reopens / 46 days / ~17 closers
ACT_MEAN_H = 1.0       # derived from data: resumed-gap p90 2.5 h -> exponential mean ~1.1 h
EVENING_P, EVENING_H = 0.5, (8.0, 14.0)        # a priori
STOP_P, STOP_FIRST_MIN, STOP_LAST_MIN = 0.1, 4.0, 8.0   # derived from data: 15:46 stop, 15:50 first, 15:54 last
RULING_P, RULING_H = 0.1, (43.0, 68.0)          # silences derived from data (base note); their rate a priori
AWAY_P, AWAY_NIGHTS = 0.04, (2, 3)              # a priori
RETIRE_P, RETIRE_DAY = 0.3, (5, 55)             # a priori
HAND_LAGS = [0, 0, 2, 5, 6, 6, 7, 7, 7, 7, 7, 10, 11]   # derived from data: step 1, A
BAR_FR, BAR_RATIO, BAR_ST = 0.02, 0.1, 2.0      # PASS bars, a priori (pre-registration)
FAIL_FR, FAIL_RATIO, FAIL_ST = 0.05, 0.5, 3.0   # FAIL bars, a priori (pre-registration)
KINDS = ("steady", "evening", "stopburst", "rulingwait", "away", "retire", "mixed")
FEATURES = {"steady": set(), "evening": {"evening"}, "stopburst": {"stop"}, "rulingwait": {"ruling"},
            "away": {"away"}, "retire": {"retire"},
            "mixed": {"evening", "stop", "ruling", "away", "retire"}}


def _merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _overlap(iv, a, b):
    return sum(max(0.0, min(y, b) - max(x, a)) for x, y in iv)


def _inside(iv, t):
    return any(x <= t < y for x, y in iv)


def world(kind, rng):
    """Pre-draw one world: per session its DOWN intervals (process not running) and SILENT intervals
    (running, no act); the nightly hours; the reopens; the hand clear-up lags."""
    f = FEATURES[kind]
    T = DAYS * 24.0
    down = [[] for _ in range(N_SESS)]
    silent = [[] for _ in range(N_SESS)]
    retired_at = [None] * N_SESS
    nightly = [d * 24.0 + rng.uniform(0, 24) for d in range(DAYS)]
    for s in range(N_SESS):
        for d in range(DAYS):
            if "evening" in f and rng.random() < EVENING_P:
                a = d * 24.0 + 18.0 + rng.uniform(0, 6)
                down[s].append((a, a + rng.uniform(*EVENING_H)))
            if "ruling" in f and rng.random() < RULING_P:
                a = d * 24.0 + rng.uniform(0, 24)
                silent[s].append((a, a + rng.uniform(*RULING_H)))
            if "away" in f and rng.random() < AWAY_P:
                a = d * 24.0 + rng.uniform(0, 24)
                down[s].append((a, a + 24.0 * rng.choice(AWAY_NIGHTS) + rng.uniform(0, 12)))
        if "retire" in f and rng.random() < RETIRE_P:
            retired_at[s] = rng.randint(*RETIRE_DAY) * 24.0 + rng.uniform(0, 24)
            down[s].append((retired_at[s], T + 1e6))
    if "stop" in f:
        for d in range(DAYS):
            if rng.random() < STOP_P:
                h = d * 24.0 + rng.uniform(1, 22)
                first = h + STOP_FIRST_MIN / 60
                for s in range(N_SESS):
                    up = first if s == 0 else h + rng.uniform(STOP_FIRST_MIN + 0.5, STOP_LAST_MIN) / 60
                    down[s].append((h, up))
                last = max(up for (_, up) in (down[s][-1] for s in range(N_SESS)))
                nightly[d] = rng.uniform(first, last)          # forced inside the window (the plant)
    down = [_merge(x) for x in down]
    silent = [_merge(x) for x in silent]
    reopens = [(d, s) for d in range(DAYS) for s in range(N_SESS) if rng.random() < P_REOPEN]
    lags = {i: rng.choice(HAND_LAGS) for i in range(len(reopens))}
    # one uniform per reopen per later nightly, for the activity refutation (same draws for every policy)
    u = {(i, n): rng.random() for i, (d, _) in enumerate(reopens) for n in range(d + 1, DAYS)}
    return {"down": down, "silent": silent, "retired_at": retired_at, "nightly": nightly,
            "reopens": reopens, "lags": lags, "u": u}


def reading(w, s, t):
    if all(_inside(w["down"][k], t) for k in range(N_SESS)):
        return "UNMEASURED"
    return "STOPPED" if _inside(w["down"][s], t) else "RUNNING"


def active_hours(w, s, a, b):
    """Hours in (a, b) the session is up AND not silent."""
    if b <= a:
        return 0.0
    gone = _merge(list(w["down"][s]) + list(w["silent"][s]))
    return (b - a) - _overlap(gone, a, b)


def run(w):
    """Per policy: (false releases, returning reopens, strands of reopens onto retired closers)."""
    out = {p: {"fr": 0, "ret": 0, "st": []} for p in ("i", "ii", "ii_c")}
    for i, (d, s) in enumerate(w["reopens"]):
        t_r = w["nightly"][d]
        ra = w["retired_at"][s]
        dead = ra is not None and ra <= t_r
        if ra is not None and not dead:
            continue                      # retires after the reopen: neither measure (pre-registered)
        first = reading(w, s, t_r)
        rel = {"i": (d + w["lags"][i]) if dead else None,
               "ii": d if first == "STOPPED" else None, "ii_c": None}
        if first == "STOPPED":
            day_start = d * 24.0
            for n in range(d + 1, DAYS):
                t_n = w["nightly"][n]
                if reading(w, s, t_n) != "STOPPED":
                    continue
                m = active_hours(w, s, day_start, t_n)
                acted = w["u"][(i, n)] < 1.0 - math.exp(-m / ACT_MEAN_H)
                if acted:
                    break                 # refuted: no release on this reopen
                rel["ii_c"] = n
                break
        for p, r in rel.items():
            if dead:
                out[p]["st"].append((r - d) if r is not None and r < DAYS else (DAYS - d))
            else:
                out[p]["ret"] += 1
                out[p]["fr"] += 1 if r is not None else 0
    return out


def summarise(kind, seed, n_worlds):
    agg = {p: {"fr": 0, "ret": 0, "st": []} for p in ("i", "ii", "ii_c")}
    for k in range(n_worlds):
        rng = random.Random(f"cl843|{seed}|{kind}|{k}")
        r = run(world(kind, rng))
        for p in agg:
            agg[p]["fr"] += r[p]["fr"]
            agg[p]["ret"] += r[p]["ret"]
            agg[p]["st"].extend(r[p]["st"])
    res = {}
    for p, a in agg.items():
        res[p] = {"FR": round(a["fr"] / a["ret"], 5) if a["ret"] else None, "false": a["fr"],
                  "returning": a["ret"], "dead": len(a["st"]),
                  "ST_median": statistics.median(a["st"]) if a["st"] else None,
                  "ST_p90": sorted(a["st"])[int(0.9 * (len(a["st"]) - 1))] if a["st"] else None}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = args.seeds or [7, 11, fresh]
    summary = {f"{k}|{s}": summarise(k, s, args.worlds) for s in seeds for k in KINDS}

    verdict = {}
    for s in seeds:
        g = lambda k, p, m: summary[f"{k}|{s}"][p][m]
        mx_c, mx_ii, st_c = g("mixed", "ii_c", "FR"), g("mixed", "ii", "FR"), g("mixed", "ii_c", "ST_median")
        v = {
            "plant_stopburst_ii_red": (g("stopburst", "ii", "FR") or 0) > 0,
            "plant_away_iic_red": (g("away", "ii_c", "FR") or 0) > 0,
            "twin_steady_iic_zero": g("steady", "ii_c", "false") == 0,
            "twin_rulingwait_iic_zero": g("rulingwait", "ii_c", "false") == 0,
            "mixed_FR_iic": mx_c, "mixed_FR_ii": mx_ii, "mixed_ST_iic": st_c,
            "mixed_ST_i": g("mixed", "i", "ST_median"),
            "away_FR_iic_B15": g("away", "ii_c", "FR"),
        }
        v["pass"] = (v["plant_stopburst_ii_red"] and v["plant_away_iic_red"] and v["twin_steady_iic_zero"]
                     and v["twin_rulingwait_iic_zero"] and mx_c <= BAR_FR and mx_c <= BAR_RATIO * mx_ii
                     and st_c <= BAR_ST)
        v["fail"] = (not v["plant_stopburst_ii_red"] or not v["plant_away_iic_red"]
                     or mx_c > FAIL_FR or mx_c > FAIL_RATIO * mx_ii or st_c > FAIL_ST)
        verdict[str(s)] = v
    if all(v["pass"] for v in verdict.values()):
        result = "PASS"
    elif any(v["fail"] for v in verdict.values()):
        result = "FAIL"
    else:
        result = "INCONCLUSIVE"
    body = json.dumps({"gate": "mc_cl843_reopen_release", "run_on": args.run_on, "R24": R24,
                       "seeds": seeds, "worlds_per_kind": args.worlds,
                       "constants": {"N_SESS": N_SESS, "DAYS": DAYS, "P_REOPEN": P_REOPEN,
                                     "ACT_MEAN_H": ACT_MEAN_H, "EVENING": [EVENING_P, EVENING_H],
                                     "STOP": [STOP_P, STOP_FIRST_MIN, STOP_LAST_MIN],
                                     "RULING": [RULING_P, RULING_H], "AWAY": [AWAY_P, AWAY_NIGHTS],
                                     "RETIRE": [RETIRE_P, RETIRE_DAY], "HAND_LAGS": HAND_LAGS,
                                     "PASS": [BAR_FR, BAR_RATIO, BAR_ST], "FAIL": [FAIL_FR, FAIL_RATIO, FAIL_ST]},
                       "summary": summary, "verdict": verdict, "result": result,
                       "gate_result": "GREEN" if result == "PASS" else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    for key, row in summary.items():
        print(key, json.dumps(row))
    for key, v in verdict.items():
        print("verdict", key, json.dumps(v))
    print("RESULT", result, "->", held)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
