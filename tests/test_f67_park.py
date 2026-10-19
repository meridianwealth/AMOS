"""F67 / R-F67-1 (RULED by Hussain, ledger addendum 797): martingale_dca is
PARKED as untestable under full-or-flat sizing. The family stays admitted,
reads UNTESTABLE UNDER E13 with that reason on every cell, and its 63 past rows
are recorded as verdicts on a different rule, nothing deleted.
"""
import json
import os

import pytest
import yaml

from adaptive_apex.research import theme_variants as tv

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_plant_the_shipped_plan_withholds_martingale_dca_with_its_reason():
    """RED before the park: the shipped plan ran it as short-term reversal's
    seventh first-pass variant."""
    v = tv.load(REPO).allowed("martingale_dca")
    assert v.allowed is False
    assert "UNTESTABLE UNDER E13" in v.reason
    assert "797" in v.reason and "stays admitted" in v.reason
    assert v.parked is not None and v.parked.ruled == "2026-10-19"


def test_twin_its_theme_siblings_still_run():
    plan = tv.load(REPO)
    for fam in ("stretch_reversion", "rsi_reversion", "stoch_rsi",
                "log_corridor", "divergence", "dead_cat"):
        v = plan.allowed(fam)
        assert v.allowed and v.parked is None, (fam, v.reason)
    assert "martingale_dca" not in plan.first_pass["short_term_reversal"]


def test_the_family_stays_admitted():
    with open(os.path.join(REPO, "config", "family_admissions.yaml"),
              encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    assert "martingale_dca" in json.dumps(doc)


def _doc(**over):
    doc = {"cap": tv.RULED_CAP,
           "first_pass": {"short_term_reversal": ["stretch_reversion"]},
           "parked": [{"family": "martingale_dca", "theme": "short_term_reversal",
                       "ruled": "2026-10-19", "ruling": "R-F67-1",
                       "reason": "UNTESTABLE UNDER E13", "evidence": "x.json"}]}
    doc.update(over)
    return doc


def test_twin_a_well_formed_park_loads():
    plan = tv.from_mapping(_doc())
    assert plan.allowed("martingale_dca").allowed is False
    assert plan.allowed("stretch_reversion").allowed


@pytest.mark.parametrize("bad, why", [
    ({"parked": [{"family": "martingale_dca", "theme": "short_term_reversal",
                  "ruled": "2026-10-19", "ruling": "R-F67-1", "reason": "",
                  "evidence": "x"}]}, "lacks"),
    ({"parked": [{"family": "martingale_dca", "theme": "short_term_reversal",
                  "ruled": "soon", "ruling": "R-F67-1", "reason": "r",
                  "evidence": "x"}]}, "not a date"),
    ({"parked": [{"family": "martingale_dca", "theme": "momentum",
                  "ruled": "2026-10-19", "ruling": "R-F67-1", "reason": "r",
                  "evidence": "x"}]}, "its theme"),
    ({"first_pass": {"short_term_reversal": ["stretch_reversion", "martingale_dca"]}},
     "also listed"),
])
def test_plant_a_park_that_says_two_things_is_refused(bad, why):
    with pytest.raises(tv.ThemeCapMisuse, match=why):
        tv.from_mapping(_doc(**bad))


def test_the_past_rows_are_recorded_as_verdicts_on_a_different_rule():
    with open(os.path.join(REPO, "artifacts", "f67_martingale_dca_verdicts.json"),
              encoding="utf-8") as fh:
        rec = json.load(fh)
    assert rec["judged_rows_count"] == len(rec["judged_rows"]) == 63
    assert rec["passes"] == 0 and rec["stores_changed"] == "none"
    assert all(r["strategy_id"] for r in rec["judged_rows"])
    assert "NOT a martingale" in rec["the_rule_these_rows_judged"]
    assert rec["cl206_duplicate_sweep_trials_count"] == 118
    assert all("-STEP0.05-" in d["of"] for d in rec["cl206_duplicate_sweep_trials"])
    assert "797" in rec["ruling"]
