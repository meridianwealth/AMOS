"""§8's crypto pathway, as code — the structural screen, not a ratio screen.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Approval Pack v1.0 §8 states a crypto
methodology and two named asset groups, and nothing in Apex reads it. The one
crypto record that exists (BTC-USD/kraken) was written by hand into a
module-level constructor, with §8's reasoning in a comment. So the methodology
governs exactly one instrument, by transcription, and adding an eleventh would
mean transcribing it again.

**What Apex does today in its absence:** one crypto instrument, hardcoded. The
§8 asset lists are prose in a vault document that no code consults, which means
nothing detects an asset being screened that §8 never covered.

WHY THIS IS SEPARATE FROM §4's SCREEN
======================================
§4 is a RATIO test over an issuer's balance sheet. §8 is a STRUCTURAL test —
recognised asset/utility/network right, dominant purpose, and the separation of
spot ownership from staking, lending, wrapping and derivatives. They share no
inputs and no thresholds. Fusing them into one "screen()" would produce a
function whose branches have nothing in common but their name.

THE PRECEDENT THIS MODULE IS BUILT ON, AND MUST NOT BREAK
==========================================================
§8's table says Group A is *"Eligible for S3 CONDITIONAL spot-route
registration **where the recognised national ruling and exact venue route are
stored**"*. The pack then works the example itself, on the one record that
exists:

    "Why the BTC-USD record stays S4 and not §8's S3. The S3 tier is
    conditional on the recognised national ruling *and* the exact venue route
    being stored. Neither is. S4 — a recorded house determination, time-limited
    and reviewable — remains the honest tier, and claiming S3 on the strength
    of BTC appearing in a list would be the same error in miniature that the
    whole screened/compliant split exists to correct."

So **membership of Group A does not confer S3.** `evidence_tier()` returns S4
unless the caller supplies BOTH stored artefacts, and there is a test asserting
that a bare Group A asset resolves S4. That is the single most important line
in this module: the tier is what the stored evidence supports, never what the
list suggests.

ON MARGIN AVAILABILITY, WHICH IS NOT A DISQUALIFIER
====================================================
Every §8 Group A pair on Kraken reports a non-empty `leverage_buy`/
`leverage_sell` — the venue offers margin on all of them. §8 excludes
"leveraged, inverse and synthetic token structures", and a spot pair on which
margin is *available* is not one of those: the exclusion is about what the
instrument IS, not about facilities the venue attaches to it.

The precedent again settles it rather than my judgement: BTC-USD is already
screened at Kraken, where margin has always been available, with conditions
reading "spot ownership only, separated from staking, delegation, lending,
Earn, wrapping and derivatives". Margin is a property of the ROUTE taken, and
§8's answer to it is the spot-only condition, which `spot_conditions()` emits
on every record rather than leaving to a caller to remember.

DETERMINISM
===========
No clock, no network. The asset groups are constants quoted from §8; venue
enumeration belongs to the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from adaptive_apex.compliance.eligibility_registry import Evidence, Status

#: Approval Pack v1.0 §8, asset-group table, row 1 — verbatim membership.
#:
#: R1 — BASIS: **primary source cited.** Approval Pack v1.0 §8
#: (vault: 03-decisions/AMOS_Sharia_Advisory_Board_Approval_Pack_v1.0.docx;
#: ported summary: 03-decisions/AMOS-approval-pack-v1.0-ported.md).
#: Order preserved from the source so the two can be diffed by eye.
GROUP_A_SPOT_ROUTE = ("BTC", "ETH", "XRP", "SOL", "ADA",
                      "LINK", "AVAX", "DOT", "ATOM", "XLM")

#: §8 table, row 2: "Research and SHADOW_ELIGIBLE only, pending asset-specific
#: determination." R1 — BASIS: **primary source cited**, as above.
GROUP_B_RESEARCH_ONLY = ("ICP", "SUI", "RENDER", "DOGE")

#: The 2026-08-30 ratified extension — forty further spot-route assets.
#:
#: R1 — BASIS: **primary source cited** — the operator's ratification of
#: 2026-08-30 ("ratify all 50"), recorded as MILESTONE_LEDGER.md addendum
#: 134, over the category-screen verdicts of addendum 133
#: (`crypto_category_screen.py`, grade-B practitioner framework, each
#: verdict in the screening register with its basis).
#:
#: **A SEPARATE TUPLE, DELIBERATELY, WITH EQUAL STANDING.** `GROUP_A_SPOT_
#: ROUTE` above is a VERBATIM mirror of the Approval Pack §8 table and
#: must stay diffable against that document; these forty have a different
#: primary source — today's ratification — so they carry their own
#: constant and citation. `group_of` treats both as "A": same treatment,
#: honest provenance. Group B is untouched: ICP/SUI/RENDER/DOGE remain
#: research-only and are not in this tuple.
RATIFIED_EXTENSION_2026_08_30 = (
    "TRX", "TON", "LTC", "BCH", "NEAR", "APT", "ETC", "POL", "KAS",
    "ALGO", "VET", "STX", "ARB", "OP", "FIL", "HBAR", "TAO", "FET",
    "SEI", "TIA", "THETA", "PYTH", "AR", "EOS", "FLOW", "EGLD", "XTZ",
    "QNT", "HNT", "ENS", "IOTA", "MINA", "XDC", "DASH", "CFX", "AKT",
    "CKB", "ASTR", "GLMR", "CELO")

#: §8 table, rows 3 and 4 — what spot approval does NOT reach.
#: R1 — BASIS: **primary source cited**, as above.
NOT_COVERED_BY_SPOT = ("staking", "delegation", "lending", "Earn")
OUTSIDE_RING_FENCE = ("futures", "perpetuals", "leveraged tokens",
                      "inverse tokens", "synthetic tokens")

#: Kraken's legacy X/Z-prefixed asset codes, mapped to §8's plain names.
#:
#: R1 — BASIS: **derived from data** — Kraken `/0/public/AssetPairs`, read
#: 2026-08-20: the ten Group A assets appear as XXBT, XETH, XXRP, XXLM and the
#: unprefixed SOL, ADA, LINK, AVAX, DOT, ATOM. The prefix is Kraken's own
#: legacy convention for its earliest listings, not a different asset.
#:
#: **This map is deliberately explicit rather than a strip-the-X rule.** A
#: rule would silently rewrite any future asset whose real ticker begins with
#: X, turning an unknown asset into a known one — which is precisely the
#: direction that must never happen, because an unrecognised asset must reach
#: `AssetNotCoveredBySection8` and not a screening decision.
KRAKEN_LEGACY_CODES = {
    "XXBT": "BTC", "XBT": "BTC",
    "XETH": "ETH", "XXRP": "XRP", "XXLM": "XLM",
    "XDG": "DOGE",
}


class AssetNotCoveredBySection8(Exception):
    """§8 states no interim treatment for this asset.

    Deliberately not a REJECTED verdict. §8 covers fourteen named assets;
    silence about a fifteenth is silence, and converting it to a rejection
    would be inventing a determination the adjudicator never made — in the
    conservative-looking direction, which is how an invented ruling gets
    waved through.
    """


class Section8Misuse(Exception):
    """A §8 screening was requested in a way that cannot produce a real answer."""


@dataclass(frozen=True)
class Section8Assessment:
    """What §8 supports for one asset on one venue route.

    Carries the tier AND the reason it is not higher, because "S4" alone
    reads as a conclusion when it is usually a statement about missing
    evidence.
    """
    asset: str
    group: str
    status: Status
    evidence: Evidence
    conditions: tuple
    tier_limited_by: Optional[str]
    shadow_only: bool


#: `G34 CP-SYMBOL-NS` (2026-10-04). The ONE quote currency and the ONE
#: vendor suffix that crypto pair spellings carry in this estate, **measured
#: rather than assumed**: across `config/instrument_universe.yaml`, the
#: synced and discovered files and `data/prospecting/targeting_table.json`,
#: 1,314 pair spellings carry the quote `USD` and **no other quote appears at
#: all**; 606 carry the vendor suffix `.CC` and 708 carry none.
#:
#: **DECLARED SETS, for the same reason `KRAKEN_LEGACY_CODES` is a map rather
#: than a strip-the-X rule.** A generic "drop everything after the dash"
#: would rewrite a future asset whose own ticker contains one, and a generic
#: vendor-suffix strip would let an EQUITY spelling into the §8 CRYPTO
#: screen — `.US`, `.KO`, `.CO` and `.TO` are deliberately absent, so
#: `AMD.US` reaches the group lookup as itself and is refused there.
SECTION8_QUOTE_CURRENCIES = ("USD",)
SECTION8_VENDOR_SUFFIXES = (".CC",)


def normalise(venue_code: str) -> str:
    """A pair spelling or venue code -> §8's plain asset name.

    Accepts every spelling this estate actually holds a crypto asset in, so
    the screen answers the same question whichever namespace the caller came
    from: `ETH`, `ETH-USD`, `ETH-USD.CC`, and Kraken's own `XETH`.

    **WHY THIS WAS NEEDED (`G34 CP-SYMBOL-NS`, 2026-10-04).** Until this
    date `assess("ETH-USD")` raised `AssetNotCoveredBySection8` while
    `assess("ETH")` returned a full Group A assessment — the same
    vendor-versus-venue namespace split that made the creation judge miss 110
    of 148 published cost blocks, in a third place. A caller holding the
    spelling every config file uses got "no interim treatment exists" for an
    asset §8 names.

    THE ORDER, AND IT MATTERS
    ==========================
    Vendor suffix, then quote currency, then the legacy map — so Kraken's own
    code survives both strips: `XETH-USD.CC` -> `XETH-USD` -> `XETH` -> `ETH`.

    **STRIPPING CANNOT TURN AN UNKNOWN ASSET INTO A KNOWN ONE**, which is the
    one direction this module forbids, and three properties hold it:

    * Only the declared quote and suffix are removed. The BASE TICKER is left
      exactly as it came, so it must still appear in a named §8 set or the
      group lookup refuses it.
    * **A derivative or wrapped form never collapses onto its underlying.**
      `WETH-USD` normalises to `WETH`, not `ETH`, and `ETH3L-USD` to
      `ETH3L` — both refused, which is correct: §8's own conditions put
      wrapping and leveraged tokens outside the ring fence, so silently
      reading them as the underlying is the exact failure to avoid.
    * **No collision is possible among the named assets**, verified rather
      than argued: all 54 named assets are bare tickers, and not one contains
      a dash, a dot or the letters `USD`, so no two can normalise together
      and no name can be shortened by either strip.

    A strip is applied only where it leaves a non-empty remainder, so `USD`
    alone stays `USD` and is refused rather than becoming nothing.
    """
    if not str(venue_code or "").strip():
        raise Section8Misuse("empty asset code")
    code = venue_code.strip().upper()

    for suffix in SECTION8_VENDOR_SUFFIXES:
        if code.endswith(suffix) and len(code) > len(suffix):
            code = code[:-len(suffix)]
            break

    for quote in SECTION8_QUOTE_CURRENCIES:
        tail = "-" + quote
        if code.endswith(tail) and len(code) > len(tail):
            code = code[:-len(tail)]
            break

    return KRAKEN_LEGACY_CODES.get(code, code)


def group_of(asset: str) -> str:
    """"A", "B", or raise. No default branch.

    The 2026-08-30 ratified extension resolves "A" with the same standing
    as §8's own row — same treatment, different primary source, each
    tuple carrying its own citation.
    """
    name = normalise(asset)
    if name in GROUP_A_SPOT_ROUTE or name in RATIFIED_EXTENSION_2026_08_30:
        return "A"
    if name in GROUP_B_RESEARCH_ONLY:
        return "B"
    raise AssetNotCoveredBySection8(
        f"{asset!r} (normalised {name!r}) appears in neither §8 asset group "
        "nor the 2026-08-30 ratified extension. "
        f"{len(GROUP_A_SPOT_ROUTE) + len(RATIFIED_EXTENSION_2026_08_30)} "
        f"spot-route assets and {len(GROUP_B_RESEARCH_ONLY)} research-only "
        "assets are named; anything else has no interim treatment and must "
        "not be screened until one is ruled."
    )


def spot_conditions() -> tuple:
    """§8's separation clause, emitted on every record rather than remembered.

    A condition a caller has to remember to attach is a condition that will
    eventually be omitted, and its omission would leave a record that reads
    as approving staking and lending exposure §8 explicitly does not reach.
    """
    return (
        "spot ownership only — separated from "
        + ", ".join(NOT_COVERED_BY_SPOT) + ", wrapping and derivatives (§8)",
        "outside the initial ring fence and not approved: "
        + ", ".join(OUTSIDE_RING_FENCE) + " (§8)",
    )


def to_eligibility_record(assessment: "Section8Assessment", *, venue: str,
                          assessed_on, expires_on, source_ref: str):
    """Turn a §8 assessment into a registry record. SCREENING, NOT TRADING.

    **The distinction this function must not blur.** Registering an
    instrument as screened says what §8 supports about the asset. It says
    nothing about whether Apex trades it: that is `traded_universe` in
    `config/system.yaml`, which `runtime/universe_applicability.py` states in
    terms is *"NOT an engineering build... the decision is a governance one"*.
    A record produced here is inert until a governance act adds the
    instrument to that file.

    `ruling_authority` is always None. Nothing this function produces can
    reach APPROVED or CERTIFIED — the registry enforces that independently,
    and it is restated here because a bulk generator is exactly where a
    tier would creep unnoticed.
    """
    from adaptive_apex.compliance.eligibility_registry import (
        CertificationLevel, EligibilityRecord, Levels)

    if assessment.shadow_only:
        raise Section8Misuse(
            f"{assessment.asset}: §8 group B is research and SHADOW_ELIGIBLE "
            "only. Writing it into the eligibility register would present a "
            "pending asset-specific determination as a screening result.")

    return EligibilityRecord(
        asset_id=f"{assessment.asset}-USD", venue=venue,
        status=assessment.status, evidence=assessment.evidence,
        # All-pass matches the shipped BTC-USD record's own basis: a
        # level-by-level assessment is for the appointed authority (DR02
        # carried item 5), and this generator does not perform one.
        levels=Levels(True, True, True, True, True),
        assessed_on=assessed_on, expires_on=expires_on,
        ruling_authority=None,
        source_ref=source_ref,
        certification_level=CertificationLevel.SCREENED,
        conditions=list(assessment.conditions),
        notes=("§8 crypto pathway, generated from "
               "compliance/crypto_screening.py. SCREENED, not traded — "
               "admission to the traded universe is a governance act on "
               "config/system.yaml, not a consequence of this record."),
    )


def assess(asset: str, *, national_ruling_ref: Optional[str] = None,
           venue_route_ref: Optional[str] = None) -> Section8Assessment:
    """Apply §8 to one asset. Returns the tier the STORED EVIDENCE supports.

    `national_ruling_ref` and `venue_route_ref` are §8's two conditions on the
    S3 tier. Both absent (the state Apex is actually in) resolves S4, matching
    the BTC-USD precedent quoted in the module note. Supplying only one is a
    misuse rather than a partial upgrade — §8 says "and".
    """
    group = group_of(asset)
    name = normalise(asset)

    if bool(national_ruling_ref) != bool(venue_route_ref):
        raise Section8Misuse(
            f"{name}: §8's S3 tier is conditional on the recognised national "
            "ruling AND the exact venue route being stored. One without the "
            "other does not part-qualify; supply both or neither."
        )

    if group == "B":
        # Research and SHADOW_ELIGIBLE only. The stored refs cannot lift this:
        # §8 makes group B pending an ASSET-SPECIFIC determination, which is a
        # different thing from the two artefacts the S3 tier turns on.
        return Section8Assessment(
            asset=name, group="B", status=Status.REVIEW, evidence=Evidence.S4,
            conditions=spot_conditions() + (
                "§8: research and SHADOW_ELIGIBLE only, pending an "
                "asset-specific determination",),
            tier_limited_by="§8 group B — no asset-specific determination exists",
            shadow_only=True,
        )

    if national_ruling_ref and venue_route_ref:
        return Section8Assessment(
            asset=name, group="A", status=Status.CONDITIONAL,
            evidence=Evidence.S3,
            conditions=spot_conditions() + (
                f"national ruling stored: {national_ruling_ref}",
                f"venue route stored: {venue_route_ref}"),
            tier_limited_by=None, shadow_only=False,
        )

    # THE PRECEDENT PATH, and the one Apex is actually on for every asset.
    return Section8Assessment(
        asset=name, group="A", status=Status.CONDITIONAL, evidence=Evidence.S4,
        conditions=spot_conditions() + (
            "interim self-assessed screening only — not yet ratified by an "
            "appointed Sharia authority (DR02)",),
        tier_limited_by=(
            "§8's S3 tier requires the recognised national ruling and the "
            "exact venue route to be stored; neither is. S4 — a recorded "
            "house determination — is the honest tier, per the pack's own "
            "worked example on BTC-USD."),
        shadow_only=False,
    )
