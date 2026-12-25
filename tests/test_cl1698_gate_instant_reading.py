"""F292 / CL-1698: the integrity gate reads `ts` as a UTC instant, never host-local.

`DataIntegrityGate._epoch` read a naive or date-only `ts` with
`datetime.fromisoformat(...).timestamp()`, which places a value with no offset
in the HOST's zone: on a GMT host a July bar sat 3600 s early and a December
bar did not (research/data/R-CL1245/interpreter_checks.txt). Its date-only
fallback was dead code, because `fromisoformat` already accepts a bare date,
and the only values that reached the fallback were numeric TEXT, which it read
as `toordinal() * 86400`: ordinal days in seconds, about 6.39e10, not an epoch
(research/data/R-CL1698/forms_on_head.txt).

The pipeline hands one `ts` to two readers: the evidence ledger's expiry pass
(`evidence_ledger.evidence_instant`, F292 / CL-1245) and this gate. They
disagreed, and the disagreement was the finding (R4 (a)). The gate now reads
through `evidence_instant`, so both say the same of every value.

RED plants fail on HEAD 2e5b6d50a; GREEN twins pass on HEAD and after. Every
expected value is UTC instant arithmetic, written as a literal here, never
computed by the code under test. The plants do not depend on the host's zone
in the direction that matters: on a UTC host the July date-only plant would
pass on HEAD, and every refusal plant fails on any host.
"""
from __future__ import annotations

import datetime as dt
import math

from adaptive_apex.runtime.data_integrity import DataIntegrityGate
from adaptive_apex.runtime.evidence_ledger import (
    EvidenceInstantInvalid, evidence_instant)

_E = DataIntegrityGate._epoch

# UTC instant arithmetic, by hand: 2026-07-01T00:00:00Z and 08:00:00Z,
# 2026-12-02T00:00:00Z.
JULY_1_UTC = 1782864000.0
JULY_1_0800_UTC = 1782892800.0
DEC_2_UTC = 1796169600.0


def _gate():
    return DataIntegrityGate(required_fields=("close_d",))


def _event(ts, price=100.0):
    return {"symbol": "TEST", "ts": ts, "close_d": price}


# ---------------------------------------------------------------- RED plants

def test_plant_a_date_only_ts_is_midnight_utc_in_summer():
    """'2026-07-01' names 00:00 UTC of its day (the rule `evidence_instant`
    and `series/provenance._timestamp_seconds` already carry). HEAD placed it
    at 23:00 UTC the day before on a GMT host."""
    assert _E("2026-07-01") == JULY_1_UTC


def test_plant_a_naive_time_names_no_instant_in_summer():
    assert _E("2026-07-01T08:00:00") is None


def test_plant_a_naive_time_names_no_instant_in_winter():
    """Refused in winter too: the reading must not depend on the season or on
    the host's zone setting, so no naive time is read at all."""
    assert _E("2026-12-02T08:00:00") is None


def test_plant_a_naive_midnight_is_not_taken_for_a_date():
    """'T00:00:00' with no offset is a naive TIME, not a date: refused, as the
    evidence ledger refuses it."""
    assert _E("2026-07-01T00:00:00") is None


def test_plant_numeric_text_is_not_read_as_ordinal_days():
    """Numeric TEXT such as '1767000000.5'. HEAD read it through
    the date fallback as ordinal days * 86400 (about 6.39e10). A number with
    no declared unit, sent as text, is refused rather than guessed."""
    assert _E("1767000000.5") is None
    assert _E("1000") is None
    assert _E("20260701") is None


def test_plant_a_bool_is_not_an_instant():
    assert _E(True) is None
    assert _E(False) is None


def test_plant_an_aware_datetime_is_read_as_its_instant():
    """An aware `datetime` names one instant; refusing it as malformed is the
    gate inventing a fault (its own docstring). A naive one stays refused."""
    aware = dt.datetime(2026, 7, 1, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=1)))
    assert _E(aware) == JULY_1_0800_UTC
    assert _E(dt.datetime(2026, 7, 1, 8, 0)) is None


