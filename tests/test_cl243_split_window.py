"""CL-243 — the split window: a fresh split on a `.US` intraday series is read
at its seam, or held, and never served raw.

Pins `series/split_adjust.py`'s seam reading (`witness_shift_at_seam`), its
hold (`PENDING`, `_primary_waits`) and the cut in `adjust`, and the gate's
part S7 (`scripts/mc_f70_data_acts.py`). Every synthetic world is built
here, seeded. One test reads the real cache (TELWY.US, the row's own case)
and skips where the file is absent. Evidence: `research/R-CL243-split-
witness-window.md`.
"""

from __future__ import annotations

import datetime as dt
import math
import pathlib
import random
import subprocess
import sys

import pytest

from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import Record

REPO = pathlib.Path(__file__).resolve().parent.parent
BPD = 7          # bars a session in these worlds


def _world(days=120, sd=0.004, seed=11, drift_day=None, drift=0.0):
    """Intraday bars, BPD a session, the session-opening bar at 3x sd, and
    the vendor's adjusted daily witness (each day's last clean bar). With
    `drift_day`, that session drifts by `drift` in log from open to close."""
    rng = random.Random(seed)
    d0, lp = dt.date(2021, 1, 4), math.log(80.0)
    dates, px = [], []
    for day in range(days):
        for h in range(BPD):
            lp += rng.gauss(0, sd * (3.0 if h == 0 else 1.0))
            if drift_day is not None and day == drift_day and h > 0:
                lp += drift / (BPD - 1)
            dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
            px.append(math.exp(lp))
    wit = {}
    for d, p in zip(dates, px):
        wit[d[:10]] = p
    return dates, px, wit


def _raw(px, e, ratio):
    return [p * ratio if i < e else p for i, p in enumerate(px)]


def _rec(dates, e, ratio):
    return Record("PLANT.US", dates[e][:10], "2026-10-14", 1.0 / ratio,
                  "split", "test", "B")


def _asof(dates, px, wit, e, n, lag=0):
    """The series as of n sessions at or after bar e, the witness lag
    sessions behind it."""
    cut = e + n * BPD
    days = sorted({d[:10] for d in dates})
    k = days.index(dates[e][:10])
    wend = days[k + n - 1 - lag] if n - 1 - lag >= 0 else days[k - 1]
    return (list(zip(dates[:cut], px[:cut])),
            {d: v for d, v in wit.items() if d <= wend})


E = 80 * BPD     # the event: the opening bar of session 80


# ---------------------------------------------------------------- the gap

def test_the_primary_witness_cannot_read_a_split_in_its_first_four_sessions():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    for n in range(1, 5):
        s, w = _asof(dates, raw, wit, E, n)
        assert sa.witness_shift([d for d, _ in s], [p for _, p in s], w,
                                dates[E][:10]) is None
    s, w = _asof(dates, raw, wit, E, 5)
    assert sa.witness_shift([d for d, _ in s], [p for _, p in s], w,
                            dates[E][:10]) is not None


# ------------------------------------------------------- the seam reading

@pytest.mark.parametrize("ratio", [0.5, 1.25, 2.0, 5.0, 10.0])
def test_the_seam_reading_applies_a_split_from_its_first_session_exactly(ratio):
    dates, clean, wit = _world()
    s, w = _asof(dates, _raw(clean, E, ratio), wit, E, 1)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)
    r = a.readings[0]
    assert (r.verdict, r.by, r.bar) == (sa.APPLIED, sa.BY_WITNESS_SEAM, dates[E])
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_a_stale_pre_split_last_bar_cannot_make_a_raw_split_read_adjusted():
    """VWDRY.US 2021-05-07: the event day's LAST bar carries the day before's
    price. A per-day last-bar reading reads exactly that bar; the bar median
    outvotes it."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    raw[E + BPD - 1] = raw[E - 1]
    s, w = _asof(dates, raw, wit, E, 1)
    r = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w).readings[0]
    assert r.verdict == sa.APPLIED and r.bar == dates[E]


def test_an_early_post_split_print_is_read_at_its_own_bar():
    """SMERY.US 2026-06-22 20:00: the post-split price prints on the previous
    session's last bar. The seam is that bar; no window straddles it."""
    dates, clean, wit = _world()
    raw = _raw(clean, E - 1, 2.0)
    s, w = _asof(dates, raw, wit, E, 1)
    r = sa.adjust("PLANT.US", s, [_rec(dates, E, 2.0)], witness=w).readings[0]
    assert (r.verdict, r.bar) == (sa.APPLIED, dates[E - 1])


