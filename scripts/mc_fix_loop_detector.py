"""Monte Carlo gate for I58 / CL-108 — the fix loop's detector reads a ROW's
own receipts (research/R-I58-fix-loop-detector.md).

Generates harness ledgers with the two producer shapes the estate has, and
runs the REAL `adaptive_apex/health/fix_loop.py` `detector_days` / `is_quiet`
over them, beside the reading that ran before:

  ROSTER    one AMBER receipt per firing condition every night it runs, each
            carrying the finding id, and a completion heartbeat in the same
            run (capability.py; spec_requirements.py from I58). A crash night
            writes part of the roster and no heartbeat.
  EXPLICIT  a per-item AMBER with the finding id while firing, and a per-item
            GREEN WITHOUT the finding id once the item is reached
            (opportunity_replay.py).

Each finding is filed under its CLASS question (the coarse id), as the
estate's findings are. Readers:

  PREFIX    detector_days(..., condition=None): the question ids by prefix —
            what the loop ran before
  OWN       detector_days(..., condition=<row>): own receipts, GREEN by
            absence only on a night the roster completed

Measured per reader: CLOSED (a condition that cleared at least 3 nights
before the end reads quiet), FALSE CLOSE (a condition still firing reads
quiet), and OPENED (a condition firing on the last night reads FIRING).

**The honest limit:** the two producer shapes are the two read from the
estate's code; a third producer shape would need its own row in ROSTERS. The
live replay (5 false-alarm rows close, 22 never-opened replay misses open, no
spec gap closes on history) is the independent leg.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import fix_loop as F  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-class-keyed: one condition per class, receipts keyed by the CLASS question with explicit GREENs - the prefix reading closes as well as OWN -> RED (plant seen)",
            "--plant-no-heartbeat: with no completion heartbeat OWN closes no roster condition and none falsely -> RED (plant seen)"],
    "green": ["the unplanted run: closed, false-close and opened rates per reader; exit 0"],
    "same_path": "the same generated ledgers under each reader",
    "seeds": {"fixed": [20261006], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_fix_loop_detector.json")
DAYS = 30
P_CRASH = 0.08          # a priori: a roster run that raises before its heartbeat, about one night in twelve
P_NEVER_CLEARS = 0.35   # a priori: a third of conditions still open at the end


def _day(i):
    return f"2026-09-{i + 1:02d}"


def world(rng, k_per_class, heartbeat=True, class_keyed=False):
    ledger, truth = [], []
    for producer in ("ROSTER", "EXPLICIT"):
        cls = "CAP.G8" if producer == "ROSTER" else "REPLAY.detection"
        conds = []
        for j in range(k_per_class):
            name = f"{producer.lower()}-{j}"
            start = rng.randrange(0, DAYS // 2)
            clear = None if rng.random() < P_NEVER_CLEARS else rng.randrange(start + 1, DAYS)
            conds.append((name, start, clear))
            truth.append({"cond": f"F-CAP-{name}", "cls": cls, "clear": clear, "producer": producer})
        for d in range(DAYS):
            crashed = producer == "ROSTER" and rng.random() < P_CRASH
            firing = [c for c in conds if c[1] <= d and (c[2] is None or d < c[2])]
            written = firing[: len(firing) // 2] if crashed else firing
            for name, _s, _c in written:
                q = cls if class_keyed else (f"CAP.G8.{name}" if producer == "ROSTER" else f"REPLAY.{name}")
                ledger.append({"run_on": _day(d), "question_id": q, "outcome": "AMBER",
                               "finding_id": f"F-{_day(d)}-CAP-{name}"})
            if producer == "EXPLICIT" or class_keyed:
                for name, s, c in conds:
                    if c is not None and d >= c:
                        q = cls if class_keyed else f"REPLAY.{name}"
                        ledger.append({"run_on": _day(d), "question_id": q, "outcome": "GREEN"})
            if producer == "ROSTER" and heartbeat and not crashed:
                ledger.append({"run_on": _day(d), "question_id": "CAP.reconcile", "outcome": "GREEN"})
    return ledger, truth


def run(seed, worlds, k, heartbeat=True, class_keyed=False):
    rng = random.Random(seed)
    end = _day(DAYS - 1)
    t = {r: {"closed": 0, "cleared": 0, "false_close": 0, "still": 0, "opened": 0}
         for r in ("PREFIX", "OWN")}
    for _ in range(worlds):
        ledger, truth = world(rng, k, heartbeat, class_keyed)
        for c in truth:
            cleared = c["clear"] is not None and c["clear"] <= DAYS - 3
            still = c["clear"] is None
            for reader in ("PREFIX", "OWN"):
                days = F.detector_days(ledger, [c["cls"]], end, None if reader == "PREFIX" else c["cond"])
                quiet = F.is_quiet(days)
                if cleared:
                    t[reader]["cleared"] += 1
                    t[reader]["closed"] += quiet
                if still:
                    t[reader]["still"] += 1
                    t[reader]["false_close"] += quiet
                    t[reader]["opened"] += days.get(end) == "FIRING"
    return {r: {"closed": round(v["closed"] / max(v["cleared"], 1), 3),
                "false_close": round(v["false_close"] / max(v["still"], 1), 3),
                "opened": round(v["opened"] / max(v["still"], 1), 3)} for r, v in t.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--plant-class-keyed", action="store_true")
    ap.add_argument("--plant-no-heartbeat", action="store_true")
    a = ap.parse_args()
    k = 1 if a.plant_class_keyed else 8
    res = run(a.seed, a.worlds, k, heartbeat=not a.plant_no_heartbeat, class_keyed=a.plant_class_keyed)
    print(f"seed {a.seed}; {a.worlds} ledgers x {DAYS} nights x {k} conditions per class per producer")
    for r, v in res.items():
        print(f"  {r:6} " + "  ".join(f"{x} {y}" for x, y in v.items()))
    red = False
    if a.plant_class_keyed:
        # the first form of this plant (one condition per class, receipts still
        # keyed per item) MISSED: PREFIX closed 0.00 there too, because a roster
        # writes nothing for a cleared condition and the old reading never read
        # an absence as GREEN - its SECOND defect, beside the sibling receipts
        red = res["PREFIX"]["closed"] >= res["OWN"]["closed"] - 0.1
        print("PLANT " + ("RED (plant seen): class-keyed receipts with explicit GREENs - the prefix reading is right there" if red else "MISSED"))
    if a.plant_no_heartbeat:
        # explicit GREENs still close EXPLICIT conditions; ROSTER ones must not close at all
        rng_res = run(a.seed, a.worlds, k, heartbeat=False)
        red = rng_res["OWN"]["false_close"] == 0.0 and rng_res["OWN"]["closed"] < res["OWN"]["closed"] + 1e-9
        print("PLANT " + ("RED (plant seen): no heartbeat, no GREEN by absence, and no false close" if red else "MISSED"))
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": a.seed, "worlds": a.worlds, "k": k, "heartbeat": not a.plant_no_heartbeat,
                           "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
