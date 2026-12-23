"""R-24 conformance — two-way ratchets and triangulation, read mechanically.

Ruling R-24 (Hussain, 2026-10-03; ledger addendum 549): every planted-control
gate and every detector carries a plant that MUST alarm and a healthy twin that
MUST stay quiet, the twin differing from the plant only by being healthy on the
same path; both on fixed seeds (the ratchet) and one fresh seed.

THE DECLARATION a gate carries, as a module-level literal (read by AST, so no
gate is executed to be audited):

    R24 = {
        "red":   ["--plant-record-the-open-gap: records each night's age ..."],
        "green": ["I1 daily writer, healthy: at most 1.0 alarm per 100 nights"],
        "same_path": "the alive baseline's spacing rule over the same writer",
        "seeds": {"fixed": [7, 11], "fresh": "the run day"},
    }

A gate without the literal is NON-CONFORMING; a gate whose twin is the control
under another name is non-conforming by the rule's text and is what review
reads for — the scanner cannot judge "same path", it can only require it to
be stated.

THE RATCHET: `--write` records per-gate counts as a NEW dated record under
artifacts/r24_ratchet/ (F66 / CL-205; before 2026-10-12 it rewrote
artifacts/r24_ratchet.json, which stays frozen as the first record);
`tests/test_r24_two_way.py` refuses a run in which any recorded gate lost a
red plant, a green twin or a fixed seed, and refuses the count of
non-conforming gates rising. A re-baseline is a dated commit, never a silent
rewrite.

Usage:
    python tools/r24_conformance.py            # print the table
    python tools/r24_conformance.py --write    # also record the ratchet
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

RATCHET = os.path.join("artifacts", "r24_ratchet.json")
#: F66 / CL-205 (2026-10-12): a re-baseline is a NEW dated record in this
#: folder, never a rewrite of the one before it -- the artifacts folder is
#: append-only, and this file's own rule already said "a dated commit". The
#: newest by name governs; `RATCHET` above is the frozen record until the
#: first dated one exists, and stays as history after.
RATCHET_DIR = os.path.join("artifacts", "r24_ratchet")

#: The health track's gates (the rows of the health-visibility workstream and
#: the checker's own). Every other mc gate is its track's: counted, named,
#: not required here.
HEALTH_GATES = (
    "mc_alive_spacing.py", "mc_cell_prediction.py", "mc_executor.py",
    "mc_learner_cards.py", "mc_failure_learning.py", "mc_crew_activity.py",
    "mc_owner_tasks.py", "mc_part_coverage.py", "mc_allocator_learning.py",
    "mc_lesson_resolution.py", "mc_metric_gate.py", "mc_size_by_evidence.py",
    "mc_command_args.py", "mc_health_visibility.py", "mc_loop_stages.py",
    "mc_gap_escalation.py", "mc_design_absence.py", "mc_exception_handling.py",
    "mc_diagnosability.py", "mc_discrimination.py",
    "mc_fault_fix_loop.py", "mc_meta_plants_fire.py", "mc_component_grade.py",
    "mc_component_implementation.py", "mc_closure_chain.py", "mc_crew_probes.py",
)


def read_r24(path: str) -> Optional[dict]:
    """The module-level R24 literal, or None."""
    try:
        source = open(path, encoding="utf-8").read()
    except OSError:
        return None
    return r24_of_text(source)


def r24_of_text(source: Optional[str]) -> Optional[dict]:
    """The module-level R24 literal of a gate's SOURCE, or None (F236 / CL-888: the landing reads a gate
    from the tree it lands, not from disk)."""
    if source is None:
        return None
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "R24":
                    try:
                        val = ast.literal_eval(node.value)
                    except (ValueError, SyntaxError):
                        return {"malformed": True}
                    # F74 / CL-835: a literal of the WRONG SHAPE (a string, a
                    # list) is as malformed as one that will not evaluate; it
                    # is named, never handed to `conforms` to crash the census
                    if not isinstance(val, dict):
                        return {"malformed": True,
                                "not_a_dict": type(val).__name__}
                    return val
    return None


def conforms(decl: Optional[dict]) -> List[str]:
    """Why a declaration falls short, or [] when it conforms."""
    if decl is None:
        return ["no R24 declaration"]
    if decl.get("malformed"):
        return ["R24 is not a literal"]
    why = []
    if not decl.get("red"):
        why.append("no RED plant declared")
    if not decl.get("green"):
        why.append("no GREEN twin declared")
    if not str(decl.get("same_path", "")).strip():
        why.append("the shared path of plant and twin is not stated")
    # F236 / CL-1012: a malformed seeds field is NAMED, never a crash (governance/r24_seeds)
    from adaptive_apex.governance import r24_seeds as RS
    _fx, _fr, bad = RS.seeds_of(decl)
    why.extend(bad)
    seeds = decl.get("seeds") if isinstance(decl.get("seeds"), dict) else {}
    if not bad and not seeds.get("fixed"):
        why.append("no fixed seed (no ratchet)")
    if not bad and not seeds.get("fresh"):
        why.append("no fresh seed")
    return why


def survey(repo: str = REPO) -> Dict[str, object]:
    from adaptive_apex.governance import r24_seeds as RS
    gates: Dict[str, dict] = {}
    sdir = os.path.join(repo, "scripts")
    for name in sorted(os.listdir(sdir)):
        if not (name.startswith("mc_") and name.endswith(".py")):
            continue
        decl = read_r24(os.path.join(sdir, name))
        why = conforms(decl)
        gates[name] = {
            "health_track": name in HEALTH_GATES,
            "conforms": not why, "why_not": why,
            "red": len(decl.get("red", [])) if decl and not decl.get("malformed") else 0,
            "green": len(decl.get("green", [])) if decl and not decl.get("malformed") else 0,
            # F236 / CL-1012: the integer seeds, or a seedless replay's stated reason as ONE entry, never characters
            "fixed_seeds": RS.fixed_declared(decl) if decl and not decl.get("malformed") else [],
            # F236 / CL-1004: the run days on which the fresh seed equals a fixed one
            "collision_days": RS.collision_days(decl) if decl and not decl.get("malformed") else [],
        }
    from adaptive_apex.health.benchmark import CLASSES, TWINNED
    classes = {k: {"twinned": k in TWINNED, "name": v[0]} for k, v in sorted(CLASSES.items())}
    health = {k: v for k, v in gates.items() if v["health_track"]}
    other = {k: v for k, v in gates.items() if not v["health_track"]}
    notes = survey_notes(repo)
    return {
        "gates": gates,
        "benchmark_classes": classes,
        "notes": notes,
        "tally": {
            "notes": len(notes),
            "notes_conforming": sum(1 for v in notes.values() if v["conforms"]),
            "notes_four_step_in_progress": sum(1 for v in notes.values() if v.get("four_step")),
            "notes_empty_leg_admitted": sum(1 for v in notes.values() if v.get("declared") == "empty graded leg"),
            "notes_after_cutover": sum(1 for v in notes.values() if v.get("after_cutover")),
            "notes_simulation_leg_declared": sum(1 for v in notes.values() if v.get("leg_kind") == "simulation"),
            "notes_planted_leg": sum(1 for v in notes.values() if v.get("leg_kind") == "planted"),
            "notes_word_leg": len(word_leg_notes(notes)),
            "health_gates": len(health),
            "health_conforming": sum(1 for v in health.values() if v["conforms"]),
            "other_gates": len(other),
            "other_conforming": sum(1 for v in other.values() if v["conforms"]),
            "classes": len(classes),
            "classes_twinned": sum(1 for v in classes.values() if v["twinned"]),
        },
    }


# ---- R-24 (c): a proposal's three legs -----------------------------------

_GRADE_ROW = re.compile(r"^\|\s*(A|B)\s*\|", re.M)
_MEASURED = re.compile(r"\b(measured|derived from data)\b", re.I)
_SIMULATION = re.compile(r"(scripts/mc_[a-z0-9_]+\.py|\b\d[\d,]*\s+worlds\b|\bsimulat(?:ion|ed)\b)", re.I)
_AGREEMENT = re.compile(r"^(\*\*)?Agreement(\*\*)?\s*[:—-]", re.M | re.I)


def note_legs(text: str) -> Dict[str, bool]:
    """Which of the three legs a research note carries, and the agreement
    line that says where they agree. Each leg is a different provenance
    class: a graded A/B source, a D measurement on our own stores, a
    simulation — three legs that share a source are one leg."""
    return {
        "graded_source": bool(_GRADE_ROW.search(text)),
        "own_measurement": bool(_MEASURED.search(text)),
        "simulation": bool(_SIMULATION.search(text)),
        "agreement_line": bool(_AGREEMENT.search(text)),
    }


def note_conforms(legs: Dict[str, bool]) -> List[str]:
    names = {"graded_source": "no graded (A/B) source row",
             "own_measurement": "no measurement on our own stores (measured / derived from data)",
             "simulation": "no simulation leg (an mc_ script or worlds)",
             "agreement_line": "no Agreement: line saying where the legs agree or disagree"}
    return [names[k] for k, v in legs.items() if not v]


#: F74 / CL-863 (session A6, 2026-11-19; a self-resolved PROVISIONAL under addendum 718): the ruled four-step
#: method lands one commit per step, so its step-1..3 note lacks legs by design until step 4. Such a note
#: DECLARES itself with this line and is admitted at landing, LISTED BY NAME (never hidden) wherever the
#: ratchet or the landing report reads it; it must conform by step 4, as the method already requires.
FOUR_STEP_LINE = "**Four-step: step k of 4**"
_FOUR_STEP = re.compile(r"^\*\*Four-step: step ([123]) of 4\*\*", re.M)


def four_step_step(text: str) -> Optional[int]:
    """The step (1-3) a note declares itself at, or None."""
    m = _FOUR_STEP.search(text or "")
    return int(m.group(1)) if m else None


# ---- F236 / CL-888: the simulation leg read from ONE DECLARED LINE, by path ----------------------------
# RATIFIED by Hussain, ledger 6d451fde ("the ones which are ready are ratified"): R-CL888-1 option (ii) and
# R-CL888-2 option (f), research/R-CL888-sim-leg-scope.md, gate scripts/mc_cl888_sim_leg_readers.py.
# THE GAP (R3): `_SIMULATION` admitted the leg on the note's WORDS -- a script path whether or not the file
# exists, a world count, or the word itself in a sentence saying none was run -- and the landing read only an
# ADDED note, so a four-step note, which gains its legs by later edits, was never read at all.
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: the leg is a FILE in the tree the commit lands (a gate with a
# conforming R24 literal, or a planted test named as a planted run and counted apart), read at EVERY landing
# that touches a note first committed after the build, and the refusal quotes the exact line to write.
# The notes before the build keep their reading (the pin of 72 does not move); those whose leg stands on
# words only are LISTED BY NAME (`word_leg_notes`) and pinned as a count that may only fall.

SIM_LINE_FORM = "**Simulation leg:** scripts/mc_<name>.py"
PLANT_LINE_FORM = "**Simulation leg (planted run):** tests/test_<name>.py"
_SIM_LINE = re.compile(r"^\*\*Simulation leg:\*\*(.*)$", re.M)
_PLANT_LINE = re.compile(r"^\*\*Simulation leg \(planted run\):\*\*(.*)$", re.M)
_LEG_PATH = re.compile(r"(scripts/mc_[A-Za-z0-9_]+\.py|tests/test_[A-Za-z0-9_]+\.py)")
_GATE_PATH = re.compile(r"scripts/mc_[A-Za-z0-9_]+\.py")
#: The build's record of which notes came BEFORE it: written once, never rewritten (artifacts/ is
#: append-only). A note not named there was first committed after the build.
CUTOVER_REL = "artifacts/r24_sim_leg_cutover.json"


def cutover_of_text(text: Optional[str]) -> Optional[frozenset]:
    """The note names the cutover record lists, or None when there is no readable record (the reading is
    then what it was before the build: no note is read by its declared line)."""
    if not text:
        return None
    try:
        names = json.loads(text).get("notes_before")
    except (ValueError, AttributeError):
        return None
    return frozenset(names) if isinstance(names, list) else None


def load_cutover(repo: str = REPO) -> Optional[frozenset]:
    p = os.path.join(repo, *CUTOVER_REL.split("/"))
    try:
        return cutover_of_text(open(p, encoding="utf-8").read())
    except OSError:
        return None


def disk_reader(repo: str = REPO):
    """read(path) -> the file's text under `repo`, or None."""
    def read(rel: str) -> Optional[str]:
        try:
            return open(os.path.join(repo, *rel.split("/")), encoding="utf-8", errors="replace").read()
        except OSError:
            return None
    return read


