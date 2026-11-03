"""CL-485 (F124, R-CL485-1, RULED option b, ledger addendum 1030): `r_rsi` IS
Cutler's simple-average RSI, and its docstring says so. This pins the
docstring to the arithmetic so the two cannot drift apart again.

Research `research/R-CL485-rsi-form.md`.
"""
from __future__ import annotations

import inspect
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs   # noqa: E402


def _cutler(s, i, n):
    """Cutler's RSI, written here from its definition and never from the
    shipped code: simple means of the last n gains and losses."""
    g = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(i - n + 1, i + 1)) / n
    l = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(i - n + 1, i + 1)) / n
    return 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + g / l)


def _wilder_full(s, n):
    """Full-history Wilder, for the discrimination check only."""
    out = [None] * len(s)
    ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(1, n + 1)) / n
    for j in range(n + 1, len(s)):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
        out[j] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def _rule(rsi_at, s, p):
    pos, path = 0, []
    for i in range(p["n"] + 1, len(s)):
        r = rsi_at(i)
        if not pos and r < p["lower"]:
            pos = 1
        elif pos and r > p["upper"]:
            pos = 0
        path.append(pos)
    return path


def _series(seed, n=600):
    rnd, px, out = random.Random(seed), 100.0, []
    for i in range(n):
        px *= 1 + rnd.gauss(0, 0.02)
        out.append((f"d{i:04d}", px))
    return out


def _shipped(s, p):
    pos, path = 0, []
    for i in range(p["n"] + 1, len(s)):
        pos = rs.r_rsi(s, i, p, pos)
        path.append(pos)
    return path


def test_r_rsi_decides_exactly_as_cutlers_rsi_on_every_grid_point():
    for p in rs.GRIDS["rsi_reversion"][0]:
        for seed in (1, 2, 3):
            s = _series(seed)
            assert _shipped(s, p) == _rule(lambda i: _cutler(s, i, p["n"]), s, p), p


def test_the_pin_can_tell_cutler_from_wilder():
    """A pin that both forms pass would pin nothing: at the same lines the
    two forms trade on different bars (CL-485: 22-40% of bars disagree)."""
    p = {"n": 14, "lower": 30, "upper": 70}
    differs = 0
    for seed in (1, 2, 3):
        s = _series(seed)
        w = _wilder_full(s, p["n"])
        differs += _shipped(s, p) != _rule(lambda i: w[i], s, p)
    assert differs >= 1


def test_the_docstring_names_cutler_and_strikes_the_wilder_claim():
    doc = inspect.getdoc(rs.r_rsi)
    assert "**Cutler's RSI**" in doc
    assert "R-CL485-1" in doc and "addendum 1030" in doc
    claim = "**Wilder's RSI, and the smoothing is the point.**"
    k = doc.index(claim)
    assert doc[:k].rstrip().endswith("~~"), "the Wilder claim must stand only inside its strike"


def test_rsi2_trend_keeps_wilders_form():
    src = inspect.getsource(rs.r_rsi2_trend)
    assert "_wilder_rsi(" in src
