"""F13 / CL-1143 and CL-1144 (session A10): plants written BEFORE the fix.

CL-1143: the tester's near-duplicate surfacing keyed (family, instrument), a
key `intake.verify` already parks on (addendum 141), so it could not fire; a
cross-family copy of one exposure (DPLM.LSE buy_and_hold vs ma_crossover, paper
r 0.9946 on 29 shared days) went unsurfaced. The mechanism surfaces SAME
EXPOSURE from behaviour (paper returns) and from the instrument label.

CL-1144: rho-bar was the mean of whichever pairs cleared MIN_OVERLAP (15 of
1,176 on 2026-12-10) and `universe_state.assess` multiplied it over every
member. The mechanism carries the pair coverage and refuses a partial one.
"""
import math
import random

import pytest

from adaptive_apex.compliance import shortlist as sl
from adaptive_apex.runtime import universe_state as us


def _dates(n, start=0):
    """n consecutive WEEKDAYS from 2026-01-05: the aligner folds a weekend
    return into the next weekday (CL-966), so a plant must not carry one."""
    import datetime as _dt
    out, d = [], _dt.date(2026, 1, 5)
    while len(out) < n + start:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += _dt.timedelta(days=1)
    return out[start:]


def _series(rng, dates, base=None, noise=1.0):
    out = {}
    for i, d in enumerate(dates):
        b = base[d] if base is not None else 0.0
        out[d] = b + rng.gauss(0.0, noise)
    return out


# ---------------------------------------------------------------- CL-1144

def _partial_book():
    """Two old members sharing 80 dates, two young ones sharing only 30 with
    anyone: one measurable pair of six."""
    rng = random.Random(1144)
    old = _dates(80)
    young = old[-30:]
    common = _series(rng, old)
    return {
        "OLD_A": _series(rng, old, base=common, noise=0.5),
        "OLD_B": _series(rng, old, base=common, noise=0.5),
        "YOUNG_C": _series(rng, young),
        "YOUNG_D": _series(rng, young),
    }


def _full_book():
    rng = random.Random(1145)
    d = _dates(80)
    return {k: _series(rng, d) for k in ("A", "B", "C", "D")}


def test_red_plant_partial_pair_coverage_is_not_reported_as_the_sets_breadth():
    """RED on HEAD: one pair of six measured, yet assess reported a rho-bar
    and an effective breadth over all four members, with no reason."""
    book = _partial_book()
    a = us.assess(members=list(book), returns=book)
    assert a.effective_breadth is None
    assert a.rho_bar is None
    assert a.pairs_measured == 1 and a.pairs_total == 6
    assert "1 of 6 pairs" in a.unmeasurable_reason
    assert "YOUNG_C" in a.unmeasurable_reason


def test_green_twin_full_pair_coverage_still_measures_breadth():
    """GREEN twin, same path: every pair measured, so breadth is reported as
    before, now with its coverage beside it."""
    book = _full_book()
    a = us.assess(members=list(book), returns=book)
    assert a.effective_breadth is not None and a.rho_bar is not None
    assert a.pairs_measured == 6 and a.pairs_total == 6
    assert a.unmeasurable_reason is None


def test_pair_coverage_names_the_members_outside_the_measured_pairs():
    cov = sl.pair_coverage(_partial_book())
    assert (cov.measured, cov.total) == (1, 6)
    assert not cov.complete
    assert set(cov.incomplete_members) == {"OLD_A", "OLD_B", "YOUNG_C", "YOUNG_D"}
    full = sl.pair_coverage(_full_book())
    assert full.complete and full.incomplete_members == ()


def test_shortlist_evaluate_reports_the_pair_count_beside_rho_bar():
    """The §46 gate's verdict is NOT changed by this build (a compliance
    decision); its measured text now says how many pairs the figure rests on."""
    book = _partial_book()
    cov = sl.pair_coverage(book)
    text = sl.coverage_phrase(cov)
    assert text == "from 1 of 6 pairs (PARTIAL: 4 member(s) lack a measured pair with every other)"
    assert sl.coverage_phrase(sl.pair_coverage(_full_book())) == "from 6 of 6 pairs"


