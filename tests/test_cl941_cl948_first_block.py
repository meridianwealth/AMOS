"""F03 / CL-941 and CL-948: a junk LEADING BLOCK of a daily series is
neutralised in place before the creation loop's judge reads it.

Research and gates: `research/R-CL941-junk-first-bar.md`
(`scripts/mc_cl941_first_bar.py`) and `research/R-CL948-leading-block.md`
(`scripts/mc_cl948_leading_block.py`). Built PROVISIONALLY (ledger note
0766b79b). The rule is `adaptive_apex/series/first_block.py`.

PLANTS (RED on the base, before the build): the loop's own
`prepare_instrument` hands the judge a series whose junk lead (CHRW's one
bar, MRVL's three) still stands, and the KC comparator built on it carries
the junk factor. TWINS (GREEN on the base and after): a clean series, and a
gap after flat prints (SU.PA's shape), come through untouched.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import inspect
import math
import pathlib
import random

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
END = dt.date.fromisoformat("2026-09-30")
SYM, CLS = "CHFZAR.FOREX", "equities_singles"

_SANDBOX: dict = {}


@pytest.fixture(autouse=True)
def _stage_sandbox(tmp_path_factory):
    """As `tests/test_cell_cost.py`: the loop's stores and station 1's stores
    in a scratch of this test's own, so no live store is written."""
    from adaptive_apex.research.loop_sandbox import station_one_stores
    _SANDBOX["data"] = tmp_path_factory.mktemp("stage") / "data"
    try:
        with station_one_stores(_SANDBOX["data"]):
            yield
    finally:
        _SANDBOX.clear()


def _loop():
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    redirect_loop_paths(mod, _SANDBOX["data"])
    return mod


def _clean(n=600):
    # F03 / CL-1483 (2026-12-22): WEEKDAY dates. An FX venue trades no weekend,
    # and creation now drops a weekend-dated daily bar as the forward path does;
    # a calendar-day fixture fell under the floor and tested nothing.
    days, d = [], END
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    return [(day.isoformat(), 100.0 + i * 0.01) for i, day in enumerate(reversed(days))]


def _prepare(mod, series):
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: list(series)
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    return mod.prepare_instrument({"symbol": SYM, "screening": "test"}, cls=CLS,
                                  args=_Args(), run_on=END.isoformat(), hunt_ivs={})


def _chrw_shaped():
    s = _clean()
    s[0] = (s[0][0], s[1][1] * 15.8)              # one junk print, 15.8x the next
    return s


def _mrvl_shaped():
    s = _clean()
    for k in range(3):                            # three bars on a 4x basis
        s[k] = (s[k][0], s[k][1] * 4.0)
    return s


def _bh_total(closes):
    from adaptive_apex.strategy_testing.kill_criteria import build_buy_and_hold_curve
    return build_buy_and_hold_curve(closes)[-1]


# ───────────────────────────────────────── plants: the loop's own stage

def test_plant_a_one_bar_junk_lead_reaches_the_judge_neutralised():
    cell = _prepare(_loop(), _chrw_shaped())
    assert cell is not None
    s = cell.series
    assert s[0][1] == s[1][1], "bar 0 must take bar 1's value: no return across it"
    assert [d for d, _ in s] == [d for d, _ in _chrw_shaped()[-len(s):]], "dates kept"


def test_plant_a_three_bar_block_on_a_wrong_basis_is_neutralised():
    cell = _prepare(_loop(), _mrvl_shaped())
    assert cell is not None
    s = cell.series
    assert s[0][1] == s[1][1] == s[2][1] == s[3][1], "the block takes bar 3's value"
    assert s[4][1] == pytest.approx(_clean()[4][1])


