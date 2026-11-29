r"""MC gate for `L03 CR-BOUNDARY-OWNER` (fault rows CL-95, CL-96): is the one
owner a NO-OP against the eighteen sites it replaces, and does its span report
claim a breach only when there is one?

    py -3.14 scripts/mc_boundary_owner.py --all-plants
    py -3.14 scripts/mc_boundary_owner.py --plant-round-index
    py -3.14 scripts/mc_boundary_owner.py --plant-single-reading
    py -3.14 scripts/mc_boundary_owner.py --plant-allow-unsorted
    py -3.14 scripts/mc_boundary_owner.py --plant-resize-thin

THE DEFECT THIS GATE STANDS OVER
=================================
§46.9's boundary is re-derived at **eighteen sites across nine production
files** (`scripts/measure_boundary_sites.py`, measured 2026-10-05), over FIVE
different inputs and TWO spellings of the fraction. The clone is already
inconsistent: `loop_kk_queue.py:317` splits raw bars where every other site
splits label-filtered returns, and the two put the same instrument's boundary
**68 bars apart on every one of five instruments**.

Consolidation is only safe if the owner is EXACTLY the arithmetic it replaces,
at every length — otherwise the fix silently re-judges history. That is I1, and
it is the invariant this gate exists for.

WHAT A WORLD IS
================
A dated sequence: a length drawn from 4 to 12,000, a calendar step pattern
(regular daily, weekday-only, a sparse head with a dense tail, random gaps),
and a start date. Gappy worlds are where the span report earns its keep.

THE SIX INVARIANTS
===================
  I1  **NO-OP.** `boundary_for_dated(rows).index == int(len(rows) * 0.75)` on
      every world, exactly. This is what makes swapping eighteen call sites a
      change that moves no verdict.
  I2  BOTH SIDES. Development and holdout are both non-empty and partition the
      sequence; a length that cannot leave a development span is REFUSED.
  I3  **NO FALSE BREACH.** On a GAPLESS world the span rule reads met at every
      length. The holdout holds `n - i` rows but only `n - 1 - i` intervals, so
      the boundary-row reading alone reads ~0.248 on a regular series — a check
      built on it would file a breach against correct behaviour, which is the
      trap `mc_pit_replay.py`'s I2 fell into one fold earlier.
  I4  A REAL BREACH IS CAUGHT. On worlds whose holdout genuinely holds under a
      quarter of the calendar span on BOTH readings, the rule reads not-met and
      the note says so.
  I5  REFUSALS. An unsorted world and a mixed-key world are refused by name;
      a dateless caller gets an index and makes no span claim.
  I6  THE RECORD. `reserve_dated` writes one row, is idempotent on the same
      boundary and REFUSES a moved one.

PLANTS — EACH MUST GO RED, AND EACH IS A REAL MISTAKE
======================================================
  --plant-round-index     `round(n * 0.75)` instead of `int(...)`. I1 RED on
                          the lengths where they differ — the plausible
                          "tidy-up" that re-judges history.
  --plant-single-reading  the span rule from the boundary-row reading only.
                          I3 RED: a breach filed against a regular series.
  --plant-allow-unsorted  the order refusal dropped. I5 RED — and the harm is
                          real: the reserved window is then not the most
                          recent, which is the one thing §46.9 names.
  --plant-resize-thin     the window widened when the holdout is thin. I1 RED,
                          and it is the overfitting mechanism the split exists
                          to prevent, in the module that forbids it.

Not a health-track gate. R-24 declared below.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.research import holdout as ho                      # noqa: E402
from adaptive_apex.research.holdout import (                          # noqa: E402
    HOLDOUT_FRACTION, HoldoutUndefinable)
from adaptive_apex.research.holdout_reservation import ReservationRefused  # noqa: E402

R24 = {
    "red": [
        "--plant-round-index: round() for int(); I1 RED where they differ - the "
        "tidy-up that re-judges every past verdict.",
        "--plant-single-reading: the span rule on the boundary-row reading alone; "
        "I3 RED, a breach filed against a gapless series.",
        "--plant-allow-unsorted: the date-order refusal dropped; I5 RED.",
        "--plant-resize-thin: the window widened on a thin holdout; I1 RED.",
    ],
    "green": ["the same gate, same worlds, same seed, no flag: I1-I6 OK, exit 0."],
    "same_path": ("`holdout.boundary_for_dated` / `reserve_dated` are the shipped "
                  "functions; a plant wraps one at the module attribute and restores "
                  "it in a finally block; plant and twin see the identical world "
                  "stream from one seed."),
}

SEED = 20261005
PATTERNS = ("daily", "weekday", "sparse_head", "random_gaps")


def make_world(rng: random.Random):
    n = rng.choice([4, 7, 25, 100, 251, 400, 401, 403, 1000, 3435, 5624, 8962, 12000])
    pattern = rng.choice(PATTERNS)
    d = dt.date(2000, 1, 1) + dt.timedelta(days=rng.randrange(0, 4000))
    out = []
    for i in range(n):
        out.append((d.isoformat(), rng.gauss(0, 0.01)))
        if pattern == "daily":
            d += dt.timedelta(days=1)
        elif pattern == "weekday":
            d += dt.timedelta(days=3 if d.weekday() == 4 else 1)
        elif pattern == "sparse_head":
            d += dt.timedelta(days=10 if i < n * 0.75 else 1)
        else:
            d += dt.timedelta(days=rng.choice([1, 1, 1, 2, 5, 20]))
    return {"rows": out, "pattern": pattern, "n": n}


def _span_pair(rows, index):
    d0 = dt.date.fromisoformat(rows[0][0])
    db = dt.date.fromisoformat(rows[index][0])
    dp = dt.date.fromisoformat(rows[index - 1][0])
    dz = dt.date.fromisoformat(rows[-1][0])
    span = (dz - d0).days
    if span <= 0:
        return None, None
    return (dz - db).days / span, (dz - dp).days / span


def run(args) -> dict:
    rng = random.Random(args.seed)
    worlds = [make_world(rng) for _ in range(args.worlds)]
    res = {f"I{i}": True for i in range(1, 7)}
    notes = {}

    i1_bad, i2_bad, served = [], [], 0
    gapless_breach, gapless_n = [], 0
    real_breach_caught, real_breach_n = 0, 0
    for w in worlds:
        rows, n = w["rows"], w["n"]
        try:
            b = ho.boundary_for_dated(rows)
        except HoldoutUndefinable:
            if int(n * 0.75) not in (0,) and 0 < int(n * 0.75) < n:
                i2_bad.append((n, "refused a splittable length"))
            continue
        served += 1
        if b.index != int(len(rows) * 0.75):
            i1_bad.append((n, b.index, int(len(rows) * 0.75)))
        if not (0 < b.index < len(rows)) or b.development + b.holdout != len(rows):
            i2_bad.append((n, "sides do not partition"))
        a, c = _span_pair(rows, b.index)
        if w["pattern"] == "daily" and a is not None:
            gapless_n += 1
            if b.meets_span_rule is False:
                gapless_breach.append((n, round(a, 4), round(c, 4)))
        if a is not None and a < HOLDOUT_FRACTION and c < HOLDOUT_FRACTION:
            real_breach_n += 1
            if b.meets_span_rule is False and "BOTH READINGS" in b.span_note:
                real_breach_caught += 1

    res["I1"] = not i1_bad
    notes["I1"] = (f"{served} worlds served; {len(i1_bad)} where the index differs from "
                   f"int(len*0.75){'' if not i1_bad else ' e.g. ' + str(i1_bad[:3])}")
    res["I2"] = not i2_bad
    notes["I2"] = f"{len(i2_bad)} worlds where the sides do not partition or a splittable length was refused"
    res["I3"] = not gapless_breach
    notes["I3"] = (f"{gapless_n} gapless worlds; {len(gapless_breach)} falsely reported as a "
                   f"breach{'' if not gapless_breach else ' e.g. ' + str(gapless_breach[:3])}")
    res["I4"] = real_breach_n > 0 and real_breach_caught == real_breach_n
    notes["I4"] = (f"{real_breach_n} worlds short on BOTH readings; {real_breach_caught} "
                   f"reported with the note")

    # I5 — the refusals
    rows = [((dt.date(2020, 1, 1) + dt.timedelta(days=i)).isoformat(), 0.0) for i in range(400)]
    unsorted_ref = mixed_ref = False
    try:
        ho.boundary_for_dated(rows[::-1])
    except HoldoutUndefinable:
        unsorted_ref = True
    try:
        ho.boundary_for_dated([("2020-01-01", 1.0)] * 50 + [("zzz", 1.0)] * 50)
    except HoldoutUndefinable:
        mixed_ref = True
    bare = ho.boundary_for_dated([0.01] * 400)
    res["I5"] = unsorted_ref and mixed_ref and bare.meets_span_rule is None
    notes["I5"] = (f"unsorted refused: {unsorted_ref}; mixed keys refused: {mixed_ref}; "
                   f"a dateless caller makes no span claim: {bare.meets_span_rule is None}")

    # I6 — the record
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "res.jsonl"
        b, r = ho.reserve_dated(path, rows, instrument="X", bar_size="1d",
                                reserved_on="2026-10-05")
        once = len([l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()])
        _b2, r2 = ho.reserve_dated(path, rows, instrument="X", bar_size="1d",
                                   reserved_on="2026-10-06")
        idem = (r2.reserved_on == r.reserved_on and once == 1)
        moved = False
        try:
            ho.reserve_dated(path, rows[:-40] + [rows[-1]], instrument="X",
                             bar_size="1d", reserved_on="2026-10-07")
        except ReservationRefused:
            moved = True
        res["I6"] = (r.boundary_index == b.index) and idem and moved
        notes["I6"] = f"one row written: {once == 1}; idempotent: {idem}; moved boundary refused: {moved}"

    return {"ok": all(res.values()), "invariants": res, "notes": notes,
            "worlds": len(worlds), "seed": args.seed}


def _with_plants(args):
    saved = {}
    if args.plant_round_index:
        orig = ho.boundary_for_dated

        def rounded(rows, *, fraction=HOLDOUT_FRACTION):
            b = orig(rows, fraction=fraction)
            import dataclasses
            i = round(len(rows) * (1.0 - fraction))
            return dataclasses.replace(b, index=i, development=i, holdout=len(rows) - i)
        saved["boundary_for_dated"] = orig
        ho.boundary_for_dated = rounded
    if args.plant_single_reading:
        orig = ho.boundary_for_dated

        def one_reading(rows, *, fraction=HOLDOUT_FRACTION):
            b = orig(rows, fraction=fraction)
            import dataclasses
            if b.span_fraction is None:
                return b
            return dataclasses.replace(b, meets_span_rule=b.span_fraction >= fraction)
        saved["boundary_for_dated"] = orig
        ho.boundary_for_dated = one_reading
    if args.plant_allow_unsorted:
        orig = ho.boundary_for_dated

        def allow(rows, *, fraction=HOLDOUT_FRACTION):
            try:
                return orig(rows, fraction=fraction)
            except HoldoutUndefinable as exc:
                if "not in date order" not in str(exc):
                    raise
                return orig(sorted(rows, key=lambda r: r[0]), fraction=fraction)
        saved["boundary_for_dated"] = orig
        ho.boundary_for_dated = allow
    if args.plant_resize_thin:
        orig = ho.boundary_for_dated

        def resize(rows, *, fraction=HOLDOUT_FRACTION):
            b = orig(rows, fraction=fraction)
            if b.holdout >= ho.THIN_HOLDOUT_ROWS or len(rows) <= ho.THIN_HOLDOUT_ROWS + 1:
                return b
            import dataclasses
            i = len(rows) - ho.THIN_HOLDOUT_ROWS
            return dataclasses.replace(b, index=i, development=i,
                                       holdout=ho.THIN_HOLDOUT_ROWS, thin_note="")
        saved["boundary_for_dated"] = orig
        ho.boundary_for_dated = resize

    def restore():
        for k, v in saved.items():
            setattr(ho, k, v)
    return restore


FLAGS = ("plant_round_index", "plant_single_reading", "plant_allow_unsorted",
         "plant_resize_thin")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=600)
    ap.add_argument("--seed", type=int, default=SEED)
    for f in FLAGS:
        ap.add_argument(f"--{f.replace('_', '-')}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--artifact", default=os.path.join(_ROOT, "artifacts", "mc_boundary_owner.json"))
    args = ap.parse_args(argv)

    def one(ns):
        restore = _with_plants(ns)
        try:
            return run(ns)
        finally:
            restore()

    if args.all_plants:
        runs = {}
        for flag in (None, *FLAGS):
            ns = argparse.Namespace(**vars(args))
            for f in FLAGS:
                setattr(ns, f, f == flag)
            r = one(ns)
            runs[flag or "clean"] = r
            print(f"{(flag or 'clean'):22} {'GREEN' if r['ok'] else 'RED  '} "
                  f"{ {k: ('OK' if v else 'RED') for k, v in r['invariants'].items()} }")
            for k, ok in r["invariants"].items():
                if not ok:
                    print(f"      {k} RED: {r['notes'][k]}")
        verdict = runs["clean"]["ok"] and all(not r["ok"] for k, r in runs.items() if k != "clean")
        out = {"R24": R24, "runs": runs,
               "verdict": "GREEN with every plant RED" if verdict else "FAILED",
               "seed": args.seed, "worlds": args.worlds}
        Path(args.artifact).write_text(json.dumps(out, indent=1), encoding="utf-8")
        for k, v in runs["clean"]["notes"].items():
            print(f"  {k}: {v}")
        print(f"\n{out['verdict']} -> {args.artifact}")
        return 0 if verdict else 1

    r = one(args)
    for k, ok in r["invariants"].items():
        print(f"{k}  {'OK ' if ok else 'RED'}  {r['notes'][k]}")
    print("GREEN" if r["ok"] else "RED")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
