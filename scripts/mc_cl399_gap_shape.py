"""CL-399 gate: a cost schedule's declarations are refused in the wrong SHAPE at construction (F114).

Its invariants were written with this gate, before its first run, and NOT committed ahead of that run;
nothing here is a figure being tuned, so no outcome could have moved them. Results:
`research/R-CL399-stated-gaps-shape.md` section 7.

Each world draws a declaration from the registry's OWN gap sentences (every element of every registered
row's `stated_gaps`, so no invented text) and builds a schedule from ISUS@3 with it through
`dataclasses.replace`, which runs `CostSchedule.__post_init__` as every builder does.

  Healthy worlds: a tuple of 1..6 real sentences, in any of the four tuple-typed fields' own form for
  `stated_gaps` (and an empty tuple).
  Faulty worlds, the shapes a builder can actually write:
    F1 forgotten comma    the sentences joined into ONE str (ISUS@3 at 84ef6e465)
    F2 split before       `tuple(str)` — the characters (ISUS@2c at 84ef6e465)
    F3 a list             the sentences as a list
    F4 another field      a str in `unmeasured_uncertainty`, `impact_profile` or `corrects`

  I1 RECALL: every faulty world is refused (CostRegistryMisuse).
  I2 NO FALSE REFUSAL: every healthy world constructs, and `tuple(s.stated_gaps)` is its declaration.
  I3 REGISTRY: over `schedules + corrections` no row is refused, and ISUS@3's gaps join to the digest
     of the one string they replaced.
  I4 DETERMINISM: two runs, one digest.

Plants (each replaces one thing the shipped path calls): --plant no_guard (`schedule_shape_refusal`
returns None: I1 RED); --plant type_only (the tuple check kept, the element check dropped: I1 RED on
F2); --plant comma_dropped (ISUS@3's declaration restored as one string: I3 RED). Twin: --plant
healthy, the shipped code, GREEN. This gate prints its record and writes no file.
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

from adaptive_apex.execution import cost_registry as CR  # noqa: E402

R24 = {
    "red": ["no_guard: schedule_shape_refusal returns None; I1 must read RED",
            "type_only: the element check dropped; I1 must read RED on F2",
            "comma_dropped: ISUS@3's declaration restored as one string; I3 must read RED"],
    "green": ["healthy: the shipped CostSchedule.__post_init__, GREEN on I1-I4"],
    "same_path": "every plant and the twin build schedules through dataclasses.replace over "
                 "cost_registry.isus_ibkr_measured(), which runs CostSchedule.__post_init__; a plant "
                 "replaces only schedule_shape_refusal or _ISUS_MEASURED_STATED_GAPS",
    "seeds": {"fixed": [20261112, 399], "fresh": "the run day, as --seed"},
}
WORLDS = 2000
PLANTS = ("healthy", "no_guard", "type_only", "comma_dropped")
#: sha256 of `_ISUS_MEASURED_STATED_GAPS` as the one string it was at 84ef6e465 (derived from data).
ISUS_V3_TEXT_AT_FAULT = "3957efafc1eb6eebfc764e6986a44f12ccaacdda142c0b12404cf4e13918da57"
OTHER_FIELDS = ("unmeasured_uncertainty", "impact_profile", "corrects")


def _type_only(s):
    for name in CR.SCHEDULE_TUPLE_FIELDS:
        if not isinstance(getattr(s, name), tuple):
            return f"{name} must be a tuple"
    return None


@contextlib.contextmanager
def planted(plant):
    saved = (CR.schedule_shape_refusal, CR._ISUS_MEASURED_STATED_GAPS)
    try:
        if plant == "no_guard":
            CR.schedule_shape_refusal = lambda s: None
        elif plant == "type_only":
            CR.schedule_shape_refusal = _type_only
        elif plant == "comma_dropped":
            CR._ISUS_MEASURED_STATED_GAPS = " ".join(saved[1])
        yield
    finally:
        CR.schedule_shape_refusal, CR._ISUS_MEASURED_STATED_GAPS = saved


def _refused(base, **kw):
    try:
        dataclasses.replace(base, **kw)
        return False
    except CR.CostRegistryMisuse:
        return True


def run(plant, seed, worlds):
    # the corpus and the base row are read from the SHIPPED registry, before any plant
    shipped = CR.build_default_registry()
    corpus = sorted({g for s in shipped.schedules + shipped.corrections
                     for g in s.stated_gaps if len(g) > 1})
    base = CR.isus_ibkr_measured()
    with planted(plant):
        rng = random.Random(seed)
        missed = {"F1": 0, "F2": 0, "F3": 0, "F4": 0}
        tried = dict(missed)
        false_refusals = 0
        for _ in range(worlds):
            k = rng.randint(1, 6)
            sents = tuple(rng.sample(corpus, k))
            healthy = sents if rng.random() > 0.05 else ()
            try:
                s = dataclasses.replace(base, stated_gaps=healthy)
                if tuple(s.stated_gaps) != healthy:
                    false_refusals += 1
            except CR.CostRegistryMisuse:
                false_refusals += 1
            kind = rng.choice(("F1", "F2", "F3", "F4"))
            tried[kind] += 1
            if kind == "F1":
                bad = {"stated_gaps": " ".join(sents)}
            elif kind == "F2":
                bad = {"stated_gaps": tuple(" ".join(sents))}
            elif kind == "F3":
                bad = {"stated_gaps": list(sents)}
            else:
                bad = {rng.choice(OTHER_FIELDS): " ".join(sents)}
            if not _refused(base, **bad):
                missed[kind] += 1
        # I3: the registry builds, and ISUS@3 is the six sentences of the old string
        try:
            full = CR.build_default_registry()
            rows = full.schedules + full.corrections
            refused_rows = [f"{r.instrument_id}@{r.version}" for r in rows if CR.schedule_shape_refusal(r)]
            isus = [r for r in full.schedules if r.instrument_id == "ISUS" and r.version == "3"][0]
            joined = " ".join(isus.stated_gaps) if isinstance(isus.stated_gaps, tuple) else None
            digest_ok = (isinstance(isus.stated_gaps, tuple) and joined is not None and
                         hashlib.sha256(joined.encode()).hexdigest() == ISUS_V3_TEXT_AT_FAULT)
            build_error = None
        except CR.CostRegistryMisuse as exc:
            refused_rows, digest_ok, build_error = ["(the registry did not build)"], False, str(exc)[:160]
        verdict = {"I1": sum(missed.values()) == 0, "I2": false_refusals == 0,
                   "I3": not refused_rows and digest_ok}
    body = {"plant": plant, "seed": seed, "worlds": worlds, "corpus_sentences": len(corpus),
            "faulty_tried": tried, "faulty_missed": missed, "healthy_false_refusals": false_refusals,
            "registry_rows_refused": refused_rows, "isus_v3_digest_ok": digest_ok,
            "registry_build_error": build_error, "verdict": verdict}
    body["digest"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return body


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=PLANTS, default="healthy")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    a = ap.parse_args(argv)
    first = run(a.plant, a.seed, a.worlds)
    second = run(a.plant, a.seed, a.worlds)
    first["verdict"]["I4"] = first["digest"] == second["digest"]
    green = all(first["verdict"].values())
    first["gate"] = "GREEN" if green else "RED"
    print(json.dumps(first, indent=1, sort_keys=True))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