def declared_leg(text: str, read) -> tuple:
    """(kind, why): kind is "simulation" or "planted" when the note declares a leg that holds in the tree
    `read` reads, else None with the reason. Only the FIRST path on a declared line counts."""
    reasons = []
    for rest in _SIM_LINE.findall(text or ""):
        m = _LEG_PATH.search(rest)
        if not m:
            reasons.append("its **Simulation leg:** line names no file")
        elif not m.group(1).startswith("scripts/"):
            reasons.append(f"its **Simulation leg:** line names {m.group(1)}, a test: a planted run is declared "
                           f"on its own line, {PLANT_LINE_FORM}")
        else:
            src = read(m.group(1))
            if src is None:
                reasons.append(f"its **Simulation leg:** line names {m.group(1)}, which does not exist in the "
                               f"tree this commit lands")
            elif conforms(r24_of_text(src)):
                reasons.append(f"its gate {m.group(1)} carries no conforming R24 literal "
                               f"({'; '.join(conforms(r24_of_text(src)))})")
            else:
                return "simulation", ""
    for rest in _PLANT_LINE.findall(text or ""):
        m = _LEG_PATH.search(rest)
        if not m:
            reasons.append("its planted-run line names no file")
        elif not m.group(1).startswith("tests/"):
            reasons.append(f"its planted-run line names {m.group(1)}, a gate: a simulation is declared on "
                           f"{SIM_LINE_FORM}")
        elif read(m.group(1)) is None:
            reasons.append(f"its planted-run line names {m.group(1)}, which does not exist in the tree this "
                           f"commit lands")
        else:
            return "planted", ""
    return None, (reasons[0] if reasons else "no declared simulation leg")


