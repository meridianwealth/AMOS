"""The effective-sample boundary: a raw count is never stored or read without its deflation.

WHY THIS MODULE EXISTS (F311 / CL-1360, session A1, 2026-12-24)
----------------------------------------------------------------
ARCH-06 section 39's T10 *"passes when an object carrying nominal_n without
effective_sample is rejected"*, and Fix 4 section 4.2 (vault
`03-decisions/FIX4-effective-N-detection-power.md`): *"An object carrying
`nominal_n` and no `effective_sample` is invalid at the registry boundary, not
merely incomplete. This is what converts effective-N accounting from a habit
into a property."* Until this module nothing enforced it: the S1-4 gate run
artifact (`scenarios/gate_artifact.py`) accepted and serialised `nominal_n` 147
with `effective_n` None and `passed` True, and the Stage-1 reader
(`health/milestone_score.read_stage1_gate`) would have read that record as a
pass. The gate as built always computes effective N, so no such record exists
on the stores (measured 2026-12-24, `research/data/R-CL1360/`); the boundary
makes that a property of the record instead of a habit of the writer.

WHAT IS CHECKED, AND WHAT IS NOT
--------------------------------
Only an object that STATES a raw count (`nominal_n` present and not None) is
this boundary's object; one that states no count claims no sample size. For
such an object:

  * `effective_n` must be present, a real number (not a bool, not a string),
    finite and non-negative. Zero is a measurement, not an absence.
  * each named BASIS key (the deflation the count rests on: for the gate,
    `design_effect` and the criterion ICC) must be present, a real number and
    finite. Fix 4 section 4.1 records the basis so the count "can be
    challenged"; a deflated count with no basis cannot be.

It does NOT bound `effective_n` by `nominal_n`: a design effect below one (a
negative ICC) is admissible in Kish's algebra, and refusing it would be a new
rule no source here states. It does not re-derive `effective_n` from the basis:
which formula applies is the writer's (three exist in this estate, named in
`execution/quote_windows.py`), and a boundary that recomputed one would become
a fourth.

Section 4.1's full field list (`deflation_basis`, `estimation_method`,
`quantity_type`, `computed_at`) is not required here: no object in the estate
carries it, and requiring it would refuse every gate run on record. That is a
declared gap of the canonical object, not a measurement of it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

NOMINAL_KEY = "nominal_n"
EFFECTIVE_KEY = "effective_n"

_MISSING = object()


class EffectiveSampleAbsent(ValueError):
    """A record states a raw count without its effective count or its basis."""


def _get(record, key):
    if isinstance(record, Mapping):
        return record.get(key, _MISSING)
    return getattr(record, key, _MISSING)


def _number_problem(key, value):
    if value is _MISSING:
        return f"{key} is absent"
    if value is None:
        return f"{key} is None"
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return f"{key} is not a number ({type(value).__name__} {value!r})"
    if not math.isfinite(value):
        return f"{key} is not finite ({value!r})"
    return None


def missing_effective_sample(record, *, basis_keys=()) -> list:
    """Every reason `record` fails the boundary; empty when it passes or states no count."""
    nominal = _get(record, NOMINAL_KEY)
    if nominal is _MISSING or nominal is None:
        return []
    problems = []
    eff = _get(record, EFFECTIVE_KEY)
    p = _number_problem(EFFECTIVE_KEY, eff)
    if p is None and eff < 0:
        p = f"{EFFECTIVE_KEY} is negative ({eff!r})"
    if p:
        problems.append(p)
    for key in basis_keys:
        p = _number_problem(key, _get(record, key))
        if p:
            problems.append(p)
    return problems


def require_effective_sample(record, *, where: str, basis_keys=()):
    """Return `record` unchanged, or raise `EffectiveSampleAbsent` naming `where` and each reason."""
    problems = missing_effective_sample(record, basis_keys=basis_keys)
    if problems:
        raise EffectiveSampleAbsent(
            f"{where}: {NOMINAL_KEY} {_get(record, NOMINAL_KEY)!r} carried without its effective "
            f"counterpart ({'; '.join(problems)}) - ARCH-06 section 39 T10, Fix 4 section 4.2")
    return record
