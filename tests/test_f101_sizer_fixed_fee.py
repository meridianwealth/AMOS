"""F101 / CL-346 (RULED by Hussain, addendum 837, "yees"): the evidence sizer nets the deployed size's
per-fill fixed fee before sizing; HC.cost.fixed_fee_parity asks whether every reader of that fee carries
the same component; the K05 planter gains a non-fx target with a twin.

Every test runs the real sizer, the real fee-series builder, the real receipt or the real planter.
The gate is `scripts/mc_f101_sizer_fixed_fee.py`; its pre-registration is in its record folder.
"""
from __future__ import annotations

import importlib.util
import json
import random
import shutil
from pathlib import Path

import pytest

from adaptive_apex.health import benchmark as B
from adaptive_apex.health.cost_parity import (FINDING, OK, UNMEASURED, fixed_fee_parity_receipt,
                                              parity_rows)
from adaptive_apex.testing import evidence_sizing as ES
from adaptive_apex.testing.dynamic_envelope import EnvelopeMisuse

REPO = Path(__file__).resolve().parents[1]
Q = 2.0 ** -16


def _series(seed: int, n: int = 60, k: int = 8):
    rng = random.Random(seed)
    while True:
        rets = [(rng.randint(-60, 80) or 1) * Q for _ in range(n)]
        if sum(rets) > 0:
            fills = sorted(rng.sample(range(n), k))
            return rets, fills


def _fee(rets, fills, f):
    return [f if i in fills else 0.0 for i in range(len(rets))]


# ----------------------------------------------------------------- the sizer
def test_plant_an_edge_positive_before_the_fee_and_negative_after_is_sized_zero():
    rets, fills = _series(1)
    gross = ES.evidence_sizing(rets)
    assert gross.status == ES.SIZED and gross.sized_fraction > 0
    net = ES.evidence_sizing(rets, fixed_fees=_fee(rets, fills, 2 * sum(rets) / len(fills)))
    assert net.mean < 0 and net.status == ES.NON_POSITIVE and net.sized_fraction == 0.0
    assert net.netted_steps == len(fills) and net.netted_total > 0
    assert "NET of the deployed size's fixed fee" in net.basis


def test_twin_a_negligible_fee_keeps_the_status_and_the_size():
    rets, fills = _series(2)
    a = ES.evidence_sizing(rets)
    b = ES.evidence_sizing(rets, fixed_fees=_fee(rets, fills, 1e-12))
    assert a.status == b.status == ES.SIZED
    assert b.sized_fraction == pytest.approx(a.sized_fraction, rel=1e-6)


def test_boundary_an_edge_exactly_on_the_fee_flips_on_the_correct_side():
    rets, fills = _series(3)
    f_star = sum(rets) / len(fills)               # dyadic: zeroes the net mean exactly
    on = ES.evidence_sizing(rets, fixed_fees=_fee(rets, fills, f_star))
    assert on.mean == 0.0 and on.status == ES.NON_POSITIVE
    assert ES.evidence_sizing(rets, fixed_fees=_fee(rets, fills, f_star * (1 - 1e-6))).status == ES.SIZED
    assert ES.evidence_sizing(rets, fixed_fees=_fee(rets, fills, f_star * (1 + 1e-6))).status == ES.NON_POSITIVE