def test_plant_the_KC_comparator_no_longer_carries_the_junk_factor():
    """What the rows are about: KC1-KC3's buy-and-hold starts at bar 0."""
    cell = _prepare(_loop(), _chrw_shaped())
    closes = [p for _, p in cell.series]
    truth = _bh_total([p for _, p in _clean()][1:])      # from the first tradable bar
    assert _bh_total(closes) == pytest.approx(truth, rel=1e-12)


def test_plant_the_loop_records_what_it_neutralised_by_name():
    mod = _loop()
    _prepare(mod, _mrvl_shaped())
    rd = mod._FIRST_BLOCK_READINGS[(SYM, "1d")]
    assert rd["state"] == "NEUTRALISED" and rd["block_bars"] == 3
    assert [v for _, v in rd["original"]] == pytest.approx([p for _, p in _mrvl_shaped()[:3]])
    assert len(rd["exclusions"]) == 3 and rd["exclusions"][0]["rule"] == "first_block"


def test_plant_the_judged_row_carries_the_reading():
    mod = _loop()
    src = inspect.getsource(mod.judge_survivor)
    assert '"first_block": _FIRST_BLOCK_READINGS.get(' in src, \
        "the judged row must say what the series it stood on had neutralised"


# ───────────────────────────────────────── twins: healthy, the same path

def test_twin_a_clean_series_comes_through_untouched():
    cell = _prepare(_loop(), _clean())
    assert cell is not None
    assert [p for _, p in cell.series] == pytest.approx([p for _, p in _clean()][-len(cell.series):])


def test_twin_a_gap_after_flat_prints_is_a_gap_not_a_block():
    """SU.PA's shape: four flat prints, a 585-day gap, then a 2.28x lower level."""
    s = _clean()
    # F03 / CL-1483 (2026-12-22): four WEEKDAY prints, a 585-day gap before the
    # clean series' first bar (creation drops an FX weekend bar)
    first = dt.date.fromisoformat(s[0][0]) - dt.timedelta(days=585)
    while first.weekday() != 4:                     # end the four prints on a Friday
        first -= dt.timedelta(days=1)
    flat = [((first - dt.timedelta(days=3 - i)).isoformat(), s[0][1] * 2.28)
            for i in range(4)]
    series = flat + s
    cell = _prepare(_loop(), series)
    assert cell is not None
    assert [p for _, p in cell.series][:4] == pytest.approx([p for _, p in flat])


# ───────────────────────────────────────── the rule itself

def test_the_holdout_boundary_does_not_move():
    from adaptive_apex.research.holdout import boundary_for_dated
    from adaptive_apex.series import first_block as fb
    for n in (600, 601, 602, 603):                # every residue of 0.75N
        s = _clean(n)
        s[0] = (s[0][0], s[1][1] * 15.8)
        out, rd = fb.neutralise(s)
        assert rd["state"] == fb.NEUTRALISED
        assert boundary_for_dated(out).boundary_label == boundary_for_dated(s).boundary_label


def test_too_few_bars_or_a_bad_price_reads_NOT_JUDGED_never_CLEAN():
    from adaptive_apex.series import first_block as fb
    assert fb.neutralise(_clean(4))[1]["state"] == fb.NOT_JUDGED
    s = _clean()
    s[2] = (s[2][0], 0.0)
    assert fb.neutralise(s)[1]["state"] == fb.NOT_JUDGED


def test_the_rule_built_is_the_rule_simulated():
    """`first_block.find` and the gate's `b1c` agree on planted blocks."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_cl948_leading_block as gate
    from adaptive_apex.series import first_block as fb
    rng = random.Random(948)
    for _ in range(400):
        base = _clean(40)
        c = [p * math.exp(rng.gauss(0, 0.02)) for _, p in base]
        L = rng.randint(1, 20)
        f = math.exp(rng.uniform(math.log(1.5), math.log(1000))) ** rng.choice((1, -1))
        c = [v * f if k < L else v for k, v in enumerate(c)]
        d = [x for x, _ in base]
        assert fb.find(d, c)[0] == gate.b1c(d, c)
