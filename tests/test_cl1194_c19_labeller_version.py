"""F130 / CL-1194: c19 (regime detection: lag MEASURED and accuracy scored)
read GREEN on two records made by a labeller the estimator no longer ships.

Both live records predate FILTERED-2 (2026-10-09): the accuracy record
(written 2026-09-12) and the lag dial (measured 2026-08-28). Neither carries a
labeller version, and c19 read neither its age nor its labeller. Measured on
this tree's cache (research/R-CL1194-c19-labeller-version.md section 9): the
accuracy record reproduces FILTERED-1's scores, and FILTERED-2 agrees up to
13 points less (JNJ_US 0.899 -> 0.768).

The judge's check (audit/handbacks/depth_judge, scope 3 of 6, cluster B9):
c19 reads not GREEN on a record older than LABELLER_VERSION or without a
version, for both inputs; a FILTERED-2 record is written.

RED plants fail on the code before the fix; GREEN twins hold on both.
"""

import importlib.util
import json
import os

from adaptive_apex.health.monitors import (
    AMBER, GREEN, RED, MonitorContext, build_registry)
from adaptive_apex.runtime.regime_estimator import (
    LABELLER_DEPTHS, LABELLER_VERSION, labeller_depth)

REG = build_registry()
LAG = "data/forward/regime_lag_dial.json"
ACC = "data/loop_state/regime_estimator_accuracy.json"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = next(v for v in LABELLER_DEPTHS if v != LABELLER_VERSION)


def _ctx(tmp_path):
    return MonitorContext(run_on="2026-12-10", now=1.8e9,
                          root=str(tmp_path),
                          health_root=str(tmp_path / "health"))


def _write(root, rel, obj):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def _lag(**extra):
    d = {"regime_lag_dial_bars": 0.0, "measured_on": "2026-08-28",
         "trial_id": "ESTIMATOR-CONFIG-SESSION-DAILY-2026-08-28"}
    d.update(extra)
    return d


def _acc(**extra):
    d = {"method": "filtered vs smoothed",
         "per_instrument": {"AMD_US": {"n": 10, "agreement": 0.9}}}
    d.update(extra)
    return d


def _c19(tmp_path):
    return REG["Q19.C1"](_ctx(tmp_path))


# ---------------------------------------------------------------- RED plants

def test_plant_accuracy_record_without_a_labeller_version_is_not_green(tmp_path):
    _write(tmp_path, ACC, _acc())
    res = _c19(tmp_path)
    assert res.outcome == AMBER, res
    assert "labeller" in res.detail and LABELLER_VERSION in res.detail


def test_plant_lag_dial_without_a_labeller_version_is_not_green(tmp_path):
    _write(tmp_path, LAG, _lag())
    res = _c19(tmp_path)
    assert res.outcome == AMBER, res
    assert "lag dial" in res.detail and "labeller" in res.detail


def test_plant_a_record_made_by_the_superseded_labeller_is_not_green(tmp_path):
    _write(tmp_path, ACC, _acc(labeller_version=LABELLER_VERSION))
    _write(tmp_path, LAG, _lag(labeller_version=OLD))
    res = _c19(tmp_path)
    assert res.outcome == AMBER, res
    assert OLD in res.detail and LABELLER_VERSION in res.detail


def test_plant_the_live_shape_of_both_records_reads_amber_not_green(tmp_path):
    """The two live records' own keys (2026-12-10), neither versioned."""
    _write(tmp_path, LAG, _lag(config={"vol_quantile": 0.7,
                                       "min_history": 252}))
    _write(tmp_path, ACC, _acc(summary={"instruments": 1}))
    res = _c19(tmp_path)
    assert res.outcome == AMBER, res
    assert "lag dial" in res.detail and "accuracy" in res.detail


def test_plant_a_labeller_no_module_can_reproduce_is_red(tmp_path):
    _write(tmp_path, ACC, _acc(labeller_version="FILTERED-99"))
    res = _c19(tmp_path)
    assert res.outcome == RED, res
    assert "FILTERED-99" in res.detail


def test_plant_the_writer_stamps_the_labeller_it_scored_with():
    acc = _load_writer()
    window = [{"ts": f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}",
               "close": 100 + (i % 17) - (i % 5) * 0.5 + i * 0.01}
              for i in range(330)]
    out = acc.score({"SYN": window}, measured_on="2026-12-10")
    assert out["labeller_version"] == LABELLER_VERSION
    assert out["labeller_depth"] == labeller_depth(LABELLER_VERSION)
    assert out["measured_on"] == "2026-12-10"


# ---------------------------------------------------------------- GREEN twins

def test_twin_both_records_made_by_the_shipped_labeller_read_green(tmp_path):
    _write(tmp_path, ACC, _acc(labeller_version=LABELLER_VERSION))
    _write(tmp_path, LAG, _lag(labeller_version=LABELLER_VERSION))
    assert _c19(tmp_path).outcome == GREEN


def test_twin_one_current_record_alone_reads_green(tmp_path):
    _write(tmp_path, ACC, _acc(labeller_version=LABELLER_VERSION))
    assert _c19(tmp_path).outcome == GREEN


def test_twin_a_structural_fault_stays_red_whatever_the_version(tmp_path):
    _write(tmp_path, LAG, _lag(trial_id=None, labeller_version=OLD))
    res = _c19(tmp_path)
    assert res.outcome == RED and "trial id" in res.detail


def test_twin_no_record_at_all_still_waits(tmp_path):
    os.makedirs(tmp_path / "adaptive_apex" / "runtime")
    (tmp_path / "adaptive_apex" / "runtime" / "regime_filter.py").write_text("")
    assert _c19(tmp_path).outcome == "SKIPPED"


def _load_writer():
    path = os.path.join(REPO, "scripts", "regime_estimator_accuracy.py")
    spec = importlib.util.spec_from_file_location("_cl1194_acc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
