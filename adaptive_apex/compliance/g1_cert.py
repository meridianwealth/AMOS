"""
G1-CERT — the gate on the claim "Sharia-compliant".

Ratified 2026-07-30 by the ARCH-06 amendment "Sharia-Screened / Sharia-Compliant
Claim Split" (vault `03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-
Split.md`). §43's G1 is redefined by that amendment and G1-CERT is added
alongside it. The two are not the same gate and do not test the same thing:

    G1        approves that each instrument carries a Sharia **screening**
              record — a named, versioned, sourced methodology, consistently
              applied, at evidence tier S1-S4. Engineering can satisfy it.
    G1-CERT   is required before the term "Sharia-compliant" (or equivalent)
              is asserted to any party outside the engineering team. Only a
              named, appointed Sharia authority can satisfy it.

**G1-CERT is claim-triggered, not stage-triggered.** This is the load-bearing
design decision and it is deliberate (amendment §1). Tying certification to
Stage 4 would have placed it past the edge of anything built or scheduled —
Stage 4 / A5 is recorded in the Milestone 6 ledger entry as deferred with no
path built — which is functionally the same as deleting the requirement. It
also runs backwards: the authority ladder escalates review as risk escalates,
so gating certification at the top of it would give the highest-authority tier
the *least* Sharia scrutiny. What matters is which claim is being made and who
relies on it, so that is what this module tests.

**Two trigger conditions, both from the amendment, and the second is broader
than the first.**

  1. §3 — "Sharia-compliant" is asserted to a party outside the engineering
     team: investor materials, counterparty disclosures, marketing, regulatory
     filings, any external-facing surface.
  2. §7 — outside capital enters. §7's boundary condition names this on equal
     footing with the first: *"If either condition changes before Stage 3 —
     outside capital enters, or 'compliant' is asserted to anyone outside
     engineering — G1-CERT correctly begins blocking at that moment."*

Condition 2 is in mild tension with §2, which permits the *screened* claim to
appear "in any external material, as long as it is not misrepresented as
certification" — read alone, that would allow outside capital under a
screened-only claim. §7 is the more specific and later statement and it is
also the conservative direction (the gate fires more, never less), so §7's
stated default is what this module implements. **Flagged as a governance call,
not settled here** — it belongs to whoever adjudicates the two sections
against each other, and it is recorded in the ledger addendum for this
amendment rather than resolved in code.

While neither condition holds, G1-CERT is dormant: it blocks nothing, and its
dormancy is a fact about the current position rather than a property of any
stage number. `tests/test_g1_cert.py` proves both halves — that it does not
fire where Apex actually stands, and that it does fire the moment external
reliance is declared. A gate that has never been shown to fire and a gate that
cannot fire look identical from a passing test, which is the distinction the
M9 false-PASS sweep exists to keep visible.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional

from adaptive_apex.compliance.eligibility_registry import (
    CertificationLevel,
    EligibilityRegistry,
    build_default_registry,
)


class ComplianceClaim(str, Enum):
    """Which claim AMOS is making about its Sharia position."""
    NONE = "NONE"            # no claim asserted anywhere
    SCREENED = "SCREENED"    # factual, referenced, needs no external ruling
    COMPLIANT = "COMPLIANT"  # certification — only an appointed authority


class Audience(str, Enum):
    """Who the claim is made to. The engineering team is not an outside party
    to its own work; everyone else is."""
    ENGINEERING = "ENGINEERING"
    EXTERNAL = "EXTERNAL"


class ClaimPostureMisuse(Exception):
    """Caller broke the contract — same posture as `RegistryMisuse`."""


# Amendment §4: no generated output may render a non-CERTIFIED record as
# certification. What the scan below looks for is the **assertion form** of the
# claim, not every English use of the word.
#
# The distinction is load-bearing and was arrived at by getting it wrong first.
# A bare substring scan for "compliant" flags this very amendment's own
# corrective prose — "*Screened*, not *compliant*", "the screened/compliant
# claim split" — which are the sentences doing the right thing. A scan whose
# first action is to condemn its own remedy trains its readers to disable it.
#
# So: the compound claim ("Sharia-compliant", "Shariah certified"), or a
# predicate asserting it ("is compliant", "fully compliant"), and never where a
# negator immediately precedes it.
CLAIM_PATTERNS = (
    r"shari[a'’]?a?h?[\s\-–—]*compliant",
    r"shari[a'’]?a?h?[\s\-–—]*certified",
    r"\b(?:is|are|was|were|remains?|stays?|fully|certified|deemed|verified)"
    r"\s+compliant\b",
    r"\bcompliant\s+with\s+shari",
)

# Looked for in the ~40 characters preceding a match. "not compliant" and
# "non-compliant" are discussions of the claim, not assertions of it.
NEGATORS = (r"\bnot\b", r"\bnon[\s\-–—]", r"\bnever\b", r"\bno\b",
            r"\brather than\b", r"\bwithout\b", r"\bcannot\b", r"\bisn['’]t\b",
            r"\baren['’]t\b")

_CLAIM_RE = re.compile("|".join(CLAIM_PATTERNS), re.IGNORECASE)
_NEGATOR_RE = re.compile("|".join(NEGATORS), re.IGNORECASE)
_NEGATION_WINDOW = 40


@dataclass(frozen=True)
class ClaimPosture:
    """What claim is being made, to whom, and whose capital is exposed.

    Defaults are Apex's honest current position, so an omitted field never
    reads as a stronger claim than one actually made — the same posture
    `get_governance_config` takes with the progression axes.
    """
    claim: ComplianceClaim = ComplianceClaim.NONE
    audience: Audience = Audience.ENGINEERING
    external_capital: bool = False
    # Where the claim appears, for the audit trail. Never load-bearing: a
    # posture that names no surface is not thereby exempt.
    surfaces: tuple = ()


@dataclass(frozen=True)
class G1CertVerdict:
    """The answer, with every reason it blocked.

    `triggered` and `blocks` are separate on purpose. A triggered G1-CERT that
    finds every record CERTIFIED permits — that is the gate passing, not the
    gate being dormant, and an audit trail that conflated the two could not
    tell an approved external claim from one that was never made.
    """
    triggered: bool
    blocks: bool
    trigger_reasons: tuple = ()
    blocking_reasons: tuple = ()
    uncertified_records: tuple = ()

    def summary(self) -> str:
        if not self.triggered:
            head = "G1-CERT: dormant — no external reliance on a compliance claim"
        elif self.blocks:
            head = "G1-CERT: REQUIRED and NOT SATISFIED — the claim is blocked"
        else:
            head = "G1-CERT: required and satisfied"
        lines = [head]
        for r in self.trigger_reasons:
            lines.append(f"    triggered by: {r}")
        for r in self.blocking_reasons:
            lines.append(f"    blocked by  : {r}")
        return "\n".join(lines)


def evaluate_g1_cert(
    posture: ClaimPosture,
    registry: Optional[EligibilityRegistry] = None,
) -> G1CertVerdict:
    """Resolve G1-CERT against a declared claim posture.

    Pure, reads no clock, and takes the registry as a parameter — a governance
    answer that varied with the wall clock could not be replayed, which is the
    same rule `AuthorityModel.resolve` follows.
    """
    if not isinstance(posture, ClaimPosture):
        raise ClaimPostureMisuse(
            f"G1-CERT needs a declared ClaimPosture, got {type(posture).__name__}. "
            "There is no default posture: what claim is being made and to whom "
            "is exactly the thing this gate cannot infer.")

    reg = registry if registry is not None else build_default_registry()

    triggers: list = []
    # §3 — the claim itself, asserted outside engineering.
    if posture.claim is ComplianceClaim.COMPLIANT and posture.audience is Audience.EXTERNAL:
        surfaces = ", ".join(posture.surfaces) if posture.surfaces else "unnamed surface"
        triggers.append(
            f"EXTERNAL_COMPLIANCE_CLAIM — 'Sharia-compliant' asserted outside "
            f"the engineering team ({surfaces})")
    # §7's boundary condition — outside capital, independently of the wording.
    if posture.external_capital:
        triggers.append(
            "EXTERNAL_CAPITAL — capital other than the architect's own is "
            "exposed, so a party outside engineering relies on the Sharia basis")

    if not triggers:
        # Dormant. Note what is *not* checked here: the certification level of
        # any record. §7 is explicit that the INCOMPLETE flag being up is not
        # what G1-CERT tests for — only external reliance is — so a fully
        # INCOMPLETE register leaves the gate dormant exactly as a fully
        # CERTIFIED one would.
        return G1CertVerdict(triggered=False, blocks=False)

    uncertified = tuple(
        f"{asset}@{venue} is {rec.certification_level.value}"
        for (asset, venue), rec in sorted(reg.records.items())
        if rec.certification_level is not CertificationLevel.CERTIFIED
    )

    blocking: list = []
    if not reg.records:
        blocking.append(
            "the eligibility register is empty — nothing has been certified "
            "because nothing has been recorded")
    if uncertified:
        blocking.append(
            f"{len(uncertified)} of {len(reg.records)} records are not "
            "CERTIFIED: " + "; ".join(uncertified))

    return G1CertVerdict(
        triggered=True,
        blocks=bool(blocking),
        trigger_reasons=tuple(triggers),
        blocking_reasons=tuple(blocking),
        uncertified_records=uncertified,
    )


# ------------------------------------------------- generated-output enforcement


def find_compliance_claims(text: str) -> tuple:
    """Every line of `text` that *asserts* compliance or certification.

    Amendment §4 asks for this structurally rather than by convention: no
    downstream code, report or external document may render a SCREENED or
    INCOMPLETE record as "compliant". A convention is not checkable; a scan is.

    **What this does not do, stated so nobody relies on more than it gives.**
    It matches the assertion forms in `CLAIM_PATTERNS` and skips negated ones.
    A phrasing that claims certification without those words — "approved by our
    scholars", "religiously cleared" — passes it. This is a backstop against
    the careless phrasing, not a substitute for §6's human sweep, and the
    amendment's own §6 keeps that sweep in the process for exactly this reason.
    """
    hits: list = []
    for n, line in enumerate(text.splitlines(), 1):
        for match in _CLAIM_RE.finditer(line):
            window = line[max(0, match.start() - _NEGATION_WINDOW):match.start()]
            if _NEGATOR_RE.search(window):
                continue
            hits.append(f"line {n}: {line.strip()}")
            break
    return tuple(hits)


def assert_no_uncertified_compliance_claim(
    surfaces: Iterable, registry: Optional[EligibilityRegistry] = None
) -> tuple:
    """Scan `(name, text)` pairs and return every offending claim found.

    Returns an empty tuple when the surfaces are clean. Exempt only while every
    record in the register is CERTIFIED — at which point the claim is true and
    saying so is not a misrepresentation.
    """
    reg = registry if registry is not None else build_default_registry()
    all_certified = bool(reg.records) and all(
        r.certification_level is CertificationLevel.CERTIFIED
        for r in reg.records.values()
    )
    if all_certified:
        return ()

    offences: list = []
    for name, text in surfaces:
        for hit in find_compliance_claims(text):
            offences.append(f"{name}: {hit}")
    return tuple(offences)


# ------------------------------------------------------- Apex's own position

# Apex's honest current claim posture, the counterpart to
# `governance.authority.APEX_DECLARED_POSITION`. Own capital only, no claim of
# any kind asserted outside the engineering team.
#
# Like the governance declaration, this is **descriptive, not load-bearing**.
# Declaring `claim: NONE` here does not make it true — what makes it true is
# that no generated output asserts otherwise, which is a separate, checkable
# fact and is what `tests/test_g1_cert.py` actually verifies. A declaration
# that could not be contradicted by evidence would be worth nothing.
APEX_DECLARED_CLAIM_POSTURE = ClaimPosture(
    claim=ComplianceClaim.NONE,
    audience=Audience.ENGINEERING,
    external_capital=False,
    surfaces=(),
)


def _coerce(enum_cls, value, field_name: str):
    """Enum coercion that raises on an unknown value rather than defaulting —
    the same posture as `governance.authority._coerce`."""
    try:
        return enum_cls(value)
    except ValueError as exc:
        permitted = [m.value for m in enum_cls]
        raise ClaimPostureMisuse(
            f"compliance config: {field_name}={value!r} is not a recognised "
            f"{enum_cls.__name__}. Permitted: {permitted}"
        ) from exc


def posture_from_config(compliance: dict) -> ClaimPosture:
    """Build a declared claim posture from `config/system.yaml`'s
    `compliance:` block."""
    return ClaimPosture(
        claim=_coerce(ComplianceClaim, compliance.get("claim", "NONE"), "claim"),
        audience=_coerce(Audience, compliance.get("audience", "ENGINEERING"), "audience"),
        external_capital=bool(compliance.get("external_capital", False)),
        surfaces=tuple(compliance.get("surfaces") or ()),
    )