def _sim_why(why: str) -> str:
    return (f"no simulation leg: {why}. Declare it on one line, by path: {SIM_LINE_FORM} (a gate with an R24 "
            f"literal), or, where no figure moves, {PLANT_LINE_FORM} (counted apart; CL-888)")


def note_findings(name: str, text: str, read, before: Optional[frozenset]) -> tuple:
    """(why_not, leg_kind, after_cutover) for one research note. A note the cutover record does not list is
    read by its declared line; every other note keeps the word reading."""
    after = before is not None and name not in before
    legs = note_legs(text)
    if not after:
        return note_conforms(legs), None, False
    kind, why = declared_leg(text, read)
    legs["simulation"] = kind is not None
    if name not in GRADED_LEG_BEFORE:                                       # F236 / CL-1518
        legs["graded_source"] = bool(graded_rows(text)[0])
    out = [w if not w.startswith("no simulation leg") else _sim_why(why) for w in note_conforms(legs)]
    return out, kind, True


# ---- F236 / CL-1518 and CL-1551: a graded leg is a source READ IN FULL, and a declared exception ENDS --------
# PROVISIONAL (R-CL1518-1, self-resolved under addendum 718, routed to amos-assistant). Four steps:
# research/R-CL1518-graded-leg-full-text.md (gate scripts/mc_cl1518_graded_leg.py).
# THE GAP (R3): `_GRADE_ROW` admitted the graded leg on an A/B row's PRESENCE, so a row recording that its
# source was NOT read (addendum 1833's NOT USED) certified research that did not happen -- 5 notes stood on
# such rows alone. And a declared landing exception (CL-863's four-step line) had no end and no reader:
# 24 of 56 declaring notes missing a leg were over 14 days old (CL-1551).
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: an honestly empty leg lands only beside the source it awaits; the old notes are listed by name; and
# every declared exception, four-step or empty-leg, is aged by `declared_exceptions`, which the nightly reads
# (`adaptive_apex/health/declared_exceptions.py`, HC.research.declared_exceptions, SHADOW).

