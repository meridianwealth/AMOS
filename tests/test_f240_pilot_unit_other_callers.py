"""F240 / CL-895 — the pilot's callers outside the live loop, and the
re-judges, in ONE trade unit: COMPLETED round trips per bar over the
development span (`pilot_test.trade_unit`, wired into the loop by F198).

Plants (RED on the head before this build, 3d7fcd36):
  * every `run_pilot` call in the cluster's scripts hands `in_sample_positions`
    and sizes from no flips table (`TURNOVER`, `TRIPS_APRIORI`,
    `TRIPS_PER_BAR`);
  * no re-judge hands `judge_survivor` a flips table as its `trips`;
  * `presample_rejudge.fixed_rule_trips` measures completed round trips on
    the development span, not flips over the whole block;
  * `pilot_test.dev_trips_per_bar` / `cell_dev_unit` exist and count exactly.
Twins (GREEN on both): a long/flat rule's flips are opened + completed, and
`trade_unit` agrees with `trips_per_bar_from_positions` on the same span.

research/R-CL895-pilot-unit-other-callers.md.
"""
from __future__ import annotations

import ast
import datetime as _dt
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]

PILOT_CALLERS = (
    "scripts/loop_kk_queue.py", "scripts/loop_first_pass.py",
    "scripts/loop_extended_pilots.py", "scripts/loop_open_universe.py",
    "scripts/loop_ku_pass.py", "scripts/loop_ku_continue.py",
    "scripts/counterfactual_cost_rejudge.py",
)
JUDGE_CALLERS = (
    "scripts/run_bound_rejudge.py", "scripts/run_convention_recheck.py",
    "scripts/run_presample_rejudge.py",
    "scripts/counterfactual_cost_rejudge.py",
)
FLIPS_TABLES = ("TURNOVER", "TRIPS_APRIORI", "TRIPS_PER_BAR")


def _calls(path: str, name: str):
    src = (REPO / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            fname = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if fname == name:
                yield node, src


def _seg(src, node) -> str:
    return ast.get_source_segment(src, node) or ""


#: run_pilot calls that hand no positions, each with its reason: the ISUS /
#: BTC-USD ratio ROTATION is always invested, its `trips` is already a
#: reversal count (switches per held bar = completed trips under a +1/-1
#: encoding), and `run_specifications.ratio_rotation` exports no position
#: sequence to hand. A LIMIT of F240, named in the addendum's LEFTOVERS.
NO_POSITIONS = {("scripts/loop_kk_queue.py", "_screen_carry")}


def _enclosing(path: str):
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    spans = []
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef):
            spans.append((n.lineno, n.end_lineno, n.name))
    return lambda line: next((nm for a, b, nm in sorted(spans, key=lambda s: s[0] - s[1])
                              if a <= line <= b), None)


@pytest.mark.parametrize("path", PILOT_CALLERS)
def test_every_pilot_call_counts_off_positions(path):
    calls = list(_calls(path, "run_pilot"))
    assert calls, f"{path}: no run_pilot call found"
    fn_of = _enclosing(path)
    for node, _src in calls:
        if (path, fn_of(node.lineno)) in NO_POSITIONS:
            continue
        kws = {k.arg for k in node.keywords}
        assert "in_sample_positions" in kws, (
            f"{path}:{node.lineno}: run_pilot without in_sample_positions "
            "counts net-return runs (CL-38), not round trips")


@pytest.mark.parametrize("path", PILOT_CALLERS)
def test_no_pilot_is_sized_from_a_flips_table(path):
    for node, src in _calls(path, "run_pilot"):
        for k in node.keywords:
            if k.arg == "trips_per_bar":
                seg = _seg(src, k.value)
                assert not any(t in seg for t in FLIPS_TABLES), (
                    f"{path}:{node.lineno}: trips_per_bar={seg} is a table "
                    "in position flips, two per round trip (CL-37)")


@pytest.mark.parametrize("path", JUDGE_CALLERS)
def test_no_judge_is_handed_a_flips_table_as_trips(path):
    calls = list(_calls(path, "judge_survivor"))
    assert calls, f"{path}: no judge_survivor call found"
    for node, src in calls:
        trips = (node.args[6] if len(node.args) > 6 else
                 next((k.value for k in node.keywords if k.arg == "trips"), None))
        assert trips is not None
        seg = _seg(src, trips)
        assert not any(t in seg for t in FLIPS_TABLES), (
            f"{path}:{node.lineno}: judge_survivor trips={seg}; cost_sr = "
            "trips x bars_per_year x cost doubles on flips")


def test_presample_trips_call_hands_no_table():
    for node, src in _calls("scripts/run_presample_rejudge.py", "fixed_rule_trips"):
        assert "TURNOVER" not in _seg(src, node)


# --------------------------------------------------------------- behaviour

WARMUP = 5


