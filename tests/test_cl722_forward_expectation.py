"""F184 / CL-722: T1's forward expectation is EB_HC, as ruled (R-L02-3 (a),
ledger 4464ddc7) and as gated (`scripts/mc_rl023_forward_expectation.py`).

The PLANT is the first test: on the gate's own simulated worlds, the shipped
estimator must reproduce the gated EB_HC exactly. Before this build it fails
(no module); a neighbour estimator (another weighting, another prior, a
missing rescale) fails it too. The GREEN twin is the forward judge's cycle:
the expectation and its stop-out shadow are recorded, and no verdict moves.
"""
from __future__ import annotations

import json
import math

import pytest

np = pytest.importorskip("numpy")


def _row(sid, dev, ho, n_dev, n_ho, replay=None, bpy=252, state="replayed", sd=0.01, phi=0.05):
    r = {"strategy_id": sid,
         "performance": {"development": {"n": n_dev, "sharpe_annualised": dev,
                                         "bars_per_year": bpy, "sd": sd,
                                         "lag1_autocorrelation": phi},
                         "holdout": {"n": n_ho, "sharpe_annualised": ho, "bars_per_year": bpy}}}
    if replay is not None:
        r["paper_replay"] = {"state": state, "paper_sharpe": replay, "decides": False}
    return r


def test_plant_shipped_estimator_reproduces_the_gated_eb_hc():
    """RED on HEAD before CL-722: the shipped path IS the simulated one."""
    import scripts.mc_rl023_forward_expectation as mc
    from adaptive_apex.research import forward_expectation as fx
    for seed in (101, 739937):
        rng = np.random.default_rng(seed)
        figs, _truth, _passed = mc.world(rng, 4000, mc.WORLDS["MAIN"])
        want = mc.candidates(figs)["EB_HC"]
        rows = [_row(f"S{i}", float(figs["dev"][i]), float(figs["holdout"][i]),
                     mc.N_DEV, mc.N_HO, replay=float(figs["replay"][i]))
                for i in range(len(want))]
        prior = fx.fit_prior(list(fx.cells(rows).values()))
        assert prior.fitted and prior.n_cells == len(rows)
        got = np.array([fx.expectation(r, prior)["eb_hc"] for r in rows])
        assert np.allclose(got, want, atol=2e-6), float(np.abs(got - want).max())


def test_twin_states_are_named_never_a_figure():
    from adaptive_apex.research import forward_expectation as fx
    prior = fx.fit_prior([fx.figures(_row(f"S{i}", 1.0 + i / 10, 0.5, 750, 250, replay=0.2))[0]
                          for i in range(40)])
    assert fx.expectation(_row("A", 1.0, 0.5, 750, 250), prior)["state"] == fx.NO_REPLAY
    assert fx.expectation({"strategy_id": "B"}, prior)["state"] == fx.NO_FIGURES
    refused = _row("C", 1.0, 0.5, 750, 250, replay=0.3, state="refused")
    assert fx.expectation(refused, prior)["eb_hc"] is None
    small = fx.fit_prior([fx.figures(_row("D", 1.0, 0.5, 750, 250, replay=0.2))[0]] * 5)
    e = fx.expectation(_row("D", 1.0, 0.5, 750, 250, replay=0.2), small)
    assert e["state"] == fx.PRIOR_UNFITTED and e["eb_hc"] is None and e["hc"] is not None


def test_replay_is_rescaled_to_the_rows_annualisation():
    from adaptive_apex.research import forward_expectation as fx
    f, _, _ = fx.figures(_row("H", 1.0, 0.8, 5000, 1500, replay=0.5, bpy=252 * 7))
    assert math.isclose(f.replay, 0.5 * math.sqrt(7))
    f1, _, _ = fx.figures(_row("D", 1.0, 0.8, 750, 250, replay=0.5))
    assert f1.replay == 0.5


def test_gap_is_taken_off_every_backtest_figure():
    from adaptive_apex.research import forward_expectation as fx
    f, _, _ = fx.figures(_row("G", 2.0, 1.0, 750, 250, replay=0.6))
    p = f.parts()
    assert math.isclose(f.gap, 0.4)
    assert math.isclose(p["dev"], 1.6) and math.isclose(p["holdout"], 0.6)
    assert math.isclose(p["full_history"], (750 * 2.0 + 250 * 1.0) / 1000 - 0.4)


def test_eb_stopout_refuses_a_nonpositive_expectation_and_measures_a_positive_one():
    from adaptive_apex.research import forward_expectation as fx
    row = _row("E", 1.0, 0.5, 750, 250, replay=0.3)
    neg = fx.eb_stopout(row, {"state": fx.MEASURED, "eb_hc": -0.2}, dd_now=0.01)
    assert neg["status"] == "refused" and "not positive" in neg["reason"]
    pos = fx.eb_stopout(row, {"state": fx.MEASURED, "eb_hc": 0.8}, dd_now=0.01)
    assert pos["status"] == "measured" and 0 < pos["limit"] < 1
    lower = fx.eb_stopout(row, {"state": fx.MEASURED, "eb_hc": 0.4}, dd_now=0.01)
    assert lower["limit"] > pos["limit"]      # a lower expectation tolerates a deeper loss
    assert fx.eb_stopout(row, {"state": fx.PRIOR_UNFITTED}, dd_now=0.0)["status"] == "absent"


