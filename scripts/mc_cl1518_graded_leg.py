"""MC gate for F236 / CL-1518 and CL-1551: does a research note's GRADED leg stand on a source read in full, and
does every declared landing exception end?

Pre-registered in research/R-CL1518-graded-leg-full-text.md section 4 (commit 996149a8) before this script and
before any code. Seven planted note kinds (K1-K7) and an age reader with a 30-day line; criteria C1-C4.

TWO READERS ARE SCORED:
  * `built`: `tools/r24_conformance.py` as the commit lands it. On HEAD before the build it reads the presence of
    an A/B row, so K2, K4 and K6 are misread (C2: the plants are RED on the old reading).
  * `spec`: this gate's own statement of O3-prime (section 3.1), the policy itself, so step 4c can score the
    option before any build. It is an ADDITION to the pre-registration, declared in the results, and moves no bar.
Plants (`--plant-presence`, `--plant-no-anchor`, `--plant-no-age`) change one branch of the `spec` reader and
nothing else, on the same notes.

Run:  py -3.14 scripts/mc_cl1518_graded_leg.py [--reader built|spec] [--plant-...] [--fresh]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant-presence: the graded leg is read from an A/B row's presence; K2 and K6 must fail C1",
        "--plant-no-anchor: the empty-leg declaration is admitted with no unread row beside it; K4 must fail C1",
        "--plant-no-age: the age reader is off; C4 must fail",
    ],
    "green": ["no plant: K1 to K7 are read as their truth on every seed, and C4 holds"],
    "same_path": "the same synthetic notes, tree and first-commit dates, read by the same reader; a plant "
                 "changes one branch of the spec reader and nothing else",
    "seeds": {"fixed": [1518, 1551], "fresh": "--fresh (drawn from the operating system, printed; never the run "
                                              "day, CL-1004)"},
}

WORLDS = 2000            # chosen a priori (pre-registration 4.1)
NOTES = 40               # chosen a priori (pre-registration 4.1)
MAX_AGE_DAYS = 30        # the value under test (section 3.1 (c), chosen a priori, PROVISIONAL)
RUN_ON = dt.date(2026, 12, 22)   # a parameter, never the wall clock (S8)

UNREAD_WORDS = ["NOT USED", "UNFETCHABLE", "SUMMARY-ONLY", "abstract only", "paywalled"]
EMPTY_LEG = "**Graded leg: none read in full**"
#: C3's list, derived from data (step 1, research/data/R-CL1518/measure_rows.json)
OLD_UNREAD_ONLY = ["R-CL1007-1-negated-provisional-cue.md", "R-CL1044-1-e2-3-instrument-four-steps.md",
                   "R-CL1179-weekly-monthly-arms.md", "R-CL1458-router-two-records.md",
                   "R-CL616-7-deferred-ask-tracker.md"]
GATE = "scripts/mc_plant_leg.py"
GATE_SRC = ('R24 = {"red": ["--plant-x: P must fail"], "green": ["no plant: P holds"], '
            '"same_path": "same notes", "seeds": {"fixed": [1], "fresh": "--fresh"}}\n')
BODY = ("measured on this tree (derived from data).\n\n**Simulation leg:** " + GATE + "\n\n"
        "**Agreement:** the legs agree.\n")


def _row(grade, words):
    return f"| {grade} | Author (2020), a paper {words} | finding | scope |"


def make_note(kind, rng):
    """(text, truth, refetch) for one planted note."""
    read_row = _row(rng.choice("AB"), "read in full, https://example.org/p" + str(rng.randrange(10**6)))
    unread = [_row(rng.choice("AB"), rng.choice(UNREAD_WORDS) + ", https://example.org/u" + str(i))
              for i in range(rng.randint(1, 3))]
    refetch = None
    if kind == "K1":
        rows = [read_row]
    elif kind in ("K2", "K3", "K7"):
        rows = unread
    elif kind == "K4":
        rows = []
    elif kind == "K5":
        rows = [read_row] + unread
    else:   # K6: the words say read, the checker's record says UNFETCHABLE
        rows = [read_row]
        from adaptive_apex.governance import refetch_record as RR
        refetch = {"version": 1, "rows": [{"key": RR.row_key(read_row), "verdict": "UNFETCHABLE"}], "runs": []}
    decl = EMPTY_LEG + " (the source returned 403; asked of Hussain)\n\n" if kind in ("K3", "K4") else ""
    text = f"# R-plant\n\n{decl}| Grade | Source | Finding | Scope |\n|---|---|---|---|\n" + \
           "\n".join(rows) + "\n\n" + BODY
    truth = {"K1": ("met", None), "K2": ("missing", "refused"), "K3": ("missing", "admitted"),
             "K4": ("missing", "refused_form"), "K5": ("met", None), "K6": ("missing", "refused"),
             "K7": ("met", "old_listed")}[kind]
    return text, truth, refetch


# ---- the spec reader: O3-prime as section 3.1 states it -------------------------------------------------
_AB = re.compile(r"^\|\s*(A|B)\s*\|.*$", re.M)
_UNREAD = re.compile("|".join(re.escape(w) for w in UNREAD_WORDS), re.I)


def spec_read(text, refetch, after, plant):
    rows = [m.group(0) for m in _AB.finditer(text)]
    if plant == "presence" or not after:
        met = bool(rows)
    else:
        from adaptive_apex.governance import refetch_record as RR
        bad = {r["key"] for r in (refetch or {}).get("rows", []) if r.get("verdict") in RR.UNREAD}
        read = [r for r in rows if not _UNREAD.search(r) and RR.row_key(r) not in bad]
        met = bool(read)
    unread_n = len([r for r in rows if _UNREAD.search(r)])
    if met:
        return "met", ("old_listed" if not after and rows and unread_n == len(rows) else None)
    declared = EMPTY_LEG in text
    if declared and (unread_n or plant == "no_anchor"):
        return "missing", "admitted"
    return "missing", ("refused_form" if declared else "refused")


def built_read(text, refetch, after, name):
    import r24_conformance as R
    files = {GATE: GATE_SRC}
    stem = name[:-3]
    if refetch is not None:
        files[f"research/{stem}.refetch.json"] = json.dumps(refetch)
    read = files.get
    before = frozenset() if after else frozenset([name])
    why, _kind, _after = R.note_findings(name, text, read, before)
    graded_missing = any("graded" in w for w in why)
    if not graded_missing:
        old = (not after and hasattr(R, "unread_only") and R.unread_only(text))
        return "met", ("old_listed" if old else None)
    refusals = R.landing_reasons({f"research/{name}": None}, {f"research/{name}": text},
                                 lambda p: files.get(p) if p != R.CUTOVER_REL else json.dumps(
                                     {"notes_before": sorted(before)}))
    if not refusals:
        return "missing", "admitted"
    return "missing", ("refused_form" if EMPTY_LEG in refusals[0] and EMPTY_LEG in text else "refused")


def age_reader(entries, plant):
    """AMBER names for declared notes older than MAX_AGE_DAYS (spec), or the built reader's names."""
    if plant == "no_age":
        return set()
    return {n for n, first in entries if (RUN_ON - first).days > MAX_AGE_DAYS}


