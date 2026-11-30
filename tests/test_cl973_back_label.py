"""CL-973 (F32): the cross-asset loop back-labels the panel's bars before its
historical sweep with CROSS-2, each row tagged by ARCH-06 §35 information set,
and no back-label is ever forward-scored.

RULED by Hussain, ledger note 905f4bc5 (run-5 decision 5). Plants first: on
HEAD before the build every test here but the twin is RED (no
`back_label_rows`, no `BACK_LABEL`, and a back-label row shadows the call for
its bar in `score_recorded_calls`). Research: research/R-CL973-cross2-back-label.md.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import pytest

from adaptive_apex.runtime import cross_asset_regime as ca
from adaptive_apex.runtime import regime_exit as RX
from adaptive_apex.runtime.parameter_store import ParameterStore

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import cross_asset_loop as L  # noqa: E402

N, CUT, WIN = 900, 500, 300


def _panel():
    """The sawtooth the estimator's own tests use: continuous, no RNG."""
    d0 = dt.date(2011, 1, 3)
    out = []
    for i in range(N):
        f = (i % 50) / 49.0
        out.append({"ts": (d0 + dt.timedelta(days=i)).isoformat(),
                    "vix": 11.0 + 18.0 * f, "term_ratio": 0.82 + 0.14 * f,
                    "participation": 0.10 + 0.60 * f,
                    "rho_proxy": 0.05 + 0.35 * f})
    return out


def _fitted(panel):
    eff = panel[CUT]["ts"]
    end = panel[CUT - 1]["ts"]
    ps = ca.fit({r["ts"]: r for r in panel[:CUT]}, fit_input_span_end=end,
                recorded_at=end, effective_from=eff, decided_by="test",
                decision_basis="fixture", model_version=ca.MODEL_VERSION)
    store = ParameterStore()
    store.register(ps)
    return ps, ca.CrossAssetEstimator(store), eff, end


def _labels():
    p = _panel()
    ps, est, eff, end = _fitted(p)
    return p, ps, est, eff, L.back_label_rows(
        p, est, ps.parameters, recorded_at="2026-11-30T00:00:00+00:00",
        effective_from=eff, fit_span_end=end, window=WIN)


def test_every_bar_before_the_sweep_is_labelled_and_none_after():
    """PLANT (the gap): the sweep's first bar is panel[CUT + WIN - 1]; every
    bar from the first full window up to it, and none from it on, carries a
    back-label."""
    p, _ps, _est, _eff, rows = _labels()
    want = [r["ts"] for r in p[WIN - 1:CUT + WIN - 1]]
    assert [r["as_of_bar"] for r in rows] == want
    assert all(r["phase"] == L.BACK_LABEL == "back-label" for r in rows)
    assert p[CUT + WIN - 1]["ts"] not in {r["as_of_bar"] for r in rows}


def test_the_information_set_is_smoothed_inside_the_fit_span_only():
    """PLANT (§35): a bar the set was fitted on is SMOOTHED; a held-out bar
    is FILTERED. A reader can redraw the line from `fit_span_end`."""
    p, _ps, _est, eff, rows = _labels()
    for r in rows:
        want = "SMOOTHED" if r["as_of_bar"] < eff else "FILTERED"
        assert r["information_set"] == want, r["as_of_bar"]
        assert r["fit_span_end"] == p[CUT - 1]["ts"]
    kinds = {r["information_set"] for r in rows}
    assert kinds == {"SMOOTHED", "FILTERED"}


def test_a_filtered_back_label_is_exactly_the_estimators_call():
    """GREEN TWIN: the held-out bars take the sweep's own path, so their
    label is what the store-backed estimator returns for that window."""
    p, _ps, est, eff, rows = _labels()
    pos = {r["ts"]: i for i, r in enumerate(p)}
    checked = 0
    for r in rows:
        if r["information_set"] != "FILTERED":
            continue
        j = pos[r["as_of_bar"]] + 1
        dist, note = est.estimate(p[j - WIN:j], computed_at=r["as_of_bar"])
        assert r["distribution"] == dist and r["note"] == note
        assert r["declared_regime"] == max(dist, key=dist.get)
        checked += 1
    assert checked == CUT + WIN - 1 - CUT


def test_a_smoothed_back_label_uses_the_fitted_set_the_store_will_not_serve():
    """The store refuses a bar before `effective_from` (no set was in force
    then); the back-label reads the SAME set's parameters, so the label is
    that model's, said in hindsight, not another model's."""
    p, ps, est, eff, rows = _labels()
    first = rows[0]
    assert first["information_set"] == "SMOOTHED"
    with pytest.raises(Exception):
        est.estimate(p[:WIN], computed_at=first["as_of_bar"])
    row = next(r for r in p if r["ts"] == first["as_of_bar"])
    dist, _ = ca._distribute(row, ps.parameters)
    assert first["distribution"] == dist
    assert first["estimator_version"] == L.ESTIMATOR_VERSION
    assert first["panel_definition"] == L.DEFINITION


def test_a_back_label_never_shadows_or_joins_the_forward_score():
    """PLANT: the scorer keeps the last row per bar, so a back-label written
    after a call for the same bar would replace the call and cost the score
    a bar. A back-label is skipped, not keyed."""
    rec = {"fragility": {"p_exit_within_5": 0.3, "basis": "MODEL"},
           "forecast_5": {"candidate": {"A": 0.8, "B": 0.2},
                          "climatology": {"A": 0.7, "B": 0.3}}}
    n = RX.HORIZON_BARS + 15
    calls = [{"as_of_bar": f"2026-06-{i:02d}",
              "declared_regime": "A" if i % 4 else "B", **rec}
             for i in range(1, n + 1)]
    base = L.score_recorded_calls(calls)["n_scored"]
    assert base > 0
    label = {"as_of_bar": calls[0]["as_of_bar"], "declared_regime": "B",
             "phase": L.BACK_LABEL, "information_set": "SMOOTHED"}
    assert L.score_recorded_calls(calls + [label])["n_scored"] == base


def test_the_restart_guard_reads_back_labels_of_this_model_only(tmp_path):
    """`main` runs on every start; the guard returns the bars already
    back-labelled under this (definition, version), and nothing else."""
    log = tmp_path / "calls.jsonl"
    rows = [
        {"as_of_bar": "2015-01-02", "phase": L.BACK_LABEL,
         "panel_definition": L.DEFINITION,
         "estimator_version": L.ESTIMATOR_VERSION},
        {"as_of_bar": "2015-01-05", "phase": "historical-sweep",
         "panel_definition": L.DEFINITION,
         "estimator_version": L.ESTIMATOR_VERSION},
        {"as_of_bar": "2015-01-06", "phase": L.BACK_LABEL,
         "panel_definition": L.DEFINITION, "estimator_version": "CROSS-9"},
    ]
    log.write_text("".join(json.dumps(r) + "\n" for r in rows)
                   + "not json at all\n", encoding="utf-8")
    got = L.back_labelled_bars(log, definition=L.DEFINITION,
                               version=L.ESTIMATOR_VERSION)
    assert got == {"2015-01-02"}
