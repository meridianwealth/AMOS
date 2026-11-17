"""F06 / CL-738: every hold trial carries F06's two slots, and the F06 gate reads hold rows the one way.

RULED by Hussain, option (a) as the follow-up to CL-612's (b) (ledger note e0f96f52 under addendum
1256, and its regime-label extension of 2026-11-16): one deflation bookkeeping for every judged row, and
both by-name exclusions in `scripts/mc_f06_trial_slots.py` removed.

RED plants (fail on the code before CL-738):
  * a hold screen and its nomination are registered with F06's label of the window each reads;
  * a hold judged row carries `clustering_method` and `cluster_id`, the same id its nomination is
    resolved with, and the gate reads it consistent with no exclusion;
  * the gate reads an UNKEYED hold row, or an UNLABELLED hold registration, RED and named.
GREEN twins (pass before and after):
  * the programme's pool count does not move when hold nominations carry a cluster;
  * the timing judge's own count formula on a one-member partition equals the hold row's count;
  * a screen that does not nominate writes no judged row (and, a plant, is labelled all the same).

The judge itself (`hold_route.judge_hold`) is stubbed: these pin the RECORD, not the doors.
"""
from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import replace

import pytest

from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import pool_deflation as pd
from adaptive_apex.research import premium_stage as ps
from adaptive_apex.research import trial_registry as tr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
import mc_f06_trial_slots as gate  # noqa: E402

STATES = ("LOW_VOLATILITY_RANGE", "VOLATILE_ADVANCE", "VOLATILE_DRAWDOWN")


def _series(n=400, drift=0.004, base=100.0):
    out, v = [], base
    for k in range(n):
        v *= math.exp(drift + (0.01 if k % 2 else -0.01))
        out.append((f"{2010 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}",
                    float(f"{v:.6f}")))
    return out


