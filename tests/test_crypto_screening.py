"""§8's crypto pathway — chiefly that list membership does not confer a tier.

**THE ERROR THIS FILE EXISTS TO PREVENT** is named by the Approval Pack itself,
which works the example on the one record that exists:

    "claiming S3 on the strength of BTC appearing in a list would be the same
    error in miniature that the whole screened/compliant split exists to
    correct."

So the load-bearing test here is not that BTC screens — it is that BTC screens
**S4**, and that nothing short of both stored artefacts moves it. A module that
returned S3 for group A would pass every "does BTC screen" test ever written.

CONTROLS
========
Each refusal is paired with the same call minus the defect, so no assertion can
be passing because the function raises on everything.
"""

from __future__ import annotations

import pytest

from adaptive_apex.compliance.crypto_screening import (
    GROUP_A_SPOT_ROUTE,
    GROUP_B_RESEARCH_ONLY,
    KRAKEN_LEGACY_CODES,
    NOT_COVERED_BY_SPOT,
    OUTSIDE_RING_FENCE,
    AssetNotCoveredBySection8,
    Section8Misuse,
    assess,
    group_of,
    normalise,
    spot_conditions,
)
from adaptive_apex.compliance.eligibility_registry import Evidence, Status


# ------------------------------------------------- the tier is not the list

def test_group_a_membership_alone_resolves_S4_not_S3():
    """THE LOAD-BEARING TEST. The pack's own worked example, as an assertion."""
    for asset in GROUP_A_SPOT_ROUTE:
        a = assess(asset)
        assert a.evidence is Evidence.S4, f"{asset} claimed {a.evidence} on list membership"
        assert a.tier_limited_by and "S3 tier requires" in a.tier_limited_by


def test_S3_requires_both_stored_artefacts_and_neither_alone_part_qualifies():
    both = assess("BTC", national_ruling_ref="ruling/ABC",
                  venue_route_ref="kraken spot XXBTZUSD")
    assert both.evidence is Evidence.S3          # CONTROL: both together lift it
    assert both.tier_limited_by is None

    # §8 says "and". One without the other is misuse, not a partial upgrade —
    # a partial upgrade is how a tier creeps without either artefact existing.
    for kwargs in ({"national_ruling_ref": "ruling/ABC"},
                   {"venue_route_ref": "kraken spot"}):
        with pytest.raises(Section8Misuse, match="AND|and the other"):
            assess("BTC", **kwargs)


def test_the_btc_record_shipped_today_matches_what_this_module_would_produce():
    """Cross-check against the hand-written record, which is the precedent.

    `interim_btc_usd_kraken()` was transcribed from §8 by hand. If this module
    disagrees with it, one of the two has misread the pack — and the point of
    building this was to stop the transcription being the only reading.
    """
    from adaptive_apex.compliance.eligibility_registry import interim_btc_usd_kraken
    shipped = interim_btc_usd_kraken()
    computed = assess("BTC")
    assert shipped.evidence is computed.evidence is Evidence.S4
    assert shipped.status is computed.status is Status.CONDITIONAL
    assert shipped.ruling_authority is None


# ------------------------------------------------------- coverage boundaries

def test_an_asset_in_neither_group_raises_rather_than_being_rejected():
    """Silence about a fifteenth asset is silence.

    Returning REJECTED would invent a determination the adjudicator never
    made — and in the conservative-LOOKING direction, which is how an
    invented ruling gets waved through unchallenged.
    """
    assert group_of("BTC") == "A"                 # CONTROL
    for unknown in ("PEPE", "SHIB", "LUNA", ""):
        with pytest.raises((AssetNotCoveredBySection8, Section8Misuse)):
            group_of(unknown)


def test_group_b_is_shadow_only_and_stored_refs_cannot_lift_it():
    """§8 makes group B pending an ASSET-SPECIFIC determination, which is a
    different artefact from the two the S3 tier turns on. A module that let
    the S3 refs promote group B would be substituting one ruling for another.
    """
    for asset in GROUP_B_RESEARCH_ONLY:
        plain = assess(asset)
        assert plain.shadow_only and plain.status is Status.REVIEW
        with_refs = assess(asset, national_ruling_ref="r", venue_route_ref="v")
        assert with_refs.shadow_only, f"{asset} escaped shadow-only"
        assert with_refs.evidence is Evidence.S4
    # CONTROL: group A is not shadow-only, so the flag tracks the group.
    assert not assess("BTC").shadow_only


def test_the_two_groups_are_disjoint():
    """An overlap would make `group_of` order-dependent and silently prefer A,
    promoting a research-only asset to the spot route."""
    assert not (set(GROUP_A_SPOT_ROUTE) & set(GROUP_B_RESEARCH_ONLY))


def test_the_group_lists_match_section_8_verbatim():
    """A drifted list would silently widen or narrow what §8 covers."""
    assert GROUP_A_SPOT_ROUTE == ("BTC", "ETH", "XRP", "SOL", "ADA",
                                  "LINK", "AVAX", "DOT", "ATOM", "XLM")
    # The 2026-08-30 operator ratification (ledger addendum 134) added a
    # SECOND spot-route tuple with its own primary source; §8's verbatim
    # mirror above is unchanged and must stay diffable against the
    # Approval Pack. Same treatment, separate citation.
    from adaptive_apex.compliance.crypto_screening import (
        RATIFIED_EXTENSION_2026_08_30)
    assert len(RATIFIED_EXTENSION_2026_08_30) == 40
    assert not (set(RATIFIED_EXTENSION_2026_08_30)
                & set(GROUP_A_SPOT_ROUTE))
    assert not (set(RATIFIED_EXTENSION_2026_08_30)
                & set(GROUP_B_RESEARCH_ONLY))
    assert GROUP_B_RESEARCH_ONLY == ("ICP", "SUI", "RENDER", "DOGE")

