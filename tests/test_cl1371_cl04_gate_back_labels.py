"""CL-1371 (F11, session A1, 2026-12-10): the committed CL-04 gate's `regime_labels` must not read a
CL-973 back-label row as a call.

RED plant: test_a_back_label_row_is_not_read_as_a_call (fails on 20004b3a: the back-label's
hindsight state replaces the call for its bar, and a back-label-only bar enters the label set).
GREEN twin: test_calls_are_still_read_newest_per_bar (same path, a log with calls only).
"""
from __future__ import annotations

import json

import scripts.mc_cl04_regime_sizing as G


def _log(tmp_path, rows):
    p = tmp_path / "calls.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return p


def test_a_back_label_row_is_not_read_as_a_call(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "CALLS", _log(tmp_path, [
        {"as_of_bar": "2012-03-19", "declared_regime": "RISK_OFF_TREND", "phase": "back-label",
         "information_set": "SMOOTHED"},
        {"as_of_bar": "2021-07-22", "declared_regime": "RISK_ON_TREND", "margin": 0.4,
         "phase": "historical-sweep"},
        {"as_of_bar": "2021-07-22", "declared_regime": "HIGH_VOLATILITY_DISLOCATION",
         "phase": "back-label", "information_set": "SMOOTHED"},
    ]))
    labels = G.regime_labels()
    assert "2012-03-19" not in labels
    assert labels == {"2021-07-22": ("RISK_ON_TREND", 0.4)}


def test_calls_are_still_read_newest_per_bar(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "CALLS", _log(tmp_path, [
        {"as_of_bar": "2021-07-23", "declared_regime": "RISK_ON_TREND", "margin": 0.1,
         "phase": "historical-sweep"},
        {"as_of_bar": "2021-07-22", "declared_regime": "RISK_OFF_TREND", "margin": 0.2,
         "phase": "historical-sweep"},
        {"as_of_bar": "2021-07-23", "declared_regime": "RISK_OFF_TREND", "margin": 0.3, "phase": "live"},
    ]))
    assert G.regime_labels() == {"2021-07-22": ("RISK_OFF_TREND", 0.2),
                                 "2021-07-23": ("RISK_OFF_TREND", 0.3)}