def test_plant_gate_and_evidence_ledger_agree_on_every_form():
    """R4 (a): the two readers of one `ts` in the pipeline give one answer."""
    forms = ["2026-07-01", "2026-12-02", "2026-07-01T00:00:00",
             "2026-07-01T08:00:00", "2026-07-01T08:00:00Z",
             "2026-07-01T09:00:00+01:00", "1767000000.5", "1000",
             1767000000.5, 0, "nonsense", "", True,
             dt.datetime(2026, 7, 1, 8, tzinfo=dt.timezone.utc),
             dt.date(2026, 7, 1), dt.datetime(2026, 7, 1, 8)]
    for f in forms:
        try:
            want = evidence_instant(f, field_name="ts").timestamp()
        except EvidenceInstantInvalid:
            want = None
        assert _E(f) == want, f


def test_plant_a_naive_ts_is_refused_at_the_gate_as_malformed():
    verdict = _gate().evaluate(_event("2026-07-01T08:00:00"))
    assert not verdict.ok
    assert verdict.event_kind == "FIELD_MALFORMED"


def test_plant_a_daily_bar_after_a_late_epoch_bar_advances_the_stream():
    """Mixed feed, one symbol: an epoch bar at 2026-06-30T23:30Z, then the
    daily bar dated 2026-07-01 (00:00 UTC, 30 minutes later). HEAD read the
    daily bar at 23:00Z, BEFORE the epoch bar, and refused it as stale."""
    g = _gate()
    assert g.evaluate(_event(JULY_1_UTC - 1800.0)).ok
    verdict = g.evaluate(_event("2026-07-01"))
    assert verdict.ok, verdict.reason


def test_twin_a_date_only_bar_at_the_clock_is_not_future_stamped():
    """The decision clock at 2026-07-01T00:00:00Z exactly: the bar dated that
    day is AT the clock, not after it, and not before it either."""
    g = _gate()
    assert g.evaluate(_event("2026-07-01"), now=JULY_1_UTC).ok
    later = _gate().evaluate(_event("2026-07-02"), now=JULY_1_UTC)
    assert later.event_kind == "FUTURE_TIMESTAMP"


# --------------------------------------------------------------- GREEN twins

def test_twin_offset_instants_read_alike():
    assert _E("2026-07-01T08:00:00Z") == JULY_1_0800_UTC
    assert _E("2026-07-01T08:00:00+00:00") == JULY_1_0800_UTC
    assert _E("2026-07-01T09:00:00+01:00") == JULY_1_0800_UTC


def test_twin_finite_epoch_numbers_pass_through_and_non_finite_do_not():
    assert _E(1767000000.5) == 1767000000.5
    assert _E(1000) == 1000.0
    assert _E(float("nan")) is None
    assert _E(math.inf) is None


def test_twin_a_winter_date_only_ts_is_midnight_utc():
    assert _E("2026-12-02") == DEC_2_UTC


def test_twin_unreadable_text_and_none_name_no_instant():
    assert _E("nonsense") is None
    assert _E("") is None
    assert _E(None) is None


def test_twin_an_aware_sequence_passes_the_gate():
    g = _gate()
    for i in range(3):
        v = g.evaluate(_event(f"2026-06-0{1 + i}T08:00:00Z", 100.0 + i))
        assert v.ok, v.reason


def test_plant_evidence_instant_refuses_an_unrepresentable_epoch_by_its_own_type():
    """F292, found building CL-1698: `evidence_instant` (CL-1245, ea26e0898)
    let `fromtimestamp`'s OSError / OverflowError escape for an epoch the
    platform cannot represent (a millisecond epoch is one: 1767000000123 s is
    the year 57,962). The pipeline's expiry pass catches only
    `EvidenceInstantInvalid`, so the raw error left `process_market_event`
    untyped. It must be the typed refusal the docstring promises."""
    import pytest
    for v in (1767000000123, 1e15, 1e20, -1e20):
        with pytest.raises(EvidenceInstantInvalid):
            evidence_instant(v)
