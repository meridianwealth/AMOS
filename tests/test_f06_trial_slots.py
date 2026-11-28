"""F06 TRIAL-REGISTRY-BLANK-SLOTS (CL-55, CL-78, CL-200): the two slots are
filled by their writers, in their meaning, and refuse every other meaning.

`regime_label` is the FILTERED composition of the window a trial reads;
`cluster_id` is the MEASURED, scoped cluster, written at resolution; the judge
logs which clustering method RAN. The decision behind each form, and the
plants, are `scripts/mc_f06_trial_slots.py`; the sources are
`research/R-F06-trial-registry-slots.md`.
"""
from __future__ import annotations

import ast
import math
import random
from pathlib import Path

import pytest

from adaptive_apex.research import trial_registry as tr
from adaptive_apex.research.edge_screen import ScreenRecord, open_screen
from adaptive_apex.research.pilot_test import run_pilot
from adaptive_apex.research.spawn import respawn, spawn
from adaptive_apex.research.trial_clustering import cluster_trials

REPO = Path(__file__).resolve().parents[1]
BASIS = "pre-registered from the family convention, E15a breakout 20/10"
E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _labels(states, mark="FILTERED"):
    return {f"{i:06d}": (s, mark) for i, s in enumerate(states)}


@pytest.fixture
def pool(tmp_path):
    return tmp_path / "pool.jsonl"


# ------------------------------------------------------------- the regime join

def test_the_label_is_the_window_composition_in_canonical_bytes():
    lab = _labels(["VOLATILE_DRAWDOWN"] * 3 + ["LOW_VOLATILITY_RANGE"] * 5)
    s = tr.join_regime_label(lab, sorted(lab), labeller="FILTERED-2")
    assert s == "FILTERED-2 8 bars: LOW_VOLATILITY_RANGE 5, VOLATILE_DRAWDOWN 3"
    assert tr.join_regime_label(lab, sorted(lab, reverse=True),
                                labeller="FILTERED-2") == s
    assert tr.parse_regime_label(s) == {"LOW_VOLATILITY_RANGE": 5,
                                        "VOLATILE_DRAWDOWN": 3}


def test_only_the_window_is_counted_not_the_whole_label_map():
    lab = _labels(["A"] * 10 + ["B"] * 10)
    assert (tr.join_regime_label(lab, sorted(lab)[:10], labeller="FILTERED-2")
            == "FILTERED-2 10 bars: A 10")


def test_the_label_names_the_labeller_that_made_it(monkeypatch):
    """F60 (CL-171): two threshold depths are two labellers, and *"a record
    that stores labels ... must say which one"*. The default is the estate's
    own; where the module declares no version (HEAD before F60) it is the
    unbounded labeller F60 names FILTERED-1."""
    from adaptive_apex.runtime import regime_estimator as re_
    lab = _labels(["A"])
    s = tr.join_regime_label(lab, sorted(lab))
    assert tr.labeller_of(s) == tr.current_labeller()
    monkeypatch.delattr(re_, "LABELLER_VERSION", raising=False)
    assert tr.current_labeller() == "FILTERED-1"
    assert tr.join_regime_label(lab, sorted(lab)).startswith("FILTERED-1 ")
    with pytest.raises(tr.TrialRegistryMisuse, match="labeller"):
        tr.join_regime_label(lab, sorted(lab), labeller="SMOOTHED-1")


@pytest.mark.parametrize("mark", ["HINDSIGHT", "SMOOTHED", None])
def test_a_label_not_marked_filtered_is_refused(mark):
    lab = {"d1": ("A", mark)} if mark else {"d1": "A"}
    with pytest.raises(tr.TrialRegistryMisuse, match="FILTERED"):
        tr.join_regime_label(lab, ["d1"])


def test_a_window_bar_without_a_label_and_an_empty_window_are_refused():
    with pytest.raises(tr.TrialRegistryMisuse, match="no regime label"):
        tr.join_regime_label(_labels(["A"]), ["000000", "000001"])
    with pytest.raises(tr.TrialRegistryMisuse, match="empty window"):
        tr.join_regime_label(_labels(["A"]), [])


@pytest.mark.parametrize("bad", [
    "VOLATILE_ADVANCE", "FILTERED-2 3 bars: A 2", "FILTERED-2 3 bars: B 1, A 2",
    "SMOOTHED-1 3 bars: A 3", "FILTERED-2 2 bars: A 1, A 1",
    "FILTERED 3 bars: A 3"])
