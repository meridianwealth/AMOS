"""CL-662 gate: the breadth tool's theme map and admission book read the hunt pause; R5's record does not (F142).

Pre-registered in `research/R-CL662-breadth-pause.md` section 7 (commit fedf5b7b, before this gate first ran).

  I1  NEVER RUN: a paused family is never live or parked on its theme, and is listed paused.
  I2  TWIN: with no pause given every theme's map equals the HEAD formula's (a frozen copy, below).
  I3  STATE: LIVE only on an unpaused running family; a theme whose running families are all paused reads LIVE_PAUSED.
  I4  R5 UNMOVED: `_hunted_book()` with no pause is exactly the HEAD book, and the record reader calls it so.
  I5  SHIPPED: as of 2026-11-11 the pause holds nr7_close, which leaves the admission book; as of 2026-11-06 not.
  I6  DETERMINISM: two runs, one digest.

Plants (through the one `run` path): --plant run_paused (the fold drops the pause: I1, I5 RED); --plant
record_paused (R5's book is given the pause: I4 RED); --plant state_blind (a paused-only theme reads
REACHABLE_NO_FAMILY: I3 RED). Twin: --plant no_pause GREEN on I2.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import inspect
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import breadth  # noqa: E402
from adaptive_apex.research import theme_coverage as tc  # noqa: E402

R24 = {
    "red": ["run_paused: the fold ignores the pause; I1 and I5 must read RED",
            "record_paused: R5's record book is handed the pause; I4 must read RED",
            "state_blind: a theme with only paused families reads REACHABLE_NO_FAMILY; I3 must read RED"],
    "green": ["no_pause: no pause given must equal the HEAD map on every theme (I2)"],
    "same_path": "every plant and the twin run the one `run` path through `theme_coverage.coverage` and "
                 "`tools/breadth.py` `_hunted_book` and `paused_as_of`, on the same seeded worlds",
    "seeds": {"fixed": [20261111, 662], "fresh": "the run day, as --seed (20261111 on 2026-11-11)"},
}
WORLDS = 400
PLANTS = ("run_paused", "record_paused", "state_blind", "no_pause")
OUT = os.path.join(REPO, "artifacts", "mc_cl662_breadth_pause")
_ORIG_COVERAGE = tc.coverage


def _old_theme(perm, fams, plan, parked, theme):
    """The HEAD formula's family split for one theme (as at fedf5b7b): live, parked, withheld."""
    mine = [f for f in fams if tc.sfm.FAMILY_THEME.get(f) == theme]
    run = [f for f in mine if plan is None or f in plan]
    return (tuple(f for f in run if f not in parked), tuple(f for f in run if f in parked),
            tuple(f for f in mine if f not in run))


class _Plan:
    def __init__(self, run):
        self.run = set(run)

    def allowed(self, f):
        return type("V", (), {"allowed": f in self.run})()

    def __contains__(self, f):
        return f in self.run


def _world(rng):
    fams = list(tc.sfm.FAMILY_THEME)
    hunted = rng.sample(fams, rng.randint(1, len(fams)))
    plan = _Plan(rng.sample(hunted, rng.randint(0, len(hunted))))
    parked = set(rng.sample(hunted, rng.randint(0, min(3, len(hunted)))))
    paused = {f: f"why-{f}" for f in hunted if rng.random() < 0.3}
    perm = tc.Permissions(instruments=frozenset({tc.SPOT}),
                          data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX}), cross_section_width=100)
    return perm, hunted, plan, parked, paused


@contextlib.contextmanager
def _planted(plant):
    saved = []

    def patch(obj, name, value):
        saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)
    if plant == "run_paused":
        patch(tc, "coverage", lambda perm, fams, plan=None, parked=(), paused=None:
              _ORIG_COVERAGE(perm, fams, plan, parked))
    elif plant == "state_blind":
        def blind(perm, fams, plan=None, parked=(), paused=None):
            out = _ORIG_COVERAGE(perm, fams, plan, parked, paused=paused)
            import dataclasses
            return {k: (dataclasses.replace(v, state=tc.REACHABLE_NO_FAMILY) if v.state == tc.LIVE_PAUSED else v)
                    for k, v in out.items()}
        patch(tc, "coverage", blind)
    elif plant == "record_paused":
        orig = breadth._hunted_book
        patch(breadth, "_hunted_book", lambda paused=None: orig(paused=breadth.paused_as_of("2026-11-11")))
    try:
        yield
    finally:
        for obj, name, value in reversed(saved):
            setattr(obj, name, value)


