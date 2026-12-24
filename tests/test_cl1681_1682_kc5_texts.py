"""F01 / CL-1681 and CL-1682 (session A12, 2026-12-24): what the record and the warning
say about KC5's universe must agree with the ruling and with the measurement.

CL-1681: R-KILL-6 ratified KC5's METHOD and left section 8's universe qualifier open
(ruling_register.py, R-KILL-6: "does NOT repair SS8's universe qualifier"). The judged
row's stated absence called that qualifier "KC5's ruled electorate".
CL-1682: the length warning said long histories are PENALISED on KC1. Measured on KC1's
own rule (scripts/mc_rcl1672_1_kc5_span.py, M1 on six seeds), a longer span PASSES more
often under an edge: the span moves the vote, and the sign was wrong.
"""
from adaptive_apex.research import cross_asset_validation as CAV
from adaptive_apex.research import validation_shadow as VS


def test_plant_kc5_absence_does_not_call_the_open_qualifier_ruled():
    reason = VS.kc5_reading("BTC-USD")["reason"]
    assert "ruled electorate" not in reason
    assert "open" in reason and "R-KILL-6" in reason and "R-CL1672-1" in reason


def test_twin_kc5_absence_still_names_the_ruled_method_and_its_seam():
    r = VS.kc5_reading("BTC-USD")
    assert r["formed"] is False
    assert "cross_asset_validation.evaluate" in r["method"]


def test_plant_length_warning_states_the_measured_direction():
    w = CAV.length_comparability_warning({"BTC": 6008, "AVAX": 2314})
    assert "penalises the longest" not in w
    assert "LENGTH-COMPARABILITY DEFECT" in w           # the tag readers match on
    assert "mc_rcl1672_1_kc5_span" in w


def test_twin_comparable_spans_raise_no_warning():
    assert CAV.length_comparability_warning({"BTC": 2400, "AVAX": 2314}) is None