def test_twin_forward_judge_records_expectation_and_moves_no_verdict(tmp_path, monkeypatch):
    """GREEN twin: the cycle records the expectation and the EB_HC stop-out
    shadow; the stop-out it ACTS on is still the frozen R-F50-4 reading."""
    from adaptive_apex.testing import forward_judge as fj
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    row = _row("S1", 1.2, 0.9, 750, 250, replay=0.6)
    (ls / "bg_passes.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    # spread wider than the cells' own noise, so the prior's tau2 is not floored
    fails = [_row(f"F{i}", 0.8 * (i % 9) - 3.2, 0.6 * (i % 7) - 1.8, 750, 250,
                  replay=0.6 * (i % 7) - 2.0) for i in range(40)]
    (ls / "bg_failures.jsonl").write_text("".join(json.dumps(f) + "\n" for f in fails),
                                          encoding="utf-8")
    import adaptive_apex.testing.forward_registry as freg

    class _View:
        live = [{"strategy_id": "S1"}]

        def void_record(self):
            return {}
    monkeypatch.setattr(freg, "read", lambda repo: _View())
    out = fj.run_cycle(tmp_path, on="2026-11-16", write=False)
    rec = out["strategies"]["S1"]
    assert rec["expectation"]["state"] == "measured"
    e, m = rec["expectation"], out["expectation_prior"]["m"]
    assert 0 < e["z"] < 1 and abs(e["eb_hc"] - m) < abs(e["hc"] - m)   # shrunk toward the prior
    assert out["expectation_prior"]["n_cells"] == 41
    assert "stopout_eb_hc" in rec
    assert fj.STOPOUT_BASIS == "frozen"
    assert rec["stopout"].get("policy") in (None, "frozen")


# CL-722 P1, RULED (a) by Hussain, ledger note abc46336: the expectation stays refitted every cycle in the verdicts,
# and the PREDICTION OF RECORD is the strategy's first verdict row whose expectation is "measured"
# (research/R-CL722-p1-placement.md, step 4 results e012d43d).

def _verdict(sid, on, state, eb=None, n_cells=0, batch=None):
    exp = {"state": state, "eb_hc": eb}
    if state == "measured":
        exp.update(z=0.5, hc=eb, prior={"n_cells": n_cells, "m": 0.1, "tau2": 0.2, "fitted": True})
    return {"shape": "verdict", "strategy_id": sid, "decided_on": on, "batch_id": batch or f"FJ-{on}",
            "verdict": "hold", "evidence": {"expectation": exp}}


def _store(tmp_path, rows):
    p = tmp_path / "data" / "tester" / "telemetry.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return tmp_path


def test_plant_prediction_of_record_is_the_first_measured_row_not_the_latest_refit(tmp_path):
    """RED on HEAD before the build (no reader). A scorer reading the LATEST refit retrodicts; reading the first
    row regardless of state reads an unfitted one. Only the first MEASURED row is the as-then forecast."""
    from adaptive_apex.research import forward_expectation as fx
    repo = _store(tmp_path, [
        _verdict("S1", "2026-12-01", "prior_unfitted"),
        _verdict("S1", "2026-12-02", "measured", eb=0.40, n_cells=31),
        _verdict("S1", "2026-12-03", "measured", eb=0.30, n_cells=62),   # refitted: moved on strangers' data
    ])
    rec = fx.predictions_of_record(repo)["S1"]
    assert rec["state"] == fx.MEASURED
    assert rec["eb_hc"] == 0.40 and rec["decided_on"] == "2026-12-02" and rec["batch_id"] == "FJ-2026-12-02"
    assert rec["prior"]["n_cells"] == 31          # the prior that produced it, carried
    assert rec["rule"] == fx.PREDICTION_OF_RECORD


def test_twin_never_measured_is_a_named_absence_and_strategies_are_independent(tmp_path):
    """GREEN twin: same path, healthy. A strategy with no measured row has NO prediction, named, never a figure;
    a second strategy's rows never lend it one; error rows and non-verdict shapes are not read as forecasts."""
    from adaptive_apex.research import forward_expectation as fx
    repo = _store(tmp_path, [
        _verdict("S2", "2026-12-01", "no_replay"),
        {"shape": "stage_event", "strategy_id": "S2", "evidence": {"expectation": {"state": "measured", "eb_hc": 9}}},
        _verdict("S2", "2026-12-02", "error"),
        _verdict("S3", "2026-12-02", "measured", eb=0.25, n_cells=40),
    ])
    out = fx.predictions_of_record(repo)
    assert out["S2"]["state"] == fx.NO_PREDICTION and out["S2"]["eb_hc"] is None
    assert "no verdict row" in out["S2"]["reason"]
    assert out["S3"]["eb_hc"] == 0.25
    assert fx.predictions_of_record(tmp_path / "absent") == {}