# ------------------------------------------------------- venue code mapping

def test_krakens_legacy_codes_normalise_to_section_8_names():
    assert normalise("XXBT") == "BTC"
    assert normalise("XETH") == "ETH"
    assert normalise("xxrp") == "XRP"          # case-insensitive
    assert group_of("XXBT") == "A"


def test_an_unmapped_code_passes_through_rather_than_being_mangled():
    """A strip-the-X rule would turn an unknown asset beginning with X into a
    known one. An unrecognised asset must reach the coverage error, never a
    screening decision.
    """
    assert normalise("XMONKEY") == "XMONKEY"    # not stripped to "MONKEY"
    with pytest.raises(AssetNotCoveredBySection8):
        group_of("XMONKEY")
    # CONTROL: the explicit map still works, so pass-through is not blanket.
    assert normalise("XXBT") == "BTC"


def test_every_legacy_code_maps_to_a_covered_asset():
    """A mapping entry pointing at an asset §8 does not name would be a route
    into screening that bypasses the group check."""
    for code, plain in KRAKEN_LEGACY_CODES.items():
        assert plain in GROUP_A_SPOT_ROUTE + GROUP_B_RESEARCH_ONLY, \
            f"{code} maps to {plain}, which §8 does not name"


# ------------------------------------------------------------- the conditions

def test_spot_conditions_are_attached_to_every_assessment():
    """A condition a caller must remember to attach is one that will be
    omitted — leaving a record that reads as approving staking and lending
    exposure §8 explicitly does not reach."""
    for asset in ("BTC", "SUI"):
        text = " ".join(assess(asset).conditions).lower()
        for excluded in NOT_COVERED_BY_SPOT:
            assert excluded.lower() in text, f"{asset} record omits {excluded}"
        for excluded in OUTSIDE_RING_FENCE:
            assert excluded.lower() in text, f"{asset} record omits {excluded}"


def test_conditions_survive_the_S3_upgrade():
    """The spot-only separation is not something the higher tier buys out of."""
    up = assess("BTC", national_ruling_ref="r", venue_route_ref="v")
    text = " ".join(up.conditions).lower()
    assert "spot ownership only" in text
    assert "staking" in text


def test_margin_availability_is_not_modelled_as_a_disqualifier():
    """Every §8 group A pair on Kraken offers margin (read 2026-08-20). If
    availability disqualified, the screened crypto universe would be empty and
    the shipped BTC-USD record would be wrong — so the exclusion is about what
    the instrument IS, and §8's answer to the route is the spot-only condition.
    """
    a = assess("BTC")
    assert a.status is Status.CONDITIONAL
    assert any("spot ownership only" in c for c in a.conditions)


# ------------------------------------------- record generation is not trading

def test_group_b_cannot_be_written_into_the_eligibility_register():
    """SHADOW_ELIGIBLE is a pending determination, not a screening result.

    A bulk generator is exactly where that distinction would be lost, so the
    refusal lives in the generator rather than in a caller's discipline.
    """
    from datetime import date
    from adaptive_apex.compliance.crypto_screening import to_eligibility_record
    for asset in GROUP_B_RESEARCH_ONLY:
        with pytest.raises(Section8Misuse, match="SHADOW_ELIGIBLE"):
            to_eligibility_record(assess(asset), venue="kraken",
                                  assessed_on=date(2026, 8, 20),
                                  expires_on=date(2027, 2, 20), source_ref="x")
    # CONTROL: group A generates a record, so the refusal is about the group.
    from datetime import date as _d
    rec = to_eligibility_record(assess("ETH"), venue="kraken",
                                assessed_on=_d(2026, 8, 20),
                                expires_on=_d(2027, 2, 20), source_ref="pack v1.0")
    assert rec.asset_id == "ETH-USD"


def test_a_generated_record_can_never_reach_approved_or_certified():
    """A bulk generator is where a tier would creep unnoticed. Belt and braces:
    the registry enforces this independently, and so does this."""
    from datetime import date
    from adaptive_apex.compliance.crypto_screening import to_eligibility_record
    from adaptive_apex.compliance.eligibility_registry import CertificationLevel
    for asset in GROUP_A_SPOT_ROUTE:
        rec = to_eligibility_record(assess(asset), venue="kraken",
                                    assessed_on=date(2026, 8, 20),
                                    expires_on=date(2027, 2, 20),
                                    source_ref="Approval Pack v1.0 §8")
        assert rec.ruling_authority is None
        assert rec.status is not Status.APPROVED
        assert rec.certification_level is CertificationLevel.SCREENED


def test_a_generated_record_says_screening_is_not_trading():
    """The record must carry the distinction, because a reader finding nine
    new crypto records in the register will otherwise read them as a decision
    to trade nine new instruments."""
    from datetime import date
    from adaptive_apex.compliance.crypto_screening import to_eligibility_record
    rec = to_eligibility_record(assess("SOL"), venue="kraken",
                                assessed_on=date(2026, 8, 20),
                                expires_on=date(2027, 2, 20), source_ref="pack")
    assert "not traded" in rec.notes
    assert "governance act" in rec.notes
