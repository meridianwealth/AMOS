"""F320 / CL-1397: the T1 paper engines hold a close on another scale instead of booking it.

S-BG-7900 (MXNZAR.FOREX) was stepped on 2026-10-10 on a close about 1000x the one
before it: `t1_state.jsonl` equity 0.958 -> 959.10, held, same hold_px, no
`series_rebase` marker; the next window carried the corrected bar and the step
was never revisited. The plants below fail on HEAD for that reason (the ratio is
booked as a return); each green twin walks the same path with an honest series.
Research: research/R-CL1397-t1-scale-break.md.
"""

from __future__ import annotations

import datetime as dt
import json
import math

import pytest

from adaptive_apex.testing import budget_estimator as be
from adaptive_apex.testing import t1_paper as tp

UTC = dt.timezone.utc


def _daily(prices, start=dt.date(2026, 9, 1)):
    return [((start + dt.timedelta(days=k)).isoformat(), float(p)) for k, p in enumerate(prices)]


def _rows(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _step(tmp_path, series, *, name="s", engine=tp.step_paper, start_after=None, **kw):
    return engine(tmp_path / f"{name}_state.jsonl", tmp_path / f"{name}_tel.jsonl",
                  strategy_id="S", family="buy_and_hold", instrument="X", params={},
                  series=series, cost_side=5e-4,
                  start_after=start_after or series[0][0], **kw)


def _max_step(points):
    eq = [p["equity"] for p in points]
    return max(max(b / a, a / b) for a, b in zip(eq, eq[1:]) if a > 0 and b > 0)


BASE = [1.00, 1.01, 0.99, 1.02, 1.03, 1.01, 1.04, 1.02]
BAD_AT = 6                                    # the bar served on another scale


def _bad(prices=BASE, at=BAD_AT, factor=1000.0):
    out = list(prices)
    out[at] = out[at] * factor
    return out


# ───────────────────────────────────────────── plants (RED on HEAD)

def test_a_close_1000x_its_predecessor_is_held_not_booked(tmp_path):
    s = _daily(_bad())
    r = _step(tmp_path, s)
    assert _max_step(r["equity_points"]) < be.UNMARKED_RESCALE
    assert r["equity"] < 2.0
    assert r["scale_break"]["date"] == s[BAD_AT][0]
    assert r["last_date"] == s[BAD_AT - 1][0]


def test_the_s_bg_7900_closes_are_held_at_2026_10_10(tmp_path):
    # the closes the engine stepped on, implied by equity x the entry fill 0.937352397
    s = [("2026-09-23", 0.9342), ("2026-09-24", 0.9370), ("2026-10-08", 0.91763),
         ("2026-10-09", 0.89799), ("2026-10-10", 899.0)]
    r = _step(tmp_path, s, start_after="2026-09-22")
    assert r["scale_break"]["date"] == "2026-10-10"
    assert r["scale_break"]["ratio"] == pytest.approx(899.0 / 0.89799)
    assert r["last_date"] == "2026-10-09"
    assert r["equity"] < 2.0


def test_a_corrected_print_steps_next_cycle_as_if_never_wrong(tmp_path):
    clean = _daily(BASE)
    _step(tmp_path, _daily(_bad())[:BAD_AT + 1], name="a")  # cycle 1: the bad print is the newest bar
    r = _step(tmp_path, clean, name="a")                   # cycle 2: the vendor's fix
    once = _step(tmp_path, clean, name="b")                # the twin: never wrong
    assert r["equity"] == pytest.approx(once["equity"], rel=1e-12)
    assert "scale_break" not in r
    assert _rows(tmp_path / "a_state.jsonl")[-1]["last_date"] == clean[-1][0]


def test_a_persisting_rescale_keeps_the_leg_held_and_named(tmp_path):
    s = _daily(_bad())
    r1 = _step(tmp_path, s)
    r2 = _step(tmp_path, s)
    assert r1["scale_break"] == r2["scale_break"]
    assert r2["last_date"] == s[BAD_AT - 1][0]
    rows = _rows(tmp_path / "s_state.jsonl")
    assert any("scale_break" in row for row in rows)
    assert all(row["equity"] < 2.0 for row in rows)


def test_a_decimal_shift_down_is_held_too(tmp_path):
    s = _daily(_bad(factor=1e-3))
    r = _step(tmp_path, s)
    assert r["scale_break"]["date"] == s[BAD_AT][0]
    assert r["equity"] > 0.5


def test_a_non_positive_close_is_held(tmp_path):
    p = list(BASE)
    p[BAD_AT] = 0.0
    s = _daily(p)
    r = _step(tmp_path, s)
    assert r["scale_break"]["date"] == s[BAD_AT][0]
    assert r["equity"] > 0.5


def test_the_averaged_engine_holds_the_same_bar(tmp_path):
    s = _daily(_bad())
    r = _step(tmp_path, s, engine=tp.step_paper_averaged)
    assert r["scale_break"]["date"] == s[BAD_AT][0]
    assert r["equity"] < 2.0


def _subday(prices, step_min=60):
    t0 = dt.datetime(2026, 10, 5, 0, 0, tzinfo=UTC)
    s = [((t0 + dt.timedelta(minutes=step_min * k)).strftime("%Y-%m-%d %H:%M"), float(p))
         for k, p in enumerate(prices)]
    close_at = {d: dt.datetime.strptime(d, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
                + dt.timedelta(minutes=step_min) for d, _ in s}
    return s, tp.FillDelay(60.0, "test bound", True, close_at)


@pytest.mark.parametrize("engine", [tp.step_paper, tp.step_paper_averaged])
def test_the_delayed_engines_hold_the_same_bar(tmp_path, engine):
    s, delay = _subday(_bad())
    r = _step(tmp_path, s, engine=engine, delay=delay)
    assert r["scale_break"]["date"] == s[BAD_AT][0]
    assert r["equity"] < 2.0


# ───────────────────────────────────────────── green twins

def test_twin_an_honest_series_steps_every_bar_with_no_hold(tmp_path):
    s = _daily(BASE)
    r = _step(tmp_path, s)
    assert "scale_break" not in r
    assert r["last_date"] == s[-1][0]
    # buy_and_hold: decided on bar 1, filled at bar 2's close, marked to the last
    assert r["equity"] == pytest.approx(BASE[-1] / (BASE[2] * (1 + 5e-4)), rel=1e-9)


def test_twin_a_genuine_halving_is_booked_not_held(tmp_path):
    p = list(BASE)
    p[BAD_AT] = p[BAD_AT - 1] * 0.5
    p[BAD_AT + 1] = p[BAD_AT]
    r = _step(tmp_path, _daily(p))
    assert "scale_break" not in r
    assert r["equity"] < 0.6                              # the loss stays in the path


def test_twin_the_bound_is_budget_estimators_one_owner(tmp_path, monkeypatch):
    p = list(BASE)
    p[BAD_AT] = p[BAD_AT - 1] * 3.0
    s = _daily(p)
    assert "scale_break" not in _step(tmp_path, s, name="x")
    monkeypatch.setattr(be, "UNMARKED_RESCALE", 2.0)
    r = _step(tmp_path, s, name="y")
    assert r["scale_break"]["bound"] == 2.0
    assert r["scale_break"]["date"] == s[BAD_AT][0]


def test_twin_a_break_at_or_before_the_last_processed_bar_is_not_reread(tmp_path):
    # S-BG-7900's own case today: its store is past 2026-10-10 and the window now
    # serves the corrected bar, so nothing at or before last_date is judged again
    s = _daily(_bad())
    brk, rec = tp._scale_break([d for d, _ in s], dict(s), s[-1][0])
    assert brk is None and rec is None
    brk, rec = tp._scale_break([d for d, _ in s], dict(s), s[BAD_AT - 1][0])
    assert brk == BAD_AT


def test_limit_a_bad_print_already_booked_and_still_served_holds_the_next_bar(tmp_path):
    # stated LIMIT, not a goal: a store that booked a bad print BEFORE this build,
    # whose window still serves it, is held (and named) at the bar after it,
    # because the way back is the same change of scale
    s = _daily(_bad())
    brk, rec = tp._scale_break([d for d, _ in s], dict(s), s[BAD_AT][0])
    assert brk == BAD_AT + 1 and rec["ratio"] == pytest.approx(s[BAD_AT + 1][1] / s[BAD_AT][1])


def test_a_held_leg_reads_stuck_with_its_break_not_waiting(tmp_path):
    from adaptive_apex.testing import forward_exposure as fe
    s = _daily(_bad())
    r = _step(tmp_path, s)
    status, why = fe.classify_leg_step(r, as_of=s[-1][0], asset_class="fx")
    assert status == fe.STUCK and "CL-1397" in why and s[BAD_AT][0] in why


def test_twin_an_honest_leg_still_reads_by_its_bars(tmp_path):
    from adaptive_apex.testing import forward_exposure as fe
    s = _daily(BASE)
    r = _step(tmp_path, s)
    status, _ = fe.classify_leg_step(r, as_of=s[-1][0], asset_class="fx")
    assert status in (fe.ACTIVE, fe.QUIET)
