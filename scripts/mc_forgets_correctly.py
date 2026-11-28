"""Monte Carlo gate for I58 / CL-109 — H32.creation.forgets_correctly counts
only FORGOTTEN re-asks (research/R-I58-forgets-correctly.md).

Generates trial pools with a known truth per registration and runs the REAL
analyzer (`adaptive_apex/health/learning_health.py`
`analyze_creation_learning`) over each, written to a scratch folder, beside
the first form of its key:

  NEW   the same WHOLE question on a LATER day before the ruled floor of new
        bars could exist (the most bars the interval can produce)
  OLD   (family, cell, basis[:200]) repeated anywhere in the window

Registration kinds, shaped on the live pool: FORGOTTEN (the same question a
day or two later on an intraday cell — the true defect), SIBLING (one shape's
effects on the same day), RESPAWN (a new window: the basis differs only past
character 200), PAST_FLOOR (the same question after enough bars), DATED (a
basis carrying its own date), NEW (a distinct question).

**The honest limit:** the kinds are the ones the blind read and the live pool
showed; the live reading (0 of 7,590 flagged, 1,461 unreadable) is the
independent leg.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health.learning_health import analyze_creation_learning  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-confounds: with no siblings, respawns or past-floor re-asks the old key is as precise as the new -> RED (plant seen)",
            "--plant-all-past-floor: when every re-ask is past the floor the new key flags nothing -> RED (plant seen)"],
    "green": ["the unplanted run: precision and recall of forgotten re-asks per key; exit 0"],
    "same_path": "the same generated pools under each key",
    "seeds": {"fixed": [20261006], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_forgets_correctly.json")
SHARES = {"FORGOTTEN": 0.04, "SIBLING": 0.15, "RESPAWN": 0.12, "PAST_FLOOR": 0.06, "DATED": 0.19, "NEW": 0.44}
PAD = "x" * 210            # the respawn marker sits past character 200, as on the live pool


def pool(rng, n, confounds=True, all_past_floor=False):
    rows, truth = [], []
    kinds, w = zip(*SHARES.items())
    for i in range(n):
        k = rng.choices(kinds, w)[0]
        if not confounds and k in ("SIBLING", "RESPAWN", "PAST_FLOOR"):
            k = "NEW"
        if all_past_floor and k == "FORGOTTEN":
            k = "PAST_FLOOR"
        cell = f"I{i} 4h"
        base = {"event": "REGISTERED", "family": "fam", "trial_type": "episode", "instrument_bar_size": cell}
        if k == "FORGOTTEN":                     # 4h: at most 6 new bars a day, under 21
            rows += [dict(base, trial_id=f"T{i}a", basis=f"q{i}", date="2026-10-04"),
                     dict(base, trial_id=f"T{i}b", basis=f"q{i}", date="2026-10-05")]
            truth.append(1)
        elif k == "SIBLING":
            rows += [dict(base, trial_id=f"T{i}{j}", basis=f"q{i}", date="2026-10-05") for j in "abc"]
            truth.append(0)
        elif k == "RESPAWN":
            rows += [dict(base, trial_id=f"T{i}a", basis=f"{PAD} window 1", date="2026-10-04"),
                     dict(base, trial_id=f"T{i}b", basis=f"{PAD} window 2; respawn of T{i}a", date="2026-10-05")]
            truth.append(0)
        elif k == "PAST_FLOOR":                  # 1d, 30 days: past 21
            c = f"I{i} 1d"
            rows += [dict(base, instrument_bar_size=c, trial_id=f"T{i}a", basis=f"q{i}", date="2026-09-05"),
                     dict(base, instrument_bar_size=c, trial_id=f"T{i}b", basis=f"q{i}", date="2026-10-05")]
            truth.append(0)
        elif k == "DATED":
            rows += [dict(base, trial_id=f"T{i}a", basis=f"run 2026-10-04 q{i}", date="2026-10-04"),
                     dict(base, trial_id=f"T{i}b", basis=f"run 2026-10-05 q{i}", date="2026-10-05")]
            truth.append(0)
        else:
            rows.append(dict(base, trial_id=f"T{i}", basis=f"q{i}", date="2026-10-05"))
            truth.append(0)
    return rows, sum(truth)


def old_key(rows):
    days = sorted({r["date"] for r in rows})[-7:]
    from collections import Counter
    c = Counter((r["family"], r["instrument_bar_size"], r["basis"][:200]) for r in rows if r["date"] in days)
    return sum(n - 1 for n in c.values() if n > 1)


def run(seed, worlds, n, **kw):
    rng = random.Random(seed)
    t = {"NEW": [0, 0, 0], "OLD": [0, 0, 0]}          # flagged, true, truth total
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data", "trials")
        os.makedirs(p)
        for _ in range(worlds):
            rows, true_n = pool(rng, n, **kw)
            with open(os.path.join(p, "kc4_pool.jsonl"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(json.dumps(r) for r in rows) + "\n")
            _r, st = analyze_creation_learning("2026-10-06", root=d)
            new = st["redundant_reasks"]
            old = old_key(rows)
            for name, flagged in (("NEW", new), ("OLD", old)):
                t[name][0] += flagged
                t[name][1] += min(flagged, true_n)    # a flag count up to the true count can be true
                t[name][2] += true_n
    return {k: {"precision": round(v[1] / v[0], 3) if v[0] else None,
                "recall": round(v[1] / v[2], 3) if v[2] else None, "flagged": v[0]} for k, v in t.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--plant-no-confounds", action="store_true")
    ap.add_argument("--plant-all-past-floor", action="store_true")
    a = ap.parse_args()
    kw = {"confounds": not a.plant_no_confounds, "all_past_floor": a.plant_all_past_floor}
    res = run(a.seed, a.worlds, 60, **kw)
    print(f"seed {a.seed}; {a.worlds} pools x 60 questions")
    for k, v in res.items():
        print(f"  {k:4} " + "  ".join(f"{x} {y}" for x, y in v.items()))
    red = False
    if a.plant_no_confounds:
        red = (res["OLD"]["precision"] or 0) >= (res["NEW"]["precision"] or 0) - 0.01
        print("PLANT " + ("RED (plant seen): without the confound kinds the old key is as precise" if red else "MISSED"))
    if a.plant_all_past_floor:
        red = res["NEW"]["flagged"] == 0
        print("PLANT " + ("RED (plant seen): nothing below the floor, nothing flagged" if red else "MISSED"))
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": a.seed, "worlds": a.worlds, "plants": kw, "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