def test_the_seam_reading_is_never_consulted_where_the_primary_reads(monkeypatch):
    dates, clean, wit = _world()
    def refuse(*a, **k):
        raise AssertionError("the seam reading was consulted")
    monkeypatch.setattr(sa, "witness_shift_at_seam", refuse)
    for ratio, state in ((5.0, "RAW"), (5.0, "ADJ")):
        px = _raw(clean, E, ratio) if state == "RAW" else list(clean)
        s, w = _asof(dates, px, wit, E, 8)
        sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)


def test_the_seam_reading_needs_three_bars_each_side():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    shift, nb, na = sa.witness_shift_at_seam(dates[:E + 2], raw[:E + 2], wit, E)
    assert na == 2 and sa.SEAM_MIN_BARS == 3
    assert abs(shift - math.log(1 / 5.0)) < 0.1


# ---------------------------------------------------------------- the hold

def test_a_split_the_witness_cannot_read_yet_is_held_and_the_series_cut_before_it():
    """A 1.25 split is under the noise floor (log 1.5), so on HEAD the noise
    rule reads it UNDISCRIMINATED and serves it raw."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 1.25)
    s, w = _asof(dates, raw, wit, E, 2, lag=2)        # the witness ends before the split
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.25)], witness=w)
    assert a.readings[0].verdict == sa.PENDING and a.held == 1
    assert [d for d, _ in a.series] == dates[:E]       # nothing at or after the bar
    assert all(p == q for (_, p), q in zip(a.series, raw))


def test_a_split_the_noise_rule_applies_is_never_held():
    """The hold replaces only a verdict that would serve the jump raw; a
    record the noise rule APPLIES stays applied, as on HEAD."""
    dates, clean, wit = _world()
    s, w = _asof(dates, _raw(clean, E, 5.0), wit, E, 2, lag=2)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w)
    assert (a.readings[0].verdict, a.readings[0].by) == (sa.APPLIED, sa.BY_NOISE)
    assert len(a.series) == len(s)


def test_an_inconclusive_seam_reading_is_held_not_served_raw():
    """Design C's failure, kept as a regression: the first post-split session
    drifts ~10% open to close, so a one-session median against its close
    reads a 1.25 split outside tolerance. C served it raw; the hold holds."""
    dates, clean, wit = _world(drift_day=80, drift=0.10)
    raw = _raw(clean, E, 1.25)
    s, w = _asof(dates, raw, wit, E, 1)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.25)], witness=w)
    r = a.readings[0]
    assert r.verdict in (sa.APPLIED, sa.PENDING)
    if r.verdict == sa.PENDING:
        assert len(a.series) <= E
    else:
        assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_the_hold_releases_once_the_primary_witness_reads():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    for n in range(1, 9):
        s, w = _asof(dates, raw, wit, E, n, lag=2)
        r = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w).readings[0]
        need = sa.WITNESS_GAP + 3
        if n - 2 >= need:
            assert r.verdict == sa.APPLIED and r.by == sa.BY_WITNESS
        else:
            assert r.verdict in (sa.APPLIED, sa.PENDING)


def test_an_adjusted_series_is_never_applied_or_changed_and_held_only_while_the_primary_waits():
    dates, clean, wit = _world()
    need = sa.WITNESS_GAP + 3
    for ratio in (0.5, 1.25, 5.0):
        for n in range(1, 8):
            for lag in (0, 1, 2):
                s, w = _asof(dates, clean, wit, E, n, lag)
                a = sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)
                r = a.readings[0]
                assert r.verdict != sa.APPLIED
                assert a.series == s[:len(a.series)]
                if r.verdict == sa.PENDING:
                    assert n - lag < need


def test_no_hold_off_the_witness_path():
    """No witness (non-US daily), or a factor under the witness floor: the
    noise rule decides as on HEAD and nothing is held."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 1.05)                         # |log| < WITNESS_MIN_LOG
    s, w = _asof(dates, raw, wit, E, 1, lag=2)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 1.05)],
                     witness=w).readings[0].verdict != sa.PENDING
    s, _ = _asof(dates, _raw(clean, E, 5.0), wit, E, 1)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)],
                     witness=None).readings[0].verdict != sa.PENDING


