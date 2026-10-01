"""F47: the reliability mark must name the clause that ACTUALLY fired, and
a collapsed dispersion estimate is not a plausibility judgement.

What was measured on 2026-10-01 (ledger addendum 484), and why each pin
exists:

* **S-BG-0238's basis blamed the bars and that was FALSE.** 54 of 9,234
  bars dropped — 0.58%, well inside the 2% bar — with the NET CEILING the
  only clause that fired. The identical AMD.US series carries S-BG-0239,
  marked RELIABLE. The row that sent this work ("the three unreliable
  series are unreliable for a reason — a mis-scaled or glitchy vendor
  series") took its premise from that string.
* **MXNZAR.FOREX is STALE, not glitchy.** 90.9% of its log returns are
  exactly zero and only 3.0% of 9,561 bars carry a distinct price, so the
  MAD is exactly 0, an `or 1e-9` floor manufactured a +/-8e-9 band, and the
  guard flagged every bar that moved — 866 flagged against 866 non-zero
  returns, exactly.
* **Excision drops the ROW, not the MOVE.** AMD.US's total log return is
  4.713600 raw and 4.713600 cleaned — bit-identical, 54 rows fewer. The
  old comment claimed the move was excised and `measure`'s docstring
  claimed it stopped a bad bar compounding "net into millions of percent";
  S-BG-7903's net was 1,054,917% measured AFTER cleaning.
* **The ceiling is span-dependent.** 100,000% cumulative over 36.4 years
  is 19.9%/yr; over 5 years it would need 298%/yr. It flags long honest
  histories. Re-expressing it on CAGR would publish nine gated figures and
  is an operator decision — SURFACED, not taken.
"""

import math

import pytest

import scripts.measure_strategy_metrics as M


def _stale(n=400):
    """A vendor series that repeats: >50% of returns exactly zero, so the
    MAD is exactly zero and no band exists. MXNZAR.FOREX's shape."""
    out, p = [], 10.0
    for i in range(n):
        if i % 11 == 0 and i:
            p *= 1.01
        out.append((f"d{i:04d}", p))
    return out


def _steady_growth(n=4200, steps=(0.002, 0.0015, 0.0025)):
    """Varying returns (so the MAD is positive and nothing is dropped) with
    enough drift that the cumulative net clears the ceiling."""
    out, p = [], 1.0
    for i in range(n):
        p *= 1.0 + steps[i % len(steps)]
        out.append((f"d{i:04d}", p))
    return out


def _walk(n=600, seed=11):
    out, p, x = [], 100.0, seed
    for i in range(n):
        x = (x * 1103515245 + 12345) % 2147483648
        p *= 1.0 + ((x % 2001) - 1000) / 40000.0
        out.append((f"d{i:04d}", p))
    return out


def _total_lr(s):
    return math.log(s[-1][1] / s[0][1])


# ---- PIN 1: a collapsed dispersion estimate is DECLARED -----------------

def test_a_stale_series_has_no_dispersion_and_is_not_cleaned():
    s = _stale()
    d = M._dispersion(s)
    assert d["mad"] == 0.0
    assert d["degenerate"] is True
    assert d["zero_share"] > 0.5
    assert d["distinct_share"] < 0.2

    # the guard must NOT excise every bar that moved
    clean, dropped = M._clean_series(s)
    assert dropped == 0
    assert len(clean) == len(s)

    # and the mark says what it is, naming staleness and NOT glitchiness
    m = M.measure("buy_and_hold", {}, s, 0.0, 252)
    assert m["net_reliable"] is False
    b = m["net_basis"]
    assert "NO PLAUSIBILITY JUDGEMENT IS POSSIBLE" in b
    assert "exactly 0" in b and "zero-width" in b
    assert "STALE" in b
    assert "not mis-scaled and not glitchy" in b


