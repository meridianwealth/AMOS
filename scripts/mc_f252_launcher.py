"""F252 / CL-935 step 4 gate: does a night-only background-session launcher take back the clear-wait, and keep its bounds?

Pre-registration: `research/R-F252-handsoff-launcher-cost.md`, section 5 "Step 4 — pre-registration" (8cc0ce64).
Nothing in the estate is built or touched; a policy is arithmetic over drawn sessions. Read-only.

    py -3.14 scripts/mc_f252_launcher.py --projects <claude projects dir> --gov <live data/governance dir> [--seed N]
        [--worlds 200] [--plant-no-supply-check | --plant-start-before-stop | --plant-no-limit]

Policies: D nothing; GN launch in the night window 21:00Z-10:00Z; GA launch at any hour. A launch happens when a
session DECLARED waiting to be cleared has been idle T minutes, the batch has a startable cluster (probability p),
and it has been launched fewer than R times this night window. A launch stops the old context, then starts the
new one (3.8 min to its first work act); a failed start (probability f) may be relaunched; past R a session is held
to 10:00Z. Clear-wait is the time a session TRULY done waits until a new context of it starts.
"""
from __future__ import annotations

import argparse, json, math, os, random, subprocess, sys

R24 = {
    "red": [
        "--plant-no-supply-check: launch whatever the batch holds; I1 must fail",
        "--plant-start-before-stop: start the new context before the old one stops; I2 must fail",
        "--plant-no-limit: relaunch a failed start without bound; I3 must fail",
    ],
    "green": ["no plant: I1 to I6 hold on every seed; I7 is reported and is not a bar"],
    "same_path": "the same pre-drawn cycles of every session under every policy, plant or not",
    "seeds": {"fixed": [252, 20261120], "fresh": "--seed"},
}
DAY = 1440.0
WEEK = 7 * DAY
T_IDLE, R_MAX, CAP_MIN = 60.0, 2, 600.0                  # section 4.1 / 5
START_MIN, PRICE_LAUNCH, PRICE_CUT = 3.8, 1.61, 1.61     # section 1.2
SESSIONS, CYCLES = 15, 150
M_GRID, P_GRID, F_GRID = (0.0, 0.1, 0.3, 0.5), (1.0, 0.5, 0.2), (0.0, 0.1, 0.3)
Z90 = 1.2815515655446004


def lognorm(rng, median, p90):
    return median * math.exp(rng.gauss(0.0, math.log(p90 / median) / Z90))


def in_night(t):                      # the launcher's window, 21:00Z-10:00Z (a parameter, section 4.1)
    h = (t % DAY) / 60.0
    return h >= 21.0 or h < 10.0