#: refetch_record's ruled vocabulary (NOT USED; UNREAD = UNFETCHABLE, SUMMARY-ONLY) plus the two forms measured
#: in use over 953 notes (derived from data: research/data/R-CL1518/measure_rows.json).
UNREAD_WORDS = ("NOT USED", "UNFETCHABLE", "SUMMARY-ONLY", "abstract only", "paywalled")
_UNREAD = re.compile("|".join(re.escape(w) for w in UNREAD_WORDS), re.I)
_AB_ROW = re.compile(r"^\|\s*(A|B)\s*\|.*$", re.M)
EMPTY_LEG_LINE = "**Graded leg: none read in full**"
_EMPTY_LEG = re.compile(r"^\*\*Graded leg: none read in full\*\*", re.M)
#: Chosen a priori, PROVISIONAL (R-CL1518-1 (c)): about four weekly sittings for a literature ask to be met.
DECLARED_MAX_AGE_DAYS = 30


def graded_rows(text: str, name: Optional[str] = None, read=None) -> tuple:
    """(read_rows, unread_rows): the note's A/B table rows split by whether the row's own words say its source
    went unread. The re-fetch record is NOT read here: its UNFETCHABLE / SUMMARY-ONLY mean the CHECKER could not
    read a source (a PDF it cannot decode), not that the author did not, and refetch_record's ruled design lists
    such rows and never holds on them. Measured: reading it would strip the leg from 55 notes
    (research/R-CL1518-graded-leg-full-text.md section 7). `name` and `read` are accepted and unused."""
    rows = [m.group(0) for m in _AB_ROW.finditer(text or "")]
    return [r for r in rows if not _UNREAD.search(r)], [r for r in rows if _UNREAD.search(r)]


