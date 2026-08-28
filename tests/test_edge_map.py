"""The edge map weights continuously, refuses the held-out window, and
leaves thin cells unestimated.

The traps these tests pin:

* **No parameter can binarise the map** — no threshold/cutoff/switch in the
  signature, because a map binarisable at the source hands every consumer
  an on/off switch in a continuous costume.
* **`held_out` is refused BY NAME** — the judge's window fitted into the
  map would spend the loop's one honest look twice.
* **A thin cell is None, not 0.5 and not 0** — half claims measured
  indifference, zero claims measured absence; neither is supported.
* **The estimator is the estate's own PSR** — a strong positive cell and a
  strong negative cell must land on opposite sides of 0.5, monotone in the
  evidence.
"""

import pytest

from adaptive_apex.research.edge_map import (
    EDGE_SHARPE_THRESHOLD, EdgeMapMisuse, estimate,
)

PROV = dict(minimum_observations=30,
            minimum_observations_provenance="test fixture: chosen a priori")


def _series(mean, n=120, amp=0.01):
    # deterministic zig-zag around `mean`: sd > 0, no randomness
    return [mean + (amp if i % 2 else -amp) for i in range(n)]


CALM, STRESS = ("calm", "FILTERED"), ("stress", "FILTERED")


class TestWeights:
    def test_positive_edge_weighs_above_half_negative_below(self):
        m = estimate(regime_returns={CALM: _series(0.004),
                                     STRESS: _series(-0.004)},
                     window_kind="in_sample", **PROV)
        w = m.weights
        assert w["calm"] > 0.9
        assert w["stress"] < 0.1

    def test_weights_are_probabilities(self):
        m = estimate(regime_returns={CALM: _series(0.002)},
                     window_kind="forward", **PROV)
        for c in m.cells:
            assert 0.0 <= c.edge_probability <= 1.0

    def test_more_evidence_moves_the_weight_not_the_sign(self):
        short = estimate(regime_returns={CALM: _series(0.004, n=40)},
                         window_kind="in_sample", **PROV)
        long_ = estimate(regime_returns={CALM: _series(0.004, n=400)},
                         window_kind="in_sample", **PROV)
        assert long_.weights["calm"] > short.weights["calm"] > 0.5

    def test_the_threshold_is_zero_and_not_a_parameter(self):
        """'Has edge' means positive true Sharpe; a higher bar is the
        judge's business. Pinned: no threshold/cutoff/switch argument."""
        import inspect
        assert EDGE_SHARPE_THRESHOLD == 0.0
        params = inspect.signature(estimate).parameters
        for forbidden in ("threshold", "cutoff", "switch", "binar"):
            assert not any(forbidden in p.lower() for p in params)


class TestThirdState:
    def test_a_thin_cell_is_none_with_the_reason(self):
        m = estimate(regime_returns={CALM: _series(0.004),
                                     STRESS: _series(0.004, n=10)},
                     window_kind="in_sample", **PROV)
        thin = next(c for c in m.cells if c.label == "stress")
        assert thin.edge_probability is None
        assert "CANNOT-ESTIMATE" in thin.reason
        assert "0.5" in thin.reason and "measured absence" in thin.reason
        # and the weights view exposes only the estimable cell
        assert set(m.weights) == {"calm"}

    def test_zero_variance_is_none_not_a_certainty(self):
        m = estimate(regime_returns={CALM: [0.001] * 120},
                     window_kind="in_sample", **PROV)
        (c,) = m.cells
        assert c.edge_probability is None and "variance" in c.reason


class TestRefusals:
    def test_held_out_is_refused_by_name(self):
        with pytest.raises(EdgeMapMisuse, match="honest look twice"):
            estimate(regime_returns={CALM: _series(0.004)},
                     window_kind="held_out", **PROV)

    def test_an_undeclared_window_is_refused(self):
        with pytest.raises(EdgeMapMisuse, match="provenance"):
            estimate(regime_returns={CALM: _series(0.004)},
                     window_kind="whatever", **PROV)

    def test_unfiltered_labels_are_refused(self):
        with pytest.raises(EdgeMapMisuse, match="FILTERED"):
            estimate(regime_returns={("calm", "SMOOTHED"): _series(0.004)},
                     window_kind="in_sample", **PROV)

    def test_a_bare_label_is_refused(self):
        with pytest.raises(EdgeMapMisuse, match="FILTERED"):
            estimate(regime_returns={"calm": _series(0.004)},
                     window_kind="in_sample", **PROV)

    def test_blank_minimum_provenance_is_refused(self):
        with pytest.raises(EdgeMapMisuse, match="silently"):
            estimate(regime_returns={CALM: _series(0.004)},
                     window_kind="in_sample", minimum_observations=30,
                     minimum_observations_provenance=" ")

    def test_an_empty_map_is_refused(self):
        with pytest.raises(EdgeMapMisuse, match="empty"):
            estimate(regime_returns={}, window_kind="in_sample", **PROV)