def test_register_refuses_a_label_not_in_the_canonical_form(pool, bad):
    with pytest.raises(tr.TrialRegistryMisuse):
        tr.register(pool, tr.Trial(trial_id="T", date="2026-10-09",
                                   trial_type=tr.TrialType.EPISODE,
                                   basis=BASIS, regime_label=bad))
    assert tr.read(pool) == ()


def test_regimes_examined_applies_the_callers_minimum_and_a_blank_is_no_reading():
    s = "FILTERED-2 100 bars: A 70, B 25, C 5"
    assert tr.regimes_examined(s, minimum_bars=30) == ("A",)
    assert tr.regimes_examined(s, minimum_bars=5) == ("A", "B", "C")
    assert tr.regimes_examined(None, minimum_bars=1) == ()


# ------------------------------------------------------------ the cluster id

def _grid(seed=7, members=9, k_true=3, bars=1000):
    rng = random.Random(seed)
    out = {f"v{i}": {} for i in range(members)}
    for t in range(bars):
        f = [rng.gauss(0, 1) for _ in range(k_true)]
        for i in range(members):
            out[f"v{i}"][f"d{t:04d}"] = 0.01 * (
                0.9 * f[i % k_true] + 0.44 * rng.gauss(0, 1))
    return out


def test_assigned_ids_reproduce_the_partitions_effective_count_exactly():
    cl = cluster_trials(_grid())
    assert tr.cluster_method(cl) == "ONC"
    ids = tr.assign_cluster_ids(cl, scope="BG-S-BG-0001")
    assert set(ids) == set(_grid())
    assert len(set(ids.values())) == cl.effective_trials
    for cid in ids.values():
        method, scope, k, total = tr.parse_cluster_id(cid)
        assert (method, scope, total) == ("ONC", "BG-S-BG-0001",
                                          cl.effective_trials)
        assert 1 <= k <= total
    assert tr.assign_cluster_ids(cluster_trials(_grid()),
                                 scope="BG-S-BG-0001") == ids


def test_a_nominal_fallback_is_logged_as_what_ran_not_what_was_asked():
    small = cluster_trials({"a": {"d1": 0.1, "d2": 0.2},
                            "b": {"d1": 0.0, "d2": 0.1}})
    assert small.method == "ONC" and small.reason
    assert tr.cluster_method(small) == "NOMINAL"
    ids = tr.assign_cluster_ids(small, scope="BG-X")
    assert sorted(ids.values()) == ["NOMINAL:BG-X:1/2", "NOMINAL:BG-X:2/2"]


@pytest.mark.parametrize("scope", ["", "BG:X", "BG X"])
def test_a_scope_that_could_be_misread_is_refused(scope):
    with pytest.raises(tr.TrialRegistryMisuse, match="scope"):
        tr.assign_cluster_ids(cluster_trials(_grid()), scope=scope)


@pytest.mark.parametrize("bad", ["3", "family:breakout", "ONC:BG-X:4/3",
                                 "ONC:BG-X:0/3", "KMEANS:BG-X:1/2", "ONC:1/2"])
def test_a_malformed_cluster_id_is_refused(bad):
    with pytest.raises(tr.TrialRegistryMisuse):
        tr.parse_cluster_id(bad)


def test_a_cluster_id_at_registration_is_refused(pool):
    with pytest.raises(tr.TrialRegistryMisuse, match="RETURNS"):
        tr.register(pool, tr.Trial(trial_id="T", date="2026-10-09",
                                   trial_type=tr.TrialType.SWEEP_VARIANT,
                                   basis=BASIS, cluster_id="ONC:BG-X:1/2"))


def test_the_measured_cluster_arrives_with_the_answer_and_history_is_kept(pool):
    tr.register(pool, tr.Trial(trial_id="T", date="2026-10-09",
                               trial_type=tr.TrialType.SWEEP_VARIANT,
                               basis=BASIS))
    tr.resolve(pool, "T", result_summary="dev Sharpe 0.1 over 600 bars",
               date="2026-10-09", cluster_id="ONC:BG-X:2/3")
    (t,) = tr.read(pool)
    assert t.cluster_id == "ONC:BG-X:2/3"
    rows = pool.read_text(encoding="utf-8").splitlines()
    assert '"cluster_id": null' in rows[0]
    assert '"cluster_id": "ONC:BG-X:2/3"' in rows[1]


