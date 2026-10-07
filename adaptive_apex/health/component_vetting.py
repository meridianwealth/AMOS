"""I56 HC-COMPONENT-VET — the components F17 cannot join are VETTED before any
is reported as unimplemented, and the line reports only what was vetted.

**THE GAP, NAMED BEFORE THE BUILD (R3) — CL-104.** `component_implementation`
(F17) prints nightly that 17 of 50 spec components have "NO implementing
module", from candidate links it calls "CANDIDATE links only … the vetting is
still owed" — and nothing ever vets them. Hand-vetted 2026-10-05 against the
code: of the 17, **13 are implemented by a module a running loop reaches, 3
are built and reached by nothing, and 1 is truly absent**. The line was right
about one in seventeen; a finding of that precision teaches its reader to skip
it, and the one true absence was hidden among the false ones.

**WHY A THIRD CHANNEL, AND WHY REACH.** F17's two channels are a store path
and a spec label quoted in prose; the traceability literature puts automated
requirement-to-code recovery at P≈0.73 / R≈0.89 at best (Antoniol et al. 2002,
A — identifier-based recovery has high recall, poor precision; the module's
own research note carries the figure). The missing channel is the one the
estate's own naming carries: modules are named for what they implement
(`research/pilot_test.py` for "Pilot test"). A NAME is not evidence on its own
(research/R-I38-design-absence.md B1: three of nine names lied), so a name
counts only when the module is REACHED by something that runs (I21's census).
**Contrary, applied:** Antoniol's own finding is that identifier vocabularies
drift and collide; the vetting therefore never turns a name match into
"implemented" without reach, never turns a missing match into "absent" unless
NO non-checker source anywhere mentions the component's own phrase, and
leaves everything in between UNVETTED — said, never guessed.

**THE GRADES (for each component F17 could not join):**
  IMPLEMENTED      a REACHED module whose file stem, or whose head docstring,
                   carries the component's ANCHOR (its first two significant
                   label words — length ≥ 4, a priori).
  BUILT_UNREACHED  only UNREACHED modules carry the anchor — built and wired
                   to nothing (benchmark K03's shape).
  ABSENT           no non-checker source file (adaptive_apex/, scripts/;
                   excluding health/, reporting/, design sims and mc_ gates,
                   which DISCUSS components rather than implement them)
                   contains the component's full label phrase or its anchor.
  UNVETTED         anything else — reported as unvetted, never as absent.

**WHAT IT RAISES.** `HC.components.vetted`: AMBER naming every ABSENT and
BUILT_UNREACHED component (the true findings, which persist into work orders
and the fix loop like any other), GREEN when none; the detail carries the
counts by grade and the UNVETTED list. The report line replaces "17 have NO
implementing module" with the vetted counts beside it.

**MEASURED BEFORE BUILD (the hindsight guard):** the rule was graded on the 17
it was built for AND on the 33 components F17 already joined, which it never
saw — see tests/test_component_vetting.py and research note §4.

DETERMINISM: a function of the source tree, the reach census and COMPONENTS.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.components.vetted"
COMPONENT = (50, "Harness itself")
GRADES = ("IMPLEMENTED", "BUILT_UNREACHED", "ABSENT", "UNVETTED")
_EXCLUDE_PARTS = ("/health/", "/reporting/", "/governance/", "/design_sims/", "__pycache__")   # these DISCUSS components (checks, pages, registers, sims) rather than implement them
HEAD_LINES = 40         # a module's head docstring, a priori


def first_part(label: str) -> str:
    """A component label is a LIST of parts ("Frontier, fabric ledger, return
    router"; "Scorecard & forward lanes") with optional qualifiers ("Spawn
    (single-first)"); modules are named after a part, usually the first. The
    qualifier is dropped and the first part kept."""
    no_paren = re.sub(r"\([^)]*\)", " ", label)
    return re.split(r"[,&]", no_paren)[0].strip()


def anchor(label: str) -> List[str]:
    """The first part's significant words (length >= 4, a priori), at most two."""
    words = [w for w in re.split(r"[^a-z0-9]+", first_part(label).lower()) if len(w) >= 4]
    return words[:2]


def _phrase_re(label: str):
    words = [w for w in re.split(r"[^a-z0-9]+", label.lower()) if w]
    return re.compile(r"[\s_\-]*".join(map(re.escape, words)), re.I) if words else None


def _sources(root: str) -> List[str]:
    out = []
    for base in ("adaptive_apex", "scripts"):
        for dp, _dn, fns in os.walk(os.path.join(root, base)):
            for fn in fns:
                if not fn.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(dp, fn), root).replace("\\", "/")
                if any(x in "/" + rel for x in _EXCLUDE_PARTS) or os.path.basename(rel).startswith("mc_"):
                    continue
                out.append(rel)
    return sorted(out)


