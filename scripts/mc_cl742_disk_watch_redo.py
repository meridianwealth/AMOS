"""MC gate for CL-742 (F182 LIVE-DISK-UNWATCHED, 2026-11-17): the live-disk watch through the
four steps, as PRE-REGISTERED in research/R-CL742-disk-watch-four-step.md section 6 (committed
4d549c4c before any of the refined code existed).

    py -3.14 scripts/mc_cl742_disk_watch_redo.py                  # all options, fixed seeds
    py -3.14 scripts/mc_cl742_disk_watch_redo.py --seed 20261117  # plus the fresh seed
    py -3.14 scripts/mc_cl742_disk_watch_redo.py --plants         # the six plants against O4
    py -3.14 scripts/mc_cl742_disk_watch_redo.py --record         # the dated record

THE GAP (R3). CL-717's watch was adopted after its own pre-registered I3 and I4 were amended
following RED runs, and two plants were retired for not firing. Re-run unchanged, the original
pre-registration is RED (the note's section 2). The four steps found three breaks in the build
(B1 the 40 % gate costs lead on a fast leak, B2 a one-day churn reserve forgets, B3 a step that
stopped reads as a fall); O4 is the refinement, O2 the build as it stood.

OPTIONS. O1 the node_exporter mixin as published; O2 CL-717 as built (the shipped module at its
defaults, which reproduce 624b1aa2); O3 floors only; O4 the shipped module with `DW.REFINED`.
KINDS (10 per seed each): FILL, STEADY, CLEANUP (CL-717's generator verbatim), FAST, STEPWRITE,
LONGBURST, NEARFLOOR, CLEANUP-T. INVARIANTS I1, I2, I3o, I4o, I1F, I5, I7, I8 gate; I3r, I4r,
LONGBURST and leads are reported. DECISION RULE: section 6 of the note, (a) to (d).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import disk_watch as DW  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl742_disk_watch_redo"
FIXED_SEEDS = (20261113, 717, 182)
N_PER_KIND = 10                  # pre-registered, per kind per seed
GB = 1e9
TOTAL = 4000 * GB
DAY = 86400.0
STEP = 900.0
DAYS = 30
KINDS = ("FILL", "STEADY", "CLEANUP", "FAST", "STEPWRITE", "LONGBURST", "NEARFLOOR", "CLEANUP-T")
GATING = ("I1", "I2", "I3o", "I4o", "I1F", "I5", "I7", "I8")
REPORTED = ("I3r", "I4r", "LB")

AS_BUILT = {"PERSIST_PARTS": 1, "MIN_FALL_PER_DAY": 0, "RESERVE_S": 0, "RESERVE_FLOOR": False,
            "P1_GATE_PCT": 40.0}
PLANTS = {"gate40": ({"P1_GATE_PCT": 40.0}, ("I1F",)),
          "reserve24h": ({"RESERVE_S": 0}, ("I2",)),
          "no-persist": ({"PERSIST_PARTS": 1}, ("I5",)),
          "mixin-horizon": ({"P1_HORIZON_S": 24 * 3600, "P0_HORIZON_S": 4 * 3600}, ("I1",)),
          "no-envelope": ({"ENVELOPE_S": 0, "MIN_SPAN_S": 3 * 3600}, ("I5", "I2")),
          "window-6h-span": ({"WINDOW_S": 6 * 3600, "MIN_SPAN_S": 3 * 3600}, ("I5",))}

R24 = {
    "red": [f"--plants {p}: {c} must turn {'/'.join(t)} RED" for p, (c, t) in PLANTS.items()],
    "green": ["O4 holds I1 I2 I1F I5 I7 I8 on every world of the fixed and fresh seeds, and fails "
              "no world on I3o or I4o that O2 passes"],
    "same_path": "the shipped health/disk_watch.assess on rows shaped as observe writes them; O2 and "
                 "each plant change module constants only",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed, the run day"},
    "retired": {"window-6h": "malformed: WINDOW_S 6 h under MIN_SPAN_S 12 h never predicts (note 2.2); "
                             "re-planted as window-6h-span",
                "no-gate": "O4 has no P1 gate; S2's lingering page is scored by I8 and I4r"},
}


# ---- the options -------------------------------------------------------------------------

def _mixin(rows, now):
    pts = [(r["at"], r["free"]) for r in rows if now - r["at"] <= 6 * 3600]
    pct = 100.0 * rows[-1]["free"] / TOTAL
    tier = None
    if len(pts) >= 2:
        a, b = DW._fit(pts)
        if pct < 20 and a + b * (now + 4 * 3600) < 0:
            tier = "P0"
        elif pct < 40 and a + b * (now + 24 * 3600) < 0:
            tier = "P1"
    if pct < 3:
        tier = "P0"
    elif pct < 5 and tier is None:
        tier = "P1"
    return tier


def _shipped(rows, now):
    return DW.assess(rows, now=now)["C:"]["tier"]


def _floors(rows, now):
    p = 100.0 * rows[-1]["free"] / TOTAL
    return "P0" if p < 3 else "P1" if p < 5 else None


# name -> (assess, constants, consecutive 15-min evaluations required, rows kept)
OPTIONS = {"O1": (_mixin, {}, 4, 30), "O2": (_shipped, AS_BUILT, 1, 200),
           "O3": (_floors, {}, 1, 2), "O4": (_shipped, DW.REFINED, 1, 740)}


# ---- the worlds --------------------------------------------------------------------------

def bursts(rng, dur):
    out = []
    for d in range(DAYS):
        if rng.random() < 0.7:
            k = rng.randint(26, 105)
            size = sum(rng.uniform(2.1, 2.5) for _ in range(k)) * GB
            s = d * DAY + rng.uniform(0, 14) * 3600
            out.append((s, s + rng.uniform(*dur) * 3600, size))
    return out


def churn(bs, t):
    return sum(sz * (t - s) / (e - s) for s, e, sz in bs if s <= t < e)


def world(rng, kind, fn, need, keep):
    bs = bursts(rng, (8, 20) if kind == "LONGBURST" else (2, 8))
    step = None
    leak, lf = 0.0, 0.0
    if kind in ("STEADY", "LONGBURST"):
        level = rng.uniform(0.08, 0.60) * TOTAL
    elif kind == "NEARFLOOR":
        level = rng.uniform(0.06, 0.12) * TOTAL
    elif kind == "STEPWRITE":
        level = rng.uniform(0.30, 0.70) * TOTAL
        step = (rng.uniform(2, 20) * DAY, rng.uniform(200, 800) * GB, rng.uniform(0.5, 4) * 3600)
    elif kind == "FAST":
        level, leak, lf = rng.uniform(0.55, 0.80) * TOTAL, rng.uniform(300, 600) * GB, rng.uniform(2, 6) * DAY
    else:                                               # FILL, CLEANUP, CLEANUP-T
        level, leak, lf = rng.uniform(0.55, 0.80) * TOTAL, rng.uniform(60, 300) * GB, rng.uniform(2, 6) * DAY
    rows, first, streak = [], {"onset": lf}, defaultdict(int)
    freed, fl, tier, t = None, 0.0, None, 0.0
    while t <= DAYS * DAY:
        lk = 0.0 if t < lf else leak * (t - lf) / DAY
        if freed is not None:
            lk = fl
        sw = 0.0
        if step:
            s0, sz, du = step
            sw = 0.0 if t < s0 else sz * min(1.0, (t - s0) / du)
        free = max(0.0, min(TOTAL, level - lk - churn(bs, t) - sw + rng.uniform(-5, 5) * GB))
        rows.append({"at": t, "volume": "C:", "roles": ["live", "temp"], "total": int(TOTAL), "free": int(free)})
        if kind == "CLEANUP-T" and freed is None and free < 0.25 * TOTAL:
            freed, fl = t, level - 0.70 * TOTAL
            first["freed"] = t
            first["open_at_free"] = tier is not None
        if len(rows) > 1 and (need > 1 or t % 3600 == 0):
            tier = fn(rows[-keep:], t)
            for tr in ("P1", "P0"):
                hit = tier in (("P1", "P0") if tr == "P1" else ("P0",))
                streak[tr] = streak[tr] + 1 if hit else 0
                if streak[tr] >= need and tr not in first:
                    first[tr] = t
            if kind == "CLEANUP-T" and "freed" in first and t > first["freed"] and streak["P1"] >= need:
                first.setdefault("paged_after_free", []).append(t)
            if kind == "CLEANUP" and freed is None and "P1" in first:
                freed, fl = t, level - 0.70 * TOTAL
                first["freed"] = t
            if kind in ("CLEANUP", "CLEANUP-T") and freed is not None and tier is None and "resolved" not in first:
                first["resolved"] = t
        for key, thr in (("under5", 0.05), ("under3", 0.03)):
            if free < thr * TOTAL and key not in first:
                first[key] = t
        if free <= 0 and "full" not in first:
            first["full"] = t
        t += STEP
    return first, level / TOTAL


def score(kind, f, level):
    o = {}
    if kind == "FILL":
        if "under3" in f:
            o["I1"] = "P1" in f and f["under3"] - f["P1"] >= 72 * 3600
    if kind in ("FILL", "FAST") and "full" in f:
        o["I2"] = "P0" in f and f["full"] - f["P0"] >= 12 * 3600
    if kind == "FAST" and "under3" in f:
        need = min(72 * 3600, (f["under3"] - f["onset"]) / 2)
        o["I1F"] = "P1" in f and f["under3"] - f["P1"] >= need
    if kind == "STEADY":
        if level > 0.05:
            o["I3o"] = "P1" not in f and "P0" not in f
        if "under5" not in f:
            o["I3r"] = "P1" not in f and "P0" not in f
    if kind == "CLEANUP":
        o["I4o"] = "resolved" in f and f["resolved"] - f["freed"] <= 2 * 3600 if "freed" in f else False
        if "P1" in f:
            o["I4r"] = "resolved" in f and f["resolved"] - f["P1"] <= 2 * 3600
    if kind == "STEPWRITE" and "under5" not in f:
        o["I5"] = "P1" not in f and "P0" not in f
    if kind == "LONGBURST" and "under5" not in f:
        o["LB"] = "P1" not in f and "P0" not in f
    if kind == "NEARFLOOR" and "under3" in f:
        o["I7"] = "P1" in f and f["P1"] < f["under3"]
    if kind == "CLEANUP-T" and "freed" in f:
        # a page open at the freeing may run 2 h; any paged evaluation after that, up to 48 h, fails
        grace = 2 * 3600 if f["open_at_free"] else 0
        late = [t for t in f.get("paged_after_free", []) if f["freed"] + grace < t <= f["freed"] + 48 * 3600]
        o["I8"] = not late
    return o


# ---- running -----------------------------------------------------------------------------

def _task(args):
    option, consts, seed = args
    fn, base, need, keep = OPTIONS[option]
    saved = {k: getattr(DW, k) for k in {**base, **consts}}
    for k, v in {**base, **consts}.items():
        setattr(DW, k, v)
    try:
        rng = random.Random(seed)
        rows = []
        for kind in KINDS:
            for w in range(N_PER_KIND):
                f, lvl = world(rng, kind, fn, need, keep)
                rows.append({"seed": seed, "kind": kind, "world": w, "level_pct": round(100 * lvl, 1),
                             "score": score(kind, f, lvl),
                             "lead_h": round((f["under3"] - f["P1"]) / 3600, 1)
                             if kind in ("FILL", "FAST") and "P1" in f and "under3" in f else None})
        return rows
    finally:
        for k, v in saved.items():
            setattr(DW, k, v)


def summarise(rows):
    out = {}
    for c in GATING + REPORTED:
        cell = [r for r in rows if c in r["score"]]
        out[c] = {"n": len(cell), "fail": sum(1 for r in cell if not r["score"][c]),
                  "failing": [(r["seed"], r["kind"], r["world"]) for r in cell if not r["score"][c]][:12]}
    leads = sorted(r["lead_h"] for r in rows if r["lead_h"] is not None)
    out["lead_h"] = {"min": leads[0] if leads else None, "median": leads[len(leads) // 2] if leads else None}
    return out


def run(jobs):
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(_task, [(o, c, s) for _, o, c, s in jobs]))
    by = defaultdict(list)
    for (name, _, _, _), rows in zip(jobs, res):
        by[name].extend(rows)
    return {name: summarise(rows) for name, rows in by.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--plants", action="store_true")
    ap.add_argument("--record", action="store_true")
    args = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    t0 = time.monotonic()
    if args.plants:
        jobs = [(p, "O4", c, s) for p, (c, _) in PLANTS.items() for s in FIXED_SEEDS]
    else:
        jobs = [(o, o, {}, s) for o in OPTIONS for s in seeds]
    res = run(jobs)
    out = {"seeds": seeds if not args.plants else list(FIXED_SEEDS), "plants": args.plants,
           "results": res, "seconds": round(time.monotonic() - t0, 1), "R24": R24}
    for name, s in res.items():
        print(name, " ".join(f"{c}={s[c]['fail']}/{s[c]['n']}" for c in GATING + REPORTED), "lead", s["lead_h"])
    if args.plants:
        fired = {p: any(res[p][t]["fail"] for t in PLANTS[p][1]) for p in PLANTS}
        for p, ok in fired.items():
            print(f"PLANT {p}: {'RED' if ok else 'NOT FIRED'} on {'/'.join(PLANTS[p][1])}")
        verdict = all(fired.values())
        out["fired"] = fired
    else:
        o2, o4 = res["O2"], res["O4"]
        holds = all(o4[c]["fail"] == 0 for c in ("I1", "I2", "I1F", "I5", "I7", "I8"))
        o2_fail = {c: set(map(tuple, o2[c]["failing"])) for c in ("I3o", "I4o")}
        worse = any(set(map(tuple, o4[c]["failing"])) - o2_fail[c] for c in ("I3o", "I4o"))
        clean = [n for n, s in res.items() if s["I3o"]["fail"] == 0 and s["I4o"]["fail"] == 0]
        verdict = holds and not worse
        out.update(holds=holds, worse_on_original=worse, passes_original=clean)
        print(f"VERDICT (a) {'GREEN' if verdict else 'RED'}: O4 holds the break invariants {holds}; "
              f"worse than O2 on I3o/I4o {worse}; options passing I3o and I4o: {clean or 'none'}")
    if args.record:
        from adaptive_apex.governance.gate_report import write_record
        tag = ("plants_" if args.plants else "options_") + "_".join(str(s) for s in out["seeds"])
        print("record:", write_record(json.dumps(out, indent=1, default=str, sort_keys=True) + "\n",
                                      OUT / f"gate_{tag}.json"))
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
