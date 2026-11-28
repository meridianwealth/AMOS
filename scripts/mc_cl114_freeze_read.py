"""F201 / CL-114 gate: the freeze board's READERS and I59 P3's zero-tolerance page.

Two legs, both on the shipped functions (never a re-implementation):

  LEG A, planted worlds per seed. A random night of effective outcomes over
  the question bank's components is built, the board written to a temp
  health root with `freeze_board.write_board`, and `freeze_board.freeze_receipt`
  plus `alerts.rules.frozen_loops` read it back. Invariants:
    A1  a world with an effective RED in a scoped loop reads HC.freeze AMBER
        AND pages P1 once per freeze (plant);
    A2  the same world with every RED made AMBER reads GREEN and pages
        nothing (twin, same path);
    A3  a refusal planted with no freeze behind it reads AMBER; the same
        refusal under an ordering freeze does not (plant and twin).

  LEG B, the record replayed. Every night of the live harness ledger is read
  (read-only) and `full_assurance.is_zero_tolerance` applied to its RAW REDs;
  one page per question per episode (a run of consecutive nights). Prints the
  pages per 30 days, before and after the I58 classifier fix (2026-10-06),
  and names each paged night. A materiality bar, stated before the run:
    B1  after the I58 fix, at most 1 page per 7 days on average (Beyer et al.
        2016, B: "I can only react with a sense of urgency a few times a day
        before I become fatigued", taken as an upper bound and cut by an
        order of magnitude for one owner, chosen a priori).

Prints JSON to stdout and writes nothing outside a temp directory.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "A1 plant: an effective RED on a component of a scoped loop; HC.freeze must read AMBER naming "
        "the loop and act, and frozen_loops must page P1 once per freeze.",
        "A3 plant: a refusal recorded with no freeze on the previous board; HC.freeze must read AMBER.",
    ],
    "green": [
        "A2 twin: the SAME world with every RED made AMBER; HC.freeze GREEN, no page.",
        "A3 twin: the same refusal under a previous board whose freeze ordered it; not flagged.",
    ],
    "same_path": (
        "One world per seed through write_board, freeze_receipt and frozen_loops over one temp "
        "health root; plant and twin differ only in the effective word of the planted conditions "
        "or in whether the previous board ordered the refusal."),
    "seeds": {
        "fixed": [114, 20261119],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

LIVE_HEALTH = os.path.join("data", "health")
I58_FIX = "2026-10-06"
B1_MAX_PAGES_PER_WEEK = 1.0


def _world(rng: random.Random):
    from adaptive_apex.health.freeze_board import SCOPE_OF_LOOP, loop_of
    from adaptive_apex.health.question_bank import COMPONENTS
    scoped = [n for n in sorted(COMPONENTS) if loop_of(n) in SCOPE_OF_LOOP]
    other = [n for n in sorted(COMPONENTS) if loop_of(n) not in SCOPE_OF_LOOP]
    eff = {}
    for i in range(rng.randint(5, 30)):
        n = rng.choice(scoped + other)
        eff[f"Q{n}.W{i}"] = {"effective": "AMBER", "raw": "AMBER", "component_no": n,
                            "reason": "world", "escalated": False}
    k = rng.randint(1, 3)
    for j in range(k):
        n = rng.choice(scoped)
        eff[f"Q{n}.PLANT{j}"] = {"effective": "RED", "raw": "RED", "component_no": n,
                                 "reason": "planted", "escalated": False}
    return eff


def leg_a(seed: int, day: str = "2026-11-19") -> dict:
    from adaptive_apex.alerts import rules
    from adaptive_apex.health import freeze_board as fb
    rng = random.Random(seed)
    out = {"seed": seed, "worlds": 0, "A1": True, "A2": True, "A3": True}
    for _ in range(20):
        eff = _world(rng)
        twin = {q: dict(v, effective="AMBER") for q, v in eff.items()}
        with tempfile.TemporaryDirectory() as t:
            h = os.path.join(t, LIVE_HEALTH)
            os.makedirs(h)
            board = fb.build_board(day, eff)
            fb.write_board(board, h)
            r = fb.freeze_receipt(day, eff, h)
            pages, _ = rules.frozen_loops(t, day=day)
            if not (r.outcome == "AMBER" and "FROZEN:" in r.detail
                    and len(pages) == len(board["freezes"]) > 0):
                out["A1"] = False
        with tempfile.TemporaryDirectory() as t:
            h = os.path.join(t, LIVE_HEALTH)
            os.makedirs(h)
            fb.write_board(fb.build_board(day, twin), h)
            r = fb.freeze_receipt(day, twin, h)
            pages, _ = rules.frozen_loops(t, day=day)
            if r.outcome != "GREEN" or pages:
                out["A2"] = False
        prev = (_dt.date.fromisoformat(day) - _dt.timedelta(days=1)).isoformat()
        for ordered in (False, True):
            with tempfile.TemporaryDirectory() as t:
                h = os.path.join(t, LIVE_HEALTH)
                os.makedirs(h)
                fb.write_board(fb.build_board(prev, eff if ordered else twin), h)
                act = fb.build_board(prev, eff)["freezes"][0]
                fb.record_refusal(act["act"], act["loop"], "planted", prev + "T12:00",
                                  health_root=h)
                fb.write_board(fb.build_board(day, twin), h)
                r = fb.freeze_receipt(day, twin, h)
                flagged = "no freeze ordering them" in r.detail
                if flagged == ordered:
                    out["A3"] = False
        out["worlds"] += 1
    return out


def leg_b(root: str) -> dict:
    from adaptive_apex.health.full_assurance import is_zero_tolerance
    path = os.path.join(root, LIVE_HEALTH, "harness_ledger.jsonl")
    nights = set()
    red = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            nights.add(r.get("run_on"))
            if r.get("outcome") == "RED" and is_zero_tolerance(str(r.get("question_id", ""))):
                red.setdefault(r["question_id"], set()).add(r["run_on"])
    days = sorted(d for d in nights if d)
    pages = []
    for q, on in sorted(red.items()):
        for i, d in enumerate(days):
            if d in on and (i == 0 or days[i - 1] not in on):
                pages.append((d, q))
    pages.sort()

    def rate(lo, hi):
        n = [p for p in pages if lo <= p[0] < hi]
        span = max(1, (_dt.date.fromisoformat(hi) - _dt.date.fromisoformat(lo)).days)
        return {"pages": len(n), "days": span, "per_week": round(7 * len(n) / span, 3),
                "named": n}
    after = rate(I58_FIX, (_dt.date.fromisoformat(days[-1]) + _dt.timedelta(days=1)).isoformat())
    return {"nights": len(days), "first": days[0], "last": days[-1],
            "before_i58": rate(days[0], I58_FIX), "after_i58": after,
            "B1": after["per_week"] <= B1_MAX_PAGES_PER_WEEK}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--root", default=REPO)
    a = ap.parse_args()
    seeds = a.seed or R24["seeds"]["fixed"]
    res = {"leg_a": [leg_a(s) for s in seeds], "leg_b": leg_b(a.root)}
    ok = all(x["A1"] and x["A2"] and x["A3"] for x in res["leg_a"]) and res["leg_b"]["B1"]
    res["verdict"] = "PASS" if ok else "FAIL"
    print(json.dumps(res, indent=1, default=list))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
