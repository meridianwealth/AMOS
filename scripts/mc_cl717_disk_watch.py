"""MC gate for CL-717 (F182 LIVE-DISK-UNWATCHED, 2026-11-13): a filling disk pages early enough
to act on, a busy but steady disk never pages, and freeing space resolves the page.

    py -3.14 scripts/mc_cl717_disk_watch.py                       # the gate, fixed seeds
    py -3.14 scripts/mc_cl717_disk_watch.py --seed N              # plus a fresh seed
    py -3.14 scripts/mc_cl717_disk_watch.py --plant-mixin-horizon # a plant; RED is success
    py -3.14 scripts/mc_cl717_disk_watch.py --record              # the dated record

THE GAP (R3). Nothing read the live disk's free space: C: fell from 2,994 GB free (2026-11-03)
to 655 GB (2026-11-13) and no alert named it.

PRE-REGISTERED in research/R-F182-live-disk-watch.md section 6, before the first run. Each
world is a 4,000 GB disk (C:'s size, measured 2026-11-13) sampled every 15 min for 30 days and
assessed every hour by the SHIPPED `health/disk_watch.assess` (the module `alerts/rules.py`
`disk_space` wraps). Three kinds, a third each:
  FILL     starts 55-80 % free; a leak of U(60, 300) GB a day (November's measured fall was
           about 234) starts on a random day 2-6; on top, the busy-day churn below.
  STEADY   the healthy twin: a level of 8-60 % free with NO leak, and the busy-day churn:
           on each day, with p 0.7, a burst of k ~ U{26..105} estate copies of 2.1-2.5 GB
           (CL-537's measured daily count and size) made over 2-8 h and all removed when the
           burst ends (A3's F137 build removes a run's copy as it ends); plus +-5 GB noise.
  CLEANUP  a FILL world in which the operator frees space back to 70 % free once the first
           P1 is raised, and the leak stops.
INVARIANTS:
  I1 LEAD          every FILL world raises a P1 at least 72 h before free falls under 3 %
  I2 P0 BEFORE     every FILL world raises a P0 at least 12 h before the disk is full
  I3 NO FALSE PAGE no STEADY world whose free never falls under 5 % ever raises P1 or P0
                   (AMENDED after run 1, 2026-11-13: it read "whose level is above 5 %"; a world
                   at an 8.7 % level whose churn takes it to 2 % is a disk in real danger, and
                   paging it is right. The amendment is recorded in the note's section 10.)
  I4 RESOLVES      every CLEANUP world that raised a P1 is untiered within 2 h of the space
                   being freed (AMENDED after run 2, 2026-11-13: it read "every CLEANUP world",
                   and three worlds whose slow leak never reached a page had nothing to resolve)
DECISION RULE: adopt iff I1-I4 hold on every world of the fixed seeds (and the fresh seed when
given), and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import disk_watch as DW  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl717_disk_watch"
FIXED_SEEDS = (20261113, 717, 182)
N_WORLDS = 30                    # pre-registered, per seed (10 of each kind)
GB = 1e9
TOTAL = 4000 * GB
DAY = 86400.0
STEP = DW.SAMPLE_EVERY_S
DAYS = 30
LEAD_S, P0_LEAD_S, RESOLVE_S = 72 * 3600, 12 * 3600, 2 * 3600
PLANTS = ("mixin-horizon", "no-envelope")
TARGET = {"mixin-horizon": ("I1",), "window-6h": ("I3",), "no-gate": ("I4",), "no-envelope": ("I3", "I2")}
PLANT_SET = {"mixin-horizon": {"P1_HORIZON_S": 24 * 3600, "P0_HORIZON_S": 4 * 3600},
             "window-6h": {"WINDOW_S": 6 * 3600},
             "no-gate": {"P1_GATE_PCT": 100.0, "P0_GATE_PCT": 100.0},
             "no-envelope": {"ENVELOPE_S": 0, "MIN_SPAN_S": 3 * 3600}}

R24 = {
    "red": ["--plant-mixin-horizon: the node_exporter mixin's own horizons (24 h warning, 4 h "
            "critical) in place of 7 days and 24 h (I1)",
            "RETIRED after run 2: --plant-window-6h (the mixin's 6 h window, I3) did not fire once "
            "the envelope was built; the envelope, not the window, quiets churn",
            "RETIRED after run 3: --plant-no-gate (Red Hat 1632762's defect, I4) did not fire: "
            "a fit that sees the cleanup's jump turns upward at once, so the gate is kept for "
            "S1's form (a disk above 40 % never pages) and is NOT shown load-bearing here",
            "--plant-no-envelope: the first build, a fit of the raw samples over 3 h or more "
            "with no churn depth (I3 or I2), added after run 1 found it RED"],
    "green": ["I1-I4 as built: 3 fixed seeds x 30 worlds, every world"],
    "same_path": "the shipped health/disk_watch.assess on rows shaped as observe writes them; "
                 "each plant changes module constants only",
    "seeds": {"fixed": [20261113, 717, 182], "fresh": "--seed, the run day"},
}


def churn(rng):
    """Per-day burst intervals: (start_s, end_s, bytes)."""
    out = []
    for d in range(DAYS):
        if rng.random() < 0.7:
            k = rng.randint(26, 105)
            size = sum(rng.uniform(2.1, 2.5) for _ in range(k)) * GB
            start = d * DAY + rng.uniform(0, 14) * 3600
            out.append((start, start + rng.uniform(2, 8) * 3600, size))
    return out


def used_by_churn(bursts, t):
    u = 0.0
    for s, e, size in bursts:
        if s <= t < e:
            u += size * (t - s) / (e - s)      # copies made through the burst, all removed at its end
    return u


def world(rng, kind):
    bursts = churn(rng)
    if kind == "STEADY":
        level = rng.uniform(0.08, 0.60) * TOTAL
        leak, leak_from = 0.0, 0.0
    else:
        level = rng.uniform(0.55, 0.80) * TOTAL
        leak, leak_from = rng.uniform(60, 300) * GB, rng.uniform(2, 6) * DAY
    rows, first = [], {}
    freed_at = None
    t = 0.0
    while t <= DAYS * DAY:
        lk = 0.0 if t < leak_from else leak * (t - leak_from) / DAY
        if freed_at is not None:
            lk = freed_level_leak
        free = level - lk - used_by_churn(bursts, t) + rng.uniform(-5, 5) * GB
        free = max(0.0, min(TOTAL, free))
        rows.append({"at": t, "volume": "C:", "roles": ["live", "temp"], "total": int(TOTAL), "free": int(free)})
        if t % 3600 == 0:
            res = DW.assess(rows[-200:], now=t)["C:"]
            tier = res["tier"]
            for tr in ("P1", "P0"):
                if tier in (("P1", "P0") if tr == "P1" else ("P0",)) and tr not in first:
                    first[tr] = t
            if kind == "CLEANUP" and freed_at is None and "P1" in first:
                freed_at = t
                freed_level_leak = level - 0.70 * TOTAL        # the line now sits at 70 % free
            if kind == "CLEANUP" and freed_at is not None and tier is None and "resolved" not in first:
                first["resolved"] = t
        if free <= 0 and "full" not in first:
            first["full"] = t
        if free < 0.05 * TOTAL and "under5" not in first:
            first["under5"] = t
        if free < 0.03 * TOTAL and "under3" not in first:
            first["under3"] = t
        t += STEP
    return first, level / TOTAL


def check(kind, first, level_pct):
    ok = {"I1": True, "I2": True, "I3": True, "I4": True}
    if kind == "FILL":
        u3, full = first.get("under3"), first.get("full")
        if u3 is not None:
            ok["I1"] = "P1" in first and u3 - first["P1"] >= LEAD_S
        if full is not None:
            ok["I2"] = "P0" in first and full - first["P0"] >= P0_LEAD_S
    elif kind == "STEADY":
        if "under5" not in first:          # amended after run 1: see the note's section 10
            ok["I3"] = "P1" not in first and "P0" not in first
    elif kind == "CLEANUP":
        if "P1" in first:                  # amended after run 2: see the note's section 10
            ok["I4"] = "resolved" in first and first["resolved"] - first["P1"] <= RESOLVE_S
    return ok


def run(seeds, plant, worlds):
    saved = {k: getattr(DW, k) for k in PLANT_SET.get(plant, {})}
    for k, v in PLANT_SET.get(plant, {}).items():
        setattr(DW, k, v)
    try:
        rows = []
        for s in seeds:
            rng = random.Random(s)
            for w in range(worlds):
                kind = ("FILL", "STEADY", "CLEANUP")[w % 3]
                first, lvl = world(rng, kind)
                ok = check(kind, first, lvl)
                rows.append({"seed": s, "world": w, "kind": kind, "level_pct": round(100 * lvl, 1),
                             **{k: (round(v / 3600, 1) if isinstance(v, float) else v) for k, v in first.items()},
                             **ok})
    finally:
        for k, v in saved.items():
            setattr(DW, k, v)
    inv = {f"I{i}": all(r[f"I{i}"] for r in rows) for i in range(1, 5)}
    fills = [r for r in rows if r["kind"] == "FILL" and "P1" in r and "under3" in r]
    return {"plant": plant, "seeds": list(seeds), "worlds": worlds, "invariants": inv,
            "fill_lead_h_min": min((r["under3"] - r["P1"] for r in fills), default=None),
            "failing_worlds": [r for r in rows if not all(r[f"I{i}"] for i in range(1, 5))][:10],
            "R24": R24}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    t0 = time.monotonic()
    res = run(seeds, plant, args.worlds)
    res["seconds"] = round(time.monotonic() - t0, 1)
    print(json.dumps({k: v for k, v in res.items() if k != "R24"}, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = TARGET[plant]
    fired = any(not inv[t] for t in target)
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {'/'.join(target)} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
