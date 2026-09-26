r"""HC-DQ-4 and HC-DQ-5: ten SLIs, and exactly two ways to say something.

Register rows D04 and D05.

      D04's pin   "no SLO is defined per series; the remedy is the primary
                  source's own 'combining smaller services for monitoring
                  purposes'"
      D05's pin   "an actionable vendor finding reaches the work-order
                  ledger, never report text alone"

**NO THRESHOLD IS INVENTED.** Addendum 406 ruled the default — a FAULT
files, everything else reports — and deferred the two rates to `HC-DQ-5b`,
*"DEFERRED TO MEASUREMENT, not awaiting a ruling"*. G04 records why: the
four-week budget is **6.72 failures**, so *"10% of the window's budget"* is
**0.67 — below one**, which a discrete count cannot express.
"""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.refusal import RefusalRecord
from adaptive_apex.data_vendors.vendor_slo import (
    BURN_RATE_AT_TEN_PERCENT, CHANNELS, MAX_SLIS, Observation, REPORT_LINE,
    SLIKey, SLIS, SLONotDefined, WORK_ORDER, aggregate, channel_for, route,
    sli_for, slo_line,
)


def _rec(vendor="binance", status=400, code="-1121") -> RefusalRecord:
    return RefusalRecord(vendor=vendor, http_status=status, body_code=code,
                         symbol="X", interval="1h", detail="d",
                         classified=True)


# --------------------------------------------------------------------------
# D04 — THE LEVEL
# --------------------------------------------------------------------------

def test_the_sli_set_is_small_enough_to_be_a_summary():
    """Ten, and the ceiling comes from the estate's own
    five-or-fewer-per-component guidance with the vendors as components."""
    assert len(SLIS) == 10
    assert len(SLIS) <= MAX_SLIS


def test_an_undeclared_sli_is_refused_not_invented():
    """**Inventing one on demand is how the set grows past the point
    where it summarises anything** — one caller at a time, invisibly."""
    with pytest.raises(SLONotDefined):
        sli_for("binance", "some-new-endpoint")
    with pytest.raises(SLONotDefined):
        sli_for("nobody", "klines")
    assert str(sli_for("binance", "klines")) == "binance/klines"


def test_no_sli_is_keyed_on_a_series():
    """The pin. Every key is (vendor, endpoint) and nothing carries a
    symbol — a per-series SLO over a handful of requests measures noise."""
    for vendor, endpoint in SLIS:
        assert "/" not in vendor and vendor.islower()
        assert endpoint and not endpoint.startswith(("BTC", "AMD"))
    key = sli_for("kraken", "OHLC")
    assert not hasattr(key, "symbol")


def test_aggregation_collapses_many_series_into_one_row():
    """3,000 series, one SLI."""
    records = [_rec() for _ in range(3000)]
    obs = aggregate(records, endpoint_of=lambda r: "klines")
    assert list(obs) == ["binance/klines"]
    assert obs["binance/klines"].requests == 3000


def test_only_faults_count_against_the_sli():
    """A REFUSAL is the vendor answering correctly. Counting it as a
    failure would make an accurate universe look like an outage."""
    records = [_rec(), _rec(), _rec(status=503, code=None)]
    obs = aggregate(records, endpoint_of=lambda r: "klines")
    row = obs["binance/klines"]
    assert row.requests == 3 and row.faults == 1


def test_no_requests_is_unmeasured_not_perfect():
    """**Zero over zero is not 100% reliability.**"""
    o = Observation(SLIKey("binance", "klines"), requests=0, faults=0,
                    window_days=28)
    assert o.rate is None
    assert "nothing counted" in slo_line({})


def test_the_burn_rate_figure_the_row_records_is_corrected():
    """**An evidence correction, carried rather than silently dropped.**

    The register records *"one failure is a 1,000x burn rate against
    99.9%"*. 0.10 consumed of a 0.001 budget is 100x. The row's
    CONCLUSION stands — a hundredfold burn is still the pathology — and
    G04's own arithmetic from the same measurement is internally
    consistent, which is why this reads as a slip.
    """
    assert BURN_RATE_AT_TEN_PERCENT == 100
    assert round(0.10 / 0.001) == BURN_RATE_AT_TEN_PERCENT


# --------------------------------------------------------------------------
# D05 — EXACTLY TWO CHANNELS
# --------------------------------------------------------------------------

def test_there_are_exactly_two_channels():
    """Google's SRE definition is the reason: *"pages and tickets are the
    only valid ways to get a human to take action."* A report line is not
    an action channel, which is why it is the other one and not a third."""
    assert set(CHANNELS) == {WORK_ORDER, REPORT_LINE}


def test_a_fault_files_a_work_order():
    assert channel_for(_rec(status=503, code=None)) == WORK_ORDER


@pytest.mark.parametrize("vendor,status,code", [
    ("binance", 400, "-1121"),          # REFUSAL
    ("kraken", 200, "EQuery:Unknown asset pair"),   # REFUSAL
    ("binance", 429, None),             # THROTTLE
    ("eodhd", 402, None),               # QUOTA
])
def test_everything_else_reports(vendor, status, code):
    """The ruled default, exercised across all three non-FAULT buckets."""
    assert channel_for(_rec(vendor, status, code)) == REPORT_LINE


def test_every_record_lands_in_exactly_one_channel():
    """A record in neither is a silence; one in both is a report line
    pretending to be actionable."""
    records = [_rec(), _rec(status=503, code=None), _rec("eodhd", 402, None)]
    routed = route(records)
    assert sum(len(v) for v in routed.values()) == len(records)
    assert set(routed) == set(CHANNELS)
    assert len(routed[WORK_ORDER]) == 1
    assert len(routed[REPORT_LINE]) == 2


def test_the_channel_is_read_from_the_taxonomy_not_restated():
    """If HC-DQ-1's buckets change, this follows rather than drifting."""
    import inspect
    from adaptive_apex.data_vendors import vendor_slo as mod
    src = inspect.getsource(mod.channel_for)
    assert "classify(" in src


def test_no_rate_threshold_is_implemented():
    """**HC-DQ-5b is DEFERRED TO MEASUREMENT, and a threshold here would
    pre-empt a ruling.** The channel is chosen by classification, never by
    a rate, until there are counted buckets to derive one from.
    """
    import ast
    import inspect
    from adaptive_apex.data_vendors import vendor_slo as mod

    # AST, not a text search. Two earlier checks written today matched
    # their own docstrings — the language judgement REG-35e refuted,
    # committed three times in one session. A threshold is a NUMERIC
    # COMPARISON, which the tree shows and prose cannot fake.
    fn = ast.parse(inspect.getsource(mod.channel_for)).body[0]
    numbers = [n for n in ast.walk(fn)
               if isinstance(n, ast.Constant) and isinstance(n.value, float)]
    compares = [n for n in ast.walk(fn) if isinstance(n, ast.Compare)
                and any(isinstance(op, (ast.Gt, ast.GtE, ast.Lt, ast.LtE))
                        for op in n.ops)]
    assert not numbers, f"a rate literal in the channel rule: {numbers}"
    assert not compares, "an ordering comparison is a threshold"


def test_the_report_line_states_the_level_and_the_deferral():
    obs = aggregate([_rec(), _rec(status=503, code=None)],
                    endpoint_of=lambda r: "klines")
    line = slo_line(obs)
    assert "binance/klines 1/2" in line
    assert "never per series" in line
    assert "deferred to HC-DQ-5b" in line
