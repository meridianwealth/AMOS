"""F17 — which module implements which of the fifty spec components, and
which components are implemented by NOTHING.

Charter build order addendum 44 (2026-09-30). Research:
charter ``research/R-F17-component-implementation.md``.

THE ROW, AND WHY ITS PREMISE IS REFUTED (R3: where a build does not move the
verdict, that is the finding). F17 asked for "a module <-> spec-component map
(the fifty component receipts cannot count as a coverage ladder until
``COMPONENTS`` names implementation refs)". Two derivable channels were built
and MEASURED before anything was designed, and both are far weaker than the
row supposed. **Every figure in this docstring was measured on 2026-09-30
against the tree of that day** — they are a record of what the break-test
found, not a claim about today; re-run ``project()`` for today's.

  * STORE  a component's own record, ``monitors.WIRINGS[no].artifact``, and
           every module whose path literals name it. Reaches 13 of 50
           components and 15 of 417 non-observer modules. Its worst module
           before the observer rule was ``health/monitors.py`` at 41 of 50
           components - because that module is the CHECKER, and naming a
           store is reading it, not implementing it.
  * LABEL  the component's canonical spec label cited in a module's text
           (``spec_requirements``'s PRESENT grade, which that module's own
           docstring calls "a weak grade and says so"). Reaches 19 of 50.

Together they reach 32 of 50, and the precision probe is the finding: of the
**6 components reached by BOTH channels only 2 share a single module**. The
four that disagree disagree instructively - for component 3 the label channel
names ``prospecting/pre_screener.py`` and the store channel names two modules
that merely write ``screen_buckets.json``.

**So a derived map is NOT fit to be published as a fact, and a hand-declared
one is what ``spec_requirements`` already ruled against in its own words -
"derive-never-hand-maintain (H35a's rule)".** The traceability literature
agrees from the other side: automated requirements-to-code link recovery does
not reach precision sufficient for full automation (best recent figures on a
real industrial specification, P~=0.73 / R~=0.89, against 2 of 6 here), and a
hand-maintained matrix is the artefact measured to decay. Both are cited in
the research note.

THE DEEPER REASON, and it is architectural rather than a gap to fill: a
component is graded from its **record**. ``WIRINGS`` maps each component to
the store its receipt is judged against, and a store is written by a handful
of modules. The other ~400 parts are invisible to component grading **by
construction, not by omission**, so the fifty component receipts can never be
a PART-coverage ladder however the map is built.

WHAT THIS MECHANISM DOES INSTEAD, AND WHAT IT DOES THAT NO CHECK REQUIRES.
It publishes the candidate links WITH their channel, their strength and their
DISAGREEMENTS - the literature's own answer, candidate generation with the
vetting still owed - and it names the omissions in both directions, which is
the thing the estate cannot state today:

  * ``unimplemented``  components no module can be joined to by either
        channel - **18 of 50** on the day this was built, by name. Today all
        fifty carry a graded receipt every night, so the report reads "fifty
        components, all graded" while a component implemented by nothing would
        still be graded (SKIPPED or AMBER off an empty store) rather than
        reported as unimplemented.
  * ``unnamed_parts``  census modules no component names - 421 of 496.

That asymmetry is exactly the limitation the structural-traceability
proposals state they cannot close ("if a developer implements a requirement
without adding a trace reference, the system cannot detect the omission").
This estate CAN close it, because it has a census of its own parts.

NOTHING HERE GRADES A LINK AS TRUE. Every per-component word begins
``CANDIDATE_``, and the measured agreement between the two channels is
carried on the output beside the links, as its own provenance (R1).

GUARDS, each earned:
  * MIRROR - this module and its own test name the component labels in their
    text, so the LABEL channel would name them for every component they
    discuss. They are excluded by resolved path and the exclusion is counted
    on the output, never silently applied.
  * OBSERVER, PER LOOP AND NOT GLOBAL - a ``health/`` or ``reporting/``
    module reading a component's store is observing it. But for a
    CROSS-CUTTING component the harness IS the implementation, so the same
    module is an implementer there. Measured: the global rule wrongly emptied
    components 48, 49 and 50, which the per-loop rule fills from
    ``health/ledger.py`` and its neighbours.
  * SOURCE, NOT DISK - the store channel keys on the path literal in the
    SOURCE, never on the store existing on disk. A module implementing a
    component whose store has never been written must still be found.
  * NO EXCLUSIVITY - ten stores serve two to four components each
    (``fabric_ledger.jsonl`` serves 4, 5, 15 and 16), so a store-channel link
    is never an ownership claim; the share count travels with it.
  * SILENT PASS - an empty derivation REFUSES to report.
  * DETERMINISM - no clock is read and no randomness is used; the result is a
    function of the source tree and ``COMPONENTS`` alone.
"""
from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Set, Tuple

