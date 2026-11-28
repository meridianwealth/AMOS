r"""CP-XRP: a ratified traded-universe member that could not be priced.

Register row F02. The pin: **"`XRP-USD`/kraken resolves to a dated
schedule, or the instrument is removed from `traded_universe`; a ratified
member that raises `CostScheduleAbsent` is a FINDING, never a silent
hold."**

WHICH HALF OF THE PIN, AND WHY
================================
Registering, not removing. **Removing a ratified member of
`traded_universe` is a governance act and not engineering's** — the row's
own blocked-on says the alternative is *"a registration, not a measurement
problem"*.

PROVENANCE (R1), AND WHAT DOES NOT CARRY OVER
===============================================
The 80 bps taker figure is **Kraken's published tier**, which the venue
keys on account volume and class rather than on the pair — the same
primary source as BTC-USD v2's. **That is the only part that carries
over.** BTC-USD v2 was ADDITIONALLY verified against the venue's own fill
records; XRP-USD has no fills, so this schedule is interim and unmeasured
for the pair, and says so in its own `stated_gaps`.

The distinction matters because the two schedules resolve to the same
number and only one of them has been seen to be true in practice.

IT ALSO FIRES A REVISIT TRIGGER THAT HAD ALREADY FIRED UNNOTICED
==================================================================
Legacy #43 carried its own trigger — *"revisit before the traded universe
grows past one instrument"* — and the universe grew on 2026-08-20. The
trigger fired over a month ago and nobody saw it.
"""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.execution.cost_registry import (
    CostScheduleAbsent, build_default_registry, kraken_xrp_usd_spot_taker,
)

AS_OF = dt.date(2026, 9, 26)


def _resolve(instrument, venue="kraken", side="BUY", as_of=AS_OF):
    return build_default_registry().resolve(
        instrument_id=instrument, venue_id=venue,
        account_class="retail_spot", side=side, size_usd=1000.0,
        as_of_timestamp=as_of)


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

def test_xrp_usd_on_kraken_now_resolves():
    """It raised `CostScheduleAbsent` while being a ratified member."""
    assert _resolve("XRP-USD").total_bps == 80.0


def test_it_resolves_on_both_sides_of_a_round_trip():
    """A member that prices one leg and not the other still cannot produce
    a net-of-cost number."""
    assert _resolve("XRP-USD", side="BUY").total_bps == 80.0
    assert _resolve("XRP-USD", side="SELL_TO_CLOSE").total_bps == 80.0


def test_the_schedule_is_dated_and_bitemporal_like_every_other():
    """A decision made before the registration must still resolve to what
    applied THEN — which for this pair is nothing, correctly."""
    schedule = kraken_xrp_usd_spot_taker()
    assert schedule.effective_from == dt.date(2026, 9, 26)
    assert schedule.recorded_at == dt.date(2026, 9, 26)
    with pytest.raises(CostScheduleAbsent):
        _resolve("XRP-USD", as_of=dt.date(2026, 9, 25))


def test_an_unregistered_pair_still_raises():
    """**The no-silent-zero rule is untouched.** This row registers ONE
    pair; it does not soften the refusal for anything else."""
    with pytest.raises(CostScheduleAbsent):
        _resolve("DOGE-USD")


# --------------------------------------------------------------------------
# PROVENANCE, AND WHAT IS NOT CLAIMED
# --------------------------------------------------------------------------

def test_the_rate_is_the_published_tier_not_a_reuse_of_btcs_measurement():
    """They resolve to the same number for different reasons, and the
    schedule says which."""
    gaps = " ".join(kraken_xrp_usd_spot_taker().stated_gaps)
    assert "published tier" in gaps
    assert "volume and account rather than on the pair" in gaps
    assert "has NOT been verified against a fill on THIS pair" in gaps


def test_it_declares_itself_interim_and_unmeasured():
    """Re-pointed 2026-10-01 for `X19 CP-XRP-GRADE` (addendum 458).

    It asserted the PROVISIONAL marking. Hussain discharged that marking,
    so asserting it would now pin a state the record has ruled out of
    existence. The ratification is the reason the expectation moved, and
    it is NOT a check bent to fit a build: no production behaviour
    changed and no figure moved (80 = 80).

    **INTERIM is asserted unchanged on purpose.** Discharging PROVISIONAL
    is a statement about AUTHORITY, not about evidence: a fee response is
    the venue stating the rate, never a fill paying it. A ratification
    that silently upgraded the evidence grade too is the error this
    assertion exists to catch.

    **RE-POINTED AGAIN 2026-10-02 (`G27 CP-IMPACT-GUM`, addendum 512), and the
    reason is a trap this estate keeps meeting.** The bare assertion
    `"PROVISIONAL pending confirmation" not in gaps` could not tell WHICH
    COMPONENT a marking belonged to. `G27` registered a PROVISIONAL marking on
    the IMPACT BAND — a different component from the fee — and the bare check
    fired on it. **The fee's discharge is what this test protects**, so it now
    asserts that specifically: the fee marking is gone, and an impact-band
    marking is allowed to exist beside it because it is about different
    evidence.
    """
    gaps = " ".join(kraken_xrp_usd_spot_taker().stated_gaps)
    assert "INTERIM and UNMEASURED" in gaps
    assert "RATIFIED 2026-10-01" in gaps
    assert "DISCHARGED" in gaps
    assert "a fee response is the venue stating the rate" in gaps

    # the FEE's provisional marking is discharged and must not return
    assert "FEE PROVISIONAL" not in gaps
    # an IMPACT BAND marking is a separate claim about separate evidence
    assert "IMPACT BAND" in gaps and "PROVISIONAL" in gaps


def test_the_unmeasured_components_are_zero_and_say_why():
    """*"Not zero because they were measured at zero — zero because they
    were not measured."* The same posture as every other schedule."""
    s = kraken_xrp_usd_spot_taker()
    assert s.spread_bps == 0.0 and s.slippage_bps == 0.0
    assert s.impact_coefficient == 0.0
    assert any("not separately measured" in g for g in s.stated_gaps)


def test_the_gaps_reach_the_resolved_estimate():
    """A gap declared on a schedule nobody reads is not a disclosure."""
    estimate = _resolve("XRP-USD")
    assert len(estimate.stated_gaps) >= 3
    assert any("INTERIM" in g for g in estimate.stated_gaps)


# --------------------------------------------------------------------------
# IT CHANGES NOTHING ELSE
# --------------------------------------------------------------------------

def test_btc_usd_is_untouched_on_both_sides_of_its_fee_change():
    """The bitemporal split that the registry exists for must survive a
    new pair being added beside it."""
    assert _resolve("BTC-USD", as_of=dt.date(2026, 6, 15)).total_bps == 40.0
    assert _resolve("BTC-USD", as_of=dt.date(2026, 9, 26)).total_bps == 80.0


def test_the_registry_gained_exactly_one_schedule():
    schedules = build_default_registry()._schedules
    xrp = [s for s in schedules if s.instrument_id == "XRP-USD"]
    assert len(xrp) == 1
    assert xrp[0].venue == "kraken"


def test_the_new_pair_is_now_quote_samplable():
    """`CP-QUOTE-COV`'s set is DERIVED, so this appears there with no
    edit — which is the reason it was derived rather than listed."""
    from adaptive_apex.execution.quote_coverage import samplable
    pairs = sorted({(s.instrument_id, s.venue)
                    for s in build_default_registry()._schedules})
    assert ("XRP-USD", "kraken") in samplable(pairs)
