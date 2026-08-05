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
     Sharia authority is appointed that field is empty everywhere, which makes
     G1 unpassable however complete the register is.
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


class EligibilityAbsent(Exception):
    """No record for this asset. Deliberately fatal."""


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

    def summary(self) -> str:
        lines = [f"{self.asset_id} @ {self.venue}: {self.effective_status.value}",
                 f"    new exposure : {'permitted' if self.may_open_new else 'BLOCKED'}",
                 f"    disposal     : {'permitted' if self.may_dispose else 'BLOCKED'}",
                 f"    evidence     : {self.evidence.value}",
                 f"    ruled by     : {self.ruling_authority or 'NOBODY — interim register'}"]
        for r in self.reasons:
            lines.append(f"    reason: {r}")
        for e in self.exclusions:
            lines.append(f"    EXCLUDED: {e}")
        return "\n".join(lines)


class EligibilityRegistry:
    def __init__(self):
        self._records: dict = {}
        self._lookups: list = []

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
            exclusions.append(
                "no Sharia authority appointed — this record is interim and "
                "cannot support G1")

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
        )
        self._lookups.append({"asset": asset_id, "venue": venue, "as_of": as_of,
                              "result": effective.value})
        return ans

    # ---- gate support

    def g1_ready(self) -> tuple:
        """G1 approves the Sharia methodology. It tests for RULINGS, not lists.

        Returns (ready, blocking_reasons).
        """
        blockers = []
        unruled = [k for k, r in self._records.items() if r.ruling_authority is None]
        if unruled:
            blockers.append(
                f"{len(unruled)} of {len(self._records)} records carry no ruling "
                "authority — the register is interim")
        if not self._records:
            blockers.append("register is empty")
        return (not blockers), blockers

    @property
    def lookup_trail(self) -> list:
        return list(self._lookups)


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
# (`sharia_approved=True` everywhere) — this milestone closes the structural
# gap (raise-on-absence, G1 unpassable) without newly restricting the one
# instrument Apex already trades; an actual level-by-level assessment is for
# the appointed authority, per DR02's carried-forward item 5.
#
# ruling_authority is deliberately None (DR02 S1): this is what keeps
# g1_ready() unpassable regardless of how complete the interim list becomes.
#
# assessed_on matches the date Apex's cost registry became measured
# (2026-05-31, see execution/cost_registry.py) — the natural point this
# interim framework became meaningful to wire in. expires_on is a six-month
# provisional validity window (S2: "a recurring process... recomputed as
# statements publish"); the real cadence is for the appointed authority to
# set (DR02, carried item 5) — flagged as provisional, not a ruling.
BTC_USD_ASSESSED_ON = date(2026, 5, 31)
BTC_USD_EXPIRES_ON = date(2026, 11, 30)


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
        conditions=[
            "interim self-assessed screening only — not yet ratified by an "
            "appointed Sharia authority (DR02)",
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


def build_default_registry() -> EligibilityRegistry:
    """The production registry: DR02's interim BTC-USD/Kraken record, the
    SPUS/IBKR and ISUS/IBKR probe-trade records, and nothing else. Any
    other (asset, venue) raises EligibilityAbsent, by design — absence of
    a record is not eligibility."""
    reg = EligibilityRegistry()
    reg.register(interim_btc_usd_kraken())
    reg.register(interim_spus_ibkr())
    reg.register(interim_isus_ibkr())
    return reg
