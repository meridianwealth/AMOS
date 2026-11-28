"""H37 stage probers — every stage answered from the loops' own records
(planted here as tmp stores), or honestly UNMEASURED with the input
named. Wired 2026-09-09 ("wire and build").
"""

from __future__ import annotations

import json
import os

from adaptive_apex.health.opportunity_replay import (
    Opportunity, trace_opportunity)
from adaptive_apex.health.stage_probers import EstateStageProber


def _opp(asset="AKE-USD"):
    return Opportunity(opportunity_id="OPP-T", date="2026-09-02",
                       asset=asset, move_type="daily_top_gainer",
                       size_bps=8840.0, duration_days=1.0)


def _estate(tmp_path, *, in_universe=True, catalogue=True, targeted=True,
            trials=(), registry=()):
    """Plant a miniature estate under tmp_path."""
    os.makedirs(tmp_path / "data" / "prospecting", exist_ok=True)
    os.makedirs(tmp_path / "data" / "trials", exist_ok=True)
    os.makedirs(tmp_path / "data" / "tester", exist_ok=True)
    nodes = []
    if in_universe:
        nodes.append({"instrument": "AKE-USD", "status": "listed",
                      "catalogue": ({"research_symbol": "AKE-USD.CC",
                                     "bar_sizes": ["1d"]} if catalogue
                                    else {})})
    with open(tmp_path / "data" / "prospecting" /
              "universe_u-2026-09-08.json", "w", encoding="utf-8") as fh:
        json.dump({"nodes": nodes}, fh)
    with open(tmp_path / "data" / "prospecting" / "targeting_table.json",
              "w", encoding="utf-8") as fh:
        json.dump({"rows": ([{"instrument": "AKE-USD", "index_value": 0.4,
                              "screen_status": "approved"}]
                            if targeted else [])}, fh)
    with open(tmp_path / "data" / "trials" / "kc4_pool.jsonl", "w",
              encoding="utf-8") as fh:
        for t in trials:
            fh.write(json.dumps(t) + "\n")
    with open(tmp_path / "data" / "tester" / "registry.jsonl", "w",
              encoding="utf-8") as fh:
        for r in registry:
            fh.write(json.dumps(r) + "\n")
    return EstateStageProber(root=str(tmp_path))


def _trial(**over):
    base = {"event": "REGISTERED", "instrument_bar_size": "AKE-USD.CC 8h",
            "family": "breakout", "regime_label": "trend",
            "strategy_id": "S-T-1", "result_summary": "sharpe 0.3",
            "date": "2026-09-01"}
    base.update(over)
    return base


def test_never_tried_instrument_goes_unmeasured_at_regime_with_the_reason(tmp_path):
    probe = _estate(tmp_path, trials=())
    t = trace_opportunity(_opp(), probe)
    assert [s.stage for s in t.states][:3] == ["universe", "data",
                                               "detection"]
    assert t.unmeasured_from == "regime"
    assert "not separable from records" in t.states[-1].quantity


def test_no_catalogue_is_a_data_stage_loss(tmp_path):
    probe = _estate(tmp_path, catalogue=False)
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost == "data" and t.gap_class == "G2"
    assert "no data route" in t.states[-1].quantity


def test_not_in_targeting_table_is_a_detection_loss_with_honest_basis(tmp_path):
    probe = _estate(tmp_path, targeted=False)
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost == "detection" and t.gap_class == "G7"
    assert "historical tables not retained" in t.states[-1].quantity


def test_tried_instrument_measures_through_backtest_and_holds_at_qualification(tmp_path):
    """Trials with labels, family and results but no passed registry row:
    the trace measures nine stages and stops at qualification — the gate
    HELD, which is G0, not a gap (H45's posture)."""
    probe = _estate(tmp_path, trials=[_trial()])
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost == "qualification"
    assert t.gap_class == "G0"
    assert "gates held" in t.states[-1].quantity


def test_qualified_instrument_carries_through_to_paper(tmp_path):
    probe = _estate(tmp_path, trials=[_trial()],
                    registry=[{"instrument": "AKE-USD",
                               "strategy_id": "S-T-1",
                               "scorecard_status": "passed"}])
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost is None and t.unmeasured_from is None
    assert len(t.states) == 10


def test_trials_without_regime_labels_are_unmeasured_never_lost_at_regime(tmp_path):
    """*(Re-pointed 2026-10-08, F54 / CL-157. This was*
    ``test_trials_without_regime_labels_fail_the_regime_stage`` *and pinned
    the defect: a blank label convicted the regime stage. On the live
    estate the label is blank on every trial event (CL-55), so 4-6 ruled
    opportunities a night read "first lost at regime" and G03 split its
    bottleneck on it. A blank slot is not a measurement — the
    missing-indicator bias, research/R-F54-opportunity-stage-moved.md.)*"""
    probe = _estate(tmp_path, trials=[_trial(regime_label=None)])
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost is None and t.unmeasured_from == "regime"
    assert "blank on all" in t.states[-1].quantity
    assert "CL-55" in t.states[-1].quantity


def test_a_label_on_any_of_the_instruments_trials_passes_the_regime_stage(tmp_path):
    """The positive control: the guard refuses to CONVICT, never to pass."""
    probe = _estate(tmp_path, trials=[_trial(regime_label=None),
                                      _trial(regime_label="trend")])
    t = trace_opportunity(_opp(), probe)
    assert "regime" in [s.stage for s in t.states if s.passed]


def test_a_slot_blank_here_but_filled_elsewhere_says_the_writer_skipped_it(tmp_path):
    """Per ROW, not per field: one row written elsewhere must not
    re-convict every blank row (the field-level design, dropped)."""
    other = _trial(regime_label="trend",
                   instrument_bar_size="ZZZ-USD.CC 8h")
    probe = _estate(tmp_path, trials=[_trial(regime_label=None), other])
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost is None and t.unmeasured_from == "regime"
    assert "skipped this instrument" in t.states[-1].quantity


def test_a_blank_family_slot_convicts_nothing_either(tmp_path):
    probe = _estate(tmp_path, trials=[_trial(family=None)])
    t = trace_opportunity(_opp(), probe)
    assert t.first_lost is None and t.unmeasured_from == "family"


def test_prober_is_read_only_over_every_store(tmp_path):
    """Probing must not write: snapshot every planted file's bytes,
    probe all stages, compare."""
    probe = _estate(tmp_path, trials=[_trial()])
    files = {}
    for dirpath, _dirs, names in os.walk(tmp_path):
        for n in names:
            p = os.path.join(dirpath, n)
            with open(p, "rb") as fh:
                files[p] = fh.read()
    trace_opportunity(_opp(), probe)
    for p, before in files.items():
        with open(p, "rb") as fh:
            assert fh.read() == before, f"prober WROTE to {p}"
