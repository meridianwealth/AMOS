"""CL-249: the UU finder's published-effect check (ruled by Hussain 2026-10-14, addendum 704).

Each test pins one numbered clause of the ruling on the SHIPPED filing step (`uu_finder._file`), which `find`
calls; `scripts/mc_cl249_published_check.py` drives `find` end to end on the ruled simulation's planted worlds
and holds the decision table to that simulation's CONFIRMED arm.
"""

from __future__ import annotations

import pytest

pytest.importorskip("sklearn")

from adaptive_apex.research import uu_finder as U  # noqa: E402


def _lead(top, p_resid, as_of="2026-09-30", partner=True, volume=True):
    present = U.clusters_for(has_partner=partner, has_volume=volume)
    vocab = tuple(c for c in U.VOCABULARY if c in present)
    cat = U.catalogue_on(as_of, tuple(present))
    imp = {c: (1.0 if c == top else 0.0) for c in present}
    return U._file("X", 0.01, p_resid, imp, top, vocab[0], "tree", vocab, cat,
                   U.PUBLISHED_EFFECTS, as_of, (), {})


def test_1_the_catalogue_is_partner_and_volume_only():
    assert set(U.PUBLISHED_EFFECTS) == {"PARTNER", "VOLUME"}
    assert set(U.PUBLISHED_EFFECTS) <= set(U.CLUSTERS)
    assert not set(U.PUBLISHED_EFFECTS) & set(U.VOCABULARY)


def test_2_a_confirmed_published_lead_is_published_with_citation_and_date():
    lead = _lead("PARTNER", 0.40)
    assert lead.lane == U.PUBLISHED
    assert lead.published_on == "1990-04-30"
    assert any("Lo & MacKinlay" in c for c in lead.citations)
    assert lead.rule_b_none is False and lead.rule_a_none is False


def test_2_an_unconfirmed_one_waits_as_none_weak():
    """The residual with the published effect stripped STILL fires: something beyond it remains."""
    lead = _lead("VOLUME", 0.01)
    assert lead.lane == U.NONE_WEAK and lead.published_effect is None
    assert lead.route == "SECOND LOOK"


def test_3_a_published_lead_routes_to_the_known_tiers_never_the_proposer():
    lead = _lead("VOLUME", 0.30)
    assert lead.route == U.PUBLISHED_ROUTE
    assert not lead.proposer_eligible and lead.spawnable is False
    assert lead.known_families == ("volume_spike",)
    assert lead.candidate_shapes == ()


def test_4_vol_stays_off_and_says_why():
    assert "VOL" not in U.PUBLISHED_EFFECTS and "VOL" in U.EXCLUDED_EFFECTS
    for pr in (0.01, 0.5):
        assert _lead("VOL", pr).lane != U.PUBLISHED


def test_5_a_paper_counts_only_from_its_publication_date():
    assert _lead("PARTNER", 0.4, as_of="1990-04-29").lane != U.PUBLISHED
    assert _lead("PARTNER", 0.4, as_of="1990-04-30").lane == U.PUBLISHED
    assert _lead("VOLUME", 0.4, as_of="2002-11-29").lane != U.PUBLISHED
    mid = _lead("PARTNER", 0.4, as_of="2000-01-01")
    assert len(mid.citations) == 1                      # Hou 2007 not yet published
    assert len(_lead("PARTNER", 0.4).citations) == 2


def test_before_any_paper_the_finder_is_the_pre_cl249_one():
    """With no entry known by as_of the stripped set is empty and rule B reads the vocabulary alone."""
    lead = _lead("PARTNER", 0.4, as_of="1980-01-01")
    assert lead.catalogue_stripped == () and lead.lane == U.NONE_WEAK and lead.rule_b_none
    assert _lead("PARTNER", 0.01, as_of="1980-01-01").lane == U.NONE_STRONG


def test_an_absent_input_cannot_be_published():
    lead = _lead("VOLUME", 0.4, volume=False) if "VOLUME" in U.clusters_for(
        has_partner=True, has_volume=False) else None
    assert lead is None                                  # the VOLUME cluster is dropped, not invented
    assert U.catalogue_on("2026-09-30", tuple(U.clusters_for(has_partner=False, has_volume=False))) == ()


def test_a_lead_constructed_positionally_still_has_no_publication():
    """The ten positional fields are unchanged; the CL-249 fields default to 'not published'."""
    lead = U.Lead("X", 0.01, True, U.SHAPE_LEAD, "MA", "MA", False, False, 0.4, "linear")
    assert lead.published_effect is None and lead.route == "PROPOSER"


def test_the_decision_table_is_the_ruled_simulations_confirmed_arm():
    import itertools
    import sys
    from pathlib import Path
    repo = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "scripts"))
    sim = pytest.importorskip("scripts.mc_uu_improvements")
    for top, pr in itertools.product(U.CLUSTERS, (0.01, 0.2)):
        want, _ = sim.file_lead(True, top, pr, "IMPROVED-A-CONFIRMED")
        assert _lead(top, pr).lane == want, (top, pr)
