"""F85 / CL-741: a registered spread that does not declare its statistic is read
against BOTH the sample's median and its p90 (R-CL741-1, option (c'), RULED by
Hussain, "both", ledger note d374390f under addendum 1421).

EQUAL where both read EQUAL, DRIFT where both read DRIFT, otherwise the named
third state STATISTIC_DEPENDENT carrying both figures; a DRIFT on an undeclared
point prescribes no statistic; the third state is raised by both consumers
(`alerts.rules.cost_drift` and `full_assurance._cost_drift`) beside DRIFT and
ABSENT. A schedule that DECLARES its statistic (CL-711) is read as before.
Research and the pre-registered gate: `research/R-F85-entitlement-and-what-
waits-on-it.md` sections 7 and 11 to 16; the build's conformance leg is
`scripts/mc_cl741_built_conformance.py`.
"""
from __future__ import annotations

import ast
import os

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.execution import venue_fee_measure as vf

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ON = "2026-11-13"

#: Kraken BTC-USD's stored 2026-10-30 night (section 12 of the research note):
#: the median under the 1 bp touch bound, the p90 above it. Registered 0.0.
KRAKEN_TAIL = {"run_on": ON, "venue": "kraken", "instrument": "BTC-USD",
               "source": "public Ticker", "measured": True,
               "median_spread_bps": 0.013, "p90_spread_bps": 1.877,
               "two_sided": 10, "samples": 10}

#: CHFZAR's stored 2026-10-01 sample (`data/health/ibkr_quote_spreads.jsonl`,
#: median 1.226, p90 1.425), against the undeclared 1.309 point.
FX_ROW = {"run_on": ON, "venue": "ibkr", "instrument": "CHFZAR",
          "source": "quote sample", "measured": True,
          "median_spread_bps": 1.226, "p90_spread_bps": 1.425,
          "two_sided": 12, "samples": 12}


def _one(row):
    return vf.drift_vs_registry([row], on=ON)[0]


def test_plant_red_a_tail_night_on_an_undeclared_zero_point_is_STATISTIC_DEPENDENT():
    """RED on HEAD ac8dccde: the median read called this night EQUAL."""
    got = _one(KRAKEN_TAIL)
    assert got["status"] == "STATISTIC_DEPENDENT", got
    assert got["statistic"] == "UNDECLARED"
    assert got["measured_median_bps"] == pytest.approx(0.013)
    assert got["measured_p90_bps"] == pytest.approx(1.877)
    assert "0.013" in got["detail"] and "1.877" in got["detail"]


def test_plant_red_a_drift_on_an_undeclared_point_prescribes_no_statistic():
    """RED on HEAD: the act read 'a new dated version with the measured median
    spread', naming the statistic to register for a point that declared none."""
    got = _one(dict(FX_ROW, median_spread_bps=2.40, p90_spread_bps=2.90))
    assert got["status"] == "DRIFT", got
    assert "measured median" not in got["detail"]
    assert "say which statistic" in got["detail"]


def test_plant_red_an_undeclared_row_without_a_p90_is_NOT_COMPARABLE():
    """RED on HEAD: a median alone was read and given a verdict."""
    row = {k: v for k, v in FX_ROW.items() if k != "p90_spread_bps"}
    got = _one(row)
    assert got["status"] == "NOT_COMPARABLE", got
    assert "median and the p90" in got["detail"]


def test_twin_green_both_statistics_inside_tolerance_read_EQUAL():
    got = _one(FX_ROW)
    assert got["status"] == "EQUAL", got
    assert got["registry_instrument"] == "CHFZAR.FOREX"
    assert got["statistic"] == "UNDECLARED"


def test_twin_green_a_healthy_zero_point_night_reads_EQUAL():
    got = _one(dict(KRAKEN_TAIL, median_spread_bps=0.013, p90_spread_bps=0.020))
    assert got["status"] == "EQUAL", got


def test_the_median_read_alone_can_not_decide_a_split():
    """Median inside, p90 outside, and the reverse: both are the third state."""
    up = _one(dict(FX_ROW, median_spread_bps=1.30, p90_spread_bps=1.90))
    down = _one(dict(FX_ROW, median_spread_bps=0.90, p90_spread_bps=1.30))
    assert up["status"] == down["status"] == "STATISTIC_DEPENDENT"


def test_a_declared_p90_point_is_read_as_before():
    row = {"run_on": ON, "venue": "ibkr", "instrument": "AMD.US",
           "source": "quote sample", "measured": True,
           "median_spread_bps": 6.00, "p90_spread_bps": 9.14,
           "two_sided": 17, "samples": 17}
    got = _one(row)
    assert got["status"] == "EQUAL" and got["statistic"] == "p90", got
    assert "measured_median_bps" not in got


def test_the_nightly_line_names_the_third_state_with_both_figures():
    line = vf.one_line([_one(KRAKEN_TAIL)])
    assert "STATISTIC_DEPENDENT=1" in line
    assert "STATISTIC_DEPENDENT: kraken/BTC-USD" in line
    assert "median 0.013" in line and "p90 1.877" in line


def test_the_acted_statuses_carry_the_third_state():
    assert vf.ACTED_STATUSES == ("DRIFT", "ABSENT", "STATISTIC_DEPENDENT")


def test_the_alert_rule_raises_the_third_state(monkeypatch, tmp_path):
    monkeypatch.setattr(vf, "latest_measurements", lambda root: [KRAKEN_TAIL])
    out, notes = rules.cost_drift(str(tmp_path), day=ON)
    assert notes == []
    assert [c.key for c in out] == ["cost:STATISTIC_DEPENDENT:BTC-USD:kraken"]


def test_the_alert_rule_stays_quiet_on_an_equal_night(monkeypatch, tmp_path):
    monkeypatch.setattr(vf, "latest_measurements", lambda root: [FX_ROW])
    out, _ = rules.cost_drift(str(tmp_path), day=ON)
    assert out == []


def test_both_consumers_read_the_one_tuple_never_their_own_list():
    """A consumer with its own ("DRIFT", "ABSENT") literal would leave the third
    state quiet there, which is break c2 of the research note."""
    for rel, fn_name in (("adaptive_apex/alerts/rules.py", "cost_drift"),
                         ("adaptive_apex/health/full_assurance.py", "_cost_drift")):
        src = open(os.path.join(REPO, rel), encoding="utf-8").read()
        fn = next(n for n in ast.walk(ast.parse(src))
                  if isinstance(n, ast.FunctionDef) and n.name == fn_name)
        body = ast.get_source_segment(src, fn)
        assert "ACTED_STATUSES" in body, rel
        assert '("DRIFT", "ABSENT")' not in body, rel