#: The notes first committed BEFORE this build whose graded leg stands only on rows saying the source went
#: unread (derived from data: research/data/R-CL1518/measure_rows.json, step 1). They keep the word reading,
#: are LISTED BY NAME (`survey_notes` flag `old_unread_only`), and this list may only shrink
#: (tests/test_cl1518_graded_leg.py). None is refused and none is retrofitted; a note leaves the list by a
#: dated addition of a source read in full.
GRADED_LEG_BEFORE = ("R-CL1007-1-negated-provisional-cue.md", "R-CL1044-1-e2-3-instrument-four-steps.md",
                     "R-CL1179-weekly-monthly-arms.md", "R-CL1458-router-two-records.md",
                     "R-CL616-7-deferred-ask-tracker.md")


def unread_only(text: str) -> bool:
    """The note has A/B rows and every one says its source went unread (the old notes listed by name)."""
    got, unread = graded_rows(text)
    return bool(unread) and not got


def empty_leg(text: str) -> Optional[bool]:
    """None when the note does not declare an empty graded leg; True when it does beside at least one unread
    A/B row (admitted); False when it declares one with no unread row beside it (refused, form quoted)."""
    if not _EMPTY_LEG.search(text or ""):          # a line of its own; the form quoted in prose is not one
        return None
    return bool(graded_rows(text)[1])


def declared_exceptions(entries, read, before: Optional[frozenset], run_on, max_age_days: int =
                        DECLARED_MAX_AGE_DAYS) -> List[dict]:
    """CL-1551: every note that declares a landing exception (a four-step step 1-3, or an empty graded leg)
    and still lacks a leg, with its age. `entries` is (name, text, first_commit_date); `run_on` is a parameter
    (S8). `stale` is True past `max_age_days`."""
    out = []
    for name, text, first in entries:
        k, e = four_step_step(text), empty_leg(text)
        if k is None and not e:
            continue
        why, _, _ = note_findings(name, text, read, before)
        if not why:
            continue
        age = (run_on - first).days if first else None
        out.append({"note": name, "kind": f"four-step {k}" if k else "empty graded leg", "age_days": age,
                    "stale": age is not None and age > max_age_days, "why_not": why})
    return out


def admitted_why(why: List[str], text: str, after: bool) -> List[str]:
    """F236 / CL-1518, CL-1566: a note's findings as the LANDING reads them. An empty graded leg declared beside
    an unread A/B row strips the graded finding; a declaration beside none adds the refusal with the form. The
    one copy of the rule: `landing_reasons` refuses on it and `survey_notes` / `against_pin` count by it, so the
    landing and the ratchet cannot disagree about a note (CL-1566: they did, 73 <= 72)."""
    e = empty_leg(text) if after else None
    if e:
        return [w for w in why if not w.startswith("no graded")]
    if e is False:
        return why + [f"its {EMPTY_LEG_LINE} line stands beside no unread A/B row: keep the row of the source "
                      f"it awaits, marked NOT USED, with its citation (addendum 1833)"]
    return why


