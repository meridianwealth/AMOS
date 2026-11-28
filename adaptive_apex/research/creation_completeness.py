"""Is the strategy's §E form complete and TRUE before the creation loop judges it?

Addendum 767 Part 2 (raised by Hussain 2026-10-16, not ruled): *"creation loop
should judge performance of each strategy, it should judge information
completeness for execution (i say information completeness because i think we
have a set of rules that the strategy needs to write down like filling some
sort of application form to ensure we get all the information we need)"*. The
form is `Strategy-Intake-Feasibility-Checklist.md` §E (E9-E15, required,
R1-provenanced), with §E15a's family conventions filling what a spec omits.

THE GAP, NAMED BEFORE THE BUILD (R3), and it is not the one the direction
assumed. The creation loop already refuses a BLANK form before it judges:
`research/spawn.py` `spawn()` raises `SpawnRefused` on a blank E9-E14 (R-CL-24)
and the loop calls it before the pilot. That check has never fired, because
the loop builds every form from one constant per-family table that is always
full. Measured 2026-10-16 (`research/R-CREATION-COMPLETENESS.md` §2): 0 of 23
passes and 0 of 5,462 judged rows would be held by it. What is missing is
everything a presence check cannot see:

* **the form is not KEPT** — 0 of 39,662 spawn rows, 0 judged rows and 0
  passes carry it, so neither the tester nor a later reader can check it;
* **E15 is not on it** — the pre-registered candidate and its sweep, which
  §E marks required, live only in `run_specifications.GRIDS`;
* **no field carries its R1 basis** — the bases live in code comments;
* **parts of it are FALSE** — E11 "while entry holds" beside a fixed-hold or
  target E10 on four families (422 judged rows).

WHAT THIS MODULE DOES THAT A PRESENCE CHECK DOES NOT. It builds the form from
the spec's stated fields and the family convention under §E15a's two rules
(RULE 1: the spec wins over the convention; RULE 2: a convention-supplied field
is CITED as such, never absorbed), and it names every finding by field and
kind: BLANK, SPEC_SILENT, NO_BASIS, BASIS_NOT_R1, CONTRADICTION,
CANDIDATE_NOT_IN_SWEEP, AUTHOR_ONLY. A complete, consistent form reads
COMPLETE with no findings.

IT RECORDS; IT DOES NOT GATE. Whether the check refuses a cell is Hussain's
(767 Part 2) and, once ruled, follows CL-39 sub-ruling 1's shape: a check gates
only with planted-fault evidence, zero false alarms on clean forms, every
refused live pass adjudicated, and its line registered. `GATES` is False and
no function here takes a threshold. A held cell, once a gate exists, parks with
its missing fields named (`park_row`), on the FIELD gap class of
`research/remedy_routes.py`.

What it deliberately does NOT do: read §E15a's text into a second table. A
convention enters as the caller's `Convention` (the run's own candidate and
sweep, and the citation), so the checklist stays the one owner of the words.

DETERMINISM. Pure functions of their arguments; no clock, no randomness.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence, Tuple

#: §E's fields, in the checklist's order. E15 is split into the candidate and
#: the sweep because KC4 deflates against the sweep: a candidate without its
#: pool cannot be deflated at all (§E, field 15).
FORM_FIELDS = ("E9_entry", "E10_exit", "E11_holding", "E12_lookback",
               "E13_sizing", "E14_benchmark", "E15_candidate", "E15_sweep")

#: R1's three forms (CLAUDE.md, R1), and §E's fourth disposition.
R1_FORMS = ("primary source cited", "derived from data", "chosen a priori")
SPEC_SILENT = "SPEC SILENT"

#: Where a field's value came from.
FROM_SPEC = "spec"
FROM_CONVENTION = "convention"      # §E15a, cited (RULE 2)

#: Finding kinds.
BLANK = "BLANK"
SPEC_SILENT_GAP = "SPEC_SILENT"
NO_BASIS = "NO_BASIS"
BASIS_NOT_R1 = "BASIS_NOT_R1"
CONTRADICTION = "CONTRADICTION"
CANDIDATE_NOT_IN_SWEEP = "CANDIDATE_NOT_IN_SWEEP"
AUTHOR_ONLY = "AUTHOR_ONLY"         # blank, and no convention can fill it

COMPLETE = "COMPLETE"
INCOMPLETE = "INCOMPLETE"

#: The check records. Making it refuse is a ruling (767 Part 2), then CL-39
#: sub-ruling 1's evidence. A test pins this.
GATES = False

#: An E10 that ends a position on time or on a target, not on the entry
#: condition ceasing. Read case-insensitively. F118 (2026-11-09, session
#: adaptive-apex-oneclick-prod-21): "after trading day N" is a time exit too.
#: F89 (d4e94a4b) worded seasonality's E10 that way, the pattern missed it, and
#: `scripts/mc_f88_creation_form.py` P3 read RED on every seed that drew it.
_TIME_OR_TARGET_EXIT = re.compile(
    r"\b(fixed\s+\d+[- ]bar\s+hold|after\s+(trading\s+)?(day\s+)?\d+|after\s+\d+\s+"
    r"trading\s+days|take[- ]profit|\d+\s*bars?\s+held|time\s+barrier)\b",
    re.I)
#: An E11 that says the hold lasts while the entry holds.
_CONDITIONAL_HOLD = re.compile(r"\bwhile\s+(the\s+)?entry\s+holds\b", re.I)


@dataclass(frozen=True)
class Field:
    """One §E field: the value, where it came from, and its R1 basis."""

    value: str = ""
    source: str = FROM_SPEC
    basis_form: str = ""        # one of R1_FORMS, or SPEC_SILENT
    basis: str = ""             # the citation, dataset or reasoning


@dataclass(frozen=True)
class Convention:
    """What a §E15a family convention supplies for a spec's omitted fields.

    `fields` maps a form field to its value; `citation` names the convention
    (for example ``"E15a breakout"``) and `basis_form` its R1 form. The caller
    builds it from the run's own candidate and sweep, so the convention the
    form cites is the one the cell actually runs."""

    family: str
    citation: str
    basis_form: str
    basis: str
    fields: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Finding:
    field: str
    kind: str
    why: str


@dataclass(frozen=True)
class Assessment:
    family: str
    verdict: str
    findings: Tuple[Finding, ...]
    form: Mapping[str, Field]
    gates: bool = GATES

    def missing(self) -> Tuple[str, ...]:
        """Every field with at least one finding, in form order."""
        named = {f.field for f in self.findings}
        return tuple(f for f in FORM_FIELDS if f in named)


def build_form(family: str, spec: Mapping[str, Field],
               convention: Optional[Convention] = None) -> dict:
    """The form as §E15a's two rules make it.

    RULE 1: a field the spec states is kept as stated, even where the
    convention says otherwise. RULE 2: a field the spec omits and the
    convention supplies is filled FROM the convention and says so — its source
    is `convention`, and its basis is the convention's citation. A field
    neither supplies stays blank and `assess` names it."""
    out = {}
    for name in FORM_FIELDS:
        given = spec.get(name)
        if given is not None and str(given.value or "").strip():
            out[name] = given
            continue
        conv_value = (convention.fields.get(name) if convention else None)
        if conv_value is not None and str(conv_value).strip():
            out[name] = Field(
                value=str(conv_value), source=FROM_CONVENTION,
                basis_form=convention.basis_form,
                basis=f"{convention.citation}: {convention.basis}")
        else:
            out[name] = given if given is not None else Field()
    return out


def _sweep_values(sweep: str) -> set:
    return {s.strip() for s in str(sweep).split(";") if s.strip()}


def assess(family: str, form: Mapping[str, Field],
           *, convention_exists: bool) -> Assessment:
    """Every finding on the form, by field and kind. Records; never refuses.

    `convention_exists` says whether §E15a holds a convention for this family,
    which separates a blank that the convention SHOULD have filled (BLANK — a
    defect of the caller) from one only the author can fill (AUTHOR_ONLY)."""
    findings = []
    for name in FORM_FIELDS:
        f = form.get(name) or Field()
        value = str(f.value or "").strip()
        if not value:
            findings.append(Finding(name, BLANK if convention_exists else AUTHOR_ONLY,
                                    "no value from the spec"
                                    + (" or the convention" if convention_exists
                                       else "; no §E15a convention can fill it")))
            continue
        if value == SPEC_SILENT:
            findings.append(Finding(name, SPEC_SILENT_GAP,
                                    "SPEC SILENT: a specification gap, recorded "
                                    "with what would fill it, never defaulted"))
            continue
        form_word = str(f.basis_form or "").strip()
        if not form_word:
            findings.append(Finding(name, NO_BASIS,
                                    "a value without its basis (R1: never blank)"))
        elif form_word not in R1_FORMS:
            findings.append(Finding(name, BASIS_NOT_R1,
                                    f"basis {form_word!r} is not one of R1's "
                                    f"three forms {R1_FORMS}"))
        elif not str(f.basis or "").strip():
            findings.append(Finding(name, NO_BASIS,
                                    f"{form_word!r} names no source, dataset or "
                                    "reasoning"))

    e10 = str((form.get("E10_exit") or Field()).value or "")
    e11 = str((form.get("E11_holding") or Field()).value or "")
    if _TIME_OR_TARGET_EXIT.search(e10) and _CONDITIONAL_HOLD.search(e11):
        findings.append(Finding(
            "E11_holding", CONTRADICTION,
            f"E10 ends the position on time or a target ({e10!r}) while E11 "
            f"says it is held while the entry holds ({e11!r})"))

    cand = str((form.get("E15_candidate") or Field()).value or "").strip()
    sweep = str((form.get("E15_sweep") or Field()).value or "").strip()
    if cand and sweep and cand not in (SPEC_SILENT,) and sweep != SPEC_SILENT \
            and cand not in _sweep_values(sweep):
        findings.append(Finding(
            "E15_candidate", CANDIDATE_NOT_IN_SWEEP,
            "the pre-registered candidate is not one of the swept "
            "configurations, so KC4 cannot deflate it against its pool"))

    return Assessment(family=family,
                      verdict=COMPLETE if not findings else INCOMPLETE,
                      findings=tuple(findings), form=dict(form))


def classify(assessment: Assessment) -> dict:
    """The measurement's four readings, per field: present (stated with an R1
    basis and no finding), from_convention (filled under RULE 2), author_only
    (blank and no convention exists), or absent (any other finding)."""
    by_field = {}
    named = {}
    for f in assessment.findings:
        named.setdefault(f.field, []).append(f.kind)
    for name in FORM_FIELDS:
        kinds = named.get(name, [])
        fld = assessment.form.get(name) or Field()
        if AUTHOR_ONLY in kinds:
            by_field[name] = "author_only"
        elif kinds:
            by_field[name] = "absent"
        elif fld.source == FROM_CONVENTION:
            by_field[name] = "from_convention"
        else:
            by_field[name] = "present"
    return by_field


def canonical(params: Mapping) -> str:
    """One configuration as text, stable across key order, so a candidate and
    its sweep compare by value."""
    return ",".join(f"{k}={params[k]}" for k in sorted(params))


def sweep_text(grid: Sequence[Mapping]) -> str:
    return ";".join(canonical(p) for p in grid)


def park_row(assessment: Assessment, *, cell: str, strategy_id: str,
             on: str) -> dict:
    """The record a HELD cell would carry once a gate is ruled: the missing
    fields by name and kind, on the FIELD gap class, with the knock-again
    trigger. Written by nobody while `GATES` is False."""
    from adaptive_apex.research.remedy_routes import FIELD
    return {
        "on": on, "cell": cell, "strategy_id": strategy_id,
        "family": assessment.family, "gap": FIELD,
        "station": "creation_completeness",
        "missing": [{"field": f.field, "kind": f.kind, "why": f.why}
                    for f in assessment.findings],
        "reopens_when": "the form is restated with every named field filled "
                        "and based (a new spawn under a new id, R-CL-22)",
        "gates": assessment.gates,
    }