def test_no_series_is_the_pre_build_sizer_field_for_field():
    spec = importlib.util.spec_from_file_location("mc_f101", REPO / "scripts" / "mc_f101_sizer_fixed_fee.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    old = g._pre_build_sizer()
    rng = random.Random(11)
    for n in (0, 1, 2, 29, 30, 31, 120):
        rets = [rng.gauss(0.0005, 0.01) * (rng.random() < 0.6) for _ in range(n)]
        new = ES.evidence_sizing(rets).as_record()
        was = old.evidence_sizing(rets).as_record()
        # F178 / CL-704 (ledger addendum 1198) adds the g62_ single-look fields,
        # orthogonal to the fee: every pre-build field still matches, and the
        # only keys the pre-build sizer lacks are F101's netted_ and CL-704's g62_
        assert all(k.startswith(("netted_", "g62_")) for k in set(new) - set(was))
        assert {k: v for k, v in new.items()
                if not k.startswith(("netted_", "g62_"))} == was
        assert new["netted_total"] == 0.0 and new["netted_basis"] == "no fixed-fee series supplied"


@pytest.mark.parametrize("fees", [[0.0], [0.0, -1e-4], [0.0, float("nan")]])
def test_a_misaligned_negative_or_non_finite_fee_is_refused(fees):
    with pytest.raises(EnvelopeMisuse):
        ES.evidence_sizing([0.01, -0.01], fixed_fees=fees)


def test_the_builder_places_the_flat_on_fill_steps_weighted_by_legs():
    bars = ["2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06"]
    fills = ["2026-10-02", "2026-10-06", "2026-10-06", "2026-09-30"]   # the last precedes the path
    s = ES.fixed_fee_series(bars, fills, flat_per_side=8e-4, n_legs=2)
    assert s == [4e-4, 0.0, 8e-4]
    with pytest.raises(EnvelopeMisuse):
        ES.fixed_fee_series(bars, fills, flat_per_side=-1.0)


# ------------------------------------------------------------ the parity question
def _status(**over):
    row = {"cost": {"dial": {"instrument": "PLANT.US", "at_notional": {"share_price_usd": 50.0}},
                    "deployed": {"dial_at_deployed": {"flat_round_trip_bps": 7.0,
                                                      "per_fill_restatement_bps": 3.5,
                                                      "notional_usd": 900.0}}},
           "budget": {"fixed_fee_per_side_bps": 3.5, "fixed_fee": "flat 3.5000 bps a side"}}
    for path, v in over.items():
        node = row
        keys = path.split("__")
        for k in keys[:-1]:
            node = node[k]
        if v is KeyError:
            node.pop(keys[-1])
        else:
            node[keys[-1]] = v
    return {"as_of": "2026-10-20", "status": {"S-PLANT": row}}


_OK = lambda i, a, px: (OK, "stub")


def test_parity_all_readers_agreeing_is_green():
    r = parity_rows(_status(), creation_check=_OK)[0]
    assert r["findings"] == [] and r["readings"]["sizer"] == OK and r["readings"]["t2_restate"] == OK


@pytest.mark.parametrize("over,reader", [
    ({"budget__fixed_fee_per_side_bps": 2.0}, "sizer"),
    ({"budget__fixed_fee_per_side_bps": None}, "sizer"),
    ({"cost__deployed__dial_at_deployed__per_fill_restatement_bps": 1.75}, "t2_restate"),
])
def test_parity_each_disagreement_is_a_finding(over, reader):
    r = parity_rows(_status(**over), creation_check=_OK)[0]
    assert r["readings"][reader] == FINDING and r["findings"]


def test_parity_a_row_written_before_f101_reads_the_sizer_unmeasured_never_a_finding():
    r = parity_rows(_status(budget__fixed_fee_per_side_bps=KeyError), creation_check=_OK)[0]
    assert r["readings"]["sizer"] == UNMEASURED and r["findings"] == []


def test_parity_a_creation_charge_without_the_flat_is_a_finding():
    r = parity_rows(_status(), creation_check=lambda i, a, px: (FINDING, "creation omits it"))[0]
    assert r["findings"] == ["creation omits it"]


def test_parity_receipt_shadow_caps_amber_and_names_the_row(tmp_path):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "t2_status.json").write_text(
        json.dumps(_status(budget__fixed_fee_per_side_bps=2.0)), encoding="utf-8")
    loud, _ = fixed_fee_parity_receipt("2026-10-20", str(tmp_path), creation_check=_OK)
    quiet, _ = fixed_fee_parity_receipt("2026-10-20", str(tmp_path), shadow=True, creation_check=_OK)
    assert loud.outcome == "AMBER" and "S-PLANT" in loud.detail
    assert quiet.outcome == "SKIPPED" and "would read AMBER" in quiet.detail and "S-PLANT" in quiet.detail


# ------------------------------------------------------------ the K05 planter
def _copy_with_status(tmp_path, name):
    root = tmp_path / name
    (root / "data" / "tester").mkdir(parents=True)
    doc = _status()
    doc["status"]["S-FX"] = json.loads(json.dumps(doc["status"]["S-PLANT"]))
    doc["status"]["S-FX"]["cost"]["dial"]["instrument"] = "CHFZAR.FOREX"
    (root / "data" / "tester" / "t2_status.json").write_text(json.dumps(doc), encoding="utf-8")
    return root


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_the_k05_target_plants_a_non_fx_row_and_the_receipt_names_it(tmp_path, seed):
    root = _copy_with_status(tmp_path, f"plant{seed}")
    p = B.plant_k05(root, random.Random(seed), "2026-10-20", 0.0)
    assert "S-PLANT" in p.target and "FOREX" not in p.target
    r, _ = fixed_fee_parity_receipt("2026-10-20", str(root), shadow=True, creation_check=_OK)
    text = B._norm(f"receipt {r.checker}/{r.component_no}/{r.question_id} {r.outcome}: {r.detail}")
    assert B._names(text, p.tokens)


def test_the_k05_twin_is_quiet(tmp_path):
    root = _copy_with_status(tmp_path, "twin")
    p = B.plant_k05(root, random.Random(1), "2026-10-20", 0.0, benign=True)
    assert p.benign
    r, _ = fixed_fee_parity_receipt("2026-10-20", str(root), shadow=True, creation_check=_OK)
    assert r.outcome == "GREEN"
    text = B._norm(f"receipt {r.checker}/{r.component_no}/{r.question_id} {r.outcome}: {r.detail}")
    assert not B._names(text, p.tokens)