from adaptive_apex.health.question_bank import COMPONENTS

#: Packages that OBSERVE rather than implement — the convention
#: ``loop_stages`` already states ("Reads by reporting and health modules
#: inside a closure are OBSERVATION, not learning, and are listed apart").
OBSERVER_PREFIXES: Tuple[str, ...] = ("adaptive_apex/health/",
                                      "adaptive_apex/reporting/")
#: The loop for which the harness is the implementation, not the observer.
CROSS_CUTTING = "CROSS-CUTTING"
#: This module and its own test discuss every component by label, so the
#: LABEL channel would name them fifty times. Excluded by resolved path, and
#: the count is reported.
MIRROR_PATHS: Tuple[str, ...] = (
    "adaptive_apex/health/component_implementation.py",
)
#: How many names each list carries on the output. A priori: a glance. The
#: full lists are derivable by re-running; the counts are never truncated.
SAMPLE = 12


def observes(module: str, component_no: int) -> bool:
    """Whether ``module`` OBSERVES the component rather than implementing it.

    Per-loop and not global: for a CROSS-CUTTING component the harness is the
    implementation. The global rule was measured wrong — it emptied 48, 49
    and 50, whose implementers are ``health/ledger.py`` and its neighbours.
    """
    if COMPONENTS[component_no][1] == CROSS_CUTTING:
        return False
    return module.startswith(OBSERVER_PREFIXES)


def census_modules(root: str) -> List[str]:
    """Every ``.py`` under ``adaptive_apex/``, repo-relative, sorted."""
    out: List[str] = []
    base = os.path.join(root, "adaptive_apex")
    for dirpath, dirnames, files in os.walk(base):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(dirpath, f)
                out.append(os.path.relpath(p, root).replace("\\", "/"))
    return sorted(out)


def component_stores(wirings) -> Dict[int, str]:
    """component_no -> the repo-relative store its receipt is judged against.

    Only ``artifact`` is a path; ``grounded_store`` is prose ("fabric_ledger
    LOOKs") and is deliberately not read as one. Eight components carry no
    artifact at all and are absent here rather than mapped to nothing.
    """
    out: Dict[int, str] = {}
    for no, w in wirings.items():
        a = str(getattr(w, "artifact", "") or "").replace("\\", "/")
        if a:
            out[no] = a
    return out


def store_shares(stores: Dict[int, str]) -> Dict[str, int]:
    """store path -> how many components are graded against it. Ten stores
    serve more than one, which is why a store link is never exclusive."""
    counts: Dict[str, int] = {}
    for a in stores.values():
        counts[a] = counts.get(a, 0) + 1
    return counts


def _names_store(literals: Tuple[Set[str], Set[str]], store: str) -> bool:
    """Whether a module's path literals name ``store``. Keyed on the SOURCE,
    never on the store existing: a chain that ends in the basename counts, a
    bare basename counts, and a mere substring does not."""
    chains, bare = literals
    base = store.rsplit("/", 1)[-1]
    return (store in chains or base in bare
            or any(c.endswith("/" + base) for c in chains))


