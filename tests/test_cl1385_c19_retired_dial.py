"""F130 / CL-1385: component 19 read a retired door's lag dial as a live input.

`data/forward/regime_lag_dial.json` was F28's regime-lag dial, hand-made
2026-08-28 under FILTERED-1. Its one code reader, `loop_background.class_dial`
(the session class's seed), was retired by CL-719 (ruled option (A), ledger
37c72257; commit 9e5049c7). Health went on reading it as live: c19 AMBER with
no act that clears it (CL-1194's version rule), Q19.A1 and Q19.G1 GREEN on the
file's presence and fields, Q19.P1 recording its 0 bars as tonight's lag
(research/R-CL1385-c19-retired-lag-dial.md section 9).

The build: the dial is recorded in `store_liveness.RETIRED`; once that
retirement is in force (`in_force_from`), c19 counts the dial and does not
judge it, a write to it after that day reads AMBER, Q19.P1 is vacuous with
CL-719's reason, Q19.A1 reads the regime loop's call log, and Q19.G1 reads the
accuracy record's labeller provenance.

RED plants fail on the code before the fix; GREEN twins hold on both.
"""

import json
import os

import pytest

from adaptive_apex.health import store_liveness as sl
from adaptive_apex.health.monitors import (
    AMBER, GREEN, SKIPPED, MonitorContext, build_registry, c19)
from adaptive_apex.runtime.regime_estimator import LABELLER_VERSION

LAG = "data/forward/regime_lag_dial.json"
ACC = "data/loop_state/regime_estimator_accuracy.json"
CALLS = "data/loop_state/regime_loop_calls.jsonl"
NOW = 1.8e9          # 2027-01-15, after the in-force day below
IN_FORCE = "2026-11-19"


def _ctx(tmp_path):
    return MonitorContext(run_on="2026-12-11", now=NOW, root=str(tmp_path),
                          health_root=str(tmp_path / "health"))


def _write(root, rel, obj, mtime=None):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if rel.endswith(".jsonl"):
            fh.write(json.dumps(obj) + "\n")
        else:
            json.dump(obj, fh)
    if mtime is not None:
        os.utime(p, (mtime, mtime))


AUG_28 = 1787900000.0    # 2026-08-28
DEC_01 = 1796083200.0    # 2026-12-01, after the in-force day


def _dial(root, mtime=AUG_28):
    _write(root, LAG, {"regime_lag_dial_bars": 0.0,
                       "measured_on": "2026-08-28",
                       "trial_id": "ESTIMATOR-CONFIG-SESSION-DAILY-2026-08-28"},
           mtime=mtime)


def _acc(root, version=LABELLER_VERSION):
    d = {"per_instrument": {"AMD_US": {"n": 10, "agreement": 0.9}},
         "measured_on": "2026-12-10"}
    if version:
        d["labeller_version"] = version
    _write(root, ACC, d)


@pytest.fixture
def in_force(monkeypatch):
    monkeypatch.setattr(sl, "in_force_from", lambda by, live=None: IN_FORCE)


@pytest.fixture
def pending(monkeypatch):
    monkeypatch.setattr(sl, "in_force_from", lambda by, live=None: None)


# ---- the record ---------------------------------------------------------

def test_plant_the_dial_is_on_the_retirement_record_with_cl719_as_basis():
    r = sl.RETIRED.get(LAG)
    assert r is not None
    assert r.by == "9e5049c7" and "CL-719" in r.basis


# ---- c19 ----------------------------------------------------------------

def test_plant_c19_is_green_on_the_shipped_accuracy_record_when_the_dial_is_retired(
        tmp_path, in_force):
    _dial(tmp_path)
    _acc(tmp_path)
    out, detail, _ = c19(_ctx(tmp_path))
    assert out == GREEN, detail
    assert "retired" in detail and "CL-719" in detail


def test_plant_a_write_to_the_retired_dial_after_its_retirement_reads_amber(
        tmp_path, in_force):
    _dial(tmp_path, mtime=DEC_01)
    _acc(tmp_path)
    out, detail, _ = c19(_ctx(tmp_path))
    assert out == AMBER
    assert "retired" in detail and "written on 2026-12-01" in detail


def test_plant_a_retired_dial_alone_is_unmeasured_not_amber(tmp_path, in_force):
    _dial(tmp_path)
    out, detail, _ = c19(_ctx(tmp_path))
    assert out == SKIPPED
    assert "retired" in detail


def test_twin_a_pending_retirement_keeps_the_cl1194_reading(tmp_path, pending):
    _dial(tmp_path)
    _acc(tmp_path)
    out, detail, _ = c19(_ctx(tmp_path))
    assert out == AMBER and "lag dial names no labeller version" in detail


def test_twin_a_stale_accuracy_record_still_reads_amber_with_the_dial_retired(
        tmp_path, in_force):
    _dial(tmp_path)
    _acc(tmp_path, version=None)
    out, detail, _ = c19(_ctx(tmp_path))
    assert out == AMBER and "accuracy record names no labeller version" in detail


def test_twin_no_dial_and_the_shipped_accuracy_record_is_green(tmp_path, in_force):
    _acc(tmp_path)
    out, _, _ = c19(_ctx(tmp_path))
    assert out == GREEN


# ---- the lenses ---------------------------------------------------------

def test_plant_q19_p1_is_vacuous_under_cl719_not_a_live_lag(tmp_path, in_force):
    _dial(tmp_path)
    res = build_registry()["Q19.P1"](_ctx(tmp_path))
    assert res.outcome == SKIPPED
    assert "CL-719" in res.detail and "retired" in res.detail


def test_twin_q19_p1_reads_the_dial_while_its_retirement_is_pending(
        tmp_path, pending):
    _dial(tmp_path)
    res = build_registry()["Q19.P1"](_ctx(tmp_path))
    assert "regime_lag_bars" in res.inputs_note


def test_plant_q19_a1_names_store_liveness_not_the_retired_dial(
        tmp_path, in_force):
    _dial(tmp_path)
    res = build_registry()["Q19.A1"](_ctx(tmp_path))
    assert res.outcome == SKIPPED
    assert "retired" in res.detail and "regime_loop_calls" in res.detail


def test_twin_q19_a1_reads_the_dial_while_its_retirement_is_pending(
        tmp_path, pending):
    _dial(tmp_path)
    res = build_registry()["Q19.A1"](_ctx(tmp_path))
    assert LAG in res.inputs_note


def test_plant_q19_g1_reads_the_accuracy_record_labeller(tmp_path):
    _dial(tmp_path)
    _acc(tmp_path, version=None)
    res = build_registry()["Q19.G1"](_ctx(tmp_path))
    assert res.outcome != GREEN and ACC in res.inputs_note


def test_plant_q19_g1_green_on_a_stamped_accuracy_record(tmp_path):
    _acc(tmp_path)
    res = build_registry()["Q19.G1"](_ctx(tmp_path))
    assert res.outcome == GREEN
