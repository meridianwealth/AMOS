"""`G20 CP-FX-JUDGE`, the estimator half (2026-10-03): Roll's figure is
published only where Roll's own identifying assumption is testable and holds.

The MC gate is `scripts/mc_roll_identification.py`, which carries the planted
worlds, the refutation of the two competing conventions and the calibration
against the live fx moments. These are the PINS — the properties a reader of
`spread_estimate.roll_identification` is entitled to rely on.

Nothing here changes `test_cost_registry_us_equity.py`'s
`test_roll_recovers_a_planted_spread_at_intraday_frequency_and_reads_zero_without_bounce`,
which still passes: `roll_spread_bps` keeps its zero-floor convention and its
existing callers. This build adds the identified variant beside it (R3 —
nothing about the check is changed to accommodate the build).
"""
from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.execution import spread_estimate as se


# --------------------------------------------------------------------- worlds

def _bounce_world(s, v, n=20000, seed=3):
    """The SAME world shape `test_cost_registry_us_equity.py` plants, so the
    two checks share an oracle convention rather than inventing a second one.
    Returns closes whose true FULL spread is `s` as a fraction of price."""
    rng = random.Random(seed)
    m, out = 100.0, []
    for _ in range(n):
        m *= 1 + rng.gauss(0, v)
        out.append(m * (1 + (s / 2 if rng.random() < 0.5 else -s / 2)))
    return out


def _momentum_world(phi=0.5, n=5000, seed=5, v=0.001):
    """Strong momentum, NO spread — the existing check's second world."""
    rng = random.Random(seed)
    m, out, r = 100.0, [], 0.0
    for _ in range(n):
        r = phi * r + rng.gauss(0, v)
        m *= 1 + r
        out.append(m)
    return out


def _spread_plus_momentum(s=0.0002, phi=0.25, n=20000, seed=11, v=0.0005):
    """THE CELL NEITHER EXISTING CHECK PLANTS: a real spread AND serial
    dependence in the efficient price. Roll slides toward zero here and the
    zero-floor publishes 0.0 against a POSITIVE truth."""
    rng = random.Random(seed)
    m, out, r = 100.0, [], 0.0
    for _ in range(n):
        r = phi * r + rng.gauss(0, v)
        m *= 1 + r
        out.append(m * (1 + (s / 2 if rng.random() < 0.5 else -s / 2)))
    return out


# ----------------------------------------------------------------- the pins

def test_a_clean_bounce_world_is_identified_and_recovers_its_planted_spread():
    for s in (0.0002, 0.0010, 0.0020):
        ident = se.roll_identification(_bounce_world(s, 0.0005))
        assert ident.verdict == se.ROLL_IDENTIFIED
        assert ident.identified is True
        assert ident.spread_bps == pytest.approx(s * 1e4, abs=0.4)
        # and the identified variant agrees with the raw estimator here,
        # because here the raw estimator is right
        raw, _ = se.roll_spread_bps(_bounke := _bounce_world(s, 0.0005))
        assert ident.spread_bps == pytest.approx(raw, abs=1e-9)


def test_momentum_with_no_spread_is_CONTRADICTED_and_publishes_no_number():
    """The existing check pins `roll_spread_bps` reading 0.0 here, and that
    is correct for a world whose true spread IS zero. What this pins is that
    the identified variant says WHY rather than handing back a 0.0 a caller
    could charge: Roll's assumption is refuted, not satisfied-with-answer-zero.
    """
    mom = _momentum_world()
    assert se.roll_spread_bps(mom)[0] == 0.0          # unchanged, still true
    ident = se.roll_identification(mom)
    assert ident.verdict == se.ROLL_CONTRADICTED
    assert ident.spread_bps is None
    assert ident.se_covers is None
    assert "serial dependence" in ident.reason
    assert ident.rho1 > 0


def test_the_untested_cell_a_spread_AND_momentum_publishes_no_number():
    """A POSITIVE planted spread that Roll cannot see. The zero-floor hands
    back 0.0 — a cost of nothing for an instrument that costs something —
    and this build declares instead."""
    cl = _spread_plus_momentum(s=0.0002, phi=0.25)
    assert se.roll_spread_bps(cl)[0] == 0.0           # the catastrophic 0.0
    ident = se.roll_identification(cl)
    assert ident.verdict != se.ROLL_IDENTIFIED
    assert ident.spread_bps is None
    with pytest.raises(se.RollNotIdentified) as ei:
        se.roll_spread_bps_identified(cl)
    assert ei.value.identification.verdict == ident.verdict