def test_without_the_declaration_the_guard_would_flag_every_moving_bar():
    """The control that makes the pin above a measurement: on a stale
    series the band is zero-width, so the OLD floored bound flags exactly
    the bars that moved — all of them, and nothing else."""
    s = _stale()
    lrs = [math.log(s[i][1] / s[i - 1][1]) for i in range(1, len(s))]
    srt = sorted(lrs)
    med = srt[len(srt) // 2]
    mad = sorted(abs(x - med) for x in lrs)[len(lrs) // 2] or 1e-9
    bound = M._MAD_K * mad
    flagged = [x for x in lrs if abs(x - med) > bound]
    moved = [x for x in lrs if x != 0.0]
    assert len(flagged) == len(moved) > 0     # exactly the moving bars
    assert mad == 1e-9                        # the floor, not a measurement


# ---- PIN 2: the basis names the clause that FIRED -----------------------

def test_a_clean_series_over_the_ceiling_is_not_called_glitchy():
    """S-BG-0238's defect: the bars passed and the string blamed them."""
    s = _steady_growth()
    clean, dropped = M._clean_series(s)
    assert dropped / len(s) <= M.DROP_RATE_BAR      # the bars PASS
    m = M.measure("buy_and_hold", {}, s, 0.0, 252)
    assert abs(m["net"]) > M.NET_CEILING_PCT        # the ceiling fires
    assert m["net_reliable"] is False
    b = m["net_basis"]
    assert "ceiling" in b
    assert "mis-scaled" not in b and "glitchy" not in b
    assert "bars beyond" not in b                  # no false bar blame
    # and the span-dependence travels with the clause
    assert "SPAN-DEPENDENT" in b and "%/yr" in b


def test_the_drop_rate_clause_still_names_itself():
    s = _walk()
    # plant enough out-of-band bars to clear the 2% bar
    bad = [list(x) for x in s]
    for i in range(10, 10 + int(len(s) * 0.05)):
        bad[i][1] = bad[i][1] * (3.0 if i % 2 else 0.4)
    bad = [tuple(x) for x in bad]
    _, dropped = M._clean_series(bad)
    assert dropped / len(bad) > M.DROP_RATE_BAR
    m = M.measure("buy_and_hold", {}, bad, 0.0, 252)
    assert m["net_reliable"] is False
    assert "bars beyond" in m["net_basis"]
    assert f"bar {M.DROP_RATE_BAR*100:g}%" in m["net_basis"]


def test_a_clean_in_band_series_stays_reliable_and_says_so():
    s = _walk()
    m = M.measure("buy_and_hold", {}, s, 0.0, 252)
    assert m["net_reliable"] is True
    assert "UNRELIABLE" not in m["net_basis"]
    assert "adjusted-close replay" in m["net_basis"]


# ---- PIN 3: excision drops the ROW, not the MOVE ------------------------

def test_dropping_a_bar_preserves_the_price_path():
    """The claim the module now makes about itself, asserted directly. If a
    future change made excision remove the move, this fails and the
    docstring must change with it."""
    s = _walk()
    bad = [list(x) for x in s]
    bad[300][1] = bad[300][1] * 20.0        # one absurd bar
    bad = [tuple(x) for x in bad]
    clean, dropped = M._clean_series(bad)
    assert dropped >= 1                      # it IS flagged
    assert len(clean) == len(bad) - dropped  # rows went
    # ...and the cumulative path is unchanged, to floating-point equality
    assert _total_lr(clean) == pytest.approx(_total_lr(bad), rel=1e-12)


def test_clean_series_still_returns_two_values():
    """Three other callers unpack a 2-tuple (mc_net_metric, test_held_book);
    the dispersion is a separate read so their arity is untouched."""
    out = M._clean_series(_walk())
    assert isinstance(out, tuple) and len(out) == 2


# ---- the constants carry their provenance ------------------------------

def test_the_two_bars_are_named_with_their_basis():
    assert M.DROP_RATE_BAR == 0.02
    assert M.NET_CEILING_PCT == 100_000.0
    # the span-dependence is recorded where the value lives
    import inspect
    src = inspect.getsource(M)
    assert "SPAN-DEPENDENT" in src
    # the measured illustration: the ceiling over a long span is ordinary
    for yrs, want in ((36.4, 20.0), (5.0, 298.0)):
        implied = (((1.0 + M.NET_CEILING_PCT / 100.0) ** (1 / yrs)) - 1) * 100
        assert implied == pytest.approx(want, abs=1.0)