# ---------------------------------------------------------------- CL-1143

from adaptive_apex.testing import exposure_overlap as eo  # noqa: E402


def test_red_plant_a_cross_family_copy_is_surfaced_from_behaviour():
    """The library's trial-1 rule on a planted copy (a hold and a crossover that
    stayed long). NOT WIRED: the rule was NOT ADOPTED by its gate
    (artifacts/gate/mc_cl1143_same_exposure_run1_bfbbbc3c.json); this pins the
    seam's behaviour, not a reading the loop makes."""
    rng = random.Random(1143)
    d = _dates(28)
    hold = _series(rng, d)
    copy = {k: v + rng.gauss(0.0, 0.1) for k, v in hold.items()}
    other = _series(rng, d)
    pairs = eo.same_exposure_pairs({"HOLD-X": hold, "S-BG-1": copy, "S-BG-2": other})
    assert [(p.a, p.b) for p in pairs] == [("HOLD-X", "S-BG-1")]
    p = pairs[0]
    assert p.n == 28 and p.r > 0.95 and p.lower > sl.CLUSTER_LINKAGE


def test_green_twin_a_moderately_correlated_pair_on_a_short_window_is_not_surfaced():
    """Twin of the above, same path: r around 0.7 on 27 days does not clear the
    lower 95% bound. Library seam only, as above."""
    rng = random.Random(1146)
    d = _dates(27)
    f = _series(rng, d)
    a = {k: f[k] + rng.gauss(0.0, 0.65) for k in d}
    b = {k: f[k] + rng.gauss(0.0, 0.65) for k in d}
    r = eo._pearson([a[k] for k in d], [b[k] for k in d])
    assert 0.55 < r < 0.85
    assert eo.same_exposure_pairs({"A": a, "B": b}) == []


def test_instrument_overlap_surfaces_any_family_on_a_shared_instrument():
    admitted = [{"strategy_id": "HOLD-DPLM.LSE-1d", "family": "buy_and_hold",
                 "instrument": "DPLM.LSE"},
                {"strategy_id": "S-BG-9", "family": "breakout", "instrument": "AMD.US"}]
    hits = eo.instrument_overlaps(candidate_instruments=["DPLM.LSE"],
                                  admitted_rows=admitted)
    assert hits == [("HOLD-DPLM.LSE-1d", "DPLM.LSE", "buy_and_hold")]
    assert eo.instrument_overlaps(candidate_instruments=["XRP-USD"],
                                  admitted_rows=admitted) == []


def test_fisher_lower_bound_is_the_textbook_one():
    lo = eo.fisher_lower(0.9946, 29)
    z = math.atanh(0.9946) - 1.959963984540054 / math.sqrt(26)
    assert lo == pytest.approx(math.tanh(z))
    assert eo.fisher_lower(0.99, 3) is None      # n - 3 = 0: no bound


def test_the_rank_rule_catches_an_exact_copy_and_bounds_ties():
    """Trial 2's seam (NOT ADOPTED, artifacts/gate/mc_cl1143_same_exposure_rank_run1_02f9ee9e.json):
    average ranks for ties, and Fieller-Hartley-Pearson's variance."""
    assert eo._ranks([3.0, 1.0, 1.0, 2.0]) == [4.0, 1.5, 1.5, 3.0]
    lo = eo.rank_lower(0.95, 27)
    assert lo == pytest.approx(math.tanh(math.atanh(0.95) - 1.959963984540054 * math.sqrt(1.06 / 24)))
    assert eo.rank_lower(0.95, 3) is None


def test_red_plant_the_tester_intake_no_longer_keys_on_the_parked_key():
    """RED on HEAD: the sweep surfaced on (family, instrument), the key
    `intake.verify` parks on (addendum 141), so it never fired. It now
    surfaces a shared INSTRUMENT, any family, before admit."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts" / "loop_tester.py"
           ).read_text(encoding="utf-8")
    body = src[src.index("def intake_sweep("):src.index("def ", src.index("def intake_sweep(") + 10)]
    assert "if key in keys:" not in body
    assert body.index("instrument_overlaps(") < body.index("if admit(REGISTRY, strategy):")
