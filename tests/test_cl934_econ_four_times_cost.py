"""CL-934 (F246): R-ECON-1's binding conjunct in `adaptive_apex/testing/capital_framework.py` `economic`.

R-ECON-1, in the register's words: "We only take a trade if the backtest says it earns at least four times what
it costs to trade." Measured 2026-11-20 on an export of 22f4b985: replacing the four-times-cost conjunct of
`economic` with `True` changed no outcome in any of the 9 test files that touch the economics rule. These nodes
fail under that plant (the declared plant of R-ECON-1 in `adaptive_apex/governance/declared_plants.py`). Each
test names the ruling in its own docstring: the lens links a test NODE to a ruling only by the node's own lines.

Every figure is read from the rule's owner through `econ_rule()`, never written here: the bar is
`min_edge_to_cost / haircut` times the cost (2.0 / 0.5 = 4 on 2026-11-20), and the cases sit either side of it
with the NET conjunct passing on both sides, so only the four-times conjunct can decide them.
"""
from __future__ import annotations

import pytest

from adaptive_apex.testing.capital_framework import econ_rule, economic


@pytest.fixture(scope="module")
def rule():
    return econ_rule()


def _bar(rule) -> float:
    return rule["min_edge_to_cost"] / rule["haircut"]


@pytest.mark.parametrize("cost_bps", [40.0, 160.0, 320.0])
def test_r_econ_1_refuses_a_trade_earning_less_than_the_bar_times_its_cost(rule, cost_bps):
    """R-ECON-1: below the bar the trade is refused, by the four-times conjunct alone."""
    gross = 0.75 * _bar(rule) * cost_bps
    # the net conjunct PASSES here, so a refusal can only come from the four-times conjunct
    assert (gross - cost_bps) * rule["haircut"] >= rule["min_net_edge_bps"]
    assert economic(gross, cost_bps, rule) is False


@pytest.mark.parametrize("cost_bps", [40.0, 160.0, 320.0])
def test_r_econ_1_admits_a_trade_at_the_bar_times_its_cost(rule, cost_bps):
    """R-ECON-1: at the bar the trade is admitted."""
    assert economic(_bar(rule) * cost_bps, cost_bps, rule) is True


def test_r_econ_1_reads_four_times_cost_today(rule):
    """R-ECON-1's own words, against its owner's figures: a re-ruling that moves either figure turns this
    red, which is the point (S6: the record is corrected, never silently followed)."""
    assert _bar(rule) == pytest.approx(4.0)
