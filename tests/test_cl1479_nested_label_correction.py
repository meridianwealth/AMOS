"""F06 / CL-1479 and CL-1498: the dated correction that labels a `-NESTED` trial written without
a regime label, read from its own judged row; and the registry writer that dropped `registered_on`.

Plants (RED on HEAD 10cdbfaab, where `correct_slot`, `TrialEvent.CORRECTED` and
`adaptive_apex.research.nested_label_correction` do not exist and `_append` drops
`registered_on`) and twins (GREEN on HEAD: rows without a correction read as before).
research/R-CL1479-nested-label-correction.md.
"""

from __future__ import annotations

import json
import random

import pytest

from adaptive_apex.research import trial_registry as tr

BASIS = "nested regime test, default case (w=flat); planted for CL-1479"


def _register_nested(pool, tid="S-BG-1-NESTED", inst="ABC.US 1d", label=None):
    tr.register(pool, tr.Trial(trial_id=tid, date="2026-12-08",
                               trial_type=tr.TrialType.EPISODE, basis=BASIS,
                               strategy_id=tid[:-7], family="seasonality",
                               instrument_bar_size=inst, regime_label=label,
                               w_form="flat"))
    tr.resolve(pool, tid, result_summary="w=flat: mean +0.0005/bar; SPA p=0.49",
               date="2026-12-08")


def _rows(pool):
    return [json.loads(l) for l in open(pool, encoding="utf-8") if l.strip()]


def _judged(tid="S-BG-1-NESTED", cells=(("LOW_VOLATILITY_RANGE", 70), ("VOLATILE_ADVANCE", 20),
                                         ("VOLATILE_DRAWDOWN", 10)), bars=100, status="RAN",
            labeller="FILTERED-2"):
    return {"batch_id": "BG-" + tid[:-7], "run_on": "2026-12-08",
            "regime_weight_station": {"status": status, "result": {"trial_id": tid, "bars": bars}},
            "regime_weights_in_sample": {"window_kind": "in_sample",
                                         "cells": {s: {"observations": n} for s, n in cells}},
            "inputs": {"labels": {"supplied": True, "labeller": labeller, "digest": "abc"}},
            "record": {"t_start": "2026-12-09T01:00:00Z"}}


def _write_judged(root, rows, store="bg_failures.jsonl"):
    p = root / "data" / "loop_state" / store
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


LABEL = "FILTERED-2 100 bars: LOW_VOLATILITY_RANGE 70, VOLATILE_ADVANCE 20, VOLATILE_DRAWDOWN 10"


# ---------------------------------------------------------------- plants: the registry's correction

