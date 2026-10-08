"""CL-136 (cluster F39-SHUFFLE-PLANT-BAR): the decay gate's shuffle-truth plant is judged by
`adaptive_apex/research/shuffle_control.py` against the closed-form permutation null over many shuffles,
not by one shuffle against a fixed 0.12 bar that a correct harness cleared ~30% of the time.
The gate is `scripts/mc_cl136_shuffle_plant.py`; these pin the library and the wiring."""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from adaptive_apex.research import shuffle_control as sc

REPO = Path(__file__).resolve().parents[1]
STORE = REPO / "data" / "plants" / "decay_predictors_cl134_20261008.jsonl"


def _enumerate(x, n1):
    """Every labelling with n1 positives: the exact null of the AUC."""
    out = []
    for pos in itertools.combinations(range(len(x)), n1):
        y = np.zeros(len(x), bool); y[list(pos)] = True
        out.append(sc.midrank_auc(x, y))
    return np.array(out)


@pytest.mark.parametrize("x,n1", [([1, 1, 2, 3, 3, 3, 4, 5, 5, 6], 4), ([0, 0, 0, 1, 1, 2, 2, 2, 2, 3, 4], 5),
                                  (list(range(9)), 3)])
def test_the_tie_corrected_sd_is_the_exact_null_sd_by_full_enumeration(x, n1):
    a = _enumerate(x, n1)
    assert abs(a.mean() - 0.5) < 1e-12
    assert abs(a.std() - sc.mw_null_sd(x, n1)) < 1e-12


def test_midrank_auc_is_the_harness_pairwise_auc_with_ties():
    import scripts.mc_decay_predictors as dp
    rng = np.random.default_rng(5)
    for _ in range(20):
        s = rng.integers(0, 6, 40).astype(float); y = rng.random(40) < 0.4
        assert abs(sc.midrank_auc(s, y) - dp.auc(s, y)) < 1e-12


def test_rank_identical_predictors_are_one_test():
    v = np.column_stack([np.arange(10.0), np.arange(10.0) * 3 + 1, np.arange(10.0)[::-1]])
    assert sc.distinct_groups(v, ["a", "b", "c"]) == [["a", "b"], ["c"]]


def _world(seed, k=1000, n=80, p=3):
    rng = np.random.default_rng(seed)
    V = rng.standard_normal((n, p)); V[:, 1] = V[:, 0] + 0.7 * rng.standard_normal(n)
    base = rng.random(n) < 0.35
    labs = [base[rng.permutation(n)] for _ in range(k)]
    names = [f"p{j}" for j in range(p)]
    values = {nm: V[:, j] for j, nm in enumerate(names)}
    return rng, V, base, labs, names, values


def _aucs(V, labs, names):
    return {nm: [sc.midrank_auc(V[:, j], y) for y in labs] for j, nm in enumerate(names)}


def test_a_correct_harness_reads_red_and_says_how_much_ran():
    _, V, _, labs, names, values = _world(1)
    c = sc.null_conformance(_aucs(V, labs, names), [int(y.sum()) for y in labs], values)
    assert c["verdict"] == "RED"
    assert c["shuffles"] == 1000 and c["tests"] == 2 * 3 + 3


def test_a_stale_labelling_reads_green():
    _, V, _, labs, names, values = _world(2)
    stale = [labs[0]] * len(labs)
    c = sc.null_conformance(_aucs(V, stale, names), [int(y.sum()) for y in stale], values)
    assert c["verdict"] == "GREEN"
    assert all(v["t_var"] > c["critical_z"] for v in c["groups"].values())


def test_a_leak_toward_a_real_signal_reads_green_on_the_mean():
    rng, V, _, labs, names, values = _world(3)
    truth = V[:, 0] > np.quantile(V[:, 0], 0.65)            # a labelling the first predictor separates
    leaked = []
    for y in labs:
        y = y.copy(); m = rng.random(len(y)) < 0.3; y[m] = truth[m]; leaked.append(y)
    c = sc.null_conformance(_aucs(V, leaked, names), [int(y.sum()) for y in leaked], values)
    assert c["verdict"] == "GREEN"
    assert c["groups"]["p0"]["t_mean"] > c["critical_z"]


