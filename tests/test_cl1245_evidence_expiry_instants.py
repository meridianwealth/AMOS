"""F292 / CL-1245: evidence expiry compares INSTANTS, never text.

`EvidenceLedger.expire` ordered `as_of` and `expires_at` as strings, so an
offset-bearing instant retired evidence early or late, `Z` and `+00:00` for one
instant disagreed, an epoch `ts` never expired anything, and an unparseable
`as_of` expired every item. The plants below are the audit's three constructed
cases (R12 W02.01) and four more of the same mechanism; the twins pin what must
NOT move: the date-only discipline `EligibilityRecord.expired_on` already rules
(`as_of >= expires_on`) and the K1 probe's existing date-only case.

Research and route: research/R-CL1245-evidence-expiry-instants.md.
"""

from __future__ import annotations

import datetime as _dt

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime import pipeline as pipeline_mod
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.evidence_ledger import (
    EvidenceLedger,
    EvidenceLedgerMisuse,
    EvidenceState,
)
from adaptive_apex.runtime.pipeline import RuntimePipeline

EXPIRY = "2026-12-02T00:00:00+00:00"
SYMBOL = "BTC-USD"


def _ledger(expires_at=EXPIRY):
    ledger = EvidenceLedger(CandidateLedger())
    ledger.record(evidence_id="E", instrument=SYMBOL, kind="UNIVERSE",
                  effective_at="2026-11-01T00:00:00+00:00",
                  recorded_at="2026-11-01T00:00:00+00:00",
                  expires_at=expires_at)
    return ledger


def _expired(as_of, expires_at=EXPIRY) -> bool:
    return _ledger(expires_at).expire(
        "E", recorded_at="2026-12-05T00:00:00+00:00", as_of=as_of) is not None


def _instant_refused():
    """The refusal type, read lazily so a plant on HEAD fails on its
    assertion, not on an import."""
    from adaptive_apex.runtime import evidence_ledger as mod
    return getattr(mod, "EvidenceInstantInvalid", None)


# ─────────────────────────────────────────────────────────── RED plants


def test_plant_offset_as_of_before_expiry_does_not_expire():
    """Audit case (a): 01:00+02:00 is 2026-12-01T23:00Z, an hour BEFORE."""
    assert not _expired("2026-12-02T01:00:00+02:00")


def test_plant_offset_as_of_after_expiry_expires():
    """20:00-05:00 on 12-01 is 2026-12-02T01:00Z, an hour AFTER."""
    assert _expired("2026-12-01T20:00:00-05:00")


def test_plant_z_and_plus_zero_are_one_instant():
    """'Z' and '+00:00' name the same instant; expiry is reached AT it."""
    assert _expired("2026-12-02T00:00:00+00:00", expires_at="2026-12-02T00:00:00Z")
    assert _expired("2026-12-02T00:00:00Z")


def test_plant_epoch_as_of_is_an_instant():
    """The live connector's `ts` is an epoch float (cost_registry.as_of_date's
    docstring); as text it sorted before every ISO expiry and never expired."""
    after = _dt.datetime(2026, 12, 2, 1, tzinfo=_dt.timezone.utc).timestamp()
    before = _dt.datetime(2026, 12, 1, 23, tzinfo=_dt.timezone.utc).timestamp()
    assert _expired(after)
    assert not _expired(before)


def test_plant_unparseable_as_of_is_refused_and_records_nothing():
    """Audit case (b): 'nonsense' expired the item. It must be refused, and
    the refusal must leave the belief's history untouched."""
    refused = _instant_refused()
    assert refused is not None and issubclass(refused, EvidenceLedgerMisuse)
    ledger = _ledger()
    with pytest.raises(refused):
        ledger.expire("E", recorded_at="2026-12-05T00:00:00+00:00",
                      as_of="nonsense")
    assert len(ledger.history("E")) == 1
    assert ledger.current("E").state is EvidenceState.ACTIVE


@pytest.mark.parametrize("as_of", ["2026-12-02T01:00:00", "", "   ", True,
                                   float("nan"), float("inf"), None])
def test_plant_naive_empty_or_non_instant_as_of_is_refused(as_of):
    """A naive datetime names no instant (whose midnight?); an empty string,
    a bool, NaN and inf are not instants at all."""
    refused = _instant_refused()
    assert refused is not None
    with pytest.raises(refused):
        _ledger().expire("E", recorded_at="2026-12-05T00:00:00+00:00",
                         as_of=as_of)


@pytest.mark.parametrize("expires_at", ["2026-13-40", "soon",
                                        "2026-12-02T00:00:00"])
def test_plant_unreadable_expiry_is_refused_at_record(expires_at):
    """An expiry that cannot be judged is refused when it is WRITTEN, not
    discovered at the first expiry pass, which may be weeks later."""
    refused = _instant_refused()
    assert refused is not None
    with pytest.raises(refused):
        _ledger(expires_at=expires_at)


def _instrument():
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _event(ts):
    return {
        "ts": ts, "symbol": SYMBOL, "venue": "kraken",
        "liquidity_role": "taker",
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
        "true_range_4h": 1.8, "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
    }


