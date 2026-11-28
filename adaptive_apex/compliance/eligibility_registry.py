"""
AMOS eligibility registry.

The single place an eligibility question is answered, built to the AMOS status
model, evidence hierarchy and five-level tradability test.

Ported from the Meridian reference `eligibility_registry/eligibility_registry.py`
(AMOS section 4-7, DR02). Structure is unchanged; the one adaptation to Apex is
lower-cased venue identifiers (`"kraken"`, not `"KRAKEN"`), matching every other
venue string already in the codebase (`InstrumentSpec.venue`, the cost registry).

Same three rules as the cost registry:
  1. Asked about an asset it has no record for, it raises. No default.
  2. Every answer carries a date. An expired record is not eligibility.
  3. What it does not know is declared, not filled in.

Plus one specific to this domain:
  4. No record can reach APPROVED without a named ruling authority. Until a
     Sharia authority is appointed that field is empty everywhere, so no
     record reaches APPROVED and none reaches CERTIFIED.

     Note this no longer blocks **G1**, and did until 2026-07-30. The
     amendment below moved the ruling requirement off G1 and onto G1-CERT;
     what an empty `ruling_authority` blocks now is the *compliance claim*,
     not the *screening gate*. See `g1_ready()`.

**Amendment, 2026-07-30 — the screened/compliant claim split.** The ratified
ARCH-06 amendment (vault `03-decisions/ARCH06-Amendment-Sharia-Screened-
Compliant-Split.md`) separates two claims this module previously conflated:

  * **Sharia-screened** — a named, versioned, sourced methodology applied
    consistently and recorded here. Engineering can make this true.
  * **Sharia-compliant** — a named, appointed Sharia authority reviewed these
    specific instruments and ruled them compliant. Only that authority can
    make this true, and `ruling_authority` is the only field that records it.

`CertificationLevel` below carries that distinction on every record, so a
downstream reader is never left inferring certification from the presence of a
screening record. Nothing in this module renders a non-`CERTIFIED` record as
"compliant" — see `compliance/g1_cert.py`, which is the gate on that claim.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from typing import Optional
from enum import Enum


class Status(str, Enum):
    """AMOS section 5. Order matters: later values are more restrictive."""
    APPROVED = "APPROVED"
    CONDITIONAL = "CONDITIONAL"
    REVIEW = "REVIEW"
    BLOCK_NEW = "BLOCK_NEW"
    HUMAN_ACTION_REQUIRED = "HUMAN_ACTION_REQUIRED"
    REJECTED = "REJECTED"
    LEGAL_FREEZE = "LEGAL_FREEZE"
    EXPIRED = "EXPIRED"


# AMOS section 5: which statuses permit NEW exposure
PERMITS_NEW_EXPOSURE = {Status.APPROVED, Status.CONDITIONAL}

# AMOS section 5 + section 6: which permit ordinary strategy disposal.
# Everything except HUMAN_ACTION_REQUIRED and LEGAL_FREEZE. Note this is
# permission to sell, never an instruction — see no_auto_exit below.
PERMITS_DISPOSAL = set(Status) - {Status.HUMAN_ACTION_REQUIRED, Status.LEGAL_FREEZE}


class Evidence(str, Enum):
    """AMOS section 4."""
    S1 = "S1"   # clear mainstream position — applies automatically
    S2 = "S2"   # recognised collective standard — needs stored source+version
    S3 = "S3"   # recognised national collective ruling — exception pathway
    S4 = "S4"   # recorded house determination — time-limited, reviewable
    S5 = "S5"   # unresolved or conflicting — no new exposure


class CertificationLevel(str, Enum):
    """Amendment §4. What claim this record actually supports.

    Deliberately *not* derived from `Status`. A record can be CONDITIONAL and
    perfectly screened, or APPROVED and still uncertified — status answers
    "may exposure open", certification answers "whose claim is this".
    """
    INCOMPLETE = "INCOMPLETE"   # no ruling authority yet — the honest default
    SCREENED = "SCREENED"       # methodology-based, sourced; no ruling required
    CERTIFIED = "CERTIFIED"     # ruling_authority populated, real review occurred


# Amendment §4: "`SCREENED` requires a stored `source_ref` (standard name +
# version) at evidence tier S2 or above."
#
# Read numerically — S2, S3, S4 — not by strength. The two readings conflict
# because S1 is the *strongest* tier in AMOS section 4, so "S2 or above" read
# as strength would mean {S1, S2} and would exclude S4. It cannot: the
# amendment's own worked example is the interim BTC-USD/Kraken record, which
# is S4, and the work order directs that record to SCREENED. So the numeric
# reading is the only one consistent with the instruction it accompanies.
#
# The consequence, stated rather than buried: an **S1** record cannot be
# SCREENED under this rule. That is arguably wrong — S1 is "clear mainstream
# position, applies automatically", which is stronger evidence than S4, not
# weaker — but S1 also stores no source to cite, and SCREENED's whole content
# is "here is the sourced methodology". No S1 record exists in the build, so
# nothing is blocked today. Flagged for the appointed authority to confirm.
SCREENED_EVIDENCE_TIERS = (Evidence.S2, Evidence.S3, Evidence.S4)


# Bare titles and honorifics. A `ruling_authority` built only from these names
# nobody — see `_validate_ruling_authority`.
_HONORIFICS = frozenset({
    "mr", "mrs", "ms", "miss", "dr", "prof", "professor", "sir", "madam",
    "sheikh", "shaikh", "shaykh", "sheik", "mufti", "maulana", "mawlana",
    "molana", "mullah", "imam", "qadi", "qadhi", "ustadh", "ustaz", "hafiz",
    "alim", "allamah", "haji", "hajji", "rev", "the", "and", "of",
})

# A credential/affiliation has to be introduced by one of these. Requiring an
# explicit separator keeps the guard checkable rather than a judgement call
# about whether a given string "looks like" an affiliation.
_CREDENTIAL_SEPARATORS = (",", "—", "–", " - ", "(", ";", "/")


class EligibilityAbsent(Exception):
    """No record for this asset. Deliberately fatal."""


class EligibilityNotYetAssessed(EligibilityAbsent):
    """The record exists but did not exist yet on the date asked about.

    A subclass of `EligibilityAbsent` on purpose: for the date in question
    there IS no record, and every caller already written to fail closed on an
    absent record fails closed on this too. Callers that want to distinguish
    "never assessed" from "not assessed yet" can catch this first.

    Added 2026-08-06 (open item #48, ruled by Hussain). The registry enforced
    `expires_on` and never `assessed_on`, so a screening performed in May 2026
    answered `CONDITIONAL, may_open_new=True` for a decision dated 2017 —
    silently, with no exclusion recorded. The expiry worked; the floor did not
    exist. This mirrors `CostScheduleAbsent`: no default, no nearest match, no
    silent answer.
    """


class RegistryMisuse(Exception):
    """Caller broke the contract."""


@dataclass
class Levels:
    """AMOS section 7 — the five-level tradability test."""
    underlying: bool = False
    instrument: bool = False
    contract: bool = False
    venue_account: bool = False
    possession_rule: bool = False

    def failing(self) -> list:
        return [k for k, v in self.__dict__.items() if not v]

    def all_pass(self) -> bool:
        return not self.failing()


@dataclass
class EligibilityRecord:
    asset_id: str
    venue: str
    status: Status
    evidence: Evidence
    levels: Levels

    assessed_on: date
    expires_on: date

    # AMOS section 4 / DR02 safeguard S1.
    # Empty until a Sharia authority is appointed. APPROVED is unreachable
    # while this is empty, so the interim register cannot become the basis.
    ruling_authority: Optional[str] = None
    source_ref: Optional[str] = None          # required for S2/S3

    # Amendment §4. INCOMPLETE is the real default, not a transient value some
    # later stage clears: it is the accurate description of "no scholar has
    # reviewed this yet", and it stays displayed for as long as that is true.
    certification_level: CertificationLevel = CertificationLevel.INCOMPLETE
    # CERTIFIED only. Confirms a named, credentialed authority reviewed *this*
    # instrument — never inherited from an existing engineering-judgment record.
    certification_note: Optional[str] = None

    conditions: list = field(default_factory=list)   # for CONDITIONAL
    reason_codes: list = field(default_factory=list)
    notes: str = ""

    def expired_on(self, as_of: date) -> bool:
        return as_of >= self.expires_on


@dataclass
class EligibilityAnswer:
    asset_id: str
    venue: str
    status: Status
    effective_status: Status              # after expiry and authority checks
    may_open_new: bool
    may_dispose: bool
    auto_exit_permitted: bool             # always False — AMOS section 6
    evidence: Evidence
    ruling_authority: Optional[str]
    assessed_on: date
    expires_on: date
    as_of: date
    reasons: list = field(default_factory=list)
    exclusions: list = field(default_factory=list)
    certification_level: CertificationLevel = CertificationLevel.INCOMPLETE

    def summary(self) -> str:
        # Amendment §4: no rendering of a non-CERTIFIED record may read as
        # certification. SCREENED is spelled out as what it is — a sourced
        # methodology, not a ruling — so a reader of this output cannot
        # mistake a complete screening record for scholarly approval.
        cert = self.certification_level
        if cert is CertificationLevel.CERTIFIED:
            cert_line = "CERTIFIED — reviewed by the named ruling authority"
        elif cert is CertificationLevel.SCREENED:
            cert_line = "SCREENED — sourced methodology only, no ruling authority"
        else:
            cert_line = "INCOMPLETE — no ruling authority, nothing certified"
        lines = [f"{self.asset_id} @ {self.venue}: {self.effective_status.value}",
                 f"    new exposure : {'permitted' if self.may_open_new else 'BLOCKED'}",
                 f"    disposal     : {'permitted' if self.may_dispose else 'BLOCKED'}",
                 f"    evidence     : {self.evidence.value}",
                 f"    certification: {cert_line}",
                 f"    ruled by     : {self.ruling_authority or 'NOBODY — interim register'}"]
        for r in self.reasons:
            lines.append(f"    reason: {r}")
        for e in self.exclusions:
            lines.append(f"    EXCLUDED: {e}")
        return "\n".join(lines)


def _validate_named_authority(asset_id: str, value: str,
                              field_name: str = "ruling_authority") -> None:
    """Amendment §4 — the "Mr. Mufti" guard.

    The Approval Pack names its adjudicator as **"Mr. Mufti"**: two honorifics
    and no person. A string like that is not an identity, carries no
    credential and no affiliation, and cannot be checked by anyone later
    trying to establish that a real review happened. It is exactly the input
    this field must refuse, so it is refused at `register()` rather than
    caught in review — the same posture as the APPROVED-without-authority and
    S2/S3-without-source guards it sits alongside.

    Required shape: a name, then a separator, then the credential or
    affiliation that makes the name verifiable. For example

        "Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board"

    This is strict, and deliberately so: every record in the build carries
    `ruling_authority=None` today, so the only string this can ever reject is
    the first real one somebody enters, which is the one occasion strictness
    is worth having.
    """
    text = (value or "").strip()
    if not text:
        raise RegistryMisuse(
            f"{asset_id}: {field_name} was set to an empty string. Leave it "
            "None — an absent authority is recorded as absent, never as blank.")

    separator = next((s for s in _CREDENTIAL_SEPARATORS if s in text), None)
    if separator is None:
        raise RegistryMisuse(
            f"{asset_id}: {field_name} {value!r} carries no credential or "
            "affiliation. Required shape is '<name>, <credential/affiliation>' "
            "— e.g. 'Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board'. A "
            "name or title alone is not a verifiable identity (amendment §4).")

    name_part, _, credential_part = text.partition(separator)
    name_tokens = [t.strip(".,'\"()").lower() for t in name_part.split()]
    name_tokens = [t for t in name_tokens if t]

    if not any(t not in _HONORIFICS for t in name_tokens):
        raise RegistryMisuse(
            f"{asset_id}: {field_name} {value!r} names nobody — every word "
            "of it is a title or honorific. 'Mr. Mufti' is the case this guard "
            "exists for: a title is not an individual, and a record cannot be "
            "CERTIFIED against one (amendment §4).")

    if len(credential_part.strip(" -—–(),;/")) < 3:
        raise RegistryMisuse(
            f"{asset_id}: {field_name} {value!r} opens a credential clause "
            "and leaves it empty. State the appointing institution or the "
            "credential that makes this authority checkable.")


def _validate_ruling_authority(asset_id: str, value: str) -> None:
    """The Sharia-ruling call site. Kept as its own name because populating
    `ruling_authority` is a categorically different act from naming a
    governance signatory, even though the string has to satisfy the same
    shape — see `InterimHoldPolicy.accepted_by`."""
    _validate_named_authority(asset_id, value, "ruling_authority")


class EligibilityRegistry:
    def __init__(self, traded_universe: Optional[frozenset] = None):
        """`traded_universe` scopes `g1_ready()` per ARCH-06 §43, which asks
        about "each instrument in the **traded universe**", not every record
        the registry happens to hold.

        `None` means "not configured", and is deliberately NOT the same as
        "empty". Unconfigured falls back to checking every record — the
        conservative direction, since it can only report more blockers, never
        fewer. A missing config key must not be able to make a gate look
        readier than it is. Ratified 2026-08-05 (Option 1).
        """
        self._records: dict = {}
        self._lookups: list = []
        self._traded_universe = traded_universe

    def register(self, r: EligibilityRecord) -> None:
        if r.status == Status.APPROVED and not r.ruling_authority:
            raise RegistryMisuse(
                f"{r.asset_id}: cannot register APPROVED with no ruling authority. "
                "Interim screening may reach CONDITIONAL or REVIEW; APPROVED "
                "requires a named Sharia authority.")
        if r.evidence in (Evidence.S2, Evidence.S3) and not r.source_ref:
            raise RegistryMisuse(
                f"{r.asset_id}: evidence {r.evidence.value} requires a stored "
                "source reference and version.")
        if r.expires_on <= r.assessed_on:
            raise RegistryMisuse(f"{r.asset_id}: expiry must follow assessment")

        # ---- amendment §4, the certification claim
        if r.ruling_authority is not None:
            _validate_ruling_authority(r.asset_id, r.ruling_authority)

        if r.certification_level is CertificationLevel.SCREENED:
            if not r.source_ref:
                raise RegistryMisuse(
                    f"{r.asset_id}: SCREENED requires a stored source reference "
                    "— the named, versioned standard the screening was applied "
                    "from. Without it the claim is unsourced, which is what "
                    "INCOMPLETE is for.")
            if r.evidence not in SCREENED_EVIDENCE_TIERS:
                raise RegistryMisuse(
                    f"{r.asset_id}: SCREENED requires evidence tier "
                    f"{'/'.join(e.value for e in SCREENED_EVIDENCE_TIERS)}; "
                    f"this record is {r.evidence.value}.")

        if r.certification_level is CertificationLevel.CERTIFIED:
            if not r.ruling_authority:
                raise RegistryMisuse(
                    f"{r.asset_id}: CERTIFIED requires a named ruling "
                    "authority. Certification is that authority's claim, not "
                    "the register's.")
            if not (r.certification_note or "").strip():
                raise RegistryMisuse(
                    f"{r.asset_id}: CERTIFIED requires a certification note "
                    "confirming that this named authority reviewed *this* "
                    "instrument. A note is what stops certification being "
                    "inherited from an existing engineering-judgment record "
                    "by adding a name to it (amendment §4).")

        self._records[(r.asset_id, r.venue)] = r

    def resolve(self, *, asset_id: str, venue: str, as_of: date) -> EligibilityAnswer:
        if not isinstance(as_of, date):
            raise RegistryMisuse("as_of date is required on every lookup")

        rec = self._records.get((asset_id, venue))
        if rec is None:
            # Rule 1. Note this is NOT "ineligible" — it is "no record".
            raise EligibilityAbsent(
                f"No eligibility record for {asset_id} at {venue}. "
                "Absence of a record is not eligibility, and no default is applied.")

        # The LOWER date bound, symmetrical with `expired_on` below (open item
        # #48, ruled 2026-08-06). A screening cannot answer for a date before
        # it was performed. Deliberately a raise and not a status: an answer of
        # any kind here would be the registry guessing what it would have said
        # nine years ago, and `may_open_new=False` would still be a claim it
        # had assessed the question and declined.
        if as_of < rec.assessed_on:
            raise EligibilityNotYetAssessed(
                f"No eligibility record for {asset_id} at {venue} as of "
                f"{as_of}: the record was assessed on {rec.assessed_on}, "
                f"{(rec.assessed_on - as_of).days} day(s) later. A screening "
                "does not apply backwards. No default is applied and no "
                "nearest match is substituted.")

        reasons, exclusions = [], []
        effective = rec.status

        # Expiry outranks the stored status — AMOS section 5, EXPIRED.
        if rec.expired_on(as_of):
            effective = Status.EXPIRED
            reasons.append(
                f"record expired {(as_of - rec.expires_on).days} day(s) ago "
                f"(assessed {rec.assessed_on}, expiry {rec.expires_on})")

        # S5 blocks new exposure regardless of stored status — section 4.
        if rec.evidence == Evidence.S5 and effective in PERMITS_NEW_EXPOSURE:
            effective = Status.REVIEW
            reasons.append("evidence S5: unresolved or conflicting")

        if rec.ruling_authority is None:
            # Corrected 2026-07-30, alongside the G1 rewire. This read "cannot
            # support G1" — true before the screened/compliant amendment, false
            # after it, and it stayed on every answer the registry produced for
            # long enough to contradict `g1_ready()` returning True. G1 approves
            # the screening record; the ruling requirement moved to G1-CERT.
            #
            # Worded to state what the empty field actually costs, and framed so
            # it cannot itself read as a compliance claim — this text reaches
            # `EligibilityAnswer.summary()`, which is one of the surfaces
            # `tests/test_g1_cert.py` scans.
            exclusions.append(
                "no Sharia authority appointed — nothing on this record is "
                "certified. G1 approves the screening record and does not "
                "require this field; G1-CERT does, and cannot be satisfied "
                "while it is empty")

        may_open = effective in PERMITS_NEW_EXPOSURE and not rec.expired_on(as_of)
        if effective == Status.CONDITIONAL and not rec.conditions:
            may_open = False
            reasons.append("CONDITIONAL with no conditions recorded")

        if not rec.levels.all_pass():
            may_open = False
            reasons.append(
                "tradability levels failing: " + ", ".join(rec.levels.failing()))

        ans = EligibilityAnswer(
            asset_id=asset_id, venue=venue, status=rec.status,
            effective_status=effective, may_open_new=may_open,
            may_dispose=effective in PERMITS_DISPOSAL,
            auto_exit_permitted=False,          # AMOS section 6, always
            evidence=rec.evidence, ruling_authority=rec.ruling_authority,
            assessed_on=rec.assessed_on, expires_on=rec.expires_on, as_of=as_of,
            reasons=reasons, exclusions=exclusions,
            certification_level=rec.certification_level,
        )
        self._lookups.append({"asset": asset_id, "venue": venue, "as_of": as_of,
                              "result": effective.value})
        return ans

    # ---- gate support

    def g1_ready(self) -> tuple:
        """Is the registry evidence for **G1** complete?

        Returns (ready, blocking_reasons).

        §43, as redefined by the ratified screened/compliant amendment and
        rewired here on 2026-07-30:

            G1 approves that each instrument in the traded universe carries a
            Sharia SCREENING record — a named, versioned, sourced methodology
            consistently applied — recorded in the eligibility registry with
            evidence tier S1-S4. G1 does NOT require `ruling_authority` to be
            populated, and does not by itself authorize the claim
            "Sharia-compliant."

        So this tests for **screening records, not rulings**. The ruling
        requirement did not disappear; it moved to G1-CERT
        (`compliance/g1_cert.py`), which fires on external reliance rather
        than on any stage.

        **What "ready" means here, and what it does not.** It means the
        registry evidence G1 asks for is in place. It is **not** a statement
        that G1 has been passed. Gates are conferred by a governance authority
        and recorded in `config/system.yaml`'s `gates_passed`, which ships
        empty; nothing in this module can confer one, and a caller that read a
        True here as "G1 passed" would be making exactly the error the
        authority model's "a declared stage is not self-certifying" rule
        exists to prevent.

        **Consequence of the rewire, stated plainly because it is the point of
        the change and is easy to miss.** Under the pre-amendment rule this
        method could not return True: `ruling_authority` is `None` on every
        record and no authority is appointed, so G1 was unsatisfiable by
        construction. It is now satisfiable, and against the shipped register
        it is satisfied — the interim BTC-USD/Kraken record is SCREENED with
        the Approval Pack stored as its `source_ref`. That is the amendment
        working as intended: screening is something engineering can complete,
        and it has been. **It also means open item #10's stated reason for
        being dormant is now obsolete** — see the ledger addendum dated
        2026-07-30 that records this change.

        Why `certification_level` and not a re-derivation from `evidence` +
        `source_ref`: the certification level is the field that records which
        claim a record supports, and `register()` already enforces what
        SCREENED requires. Re-deriving "is this screened" here would create a
        second definition of screening that could drift from the first, which
        is R-002's exact shape and the defect this programme exists to fix.
        """
        blockers = []

        # ARCH-06 §43 scopes G1 to "each instrument in the traded universe",
        # which the docstring above already states. Until 2026-08-05 this
        # method iterated EVERY record regardless, so a record held for a
        # one-off probe trade (SPUS) or a not-yet-wired candidate (ISUS)
        # counted against a gate about what Apex actually trades. Code moved
        # to match the architecture, per architecture-first; the docstring was
        # already correct and is unchanged.
        #
        # `None` = unconfigured, and falls back to every record. That is the
        # conservative direction: it can only ever surface MORE blockers.
        # Reversing it would let a missing config key quietly shrink the
        # question until the gate passed on nothing.
        scoped = {
            k: r for k, r in self._records.items()
            if self._traded_universe is None or k[0] in self._traded_universe
        }

        # An instrument named in the traded universe with no record at all is
        # a gap the gate must see. Silence here would be the inverse of the
        # defect above — scoping the question down to the records that happen
        # to exist, rather than up to the instruments actually traded.
        if self._traded_universe is not None:
            have = {k[0] for k in self._records}
            missing = sorted(self._traded_universe - have)
            if missing:
                blockers.append(
                    f"{len(missing)} traded-universe instrument(s) have no "
                    f"eligibility record at all: {', '.join(missing)}")

        # The noun reflects what was ACTUALLY checked. Calling these
        # "traded-universe records" when no universe is configured would
        # describe a scoping that did not happen.
        noun = "records" if self._traded_universe is None else "traded-universe records"

        unscreened = [
            k for k, r in scoped.items()
            if r.certification_level is CertificationLevel.INCOMPLETE
        ]
        if unscreened:
            blockers.append(
                f"{len(unscreened)} of {len(scoped)} {noun} carry no "
                "screening record — no sourced, versioned methodology is "
                "stored against them")

        # §43 names the admissible tiers as S1-S4. SCREENED already excludes
        # S5 at registration, but CERTIFIED carries no tier guard, so without
        # this a record could be ruled on while its evidence was still
        # recorded as unresolved or conflicting.
        # Scoped identically to the screening check above — §43's tier
        # requirement is about traded-universe instruments too, and leaving
        # this unscoped would reintroduce the same defect one clause later.
        unresolved = [
            k for k, r in scoped.items() if r.evidence is Evidence.S5
        ]
        if unresolved:
            blockers.append(
                f"{len(unresolved)} of {len(scoped)} {noun} sit at "
                "evidence S5 (unresolved or conflicting); §43 admits S1-S4")

        if not self._records:
            blockers.append("register is empty")
        return (not blockers), blockers

    @property
    def records(self) -> dict:
        """A copy of the register, keyed `(asset_id, venue)`.

        A copy rather than the mapping itself: G1-CERT and any other reader
        needs to see what is registered, and none of them should be able to
        register anything by mutating what they were handed.
        """
        return dict(self._records)

    @property
    def lookup_trail(self) -> list:
        return list(self._lookups)


# ------------------------------------------- DR02: the unverified-hold period


@dataclass(frozen=True)
class UnverifiedHoldRuling:
    """DR02's carried item 2 — the maximum unverified-hold period.

    **Unset is represented by the absence of this object, never by a sentinel
    number.** A `max_days=0` or `max_days=-1` standing for "not yet ruled"
    would be a second meaning in one field, and something downstream would
    eventually compare against it as though it were a real period.

    Carries its own ruling authority for the same reason APPROVED does: DR02
    lists this as item 2 of what is *"carried to the Sharia authority on
    appointment"*, so a period set by anyone else is not the thing DR02 is
    waiting for. The authority string goes through the same guard as every
    other, so a bare title cannot set it either.
    """
    max_days: int
    ruling_authority: str
    ruled_on: date

    def __post_init__(self) -> None:
        if not isinstance(self.max_days, int) or isinstance(self.max_days, bool):
            raise RegistryMisuse(
                "unverified-hold period must be a whole number of days")
        if self.max_days <= 0:
            raise RegistryMisuse(
                f"unverified-hold period must be positive, got {self.max_days}. "
                "A zero or negative period is not a ruling — leave the ruling "
                "absent instead, which is what DR02 means by 'unset'.")
        _validate_ruling_authority("unverified-hold ruling", self.ruling_authority)


def unverified_hold_ruling() -> Optional[UnverifiedHoldRuling]:
    """The production answer: **None**.

    DR02 carries the maximum unverified-hold period to the Sharia authority as
    item 2 and no authority is appointed, so it is unruled. This returns None
    rather than a default because a default would *be* the ruling, made by
    whoever wrote the default.
    """
    return None


@dataclass(frozen=True)
class InterimHoldPolicy:
    """An operator-accepted interim standing in for the unruled period.

    **This is not a Sharia ruling and cannot become one.** It carries
    `accepted_by`, never `ruling_authority`, and nothing here populates that
    field on any record. The distinction is the same one the whole
    screened/compliant amendment turns on: an engineering or governance
    signatory can accept a *risk*, and only an appointed Sharia authority can
    issue a *ruling*. Collapsing the two is the "Mr. Mufti" defect wearing a
    different hat.

    **Why this is a coherent position and not just expedience.** G1-CERT is
    already dormant on exactly this reasoning — own capital, no external party,
    so the person bearing the risk is the person accepting it. The same
    argument carries here: DR02's R3 defers the hold period because nothing is
    owned before Stage 2; at Stage 2-3 something *is* owned, but only by the
    architect, and no one else is exposed to the consequence of holding it.

    **It expires.** DR02's own justification for wiring the condition into the
    gate is that "the deferral cannot outlive its own basis" — an override with
    no expiry would recreate precisely the problem the condition exists to
    prevent, one level up.
    """
    max_days: int
    accepted_by: str          # governance signatory — NOT a ruling authority
    accepted_on: date
    expires_on: date
    basis: str
    own_capital_only: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.max_days, int) or isinstance(self.max_days, bool):
            raise RegistryMisuse(
                "interim hold period must be a whole number of days")
        if self.max_days <= 0:
            raise RegistryMisuse(
                f"interim hold period must be positive, got {self.max_days}")
        if self.expires_on <= self.accepted_on:
            raise RegistryMisuse(
                "an interim hold policy must expire after it is accepted — an "
                "override with no live expiry is the thing DR02's condition "
                "exists to prevent")
        if not self.own_capital_only:
            raise RegistryMisuse(
                "the interim hold policy is accepted on an own-capital-only "
                "basis. Once capital other than the architect's own is "
                "exposed, the person bearing the risk is no longer the person "
                "accepting it, and only a Sharia authority's ruling will do.")
        _validate_named_authority(
            "interim hold policy", self.accepted_by, "accepted_by")

    def expired_on(self, as_of: date) -> bool:
        return as_of >= self.expires_on


# ---- the interim policy actually in force
#
# Accepted 2026-07-30 by the named governance authority, at his direction,
# after the alternatives were put to him: amend DR02's clause, or remove the
# condition. He chose the override, which is the only one of the three that
# neither edits a ratified Sharia decision record nor lets the code contradict
# one.
#
# **The number is sourced, not invented.** 30 calendar days is the Approval
# Pack v1.0 §6 escalation threshold for live unresolved verification
# ("target resolution within 10 business days; mandatory escalation at 30
# calendar days") — the closest thing to a hold limit anywhere in the
# programme's own screened-tier evidence. Engineering picking a number out of
# the air is exactly what this field must not contain.
#
# **The expiry is 2026-11-30**, which is both the Approval Pack §7 four-month
# review point and the interim BTC-USD/Kraken eligibility record's own expiry.
# The override cannot outlive the screening record it rides on.
INTERIM_HOLD_ACCEPTED_ON = date(2026, 7, 30)
INTERIM_HOLD_EXPIRES_ON = date(2026, 11, 30)
INTERIM_HOLD_MAX_DAYS = 30


def interim_hold_policy() -> Optional[InterimHoldPolicy]:
    """The interim policy in force, or None once it has been superseded."""
    return InterimHoldPolicy(
        max_days=INTERIM_HOLD_MAX_DAYS,
        accepted_by=(
            "Hussain, Chief Technology Officer — named governance authority "
            "for AMOS"),
        accepted_on=INTERIM_HOLD_ACCEPTED_ON,
        expires_on=INTERIM_HOLD_EXPIRES_ON,
        basis=(
            "own capital only, no external party exposed; 30 days taken from "
            "Approval Pack v1.0 §6's escalation threshold. Interim governance "
            "acceptance pending DR02 carried item 2 — NOT a Sharia ruling"),
    )


def g5_precondition_basis(ruling: Optional[UnverifiedHoldRuling] = None,
                          interim: Optional[InterimHoldPolicy] = None) -> tuple:
    """What G5's precondition rests on, **without applying any expiry.**

    Returns `(satisfied, reason, note, expires_on)`.

    Split out from `g5_ready` so the gate can hold the basis and check the
    expiry against each decision's own date. Baking the expiry answer in at
    model-construction time would freeze it at process start, and a bot
    running past 2026-11-30 would go on honouring an override that had lapsed
    hours or months earlier — the deferral outliving its basis, which is the
    one failure DR02's clause exists to prevent.

    Both this and `g5_ready` answer from here, so there is one statement of
    which basis applies.
    """
    # A real ruling always wins and does not expire — it is the thing DR02
    # asks for, not a stand-in for it.
    if ruling is not None:
        return True, "", "", None

    if interim is None:
        return False, (
            "DR02: the maximum unverified-hold period is unset. G5 authorises "
            "non-zero capital, which is the point R3's 'no capital before "
            "Stage 2' basis expires — the period must be ruled before then "
            "(DR02, carried to the Sharia authority as item 2)."
        ), "", None

    return True, "", (
        f"G5_PASSED_ON_INTERIM_OVERRIDE — {interim.max_days}-day interim hold "
        f"policy accepted by {interim.accepted_by} on {interim.accepted_on}, "
        f"expiring {interim.expires_on}. NOT a Sharia ruling; DR02 carried "
        f"item 2 remains unruled."
    ), interim.expires_on


def g5_ready(ruling: Optional[UnverifiedHoldRuling] = None,
             interim: Optional[InterimHoldPolicy] = None,
             as_of: Optional[date] = None) -> tuple:
    """DR02: *"G5 shall not pass while the maximum unverified-hold period is
    unset."* Returns `(ready, blocking_reasons, note)`.

    The complete, self-contained answer, expiry included. `note` is non-empty
    only when the pass came from the interim override, so a caller can record
    *how* G5 passed rather than only that it did — a pass on an override and a
    pass on a ruling must never look the same in an audit trail.

    Fail-closed throughout: no arguments means refused, and an expiring basis
    with no `as_of` to check it against means refused too.
    """
    satisfied, reason, note, expires_on = g5_precondition_basis(ruling, interim)
    if not satisfied:
        return False, [reason], ""
    if expires_on is None:
        return True, [], note
    if as_of is None:
        return False, [
            "an interim hold policy is in force but no `as_of` date was "
            "supplied, so its expiry could not be checked. Thread the decision "
            "date through `AuthorityRequest.as_of` — an override honoured "
            "without checking its expiry is an override with no expiry."
        ], ""
    if as_of >= expires_on:
        return False, [
            f"the interim hold policy expired {expires_on} and has not been "
            "replaced. DR02's carried item 2 is still unruled, so G5 refuses "
            "again — which is the expiry doing its job, not a fault."
        ], ""
    return True, [], note


def no_auto_exit(status_change_from: Status, status_change_to: Status) -> dict:
    """AMOS section 6 — a compliance change never generates a sell.

    Returns the permitted response to an eligibility downgrade.
    """
    return {
        "generate_sell_order": False,
        "block_new_exposure": status_change_to not in PERMITS_NEW_EXPOSURE,
        "report_position": True,
        "state_evidence": True,
        "recommend_action": True,
        "escalate": status_change_to in (Status.HUMAN_ACTION_REQUIRED,
                                         Status.LEGAL_FREEZE),
    }


# ----------------------------------------------------------------- interim list

# DR02 R1-R3 + S1/S2: the interim framework populated while the Sharia
# authority appointment (open item #1, longest lead time in the programme) is
# in progress. Two records as of 2026-07-31: BTC-USD at Kraken (Apex's only
# *traded* instrument) and SPUS at IBKR (registered for the open item #36
# cost-measurement probe trade only — not a screening of SPUS as a backtest
# candidate; see interim_spus_ibkr()'s own notes).
#
# Status/evidence/levels are an engineering judgment call, not a ruling:
# CONDITIONAL (interim, self-assessed, not yet a Sharia authority's APPROVED),
# evidence S4 (a recorded house determination — time-limited, reviewable),
# levels all passing. All-pass is Apex's *current* behavioural baseline —
# every existing call site and test already treats BTC-USD as approved
# (`sharia_approved=True` everywhere) — Milestone 5 closed the structural gap
# (raise-on-absence, and G1 unpassable *as G1 was then defined*) without newly
# restricting the one instrument Apex already trades; an actual level-by-level
# assessment is for the appointed authority, per DR02's carried-forward item 5.
#
# ruling_authority is deliberately None (DR02 S1). Until 2026-07-30 that was
# also what kept g1_ready() unpassable; it no longer is. DR02 S1's purpose
# survives the amendment intact but now bites in a different place — an empty
# ruling authority keeps this record out of APPROVED and out of CERTIFIED, and
# keeps G1-CERT unsatisfiable, so the interim list still cannot become the
# compliance basis. What it no longer does is block the *screening* gate.
#
# assessed_on matches the date Apex's cost registry became measured
# (2026-05-31, see execution/cost_registry.py) — the natural point this
# interim framework became meaningful to wire in. expires_on is a six-month
# provisional validity window (S2: "a recurring process... recomputed as
# statements publish"); the real cadence is for the appointed authority to
# set (DR02, carried item 5) — flagged as provisional, not a ruling.
BTC_USD_ASSESSED_ON = date(2026, 5, 31)
BTC_USD_EXPIRES_ON = date(2026, 11, 30)

# Amendment §4 / work-order task 2. The sourced, versioned standard the
# screening was applied from, cited by a stable vault path rather than by the
# chat upload it arrived as. The `.docx` is the primary; the `.md` beside it is
# the ported, readable summary of §§4-8 (equity thresholds, eligibility and
# tradability model, DR02 rulings, purification hierarchy, crypto pathway) and
# carries the dated "last substantive edit" header the amendment §8 asks for.
#
# §15/§16's signature blocks are deliberately NOT ported. Their named
# adjudicator is "Mr. Mufti" — two honorifics and no person — which
# `_validate_ruling_authority` now refuses outright. Every record sourced from
# this pack is SCREENED and INCOMPLETE on certification until a real identity
# and a real review exist.
APPROVAL_PACK_SOURCE_REF = (
    "AMOS Sharia Advisory Board Approval Pack v1.0 §§4-8 "
    "(vault: 03-decisions/AMOS_Sharia_Advisory_Board_Approval_Pack_v1.0.docx; "
    "ported summary: 03-decisions/AMOS-approval-pack-v1.0-ported.md)"
)


def interim_btc_usd_kraken() -> EligibilityRecord:
    return EligibilityRecord(
        asset_id="BTC-USD",
        venue="kraken",
        status=Status.CONDITIONAL,
        evidence=Evidence.S4,
        levels=Levels(True, True, True, True, True),
        assessed_on=BTC_USD_ASSESSED_ON,
        expires_on=BTC_USD_EXPIRES_ON,
        ruling_authority=None,
        source_ref=APPROVAL_PACK_SOURCE_REF,
        # SCREENED, not CERTIFIED: the methodology is now named, versioned and
        # stored, which is the whole of what SCREENED asserts. Certification
        # would need a ruling authority, and there is none.
        #
        # Evidence stays S4, not the pack §8's "S3 CONDITIONAL spot-route": §8
        # qualifies that tier on "where the recognised national ruling and
        # exact venue route are stored", and neither is stored. S4 — a recorded
        # house determination — remains the honest tier.
        certification_level=CertificationLevel.SCREENED,
        conditions=[
            "interim self-assessed screening only — not yet ratified by an "
            "appointed Sharia authority (DR02)",
            "screened against Approval Pack v1.0 §8's crypto pathway: spot "
            "ownership only, separated from staking, delegation, lending, "
            "Earn, wrapping and derivatives",
        ],
        notes="DR02 interim list. Superseded entirely on Sharia authority appointment.",
    )


# SPUS/IBKR: registered 2026-07-31 for the open item #36 cost-measurement
# probe trade specifically (a small, real IBKR order to measure the actual
# commission, the same purpose the original Kraken measurement served for
# BTC-USD) — not a screening of SPUS as a wave-1 backtest candidate. Same
# six-month provisional window and ruling_authority=None convention as
# BTC-USD's own interim record.
SPUS_ASSESSED_ON = date(2026, 7, 31)
SPUS_EXPIRES_ON = date(2027, 1, 31)


def interim_spus_ibkr() -> EligibilityRecord:
    return EligibilityRecord(
        asset_id="SPUS",
        venue="ibkr",
        status=Status.CONDITIONAL,
        evidence=Evidence.S4,
        levels=Levels(True, True, True, True, True),
        assessed_on=SPUS_ASSESSED_ON,
        expires_on=SPUS_EXPIRES_ON,
        ruling_authority=None,
        conditions=[
            "interim self-assessed screening only — not yet ratified by an "
            "appointed Sharia authority (DR02)",
        ],
        notes=(
            "Interim record for the open item #36 IBKR cost-measurement probe "
            "trade only. SPUS (SP Funds S&P 500 Sharia Industry Exclusions ETF) "
            "screens by industry exclusion; full AAOIFI financial-ratio "
            "screening (debt ratios, interest-income thresholds) has not been "
            "independently verified. Not an assertion that SPUS is cleared as "
            "a wave-1 backtest candidate. "
            "SPY was considered and rejected for this record: it is maximally "
            "liquid and would isolate the commission measurement most cleanly, "
            "but as a conventional S&P 500 tracker it includes prohibited-"
            "sector constituents at the fund level — the same "
            "prohibited-sector-constituent concern already flagged for S023's "
            "own 0b finding (Strategy scorecard col 29, Feasibility-Intake-"
            "Checklist pass, 2026-07-31: 'a conventional broad-market index/ETF "
            "... includes prohibited-sector constituents at the fund level'). "
            "Using SPY even for a probe trade risked the appearance of "
            "treating an unscreened index as cleared, which is why SPUS was "
            "chosen instead despite its wider spread."
        ),
    )


# ISUS/IBKR: registered 2026-07-31, same day as SPUS above, after SPUS was
# found structurally ineligible from this specific UK IBKR account (a real
# order attempt was rejected — "No Trading Permission, Customer Ineligible
# ... does not have a KID in English or in a language approved for your
# country" — a PRIIPs KID gap, categorical for US-domiciled ETFs from a UK
# account, not a Sharia-screening issue). Hussain ratified S023/S054's
# traded instrument as ISUS (iShares MSCI USA Islamic UCITS ETF, GBP share
# class, conid 59731455, ISIN IE00B296QM64) the same day, superseding
# SPUS for this purpose. SPUS's own record above is left registered, not
# removed — it was properly screened and is not Sharia-blocked, only
# venue-blocked; removing it would erase that distinction from the audit
# trail. Same six-month provisional window and ruling_authority=None
# convention as SPUS's and BTC-USD's own interim records.
ISUS_ASSESSED_ON = date(2026, 7, 31)
ISUS_EXPIRES_ON = date(2027, 1, 31)


def interim_isus_ibkr() -> EligibilityRecord:
    return EligibilityRecord(
        asset_id="ISUS",
        venue="ibkr",
        status=Status.CONDITIONAL,
        evidence=Evidence.S4,
        levels=Levels(True, True, True, True, True),
        assessed_on=ISUS_ASSESSED_ON,
        expires_on=ISUS_EXPIRES_ON,
        ruling_authority=None,
        conditions=[
            "interim self-assessed screening only — not yet ratified by an "
            "appointed Sharia authority (DR02)",
        ],
        notes=(
            "Interim record for the open item #36 IBKR cost-measurement probe "
            "trade, superseding SPUS for this purpose (Hussain, 2026-07-31 — "
            "PRIIPs KID block made SPUS structurally ineligible from this UK "
            "account). ISUS (iShares MSCI USA Islamic UCITS ETF) is "
            "Ireland-domiciled, UCITS-compliant, screens by the same MSCI "
            "Islamic industry-exclusion methodology as SPUS; full AAOIFI "
            "financial-ratio screening has not been independently verified. "
            "Not an assertion that ISUS is cleared as a wave-1 backtest "
            "candidate. DISCLOSED LIMITATION carried forward: ISUS is more "
            "tech-concentrated than SPUS (~36-54% technology sector "
            "depending on classification source; Microsoft alone >12% of "
            "the fund) — the S023 breadth-signal mismatch already on record "
            "for SPUS applies to ISUS with at least equal, likely greater, "
            "force (STRATEGY_HISTORY.md §23)."
        ),
    )


#: XRP-USD/kraken, added 2026-08-20 with the traded-universe expansion.
#:
#: **GENERATED BY §8, NOT TRANSCRIBED FROM IT.** `interim_btc_usd_kraken()`
#: above was written by hand from Approval Pack v1.0 §8, which made the
#: transcription the only reading of the methodology. This record is produced
#: by `compliance/crypto_screening.assess()`, so §8's asset groups, evidence
#: tier and spot-only conditions are applied by code that a test can check
#: against the pack. `test_crypto_screening.py` asserts the generator
#: reproduces the hand-written BTC-USD record, which is what makes it safe to
#: rely on here.
#:
#: **S4, not §8's S3** — the pack's own worked example: the S3 tier is
#: conditional on the recognised national ruling AND the exact venue route
#: being stored, and neither is. Membership of §8's Group A list confers
#: nothing on its own.
#:
#: Same six-month provisional window and `ruling_authority=None` convention as
#: every other interim record. This cannot reach APPROVED or CERTIFIED.
XRP_USD_ASSESSED_ON = date(2026, 8, 20)
XRP_USD_EXPIRES_ON = date(2027, 2, 20)


def interim_xrp_usd_kraken() -> EligibilityRecord:
    """The second traded instrument's screening record.

    Imported lazily: `crypto_screening` imports `Status`/`Evidence` from this
    module, so a module-level import here would be circular.
    """
    from adaptive_apex.compliance.crypto_screening import (
        assess, to_eligibility_record)
    return to_eligibility_record(
        assess("XRP"), venue="kraken",
        assessed_on=XRP_USD_ASSESSED_ON, expires_on=XRP_USD_EXPIRES_ON,
        source_ref=APPROVAL_PACK_SOURCE_REF)


def build_default_registry(
    traded_universe: Optional[frozenset] = None,
) -> EligibilityRegistry:
    """The production registry: DR02's interim BTC-USD/Kraken record, the
    SPUS/IBKR and ISUS/IBKR probe-trade records, and nothing else. Any
    other (asset, venue) raises EligibilityAbsent, by design — absence of
    a record is not eligibility.

    `traded_universe` scopes `g1_ready()` only (ARCH-06 §43). It does NOT
    change which records exist or what `resolve()` answers for any of them —
    a record outside the traded universe still resolves exactly as before.
    Defaults to `config/system.yaml`'s `compliance.traded_universe`; pass an
    explicit set to override, or `frozenset()` to scope G1 to nothing.

    Config-read failures are deliberately NOT swallowed into "unconfigured".
    An unreadable config falls through to `None`, which checks every record —
    the conservative direction. The alternative, treating a broken read as an
    empty universe, would silently scope the gate's question down to nothing
    and report a clean G1 on the strength of a missing file.
    """
    if traded_universe is None:
        try:
            from adaptive_apex.config import get_traded_universe, load_yaml
            configured = get_traded_universe(load_yaml("config/system.yaml"))
            traded_universe = configured or None
        except Exception:
            traded_universe = None

    reg = EligibilityRegistry(traded_universe=traded_universe)
    reg.register(interim_btc_usd_kraken())
    reg.register(interim_spus_ibkr())
    reg.register(interim_isus_ibkr())
    reg.register(interim_xrp_usd_kraken())
    return reg

#: `X02 CP-G5LAPSE` (2026-10-03). The escalation ladder for the interim hold's
#: approach to expiry. **Every threshold is the programme's own, quoted from the
#: same source this module already cites for `INTERIM_HOLD_MAX_DAYS`** —
#: Approval Pack v1.0 §6: *"target resolution within 10 business days;
#: mandatory escalation at 30 calendar days"*.
#:
#: Engineering picking a number out of the air is what this module's own
#: comment forbids two fields above, so no threshold here is invented: 30
#: calendar days is the pack's MANDATORY ESCALATION point and 14 calendar days
#: is its 10-business-day target-resolution window.
HOLD_ESCALATION_DAYS = 30
HOLD_TARGET_RESOLUTION_DAYS = 14

HOLD_NOTICE = "NOTICE"
HOLD_ESCALATION = "ESCALATION"
HOLD_OVERDUE = "OVERDUE"
HOLD_LAPSED = "LAPSED"


def interim_hold_status(as_of: date) -> dict:
    """How close the interim G5 hold is to lapsing, and what that means today.

    `X02 CP-G5LAPSE`. **The row's Definition of Done is a visibility mechanism,
    not the renewal itself**: *"a lapse is a DECISION on the record, never a
    surprise on the day"*. The decision cannot be manufactured here — this
    module already says *"a real ruling always wins and does not expire — it is
    the thing DR02 asks for, not a stand-in for it"* — so what is built is the
    thing that makes the decision unmissable.

    THREE DEFECTS THIS REPLACES, all found by reading the consumers
    =============================================================
    **(1) THE DATE HAD THREE COPIES.** `INTERIM_HOLD_EXPIRES_ON` is the
    authority, and `reporting/l_emitter.py` carried the literal `2026-11-30`
    **twice** — in the blockers list and in the dated-clause calendar. Renewing
    the hold would have moved the constant and left the estate announcing the
    old date, which is R-002's shape on a date that stops a capital gate.

    **(2) THE WARNING DID NOT CHANGE AS THE DATE APPROACHED.** Both sites were
    flat sentences: *"lapses 2026-11-30"*, identical ninety days out and one day
    out. **A flat sentence on the final day IS the surprise the row forbids.**

    **(3) AND IT WOULD HAVE READ IN THE FUTURE TENSE AFTER THE EVENT.**
    *"lapses 2026-11-30"* on 2026-12-01 describes a past lapse as a coming one.

    THE LADDER, AND WHY THESE NUMBERS
    ==================================
        > 30 days      NOTICE       on the record, no action compelled
        <= 30 days     ESCALATION   Approval Pack v1.0 SS6's MANDATORY
                                    escalation threshold
        <= 14 days     OVERDUE      inside the pack's 10-business-day target
                                    resolution window with no resolution
        past           LAPSED       the gate refuses; past tense, and the
                                    refusal code named

    Pure and deterministic: `as_of` is threaded, never read from a clock, so a
    report for a past day says what was true THEN. That is this estate's rule
    and it matters here — a lapse notice dated by the wall clock would re-write
    history every time an old report was regenerated.
    """
    if not isinstance(as_of, date):
        raise TypeError("as_of must be a date: a lapse notice dated by the "
                        "wall clock would re-write history on every re-emit")
    days = (INTERIM_HOLD_EXPIRES_ON - as_of).days
    if days < 0:
        state = HOLD_LAPSED
        line = (f"G5 interim hold acceptance LAPSED on "
                f"{INTERIM_HOLD_EXPIRES_ON.isoformat()}, "
                f"{abs(days)} day(s) ago — the gate now refuses with "
                f"GATE_PRECONDITION_EXPIRED_G5. Only DR02's real ruling "
                f"restores it; a renewal cannot be backdated.")
    else:
        if days <= HOLD_TARGET_RESOLUTION_DAYS:
            state = HOLD_OVERDUE
        elif days <= HOLD_ESCALATION_DAYS:
            state = HOLD_ESCALATION
        else:
            state = HOLD_NOTICE
        line = (f"G5 interim hold acceptance lapses in {days} day(s), on "
                f"{INTERIM_HOLD_EXPIRES_ON.isoformat()} — the gate then "
                f"refuses with GATE_PRECONDITION_EXPIRED_G5, and the interim "
                f"BTC-USD/Kraken eligibility record expires the same day, so "
                f"the screening record and the capital gate lapse TOGETHER. "
                f"Renew with evidence, or let it lapse deliberately and accept "
                f"that Stage 2 stops. [{state}]")
    return {"state": state, "days_remaining": days,
            "expires_on": INTERIM_HOLD_EXPIRES_ON.isoformat(),
            "line": line,
            "basis": ("thresholds from Approval Pack v1.0 SS6, the same source "
                      "INTERIM_HOLD_MAX_DAYS cites: target resolution within "
                      "10 business days, mandatory escalation at 30 calendar "
                      "days")}