def derive(root: str, wirings, literals_of, text_of) -> dict:
    """The candidate links, their disagreements and the two omissions.

    ``literals_of(path)`` -> (chains, bare) as ``loop_stages.path_literals``
    returns them; ``text_of(path)`` -> the module's source. Both are injected
    so the caller owns the one file walk and this stays testable without a
    tree on disk.
    """
    mods = [m for m in census_modules(root) if m not in MIRROR_PATHS]
    mirrored = len(MIRROR_PATHS)
    stores = component_stores(wirings)
    shares = store_shares(stores)

    lits = {m: literals_of(m) for m in mods}
    texts = {m: text_of(m) for m in mods}

    per: Dict[int, dict] = {}
    for no, (label, loop) in COMPONENTS.items():
        store = stores.get(no)
        hits = ({m for m in mods if _names_store(lits[m], store)}
                if store else set())
        s_impl = sorted(m for m in hits if not observes(m, no))
        s_obs = sorted(m for m in hits if observes(m, no))
        pat = re.compile(re.escape(label), re.IGNORECASE)
        l_impl = sorted(m for m in mods
                        if not observes(m, no) and pat.search(texts[m]))
        agreed = sorted(set(s_impl) & set(l_impl))
        if s_impl and l_impl:
            word = "CANDIDATE_AGREED" if agreed else "CANDIDATE_CONFLICT"
        elif s_impl or l_impl:
            word = "CANDIDATE_WEAK"
        else:
            word = "NONE"
        per[no] = {
            "label": label, "loop": loop, "word": word,
            "store": store, "store_shared_by": shares.get(store or "", 0),
            "by_store": s_impl, "by_label": l_impl,
            "observers": s_obs, "agreed": agreed,
        }

    named: Set[str] = set()
    for row in per.values():
        named |= set(row["by_store"]) | set(row["by_label"])
    unimplemented = sorted(no for no, r in per.items() if r["word"] == "NONE")
    unnamed = sorted(m for m in mods if m not in named)

    both = [no for no, r in per.items() if r["by_store"] and r["by_label"]]
    agree = [no for no in both if per[no]["agreed"]]

    if not mods or not per:
        raise RuntimeError(
            "component_implementation derived nothing — refusing to report a "
            "coverage of zero as a measurement (silent-pass guard)")

    return {
        "components": len(per),
        "with_candidate": len(per) - len(unimplemented),
        "unimplemented": unimplemented,
        "unimplemented_named": [
            [no, per[no]["label"], per[no]["loop"]] for no in unimplemented],
        "modules": len(mods),
        "named_by_a_component": len(named),
        "unnamed_parts": len(unnamed),
        "unnamed_sample": unnamed[:SAMPLE],
        "mirror_excluded": mirrored,
        "components_without_a_store": sorted(set(COMPONENTS) - set(stores)),
        "shared_stores": {a: n for a, n in sorted(shares.items()) if n > 1},
        "agreement": {
            "reached_by_both": len(both),
            "sharing_a_module": len(agree),
            "conflicting": sorted(no for no in both if not per[no]["agreed"]),
        },
        "per_component": per,
        "words": ("CANDIDATE_AGREED both channels name a module in common; "
                  "CANDIDATE_CONFLICT both name modules and none in common; "
                  "CANDIDATE_WEAK one channel only; NONE neither"),
        "basis": ("DERIVED, every run, from monitors.WIRINGS (the store each "
                  "component's receipt is judged against) and each module's "
                  "own path literals and text — never a hand list. The LABEL "
                  "channel is a citation and is WEAK, per spec_requirements' "
                  "own grading of the same evidence."),
        "not_a_claim": ("a CANDIDATE link is not a verified one: of the "
                        "components reached by both channels, only "
                        f"{len(agree)} of {len(both)} share a module, so the "
                        "vetting is still owed. This is a candidate-link set "
                        "and the fifty component receipts remain RECORD "
                        "coverage, not part coverage — a component is graded "
                        "from its store, and a store is written by a handful "
                        "of modules."),
    }