def built_age(entries_texts):
    import r24_conformance as R
    if not hasattr(R, "declared_exceptions"):
        return None
    files = {GATE: GATE_SRC}
    out = R.declared_exceptions(entries_texts, files.get, frozenset(), RUN_ON, MAX_AGE_DAYS)
    return {e["note"] for e in out if e["stale"]}


KINDS = ["K1", "K2", "K3", "K4", "K5", "K6", "K7"]


def world(seed_rng, reader, plant):
    misreads, ages_bad = {}, 0
    aged, aged_texts, truth_stale = [], [], set()
    for i in range(NOTES):
        kind = seed_rng.choice(KINDS)
        text, truth, refetch = make_note(kind, seed_rng)
        name = f"R-plant-{i}.md"
        after = kind != "K7"
        got = (spec_read(text, refetch, after, plant) if reader == "spec"
               else built_read(text, refetch, after, name))
        if got != truth:
            misreads[kind] = misreads.get(kind, 0) + 1
        if kind == "K3" or (kind == "K2" and seed_rng.random() < 0.3):
            first = RUN_ON - dt.timedelta(days=seed_rng.randint(0, 60))
            if kind == "K2":   # a four-step step-1 note missing its graded leg
                text = "**Four-step: step 1 of 4**\n\n" + text
            aged.append((name, first))
            aged_texts.append((name, text, first))
            if (RUN_ON - first).days > MAX_AGE_DAYS:
                truth_stale.add(name)
    got_stale = age_reader(aged, plant) if reader == "spec" else built_age(aged_texts)
    if got_stale is None or got_stale != truth_stale:
        ages_bad = 1
    return misreads, ages_bad


def run(seed, reader, plant):
    rng = random.Random(seed)
    tot, ages = {}, 0
    for _ in range(WORLDS):
        m, a = world(rng, reader, plant)
        for k, v in m.items():
            tot[k] = tot.get(k, 0) + v
        ages += a
    return tot, ages


def real_store():
    """C3: the 953 real notes under the built reader against the cutover record; the old unread-only list."""
    import r24_conformance as R
    notes = R.survey_notes(REPO)
    old = sorted(k for k, v in notes.items() if v.get("old_unread_only"))
    return {"notes": len(notes), "conforming": sum(1 for v in notes.values() if v["conforms"]),
            "old_unread_only": old}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", choices=["built", "spec"], default="built")
    ap.add_argument("--plant-presence", action="store_true")
    ap.add_argument("--plant-no-anchor", action="store_true")
    ap.add_argument("--plant-no-age", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--real", action="store_true", help="also read the real store (C3)")
    a = ap.parse_args()
    plant = ("presence" if a.plant_presence else "no_anchor" if a.plant_no_anchor
             else "no_age" if a.plant_no_age else None)
    if plant and a.reader != "spec":
        a.reader = "spec"
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        seeds.append(random.SystemRandom().randrange(1, 2**31))
    ok = True
    for s in seeds:
        tot, ages = run(s, a.reader, plant)
        c1 = not tot
        c4 = ages == 0
        ok &= c1 and c4
        print(f"seed {s} reader={a.reader} plant={plant}: C1 {'PASS' if c1 else 'FAIL'} misreads={tot}  "
              f"C4 {'PASS' if c4 else 'FAIL'} (worlds with a wrong age reading: {ages})")
    if a.real:   # C3, a bar: no note the cutover lists changes conformance; the old unread-only list is exact
        import r24_conformance as R
        got = real_store()
        regs = [r for r in R.regressions(R.load_ratchet(REPO), R.survey(REPO)) if r.startswith("research note")]
        c3 = not regs and got["old_unread_only"] == OLD_UNREAD_ONLY
        ok &= c3
        print(f"C3 {'PASS' if c3 else 'FAIL'} real store: {json.dumps(got)} note regressions: {regs}")
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
