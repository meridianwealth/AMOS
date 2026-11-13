"""Open item #51 — H2-3's Class 2 breach: a gap in history counted as history.

Apex checked that a signal had ENOUGH bars and never that they were
CONTIGUOUS. H2-3 puts the consequence exactly: *"Twenty bars spanning forty
days is not a twenty-day average, and the count alone cannot distinguish
them."* The signal is a number, it is wrong, and nothing downstream can tell
it from a valid one — Class 2, correctness, not degradation.

The two properties worth testing are that it fires on a real gap, and that it
**withholds the signal rather than annotating it**. A warning attached to a
number that still reaches the bot leaves the wrong number in play with a note
beside it, which is not what H2-3 asks for.
"""

from __future__ import annotations

import tempfile

import pytest

from adaptive_apex.runtime.data_integrity import MIN_SPACINGS
from adaptive_apex.runtime.window_continuity import WindowContinuity

DAY = 86400.0
SYM = "BTC-USD"


def _feed(w: WindowContinuity, n: int, start: float = 1_000_000.0,
          step: float = DAY) -> float:
    for i in range(n):
        w.observe(SYM, start + i * step)
    return start + (n - 1) * step


# ------------------------------------------------------------------ the check

def test_a_contiguous_window_is_continuous():
    w = WindowContinuity(lookback=3)
    _feed(w, MIN_SPACINGS + 2)
    v = w.check(SYM)
    assert v.continuous and v.evaluated
    assert v.bars == 3


def test_a_window_spanning_a_gap_is_not():
    w = WindowContinuity(lookback=3)
    last = _feed(w, MIN_SPACINGS + 2)
    w.observe(SYM, last + 10 * DAY)
    v = w.check(SYM)
    assert not v.continuous and v.evaluated
    assert v.largest_gap == 10 * DAY
    assert "contains a gap" in v.summary()


def test_the_gap_clears_once_it_scrolls_out_of_the_window():
    """A gap that is no longer inside the lookback is no longer a problem for
    the next signal. A check that latched would be impossible to clear after
    any outage, and would stop a system permanently for a bar it no longer
    reads."""
    w = WindowContinuity(lookback=3)
    last = _feed(w, MIN_SPACINGS + 2)
    w.observe(SYM, last + 10 * DAY)
    assert not w.check(SYM).continuous

    w.observe(SYM, last + 11 * DAY)
    w.observe(SYM, last + 12 * DAY)
    assert w.check(SYM).continuous, (
        "the window now holds three contiguous bars and the gap is behind it"
    )


def test_an_unwarmed_check_reports_itself_unevaluated_not_clean():
    """**The false-PASS guard.** Before there is enough spacing history the
    checker cannot judge, and `continuous=True` on its own would be
    indistinguishable from a checked, contiguous window."""
    w = WindowContinuity(lookback=3)
    _feed(w, 3)
    v = w.check(SYM)
    assert v.continuous is True
    assert v.evaluated is False
    assert "NOT EVALUATED" in v.summary()


def test_a_window_of_one_bar_is_refused_at_construction():
    """Continuity is a statement about spacing, and one bar has none. Silently
    accepting the argument would produce a checker that always passed."""
    with pytest.raises(ValueError, match="no internal spacing"):
        WindowContinuity(lookback=1)


def test_symbols_are_judged_separately():
    w = WindowContinuity(lookback=3)
    _feed(w, MIN_SPACINGS + 2)
    w.observe("ISUS", 5_000_000.0)
    assert w.check("ISUS").evaluated is False, (
        "a second symbol inherited the first's history"
    )


def test_the_cadence_model_is_shared_with_the_ingest_gate_not_reimplemented():
    """One cadence model, deliberately. Two modules each deciding what normal
    spacing means for the same feed is R-002's shape, and it would surface as
    the two disagreeing about a weekend."""
    import inspect

    from adaptive_apex.runtime import window_continuity

    src = inspect.getsource(window_continuity)
    assert "DataIntegrityGate._baseline_spacing" in src
    assert "sorted(spacings)" not in src, (
        "the baseline appears to be computed here as well as in "
        "data_integrity — that is two sources for one number"
    )


# ------------------------------------------------------- the runner's use of it

def _runner(warmup_bars=2):
    from adaptive_apex.runtime.paper_bot import PaperBot
    from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner
    from adaptive_apex.runtime.trade_recorder import TradeRecorder
    from adaptive_apex.scenarios.apex_harness import _instrument
    from adaptive_apex.scenarios.apex_harness_m11 import _H2Adapter, _H2Enricher

    dates = ["2026-06-%02d" % d for d in range(1, 15)] + \
            ["2026-06-%02d" % d for d in range(19, 22)]
    clock = iter(dates)
    runner = PaperLiveRunner(
        bot=PaperBot(quantity=0.001,
                     # F165 / CL-386: never the cwd-relative live paper log.
                     recorder=TradeRecorder(output_dir=tempfile.mkdtemp(prefix="window_"))),
        enricher=_H2Enricher(), instrument=_instrument(),
        warmup_bars=warmup_bars, _clock=lambda: next(clock))
    return runner, dates, _H2Adapter


def test_the_runner_withholds_the_signal_across_a_gapped_window():
    """**The load-bearing test.** H2-3's expected behaviour is "the signal is
    not produced from them" — so the bot must not be reached at all, not
    reached with a warning."""
    runner, dates, Adapter = _runner()
    statuses = [runner.tick(Adapter(ts=f"{d}T08:00:00Z")).get("status")
                for d in dates]

    assert statuses[:2] == ["WARMUP", "WARMUP"]
    assert "WINDOW_GAP" in statuses, (
        "the runner dispatched across a window spanning a four-day gap"
    )
    # The gap is at index 14 (2026-06-19) and stays inside the 3-bar window
    # for one more bar before scrolling out.
    assert statuses[14] == "WINDOW_GAP"
    assert statuses[16] != "WINDOW_GAP", (
        "the gap never leaves the window — the check has latched"
    )


def test_a_contiguous_run_is_untouched_by_the_check():
    """The negative control, and the property that matters for production: on
    a clean feed the check changes nothing. A gate that withheld signals on
    contiguous data would be worse than the defect it replaced."""
    runner, dates, Adapter = _runner()
    contiguous = ["2026-06-%02d" % d for d in range(1, 15)]
    statuses = [runner.tick(Adapter(ts=f"{d}T08:00:00Z")).get("status")
                for d in contiguous]
    assert "WINDOW_GAP" not in statuses


def test_a_runner_with_no_warmup_has_no_window_to_check():
    """`warmup_bars=0` is the documented default for live operation, where the
    adapter supplies 720 daily bars and there is no lookback for this checker
    to describe. It must not invent one."""
    runner, _, _ = _runner(warmup_bars=0)
    assert runner.window is None