def declared_exception(why: List[str], text: str, after: bool) -> Optional[str]:
    """F236 / CL-1566: the landing exception a NONCONFORMING note is admitted under -- 'four-step k' or 'empty
    graded leg' -- or None (it conforms, or the landing would refuse it). Such a note is counted apart from the
    ratchet's pin and LISTED by name, never hidden; `declared_exceptions` ages it (CL-1551)."""
    if not why:
        return None
    k = four_step_step(text)
    if k is not None:
        return f"four-step {k}"
    return "empty graded leg" if not admitted_why(why, text, after) else None


def landing_reasons(heads: Dict[str, Optional[str]], texts: Dict[str, Optional[str]], read=None) -> List[str]:
    """F74 / CL-863: the refusal at landing. A commit that ADDS a `research/R-*.md` lacking an R-24 (c) leg is
    refused, with the missing legs and the rule. A note HEAD already carries is never refused here (the ratchet
    reads it), and a note declaring a four-step step 1-3 is admitted (and listed by the ratchet).
    F236 / CL-888: `read(path)` reads the tree the commit LANDS (its own files first). Where that tree carries
    the cutover record, a note it does not list is read by its declared line, and at EVERY commit that touches
    it, not only the one that adds it."""
    out = []
    land = (lambda p: texts[p] if p in texts else read(p)) if read else None
    before = cutover_of_text(land(CUTOVER_REL)) if land else None
    for path, text in sorted(texts.items()):
        name = path.replace("\\", "/")
        if not (name.startswith("research/R-") and name.endswith(".md") and name.count("/") == 1):
            continue
        if text is None:
            continue
        why, _, after = note_findings(name.split("/", 1)[1], text, land, before)
        if heads.get(path) is not None and not after:
            continue
        why = admitted_why(why, text, after)                                # F236 / CL-1518, CL-1566
        if why and four_step_step(text) is None:
            what = ("a NEW research note" if heads.get(path) is None else
                    "a research note first committed after the CL-888 build, changed by this commit,")
            out.append(f"{path}: {what} that R-24 (c) does not admit ({'; '.join(why)}). Add the "
                       f"missing leg(s), or, if this is a four-step note before its step 4, declare it with a "
                       f"line reading exactly {FOUR_STEP_LINE} (k = 1, 2 or 3): it is then admitted and LISTED by "
                       f"name until it conforms, which the four-step method requires by step 4 (CL-863). A graded "
                       f"leg whose sources could not be read in full is declared with {EMPTY_LEG_LINE} beside "
                       f"their NOT USED rows (CL-1518)")
    return out


def seed_landing_reasons(heads: Dict[str, Optional[str]], texts: Dict[str, Optional[str]], commit_day) -> List[str]:
    """F236 / CL-1524, PROVISIONAL R-CL1524-1 (A13's four-step note research/R-CL1524-fresh-collapsed-four-steps.md,
    READY; gate scripts/mc_cl1524_collision_guard.py, 7 of 7 post-12-01 collisions caught at writing, 0 false
    refusals). A NEW or CHANGED `scripts/mc_*.py` R24 declaration whose fresh seed equals a fixed seed on a run
    day ON OR AFTER `commit_day` is refused, naming the days, while its author is still in the session. An
    unchanged declaration is never read here: the declarations at the build are grandfathered (the cutover),
    and a collision day before the commit day can only be a replay, which the run-time `fresh_collapsed`
    record (CL-1004) keeps. It changes no verdict and adds no number. `commit_day` is a parameter (S8)."""
    from adaptive_apex.governance import r24_seeds as RS
    day = str(commit_day)[:10]
    out = []
    for path, text in sorted(texts.items()):
        name = path.replace("\\", "/")
        if text is None or not (name.startswith("scripts/mc_") and name.endswith(".py") and name.count("/") == 1):
            continue
        decl = RS.r24_of_source(text)
        if decl is None or decl == (RS.r24_of_source(heads.get(path) or "") if heads.get(path) else None):
            continue
        days = [d for d in RS.collision_days(decl) if d >= day]
        if days:
            out.append(f"{path}: its R24 fresh seed collapses into a fixed seed on {', '.join(days)} (on or after "
                       f"this commit's day {day}): the fresh leg would not run on those days (R-24, addendum 549). "
                       f"Pick fixed seeds that are no run day, or a fresh seed of another kind (CL-1524)")
    return out


