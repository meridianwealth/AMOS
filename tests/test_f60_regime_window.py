"""F60 / CL-171 — the causal labeller's threshold sample is BOUNDED, per
R-EST-5, and the labeller that made a label travels with it.

Every rule is tested both ways on deterministic planted series: the bound
holds the declared tail share where the unbounded sample drifts, the bound
moves no label key, the retired labeller stays reproducible, a depth below
the ruled floor is refused, and a forecast is scored under the labeller it
was made with.
"""
import inspect
import json
import math

import pytest

from adaptive_apex.runtime import regime_estimator as RE
from adaptive_apex.research import regime_proposals as RP


def _declining(n=2600, fall=0.30, seed=3):
    """A volatility LEVEL that falls to `fall` of its start across the
    series, with a persistent local component so a regime exists. No
    randomness beyond a fixed-seed LCG — the standing rule."""
    out, px, h, s = [], 100.0, 0.0, seed
    for i in range(n):
        s = (1103515245 * s + 12345) % (2 ** 31)
        u = s / 2 ** 31 - 0.5
        s = (1103515245 * s + 12345) % (2 ** 31)
        e = s / 2 ** 31 - 0.5
        h = 0.985 * h + 0.35 * e
        lvl = math.exp(math.log(fall) * i / (n - 1))
        px *= math.exp(0.05 * lvl * math.exp(h) * u * 2.0)
        out.append({"ts": f"D{i:05d}", "close": px})
    return out


def _share(labels):
    v = [0 if s == "LOW_VOLATILITY_RANGE" else 1 for s, _ in labels.values()]
    return sum(v) / len(v)