def test_a_hold_must_end_by_itself():
    """`_primary_waits` is False where the primary's BEFORE side is short -
    it may never read, so nothing waits on it."""
    dates, clean, wit = _world(days=84)
    early = 2 * BPD
    s, w = _asof(dates, _raw(clean, early, 5.0), wit, early, 1)
    assert not sa._primary_waits([d for d, _ in s], [p for _, p in s], w,
                                 dates[early][:10])


def test_the_verdict_and_reading_names_are_declared():
    assert sa.PENDING in sa.RECORD_VERDICTS
    assert sa.DECIDED_BY == (sa.BY_NOISE, sa.BY_WITNESS, sa.BY_WITNESS_SEAM)


# ------------------------------------------------- the row's own real case

def test_telwy_5_to_1_is_never_served_raw_in_its_window():
    """TELWY.US 5:1 on 2026-10-07 - CL-243's own measurement read NOT_THE_
    RATIO and a raw log jump of -1.65. As of each of its first sessions, the
    witness 0-2 sessions behind: applied, or held - never raw."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as srec
    p = md.CACHE / "TELWY_US_1h.csv"
    if not p.exists() or not srec.records_for("TELWY.US")[1]:
        pytest.skip("TELWY.US is not cached on this machine")
    s = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                         for r in rows if r.get("value")])
    recs = [r for r in srec.records_for("TELWY.US")[1]
            if r.effective_date == "2026-10-07"]
    wit = srec.adjusted_daily_witness("TELWY.US", s) or {}
    days = sorted({d[:10] for d, _ in s})
    after = [d for d in days if d >= "2026-10-07"]
    prior = [d for d in days if d < "2026-10-07"]
    if not recs or not after or not prior:
        pytest.skip("the record is not inside the cached span")
    for n in range(1, min(5, len(after)) + 1):
        for lag in (0, 1, 2):
            wend = after[n - 1 - lag] if n - 1 - lag >= 0 else prior[-1]
            ss = [(d, v) for d, v in s if d[:10] <= after[n - 1]]
            a = sa.adjust("TELWY.US", ss, recs,
                          witness={d: v for d, v in wit.items() if d <= wend})
            v = a.readings[0].verdict
            assert v in (sa.APPLIED, sa.PENDING), (n, lag, v)
            served = [x for _, x in a.series]
            assert max(abs(math.log(served[j] / served[j - 1]))
                       for j in range(1, len(served))) < 1.0


# ---------------------------------------------------------------- the gate

def _gate(*args):
    return subprocess.run([sys.executable, str(REPO / "scripts" / "mc_f70_data_acts.py"),
                           "--seed", "20261013", *args],
                          capture_output=True, text=True, cwd=REPO, timeout=600)


def test_the_window_gate_is_green_and_its_twin_plant_red():
    ok = _gate()
    assert ok.returncode == 0 and "VERDICT GREEN" in ok.stdout and "'S7': True" in ok.stdout
    red = _gate("--plant", "no_hold")
    assert red.returncode == 1 and "'S7': False" in red.stdout