def test_no_verdict_but_IDENTIFIED_ever_carries_a_number():
    """I1, as a pin. Every verdict is a declared member and only one of the
    three may carry a figure — including never carrying 0.0."""
    worlds = [_bounce_world(0.0010, 0.0005), _momentum_world(),
              _spread_plus_momentum(), _bounce_world(0.00002, 0.0020, seed=9)]
    seen = set()
    for cl in worlds:
        i = se.roll_identification(cl)
        assert i.verdict in se.ROLL_VERDICTS
        seen.add(i.verdict)
        if i.verdict == se.ROLL_IDENTIFIED:
            assert isinstance(i.spread_bps, float) and i.spread_bps > 0
            assert i.se_covers in (True, False)
        else:
            assert i.spread_bps is None
            assert i.spread_se_bps is None
            assert i.se_covers is None
    assert se.ROLL_IDENTIFIED in seen and len(seen) >= 2


def test_the_standard_error_is_robust_and_not_bartletts():
    """The SE choice is load-bearing, not decoration: on a clustered world
    the robust SE is materially LARGER than the iid one, and the gate measures
    that the iid SE inflates false identification from 5.0% to 12.8%."""
    rng = random.Random(17)
    m, out, logv = 100.0, [], math.log(0.0005)
    for _ in range(20000):                      # volatility-clustered, no spread
        logv = math.log(0.0005) + 0.92 * (logv - math.log(0.0005)) \
            + rng.gauss(0, 0.18)
        m *= 1 + rng.gauss(0, math.exp(logv))
        out.append(m)
    ident = se.roll_identification(out)
    lp = [math.log(x) for x in out]
    d = [lp[i + 1] - lp[i] for i in range(len(lp) - 1)]
    mean_d = sum(d) / len(d)
    var_d = sum((v - mean_d) ** 2 for v in d) / (len(d) - 1)
    bartlett_se = var_d / math.sqrt(len(d))
    assert ident.se > bartlett_se, (
        f"robust SE {ident.se:.3e} must exceed the iid SE {bartlett_se:.3e} "
        "on a clustered world — if it does not, the worlds are homoskedastic "
        "and this pin cannot tell the two apart")


def test_se_covers_is_exactly_the_measured_z_threshold():
    """I6. `spread_se_bps / spread_bps` is exactly 1/(2|z|), so the band's
    coverage is a function of z alone — which is what makes the threshold
    tabulatable. Both sides of it are exercised."""
    assert se.DELTA_SE_MIN_ABS_Z == 3.0
    strong = se.roll_identification(_bounce_world(0.0020, 0.0005))
    assert strong.identified and abs(strong.z) >= se.DELTA_SE_MIN_ABS_Z
    assert strong.se_covers is True
    # the claim is APPROXIMATELY a 90% interval — measured 86-89%, not 90.
    # A pin that asserted "covers" would be pinning a claim the measurement
    # refused on its second run.
    assert "approximately a 90% interval" in strong.reason
    assert "86-89% coverage" in strong.reason
    assert strong.spread_se_bps / strong.spread_bps == pytest.approx(
        1.0 / (2 * abs(strong.z)), rel=1e-9)

    # a marginal identification: a tiny spread on a noisy world
    marginal = None
    for seed in range(400):
        i = se.roll_identification(_bounce_world(0.00004, 0.0012, n=6000,
                                                 seed=seed))
        if i.identified and abs(i.z) < se.DELTA_SE_MIN_ABS_Z:
            marginal = i
            break
    assert marginal is not None, "no marginal identification found to pin"
    assert marginal.se_covers is False
    assert "THE BAND UNDERSTATES" in marginal.reason
    assert "78-80% coverage" in marginal.reason


def test_every_identified_figure_declares_the_serial_dependence_gap():
    """The grade-B finding is carried on the figure itself, not left in a
    docstring: where the efficient price has positive serial dependence the
    figure understates, and the fx majors carry intraday momentum."""
    i = se.roll_identification(_bounce_world(0.0010, 0.0005))
    assert i.identified
    assert "UNDERSTATES" in i.reason
    assert "serial dependence" in i.reason


def test_a_degenerate_series_declares_the_collapse_of_its_own_test():
    """A constant price gives every cross-product the same value, so the SE
    is exactly zero. That is the TEST collapsing, and it is declared rather
    than dividing by zero or reading as an identification."""
    i = se.roll_identification([100.0] * 500)
    assert i.verdict == se.ROLL_UNIDENTIFIED
    assert i.spread_bps is None
    assert "degenerate" in i.reason.lower() or "identical" in i.reason.lower()


def test_it_refuses_a_misused_alpha_and_too_few_closes():
    good = _bounce_world(0.0010, 0.0005, n=100)
    for bad_alpha in (0.0, 0.5, 0.9, -0.1):
        with pytest.raises(se.SpreadEstimateMisuse):
            se.roll_identification(good, alpha=bad_alpha)
    with pytest.raises(se.SpreadEstimateMisuse):
        se.roll_identification([1.0, 2.0, 3.0])
    with pytest.raises(se.SpreadEstimateMisuse):
        se.roll_identification([1.0, -2.0, 3.0, 4.0])