def test_resolve_without_a_cluster_leaves_the_slot_blank_and_refuses_a_bad_one(pool):
    tr.register(pool, tr.Trial(trial_id="T", date="2026-10-09",
                               trial_type=tr.TrialType.EPISODE, basis=BASIS))
    with pytest.raises(tr.TrialRegistryMisuse):
        tr.resolve(pool, "T", result_summary="x", date="2026-10-09",
                   cluster_id="family:breakout")
    tr.resolve(pool, "T", result_summary="x", date="2026-10-09")
    assert tr.read(pool)[0].cluster_id is None


# ------------------------------------------------------------ the writers

def test_the_screen_and_the_spawn_carry_the_joined_label(pool):
    label = tr.join_regime_label(_labels(["A"] * 4 + ["B"] * 2),
                                 sorted(_labels(["A"] * 4 + ["B"] * 2)))
    rec = ScreenRecord(instrument="SPY_d",
                       position="hold while 12m return positive",
                       window_bars=252, direction="positive", shape="trend",
                       tier="known_known", effect="trend")
    t = open_screen(pool, rec, date="2026-10-09", regime_label=label)
    s = spawn(pool, strategy_id="P1", spawned_on="2026-10-09",
              shape="breakout", convention_cutoff="2026-08-25",
              instrument="SPY", bar_size="1d", origin="mechanism-cited",
              origin_reference="Dennis & Eckhardt (1983)",
              mechanism_stated=True, e_fields=E_FIELDS, regime_label=label,
              route="harness")
    respawn(pool, predecessor=s, new_strategy_id="P2",
            spawned_on="2026-10-09", regime_label=label)
    got = {x.trial_id: x.regime_label for x in tr.read(pool)}
    assert got == {t.trial_id: label, "P1": label, "P2": label}


def test_the_pilot_labels_its_own_window_exactly(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = spawn(tmp_path / "spawn.jsonl", strategy_id="P1",
              spawned_on="2026-10-09", shape="breakout",
              convention_cutoff="2026-08-25", instrument="SPY",
              bar_size="1d", origin="mechanism-cited",
              origin_reference="Dennis & Eckhardt (1983)",
              mechanism_stated=True, e_fields=E_FIELDS, route="harness")
    states = ["A"] * 200 + ["B"] * 200
    labels = _labels(states)
    v = run_pilot(pool, strategy=s,
                  in_sample_returns=[0.01 if i % 5 == 0 else 0.0
                                     for i in range(400)],
                  holdout_start_index=300, minimum_trades=10,
                  minimum_trades_provenance="measured: phase1 turnover table",
                  trips_per_bar=0.2, regime_labels=labels,
                  run_on="2026-10-09")
    (t,) = [x for x in tr.read(pool) if x.trial_id == "P1-PILOT"]
    window = sorted(labels)[v.window_start_index:v.window_end_index]
    assert t.regime_label == tr.join_regime_label(labels, window)


# ------------------------------------------------- the hub's wiring, by source

def _fn_source(name: str) -> str:
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    node = next(n for n in ast.parse(src).body
                if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(src, node)


def test_the_judge_labels_both_windows_and_resolves_variants_with_their_cluster():
    body = _fn_source("judge_survivor")
    assert "held_out_batch_id=batch_id, regime_label=held_label" in body
    assert "regime_label=dev_label" in body
    # every variant resolution happens AFTER the partition, with its id
    part = body.index("clustered = cluster_trials(cl_in)")
    resolves = [i for i in range(len(body))
                if body.startswith("resolve(POOL, vid", i)]
    assert resolves and all(i > part for i in resolves)
    assert "cluster_id=cluster_of.get(key)" in body
    assert "cluster_id=cluster_of.get(cand_key))" in body
    assert '"clustering_method": _tr.cluster_method(clustered)' in body
    assert '"cluster_id": cluster_of.get(cand_key)' in body


def test_the_cell_pipeline_passes_the_label_to_screen_spawn_and_respawn():
    body = _fn_source("run_cell_pipeline")
    for call in ("open_screen(", "spawn(", "respawn("):
        i = body.index(call)
        j = body.index(")\n", i)
        assert "regime_label=_dev_label" in body[i:j + 200], call