def test_plant_correction_fills_a_blank_label_and_changes_nothing_else(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    before = tr.read(pool)[0]
    tr.correct_slot(pool, "S-BG-1-NESTED", slot="regime_label", value=LABEL,
                    corrected_on="2026-12-21", basis=BASIS, source="bg_failures.jsonl batch BG-S-BG-1")
    after = tr.read(pool)[0]
    assert after.regime_label == LABEL
    assert after == before.__class__(**{**before.__dict__, "regime_label": LABEL})
    rows = _rows(pool)
    assert [r["event"] for r in rows] == ["REGISTERED", "RESOLVED", "CORRECTED"]
    assert rows[0]["regime_label"] is None and rows[1]["regime_label"] is None   # history kept
    last = rows[-1]
    assert last["corrected_on"] == "2026-12-21" and last["correction_slot"] == "regime_label"
    assert last["correction_source"].startswith("bg_failures") and last["correction_basis"] == BASIS


def test_plant_correction_never_replaces_a_recorded_label(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool, label="FILTERED-2 100 bars: LOW_VOLATILITY_RANGE 100")
    with pytest.raises(tr.TrialRegistryMisuse, match="retraction"):
        tr.correct_slot(pool, "S-BG-1-NESTED", slot="regime_label", value=LABEL,
                        corrected_on="2026-12-21", basis=BASIS, source="x")
    assert len(_rows(pool)) == 2


@pytest.mark.parametrize("kw, match", [
    ({"trial_id": "NOPE-NESTED"}, "never registered"),
    ({"slot": "cluster_id"}, "not a correctable slot"),
    ({"value": "LOW_VOLATILITY_RANGE"}, "canonical"),
    ({"basis": "short"}, "shorter than"),
    ({"source": ""}, "record it was read from"),
    ({"corrected_on": ""}, "day it was written"),
])
def test_plant_correction_refusals(tmp_path, kw, match):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    args = {"trial_id": "S-BG-1-NESTED", "slot": "regime_label", "value": LABEL,
            "corrected_on": "2026-12-21", "basis": BASIS, "source": "bg_failures.jsonl"}
    args.update(kw)
    tid = args.pop("trial_id")
    with pytest.raises(tr.TrialRegistryMisuse, match=match):
        tr.correct_slot(pool, tid, **args)
    assert len(_rows(pool)) == 2


def test_plant_a_correction_is_not_counted_as_a_trial(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    tr.correct_slot(pool, "S-BG-1-NESTED", slot="regime_label", value=LABEL,
                    corrected_on="2026-12-21", basis=BASIS, source="bg_failures.jsonl")
    assert tr.count(pool) == 1 and tr.unresolved(pool) == ()
    # the raw readers' registration filter (health.monitors, learning_health, stage_probers)
    assert sum(1 for r in _rows(pool) if str(r["event"]).startswith("REGISTERED")) == 1
    assert sum(1 for r in _rows(pool) if r["event"] == "RESOLVED") == 1


# ---------------------------------------------------------------- plants: the derivation

def test_plant_label_from_judged_row_is_the_recorded_composition():
    from adaptive_apex.research import nested_label_correction as nlc
    assert nlc.label_from_judged_row(_judged()) == LABEL


@pytest.mark.parametrize("row, match", [
    (_judged(bars=101), "sum to 100 bars, the station read 101"),
    (_judged(status="REFUSED"), "not RAN"),
    (_judged(labeller=None), "labeller"),
    ({**_judged(), "regime_weights_in_sample": {"window_kind": "in_sample", "cells": {},
                                                "note": "no labelled returns"}}, "no cells"),
])
def test_plant_derivation_refuses_what_the_record_cannot_prove(row, match):
    from adaptive_apex.research import nested_label_correction as nlc
    with pytest.raises(nlc.NotDerivable, match=match):
        nlc.label_from_judged_row(row)


def test_plant_the_recorded_cells_are_the_join_on_the_same_window():
    """The derivation's premise, on the code: the in-sample cells the judge records
    (`creation_feedback.regime_weights(regime_returns_from(labels, dated))`) and the join the
    built station writes (`join_regime_label(labels, dates)`) agree on any one window."""
    from adaptive_apex.research import creation_feedback as cf
    from adaptive_apex.research import nested_label_correction as nlc
    rng = random.Random(1479)
    states = ("LOW_VOLATILITY_RANGE", "VOLATILE_ADVANCE", "VOLATILE_DRAWDOWN")
    for _ in range(20):
        n = rng.randrange(60, 400)
        dates = [f"2020-01-01+{i:04d}" for i in range(n)]
        labels = {d: (rng.choice(states), "FILTERED") for d in dates}
        dated = [(d, rng.gauss(0, 0.01)) for d in dates]
        ins = cf.regime_weights(cf.regime_returns_from(labels, dated), window_kind="in_sample")
        row = {**_judged(bars=n), "regime_weights_in_sample": ins}
        assert nlc.label_from_judged_row(row) == tr.join_regime_label(labels, dates,
                                                                       labeller="FILTERED-2")


def test_plant_apply_labels_each_trial_once_and_is_idempotent(tmp_path):
    from adaptive_apex.research import nested_label_correction as nlc
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    _register_nested(pool, "S-BG-1-NESTED")
    _register_nested(pool, "S-BG-2-NESTED")
    _register_nested(pool, "S-BG-3-NESTED")
    _register_nested(pool, "S-BG-4-NESTED", label=LABEL)          # labelled by its writer
    _write_judged(tmp_path, [_judged("S-BG-1-NESTED"), _judged("S-BG-2-NESTED", bars=99),
                             _judged("S-BG-4-NESTED")])
    _write_judged(tmp_path, [_judged("S-BG-1-NESTED")], store="bg_pending.jsonl")  # a copy
    out = nlc.apply(pool, tmp_path, corrected_on="2026-12-21")
    assert out["written"] == ["S-BG-1-NESTED"]
    refused = dict((t, why) for t, why in out["refused"])
    assert set(refused) == {"S-BG-2-NESTED", "S-BG-3-NESTED"}
    assert "no judged row" in refused["S-BG-3-NESTED"]
    folded = {t.trial_id: t.regime_label for t in tr.read(pool)}
    assert folded["S-BG-1-NESTED"] == LABEL and folded["S-BG-2-NESTED"] is None
    n = len(_rows(pool))
    again = nlc.apply(pool, tmp_path, corrected_on="2026-12-22")
    assert again["written"] == [] and len(_rows(pool)) == n


def test_plant_disagreeing_judged_rows_refuse(tmp_path):
    from adaptive_apex.research import nested_label_correction as nlc
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    _register_nested(pool, "S-BG-1-NESTED")
    _write_judged(tmp_path, [_judged("S-BG-1-NESTED")])
    _write_judged(tmp_path, [_judged("S-BG-1-NESTED", cells=(("LOW_VOLATILITY_RANGE", 100),))],
                  store="bg_pending.jsonl")
    out = nlc.apply(pool, tmp_path, corrected_on="2026-12-21")
    assert out["written"] == [] and "disagree" in out["refused"][0][1]


def test_plant_script_dry_run_writes_nothing(tmp_path, capsys):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "cnrl", Path(__file__).resolve().parents[1] / "scripts" / "correct_nested_regime_labels.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    _register_nested(pool)
    _write_judged(tmp_path, [_judged()])
    before = pool.read_bytes()
    assert mod.main(["--root", str(tmp_path), "--corrected-on", "2026-12-21"]) == 0
    assert json.loads(capsys.readouterr().out)["derivable"] == 1
    assert pool.read_bytes() == before
    assert mod.main(["--root", str(tmp_path), "--corrected-on", "2026-12-21", "--write"]) == 0
    assert tr.read(pool)[0].regime_label == LABEL


# ---------------------------------------------------------------- plants: the two raw readers

def test_plant_stage_prober_reads_the_corrected_label(tmp_path):
    from adaptive_apex.health.stage_probers import EstateStageProber
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    _register_nested(pool)
    tr.correct_slot(pool, "S-BG-1-NESTED", slot="regime_label", value=LABEL,
                    corrected_on="2026-12-21", basis=BASIS, source="bg_failures.jsonl")
    p = EstateStageProber(str(tmp_path))
    assert p.trials_scanned == 2                         # the correction is not a trial event
    assert p.slot_filled["regime_label"] == 2
    assert all(r.get("regime_label") == LABEL for r in p.trials["ABC"])


def test_plant_kc4_resolver_keeps_the_event_and_fills_the_slot(tmp_path):
    from adaptive_apex.health.record_resolvers import kc4_pool_resolver
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    tr.correct_slot(pool, "S-BG-1-NESTED", slot="regime_label", value=LABEL,
                    corrected_on="2026-12-21", basis=BASIS, source="bg_failures.jsonl")
    view = kc4_pool_resolver(str(pool))("S-BG-1-NESTED")
    assert view.fields["event"] == "RESOLVED" and view.fields["regime_label"] == LABEL


# ---------------------------------------------------------------- plant: CL-1498

def test_plant_cl1498_registered_on_reaches_the_file(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    tr.register(pool, tr.Trial(trial_id="S-1", date="2025-07-04 00:00",
                               trial_type=tr.TrialType.EPISODE, basis=BASIS,
                               registered_on="2026-12-21"))
    assert _rows(pool)[0]["registered_on"] == "2026-12-21"
    assert tr.read(pool)[0].registered_on == "2026-12-21"
    tr.resolve(pool, "S-1", result_summary="no measurable edge", date="2025-07-04 00:00")
    assert tr.read(pool)[0].registered_on == "2026-12-21"


# ---------------------------------------------------------------- twins: GREEN on HEAD

def test_twin_rows_without_a_correction_read_as_before(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    t = tr.read(pool)[0]
    assert t.regime_label is None and t.is_resolved and tr.count(pool) == 1
    assert [r["event"] for r in _rows(pool)] == ["REGISTERED", "RESOLVED"]


def test_twin_a_row_without_registered_on_keeps_no_key(tmp_path):
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    assert all("registered_on" not in r for r in _rows(pool))
    assert tr.read(pool)[0].registered_on is None


def test_twin_kc4_resolver_newest_event_wins_without_a_correction(tmp_path):
    from adaptive_apex.health.record_resolvers import kc4_pool_resolver
    pool = tmp_path / "kc4_pool.jsonl"
    _register_nested(pool)
    view = kc4_pool_resolver(str(pool))("S-BG-1-NESTED")
    assert view.fields["event"] == "RESOLVED" and view.fields["regime_label"] is None
