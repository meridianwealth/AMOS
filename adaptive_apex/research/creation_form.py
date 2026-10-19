"""The §E form the creation loop builds for a strategy, assessed in shadow.

F88 / CL-298 — RULED by Hussain (ledger addendum 799, verbatim
"yes"): the creation loop RECORDS the full §E form (E9-E15, each with value,
source and R1 basis) on every judged row and in the spawn trial's hashed
basis, assessed in shadow before the judge. It gates nothing now. Gating opens
later only by a further ruling, on the kinds a record cannot repair, after a
shadow sweep with no false alarm on a clean form and every live hold
adjudicated (CL-39 sub-ruling 1).

THE GAP, NAMED BEFORE THE BUILD (R3). The loop already refused a BLANK form
(`research/spawn.py` R-CL-24), but the form it built from one constant table
was dropped after spawn. It also carried no E15 and no field's R1 basis, and
it was false on four families. `research/creation_completeness.py` can say
all of that; nothing called it. This module is the one place the loop asks
"what is this family's form, and what is wrong with it".

WHERE EVERY BASIS COMES FROM — one owner each, read, never restated:
* **E9 entry and E10 exit** — the RULE's basis is its effect's.
  - A known-known cites its published effect
    (`known_knowns.by_name(effect).citation`), as the spawn's origin
    reference already does: `primary source cited`.
  - A known-unknown states its hypothesis and grade (`KU_HYPS[effect]`): the
    rule is the loop's a-priori encoding of that hypothesis, `chosen a
    priori`.
  - A field §E15a supplies (the E-field text says "(E15a"), cites the
    convention under RULE 2 and is marked `convention`.
* **E11, E13, E14** — `COMMON_BASIS` below, unless the family states its own
  E11 (then the family's `FORM_BASIS` entry carries it).
* **E12 and E15 candidate** — the caller's per-family candidate basis (the
  loop's `FORM_BASIS`), transcribed from the comment above the family's
  `run_specifications.GRIDS` entry or §E15a and citing where it came from.
  A family whose candidate basis is stated nowhere carries none, and the
  assessment names it NO_BASIS. A basis invented after the fact would be R1
  broken in the act of recording it.
* **E15 sweep** — `SWEEP_BASIS`, the same for every family: the grid is the
  candidate's pre-registered neighbours, the pool KC4 deflates against.

IT RECORDS; IT DOES NOT GATE. `creation_completeness.GATES` is False and is
re-checked here, so a record claiming otherwise refuses to build. `record`
never raises: a failure to build the form becomes a record that says so,
because the sweep must never stop on a bookkeeping act.

DETERMINISM: pure functions of their arguments and the module's own tables;
the digest is sha256 over the canonical JSON of the form. No clock.
"""

from __future__ import annotations

import hashlib
import json
from typing import Callable, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import creation_completeness as cc

#: The form's version. A change to what the form carries or how a basis is
#: drawn moves it, so a reader can tell two records' forms apart by rule.
FORM_VERSION = "e-form-1"

PRIMARY, DATA, APRIORI = cc.R1_FORMS

#: E11, E13 and E14 as the loop's runner fixes them for every family, each
#: with its R1 basis.
COMMON_BASIS = {
    "E11_holding": (APRIORI,
                    "a long/flat rule is held exactly while its own entry "
                    "condition holds and is re-read every bar "
                    "(run_specifications.single_returns: decide at bar i, "
                    "earn bar i+1); a family whose rule holds otherwise "
                    "states its own E11"),
    "E13_sizing": (APRIORI,
                   "full notional long/flat: the regime-sizing multipliers "
                   "are unmade (2026-08-19) and R-CL-09 fixes w_form flat; "
                   "the judge, paper and live all size full-or-flat"),
    "E14_benchmark": (DATA,
                      "strategy-run-order: a long/flat rule decides against "
                      "HOLDING the instrument, never cash (vault "
                      "06-reference/strategy-run-order.md, measured on S023)"),
}

#: E15's sweep basis, the same for every family (§E field 15).
SWEEP_BASIS = (APRIORI,
               "the candidate's pre-registered neighbours in "
               "run_specifications.GRIDS, fixed before any look so KC4 "
               "deflates the candidate against them (Section E field 15; "
               "R-KILL-4); a candidate without its pool cannot be deflated")

E15A_CITATION = ("E15a {family} convention (Strategy-Intake-Feasibility-"
                 "Checklist.md, ratified 2026-08-25)")


def _from_e15a(text: str) -> bool:
    return "(E15a" in str(text or "")


def rule_basis(effect: str, *, ku_hyps: Mapping,
               kk_citation: Callable[[str], Optional[str]]) -> Tuple[str, str]:
    """E9 and E10's basis: the effect's citation, or its stated hypothesis.
    An effect with neither returns ("", "") and is named NO_BASIS."""
    if effect in ku_hyps:
        hyp = ku_hyps[effect]
        text = hyp[2] if isinstance(hyp, (tuple, list)) and len(hyp) > 2 else str(hyp)
        return (APRIORI, f"known_unknown hypothesis KU_HYPS[{effect!r}]: {text}")
    cit = kk_citation(effect)
    if cit:
        return (PRIMARY, f"known_known {effect!r}: {cit}")
    return ("", "")