def _labels(series):
    return {d: (STATES[(i // 17) % 3], tr.FILTERED) for i, (d, _) in enumerate(series)}


def _fake_judge(dev, held, **kw):
    return {"judgement": "PASSED", "g2_creation_score": 1.0, "final_pass": True,
            "judgement_reason": "stub"}


@pytest.fixture
def stage(tmp_path, monkeypatch):
    monkeypatch.setattr(hr, "judge_hold", _fake_judge)
    return ps.PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                           failures_path=tmp_path / "failures.jsonl",
                           bucket_record=tmp_path / "bucket.jsonl", run_on="2026-11-17",
                           seed=1, bucket_of={}, log=lambda *_: None,
                           asset_class_of=lambda s: hr.EQUITY)


def _observe(stage, sym="AAA.US", drift=0.004):
    series = _series(drift=drift)
    labels = _labels(series)
    row = stage.observe(sym=sym, interval="1d", series=series, labels=labels, cost=0.001)
    return row, series, labels


def _pool_rows(stage):
    return [json.loads(x) for x in stage.pool.read_text(encoding="utf-8").splitlines()]


def _judged(stage):
    p = stage.passes if stage.passes.exists() else stage.failures
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def _windows(stage, sym, series, labels):
    dated = [(d, r) for d, r in hr.hold_returns(series, round_trip_cost=0.001) if d in labels]
    return stage._split(dated)


# ---------------------------------------------------------------- RED plants

def test_hold_screen_and_nomination_carry_the_label_of_the_window_each_reads(stage):
    row, series, labels = _observe(stage)
    assert row and row.get("final_pass") is True, row
    dev, held = _windows(stage, "AAA.US", series, labels)
    regs = {r["trial_id"]: r for r in _pool_rows(stage) if r["event"] == "REGISTERED"}
    screen, nom = regs["HOLD-SCREEN-AAA.US-1d"], regs["HOLD-AAA.US-1d"]
    assert screen["regime_label"] == tr.join_regime_label(labels, [d for d, _ in dev])
    assert nom["regime_label"] == tr.join_regime_label(labels, [d for d, _ in held])
    assert sum(tr.parse_regime_label(screen["regime_label"]).values()) == len(dev)
    assert sum(tr.parse_regime_label(nom["regime_label"]).values()) == len(held)


def test_hold_judged_row_carries_f06_keys_equal_to_its_resolution(stage):
    _observe(stage)
    (row,) = _judged(stage)
    tid = "HOLD-AAA.US-1d"
    assert row["clustering_method"] == "NOMINAL"
    assert row["cluster_id"] == f"NOMINAL:{tid}:1/1"
    res = [r for r in _pool_rows(stage) if r["event"] == "RESOLVED" and r["trial_id"] == tid]
    assert len(res) == 1 and res[0]["cluster_id"] == row["cluster_id"]
    assert gate._is_hold_nomination(res[0])
    v = gate.judged_verdict([row], {tid: res[0]["cluster_id"]})
    assert v["judged_consistent"] is True and v["judged_unkeyed"] == []
    assert v["hold_rows_excluded"] == []


def test_the_gate_reads_an_unkeyed_hold_row_red_and_names_it():
    hold = {"batch_id": "HOLD-FLAT3-USD.CC-1d", "clustering_method": None, "cluster_id": None,
            "effective_trials": 14}
    keyed = {"batch_id": "BG-S-BG-0002", "clustering_method": "ONC",
             "cluster_id": "ONC:BG-S-BG-0002:2/3", "effective_trials": 4}
    v = gate.judged_verdict([keyed, hold], {"BG-S-BG-0002": "ONC:BG-S-BG-0002:2/3"})
    assert v["judged_consistent"] is False
    assert v["judged_unkeyed"] == ["HOLD-FLAT3-USD.CC-1d"]


def test_the_gate_counts_an_unlabelled_hold_registration():
    v = gate.label_verdict([{"trial_id": "HOLD-SCREEN-X-1d", "regime_label": None},
                            {"trial_id": "HOLD-X-1d", "regime_label": "FILTERED-2 3 bars: A 3"}])
    assert (v["labelled"], v["label_targets"]) == (1, 2)
    assert v["hold_registrations_excluded"] == []


def test_a_basket_nomination_carries_the_keys_and_no_label(stage):
    """~~The stated limit: a basket has no one instrument's labels.~~ *(CL-758, 2026-11-17: a basket of OBSERVED
    members now carries the pooled label, `tests/test_cl758_pooled_label.py`.)* These members were never
    observed, so no labels exist to pool and the slot is left blank (the blank-not-stop convention). It
    still carries F06's cluster."""
    n = 120
    dates = [f"2011-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]
    dev_n = 90
    stage._cost.update({m: 0.001 for m in ("A", "B", "C")})
    row = stage._nominate_and_judge(
        sym="BASKET:b:equity", members=("A", "B", "C"), dev=[0.001] * dev_n,
        held=[0.001] * (n - dev_n), held_dates=dates[dev_n:], route=hr.creation_route.BUCKET_VERDICT,
        dev_psr=0.99, basis="test", cost=0.001, bucket="b", dev_dates=dates[:dev_n])
    tid = row["batch_id"]
    assert row["cluster_id"] == f"NOMINAL:{tid}:1/1" and row["clustering_method"] == "NOMINAL"
    reg = [r for r in _pool_rows(stage) if r["event"] == "REGISTERED" and r["trial_id"] == tid]
    assert reg and reg[0]["regime_label"] is None


# ---------------------------------------------------------------- GREEN twins

def test_the_pool_count_does_not_move_when_holds_carry_a_cluster(stage):
    _observe(stage, "AAA.US")
    _observe(stage, "BBB.US")
    trials = tr.read(stage.pool)
    stripped = [replace(t, cluster_id=None) for t in trials]
    a = pd.read_pool(trials, as_of="2026-11-17", interval="1d")
    b = pd.read_pool(stripped, as_of="2026-11-17", interval="1d")
    assert a.effective_trials == b.effective_trials


def test_the_timing_formula_on_one_member_gives_the_hold_rows_count(stage, tmp_path):
    """The two bookkeepings, compared on the same row at the moment it was judged: the timing judge's
    count (`loop_background`: eff_n = max(K, 2); max(eff_n, pool + eff_n - max(K, 2))) on the hold's
    one-member partition equals the count the hold row was deflated by."""
    for sym in ("AAA.US", "BBB.US", "CCC.US"):
        _observe(stage, sym)
    lines = stage.pool.read_text(encoding="utf-8").splitlines()
    rows = _judged(stage)
    assert len(rows) == 3
    for row in rows:
        at = next(i for i, x in enumerate(lines)
                  if json.loads(x)["trial_id"] == row["batch_id"]
                  and json.loads(x)["event"] == "REGISTERED")
        prefix = tmp_path / f"prefix-{at}.jsonl"
        prefix.write_text("\n".join(lines[:at + 1]) + "\n", encoding="utf-8")
        pool = pd.read_pool(tr.read(prefix), as_of="2026-11-17", interval="1d").effective_trials
        # Before CL-738 the row carried no id; its partition was the one member all the same.
        k = tr.parse_cluster_id(row["cluster_id"])[3] if row.get("cluster_id") else 1
        eff_n = max(k, 2) + 0                  # + retries, 0 for a first read
        assert row["effective_trials"] == max(eff_n, pool + eff_n - max(k, 2))


def test_a_screen_that_does_not_nominate_writes_no_judged_row(stage):
    row, _, _ = _observe(stage, "FLAT.US", drift=0.0)
    assert row == {"sym": "FLAT.US", "nominated": False, "psr": row["psr"]}
    assert not stage.passes.exists() and not stage.failures.exists()
    regs = [r for r in _pool_rows(stage) if r["event"] == "REGISTERED"]
    assert [r["trial_id"] for r in regs] == ["HOLD-SCREEN-FLAT.US-1d"]


def test_a_screen_that_does_not_nominate_is_labelled_too(stage):
    """RED plant: every screen is a look at its development window, nominated or not."""
    _, series, labels = _observe(stage, "FLAT.US", drift=0.0)
    dev, _ = _windows(stage, "FLAT.US", series, labels)
    (reg,) = [r for r in _pool_rows(stage) if r["event"] == "REGISTERED"]
    assert reg["regime_label"] == tr.join_regime_label(labels, [d for d, _ in dev])
