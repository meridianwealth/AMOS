"""What a DECLARED GAP is, as a shape — `F114` / `CL-399`, `CL-688` (2026-11-12).

A record that states what it did not measure (`stated_gaps`, `non_pricing_reasons`)
carries a tuple of sentences. Two shapes break that and Python lets both through:

  * ONE STRING. Adjacent literals in parentheses with no trailing comma are one
    `str`: *"a tuple with one item is constructed by following a value with a
    comma (it is not sufficient to enclose a single value in parentheses)"* (the
    Python tutorial, Tuples and Sequences). Every `tuple(...)` reader then splits
    it into characters. ISUS@3's gaps were 1,025 of them, and T2's dial persisted
    them for BH-ISUS-001.
  * CHARACTERS ALREADY. A `tuple(str)` taken BEFORE construction is a tuple, so a
    container check passes it. ISUS@2c was this. Only an element check sees it
    (`scripts/mc_cl399_gap_shape.py`'s type_only plant misses every such world).

A data class checks no annotation (PEP 557: *"none of the Data Class machinery
examines the type specified in the annotation"*) and this tree runs no static
checker, so each owning class calls `shape_refusal` from its `__post_init__` and
raises its OWN error with the words returned. One rule, three callers:
`execution/cost_registry.py` `CostSchedule`, `runtime/parameter_store.py`
`ParameterSet`, `execution/intraday_spread_profile.py` `IntradaySpreadProfile`.

A refused value is never converted: a builder that wrote a string or a list meant
something the record cannot guess. Read `research/R-CL399-stated-gaps-shape.md`.
Imports nothing from the package (this package's rule).
"""

from __future__ import annotations

from typing import Iterable, Optional

#: The shortest a declared sentence may be, in non-blank characters. Chosen a
#: priori at two: it refuses every split character and no real declaration (the
#: shortest registered cost gap is 72 characters, measured 2026-11-12).
MIN_SENTENCE_CHARS = 2


def shape_refusal(obj, tuple_fields: Iterable[str],
                  sentence_fields: Iterable[str] = ("stated_gaps",)) -> Optional[str]:
    """Why `obj`'s declarations are the wrong SHAPE, or None.

    Every name in `tuple_fields` must hold a `tuple`. Every element of every name
    in `sentence_fields` must be a `str` of at least `MIN_SENTENCE_CHARS`
    non-blank characters."""
    for name in tuple_fields:
        v = getattr(obj, name)
        if not isinstance(v, tuple):
            return (f"{name} must be a tuple, got {type(v).__name__} — a single "
                    "declaration needs its trailing comma")
    for name in sentence_fields:
        bad = [g for g in getattr(obj, name)
               if not isinstance(g, str) or len(g.strip()) < MIN_SENTENCE_CHARS]
        if bad:
            return (f"{name} holds {len(bad)} element(s) that are not sentences "
                    f"(first: {bad[0]!r}) — a string was split into characters "
                    "before it was declared")
    return None
