"""CL-1549 — `misplaced_prints`' stale-repeat identity deletes REAL bars after a
small-factor application on a tick grid.

A stale print is "the last trade reported again" (the rule's own docstring;
VWDRY.US 2021-05-07 19:30 repeats the day before's last print). The identity
matched ANY raw pre-split price of the two sessions before the placed bar, so
on a tick grid, where a 2-4% factor leaves the post-split level beside the
pre-split one, an ordinary print that revisits a mid-session pre-split price
was deleted (live: 068270.KO 1h 3 bars, 15m 11; CNQ.TO 15m 4; all mid-session
matches). Evidence: `research/R-CL1549-misplaced-prints-real-bars.md`.

Every world is built here; nothing reads the live cache.
"""

from __future__ import annotations

import math

from adaptive_apex.series import split_adjust as sa

BPD = 7
F = 0.96                        # a 068270.KO-sized factor (0.9615)
E = math.log(F)


def _dates(sessions=30):
    return [f"2025-06-{1 + k // BPD:02d} {13 + k % BPD:02d}:30"
            for k in range(sessions * BPD)]


def _world():
    """A quiet walk on a 0.01 grid: pre-split raw prints near 100.00, the
    post-split session near 96, already ADJUSTED before `bj` (the pre-split
    bars carry the factor) as `misplaced_prints` receives it."""
    dates = _dates()
    bj = 20 * BPD
    raw = []
    for k in range(len(dates)):
        if k < bj:
            raw.append(round(100.0 + 0.10 * ((k * 7) % 5) - 0.2, 2))   # 99.80 .. 100.20
        else:
            raw.append(round(96.0 + 0.05 * ((k * 3) % 4), 2))          # 96.00 .. 96.15
    raw[bj - 1] = 100.33                # the LAST pre-split print, unlike any other
    return dates, raw, bj


def _adjusted(raw, bj):
    return [p * F if i < bj else p for i, p in enumerate(raw)]


def test_a_real_print_revisiting_a_mid_session_pre_split_price_is_kept():
    """RED on HEAD. The post-split session rallies 4% to 100.10, a price the
    session before printed mid-session (not its last trade). That is the
    market on a tick grid, not a stale repeat: no bar may be deleted."""
    dates, raw, bj = _world()
    mid = next(k for k in range(bj - 2 * BPD, bj - 1) if raw[k] == 100.0)
    j = bj + BPD - 2
    raw[j - 2], raw[j - 1], raw[j] = 97.5, 98.9, raw[mid]
    px = _adjusted(raw, bj)
    assert sa.misplaced_prints(dates, px, bj, E) == []


def test_the_last_pre_split_print_reported_again_is_still_deleted():
    """GREEN twin, VWDRY.US's shape on the same grid and factor: the session's
    last bar repeats the last pre-split trade (100.33) exactly. Deleted."""
    dates, raw, bj = _world()
    j = bj + BPD - 1
    raw[j] = raw[bj - 1]
    px = _adjusted(raw, bj)
    assert sa.misplaced_prints(dates, px, bj, E) == [j]


def test_a_round_trip_after_the_placed_bar_that_is_no_pre_split_print_is_kept():
    """RED on HEAD (the closed-round-trip half, G3). After the placed bar a
    two-bar excursion by the split's size and back, at no price the series
    printed before the split: nothing stale exists to delete. HEAD took it
    whenever the split stood 8 robust deviations of the run's first bar,
    and on fat tails that estimate runs low (seed 20270303: 0.0117 against a
    true 0.02) - so real bars went. After `bj` only the identity deletes."""
    rng = __import__("random").Random(5)
    dates = _dates()
    bj = 20 * BPD
    e = math.log(1 / 1.1)
    px = [100.0 * math.exp(rng.gauss(0, 0.002)) for _ in dates]
    j = bj + BPD + 2
    px[j] = px[j - 1] * 1.1
    px[j + 1] = px[j] * 1.0005
    assert sa.misplaced_prints(dates, px, bj, e) == []


def test_a_closed_round_trip_before_the_placed_bar_is_still_deleted():
    """GREEN twin: the same excursion BEFORE the placed bar is a post-split
    print the scaling took down (a split placed one session late) - still
    deleted, as CL-243's rule 2 does."""
    rng = __import__("random").Random(5)
    dates = _dates()
    bj = 20 * BPD
    e = math.log(1 / 1.1)
    px = [100.0 * math.exp(rng.gauss(0, 0.002)) for _ in dates]
    px[bj - 3] = px[bj - 4] * math.exp(e)
    px[bj - 2] = px[bj - 3]
    assert sa.misplaced_prints(dates, px, bj, e) == [bj - 3, bj - 2]