def test_a_misaligned_labelling_keeps_the_marginals_and_fails_the_joint_test():
    rng, V, _, labs, names, values = _world(4)
    other = [y[rng.permutation(len(y))] for y in labs]
    a = _aucs(V, labs, names); a["p1"] = [sc.midrank_auc(V[:, 1], y) for y in other]
    c = sc.null_conformance(a, [int(y.sum()) for y in labs], values)
    assert c["verdict"] == "GREEN"
    assert not any(v["flag"] for v in c["groups"].values())
    assert c["pairs"]["p0 ~ p1"]["flag"]


def test_a_harness_reporting_another_positive_count_reads_green():
    _, V, _, labs, names, values = _world(5)
    n = [int(y.sum()) for y in labs]
    c = sc.null_conformance(_aucs(V, labs, names), n, values, expected_n_pos=[x + 1 for x in n])
    assert c["verdict"] == "GREEN" and c["count_mismatch"] == len(n)


def test_too_few_shuffles_is_refused_not_read_as_a_pass():
    _, V, _, labs, names, values = _world(6, k=sc.MIN_SHUFFLES - 1)
    with pytest.raises(sc.ControlRefused):
        sc.null_conformance(_aucs(V, labs, names), [int(y.sum()) for y in labs], values)


def test_max_t_pvalues_are_never_zero_and_never_below_the_raw():
    null = {"a": np.full(99, 0.5), "b": np.full(99, 0.5)}
    pv = sc.max_t_pvalues({"a": 0.9, "b": 0.6}, null)
    assert pv["predictors"]["a"]["p_raw"] == pytest.approx(1 / 100)
    for v in pv["predictors"].values():
        assert v["p_max_t"] >= v["p_raw"]
    with pytest.raises(sc.ControlRefused):
        sc.max_t_pvalues({"a": 0.9}, {"a": [0.5] * 10}, true_sd={"a": 0.1})


def _rows():
    return [json.loads(l) for l in STORE.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_the_legacy_single_shuffle_still_reproduces_the_recorded_artifact():
    """The record of addenda 510/636 must stay re-derivable: perm=None is the old rng(3) shuffle."""
    import scripts.mc_decay_predictors as dp
    rec = json.loads((REPO / "artifacts" / "mc_decay_predictors_plant_shuffle_cl134.json").read_text(encoding="utf-8"))
    got = dp.score_plants(_rows(), "shuffle-truth")["auc_spurious_or_decay_vs_genuine"]
    assert got == pytest.approx(rec["plants"]["auc_spurious_or_decay_vs_genuine"], abs=1e-12)


def test_the_identity_permutation_scores_the_true_labels():
    import scripts.mc_decay_predictors as dp
    rows = _rows()
    a = dp.score_plants(rows, "shuffle-truth", perm=np.arange(len(rows)))
    b = dp.score_plants(rows, None)
    assert a["auc_spurious_or_decay_vs_genuine"] == b["auc_spurious_or_decay_vs_genuine"]


def test_the_plant_on_the_real_store_reads_red_and_reports_the_symbol_level_reading():
    import scripts.mc_decay_predictors as dp
    out = dp.shuffle_truth_control(_rows(), 7, sc.MIN_SHUFFLES)
    assert out["plant_result"] == "RED"
    pv = out["true_auc_pvalues"]
    assert pv["standardised"] and pv["unit"].startswith("symbol")
    assert set(pv["predictors"]) == set(dp.PREDICTORS)


def test_the_gate_declares_both_directions():
    from tools.r24_conformance import conforms, read_r24
    assert conforms(read_r24(str(REPO / "scripts" / "mc_cl136_shuffle_plant.py"))) == []
