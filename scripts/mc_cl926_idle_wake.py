"""R-CL926 gate: wake policies for idle sessions, simulated as pre-registered in
research/R-CL926-idle-session-wake.md ("Step 4 pre-registration", commit 6c0d94b7).
Written after that commit; committed alone before any scored run. Nothing here is
built in the estate: a policy is arithmetic over drawn idle episodes.

Policies:  D  nothing
           A  the timer as handed: every 4 h the assistant wakes and messages every idle session
           F  (W1)+(W4): the timer messages only sessions DECLARED runnable, or declared waiting
              on an event that has happened
           R  (W1)+(W2)+(W4): as F, and a session declaring RUNNABLE is re-prompted at once by its
              own hook, at most K times an episode; after K it is named and not woken again

Fixed in this file BEFORE any run, where the pre-registration left room:
  * the timer's first fire inside an episode comes after a uniform 0..240 minutes;
  * a wrong declaration stays wrong for the whole episode (the worst case for F and R);
  * I2 and I3 are judged on sums over the 1,000 worlds at m = 0;
  * leg L's dollars count 6 assistant wakes a day over the live window and one warm re-prompt
    per NEXT episode.

Run:  py -3.14 scripts/mc_cl926_idle_wake.py --projects <claude projects dir>             # fixed seeds
      py -3.14 scripts/mc_cl926_idle_wake.py --projects <dir> --seed N                     # a fresh seed
      ... --plant-no-declare | --plant-no-cap | --plant-w2-waits
Prints one JSON line per seed and PASS or FAIL. Writes nothing.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import math
import os
import random
import re
import sys

R24 = {
    "red": [
        "--plant-no-declare: R and F treat every idle session as RUNNABLE; I1 must fail",
        "--plant-no-cap: K unlimited, a misdeclared RUNNABLE is re-prompted every 10 minutes; I4 must fail",
        "--plant-w2-waits: (W2) acts only when the timer fires; I3 must fail",
    ],
    "green": ["no plant: I1 to I5 hold on every seed; I6 is reported and is not a bar"],
    "same_path": "the same drawn episodes under every policy, plant or not",
    "seeds": {"fixed": [926, 20261120], "fresh": "--seed"},
}
WORLDS, SESSIONS, EPISODES = 1000, 15, 40          # 590 episodes, 15 sessions, 6.69 days (step 1.2)
M_GRID = (0.0, 0.1, 0.2, 0.3, 0.5)
KINDS = ("CLEAR", "HUSSAIN", "NONE", "NEXT", "PEER")
# step 1.2: episodes, median minutes, p90 minutes (derived from data)
RECORD = {"CLEAR": (118, 47.7, 844.6), "HUSSAIN": (56, 35.0, 871.3), "NONE": (162, 12.6, 134.4),
          "NEXT": (73, 26.4, 296.8), "PEER": (181, 11.3, 47.8)}
SHARE_SIGMA = 0.25                                  # chosen a priori (pre-registration)
TIMER_MIN, K = 240.0, 2                             # step 3b: chosen a priori
WARM_USD, COLD_USD, ASSISTANT_USD, CACHE_MIN = 0.20, 2.40, 2.10, 60.0   # step 2.2
DAYS = 7
AS_OF = "2026-11-20T12:00:00Z"
SINCE = "2026-11-13T20:09:00Z"


def draw_world(rng, m):
    w = [RECORD[k][0] * math.exp(rng.gauss(0.0, SHARE_SIGMA)) for k in KINDS]
    eps = []
    for _ in range(SESSIONS * EPISODES):
        k = rng.choices(KINDS, weights=w)[0]
        _, med, p90 = RECORD[k]
        t = max(5.0, math.exp(rng.gauss(math.log(med), (math.log(p90) - math.log(med)) / 1.2816)))
        d = k if rng.random() >= m else rng.choice([x for x in KINDS if x != k])
        eps.append({"kind": k, "declared": d, "minutes": t, "first_fire": rng.uniform(0.0, TIMER_MIN),
                    "event_at": t * rng.uniform(0.2, 1.0) if k == "PEER" else None})
    return eps


def acts(e, t):
    """Does a wake at minute t of the episode find the session able to work?"""
    return e["kind"] == "NEXT" or (e["kind"] == "PEER" and t >= e["event_at"])


def policy(eps, name, plant):
    hours = usd = 0.0
    blocked = max_reprompts = 0
    for e in eps:
        T, done = e["minutes"], False
        declared = "NEXT" if (plant == "no-declare" and name in ("F", "R")) else e["declared"]
        named = False
        last_wake = 0.0
        # ---- (W2): the session's own hook, at the end of the turn
        if name == "R" and declared == "NEXT" and plant != "w2-waits":
            n, t = 0, 0.0
            while not done and (plant == "no-cap" or n < K) and t < T:
                n += 1
                usd += WARM_USD
                blocked += e["kind"] in ("CLEAR", "HUSSAIN")
                if acts(e, t):
                    hours += (T - t) / 60.0
                    done = True
                t += 10.0 if plant == "no-cap" else 0.0
                if plant != "no-cap" and not done and n >= K:
                    break
            max_reprompts = max(max_reprompts, n)
            named = not done
        # ---- the timer
        if name in ("A", "F", "R") and not done and not named:
            t = e["first_fire"]
            while t < T and not done:
                if name == "A":
                    message = True
                else:
                    message = declared == "NEXT" or (declared == "PEER" and e["kind"] == "PEER"
                                                     and t >= e["event_at"])
                if message:
                    usd += WARM_USD if (t - last_wake) < CACHE_MIN else COLD_USD
                    last_wake = t
                    blocked += e["kind"] in ("CLEAR", "HUSSAIN")
                    if acts(e, t):
                        hours += (T - t) / 60.0
                        done = True
                t += TIMER_MIN
    if name != "D":
        usd += DAYS * (24 * 60 / TIMER_MIN) * ASSISTANT_USD
    return {"hours": hours, "usd": usd, "blocked": blocked, "max_reprompts": max_reprompts}


# --------------------------------------------------------------------------- leg L, the live record
HUSSAIN = re.compile(r"\b(wait\w*|until|once|when|after|needs?)\b[^.\n]{0,90}\b(Hussain|he (?:has )?(?:rule[sd]?|typed|approve[sd]?)"
                     r"|his (?:ruling|word|typed|approval|batch|confirm))", re.I)
PEER = re.compile(r"\b(wait\w*|until|once|when|after)\b[^.\n]{0,90}\b(the assistant|amos-assistant|A\d{1,2}\b|my turn|the queue"
                  r"|close (?:result|finishes|is)|relay\w*|report(?:s|ed)?\b)", re.I)
CLEAR = re.compile(r"clear-ready|\b(after|until|once|ready (?:for|to be)|have Hussain|asked|safe to)\b[^.\n]{0,70}"
                   r"/?\bclear(?:ed|s)?\b", re.I)
NEXT = re.compile(r"\b(NEXT\b|next step|then I\b|I (?:will|land|commit|start|continue|write|run)\b|still owed|remaining)", re.I)


def _ts(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def _text(msg):
    c = (msg or {}).get("content")
    if isinstance(c, str):
        return c, True
    parts = [b.get("text") or "" for b in c or [] if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(parts), bool(parts)


def leg_l(projects):
    """Policy R on the live episodes that ended by AS_OF, kind as declared and true, PEER left out."""
    since, as_of = _ts(SINCE), _ts(AS_OF)
    n_next = 0
    minutes = 0.0
    for d in sorted(glob.glob(os.path.join(projects, "C--dev-AdaptiveApex-wt-A*"))):
        if not re.fullmatch(r"A\d{1,2}", os.path.basename(d).rsplit("-", 1)[-1]):
            continue
        marks = []
        for f in glob.glob(os.path.join(d, "*.jsonl")):
            last = ""
            with open(f, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    msg = r.get("message") if isinstance(r.get("message"), dict) else None
                    if r.get("isSidechain") or not r.get("timestamp") or not msg:
                        continue
                    if r.get("type") == "assistant":
                        t, _ = _text(msg)
                        last = t if t.strip() else last
                        if msg.get("stop_reason") == "end_turn":
                            marks.append((_ts(r["timestamp"]), "end", last))
                    elif r.get("type") == "user":
                        t, is_prompt = _text(msg)
                        if is_prompt:
                            marks.append((_ts(r["timestamp"]), "prompt", t))
        marks.sort(key=lambda x: x[0])
        for a, b in zip(marks, marks[1:]):
            if a[1] == "end" and b[1] == "prompt" and a[0] >= since and b[0] <= as_of:
                m = (b[0] - a[0]).total_seconds() / 60.0
                said = a[2][-1500:]
                if m >= 5.0 and not CLEAR.search(said) and not HUSSAIN.search(said) \
                        and not PEER.search(said) and NEXT.search(said):
                    n_next += 1
                    minutes += m
    days = (as_of - since).total_seconds() / 86400.0
    return {"next_episodes": n_next, "hours_back": round(minutes / 60.0, 2),
            "usd": round(n_next * WARM_USD + days * (24 * 60 / TIMER_MIN) * ASSISTANT_USD, 2)}


def run(seed, projects, plant):
    rng = random.Random(seed)
    table, blocked_r_m0, max_rep = {}, 0, 0
    for m in M_GRID:
        tot = {p: {"hours": 0.0, "usd": 0.0, "blocked": 0} for p in ("D", "A", "F", "R")}
        for _ in range(WORLDS):
            eps = draw_world(rng, m)
            for p in tot:
                r = policy(eps, p, plant)
                for key in ("hours", "usd", "blocked"):
                    tot[p][key] += r[key]
                if p == "R":
                    max_rep = max(max_rep, r["max_reprompts"])
                    if m == 0.0:
                        blocked_r_m0 += r["blocked"]
        table[str(m)] = {p: {"hours_back_per_world": round(v["hours"] / WORLDS, 1),
                             "usd_per_world": round(v["usd"] / WORLDS, 1),
                             "usd_per_hour_back": (round(v["usd"] / v["hours"], 2) if v["hours"] else None),
                             "blocked_wakes_per_world": round(v["blocked"] / WORLDS, 1)}
                         for p, v in tot.items()}
    m0 = table["0.0"]
    first, second = leg_l(projects), leg_l(projects)
    cross = next((m for m in M_GRID if table[str(m)]["R"]["usd_per_hour_back"] is not None
                  and table[str(m)]["A"]["usd_per_hour_back"] is not None
                  and table[str(m)]["R"]["usd_per_hour_back"] > table[str(m)]["A"]["usd_per_hour_back"]), None)
    inv = {
        "I1_R_wakes_no_blocked_at_m0": blocked_r_m0 == 0,
        "I2_R_beats_A_at_m0": (m0["R"]["hours_back_per_world"] > m0["A"]["hours_back_per_world"]
                               and m0["R"]["usd_per_world"] < m0["A"]["usd_per_world"]),
        "I3_R_beats_F_at_m0": m0["R"]["hours_back_per_world"] > m0["F"]["hours_back_per_world"],
        "I4_reprompts_at_most_K": max_rep <= K,
        "I5_leg_L_identical_twice": first == second,
    }
    return {"seed": seed, "plant": plant, "worlds_per_m": WORLDS, "invariants": inv,
            "I1_blocked_wakes_R_m0": blocked_r_m0, "I4_max_reprompts": max_rep,
            "I5_leg_L": first, "I6_reported": {"by_m": table, "first_m_where_R_costs_more_per_hour_than_A": cross}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--projects", required=True, help="the Claude projects dir, read-only, for leg L")
    ap.add_argument("--seed", type=int)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-no-declare", action="store_true")
    g.add_argument("--plant-no-cap", action="store_true")
    g.add_argument("--plant-w2-waits", action="store_true")
    a = ap.parse_args(argv)
    plant = ("no-declare" if a.plant_no_declare else "no-cap" if a.plant_no_cap
             else "w2-waits" if a.plant_w2_waits else None)
    bad = False
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        res = run(s, a.projects, plant)
        print(json.dumps(res))
        bad |= not all(res["invariants"].values())
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
