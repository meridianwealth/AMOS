"""The DECLARED plants of `adaptive_apex/health/ruled_behaviour.py` (F246 / CL-920, session A13, 2026-11-20).

A declared plant is an exact text edit at a named site that breaks the behaviour a binding ruling states, for a
ruling whose generic plant (the citing function's body gutted) is the wrong break, or whose enforcing test does not
cite the ruling. Each one QUOTES its ruling's own words; `ruled_behaviour.refused` refuses one whose quote is not in
the register's text, or whose ruling no longer binds, and a refused plant is never run.

WHY THIS IS NOT IN THE HEALTH PACKAGE. Each plant names its ruling by id. The health package is the scope that
`ARCH.orphans` and `tests/test_cl115_cited_rulings.py` measure as blind to two economics rulings (CL-115); a plant
held there made that measurement read otherwise. `governance/orphan_exemptions.py` is held here for the same reason.

ADDING ONE. Name the ruling, quote its words from the register, give an `old` that occurs exactly once in the site
and a `new` that breaks the ruled behaviour, say WHY the generic plant does not serve, and name any enforcing node
that does not cite the ruling. Then run `scripts/run_ruled_behaviour.py --only <id>` and record the row.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class DeclaredPlant:
    ruling_id: str
    quote: str                        #: the ruling's OWN words that this break contradicts
    path: str                         #: repo-relative, forward slashes
    old: str                          #: text that must occur EXACTLY once in the file
    new: str                          #: what the plant puts there
    why: str                          #: why the generic gut is the wrong break, or which link was missing
    nodes: Tuple[str, ...] = ()       #: enforcing nodes that do not cite the id; run beside the citing ones


DECLARED: Tuple[DeclaredPlant, ...] = (
    DeclaredPlant(
        "R-EST-2", "The seam carries `computed_at`",
        "adaptive_apex/runtime/regime_assess.py",
        "                 computed_at: str) -> tuple[dict, Optional[str]]:",
        "                 computed_at: str = \"\") -> tuple[dict, Optional[str]]:",
        "the ruled behaviour is the SIGNATURE (a required keyword); gutting the body leaves it intact "
        "(pilot 2026-11-20: 2 sites gutted, 0 kills, while the citing test does enforce it)"),
    DeclaredPlant(
        "R-ECON-1", "at least four times what it costs to trade",
        "adaptive_apex/testing/capital_framework.py",
        "    return ((gross_bps / cost_bps) * h >= rule[\"min_edge_to_cost\"]\n            and ",
        "    return (True\n            and ",
        "no citing test exercises the conjunct (pilot: 17 citing functions gutted, 0 kills), and no test in the "
        "estate failed under this plant either (CL-934, 9 files, 210 nodes); tests/test_cl934_econ_four_times_cost.py "
        "was written for it and cites the ruling"),
)
