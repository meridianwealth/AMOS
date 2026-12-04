"""F10 / CL-1061 (session A13, 2026-12-04): the judge's cost door reads ONE
annualisation basis.

The fault (vault row CL-1061, logged by A3): `judge_survivor` annualised the
development volatility with ``math.sqrt(252)`` at every bar size while the cost
it divides and the gross Sharpe whose third is the ceiling were annualised with
``bars_per_year``, so a sub-day cell's cost in SR a year read
sqrt(bars_per_year / 252) times its value (5.9x at 1h, 11.8x at 15m).

The mechanism (`loop_background.cost_door_reading`) takes the per-bar returns
and ONE ``bars_per_year`` and returns all three annualised terms, so the door's
verdict is invariant to the basis: cost/ceiling = 3 * trips * cost * sd(gross)
/ (sd(net) * mean(gross)), with no bars_per_year in it. That is what it does
that the plant does not require: neither a stray literal nor a wrong
BARS_PER_YEAR entry (crypto 1d's 252 convention, the 24/7 count the table
carries for every class at sub-day) can move the door.

Plants: RED on HEAD 50ef1b01 / f928c5aa (no `cost_door_reading`; the judge
annualises with sqrt(252)). Twins: the daily reading is HEAD's arithmetic bit
for bit, and the two edge cases (zero volatility, non-positive Sharpe) keep
their recorded values.
"""
import ast
import math
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

LOOP = REPO / "scripts" / "loop_background.py"


def _lb():
    import loop_background as lb
    return lb


def _streams(seed=20261204, n=2000, mu=0.0004, sd=0.01):
    """A gross stream with an edge and its net twin (a cost on a few bars)."""
    rng = random.Random(seed)
    gross = [rng.gauss(mu, sd) for _ in range(n)]
    net = [g - (0.0016 if i % 40 == 0 else 0.0) for i, g in enumerate(gross)]
    return net, gross


def _head_formula(dev, gdev, trips, cost, bars_per_year):
    """HEAD's lines 2753-2779, copied as they ran (vol at sqrt(252))."""
    m_dev = sum(dev) / len(dev)
    v_dev = sum((x - m_dev) ** 2 for x in dev) / (len(dev) - 1)
    vol_ann = math.sqrt(v_dev) * math.sqrt(252)
    gm = sum(gdev) / len(gdev)
    gv = sum((x - gm) ** 2 for x in gdev) / (len(gdev) - 1)
    sr_bar = gm / math.sqrt(gv) if gv > 0 else 0.0
    sr_g = sr_bar * math.sqrt(bars_per_year)
    cost_sr = (trips * bars_per_year * cost) / vol_ann if vol_ann > 0 else None
    ceiling = sr_g / 3.0 if sr_g > 0 else 0.0
    return vol_ann, sr_g, cost_sr, ceiling


# ---------------------------------------------------------------- plants (RED on HEAD)

@pytest.mark.parametrize("iv", ["15m", "1h", "4h", "8h"])
def test_plant_cost_door_ratio_does_not_move_with_the_bar_size(iv):
    """The same per-bar returns read at a sub-day bars_per_year and at 252
    give the SAME cost/ceiling ratio: the door's verdict cannot depend on the
    annualisation basis. On HEAD the ratio moved by sqrt(bpy/252)."""
    lb = _lb()
    dev, gdev = _streams()
    sub = lb.cost_door_reading(dev, gdev, trips=0.025, cost=0.0016,
                               bars_per_year=lb.BARS_PER_YEAR[iv])
    day = lb.cost_door_reading(dev, gdev, trips=0.025, cost=0.0016,
                               bars_per_year=252)
    assert sub["ceiling"] > 0 and day["ceiling"] > 0
    r_sub = sub["cost_sr"] / sub["ceiling"]
    r_day = day["cost_sr"] / day["ceiling"]
    assert r_sub == pytest.approx(r_day, rel=1e-12)
    # the closed form: no bars_per_year in it
    sd_net = math.sqrt(sum((x - sum(dev) / len(dev)) ** 2 for x in dev) / (len(dev) - 1))
    gm = sum(gdev) / len(gdev)
    sd_g = math.sqrt(sum((x - gm) ** 2 for x in gdev) / (len(gdev) - 1))
    assert r_sub == pytest.approx(3 * 0.025 * 0.0016 * sd_g / (sd_net * gm), rel=1e-12)


def test_plant_subday_vol_is_annualised_at_the_bars_per_year_handed():
    """At 1h the volatility is sd x sqrt(8760), not sd x sqrt(252)."""
    lb = _lb()
    dev, gdev = _streams()
    r = lb.cost_door_reading(dev, gdev, trips=0.01, cost=0.0016,
                             bars_per_year=lb.BARS_PER_YEAR["1h"])
    m = sum(dev) / len(dev)
    sd = math.sqrt(sum((x - m) ** 2 for x in dev) / (len(dev) - 1))
    assert r["vol_ann"] == pytest.approx(sd * math.sqrt(24 * 365), rel=1e-15)
    head = _head_formula(dev, gdev, 0.01, 0.0016, lb.BARS_PER_YEAR["1h"])
    # HEAD's cost read sqrt(8760/252) = 5.9x the one-basis figure
    assert head[2] / r["cost_sr"] == pytest.approx(math.sqrt(8760 / 252), rel=1e-12)


def _judge_body():
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    return next(n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == "judge_survivor")


def test_plant_judge_survivor_reads_its_cost_door_through_one_basis():
    """The judge computes no annualisation of its own for the cost door: no
    `sqrt(252)` in its body, and its door terms come from
    `cost_door_reading(..., bars_per_year=bars_per_year)`."""
    fn = _judge_body()
    for node in ast.walk(fn):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "sqrt" and node.args
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value in (252, 252.0)):
            pytest.fail(f"judge_survivor:{node.lineno} annualises with sqrt(252)")
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Name) and n.func.id == "cost_door_reading"]
    assert len(calls) == 1, "judge_survivor must read its cost door through cost_door_reading once"
    kw = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kw.get("bars_per_year"), ast.Name) and kw["bars_per_year"].id == "bars_per_year"


# ---------------------------------------------------------------- twins (healthy)

def test_twin_daily_reading_is_heads_arithmetic_bit_for_bit():
    """At 252 bars a year nothing moves: every 1d verdict on the record stands."""
    lb = _lb()
    dev, gdev = _streams(seed=7)
    r = lb.cost_door_reading(dev, gdev, trips=0.0123, cost=0.0011, bars_per_year=252)
    head = _head_formula(dev, gdev, 0.0123, 0.0011, 252)
    assert (r["vol_ann"], r["sr_g"], r["cost_sr"], r["ceiling"]) == head


def test_twin_edge_cases_keep_their_recorded_values():
    lb = _lb()
    flat = [0.001] * 50
    r = lb.cost_door_reading(flat, flat, trips=0.01, cost=0.001, bars_per_year=8760)
    assert r["vol_ann"] == 0.0 and r["cost_sr"] is None   # robustness_gate reads None as CANNOT_EVALUATE
    dev, gdev = _streams(mu=-0.001)
    r = lb.cost_door_reading(dev, gdev, trips=0.01, cost=0.001, bars_per_year=8760)
    assert r["sr_g"] < 0 and r["ceiling"] == 0.0