def build(*, family: str, effect: str, e_common: Mapping, e_fields: Mapping,
          candidate_basis: Optional[Tuple[str, str]],
          e11_basis: Optional[Tuple[str, str]], grid: Sequence[Mapping],
          candidate: Mapping, ku_hyps: Mapping,
          kk_citation: Callable[[str], Optional[str]]):
    """The form as the loop builds it, and its shadow assessment.

    Returns (form, assessment). Every field carries a value, its source and its
    R1 basis; a field §E15a supplied is marked `convention` and cites it."""
    texts = {**dict(e_common), **dict(e_fields)}
    rform, rbasis = rule_basis(effect, ku_hyps=ku_hyps, kk_citation=kk_citation)
    e15a = any(_from_e15a(texts.get(k)) for k in ("E9_entry", "E10_exit"))
    conv = E15A_CITATION.format(family=family)
    cform, cbasis = candidate_basis or ("", "")
    if e15a and not rbasis:
        # An E15a rule whose effect is neither a known-known nor a stated
        # hypothesis (faber_sma, the ma_cross convention): the convention IS
        # the rule's owner, and its citation is the basis (RULE 2).
        rform, rbasis = cform, cbasis
    form = {}
    for name in ("E9_entry", "E10_exit"):
        src = cc.FROM_CONVENTION if e15a else cc.FROM_SPEC
        basis = (f"{conv}; {rbasis}" if e15a and rbasis
                 and not rbasis.startswith(conv) else rbasis)
        form[name] = cc.Field(value=str(texts.get(name, "")), source=src,
                              basis_form=rform, basis=basis)
    own11 = "E11_holding" in e_fields
    f11, b11 = (e11_basis if own11 and e11_basis else
                ("", "") if own11 else COMMON_BASIS["E11_holding"])
    form["E11_holding"] = cc.Field(value=str(texts.get("E11_holding", "")),
                                   basis_form=f11, basis=b11)
    form["E12_lookback"] = cc.Field(
        value=str(texts.get("E12_lookback", "")),
        source=cc.FROM_CONVENTION if e15a else cc.FROM_SPEC,
        basis_form=cform, basis=cbasis)
    for name in ("E13_sizing", "E14_benchmark"):
        f, b = COMMON_BASIS[name]
        form[name] = cc.Field(value=str(texts.get(name, "")), basis_form=f, basis=b)
    form["E15_candidate"] = cc.Field(
        value=cc.canonical(candidate),
        source=cc.FROM_CONVENTION if e15a else cc.FROM_SPEC,
        basis_form=cform, basis=cbasis)
    form["E15_sweep"] = cc.Field(value=cc.sweep_text(grid),
                                 basis_form=SWEEP_BASIS[0], basis=SWEEP_BASIS[1])
    return form, cc.assess(family, form, convention_exists=e15a)


def digest(form: Mapping) -> str:
    """sha256 over the canonical form: values, sources and bases, in field
    order. Two forms that differ in any of them differ here."""
    body = [[n, form[n].value, form[n].source, form[n].basis_form, form[n].basis]
            for n in cc.FORM_FIELDS if n in form]
    return hashlib.sha256(json.dumps([FORM_VERSION, body], ensure_ascii=False,
                                     sort_keys=True).encode("utf-8")).hexdigest()[:16]


def as_record(form: Mapping, assessment) -> dict:
    """The block a judged row carries."""
    if cc.GATES is not False:
        raise AssertionError("creation_completeness.GATES must be False: the "
                             "form gates nothing until a ruling says otherwise")
    return {
        "version": FORM_VERSION,
        "digest": digest(form),
        "verdict": assessment.verdict,
        "findings": [{"field": f.field, "kind": f.kind, "why": f.why}
                     for f in assessment.findings],
        "fields": {n: {"value": form[n].value, "source": form[n].source,
                       "basis_form": form[n].basis_form, "basis": form[n].basis}
                   for n in cc.FORM_FIELDS if n in form},
        "gates": False,
        "role": ("RECORDED, assessed in shadow before the judge; selects "
                 "nothing (CL-298, RULED, ledger addendum 799). Gating is a later "
                 "ruling on CL-39 sub-ruling 1's evidence"),
    }


def record(owner_contradictions: Sequence[str] = (), **kw) -> dict:
    """`as_record(*build(**kw))`, never raising: a form that cannot be built
    is recorded as such, with the error, and the sweep goes on.

    `owner_contradictions` (F92 / CL-328): where two owners of a field
    disagree (R4 clause (a)), each disagreement as text. It rides on the
    record beside the form and never changes the verdict: the form can be
    complete while an owner of it is wrong, and the record says both."""
    try:
        out = as_record(*build(**kw))
        out["owner_contradictions"] = list(owner_contradictions or ())
        return out
    except Exception as exc:                            # noqa: BLE001
        return {"version": FORM_VERSION, "digest": None, "verdict": "UNBUILT",
                "error": f"{type(exc).__name__}: {exc}", "gates": False}


def basis_note(rec: Mapping) -> str:
    """The suffix the spawn trial's basis carries, so the registered identity
    (and the tester's spec hash over it) covers the form."""
    if not rec or not rec.get("digest"):
        return f"; §E form UNBUILT ({FORM_VERSION})"
    n = len(rec.get("findings") or ())
    return (f"; §E form {rec['digest']} {rec['verdict']} ({n} finding"
            f"{'' if n == 1 else 's'}, {FORM_VERSION}, recorded, gates nothing)")
