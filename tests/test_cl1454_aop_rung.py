r"""F269 / CL-1454: the fee ladder can express a Kraken rung reached through
Assets on Platform (AoP), so the act Hussain ruled (addendum 379 ruling 4, USD
20,000 of plain fiat parked; currency ruled USD in addendum 1596) lowers the
price instead of halting it.

THE GAP (R3). `FeeLadder` keyed every rung on 30-day volume alone. A
TradeVolume row stating 38 bps at a 30-day volume of 18.34 sits on the 80 bps
volume rung, so `resolve_rung` raised `LadderContradiction` on every Kraken
lookup (A15's arm C, `scripts/measure_f212_kraken_tier_route.py`, re-run on
2026-12-14 against the live ledger's 2026-12-13 row: still raises).

PLANTS (RED on HEAD b1c90554 / 81996f1c): a same-day 38/22 row resolves to a
38 point on the AoP route; a one-day-stale 38/22 row resolves to a 38 point
whose high side is the ceiling (AoP is point-in-time, so it can lapse the next
day); the registry's commission leg is rebased to 38 end to end.
TWINS (green on HEAD and after): 80 at today's volume and 60 past 2,500 resolve
exactly as before, with no route named.
REFUSALS kept: a rate on neither route, an AoP taker whose maker is not the
rung's, and a lookup known before the AoP rung was committed all still raise.

Every row here is PLANTED in a temporary ledger; nothing reads or writes the
live store.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace
from datetime import date, timedelta

import pytest

from adaptive_apex.execution import account_fee_state as afs
from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import fee_ladder as fl
from adaptive_apex.execution import venue_fee_measure as vfm

LADDER = cr.KRAKEN_SPOT_RETAIL_LADDER
DECLARED = 80.0          # BTC-USD/kraken v2's registered commission
VOL_TODAY = 18.34087     # the live ledger's BTC-USD 30-day volume, 2026-12-13
#: A date after the AoP rung's commit, and inside BTC-USD v2's open range.
AFTER = date(2026, 12, 20)


def _plant(root, *, fee, maker, volume, on, instrument="BTC-USD", aop_usd=None):
    row = {"source": "TradeVolume", "measured": True, "venue": "kraken",
           "instrument": instrument, "run_on": on.isoformat(), "fee_bps": fee,
           "maker_fee_bps": maker, "volume_30d": volume,
           "volume_currency": "ZUSD", "tier_volume": 0.0, "next_fee_bps": None,
           "next_volume": None, "venue_pair": "XXBTZUSD",
           "basis": "PLANTED by tests/test_cl1454_aop_rung.py"}
    if aop_usd is not None:
        row["aop_usd"] = aop_usd
    with open(os.path.join(str(root), vfm.LEDGER_BASENAME), "a",
              encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _resolve(root, on):
    return fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                           known_by=on, declared_taker_bps=DECLARED,
                           root=str(root))


# ───────────────────────────────────────────── plants (RED on HEAD)

def test_plant_a_same_day_aop_rung_resolves_to_its_rate(tmp_path):
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER)
    r = _resolve(tmp_path, AFTER)
    assert r.point_bps == 38.0 and r.taker_bps == 38.0
    assert r.low_bps == r.high_bps == 38.0
    assert r.basis == fl.BASIS_MEASURED
    assert r.route == fl.ROUTE_AOP
    assert "Assets on Platform" in r.note


def test_plant_a_stale_aop_rung_keeps_its_point_and_opens_the_high_side(tmp_path):
    """AoP is assessed point-in-time (Kraken, S5 of R-CL778): a balance that
    dips lapses the tier at once, so a day-old 38 is a point with the ladder's
    ceiling above it, never a one-sided 38."""
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER)
    r = _resolve(tmp_path, AFTER + timedelta(days=1))
    assert r.point_bps == 38.0 and r.taker_bps is None
    assert r.high_bps == LADDER.ceiling_taker_bps
    assert r.low_bps == LADDER.floor_taker_bps
    assert r.exposure_bps == LADDER.ceiling_taker_bps - 38.0
    assert r.route == fl.ROUTE_AOP
    assert "point-in-time" in r.note


def test_plant_the_registry_rebases_the_commission_on_the_aop_rung(
        tmp_path, monkeypatch):
    """End to end through `CostRegistry`: the leg the estate charges is 38."""
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER)
    real = afs.rung_as_of
    monkeypatch.setattr(afs, "rung_as_of",
                        lambda *a, **k: real(*a, **{**k, "root": str(tmp_path)}))
    est = cr.build_default_registry().resolve(
        instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
        side="BUY", size_usd=1_000.0, as_of_timestamp=AFTER)
    assert est.commission.bps == 38.0


# ───────────────────────────────────────────── twins (green before and after)

def test_twin_the_volume_rung_at_todays_volume_is_unchanged(tmp_path):
    _plant(tmp_path, fee=80.0, maker=40.0, volume=VOL_TODAY, on=AFTER)
    r = _resolve(tmp_path, AFTER)
    assert (r.point_bps, r.low_bps, r.high_bps) == (80.0, 80.0, 80.0)
    assert getattr(r, "route", None) is None


def test_twin_the_volume_route_past_2500_is_unchanged(tmp_path):
    _plant(tmp_path, fee=60.0, maker=30.0, volume=2600.0, on=AFTER)
    r = _resolve(tmp_path, AFTER)
    assert (r.point_bps, r.low_bps, r.high_bps) == (60.0, 60.0, 60.0)
    assert getattr(r, "route", None) is None


def test_twin_the_registry_still_charges_80_at_the_volume_rung(
        tmp_path, monkeypatch):
    _plant(tmp_path, fee=80.0, maker=40.0, volume=VOL_TODAY, on=AFTER)
    real = afs.rung_as_of
    monkeypatch.setattr(afs, "rung_as_of",
                        lambda *a, **k: real(*a, **{**k, "root": str(tmp_path)}))
    est = cr.build_default_registry().resolve(
        instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
        side="BUY", size_usd=1_000.0, as_of_timestamp=AFTER)
    assert est.commission.bps == 80.0


# ───────────────────────────────────────────── the refusals stay

@pytest.mark.parametrize("fee,maker", [
    (45.0, 25.0),    # on neither route
    (38.0, 30.0),    # the AoP taker with a maker that is not the rung's
    (35.0, 20.0),    # tier 4 (USD 50K AoP): not committed, so not authorised
])
def test_a_rate_on_neither_route_still_raises(tmp_path, fee, maker):
    _plant(tmp_path, fee=fee, maker=maker, volume=VOL_TODAY, on=AFTER)
    with pytest.raises(fl.LadderContradiction) as exc:
        _resolve(tmp_path, AFTER)
    assert "R4 clause (a)" in str(exc.value)


def test_a_lookup_known_before_the_aop_rung_was_committed_still_raises(tmp_path):
    """Bitemporal: a decision known before the AoP rung was committed could not
    have known it, so a 38 then is the contradiction it always was."""
    before = LADDER.aop_rungs[0].recorded_at - timedelta(days=1)
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=before)
    with pytest.raises(fl.LadderContradiction):
        _resolve(tmp_path, before)


def test_an_aop_rung_is_never_dearer_than_the_volume_rung_it_replaces(tmp_path):
    """Best of the measures (Kraken S3): an AoP rung is taken only where it is
    CHEAPER than the volume rung. Past 2,500 the volume rung is 60, and a stated
    38 there is the incomplete ladder's case (beyond the last known rung), not an
    AoP claim, so no route is named."""
    _plant(tmp_path, fee=38.0, maker=22.0, volume=2600.0, on=AFTER)
    r = _resolve(tmp_path, AFTER)
    assert r.point_bps == 38.0 and r.route is None


# ───────────────────────────────────────────── the committed rung's own shape

def test_the_committed_aop_rung_is_the_ruled_one_with_its_provenance():
    assert len(LADDER.aop_rungs) == 1
    g = LADDER.aop_rungs[0]
    assert (g.from_aop_usd, g.taker_bps, g.maker_bps) == (20_000.0, 38.0, 22.0)
    assert "379" in g.basis and "1596" in g.basis
    assert "kraken.com/pro/fees" in g.basis
    assert g.recorded_at >= date(2026, 12, 14)


@pytest.mark.parametrize("kw,fragment", [
    ({"from_aop_usd": 0.0}, "above zero"),
    ({"taker_bps": -1.0}, "negative"),
    ({"basis": ""}, "R1"),
])
def test_a_malformed_aop_rung_raises(kw, fragment):
    base = dict(from_aop_usd=20_000.0, taker_bps=38.0, maker_bps=22.0,
                basis="x", recorded_at=date(2026, 12, 14))
    base.update(kw)
    with pytest.raises(fl.LadderMisuse) as exc:
        replace(LADDER, aop_rungs=(fl.AopRung(**base),))
    assert fragment in str(exc.value)


def test_an_off_span_aop_rung_is_never_matched(tmp_path):
    """The span is enforced where it matters, at resolution: a stated rate
    outside the ladder's [floor, ceiling] refuses before AoP is asked, so a
    rung registered off the span can never price anything."""
    g = LADDER.aop_rungs[0]
    odd = replace(LADDER, aop_rungs=(replace(g, taker_bps=90.0, maker_bps=None),))
    _plant(tmp_path, fee=90.0, maker=None, volume=VOL_TODAY, on=AFTER)
    with pytest.raises(fl.LadderContradiction) as exc:
        fl.resolve_rung(odd, venue="kraken", instrument="BTC-USD", known_by=AFTER,
                        declared_taker_bps=DECLARED, root=str(tmp_path))
    assert "not on the committed ladder" in str(exc.value)


def test_two_aop_rungs_at_one_rate_are_a_misregistration():
    """The venue's stated rate is what identifies the rung (TradeVolume reports
    no AoP figure), so two committed AoP rungs at one taker rate could not be
    told apart."""
    g = LADDER.aop_rungs[0]
    with pytest.raises(fl.LadderMisuse):
        replace(LADDER, aop_rungs=(g, replace(g, from_aop_usd=50_000.0)))


# ───────────────────────────────────────────── CL-1456: the venue's own AoP value
#
# PLANTS (RED on HEAD 81996f1c): the writer asks `fee_schedule` and records
# `inputs.domain_assets_on_platform` as `aop_usd`; the read-back carries it; an
# AoP rate stated with an AoP value under the threshold refuses; an AoP value
# over the threshold while the venue states the volume rate is priced at the
# stated rate WITH a note. TWIN: a response with no `inputs` records None.

SECRET = "c2VjcmV0"          # base64("secret"): a planted key, not a credential


def _tv(inputs=None):
    res = {"currency": "ZUSD", "volume": "18.34",
           "fees": {"XXBTZUSD": {"fee": "0.8000", "minfee": "0.0500",
                                 "maxfee": "0.8000", "nextfee": "0.6000",
                                 "nextvolume": "2500.0", "tiervolume": "0.0"}},
           "fees_maker": {"XXBTZUSD": {"fee": "0.4000"}}}
    if inputs is not None:
        res["inputs"] = inputs
    return {"error": [], "result": res}


def test_plant_the_writer_asks_fee_schedule_and_records_the_aop_value():
    seen = {}

    def post(url, data, headers):
        seen["data"] = data
        return _tv({"domain_assets_on_platform": "20345.17"})

    rows = vfm.kraken_trade_volume(api_key="K", api_secret=SECRET,
                                   instruments=["BTC-USD"], run_on="2026-12-20",
                                   nonce=1, post=post)
    assert seen["data"]["fee_schedule"] == "true"
    assert seen["data"]["fee-info"] == "true", "the legacy fields are still asked"
    assert rows[0]["aop_usd"] == 20345.17
    assert rows[0]["raw"]["inputs"] == {"domain_assets_on_platform": "20345.17"}


@pytest.mark.parametrize("inputs", [None, {}, {"domain_assets_on_platform": ""},
                                    {"domain_assets_on_platform": "n/a"}])
def test_twin_no_aop_figure_is_none_never_zero(inputs):
    rows = vfm.kraken_trade_volume(api_key="K", api_secret=SECRET,
                                   instruments=["BTC-USD"], run_on="2026-12-20",
                                   nonce=1, post=lambda u, d, h: _tv(inputs))
    assert rows[0]["aop_usd"] is None
    assert rows[0]["fee_bps"] == 80.0


def test_plant_the_read_back_carries_the_aop_value(tmp_path):
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER,
           aop_usd=20500.0)
    r = afs.rung_as_of("kraken", "BTC-USD", known_by=AFTER, root=str(tmp_path))
    assert r.aop_usd == 20500.0
    _plant(tmp_path, fee=80.0, maker=40.0, volume=VOL_TODAY,
           on=AFTER + timedelta(days=1))
    assert afs.rung_as_of("kraken", "BTC-USD", known_by=AFTER + timedelta(days=1),
                          root=str(tmp_path)).aop_usd is None


def test_plant_an_aop_rate_stated_under_its_threshold_raises(tmp_path):
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER,
           aop_usd=19_000.0)
    with pytest.raises(fl.LadderContradiction) as exc:
        _resolve(tmp_path, AFTER)
    assert "USD 19000.0" in str(exc.value) and "R4 clause (a)" in str(exc.value)


def test_twin_an_aop_rate_stated_over_its_threshold_prices(tmp_path):
    _plant(tmp_path, fee=38.0, maker=22.0, volume=VOL_TODAY, on=AFTER,
           aop_usd=20_500.0)
    r = _resolve(tmp_path, AFTER)
    assert r.point_bps == 38.0 and r.route == fl.ROUTE_AOP


def test_plant_an_unsurfaced_aop_tier_prices_the_stated_rate_and_says_so(tmp_path):
    """R-CL778 D4: if the venue's fee does not reflect an AoP tier, the estate
    over-charges (80 against 38) and never under-charges, and the note is the
    first measurement of it."""
    _plant(tmp_path, fee=80.0, maker=40.0, volume=VOL_TODAY, on=AFTER,
           aop_usd=20_500.0)
    r = _resolve(tmp_path, AFTER)
    assert r.point_bps == 80.0 and r.route is None
    assert "R-CL778 D4" in r.note and "does not reflect the AoP tier" in r.note