def test_plant_pipeline_keeps_evidence_an_hour_before_expiry():
    """The only caller threads `market_event['ts']`: an offset event an hour
    before expiry must report the belief ACTIVE."""
    ledger = _ledger()
    result = RuntimePipeline(evidence_ledger=ledger).process_market_event(
        instrument=_instrument(), market_event=_event("2026-12-02T01:00:00+02:00"))
    assert result.evidence_state == "ACTIVE"
    assert len(ledger.history("E")) == 1


def test_plant_pipeline_malformed_ts_expires_nothing_and_the_gate_refuses():
    """A malformed `ts` is the integrity gate's to refuse (FIELD_MALFORMED);
    the expiry pass must not turn it into an EXPIRED belief first."""
    ledger = _ledger()
    result = RuntimePipeline(evidence_ledger=ledger).process_market_event(
        instrument=_instrument(), market_event=_event("nonsense"))
    assert len(ledger.history("E")) == 1
    assert ledger.current("E").state is EvidenceState.ACTIVE
    assert result.evidence_state == "ACTIVE"
    assert result.intent is None


def test_plant_expiry_tick_is_the_utc_day():
    """`evidence_expires_tick` is the expiry's UTC day: 01:00+02:00 on 12-02
    is 23:00Z on 12-01, not the 12-02 its first ten characters say."""
    assert pipeline_mod._expiry_tick("2026-12-02T01:00:00+02:00") == \
        _dt.date(2026, 12, 1).toordinal()


# ─────────────────────────────────────────────────────────── GREEN twins


def test_twin_date_only_expiry_keeps_the_eligibility_discipline():
    """`EligibilityRecord.expired_on` is `as_of >= expires_on` on dates: a
    date-only expiry is reached at the start of its UTC day, and not before."""
    assert not _expired("2026-12-01T23:59:59+00:00", expires_at="2026-12-02")
    assert _expired("2026-12-02T00:00:00+00:00", expires_at="2026-12-02")
    assert _expired("2026-12-02", expires_at="2026-12-02")
    assert not _expired("2026-12-01", expires_at="2026-12-02")


def test_twin_same_format_utc_instants_unchanged():
    assert not _expired("2026-12-01T23:59:59+00:00")
    assert _expired("2026-12-02T00:00:00+00:00")
    assert _expired("2026-12-09T08:00:00+00:00")


def test_twin_no_expiry_is_never_judged_whatever_the_as_of():
    """An item with no `expires_at` returns None before any instant is read,
    so a garbage `as_of` on such an item stays harmless (order unchanged)."""
    ledger = _ledger(expires_at=None)
    assert ledger.expire("E", recorded_at="x", as_of="nonsense") is None


def test_plant_aware_datetime_and_date_objects_are_instants():
    assert _expired(_dt.datetime(2026, 12, 2, tzinfo=_dt.timezone.utc))
    assert not _expired(_dt.date(2026, 12, 1))
    assert _expired(_dt.date(2026, 12, 2))


def test_twin_pipeline_expires_after_the_instant():
    ledger = _ledger()
    result = RuntimePipeline(evidence_ledger=ledger).process_market_event(
        instrument=_instrument(), market_event=_event("2026-12-02T08:00:00+00:00"))
    assert result.evidence_state == "EXPIRED"
    assert ledger.current("E").state is EvidenceState.EXPIRED


def test_twin_expiry_tick_date_only_and_utc_unchanged():
    assert pipeline_mod._expiry_tick("2026-07-01") == _dt.date(2026, 7, 1).toordinal()
    assert pipeline_mod._expiry_tick("2026-12-02T00:00:00+00:00") == \
        _dt.date(2026, 12, 2).toordinal()
    assert pipeline_mod._expiry_tick(None) is None


# ───────────────────── CL-1699: the pass reaches every non-terminal belief


def _promoted_or_weakened(how):
    ledger = _ledger()
    if how == "PROMOTED":
        ledger.promote("E", recorded_at="2026-11-02T00:00:00+00:00",
                       new_observations=("corroborating-print",))
    else:
        ledger.contradict("E", recorded_at="2026-11-02T00:00:00+00:00",
                          observation="contradicting-print")
    ledger.support(decision_id="D1", evidence_ids=("E",))
    return ledger


@pytest.mark.parametrize("how", ["PROMOTED", "WEAKENED"])
def test_plant_cl1699_pipeline_expires_a_promoted_or_weakened_belief(how):
    """A belief moved out of ACTIVE still expires at its own `expires_at`,
    and the decisions resting on it are then listed for revisiting."""
    ledger = _promoted_or_weakened(how)
    result = RuntimePipeline(evidence_ledger=ledger).process_market_event(
        instrument=_instrument(), market_event=_event("2026-12-09T08:00:00+00:00"))
    assert ledger.current("E").state is EvidenceState.EXPIRED
    assert result.evidence_state == "EXPIRED"
    assert "D1" in result.evidence_revisit


@pytest.mark.parametrize("how", ["PROMOTED", "WEAKENED"])
def test_twin_cl1699_promoted_or_weakened_belief_kept_before_expiry(how):
    ledger = _promoted_or_weakened(how)
    result = RuntimePipeline(evidence_ledger=ledger).process_market_event(
        instrument=_instrument(), market_event=_event("2026-12-01T08:00:00+00:00"))
    assert ledger.current("E").state.value == how
    assert result.evidence_state == how
    assert result.evidence_revisit == ()