def _head(root: str, rel: str) -> str:
    """The module's DOCSTRING, nothing else — a module states what it is
    there. The first form read the first 40 lines and a passing comment ("a
    quantum widget, someday") counted as an implementation (found by the
    planted test, 2026-10-05). The docstring's first HEAD_LINES lines only."""
    import ast
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
        doc = ast.get_docstring(ast.parse(src)) or ""
    except (OSError, SyntaxError, ValueError):
        return ""
    return "\n".join(doc.splitlines()[:HEAD_LINES]).lower()


def _text(root: str, rel: str) -> str:
    try:
        return open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def _carrier_sources(root: str, cross_cutting: bool) -> List[str]:
    """Implementation candidates. For a CROSS-CUTTING component the harness IS
    the implementation (F17's own observer rule, per loop and not global — it
    wrongly emptied components 48-50 when applied globally), so health/ and
    reporting/ count there and nowhere else."""
    out = []
    for dp, _dn, fns in os.walk(os.path.join(root, "adaptive_apex")):
        for fn in fns:
            if not fn.endswith(".py") or fn == "__init__.py":
                continue
            rel = os.path.relpath(os.path.join(dp, fn), root).replace("\\", "/")
            if "__pycache__" in rel or "/design_sims/" in rel:
                continue
            if not cross_cutting and any(x in "/" + rel for x in ("/health/", "/reporting/", "/governance/")):
                continue
            out.append(rel)
    return sorted(out)


class _NotReached:
    """Membership = "not positively reached" under a `reach.ReachView`."""

    def __init__(self, view):
        self.view = view

    def __contains__(self, rel: str) -> bool:
        return self.view.state(rel) != "reached"


def vet_one(label: str, root: str, sources: List[str], unreached: set,
            cross_cutting: bool = False) -> Tuple[str, List[str]]:
    """(grade, evidence modules) for one component label.

    STRONG evidence: a file stem carrying EVERY anchor word, or a head
    docstring carrying the anchor as a PHRASE (its words adjacent, one compound
    qualifier allowed between them — "pessimistic-fill paper engine").
    WEAK evidence: a file stem carrying only the anchor's first word.
    The asymmetry, stated: IMPLEMENTED needs a STRONG carrier that is reached;
    BUILT_UNREACHED needs STRONG carriers, all unreached, and no reached WEAK
    one; weak evidence alone supports nothing either way — UNVETTED. A false
    "implemented" hides an absence; a false "unwired" is CL-104's noise again.
    """
    anc = anchor(label)
    if not anc:
        return "UNVETTED", []
    sep = r"(?:[\s_\-]+\w+)?[\s_\-]+"
    anchor_phrase = re.compile(r"\b" + sep.join(map(re.escape, anc)), re.I) if len(anc) >= 2 else None
    strong, weak = [], []
    for rel in _carrier_sources(root, cross_cutting):
        stem = os.path.basename(rel)[:-3].lower()
        if all(re.search(r"(^|_)" + re.escape(w), stem) for w in anc):
            strong.append(rel)
        elif anchor_phrase is not None and anchor_phrase.search(_head(root, rel)):
            strong.append(rel)
        elif re.search(r"(^|_)" + re.escape(anc[0]), stem):
            weak.append(rel)
    strong_reached = [m for m in strong if m not in unreached]
    weak_reached = [m for m in weak if m not in unreached]
    if strong_reached:
        return "IMPLEMENTED", strong_reached[:4]
    if strong and not weak_reached:
        return "BUILT_UNREACHED", strong[:4]
    if strong or weak:
        return "UNVETTED", (strong + weak)[:4]
    phrase = _phrase_re(first_part(label))
    for rel in sources:
        t = _text(root, rel)
        if (phrase and phrase.search(t)) or all(re.search(r"\b" + re.escape(w), t, re.I) for w in anc):
            return "UNVETTED", [rel]
    return "ABSENT", []