def next_night(t):
    return t if in_night(t) else (t // DAY) * DAY + 21 * 60.0


def window_id(t):                     # a night window is named by the 10:00Z that ends it
    return int((t + 14 * 60.0) // DAY)


def overnight(a, b):                  # minutes of [a, b) between 23:00Z and 10:00Z (section 1's span)
    m, d = 0.0, (a // DAY - 1) * DAY
    while d <= b:
        lo, hi = d + 23 * 60.0, d + DAY + 10 * 60.0
        m += max(0.0, min(b, hi) - max(a, lo))
        d += DAY
    return m


def his_clear(t, delay):              # his clear: only 10:00Z-21:00Z, `delay` after he is first able to act
    while True:
        h = (t % DAY) / 60.0
        start = t if 10.0 <= h < 21.0 else ((t // DAY) + (1 if h >= 21.0 else 0)) * DAY + 600.0
        left = 21 * 60.0 - (start % DAY)              # his minutes left that day
        if delay < left:
            return start + delay
        delay -= left                                 # the delay runs on in his next day's hours
        t = (start // DAY) * DAY + 21 * 60.0


def draw_world(rng):
    q = min(1.0, 0.37 * math.exp(rng.gauss(0.0, 0.25)))
    out = []
    for _ in range(SESSIONS):
        cyc = []
        for _ in range(CYCLES):
            cyc.append({"build": lognorm(rng, 60.6, 593.4), "done": rng.random() < q, "decl_u": rng.random(),
                        "follow": lognorm(rng, 120.0, 480.0), "clear": lognorm(rng, 14.0, 204.0),
                        "supply_u": rng.random(), "fail_u": [rng.random() for _ in range(4)]})
        out.append(cyc)
    return out


def run(world, policy, m, p, f, plant):
    res = {"wait_min": 0.0, "wait_night_min": 0.0, "launches": 0, "launched_ok": 0, "cuts": 0, "holds": 0,
           "cap_holds": 0, "no_supply_launches": 0, "two_live": 0, "max_per_night": 0}
    for cyc in world:
        t, k, per_night = 0.0, 0, {}
        while t < WEEK and k < CYCLES:
            c = cyc[k]
            k += 1
            t_e = t + c["build"]
            if t_e >= WEEK:
                break
            declared_done = c["done"] if c["decl_u"] >= m else (not c["done"])
            natural = his_clear(t_e, c["clear"]) if c["done"] else t_e + c["follow"]
            launch_at = None
            if policy != "D" and declared_done:
                cand = t_e + T_IDLE
                launch_at = next_night(cand) if policy == "GN" else cand
                if launch_at >= natural:
                    launch_at = None
            if launch_at is None:
                if c["done"]:
                    res["wait_min"] += natural - t_e
                    res["wait_night_min"] += overnight(t_e, natural)
                t = natural
                continue
            supply = c["supply_u"] < p
            if not supply and plant != "no_supply_check":
                if c["done"]:
                    res["wait_min"] += natural - t_e
                    res["wait_night_min"] += overnight(t_e, natural)
                t = natural
                continue
            if not supply:
                res["no_supply_launches"] += 1
            w = window_id(launch_at)
            tries, started = 0, None
            while True:
                n = per_night.get(w, 0)
                if n >= R_MAX and plant != "no_limit":
                    break
                per_night[w] = n + 1
                res["launches"] += 1
                res["max_per_night"] = max(res["max_per_night"], per_night[w])
                if plant == "start_before_stop":
                    res["two_live"] += 1
                if c["fail_u"][min(tries, 3)] >= f:
                    started = launch_at + (tries + 1) * START_MIN
                    break
                tries += 1
                if tries >= 50:                       # the no-limit plant's own stop, so the run ends
                    break
            if started is None:                       # held to 10:00Z, then waits for his clear as today
                res["holds"] += 1
                held_to = his_clear(launch_at, c["clear"])
                if c["done"]:
                    res["wait_min"] += held_to - t_e
                    res["wait_night_min"] += overnight(t_e, held_to)
                t = held_to
                continue
            res["launched_ok"] += 1
            if c["done"]:
                res["wait_min"] += started - t_e
                res["wait_night_min"] += overnight(t_e, started)
            else:
                res["cuts"] += 1
            if c["build"] > CAP_MIN:
                res["cap_holds"] += 1
            t = started
    res["usd"] = round(res["launches"] * PRICE_LAUNCH + res["cuts"] * PRICE_CUT, 2)
    return res


def leg_l(projects, gov):
    outs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "..", "research", "measure_f252_clears.py"),
                            projects, gov, "2026-11-13T20:09:00Z", "2026-11-20T14:00:00Z"], capture_output=True, text=True)
        outs.append(json.loads(r.stdout)["trigger_said_clear_then_idle_T_min"] if r.returncode == 0 else None)
    return outs[0] is not None and outs[0] == outs[1], outs[0]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--projects", required=True)
    ap.add_argument("--gov", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--plant-no-supply-check", action="store_true")
    ap.add_argument("--plant-start-before-stop", action="store_true")
    ap.add_argument("--plant-no-limit", action="store_true")
    a = ap.parse_args(argv)
    plant = ("no_supply_check" if a.plant_no_supply_check else "start_before_stop" if a.plant_start_before_stop
             else "no_limit" if a.plant_no_limit else None)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    report = {"prereg": "8cc0ce64", "plant": plant, "worlds": a.worlds, "seeds": {}}
    ok_all = True
    for seed in seeds:
        rng = random.Random(seed)
        worlds = [draw_world(rng) for _ in range(a.worlds)]
        cells = {}
        for m in M_GRID:
            for p in P_GRID:
                for f in F_GRID:
                    agg = {}
                    for pol in ("D", "GN", "GA"):
                        tot = {}
                        for w in worlds:
                            r = run(w, pol, m, p, f, plant)
                            for key, v in r.items():
                                tot[key] = max(tot.get(key, 0), v) if key == "max_per_night" else tot.get(key, 0) + v
                        agg[pol] = tot
                    cells[f"m={m} p={p} f={f}"] = agg
        base = cells["m=0.0 p=1.0 f=0.0"]
        i1 = sum(c[pol]["no_supply_launches"] for c in cells.values() for pol in ("GN", "GA"))
        i2 = sum(c[pol]["two_live"] for c in cells.values() for pol in ("GN", "GA"))
        i3 = max(c["GN"]["max_per_night"] for c in cells.values())
        i4 = (base["GN"]["wait_night_min"], base["D"]["wait_night_min"])
        back_gn = base["D"]["wait_min"] - base["GN"]["wait_min"]
        back_ga = base["D"]["wait_min"] - base["GA"]["wait_min"]
        inv = {"I1": i1 == 0, "I2": i2 == 0, "I3": i3 <= R_MAX, "I4": i4[0] <= 0.5 * i4[1],
               "I5": back_ga < 1.25 * back_gn}
        i7_m = next((m for m in M_GRID if cells[f"m={m} p=1.0 f=0.0"]["GN"]["cuts"]
                     > cells[f"m={m} p=1.0 f=0.0"]["GN"]["launched_ok"]), None)
        per_week = {k: {pol: {"wait_h": round(v[pol]["wait_min"] / 60 / a.worlds, 1),
                              "night_wait_h": round(v[pol]["wait_night_min"] / 60 / a.worlds, 1),
                              "launches": round(v[pol]["launches"] / a.worlds, 1),
                              "cuts": round(v[pol]["cuts"] / a.worlds, 1), "holds": round(v[pol]["holds"] / a.worlds, 2),
                              "cap_holds": round(v[pol]["cap_holds"] / a.worlds, 2),
                              "usd": round(v[pol]["usd"] / a.worlds, 1)} for pol in ("D", "GN", "GA")}
                    for k, v in cells.items()}
        report["seeds"][str(seed)] = {"invariants": inv, "I1_no_supply_launches": i1, "I2_two_live": i2,
                                      "I3_max_per_night": i3, "I4_night_wait_min_GN_D": i4,
                                      "I5_back_min_GN_GA": (back_gn, back_ga), "I7_smallest_m_cuts_exceed": i7_m,
                                      "per_world_week": per_week}
        ok_all = ok_all and all(inv.values())
    if plant is None:
        same, table = leg_l(a.projects, a.gov)
        report["I6_leg_L_identical"] = same
        report["I6_table"] = table
        ok_all = ok_all and same
    report["verdict"] = "PASS" if ok_all else "FAIL"
    print(json.dumps(report, indent=1, default=str))          # the full record goes to stdout; nothing is written
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