_CITED_NOTE = re.compile(r"research/(R-[A-Za-z0-9_.\-]+\.md)")


def cited_note_findings(text: str, repo: str = REPO) -> Dict[str, List[str]]:
    """F74 / CL-322 step 3: the LANDING check. Every research note an addendum
    (or any text) cites by its `research/R-...md` path, with the legs it lacks.

    The ratchet in `tests/test_r24_proposal_legs.py` counts nonconforming
    notes AFTER they land, so a new note that lacks a leg is seen only as the
    count moving, by whichever close runs next. This names the note at drill
    step 19, in the act that cites it, so its author can add the leg (or say
    why it has none) before the commit. It REPORTS and refuses nothing: what
    R-24 (c) binds is a ruling's to scope (`research/R-CL322-scope-results.md`),
    not this function's. A cited note that does not exist is reported as such.
    """
    out: Dict[str, List[str]] = {}
    for name in sorted(set(_CITED_NOTE.findall(text or ""))):
        p = os.path.join(repo, "research", name)
        if not os.path.isfile(p):
            out[name] = ["cited but not found under research/"]
            continue
        why, _, _ = note_findings(name, open(p, encoding="utf-8", errors="replace").read(),
                                  disk_reader(repo), load_cutover(repo))      # F236 / CL-888
        if why:
            out[name] = why
    return out


def survey_notes(repo: str = REPO) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    rdir = os.path.join(repo, "research")
    if not os.path.isdir(rdir):
        return out
    read, before = disk_reader(repo), load_cutover(repo)
    for name in sorted(os.listdir(rdir)):
        if name.startswith("R-") and name.endswith(".md"):
            text = open(os.path.join(rdir, name), encoding="utf-8", errors="replace").read()
            legs = note_legs(text)
            why, kind, after = note_findings(name, text, read, before)          # F236 / CL-888
            if kind is None and not after:
                kind = declared_leg(text, read)[0]
            words_only = (not after and not why and kind is None
                          and not any(read(g) is not None for g in set(_GATE_PATH.findall(text))))
            out[name] = {"legs": legs, "conforms": not why, "why_not": why,
                         "four_step": four_step_step(text) if why else None,
                         "after_cutover": after, "leg_kind": kind, "word_leg": words_only,
                         # F236 / CL-1518: an old note standing on unread rows alone, listed by name, and an
                         # admitted empty graded leg
                         "old_unread_only": name in GRADED_LEG_BEFORE and unread_only(text),
                         "empty_leg": bool(after and empty_leg(text)),
                         # F236 / CL-1566: the landing exception it is admitted under, by the landing's own rule
                         "declared": declared_exception(why, text, after)}
    return out


def against_pin(notes: Dict[str, dict]) -> tuple:
    """F236 / CL-1566: (count, names, declared) -- the nonconforming notes the ratchet's pin binds, and the
    declared landing exceptions counted APART, {name: kind}, listed and never hidden. Read by
    `tests/test_r24_proposal_legs.py`; the admission is `declared_exception`'s, the landing's own rule."""
    declared = {k: v["declared"] for k, v in notes.items() if not v["conforms"] and v.get("declared")}
    names = sorted(k for k, v in notes.items() if not v["conforms"] and k not in declared)
    return len(names), names, declared


def word_leg_notes(notes: Dict[str, dict]) -> List[str]:
    """F236 / CL-888: the notes from before the build whose simulation leg stands on WORDS only: they conform by
    the word reading, name no gate that exists, and declare no leg. LISTED BY NAME and pinned as a count that
    may only fall (`tests/test_r24_proposal_legs.py`); a note leaves the list by a dated addition of the
    declared line pointing at what it already ran. None is refused and none is retrofitted."""
    return sorted(k for k, v in notes.items() if v.get("word_leg"))


def ratchet_path(repo: str = REPO) -> str:
    """The governing ratchet: the newest dated record, else the frozen one."""
    d = os.path.join(repo, RATCHET_DIR)
    dated = sorted(n for n in os.listdir(d) if n.endswith(".json")) if os.path.isdir(d) else []
    return os.path.join(d, dated[-1]) if dated else os.path.join(repo, RATCHET)