def vet(root: str = ".", components: Optional[List[Tuple[int, str, str]]] = None) -> Dict[str, object]:
    """Vet the components F17 could not join (or the ones given)."""
    if components is None:
        from .component_implementation import project
        components = [tuple(x) for x in project(root)["unimplemented_named"]]
    try:
        reach = json.load(open(os.path.join(root, "data", "health", "reach.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {"measured": False, "why": "no reach census — the vetting needs REACH, never a name alone"}
    # F30 (CL-129): read the census through the verified view, so a carrier
    # the census never listed as reached is never counted reached by its
    # absence from the unreached list (a module born after the census, or a
    # script the census does not survey). `vet_one` asks only `m in unreached`.
    from .reach import verified_reach
    view = verified_reach(root, reach)
    unreached = _NotReached(view)
    sources = _sources(root)
    rows = []
    for no, label, loop in components:
        grade, ev = vet_one(label, root, sources, unreached,
                            cross_cutting=str(loop).upper().startswith("CROSS"))
        rows.append({"no": no, "label": label, "loop": loop, "grade": grade, "evidence": ev})
    by = {g: [r for r in rows if r["grade"] == g] for g in GRADES}
    return {"measured": True, "candidates": len(rows), "rows": rows,
            "counts": {g: len(v) for g, v in by.items()}}


def vetting_receipt(run_on: str, root: str = ".", shadow: bool = False) -> Tuple[CheckReceipt, dict]:
    got = vet(root)
    note = "component_implementation.project() candidates; data/health/reach.json; adaptive_apex/ + scripts/ source"
    if not got.get("measured"):
        rec = CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                           component_label=COMPONENT[1], question_id=QUESTION, outcome="SKIPPED",
                           seed=None, inputs_note=note, detail="UNMEASURED — " + got["why"])
        return rec, got
    c = got["counts"]
    real = [r for r in got["rows"] if r["grade"] in ("ABSENT", "BUILT_UNREACHED")]
    unv = [r for r in got["rows"] if r["grade"] == "UNVETTED"]
    counts = (f"of {got['candidates']} components F17 could not join: IMPLEMENTED {c['IMPLEMENTED']}, "
              f"BUILT_UNREACHED {c['BUILT_UNREACHED']}, ABSENT {c['ABSENT']}, UNVETTED {c['UNVETTED']}")
    named = "; ".join(f"{r['no']} {r['label']} {r['grade']}"
                      + (f" ({', '.join(r['evidence'][:2])})" if r["evidence"] else "") for r in real)
    outcome = "AMBER" if real else "GREEN"
    detail = ((f"{len(real)} component(s) vetted as truly unimplemented or wired to nothing: {named} || "
               if real else "no component vetted as absent or unwired || ")
              + counts + (f" || UNVETTED (said, not guessed): {', '.join(str(r['no']) for r in unv)}" if unv else ""))
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it "
                                      "would read AMBER: " + detail)
    rec = CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                       component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome, seed=None,
                       inputs_note=note, detail=detail)
    return rec, got


def report_line(got: dict) -> str:
    if not got.get("measured"):
        return "COMPONENT VETTING (I56): not graded — " + got.get("why", "")
    c = got["counts"]
    real = [f"{r['no']} {r['label']}" for r in got["rows"] if r["grade"] in ("ABSENT", "BUILT_UNREACHED")]
    return (f"COMPONENT VETTING (I56): F17's {got['candidates']} candidate-unimplemented components VETTED — "
            f"implemented {c['IMPLEMENTED']}, built-but-unreached {c['BUILT_UNREACHED']}, absent {c['ABSENT']}, "
            f"unvetted {c['UNVETTED']}" + (f"; the real ones: {'; '.join(real)}" if real else ""))
