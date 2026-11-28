"""The collector, and the ordering guarantees it makes structural.

**WHAT THIS FILE GUARDS.** Three of S023's seven missing inputs were pure
bookkeeping — the run computed the evidence and discarded it. So the tests
here are about RETENTION and ORDER: that losers survive a sweep, that the
holdout cannot be read before it is reserved, and that an absence stays an
absence rather than being defaulted into a value.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research import measurement_runner as mr
from adaptive_apex.research.evidence_collector import (
    EvidenceCollector,
    EvidenceMisuse,
    sweep,
)
from adaptive_apex.research.holdout import require_observation  # noqa: F401


class _Row:
    """A row shaped as `holdout.partition` expects."""

    def __init__(self, i):
        self.information_anchor = float(i)
        self.resolved_at = float(i) + 0.5


def _rows(n=400):
    return [_Row(i) for i in range(n)]


def _series(seed, n=64):
    return [math.sin(i * seed) * 0.01 for i in range(n)]


def _collector():
    return EvidenceCollector(strategy_id="TEST", run_id="r1")


# ═══════════════════════════════ the holdout ordering constraint

def test_development_rows_cannot_be_read_before_the_holdout_is_reserved():
    """**THE ORDERING CONSTRAINT THIS MODULE EXISTS FOR.** Without it a
    caller walks forward across the whole span — including the reserved
    window — and reports the result as validated."""
    c = _collector()
    assert c.holdout_reserved is False
    with pytest.raises(EvidenceMisuse, match="FIRST"):
        _ = c.development_rows

    c.reserve_holdout(_rows())
    assert c.holdout_reserved is True
    assert len(c.development_rows) > 0


def test_the_holdout_cannot_be_re_reserved():
    """Re-partitioning after the development span has been used is how a
    boundary gets moved to suit a result."""
    c = _collector()
    c.reserve_holdout(_rows())
    with pytest.raises(EvidenceMisuse, match="already reserved"):
        c.reserve_holdout(_rows())


def test_the_reserved_rows_are_excluded_from_development():
    c = _collector()
    partition = c.reserve_holdout(_rows(400))
    dev = set(id(r) for r in c.development_rows)
    assert dev.isdisjoint(set(id(r) for r in partition.holdout))
    assert len(c.development_rows) < 400


def test_the_partition_is_delegated_not_reimplemented():
    """One implementation of §46.9's boundary — and the thin-holdout
    reporting comes with it."""
    import ast
    import inspect

    from adaptive_apex.research import evidence_collector as ec

    src = inspect.getsource(ec)
    assert "from adaptive_apex.research.holdout import partition" in src
    tree = ast.parse(src)
    assert not any(isinstance(n, ast.FunctionDef) and "partition" in n.name
                   for n in ast.walk(tree)), "the collector splits its own"


# ═══════════════════════════════════════════ retention

def test_a_sweep_keeps_the_losers():
    """**THE INPUT WHOSE ABSENCE IS PURE DISCARD.** A sweep returning only
    its best result produces exactly S023's gap — while looking thorough."""
    c = sweep(strategy_id="T", run_id="r",
              configurations={f"c{i}": i for i in range(6)},
              evaluate=lambda cfg: _series(0.7 * (cfg + 1)))
    assert len(c.trials) == 6
    # And that is enough for PBO, which needs the losers.
    result = mr.run(c.to_output())
    assert "pbo" in result.measured


def test_a_one_configuration_sweep_is_refused():
    """One configuration cannot be overfit by selection; recording it as a
    sweep would claim a search that did not run."""
    with pytest.raises(EvidenceMisuse, match="not a\\s+sweep"):
        sweep(strategy_id="T", run_id="r", configurations={"only": 1},
              evaluate=lambda cfg: _series(0.7))


def test_a_duplicated_period_is_refused():
    """A double-counted return silently improves every measure computed from
    the series."""
    c = _collector()
    c.observe(index=0, ret=0.01)
    with pytest.raises(EvidenceMisuse, match="already observed"):
        c.observe(index=0, ret=0.02)


def test_a_repeated_configuration_is_refused():
    """It would be counted twice in the trial count KC4 deflates for."""
    c = _collector()
    c.record_trial(config_id="a", returns=_series(0.7))
    with pytest.raises(EvidenceMisuse, match="already recorded"):
        c.record_trial(config_id="a", returns=_series(0.9))