def i1_never_run(rng):
    bad = 0
    for _ in range(WORLDS):
        perm, hunted, plan, parked, paused = _world(rng)
        for c in tc.coverage(perm, hunted, plan, parked, paused=paused).values():
            names = [f for f, _w in c.families_paused]
            bad += any(f in paused for f in c.families_live + c.families_parked)
            bad += any(f not in paused for f in names)
            bad += sorted(names) != sorted(f for f in hunted if f in paused and f in plan
                                           and tc.sfm.FAMILY_THEME.get(f) == c.theme)
    return bad == 0, {"worlds": WORLDS, "counter_examples": bad}


def i2_twin(rng, plant):
    bad = 0
    for _ in range(WORLDS):
        perm, hunted, plan, parked, _p = _world(rng)
        cov = tc.coverage(perm, hunted, plan, parked, paused=None if plant != "no_pause" else {})
        for theme, c in cov.items():
            bad += (c.families_live, c.families_parked, c.families_withheld) != _old_theme(
                perm, hunted, plan, parked, theme)
            bad += c.state == tc.LIVE_PAUSED or c.families_paused != ()
    return bad == 0, {"worlds": WORLDS, "differing": bad}


def i3_state(rng):
    bad, seen = 0, 0
    for _ in range(WORLDS):
        perm, hunted, plan, parked, paused = _world(rng)
        for c in tc.coverage(perm, hunted, plan, parked, paused=paused).values():
            if c.state == tc.LIVE:
                bad += not c.families_live
            if c.families_paused and not c.families_live and not c.families_parked and c.reachable_routes \
                    and c.in_vocabulary:
                seen += 1
                bad += c.state != tc.LIVE_PAUSED
    return bad == 0 and seen > 0, {"paused_only_themes": seen, "counter_examples": bad}


def i4_record():
    src = inspect.getsource(breadth.measure_record)
    book = breadth._hunted_book()
    plan = breadth._plan()
    head_book = [f for f in breadth._effects() if plan.allowed(f).allowed]
    return ("hunted = _hunted_book()" in src and book == head_book), {
        "record_calls_unpaused_book": "hunted = _hunted_book()" in src, "book_equals_head": book == head_book,
        "nr7_close_in_record_book": "nr7_close" in book}


def i5_shipped():
    after, before = breadth.paused_as_of("2026-11-11"), breadth.paused_as_of("2026-11-06")
    book = breadth._hunted_book(paused=after)
    perm = tc.Permissions(instruments=frozenset({tc.SPOT}), data=frozenset({tc.PRICE, tc.VOLUME}),
                          cross_section_width=100)
    mom = tc.coverage(perm, breadth._effects(), breadth._plan(), (), paused=after)["momentum"]
    ok = ("nr7_close" in after and "nr7_close" not in before and "nr7_close" not in book
          and "nr7_close" in [f for f, _ in mom.families_paused] and "nr7_close" not in mom.families_live)
    return ok, {"paused_2026_11_11": sorted(after), "paused_2026_11_06": sorted(before),
                "momentum_paused": [f for f, _ in mom.families_paused]}


def run(seed, plant):
    ok, res = {}, {}
    with _planted(plant):
        for k, f in {"I1": lambda: i1_never_run(random.Random(seed)),
                     "I2": lambda: i2_twin(random.Random(seed + 1), plant),
                     "I3": lambda: i3_state(random.Random(seed + 2)),
                     "I4": i4_record, "I5": i5_shipped}.items():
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
        ok["I6"] = blob == json.dumps(run(a.seed, None)[1], sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res.get(k), default=str)[:240]}")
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
