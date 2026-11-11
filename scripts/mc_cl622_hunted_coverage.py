"""CL-622 gate: the rule programme's coverage counts only the rules the hunt runs (F142).

Pre-registered in `research/R-CL622-hunted-coverage.md` section 7 (commit 6ccff80d, before this gate first ran).
Every invariant is an exact identity over seeded worlds, so a single counter-example is RED.

  I1  HELD NEVER COUNTED: on every cell `designed` is the admitted families there less the held ones, and the cell
      reads FULL only when that count reaches the target.
  I2  TWIN, NOTHING HELD: with an empty holds map every cell equals the pre-fix fold (a frozen copy of the HEAD
      9142f84a formula, below).
  I3  THE DATA DAY: a pause dated after the as-of day holds nothing; on or after, it holds the family.
  I4  THE ROUTE IS OWED: a cell short of target holding a family names it and its reason in its owed line.
  I5  THE SHIPPED REGISTER: as of 2026-11-10 nr7_close is held on daily equities with R-CL614-1's reason, designed
      reads opex_week and rsi2_trend, the state FULL; as of 2026-11-06 nr7_close counts; every admitted family wired.
  I6  PAUSE AND HUNT AGREE: every PAUSED family is one family_scope reads the pause for, and a planted pause on
      rsi2_trend is refused by `hunt_holds`.
  I7  DETERMINISM: two runs of I1 to I6 on one seed give one digest.

Plants (each through the one `run` path, each must read RED on its named invariant):
  --plant count_held   the fold ignores its holds (I1, I5)
  --plant clock        a pause holds on any date (I3)
  --plant silent       a held family is dropped from its cell, so owed cannot name it (I4)
  --plant stray_pause  the hunt is taken to read the pause for every family (I6)
Twin: --plant no_holds must read GREEN on I2 (the empty map is the admitted fold).
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import hashlib
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import family_scope as fs  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402

R24 = {
    "red": ["count_held: the fold ignores its holds; I1 and I5 must read RED",
            "clock: a pause holds whatever the as-of day; I3 must read RED",
            "silent: a held family is dropped from its cell's record; I4 must read RED",
            "stray_pause: the hunt is taken to read the pause for every family; I6 must read RED"],
    "green": ["no_holds: an empty holds map must equal the pre-fix admitted fold on every cell (I2)"],
    "same_path": "every plant and the twin run the one `run` path through `rule_programme.coverage`, `owed` and "
                 "`hunt_holds`, on the same seeded worlds and the shipped register",
    "seeds": {"fixed": [20261111, 622], "fresh": "the run day, as --seed (20261111 on 2026-11-11)"},
}

WORLDS = 400
OUT = os.path.join(REPO, "artifacts", "mc_cl622_hunted_coverage")
PLANTS = ("count_held", "clock", "silent", "stray_pause", "no_holds")


# ------------------------------------------------------------------ the pre-fix fold, frozen (HEAD 9142f84a)
def _old_coverage(prog):
    out = []
    for iv in rp.INTERVALS:
        for m in rp.MARKETS:
            here = [c for c in prog.candidates if iv in c.intervals and m in c.markets]
            designed = tuple(sorted(c.family or c.id for c in here if c.state == rp.ADMITTED))
            closed = rp._closed_for(prog, iv, m)
            if len(designed) >= prog.target:
                state = rp.FULL
            elif closed is not None:
                state = rp.CLOSED
            else:
                state = rp.THIN if designed else rp.EMPTY
            out.append((iv, m, state, designed,
                        tuple(sorted(c.id for c in here if c.state == rp.OPEN)),
                        tuple(sorted(c.id for c in here if c.state == rp.BLOCKED)),
                        tuple(sorted(c.id for c in here if c.state == rp.REFUSED))))
    return out


# ---------------------------------------------------------------------------------------- the worlds
def _world(rng):
    fams = [f"fam{i}" for i in range(rng.randint(1, 8))]
    cands = []
    for i, f in enumerate(fams):
        state = rng.choice([rp.ADMITTED, rp.ADMITTED, rp.OPEN, rp.BLOCKED, rp.REFUSED])
        c = {"id": f"C{i}", "structure": f"s{i}", "state": state, "dated": "2026-11-06",
             "markets": rng.sample(list(rp.MARKETS), rng.randint(1, 3)),
             "intervals": rng.sample(list(rp.INTERVALS), rng.randint(1, 5))}
        if state == rp.ADMITTED:
            c.update(family=f, evidence="e")
        elif state == rp.REFUSED:
            c.update(reason="r", evidence="e", reopen_when="w")
        elif state == rp.BLOCKED:
            c.update(blocked_on="b")
        cands.append(c)
    closed = [{"market": m, "intervals": rng.sample(list(rp.INTERVALS), rng.randint(1, 3)), "dated": "2026-11-06",
               "reason": "r", "reopen_when": "w"} for m in rp.MARKETS if rng.random() < 0.3]
    prog = rp.programme_from({"target_designed_per_cell": rng.randint(1, 3), "target_basis": "b",
                              "candidates": cands, "closed_cells": closed})
    admitted = [c.family for c in prog.candidates if c.state == rp.ADMITTED]
    holds = {f: f"why-{f}" for f in admitted if rng.random() < 0.4}
    return prog, holds


@contextlib.contextmanager
def _planted(plant):
    saved = []

    def patch(obj, name, value):
        saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)
    if plant == "count_held":
        patch(rp, "_check_holds", lambda prog, holds: {})
    elif plant == "clock":
        orig = rl.pause_reason
        patch(rl, "pause_reason", lambda family, data_date: orig(family, "9999-12-31"))
    elif plant == "silent":
        orig_cov = rp.coverage
        patch(rp, "coverage", lambda prog, holds=None: tuple(dataclasses.replace(c, held=())
                                                             for c in orig_cov(prog, holds)))
    elif plant == "stray_pause":
        patch(fs, "PROGRAMME_FAMILIES", tuple(fs.PROGRAMME_FAMILIES) + ("rsi2_trend", "intraday_momentum"))
    try:
        yield
    finally:
        for obj, name, value in reversed(saved):
            setattr(obj, name, value)


def i1_held(rng):
    bad = []
    for w in range(WORLDS):
        prog, holds = _world(rng)
        for c in rp.coverage(prog, holds):
            here = [x for x in prog.candidates if c.interval in x.intervals and c.market in x.markets]
            want = tuple(sorted(x.family for x in here if x.state == rp.ADMITTED and x.family not in holds))
            full_ok = (c.state == rp.FULL) == (len(c.designed) >= prog.target)
            if c.designed != want or not full_ok:
                bad.append({"world": w, "cell": [c.interval, c.market], "got": list(c.designed),
                            "want": list(want), "state": c.state})
    return not bad, {"worlds": WORLDS, "counter_examples": len(bad), "first": bad[:3]}


def i2_twin(rng, plant):
    bad = 0
    for _w in range(WORLDS):
        prog, _holds = _world(rng)
        new = [(c.interval, c.market, c.state, c.designed, c.open_candidates, c.blocked_candidates, c.refused)
               for c in rp.coverage(prog, {})]
        if plant == "no_holds":
            new = [(c.interval, c.market, c.state, c.designed, c.open_candidates, c.blocked_candidates,
                    c.refused) for c in rp.coverage(prog, None)]
        bad += new != _old_coverage(prog)
    return bad == 0, {"worlds": WORLDS, "differing": bad}


def i3_day(rng):
    prog = rp.load(REPO)
    fams = list(fs.PROGRAMME_FAMILIES)
    bad, saved = [], dict(rl.PAUSED)
    try:
        for _w in range(WORLDS):
            fam = rng.choice(fams)
            start = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            as_of = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            rl.PAUSED.clear()
            rl.PAUSED[fam] = {"from": start, "why": "planted", "reopen_when": "never"}
            got = fam in rp.hunt_holds(prog, as_of, root=REPO, wiring=False)
            if got != (as_of >= start):
                bad.append({"family": fam, "from": start, "as_of": as_of, "held": got})
    finally:
        rl.PAUSED.clear()
        rl.PAUSED.update(saved)
    return not bad, {"draws": WORLDS, "counter_examples": len(bad), "first": bad[:3]}


def i4_owed(rng):
    bad, seen = [], 0
    for w in range(WORLDS):
        prog, holds = _world(rng)
        cells = {(c.interval, c.market): c for c in rp.coverage(prog, holds)}
        owed = {(o.interval, o.market): o.detail for o in rp.owed(prog, holds)}
        for key, detail in owed.items():
            for f in [x.family for x in prog.candidates if x.state == rp.ADMITTED and x.family in holds
                      and key[0] in x.intervals and key[1] in x.markets]:
                seen += 1
                if f not in detail or holds[f] not in detail:
                    bad.append({"world": w, "cell": list(key), "family": f, "detail": detail,
                                "held_on_cell": [h for h, _ in cells[key].held]})
    return not bad and seen > 0, {"held_on_short_cells": seen, "counter_examples": len(bad), "first": bad[:2]}


def i5_shipped():
    prog = rp.load(REPO)
    after = rp.hunt_holds(prog, "2026-11-10", root=REPO)
    before = rp.hunt_holds(prog, "2026-11-06", root=REPO)
    cell = {(c.interval, c.market): c for c in rp.coverage(prog, after)}[("1d", "equity")]
    cell_b = {(c.interval, c.market): c for c in rp.coverage(prog, before)}[("1d", "equity")]
    wired = {c.family: rp.wiring_gaps(c.family, REPO) for c in prog.candidates if c.state == rp.ADMITTED}
    ok = ("R-CL614-1" in after.get("nr7_close", "") and cell.designed == ("opex_week", "rsi2_trend")
          and cell.state == rp.FULL and [f for f, _ in cell.held] == ["nr7_close"]
          and "nr7_close" in cell_b.designed and not any(wired.values()))
    return ok, {"held_2026_11_10": sorted(after), "designed": list(cell.designed), "state": cell.state,
                "held": [f for f, _ in cell.held], "designed_2026_11_06": list(cell_b.designed),
                "unwired": {k: v for k, v in wired.items() if v},
                "line": rp.summary_line(prog, after, "2026-11-10")}


def i6_agree():
    live_ok = all(f in fs.PROGRAMME_FAMILIES for f in rl.PAUSED)
    refused = False
    saved = dict(rl.PAUSED)
    try:
        rl.PAUSED["rsi2_trend"] = {"from": "2026-11-01", "why": "planted", "reopen_when": "never"}
        rp.hunt_holds(rp.load(REPO), "2026-11-11", root=REPO, wiring=False)
    except rp.ProgrammeMisuse:
        refused = True
    finally:
        rl.PAUSED.clear()
        rl.PAUSED.update(saved)
    return live_ok and refused, {"every_pause_applied_by_the_hunt": live_ok, "stray_pause_refused": refused}


def run(seed, plant):
    ok, res = {}, {}
    with _planted(plant):
        steps = {"I1": lambda: i1_held(random.Random(seed)),
                 "I2": lambda: i2_twin(random.Random(seed + 1), plant),
                 "I3": lambda: i3_day(random.Random(seed + 2)),
                 "I4": lambda: i4_owed(random.Random(seed + 3)),
                 "I5": i5_shipped, "I6": i6_agree}
        for k, f in steps.items():
            ok[k], res[k] = f()
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant)
    blob = json.dumps(res, sort_keys=True, default=str)
    if a.plant is None:
        _ok2, res2 = run(a.seed, a.plant)
        ok["I7"] = blob == json.dumps(res2, sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res.get(k), default=str)[:300]}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write:
        from adaptive_apex.governance import gate_report
        name = f"gate_seed{a.seed}" + (f"_plant_{a.plant}" if a.plant else "") + ".json"
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "result": res},
                                            indent=1, sort_keys=True, default=str), os.path.join(OUT, name))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
