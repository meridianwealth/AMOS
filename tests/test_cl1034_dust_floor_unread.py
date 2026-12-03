"""F26 / CL-1034: an unread Kraken `ordermin` is UNKNOWN, never a floor of 0.0.

`LiveKrakenAdapter.dust_floor` read a missing or empty `ordermin` as 0.0, so the
live lifecycle's DUST arm (`live_lifecycle.on_entry_short`, `dust_floor=`) saw a
measured floor of zero and adopted every short fill as OPEN, recording it as
measured. Its consumer `LiveBot._dust_floor` says the opposite in its own
docstring: "None when the adapter cannot say - recorded by the lifecycle as
UNKNOWN, never read as zero". R-F28-1 (ruled, ledger addendum 1580) was
accepted on condition 1, that this lands first (research/R-CL810-order-race-
residue.md section 3.1; the gate's plant P1 is exactly the 0.0 case).

RED on HEAD before the build: the adapter plants (missing, empty, zero,
negative, unparseable) and the probe-plan plant (None and 0.0 ordermin).
GREEN twins: a real `ordermin` reads as its float, and the plan still builds
on a real floor. No test reaches a venue.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "postonly_probe_run.py"
_spec = importlib.util.spec_from_file_location("postonly_probe_run_cl1034", SCRIPT)
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

#: A book for the tests only; none of these is a recommended figure.
BOOK = dict(bid=47097.1, ask=47100.4, notional_gbp=7.0, price_decimals=1,
            far_pct=5.0, expire_s=60, rest_s=300, touch_timeout_s=120)


def _adapter(pair_info):
    """A real adapter whose AssetPairs answer is `pair_info` (None: no pair)."""
    a = LiveKrakenAdapter({"api_key": "k", "api_secret": "a2V5", "symbols": ("BTC-GBP",)})

    def public(path):
        assert path.startswith("AssetPairs?pair=")
        return {} if pair_info is None else {"XXBTZGBP": dict(pair_info)}

    a._public_request = public
    return a


@pytest.mark.parametrize("info", [
    {},                          # the key absent
    {"ordermin": ""},            # empty
    {"ordermin": None},          # null
    {"ordermin": "0"},           # zero is not a floor
    {"ordermin": "-0.0001"},     # negative is not a floor
    {"ordermin": "n/a"},         # unparseable
    {"ordermin": "nan"},         # not finite
    None,                        # the pair not in the answer at all
], ids=["absent", "empty", "null", "zero", "negative", "unparseable", "nan", "no_pair"])
def test_cl1034_plant_unread_ordermin_is_unknown_not_zero(info):
    """CL-1034 plant (R-F28-1 condition 1): an unread floor is None, never 0.0."""
    assert _adapter(info).dust_floor("BTC-GBP") is None


def test_cl1034_twin_real_ordermin_reads_as_its_float():
    """CL-1034 twin (R-F28-1 condition 1): a real ordermin is the floor."""
    assert _adapter({"ordermin": "0.00006"}).dust_floor("BTC-GBP") == pytest.approx(0.00006)


def test_cl1034_plant_unknown_floor_reaches_lifecycle_as_unknown():
    """CL-1034 plant (R-F28-1 condition 1): the DUST arm records UNKNOWN, not a measured 0.0."""
    lc = LiveLifecycleManager(LivePositionState(symbol="BTC-GBP"))
    lc.on_entry_submitted("E1")
    floor = _adapter({}).dust_floor("BTC-GBP")
    lc.on_entry_ended("E1", "CANCELLED", 0.00002, 100.0, dust_floor=floor)
    lc.on_entry_ended("E1", "CANCELLED", 0.00002, 100.0, dust_floor=floor)
    rec = lc.position.metadata["last_entry_outcome"]
    assert rec["dust_floor"] == "UNKNOWN"


@pytest.mark.parametrize("ordermin", [None, 0.0, -1.0, float("nan")],
                         ids=["none", "zero", "negative", "nan"])
def test_cl1034_plant_probe_plan_refuses_an_unread_floor(ordermin):
    """CL-1034 plant: the probe plan refuses a floor it was not given, never plans on 0.0."""
    with pytest.raises(P.ProbePlanRefused, match="minimum"):
        P.plan_acts(ordermin=ordermin, **BOOK)


def test_cl1034_twin_probe_plan_builds_on_a_real_floor():
    """CL-1034 twin: a real floor still plans four acts."""
    assert len(P.plan_acts(ordermin=0.00006, **BOOK)) == 4