def test_the_identification_is_pure_and_threads_no_clock():
    cl = _bounce_world(0.0010, 0.0005)
    a, b = se.roll_identification(cl), se.roll_identification(cl)
    assert (a.verdict, a.spread_bps, a.z, a.se_covers) == \
           (b.verdict, b.spread_bps, b.z, b.se_covers)
    # Scan the CODE, not the prose. An earlier spelling of this pin matched
    # bare words and failed on the phrase "a random-walk efficient price" in
    # the function's own docstring — a check that cannot tell a call from a
    # comment reports the wrong thing either way.
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(se.roll_identification))
    calls = {ast.unparse(n.func) for n in ast.walk(tree)
             if isinstance(n, ast.Call)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for forbidden in ("datetime", "time", "date", "random"):
        assert forbidden not in names, (
            f"{forbidden!r} is referenced in roll_identification — a decision "
            "path may not read the wall clock or an unseeded source")
    for c in calls:
        assert not any(c.startswith(p) for p in
                       ("datetime", "time.", "date.", "random.")), c


def test_the_live_fx_universe_discriminates_on_real_series():
    """The mechanism, against the estate's own cache — asserted as INVARIANTS
    and deliberately NOT as the dated 21/7 split.

    **An earlier spelling asserted the split and the exact five pairs, and it
    broke within the hour.** A vendor fetcher refreshed the caches (EURUSD's
    newest bar moved from 2026-10-02 01:55 to 21:25) and AUDUSD crossed from
    UNIDENTIFIED to IDENTIFIED — it read z = -1.64 against a critical value
    of -1.645, five thousandths from the boundary, so a few hours of fresh
    bars decided it. That is the knife-edge case this build exists to flag,
    not a defect; but a pin on a dated measurement against a store a daemon
    refreshes is a trap for the next session. The dated split lives in
    `MILESTONE_LEDGER.md` addendum 537, which is the right place for a
    measurement.

    What is asserted here holds whenever the cache is refreshed:
      * the mechanism DISCRIMINATES — it neither identifies everything nor
        refuses everything, which a vacuous pass would;
      * a positive gamma1 can NEVER be identified (an exact invariant, not a
        measurement);
      * no identified figure is zero, and each carries a coverage verdict;
      * no un-identified pair carries a figure at all.

    SKIPPED where the cache is absent, and it requires all 28 series or it
    skips, so it cannot pass on a partial read.
    """
    import csv
    import datetime as dt
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "data" / "cache"
    pairs = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "NZDUSD",
             "USDCAD", "EURGBP", "USDSGD", "USDZAR", "EURJPY", "GBPJPY",
             "EURCHF", "AUDJPY", "CADJPY", "CHFJPY", "EURAUD", "EURCAD",
             "EURNZD", "GBPAUD", "GBPCAD", "GBPCHF", "AUDCAD", "AUDNZD",
             "NZDJPY", "USDSEK", "USDNOK", "USDMXN"]
    paths = [root / f"{p}_FOREX_15m.csv" for p in pairs]
    if not all(q.exists() for q in paths):
        pytest.skip("the fx 15m cache is not present on this machine")
    end = dt.date(2026, 10, 2)
    start = end.replace(year=end.year - 1).isoformat()
    verdicts = {}
    for p, q in zip(pairs, paths):
        closes = []
        with open(q, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if start <= row["date"][:10] <= end.isoformat():
                    try:
                        v = float(row["value"])
                    except (KeyError, ValueError):
                        continue
                    if v > 0:
                        closes.append(v)
        if len(closes) < 1000:
            pytest.skip(f"{p}: the cached window is too short to judge")
        verdicts[p] = se.roll_identification(closes)

    unident = {p for p, i in verdicts.items() if not i.identified}
    ident = {p for p, i in verdicts.items() if i.identified}

    # IT DISCRIMINATES. A mechanism that identified all 28 would be the
    # shipped behaviour it replaces; one that refused all 28 would be useless.
    assert len(unident) >= 3, sorted(unident)
    assert len(ident) >= 12, sorted(ident)
    assert len(ident) + len(unident) == len(verdicts) == 28

    # AN EXACT INVARIANT, not a measurement: a non-negative gamma1 cannot be
    # identified, because Roll's figure is 2*sqrt(-gamma1) and there is no
    # real root. Every pair the shipped estimator would have published as 0.0
    # is in here by construction.
    for p, i in verdicts.items():
        if i.gamma1 >= 0:
            assert not i.identified, (p, i.gamma1)
            assert i.verdict in (se.ROLL_UNIDENTIFIED, se.ROLL_CONTRADICTED)

    # and the shape of what is published
    for p, i in verdicts.items():
        if i.identified:
            assert i.spread_bps > 0.0, p
            assert i.se_covers in (True, False), p
            assert i.spread_se_bps is not None, p
        else:
            assert i.spread_bps is None, p
            assert i.spread_se_bps is None, p
            assert i.se_covers is None, p