def _second_half_share(labels):
    ks = sorted(labels)
    ks = ks[len(ks) // 2:]
    return sum(labels[k][0] != "LOW_VOLATILITY_RANGE" for k in ks) / len(ks)


# ----------------------------------------------------------- the mechanism

def test_the_bound_holds_the_share_where_the_unbounded_sample_drifts():
    w = _declining()
    bounded = RE.filtered_labels(w)
    unbounded = RE.filtered_labels(w, depth=None)
    assert abs(_second_half_share(bounded) - 0.30) < abs(
        _second_half_share(unbounded) - 0.30), (
        "on a falling volatility level the bounded sample must sit nearer "
        "the declared share than the unbounded one")
    assert _second_half_share(unbounded) < 0.20, (
        "the plant must reproduce the defect, or the line above proves "
        "nothing: the unbounded labeller drifts below 0.20 here")


def test_the_bound_moves_no_label_key_only_states():
    """WHICH bars are labelled is `min_history`'s alone, so every caller's
    `d in labels` alignment, the cell gate and the pilot's bar-for-bar
    check are untouched by the depth."""
    w = _declining()
    assert set(RE.filtered_labels(w)) == set(RE.filtered_labels(w, depth=None))
    assert set(RE.filtered_labels(w, depth=300)) == set(RE.filtered_labels(w))


def test_the_threshold_reads_exactly_the_last_depth_bars_before_each_bar():
    """The rolling bookkeeping against a brute-force reference."""
    w = _declining(n=900)
    depth = 260
    got = RE.filtered_labels(w, depth=depth, min_history=252)
    closes = RE._closes(w)
    usable = [(i, f) for i, f in ((i, RE.features_at(closes, i))
                                  for i in range(len(closes))) if f is not None]
    for n in range(252, len(usable)):
        i, f = usable[n]
        past = sorted(g.volatility for _, g in usable[max(0, n - depth):n])
        calm = f.volatility <= RE._quantile(past, 0.70)
        assert (got[closes[i][0]][0] == "LOW_VOLATILITY_RANGE") == calm, n


def test_the_bounded_labeller_is_still_causal():
    full = _declining()
    a = RE.filtered_labels(full[:1800])
    b = RE.filtered_labels(full)
    shared = set(a) & set(b)
    assert len(shared) > 1000
    assert all(a[k] == b[k] for k in shared)


def test_the_unbounded_labeller_is_kept_reproducible_as_filtered_1():
    w = _declining(n=1200)
    assert RE.labeller_depth("FILTERED-1") is None
    assert RE.filtered_labels(w, depth=RE.labeller_depth("FILTERED-1")) == \
        RE.filtered_labels(w, depth=None)


# ----------------------------------------------------- the ruling's limits

@pytest.mark.parametrize("bad", [0, 100, 249, 2.5, "1008", True])
def test_a_depth_below_the_ruled_floor_or_not_in_bars_is_refused(bad):
    with pytest.raises(RE.RegimeEstimatorError):
        RE.filtered_labels(_declining(n=400), depth=bad)


def test_the_floor_itself_is_accepted():
    assert RE.filtered_labels(_declining(n=700),
                              depth=RE.MIN_THRESHOLD_DEPTH_BARS)


def test_the_floor_is_r_est_5s_250():
    assert RE.MIN_THRESHOLD_DEPTH_BARS == 250


# ------------------------------------------- one labeller, named once

def test_the_live_default_is_the_current_versions_depth():
    """Two copies of the depth would drift; the version map and the
    signature must agree, and the current version must be in the map."""
    kw = RE.filtered_labels.__kwdefaults__
    assert kw["depth"] == RE.THRESHOLD_DEPTH_BARS
    assert RE.labeller_depth(RE.LABELLER_VERSION) == kw["depth"]


def test_an_unknown_labeller_version_is_refused_not_defaulted():
    with pytest.raises(RE.RegimeEstimatorError):
        RE.labeller_depth("FILTERED-9")


def test_hit_sequence_reproduces_a_named_labeller():
    w = _declining()
    _, live = RP.hit_sequence(w, 0.70)
    _, old = RP.hit_sequence(w, 0.70, labeller="FILTERED-1")
    _, cur = RP.hit_sequence(w, 0.70, labeller=RE.LABELLER_VERSION)
    assert live == cur
    assert old != live, "the plant must separate the two labellers"
    ref = RE.filtered_labels(w, depth=None)
    assert old == [0 if ref[k][0] == "LOW_VOLATILITY_RANGE" else 1
                   for k in sorted(ref)]


# ------------------------------------- a forecast scored under its own labeller

def test_a_row_without_a_labeller_is_scored_under_filtered_1(tmp_path):
    """Every F59 row written before F60 was made under the unbounded
    labeller and carries no field; it must be re-derived under THAT one."""
    w = _declining()
    ks = sorted(RE.filtered_labels(w))
    cut = ks[len(ks) - 200]
    row = {"declared_share": 0.30, "horizon_bars": 63, "last_labelled": cut,
           "current_value": 0.70, "proposed_value": 0.55,
           "forecasts": {h: {"point": "UNDER",
                             "probs": {b: 1.0 / len(RP.BUCKETS)
                                       for b in RP.BUCKETS}}
                         for h in ("no_change", "if_applied")}}
    seam = RP.RegimeProposalSeam.__new__(RP.RegimeProposalSeam)
    old = seam._score(row, w)
    new = seam._score(dict(row, labeller_version=RE.LABELLER_VERSION), w)
    assert old["no_change"]["labeller_version"] == "FILTERED-1"
    assert new["no_change"]["labeller_version"] == RE.LABELLER_VERSION
    after = [k for k in ks if k > cut][:63]
    ref = RE.filtered_labels(w, depth=None)
    want = sum(ref[k][0] != "LOW_VOLATILITY_RANGE" for k in after) / 63
    assert old["no_change"]["actual_share"] == pytest.approx(want, abs=1e-6)


def test_a_probe_row_names_the_labeller_it_was_made_with():
    r = RP.probe_vol_quantile("DECLINING", _declining())
    assert r["labeller_version"] == RE.LABELLER_VERSION


def test_the_regime_loop_row_carries_the_labeller():
    import scripts.regime_loop as RL
    src = inspect.getsource(RL.main)
    assert '"labeller_version": re_.LABELLER_VERSION' in src


# ------------------------------------------------- determinism

def test_the_labeller_reads_no_clock_and_no_randomness():
    src = inspect.getsource(RE.filtered_labels)
    for forbidden in ("random", "now(", "today("):
        assert forbidden not in src


def test_two_runs_agree_to_the_bit():
    w = _declining()
    assert json.dumps(RE.filtered_labels(w), sort_keys=True) == \
        json.dumps(RE.filtered_labels(w), sort_keys=True)