# ═══════════════════════════════════════════ regimes

def test_an_unstamped_run_reports_none_and_not_an_empty_split():
    """An empty split reads as 'works everywhere'; None reads as 'nobody
    looked', and `regime_performance` refuses the first for that reason."""
    c = _collector()
    for i in range(50):
        c.observe(index=i, ret=0.01)
    assert c.regime_coverage == 0.0
    assert c.returns_by_regime() is None
    assert c.to_output().returns_by_regime is None


def test_partial_stamping_is_reported_rather_than_filled_in():
    c = _collector()
    for i in range(100):
        c.observe(index=i, ret=0.01, regime="TREND" if i < 40 else None)
    assert 0.0 < c.regime_coverage < 1.0
    assert "40% only" in c.coverage_note()
    assert set(c.returns_by_regime()) == {"TREND"}


def test_a_fully_stamped_run_buys_the_regime_measurement():
    c = _collector()
    for i in range(120):
        c.observe(index=i, ret=0.01 if i % 2 else 0.02,
                  regime="TREND" if i < 60 else "RANGE")
    assert c.regime_coverage == 1.0
    result = mr.run(c.to_output())
    assert "regime_conditional" in result.measured


# ═══════════════════════════════════════ the whole seam

def test_a_fully_collected_run_measures_far_more_than_s023_did():
    """**THE POINT OF THE MODULE.** S023 measured 3 of 13 with SEVEN missing
    inputs. The same run, collecting rather than discarding, measures NINE
    and has only TWO missing — and neither of those two is bookkeeping:
    `implementation_shortfall` needs an order Apex does not place (#54) and
    `kc5_cross_asset` needs a universe this run did not cover.

    9 + 2 + 2 = 13, and the arithmetic is asserted so a measure cannot go
    missing from all three buckets at once.

    *(Was 8 + 2 + 3 until 2026-08-21. The ninth is `deflated_t_stat`: the
    collector's retained trials supply `k`, which was the whole of what
    blocked the statistic — see `test_measurement_runner`'s
    `test_a_missing_trial_count_is_a_missing_input_not_a_blocker`. So the
    count moved because a blocker was removed, not because a bar was.)*
    """
    c = EvidenceCollector(strategy_id="FULL", run_id="r1")
    for i in range(400):
        c.observe(index=i, ret=math.sin(i * 0.3) * 0.01 + 0.001,
                  regime="TREND" if i % 2 else "RANGE")
    for k in range(6):
        c.record_trial(config_id=f"c{k}", returns=_series(0.7 * (k + 1)))
    c.reserve_holdout(_rows(400))

    out = c.to_output(kill_criteria_result={
        "kc1_ratio": 3.4, "kc2_ratio": 1.3, "kc3_ratio": 27.3})
    result = mr.run(out)

    assert len(result.measured) == 9, result.summary()
    assert set(result.missing_inputs) == {"implementation_shortfall",
                                          "kc5_cross_asset"}
    assert len(result.structurally_blocked) == 2
    assert (len(result.measured) + len(result.missing_inputs)
            + len(result.structurally_blocked)) == len(mr.ALL_MEASURES)
    # The four bookkeeping gaps are ALL closed by collecting.
    for bought in ("return_shape", "edge_decay", "pbo", "walk_forward",
                   "regime_conditional", "deflated_t_stat"):
        assert bought in result.measured


def test_nothing_absent_is_defaulted_into_a_value():
    """An absence must stay an absence so the runner reports it with its own
    reason rather than measuring a fabricated input."""
    out = _collector().to_output()
    assert out.returns is None
    assert out.trial_returns is None
    assert out.development_rows is None
    assert out.returns_by_regime is None
    assert out.regimes_declared_in_real_time is None


def test_the_coverage_note_says_what_was_captured():
    c = _collector()
    assert "NO HOLDOUT RESERVED" in c.coverage_note()
    c.reserve_holdout(_rows())
    assert "holdout RESERVED" in c.coverage_note()


def test_an_unidentified_run_is_refused():
    with pytest.raises(EvidenceMisuse, match="replay"):
        EvidenceCollector(strategy_id="", run_id="r")


def test_the_collector_reads_no_clock():
    import inspect

    from adaptive_apex.research import evidence_collector as ec

    src = inspect.getsource(ec)
    for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
        assert forbidden not in src
