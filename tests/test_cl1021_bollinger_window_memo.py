"""F118 / CL-1021: `r_bollinger_squeeze` reads its trailing year once per bar, and
each window's statistics once per distinct window, with the SAME positions.

The gap (research/R-CL990-1-breach-cures-four-steps.md sections 9 and 10). The
rule re-derived the band width of each of the 252 trailing bars on every bar,
each through two slices of the stepping view (`_sd` and the moving mean), so
one decision read about 2 x 252 x N elements through the view and repeated
arithmetic the previous bar had already done. `bollinger_squeeze` was 55% of
`mc_f12_station`'s cell time, and the gate is held to its budget with no
re-budget (R-CL990-1, ruled).

The mechanism: one view slice per decision, and a bounded memo of each window's
(sd, sum), keyed on the window's own VALUES (never an identity, never the
underlying series: `base_of` stays closed to its two declared caches), computed
with the identical expressions, so every position is bit for bit what the rule
gave before. The frozen copy below is the rule as it stood at 355be14d.
"""

from __future__ import annotations

import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research.stepping_view import StepView


def _frozen_sd(s, i, n):
    if i < n:
        return None
    w = [v for _, v in s[i - n + 1:i + 1]]
    m = sum(w) / len(w)
    return (sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** 0.5


def _frozen_rule(s, i, p, pos):
    """`r_bollinger_squeeze` at 355be14d, verbatim apart from `_sd`'s name."""
    n, k, pct = p["N"], p["k"], p["pct"]
    if i < n + 252:
        return 0
    sd = _frozen_sd(s, i, n)
    if sd is None:
        return 0
    ma = sum(v for _, v in s[i - n + 1:i + 1]) / n
    if ma <= 0:
        return 0
    width = 2 * k * sd / ma
    hist = []
    for j in range(i - 252, i):
        d = _frozen_sd(s, j, n)
        m2 = sum(v for _, v in s[j - n + 1:j + 1]) / n if j >= n else 0
        if d is not None and m2 > 0:
            hist.append(2 * k * d / m2)
    if len(hist) < 100:
        return 0
    hist.sort()
    squeezed = width <= hist[int(len(hist) * pct)]
    upper = ma + k * sd
    if not pos and squeezed and s[i][1] > upper:
        return 1
    if pos and s[i][1] < ma:
        return 0
    return pos


def _walk(fn, series, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(StepView(series, i), i, p, pos)
        out.append(pos)
    return out


def _series(seed, n=1400, vol=0.02, start=100.0):
    rng = random.Random(seed)
    px, out = start, []
    for d in range(n):
        px *= 1.0 + rng.gauss(0.0, vol)
        out.append((f"d{d:05d}", px))
    return out


class _Counting(StepView):
    __slots__ = ()
    read = 0

    def __getitem__(self, k):
        got = StepView.__getitem__(self, k)
        _Counting.read += len(got) if isinstance(k, slice) else 1
        return got


@pytest.mark.parametrize("seed", [1021, 7, 20261203])
def test_every_grid_member_walks_the_same_positions_as_the_frozen_rule(seed):
    series = _series(seed)
    grid, _ = rs.GRIDS["bollinger_squeeze"]
    for p in grid:
        assert _walk(rs.r_bollinger_squeeze, series, p) == _walk(_frozen_rule, series, p), p


def test_a_series_with_a_non_positive_stretch_still_matches():
    series = _series(5, n=900)
    series = series[:600] + [(d, -abs(v)) for d, v in series[600:640]] + series[640:]
    for p in rs.GRIDS["bollinger_squeeze"][0]:
        assert _walk(rs.r_bollinger_squeeze, series, p) == _walk(_frozen_rule, series, p), p


def test_one_decision_reads_the_trailing_year_once_not_once_per_bar():
    """The plant: RED on the rule before this build (about 2 x 252 x N reads)."""
    series = _series(11, n=900)
    p = {"N": 50, "k": 2.0, "pct": 0.1}
    i = 800
    _Counting.read = 0
    rs.r_bollinger_squeeze(_Counting(series, i), i, p, 0)
    assert _Counting.read <= 3 * (p["N"] + 252), _Counting.read


def test_the_window_memo_is_bounded():
    rs._BOLLINGER_WINDOW_STATS.clear()
    series = _series(3, n=2600, vol=0.03)
    for p in rs.GRIDS["bollinger_squeeze"][0]:
        _walk(rs.r_bollinger_squeeze, series, p)
    assert 0 < len(rs._BOLLINGER_WINDOW_STATS) <= rs._BOLLINGER_WINDOW_CAP