def _series(dev_block: int, hold_block: int, n: int = 400):
    """Long/flat cycles: above 100 for `block` bars, below for `block`; the
    first 300 bars cycle at `dev_block`, the rest at `hold_block`."""
    d0 = _dt.date(2020, 1, 1)
    out = []
    for i in range(n):
        b = dev_block if i < 300 else hold_block
        px = 101.0 if (i // b) % 2 == 0 else 99.0
        out.append(((d0 + _dt.timedelta(days=i)).isoformat(), px))
    return out


def _rule(view, i, params, pos):
    return 1 if view[i][1] > 100 else 0


def _labels(series):
    return {d: ("calm", "FILTERED") for d, _ in series}


def _expected(series, fn):
    """An independent count: positions by hand, the dev span by the holdout
    rule, completed = returns to flat, prior = the bar before."""
    from adaptive_apex.research.holdout import boundary_for_dated
    pos = {i: (1 if series[i][1] > 100 else 0) for i in range(WARMUP, len(series))}
    dated = [(series[i][0], 0.0) for i in range(WARMUP, len(series))]
    dev_n = boundary_for_dated(dated).index
    idx = list(range(WARMUP, WARMUP + dev_n))
    prev, done, flips = pos.get(idx[0] - 1, 0), 0, 0
    for i in idx:
        if pos[i] != prev:
            flips += 1
            if prev:
                done += 1
        prev = pos[i]
    return done / dev_n, flips / dev_n, dev_n


def test_dev_trips_per_bar_counts_completed_trips_on_dev_only():
    from adaptive_apex.research import pilot_test as pt
    s = _series(dev_block=10, hold_block=2)
    want, flips_rate, _n = _expected(s, _rule)
    got = pt.dev_trips_per_bar(s, _rule, {}, warmup=WARMUP, labels=_labels(s))
    assert got == pytest.approx(want)
    assert got == pytest.approx(flips_rate / 2, rel=0.1)
    # the holdout (cycling five times faster) is never read
    s2 = _series(dev_block=10, hold_block=10)
    assert pt.dev_trips_per_bar(s2, _rule, {}, warmup=WARMUP,
                                labels=_labels(s2)) == pytest.approx(got)


def test_presample_fixed_rule_trips_is_the_dev_round_trip_rate():
    from adaptive_apex.research import presample_rejudge as pr
    s = _series(dev_block=10, hold_block=2)
    want, flips_rate, _n = _expected(s, _rule)
    got = pr.fixed_rule_trips(s, _rule, {}, WARMUP, _labels(s))
    assert got == pytest.approx(want)
    assert got < 0.6 * flips_rate


def test_a_rule_that_never_trades_reads_zero_not_a_table():
    from adaptive_apex.research import pilot_test as pt
    s = [(d, 105.0) for d, _ in _series(10, 10)]
    assert pt.dev_trips_per_bar(s, lambda v, i, p, pos: 0, {}, warmup=WARMUP,
                                labels=_labels(s)) == 0.0


def test_cell_dev_unit_aligns_positions_with_the_dates_handed():
    from adaptive_apex.research import pilot_test as pt
    s = _series(dev_block=10, hold_block=2)
    dates = [d for d, _ in s[WARMUP:WARMUP + 120]]
    positions, unit = pt.cell_dev_unit(s, _rule, {}, dates, warmup=WARMUP)
    assert len(positions) == len(dates) == unit.bars
    assert positions == [1 if s[WARMUP + k][1] > 100 else 0 for k in range(120)]
    assert unit.completed == pt.round_trips(positions, prior=0)[1]


def test_twin_long_flat_flips_are_opened_plus_completed():
    from adaptive_apex.research import pilot_test as pt
    pos = [0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0]
    u = pt.trade_unit(pos)
    assert u.flips == u.opened + u.completed
    assert u.trips_per_bar == pt.trips_per_bar_from_positions(pos)


def test_the_judge_measures_its_own_dev_round_trips_when_handed_none():
    """The re-checks hand `trips=None`; `judge_survivor` then measures the
    candidate's completed round trips on its own development span through
    `pilot_test.cell_dev_unit`, never a table."""
    src = (REPO / "scripts/loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "judge_survivor")
    body = ast.get_source_segment(src, fn)
    assert "elif trips is None:" in body
    branch = body.split("elif trips is None:", 1)[1].split("sr_g =", 1)[0]
    assert "cell_dev_unit" in branch and "dated[:dev_n]" in branch
    assert not any(t in branch.split("~~")[0] + branch.split("~~")[-1]
                   for t in ("TURNOVER.get",))
    for path in ("scripts/run_convention_recheck.py", "scripts/run_bound_rejudge.py"):
        for node, s in _calls(path, "judge_survivor"):
            assert isinstance(node.args[6], ast.Constant) and node.args[6].value is None, path
