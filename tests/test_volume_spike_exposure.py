"""F10 / CL-09: `r_volume_spike`'s position is an EXPOSURE, so cost is charged
per round trip and never per bar of the hold.

The defect: the rule returned its holding countdown (`hold`, `hold-1`, ... 1)
as the position, and `single_returns` charges `cost / 2` whenever the position
VALUE changes, so a 10-bar hold paid ten half-costs while `trades_for` counted
one trip. Measured on SPY, BTC-USD and QQQ: 3,264 of 3,884 value changes (84%)
changed no exposure. The gate `scripts/mc_f10_cost_input.py` I6 replays the
whole grid against the OLD rule; these pin the mechanism.
"""
from __future__ import annotations

import json
import pathlib
import pickle
import re
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import run_specifications as rs  # noqa: E402


def test_a_held_position_IS_one_to_every_consumer_and_remembers_its_hold():
    h = rs._Held(7)
    assert h == 1 and not (h != 1) and bool(h) and float(h) == 1.0 and int(h) == 1
    assert json.dumps({"p": h}) == '{"p": 1}'
    back = pickle.loads(pickle.dumps(h))
    assert back == 1 and back.left == 7


@pytest.fixture
def spike_world(monkeypatch):
    """400 rising bars; volume flat at 100 except a 5x spike on bar 300."""
    dates = [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(400)]
    s = [(d, 100.0 + i * 0.1) for i, d in enumerate(dates)]
    vol = {d: (500.0 if i == 300 else 100.0) for i, d in enumerate(dates)}
    monkeypatch.setattr(rs, "_AUX", {"vol.SPY": vol})
    return s


def _walk(s, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = rs.r_volume_spike(s, i, p, pos)
        out.append(pos)
    return out


@pytest.mark.parametrize("hold", [5, 10, 21])
def test_the_hold_lasts_exactly_hold_bars_and_changes_exposure_twice(spike_world, hold):
    p = {"mult": 3.0, "look": 63, "hold": hold, "ticker": "SPY"}
    path = _walk(spike_world, p)
    assert sum(1 for x in path if x) == hold
    changes = sum(1 for a, b in zip([0] + path[:-1], path) if a != b)
    assert changes == 2, "one entry and one exit — never one per bar of the hold"


def test_single_returns_charges_ONE_round_trip_per_trip(spike_world):
    p = {"mult": 3.0, "look": 63, "hold": 10, "ticker": "SPY"}
    cost = 0.01
    gross = rs.single_returns({"SPY": spike_world}, "volume_spike", p, 0.0)
    net = rs.single_returns({"SPY": spike_world}, "volume_spike", p, cost)
    trips = len(rs.trades_for({"SPY": spike_world}, "SPY", "volume_spike", p, cost)[0])
    assert trips == 1
    assert sum(gross) - sum(net) == pytest.approx(trips * cost)


def test_no_in_tree_caller_normalises_the_position_before_handing_it_back():
    """The countdown rides on the position object; a caller that hands back
    `int(bool(pos))` would drop it and shorten every hold to one bar. Walk
    every file that reads `SINGLE[` and refuse that spelling."""
    bad = re.compile(r"pos\s*=\s*(int\(bool\(|1\s+if\s+)\s*(fn|rs\.SINGLE|SINGLE)")
    hits = []
    for root in ("scripts", "adaptive_apex"):
        for f in (REPO / root).rglob("*.py"):
            text = f.read_text(encoding="utf-8", errors="replace")
            if "SINGLE[" in text and bad.search(text):
                hits.append(str(f.relative_to(REPO)))
    assert not hits, hits
