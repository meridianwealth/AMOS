"""`filtered_labels` may never see a bar it would not have seen at the time.

**WHY THIS EXISTS.** `regime_estimator` had `smoothed_labels` — explicitly
disqualified as a signal in its own docstring — and no public causal
counterpart. So a backtest wanting regime-conditional performance had only the
hindsight labeller within reach, and `measurement_runner` correctly refused to
compute the measure at all rather than accept labels whose provenance nobody
had stated. Six months of runs recorded `regime_conditional: null` for want of
the input, not the measure.

`filtered_labels` is that input. **Its whole value is one property** — a label
at bar `i` depends on no bar after `i` — and that property is invisible in the
output. Two label series, one causal and one not, look identical; the
difference only shows as an inflated backtest much later. So it is tested
directly, by construction, rather than by inspecting results.

THE LEAK THAT WAS ACTUALLY THERE
=================================
`features_at` was already point-in-time and says so. The leak was the
THRESHOLD: `smoothed_labels` takes the volatility quantile over the entire
series, so a 2015 bar is called calm or volatile partly by what 2024's
volatility turned out to be. That is subtle, it survives casual reading, and
it is exactly the kind of look-ahead that makes a strategy look regime-aware
when it is only future-aware.
"""
import math

import pytest

from adaptive_apex.runtime import regime_estimator as re_


def _window(n=1400, shift_at=None):
    """A deterministic series with a genuine volatility regime change.

    No randomness — the standing rule. The `shift_at` break gives the
    threshold something to move in response to, which is what makes the
    prefix-independence test below able to fail.
    """
    out, px = [], 100.0
    for i in range(n):
        amp = 0.004
        if shift_at is not None and i >= shift_at:
            amp = 0.030
        px *= math.exp(amp * ((i * 1.7) % 5 - 2) / 2.0 + 0.0003)
        out.append({"ts": f"2020-{(i // 28) % 12 + 1:02d}-{i % 28 + 1:02d}"
                          f"T00:00:00Z+{i}", "close": px})
    return out


# ── the property that is the whole point ─────────────────────────────────────

def test_a_label_does_not_change_when_later_bars_change():
    """**THE CAUSALITY TEST.** Label a prefix, then label the full series with
    a violent regime change bolted on after that prefix. Every label the two
    share must be identical — if any moves, a future bar reached back.

    This is the test `smoothed_labels` must FAIL, and the one below asserts
    that it does, so a refactor cannot quietly make them the same function.
    """
    full = _window(1400, shift_at=900)
    prefix = full[:900]

    a = re_.filtered_labels(prefix)
    b = re_.filtered_labels(full)
    shared = set(a) & set(b)
    assert len(shared) > 200, (
        f"only {len(shared)} shared labels — too few to prove anything; the "
        "fixture is no longer exercising the property")
    differing = {ts for ts in shared if a[ts] != b[ts]}
    assert not differing, (
        f"{len(differing)} of {len(shared)} labels changed when bars AFTER "
        "them changed. The labels are not causal, and any regime-conditional "
        "result computed from them is contaminated by look-ahead.")


def test_the_hindsight_labeller_fails_that_same_test():
    """**THE ANTI-VACUITY PROBE** (R-COV-14). If the test above passes for
    `smoothed_labels` too, it is not testing causality — it is testing that
    the fixture is boring. It must discriminate."""
    full = _window(1400, shift_at=900)
    a = re_.smoothed_labels(full[:900])
    b = re_.smoothed_labels(full)
    shared = set(a) & set(b)
    differing = {ts for ts in shared if a[ts] != b[ts]}
    assert differing, (
        "smoothed_labels gave the same answer with and without the future, "
        "so the causality test above proves nothing on this fixture")


# ── the contract around it ───────────────────────────────────────────────────

def test_labels_are_marked_filtered_not_smoothed():
    """§35 reserves the `information_set` tag, and `score_agreement` refuses a
    target that is not SMOOTHED. Mis-tagging would let a filtered call be
    scored against another filtered call and read as accuracy."""
    out = re_.filtered_labels(_window())
    assert out
    assert {v[1] for v in out.values()} == {"FILTERED"}


def test_the_thin_early_sample_is_left_unlabelled():
    """A quantile over twenty observations is not the estimator a quantile
    over two thousand is. Labelling the early bars anyway would put the least
    reliable calls on the oldest data, where a backtest has the most of it."""
    w = _window(1400)
    out = re_.filtered_labels(w, min_history=252)
    more = re_.filtered_labels(w, min_history=600)
    assert len(more) < len(out), "min_history is not being honoured"
    assert set(more) <= set(out), (
        "raising min_history changed WHICH bars are labelled beyond simply "
        "dropping earlier ones")


def test_a_window_shorter_than_the_history_floor_returns_nothing():
    """Empty, not an exception and not a partial answer on a thin sample."""
    assert re_.filtered_labels(_window(200), min_history=252) == {}


def test_it_labels_across_more_than_one_state():
    """A labeller that returns one state for everything satisfies every test
    above and is useless — `regime_conditional` needs at least two buckets to
    compare."""
    out = re_.filtered_labels(_window(1400, shift_at=700))
    assert len({v[0] for v in out.values()}) >= 2


def test_it_reads_no_clock_and_no_randomness():
    import inspect
    src = inspect.getsource(re_.filtered_labels)
    for forbidden in ("random", "now(", "today("):
        assert forbidden not in src