def project(root: str) -> dict:
    """Derive against the tree at ``root``, wiring in the estate's own
    walkers rather than a second copy of either."""
    from adaptive_apex.health.monitors import WIRINGS
    from adaptive_apex.health.loop_stages import path_literals

    def literals_of(rel: str):
        return path_literals(os.path.join(root, rel))

    def text_of(rel: str) -> str:
        try:
            with open(os.path.join(root, rel), encoding="utf-8",
                      errors="replace") as fh:
                return fh.read()
        except OSError:
            return ""

    return derive(root, WIRINGS, literals_of, text_of)


def report_line(derived: Optional[dict], names: int = 4) -> str:
    """One line for the nightly report — the half of F17 that is useful and
    was RATIFIED on 2026-10-01 (Hussain, in session: *"the useful half where
    the code for a component is missing is good. signing that"*).

    It leads with the ABSENCE, because that is the thing no other line in the
    report can say: every one of the fifty components carries a graded receipt
    every night, so a component implemented by nothing still reads as graded.
    The agreement figure rides along so the count is never read as a verified
    map — of the components both channels reach, only a minority share a
    module, and that is stated rather than buried.
    """
    if derived is None:
        return ("COMPONENT IMPLEMENTATION (F17): not derived — no reading, "
                "which is not the same as nothing missing")
    n = len(derived["unimplemented"])
    total = derived["components"]
    agr = derived["agreement"]
    head = (f"{n} of {total} spec components have NO implementing module by "
            f"either channel")
    if n:
        shown = ", ".join(f"{no} {label}" for no, label, _loop
                          in derived["unimplemented_named"][:names])
        head += f" — {shown}" + (f", +{n - names} more" if n > names else "")
    else:
        head += " (every component is reached)"
    return (f"COMPONENT IMPLEMENTATION (F17): {head}. "
            f"{derived['unnamed_parts']} of {derived['modules']} parts are "
            f"named by no component. CANDIDATE links only — "
            f"{agr['sharing_a_module']} of {agr['reached_by_both']} components "
            f"reached by both channels agree, so the vetting is still owed; "
            f"the fifty receipts remain RECORD coverage, not part coverage")


def fourth_ladder(derived: Optional[dict], registry: Optional[list]) -> dict:
    """``part_coverage``'s fourth ladder, and the reason it is nearly empty.

    ``registry`` is the census rows ``[name, desc, crew, health, n]`` the
    emitter already computes, so this reads the same population as the other
    three ladders. An absent input reads None on its ladder, never 0 — the
    rule ``part_coverage`` set and this follows.
    """
    if registry is None or derived is None:
        return {"componented": None,
                "note": "absent — the census or the derivation is not "
                        "available; no coverage is invented"}
    named: Set[str] = set()
    for row in derived["per_component"].values():
        named |= set(row["by_store"]) | set(row["by_label"])
    per: Dict[str, List[int]] = {}
    total = hit = 0
    for row in registry:
        name, crew = str(row[0]), str(row[2])
        total += 1
        p = per.setdefault(crew, [0, 0])
        p[0] += 1
        if "adaptive_apex/" + name in named:
            hit += 1
            p[1] += 1
    return {
        "componented": hit,
        "total": total,
        "per_crew": {k: v for k, v in sorted(per.items())},
        "src": "monitors.WIRINGS + each module's path literals and text",
        "note": ("a part is COMPONENTED when a candidate channel joins it to "
                 "one of the fifty spec components. It is nearly empty on "
                 "purpose: a component is graded from its RECORD, so only "
                 "the modules that write those records can be joined at all "
                 "— the ladder measures record coverage and says so, rather "
                 "than reading as part coverage."),
    }
