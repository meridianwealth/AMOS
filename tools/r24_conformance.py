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
        tree = ast.parse(open(path, encoding="utf-8").read())
    except (OSError, SyntaxError):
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
    seeds = decl.get("seeds") or {}
    if not seeds.get("fixed"):
        why.append("no fixed seed (no ratchet)")
    if not seeds.get("fresh"):
        why.append("no fresh seed")
    return why


def survey(repo: str = REPO) -> Dict[str, object]:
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
            "fixed_seeds": sorted((decl.get("seeds") or {}).get("fixed", [])) if decl and not decl.get("malformed") else [],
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


def landing_reasons(heads: Dict[str, Optional[str]], texts: Dict[str, Optional[str]]) -> List[str]:
    """F74 / CL-863: the refusal at landing. A commit that ADDS a `research/R-*.md` lacking an R-24 (c) leg is
    refused, with the missing legs and the rule. A note HEAD already carries is never refused here (the ratchet
    reads it), and a note declaring a four-step step 1-3 is admitted (and listed by the ratchet)."""
    out = []
    for path, text in sorted(texts.items()):
        name = path.replace("\\", "/")
        if not (name.startswith("research/R-") and name.endswith(".md") and name.count("/") == 1):
            continue
        if text is None or heads.get(path) is not None:
            continue
        why = note_conforms(note_legs(text))
        if why and four_step_step(text) is None:
            out.append(f"{path}: a NEW research note that R-24 (c) does not admit ({'; '.join(why)}). Add the "
                       f"missing leg(s), or, if this is a four-step note before its step 4, declare it with a "
                       f"line reading exactly {FOUR_STEP_LINE} (k = 1, 2 or 3): it is then admitted and LISTED by "
                       f"name until it conforms, which the four-step method requires by step 4 (CL-863)")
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
        why = note_conforms(note_legs(
            open(p, encoding="utf-8", errors="replace").read()))
        if why:
            out[name] = why
    return out


def survey_notes(repo: str = REPO) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    rdir = os.path.join(repo, "research")
    if not os.path.isdir(rdir):
        return out
    for name in sorted(os.listdir(rdir)):
        if name.startswith("R-") and name.endswith(".md"):
            text = open(os.path.join(rdir, name), encoding="utf-8", errors="replace").read()
            legs = note_legs(text)
            why = note_conforms(legs)
            out[name] = {"legs": legs, "conforms": not why, "why_not": why,
                         "four_step": four_step_step(text) if why else None}
    return out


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
