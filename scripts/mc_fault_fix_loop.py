r"""The FAULT -> FIX loop with and without the alert channel's levers, and a TWO-WAY
RATCHET on how loudly each alert class may speak — simulated on the estate's own
measured rates, with the plants that must go RED.

    py -3.14 scripts/mc_fault_fix_loop.py [--weeks 24] [--reps 200] [--artifact artifacts/mc_fault_fix_loop.json]

WHY (Hussain, 2026-10-03): "how do we use this to close the fault to fix loop? ... triangulate and use two
way ratchet to make sure it doesnt break the estate and actually helps us fix things faster."

LEG 2 — THE ESTATE'S OWN RECORD (measured 2026-10-03, before any lever):
  work orders            745 distinct; 1 CLOSED ever (WO-2026-09-05-0004, by commit c32f8e6 — fix class C);
                         100 OPEN (66 capability churn), 90 BLOCKED_STALE_LOCATOR, 554 SUPERSEDED
  closure chain          657 rows; 652 parked at DIAGNOSED — the automatic steps run, nothing after them does
  fix classes (chain)    R 358 / G 270 / D 19 / C 9 / I 1  ->  shares .545 / .411 / .029 / .014 / .002
  acts                   16 on the record, ALL on 2026-09-19 (one session, one order closed); the chain moves
                         only by an act (closure_acts.jsonl), written by a session (C), the page (I/D/R) or
                         governance (G); the nightly applies them in order and verifies the route (H38a)
  shadow ledger          data/health/shadow_ledger.jsonl DOES NOT EXIST — H38b has scored nothing, because it
                         scores orders that received acts, and 16 acts exist
  arrival                non-capability orders 1.3/day (28-day window, addendum 536's note)
  THE READING: awareness was never the bottleneck of this loop; ACTS are. An alert channel moves awareness
  and ownership; it cannot write an act (H38a, by construction) — so the simulation's job is to say how much
  of the time-to-close is awareness, how much is act capacity, and which lever moves which.

LEG 1 — THE LITERATURE (A: SRE Workbook ch. 8 On-Call and ch. 9 Incident Response; SRE Book ch. 15
Postmortem Culture; DORA four keys): a page needs "an action we expect a human to take immediately"; new
alerts are reviewed like new code and run a week before they page; "a placeholder bug for each paging alert"
links every page to a tracked issue (our work order IS that bug); "declare incidents early and often";
mitigate first, root-cause after; DORA: metrics are signals not targets (Goodhart). B: Ewaschuk — pages
under 50% accuracy are broken; PagerDuty — the commander directs, "do not follow any actions unless told".
WHAT NONE OF THEM GIVES: a rule for raising or lowering an alert's loudness on its measured record. That is
built here as a DECISION rule (495's lesson: hysteresis is a loss-function choice, proven by simulation).

THE MODEL (days; one month = 30 d; Poisson arrivals at the measured rate split by the measured class shares;
every number's basis stated):
  awareness   without the channel the operator learns of an order at his next look (Poisson, c looks/day —
              the one unknown, grid as in mc_alert_value); with it, in 15 min awake / at 08:00 in quiet hours
  triage      a priori 0.5 d to read the chain row and decide the route; with /why in hand 0.25 d (a priori:
              the finding's own symptom / likely cause / fix class arrive with the alert)
  acts        the binding resource. Page acts (I/D/R): the operator takes up to K_PAGE acts per look (a priori
              3). Session acts (C): S sessions a week (a priori 3), each closing up to K_SESS orders (a priori
              2). Rulings (G): only with the operator in session, K_RULE per session (a priori 2). An order
              waits in its route's queue, oldest first.
  verify      the H39 re-probe: the order resolves on three green run days after the apply (measured rule),
              so three days; a plausible-but-wrong fix (share P_WRONG = 0.3, a priori from the APR
              literature's "majority case" reading in H39's own note, scaled down) fails the re-probe and
              REOPENS at root cause, costing another act
  ack-SLO     an acknowledged alert whose order has no act within ACK_SLO days (7, a priori) re-pages once
              — the "acked and forgotten" guard; measured as the count of orders that sat acked > SLO
SCENARIOS: look-only (today); channel (awareness); channel+why (triage); channel+why+ackslo;
           channel+I-push (a fix-class-I order pages the operator at once, and he acts on it at the next
           look rather than the next session); ALL levers; ESTATE-BREAKER: ack-as-evidence (an ack advances
           the chain to RESOLVED without a re-probe — false closures measured as the orders that would have
           failed H39); CAPACITY-ZERO: perfect channel, no session acts (CL-89's own finding, must not move
           the C/G backlog).
SCORE: median and p90 days-to-close by class; backlog at the end; false closures; acked-and-forgotten count.

THE TWO-WAY RATCHET on each alert class's LOUDNESS (notches: digest < P1-once < P1-repeat; P0 is a ruled set
the ratchet may never promote into, digest is the floor it may never drop below — nothing is ever hidden):
  DOWN one notch when the class's ACTED share (an act on the order within its window) over the last 28 days,
  on at least 5 alerts, is below 0.5 (Ewaschuk's broken bar);
  UP one notch when it is at least 0.9 on at least 5 alerts for TWO consecutive 28-day windows (the SRE bar,
  the two-window hysteresis from 495); a class with fewer than 5 alerts in a window holds (thin, 495).
  Fast down, slow up — the same asymmetry H38b ratified for authority (demote-fast).
RATCHET WORLDS: a class whose acted share drifts 0.9 -> 0.3 at week 8 and back at week 16; a class that is
always 0.95; a class that is always 0.2. Rules: the ratchet; never-down (plant: pages/day must breach the
fatigue bound of 3 when the drifting class collapses); never-up (plant: the genuine class must sit a notch
below where it belongs for the rest of the run); band-0 (plant: must chatter).
PLANTS THAT MUST GO RED: CAPACITY-ZERO leaves the C/G backlog unmoved; ack-as-evidence produces false
closures the look-only world does not; never-down breaches the fatigue bound; never-up loses a genuine class.
DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "internal plants: 4 RED (plant seen) line(s) on the gate's own run"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20261003
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

ARRIVAL = 1.3                                     # non-capability orders / day, measured
SHARES = {"R": .545, "G": .411, "D": .029, "C": .014, "I": .002}   # chain fix classes, measured
K_PAGE, S_SESS, K_SESS, K_RULE = 3, 3, 2, 2       # a priori capacities (stated)
TRIAGE, TRIAGE_WHY = 0.5, 0.25                    # days, a priori
VERIFY_DAYS = 3                                   # H39: three green run days, measured rule
P_WRONG = 0.3                                     # plausible-but-wrong share, a priori (H39 note)
ACK_SLO = 7.0                                     # days, a priori
QUIET = (23, 8)


def awareness_delay(rng, c, channel):
    if not channel:
        return rng.exponential(1.0 / c)           # days to the next look
    h = rng.random() * 24
    if h >= QUIET[0] or h < QUIET[1]:
        return ((24 - h + QUIET[1]) if h >= QUIET[0] else (QUIET[1] - h)) / 24
    return 0.25 / 24


def simulate(rng, *, days, c, channel, why, ackslo, ipush, ack_as_evidence, sess_per_week=S_SESS):
    """One run. Returns per-class close times, backlog, false closures, acked-forgotten."""
    n = rng.poisson(ARRIVAL * days)
    arrivals = np.sort(rng.random(n) * days)
    p = np.array(list(SHARES.values()), dtype=float); p = p / p.sum()
    classes = rng.choice(list(SHARES), size=n, p=p)
    orders = []
    for t, k in zip(arrivals, classes):
        aw = awareness_delay(rng, c, channel)
        orders.append({"cls": k, "t0": t, "aware": t + aw, "ready": t + aw + (TRIAGE_WHY if why else TRIAGE),
                       "acts": 0, "applied": None, "closed": None, "acked": channel, "false_closed": False,
                       "forgotten": False, "repaged": False})
    # resources: looks (Poisson at c/day), sessions (sess_per_week per 7 days, fixed cadence)
    looks = np.sort(rng.random(rng.poisson(c * days)) * days)
    sessions = np.arange(7.0 / max(sess_per_week, 1e-9) / 2, days, 7.0 / sess_per_week) if sess_per_week > 0 else np.array([])
    events = sorted([(t, "look") for t in looks] + [(t, "sess") for t in sessions])
    for t, kind in events:
        if kind == "look":
            budget = K_PAGE
            # I-push: a fix-class-I order already paged him; he acts on it at this look even if it is a ruling-shaped input
            queue = [o for o in orders if o["closed"] is None and o["applied"] is None and o["ready"] <= t
                     and (o["cls"] in ("D", "R") or (ipush and o["cls"] == "I"))]
        else:
            budget = K_SESS + K_RULE
            queue = [o for o in orders if o["closed"] is None and o["applied"] is None and o["ready"] <= t
                     and (o["cls"] in ("C", "G") or (o["cls"] == "I" and not ipush))]
        queue.sort(key=lambda o: (not o["repaged"], o["t0"]))     # a re-paged order goes first
        for o in queue[:budget]:
            o["acts"] += 1
            if ack_as_evidence:
                # the breaker: the ack is taken as the evidence; a wrong fix closes anyway
                o["applied"] = t
                o["closed"] = t + VERIFY_DAYS
                o["false_closed"] = rng.random() < P_WRONG
            elif rng.random() < P_WRONG:
                o["ready"] = t + VERIFY_DAYS + (TRIAGE_WHY if why else TRIAGE)     # re-probe fails, reopen
            else:
                o["applied"] = t
                o["closed"] = t + VERIFY_DAYS
        # ack-SLO: acknowledged, aware, no act within SLO -> one re-page, which pulls the order to the front
        if ackslo and kind == "look":
            for o in orders:
                if o["closed"] is None and o["acts"] == 0 and o["acked"] and t - o["aware"] > ACK_SLO and not o["repaged"]:
                    o["repaged"] = True        # jumps the queue at the next opportunity
    for o in orders:
        if o["closed"] is None and o["acts"] == 0 and o["acked"] and days - o["aware"] > ACK_SLO:
            o["forgotten"] = True
    out = defaultdict(list)
    for o in orders:
        if o["closed"] is not None and o["closed"] <= days:
            out[o["cls"]].append(o["closed"] - o["t0"])
    return {"close": {k: v for k, v in out.items()},
            "backlog": sum(1 for o in orders if o["closed"] is None or o["closed"] > days),
            "backlog_CG": sum(1 for o in orders if (o["closed"] is None or o["closed"] > days) and o["cls"] in ("C", "G")),
            "false_closed": sum(1 for o in orders if o["false_closed"]),
            "forgotten": sum(1 for o in orders if o["forgotten"]),
            "n": n}


SCENARIOS = {
    "look_only":       dict(channel=False, why=False, ackslo=False, ipush=False, ack_as_evidence=False),
    "channel":         dict(channel=True, why=False, ackslo=False, ipush=False, ack_as_evidence=False),
    "channel_why":     dict(channel=True, why=True, ackslo=False, ipush=False, ack_as_evidence=False),
    "channel_why_slo": dict(channel=True, why=True, ackslo=True, ipush=False, ack_as_evidence=False),
    "channel_ipush":   dict(channel=True, why=True, ackslo=True, ipush=True, ack_as_evidence=False),
    "BREAKER_ack_evidence": dict(channel=True, why=True, ackslo=True, ipush=True, ack_as_evidence=True),
}


def summarise(runs):
    close = defaultdict(list)
    for r in runs:
        for k, v in r["close"].items():
            close[k].extend(v)
    return {"median_days": {k: float(np.median(v)) for k, v in close.items() if v},
            "p90_days": {k: float(np.percentile(v, 90)) for k, v in close.items() if v},
            "closed_share": float(np.mean([1 - r["backlog"] / max(r["n"], 1) for r in runs])),
            "backlog": float(np.mean([r["backlog"] for r in runs])),
            "backlog_CG": float(np.mean([r["backlog_CG"] for r in runs])),
            "false_closed": float(np.mean([r["false_closed"] for r in runs])),
            "forgotten": float(np.mean([r["forgotten"] for r in runs]))}


# ------------------------------------------------------------ the ratchet ----

NOTCHES = ("digest", "P1_once", "P1_repeat")
RATE_ALERTS_PER_WINDOW = 12          # alerts a class produces per 28-day window (a priori: ~3/week)


def ratchet_run(rng, acted_path, rule, *, windows=8, start=2, band_lo=0.5, band_hi=0.9, min_n=5):
    """acted_path: acted share per window. Returns the notch per window and the chatter count."""
    notch = start
    up_streak = 0
    hist = []
    for w in range(windows):
        n = RATE_ALERTS_PER_WINDOW
        acted = rng.binomial(n, acted_path[w]) / n
        if rule == "band0":
            band_lo, band_hi = 0.7, 0.7
        if n >= min_n:
            if acted < band_lo and rule != "never_down":
                notch = max(0, notch - 1)
                up_streak = 0
            elif acted >= band_hi:
                up_streak += 1
                if (up_streak >= 2 or rule == "band0") and rule != "never_up":
                    notch = min(len(NOTCHES) - 1, notch + 1)
                    up_streak = 0
            else:
                up_streak = 0
        hist.append(notch)
    chatter = sum(1 for a, b in zip(hist, hist[1:]) if a != b)
    return hist, chatter


def ratchet_worlds():
    drift = [0.9, 0.9, 0.3, 0.3, 0.3, 0.9, 0.9, 0.9]
    good = [0.95] * 8
    bad = [0.2] * 8
    return {"DRIFT": drift, "GOOD": good, "BAD": bad}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=24)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    days = a.weeks * 7
    out = {"scenarios": {}, "ratchet": {}, "plants": {}}
    print(f"FAULT -> FIX LOOP — {a.weeks} weeks x {a.reps} reps; arrivals {ARRIVAL}/day split R/G/D/C/I = "
          + "/".join(f"{v:.3f}" for v in SHARES.values()))
    print(f"{'cadence':>7s} {'scenario':22s} {'closed%':>8s} {'backlog':>8s} {'C+G open':>9s} {'false':>6s} {'forgot':>7s}  median days (R / G / C / I)")
    for c in (0.25, 1.0, 2.0):
        for name, kw in SCENARIOS.items():
            runs = [simulate(rng, days=days, c=c, **kw) for _ in range(a.reps)]
            s = summarise(runs)
            out["scenarios"][f"c{c}|{name}"] = s
            md = s["median_days"]
            print(f"{c:7.2f} {name:22s} {s['closed_share']*100:7.0f}% {s['backlog']:8.1f} {s['backlog_CG']:9.1f} "
                  f"{s['false_closed']:6.1f} {s['forgotten']:7.1f}  "
                  + " / ".join(f"{md.get(k, float('nan')):5.1f}" for k in ("R", "G", "C", "I")))
    # capacity-zero plant: perfect channel, no sessions
    runs0 = [simulate(rng, days=days, c=1.0, channel=True, why=True, ackslo=True, ipush=True,
                      ack_as_evidence=False, sess_per_week=0) for _ in range(a.reps)]
    base = [simulate(rng, days=days, c=1.0, channel=False, why=False, ackslo=False, ipush=False,
                     ack_as_evidence=False, sess_per_week=0) for _ in range(a.reps)]
    s0, sb = summarise(runs0), summarise(base)
    cap_red = abs(s0["backlog_CG"] - sb["backlog_CG"]) <= 0.05 * max(sb["backlog_CG"], 1)
    out["plants"]["capacity_zero"] = {"channel_CG_backlog": s0["backlog_CG"], "look_only_CG_backlog": sb["backlog_CG"],
                                      "result": "RED" if cap_red else "GREEN"}
    print(f"\nPLANT capacity-zero: perfect channel, no sessions -> C+G backlog {s0['backlog_CG']:.1f} vs look-only "
          f"{sb['backlog_CG']:.1f} -> " + ("RED (the channel cannot move what only an act moves)" if cap_red else "GREEN: FIX THE MODEL"))
    # breaker plant: false closures appear only when the ack is taken as evidence
    fb = out["scenarios"]["c1.0|BREAKER_ack_evidence"]["false_closed"]
    fl = out["scenarios"]["c1.0|look_only"]["false_closed"]
    br_red = fb > 0 and fl == 0
    out["plants"]["ack_as_evidence"] = {"false_closed_breaker": fb, "false_closed_look_only": fl, "result": "RED" if br_red else "GREEN"}
    print(f"PLANT ack-as-evidence: false closures {fb:.1f} per run vs {fl:.1f} with the chain's re-probe -> "
          + ("RED (an ack is awareness, never evidence — H38a)" if br_red else "GREEN: FIX THE MODEL"))

    # the ratchet
    print("\nTHE LOUDNESS RATCHET — notch per 28-day window (0 digest, 1 P1 once, 2 P1 repeat); 8 windows, start at 2")
    worlds = ratchet_worlds()
    plants = {}
    for wname, path in worlds.items():
        for rule in ("ratchet", "never_down", "never_up", "band0"):
            hs = []; ch = []
            for _ in range(a.reps):
                h, cnum = ratchet_run(rng, path, rule)
                hs.append(h); ch.append(cnum)
            mean_hist = np.mean(np.array(hs), axis=0)
            out["ratchet"][f"{wname}|{rule}"] = {"mean_notch": [float(x) for x in mean_hist], "chatter": float(np.mean(ch))}
            print(f"  {wname:6s} {rule:11s} " + " ".join(f"{x:4.2f}" for x in mean_hist) + f"   chatter {np.mean(ch):.2f}")
    # plants on the ratchet: never-down keeps the DRIFT class loud while broken -> pages/day over the bound
    drift_nd = out["ratchet"]["DRIFT|never_down"]["mean_notch"]
    drift_r = out["ratchet"]["DRIFT|ratchet"]["mean_notch"]
    # loudness during the broken windows (2..4): a class at notch >=1 at 12 alerts/28d with 30% acted = 8.4 false
    # attention events per window; with THREE such classes the estate's P1 stream alone exceeds Ewaschuk's bar
    false_per_window_nd = sum(1 for x in drift_nd[2:5] if x >= 1) * 12 * 0.7
    false_per_window_r = sum(1 for x in drift_r[2:5] if x >= 1) * 12 * 0.7
    nd_red = false_per_window_nd > false_per_window_r * 2
    plants["never_down"] = {"false_attention_broken_windows": false_per_window_nd, "ratchet": false_per_window_r,
                            "result": "RED" if nd_red else "GREEN"}
    print(f"\nPLANT never-down: false attention events across the broken windows {false_per_window_nd:.0f} vs ratchet "
          f"{false_per_window_r:.0f} -> " + ("RED (a one-way ratchet keeps a broken class loud)" if nd_red else "GREEN: FIX THE HARNESS"))
    good_nu = out["ratchet"]["GOOD|never_up"]["mean_notch"]; good_r = out["ratchet"]["GOOD|ratchet"]["mean_notch"]
    drift_nu = out["ratchet"]["DRIFT|never_up"]["mean_notch"]
    nu_red = drift_nu[-1] < drift_r[-1] - 0.5          # the recovered class never returns to its notch
    plants["never_up"] = {"drift_final_never_up": drift_nu[-1], "drift_final_ratchet": drift_r[-1], "result": "RED" if nu_red else "GREEN"}
    print(f"PLANT never-up: the DRIFT class recovers at window 5; final notch {drift_nu[-1]:.2f} never-up vs {drift_r[-1]:.2f} ratchet -> "
          + ("RED (a class that comes back must be heard again)" if nu_red else "GREEN: FIX THE HARNESS"))
    b0 = out["ratchet"]["DRIFT|band0"]["chatter"]; br = out["ratchet"]["DRIFT|ratchet"]["chatter"]
    b0_red = b0 > br
    plants["band0"] = {"chatter_band0": b0, "chatter_ratchet": br, "result": "RED" if b0_red else "GREEN"}
    print(f"PLANT band-0: chatter {b0:.2f} vs ratchet {br:.2f} -> " + ("RED (no hysteresis chatters)" if b0_red else "GREEN: FIX THE HARNESS"))
    out["plants"].update(plants)
    all_red = all(v["result"] == "RED" for v in out["plants"].values())
    print("\nALL PLANTS RED" if all_red else "\nA PLANT WAS NOT CAUGHT")
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "weeks": a.weeks, "reps": a.reps, **out}, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if all_red else 1


if __name__ == "__main__":
    sys.exit(main())
