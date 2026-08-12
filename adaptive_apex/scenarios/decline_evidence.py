"""A decline that cannot be constructed without its evidence.

**The defect this closes.** `classify()` returns a free-prose `reason`. Prose
can hold any claim and nothing checked it. Three family-level claims — C1, C4
and C5, sixteen scenarios' worth between them — asserted absences the record
already refutes: `regime_declared`, `regime_confidence` and
`regime_uncertainty_reason` all exist in the run record, and
`runtime.session_calendar` resolves. A further 67 scenarios carried a single
fall-through string that distinguishes nothing, because they were never
classified at all — they are the complement of a 37-member allowlist.

**What this module changes.** A decline now carries a `DeclineEvidence`
alongside its reason. Four of its fields fail the suite BY MACHINE when the
claim goes stale:

  * `record_field` must name a real field of `Evaluation` or `RunRecord`;
  * `oracle_branch` must appear verbatim in the oracle's own source;
  * `absent_symbol` must NOT resolve — if it imports, the decline is stale;
  * `sections_searched` must cite sections that exist in ARCH-06.

The third is the one that matters. Unlike a filename fingerprint, it cannot be
made green by re-recording a baseline: the only way to green it is to change
the decline or withdraw the claim. That is the difference between a check with
a consequence and a check that reports.

**What this module deliberately does not decide.** Whether a route is the RIGHT
route is a human judgement and is not checkable here; the enum only rejects a
value that is not a route at all. And a decline nobody can yet classify is
`UNCLASSIFIED` — never `BLOCKED` (§46.3 requires BLOCKED to name what would
unblock it, and "nobody knows" does not) and never `NOT_APPLICABLE` (§46.3's
NOT APPLICABLE rests on a property of the DOMAIN, not on a gap in the record).
Declared debt is honest; a settled-looking finding that was never made is not.

**§35 membership is not recorded, in any form.** §51.7 ruled §35's field list
open, so absence from it proves nothing — a stored value would invite reading
absence as a verdict. `record_field` is checked against `run_record.py`, which
is the object oracles actually read. The divergence between the two (the run
record carries more fields than §35 declares) is a finding for §51, not
something this module resolves.

Validation follows `governance/gate_evidence.py:64-73`; the exception twin
follows `execution/cost_registry.py:42-47` — no default, no nearest match, no
silent pass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DeclineEvidenceMisuse(Exception):
    """Evidence was constructed in a way that cannot be checked."""


class DeclineUnclassified(Exception):
    """A decline was produced with no evidence at all.

    Distinct from `DeclineEvidenceMisuse`: that one means the evidence is
    malformed, this one means there is none. The two are kept apart because
    they call for different work — filling a form in, versus deciding what the
    decline actually is.
    """


class ScoredScenarioRemovedWithoutEvidence(Exception):
    """A scenario left the scored set by deletion rather than by decision.

    The narrow version of this defect is a decline carrying unfalsifiable
    prose. The wider one is that a scenario could be removed from scoring
    ENTIRELY by deleting one string from an allowlist — no evidence, no
    review, no diff a reader would recognise as a removal. §46.3 gives removal
    to engineering *"with evidence recorded at the time"* and puts it before a
    stage-exit review; a deletion that falls through to a generic reason
    satisfies neither.

    Raised at import, so a scenario cannot be dropped and the suite still run.
    """


class Route(Enum):
    """Which route in force resolves this decline.

    Five of the six name a route that exists outside this code — CLAUDE.md's
    R3, ARCH-06 §51, ARCH-06 §46.3, and Milestone 8's applicability register.
    The sixth records that no route has been chosen yet, which is a true
    statement about 79 of the 99 declines and is recorded rather than guessed.
    """

    #: Code lacks a mechanism the system should have. CLAUDE.md R3 build route.
    R3_MECHANISM_ABSENT = "R3_MECHANISM_ABSENT"
    #: The architecture appears silent or faulty. ARCH-06 §51 amendment route.
    ARCH_GAP_RAISED = "ARCH_GAP_RAISED"
    #: §46.3 removal grounds (a), (b) or (c).
    SCENARIO_DEFECT = "SCENARIO_DEFECT"
    #: §46.3 — sound, but not presently exercisable.
    BLOCKED = "BLOCKED"
    #: Milestone 8's universe-applicability register. NOT a §46 disposition —
    #: see the module note in `runtime/universe_applicability.py`.
    OUT_OF_SCOPE_REGISTER = "OUT_OF_SCOPE_REGISTER"
    #: Not yet classified. Constructible with a pointer only.
    UNCLASSIFIED = "UNCLASSIFIED"


#: §46.3 scopes its three removal grounds to (a), (b) and (c). A defect claim
#: that does not name which one is a claim nobody can check against the clause.
DEFECT_CASES = ("a", "b", "c")


def _blank(value) -> bool:
    return not str(value or "").strip()


@dataclass(frozen=True)
class DeclineEvidence:
    """Why a scenario cannot be scored, in checkable terms.

    Every field is either machine-checkable or explicitly marked as
    human-checkable in the design. Nothing here is decorative: a field that
    can be omitted will be, so the required ones raise at construction.
    """

    route: Route

    #: The run-record field the oracle reads whose absence or emptiness causes
    #: the decline. Checked against `Evaluation`/`RunRecord` — hard fail.
    record_field: Optional[str] = None

    #: Verbatim substring of the oracle's source: the branch that cannot fire,
    #: or that would record something false. Checked with `inspect.getsource`.
    oracle_branch: Optional[str] = None

    #: `"pkg.module:Symbol"` that would have to exist for this claim to stop
    #: being true. `None` means "nothing is absent" — which is a different
    #: statement from "I did not check", and the routes requiring it say so.
    absent_symbol: Optional[str] = None

    #: ARCH-06 sections read, mapped to what was found in each. The section
    #: numbers are checked against the manifest; the findings are not.
    sections_searched: tuple = ()

    #: What would clear it. Required when `route=BLOCKED` — §46.3's own words:
    #: *"A flagged scenario names what would unblock it."*
    unblocked_by: Optional[str] = None

    #: Where the gap was raised. Required when `route=ARCH_GAP_RAISED` — §51.3
    #: gives engineering the raise and the authority the ruling; a gap route
    #: with no raise is an assertion, not a route.
    raised_ref: Optional[str] = None

    #: Which of §46.3's removal grounds. Required when `route=SCENARIO_DEFECT`.
    defect_case: Optional[str] = None

    #: The Milestone 8 register entry. Required when
    #: `route=OUT_OF_SCOPE_REGISTER`.
    register_entry: Optional[str] = None

    #: Required when `route=UNCLASSIFIED`. Carries the pointer, and — where a
    #: claim was made and later refuted — the refuted claim itself, preserved
    #: rather than deleted so the record shows what was believed.
    note: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.route, Route):
            raise DeclineEvidenceMisuse(
                f"route {self.route!r} is not a Route. A decline whose route "
                "is a free string can name a route that does not exist, which "
                "is the failure this object was built to stop.")

        required = _REQUIRED_BY_ROUTE[self.route]
        for name in required:
            value = getattr(self, name)
            empty = _blank(value) if not isinstance(value, tuple) else not value
            if empty:
                raise DeclineEvidenceMisuse(
                    f"a {self.route.value} decline has an empty {name}. "
                    f"{_WHY_REQUIRED[name]}")

        if self.defect_case is not None and self.defect_case not in DEFECT_CASES:
            raise DeclineEvidenceMisuse(
                f"defect_case {self.defect_case!r} is not one of "
                f"{DEFECT_CASES}. §46.3 defines three removal grounds and a "
                "defect claim outside them cites no clause.")

        if self.absent_symbol is not None and ":" not in self.absent_symbol:
            raise DeclineEvidenceMisuse(
                f"absent_symbol {self.absent_symbol!r} is not a "
                "'pkg.module:Symbol' path. Prose here is what failed: C5's "
                "claim was unrefutable because nothing could try to import it.")

        for entry in self.sections_searched:
            if (not isinstance(entry, (tuple, list)) or len(entry) != 2
                    or _blank(entry[0]) or _blank(entry[1])):
                raise DeclineEvidenceMisuse(
                    f"sections_searched entry {entry!r} is not a "
                    "(section, what_was_found) pair. A section number with no "
                    "finding records that a file was opened, not that a "
                    "question was answered.")

    @property
    def is_classified(self) -> bool:
        return self.route is not Route.UNCLASSIFIED


#: Which fields each route cannot be constructed without. Kept as data rather
#: than as a chain of `if`s so the table can be read against §2 of the design
#: without tracing control flow.
_REQUIRED_BY_ROUTE = {
    Route.R3_MECHANISM_ABSENT: ("absent_symbol",),
    Route.ARCH_GAP_RAISED: ("sections_searched", "raised_ref"),
    Route.SCENARIO_DEFECT: ("oracle_branch", "defect_case"),
    Route.BLOCKED: ("unblocked_by",),
    Route.OUT_OF_SCOPE_REGISTER: ("register_entry",),
    Route.UNCLASSIFIED: ("note",),
}

_WHY_REQUIRED = {
    "absent_symbol": (
        "R3 builds a named gap. A mechanism-absent claim that names no symbol "
        "cannot be refuted when the mechanism arrives, which is exactly how "
        "C5 stayed on the books after `runtime/session_calendar.py` was built."),
    "sections_searched": (
        "An architecture-gap claim rests on having read the architecture. "
        "Fabricated §-citations have survived four documents deep in this "
        "programme, so the sections are recorded and checked."),
    "raised_ref": (
        "§51.3: engineering raises, the named governance authority rules. A "
        "gap route with no raise is an assertion, not a route."),
    "oracle_branch": (
        "§46.3(a) makes 'no branch of its oracle can fire' a removal ground, "
        "so the claim names the branch and the branch is checked against the "
        "oracle's own source."),
    "defect_case": (
        "§46.3 defines three removal grounds. A defect that names none cites "
        "no clause."),
    "unblocked_by": (
        "§46.3 BLOCKED: 'A flagged scenario names what would unblock it.' A "
        "blocked scenario nobody can unblock is UNCLASSIFIED, not BLOCKED."),
    "register_entry": (
        "The Milestone 8 register is the authority for this route; the entry "
        "is named so the two cannot drift apart."),
    "note": (
        "UNCLASSIFIED is a declaration of debt and must at least point at "
        "what is owed. Debt with no pointer reads as a settled finding."),
}