def load_ratchet(repo: str = REPO) -> Optional[dict]:
    p = ratchet_path(repo)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def regressions(recorded: Optional[dict], current: dict) -> List[str]:
    """What fell against the recorded ratchet."""
    if not recorded:
        return []
    out = []
    for name, rec in recorded.get("gates", {}).items():
        cur = current["gates"].get(name)
        if cur is None:
            out.append(f"{name}: gate recorded on the ratchet is gone")
            continue
        if rec.get("conforms") and not cur["conforms"]:
            out.append(f"{name}: was conforming, now {cur['why_not']}")
        if cur["red"] < rec.get("red", 0):
            out.append(f"{name}: RED plants {rec['red']} -> {cur['red']}")
        if cur["green"] < rec.get("green", 0):
            out.append(f"{name}: GREEN twins {rec['green']} -> {cur['green']}")
        lost = set(rec.get("fixed_seeds", [])) - set(cur["fixed_seeds"])
        if lost:
            out.append(f"{name}: fixed seed(s) dropped: {sorted(lost)}")
    for name, rec in recorded.get("notes", {}).items():
        cur = current.get("notes", {}).get(name)
        if cur is not None and rec.get("conforms") and not cur["conforms"]:
            out.append(f"research note {name}: was conforming, now {cur['why_not']}")
    rt, ct = recorded.get("tally", {}), current["tally"]
    if ct.get("notes_conforming", 0) < rt.get("notes_conforming", 0):
        out.append(f"research notes conforming {rt['notes_conforming']} -> {ct['notes_conforming']}")
    if ct["health_conforming"] < rt.get("health_conforming", 0):
        out.append(f"health gates conforming {rt['health_conforming']} -> {ct['health_conforming']}")
    if ct["classes_twinned"] < rt.get("classes_twinned", 0):
        out.append(f"benchmark classes twinned {rt['classes_twinned']} -> {ct['classes_twinned']}")
    for k, rec in recorded.get("benchmark_classes", {}).items():
        if rec.get("twinned") and not current["benchmark_classes"].get(k, {}).get("twinned"):
            out.append(f"benchmark class {k} lost its twin")
    return out


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--on", default=None, help="the dated record's name (default: today)")
    args = ap.parse_args()
    cur = survey()
    t = cur["tally"]
    print(f"R-24 CONFORMANCE — health gates {t['health_conforming']}/{t['health_gates']} two-way; "
          f"other tracks {t['other_conforming']}/{t['other_gates']}; benchmark classes twinned "
          f"{t['classes_twinned']}/{t['classes']}; research notes with three legs + agreement "
          f"{t['notes_conforming']}/{t['notes']}")
    for name, v in cur["notes"].items():
        print(f"  {'OK ' if v['conforms'] else 'NO '} {name:40}" + ("" if v["conforms"] else f"  <- {'; '.join(v['why_not'])}"))
    # F236 / CL-888: a planted leg is counted apart, and the notes standing on words are named
    print(f"  simulation leg declared {t['notes_simulation_leg_declared']}; planted run {t['notes_planted_leg']} "
          f"(counted apart); notes after the CL-888 cutover {t['notes_after_cutover']}")
    print(f"  notes before the cutover whose simulation leg stands on WORDS only ({t['notes_word_leg']}):")
    for name in word_leg_notes(cur["notes"]):
        print(f"    {name}")
    for name, v in cur["gates"].items():
        if v["health_track"]:
            print(f"  {'OK ' if v['conforms'] else 'NO '} {name:36} red={v['red']} green={v['green']} "
                  f"fixed={v['fixed_seeds']}" + ("" if v["conforms"] else f"  <- {'; '.join(v['why_not'])}"))
    regs = regressions(load_ratchet(), cur)
    for r in regs:
        print("  REGRESSION:", r)
    if args.write:
        # THE ONE CLOCK READ, at the edge: the record's NAME, never a verdict.
        import datetime as _dt
        sys.path.insert(0, REPO)
        from adaptive_apex.governance import gate_report
        on = args.on or _dt.date.today().isoformat()
        for k in range(1, 100):
            rel = os.path.join(RATCHET_DIR, f"{on}-{k:02d}.json")    # sorts by day, then by order
            try:
                gate_report.write_report(cur, "r24_ratchet.json", record=os.path.join(REPO, rel))
                break
            except gate_report.RecordExists:
                continue
        print("ratchet recorded:", rel)
    return 1 if regs else 0


if __name__ == "__main__":
    raise SystemExit(main())
