"""R-24 SEEDS — a gate's declared seeds, read safely, and the fresh seed that collapses into a fixed one.
F236 / CL-1004 and CL-1012 (session A6, 2026-12-01). Research note `research/R-CL1004-fresh-seed-collision.md`.

THE GAPS (R3), named before the build:
  * CL-1012: `tools/r24_conformance.conforms` read `decl["seeds"]` as a dict and crashed (AttributeError) on any
    other shape, so the commit route's research-note admission died with a traceback, not a reason; and `survey`
    sorted a string `fixed` into its characters.
  * CL-1004: R-24 (ruling, ledger addendum 549) requires a FRESH seed beside the fixed ones. A gate whose fresh
    seed is derived from the run day (as YYYYMMDD, or as the date's ordinal) silently runs no fresh leg on the day
    that derivation equals one of its fixed seeds: the seed list holds one value twice, and nothing refused or
    warned (measured on scripts/mc_cl856_aux_availability.py, run 2026-11-30, fixed [856, 20261130]). 141 of 371
    dict-shaped declarations carry a date- or ordinal-shaped fixed seed beside a run-day fresh seed.

WHAT THIS DOES THAT THE CHECKS DO NOT REQUIRE:
  * `seeds_of` reads every shape the estate writes (a dict of lists, a dict of prose for a seedless replay, or a
    malformed value) and names the malformed one; it never raises.
  * `collision_on(decl, on)` names, for ANY gate and ANY run day, the fixed seed a run-day-derived fresh seed would
    equal. The release's own gate runner (`release_gates.run_gates`) records it on that gate's result as
    `fresh_collapsed`, so a run whose fresh leg collapsed says so where its verdict is read. No verdict changes:
    a collapsed fresh leg is a missing leg, not a failure (whether it should FAIL is a ruling, not taken here).

THE FORMS OF FRESH SEED READ (from the declarations' own words, measured over scripts/mc_*.py on 2026-12-01):
  * the run day as YYYYMMDD: the fresh text names "run day", "run-on", "run on", "YYYYMMDD" or "date";
  * the run day's ORDINAL: the fresh text names "ordinal".
A fresh text naming neither (a fixed number, "HHMMSS", "YYYYMMDDHH", "not applicable") is never read as colliding.

LIMITS, stated:
  * A gate whose fresh seed is a day it is HANDED (`--seed`) is checked against the run day the caller passes as
    `on`; a caller that hands a different `--seed` is not seen.
  * The forms are read from words, so a gate that derives its fresh seed one way and describes it another is
    misread. The census (`tools/r24_conformance.py`) lists every gate's collision days so a reader can check.
"""
from __future__ import annotations

import ast
import datetime as _dt
import re
from typing import List, Optional, Tuple

_DAY = re.compile(r"run.?day|run.?on|\bYYYYMMDD\b|\bdate\b", re.I)
_ORDINAL = re.compile(r"\bordinal\b", re.I)
_NOT_DAY = re.compile(r"YYYYMMDDHH|HHMMSS", re.I)


def seeds_of(decl: Optional[dict]) -> Tuple[List[int], Optional[str], List[str]]:
    """(the integer fixed seeds, the fresh text, why the seeds field is malformed). Never raises."""
    if not isinstance(decl, dict):
        return [], None, []
    s = decl.get("seeds")
    if s is None:
        return [], None, []
    if not isinstance(s, dict):
        return [], None, [f"seeds is not a dict ({type(s).__name__})"]
    fixed = s.get("fixed")
    fresh = s.get("fresh")
    why = []
    if isinstance(fixed, (list, tuple)):
        ints = sorted(x for x in fixed if isinstance(x, int) and not isinstance(x, bool))
    elif isinstance(fixed, str) or fixed is None:
        ints = []                                   # a seedless replay states its reason as prose
    else:
        ints = []
        why.append(f"seeds.fixed is not a list ({type(fixed).__name__})")
    return ints, (str(fresh) if fresh is not None else None), why


def fixed_declared(decl: Optional[dict]) -> list:
    """The declared fixed basis for the census: the integer seeds, or, for a seedless replay that states its reason
    as prose (`"fixed": "none: a deterministic replay ..."`), that statement as ONE entry; never its characters."""
    ints, _fresh, _why = seeds_of(decl)
    if ints:
        return ints
    s = decl.get("seeds") if isinstance(decl, dict) else None
    fx = s.get("fixed") if isinstance(s, dict) else None
    if isinstance(fx, str):
        return [fx] if fx.strip() else []
    if isinstance(fx, (list, tuple)):                # a list of stated reasons (mc_f100: ["none drawn: ..."])
        return [x for x in fx if isinstance(x, str) and x.strip()]
    return []


def fresh_kind(fresh: Optional[str]) -> Optional[str]:
    """'yyyymmdd', 'ordinal' or None: how the fresh seed is derived from the run day, read from its words."""
    if not fresh or _NOT_DAY.search(fresh):
        return None
    if _ORDINAL.search(fresh):
        return "ordinal"
    if _DAY.search(fresh):
        return "yyyymmdd"
    return None


def fresh_value(kind: Optional[str], on) -> Optional[int]:
    """The fresh seed a run on day `on` (a date or 'YYYY-MM-DD') derives, for that kind."""
    if kind is None or on is None:
        return None
    d = on if isinstance(on, _dt.date) else _dt.date.fromisoformat(str(on)[:10])
    return d.toordinal() if kind == "ordinal" else int(d.strftime("%Y%m%d"))


def collision_on(decl: Optional[dict], on) -> Optional[str]:
    """Why a run on `on` collapses the gate's fresh seed into a fixed one, or None."""
    fixed, fresh, _why = seeds_of(decl)
    kind = fresh_kind(fresh)
    v = fresh_value(kind, on)
    if v is not None and v in fixed:
        return (f"the fresh seed ({kind} of the run day {str(on)[:10]}) is {v}, which is also a fixed seed "
                f"{fixed}: the fresh leg did not run (R-24, addendum 549)")
    return None


def collision_days(decl: Optional[dict]) -> List[str]:
    """Every run day on which the declared fresh seed equals a declared fixed seed (ISO dates)."""
    fixed, fresh, _why = seeds_of(decl)
    kind = fresh_kind(fresh)
    out = []
    for x in fixed:
        try:
            if kind == "yyyymmdd" and 19000101 <= x <= 29991231:
                out.append(_dt.datetime.strptime(str(x), "%Y%m%d").date().isoformat())
            elif kind == "ordinal" and 600000 <= x <= 1100000:
                out.append(_dt.date.fromordinal(x).isoformat())
        except ValueError:
            continue
    return sorted(out)


def r24_of_source(src: str) -> Optional[dict]:
    """The module-level R24 literal of a gate's source, or None (AST only; the gate is never executed)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "R24" for t in node.targets):
            try:
                val = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return None
            return val if isinstance(val, dict) else None
    return None
