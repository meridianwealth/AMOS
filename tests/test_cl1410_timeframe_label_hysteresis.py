"""F327 / CL-1410: P-R34's timeframe labels run WITH their 5-day hysteresis,
on a recorded per-day history, and every hunted bar carries a label.

THE DEFECT (measured 2026-12-10, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5, C-O4): `timeframe_labels.apply_hysteresis` had no production
caller, the stamps called `raw_label` and labelled `1d` only, and no store
kept a day's label, so every label was one day's raw read and a flip could
not be counted.

PLANTS (RED on the shipped code) are the `test_plant_*` functions; their
GREEN twins (same path, healthy) are the `test_twin_*` functions.
"""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

import pytest
import yaml

from adaptive_apex.prospecting.condition_stamps import stamps_for
from adaptive_apex.prospecting.emission import run_tick
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
)
from adaptive_apex.prospecting.sentinel import SentinelReading
from adaptive_apex.prospecting.targeting_table import load as load_table
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)

REPO = Path(__file__).resolve().parents[1]
TOLL = 0.0016          # a planted round trip (16 bps)
WIDE, NARROW = 0.004, 0.0005   # median |return| above / below the toll


def _reading(day, share):
    return SentinelReading(
        instrument="AAA.US", venue="eodhd", computed_on=day, bars_used=300,
        first_date="2025-01-01", last_date=day, daily_vol=0.01,
        median_abs_return=share, quality_passed=True,
        median_dollar_volume=1e7, amihud_illiquidity=1e-9)


def _stamp(day, share, history):
    return stamps_for(_reading(day, share), universe_vols=[0.01] * 3,
                      universe_amihuds=[1e-9] * 4, round_trip_cost=TOLL,
                      label_history=history)


def _days(n, start="2026-09-01"):
    d0 = _dt.date.fromisoformat(start)
    return [(d0 + _dt.timedelta(days=i)).isoformat() for i in range(n)]


# ---- the stamp: standing label under the 5-day rule ------------------------

def test_plant_one_contrary_day_does_not_flip_the_stamped_label():
    """RED on HEAD: the stamp was today's raw read (and took no history)."""
    days = _days(5)
    hist = [(d, "SUITABLE") for d in days[:4]]
    tl = _stamp(days[4], NARROW, hist)["timeframe_labels"]["1d"]
    assert tl["raw"] == "UNSUITABLE"
    assert tl["label"] == "SUITABLE"
    assert "standing SUITABLE" in tl["basis"]


def test_twin_five_consecutive_contrary_days_flip_the_label():
    days = _days(9)
    hist = ([(d, "SUITABLE") for d in days[:4]]
            + [(d, "UNSUITABLE") for d in days[4:8]])
    tl = _stamp(days[8], NARROW, hist)["timeframe_labels"]["1d"]
    assert tl["label"] == "UNSUITABLE"
    assert tl["standing_since"] == days[8] and tl["flips"] == 1


def test_twin_an_unmeasured_day_breaks_the_contrary_run():
    days = _days(10)
    raws = (["SUITABLE"] * 4 + ["UNSUITABLE"] * 2 + ["UNMEASURED"]
            + ["UNSUITABLE"] * 2)
    tl = _stamp(days[9], NARROW, list(zip(days, raws)))[
        "timeframe_labels"]["1d"]
    assert tl["label"] == "SUITABLE" and tl["flips"] == 0


def test_twin_first_measured_read_seeds_the_label_and_is_no_flip():
    tl = _stamp("2026-09-01", WIDE, [])["timeframe_labels"]["1d"]
    assert tl["label"] == "SUITABLE" and tl["flips"] == 0
    assert tl["standing_since"] == "2026-09-01"


def test_twin_a_same_day_rerun_replaces_that_days_read():
    days = _days(5)
    hist = [(d, "UNSUITABLE") for d in days[:4]] + [(days[4], "UNSUITABLE")]
    # Today (days[4]) re-read SUITABLE: the later read of the day wins, the
    # run is broken, and the seed (days[0]) still stands.
    tl = _stamp(days[4], WIDE, hist)["timeframe_labels"]["1d"]
    assert tl["label"] == "UNSUITABLE" and tl["flips"] == 0
    assert tl["days_on_record"] == 5


def test_twin_no_history_supplied_says_hysteresis_was_not_applied():
    tl = _stamp("2026-09-01", NARROW, None)["timeframe_labels"]["1d"]
    assert tl["label"] == tl["raw"] == "UNSUITABLE"
    assert "hysteresis NOT applied" in tl["basis"]


# ---- every hunted bar carries a label --------------------------------------

def test_plant_every_hunted_bar_is_labelled_unmeasured_with_a_basis():
    """RED on HEAD: only `1d` was labelled; the other four bars creation
    hunts carried nothing, which read as never considered."""
    cfg = yaml.safe_load((REPO / "config" / "hunt_config.yaml"
                          ).read_text(encoding="utf-8"))
    hunted = set().union(*(set(v) for v in cfg["intervals"].values()))
    tl = _stamp("2026-09-01", WIDE, [])["timeframe_labels"]
    assert set(tl) == hunted
    for bar in hunted - {"1d"}:
        assert tl[bar]["label"] == "UNMEASURED"
        assert "never guessed" in tl[bar]["basis"]


# ---- the tick: the history is recorded and read back -----------------------

class _Verdict:
    bucket, basis = "approved", "planted"

    def __init__(self, on):
        self.screened_on = on


class _Gate(ScreenOnTouchGate):
    def __init__(self):
        super().__init__(ScreeningBuckets(), {})

    def route(self, instrument, venue, asset_class, *, on):  # noqa: D401
        return _Verdict(on)


def _series(end, step):
    e = _dt.date.fromisoformat(end)
    out, price = [], 100.0
    for i in range(300):
        price *= (1.0 + step) if i % 2 else (1.0 - step)
        out.append(((e - _dt.timedelta(days=299 - i)).isoformat(), price))
    return out


def _tick(tmp_path, on, step):
    snap = UniverseSnapshot(version="u-plant", taken_on=on, all_nodes=(
        InstrumentNode(instrument="AAPL.US", venue="eodhd",
                       asset_class="equity", market="US", segment="tech"),))
    out = run_tick(snapshot=snap, gate=_Gate(),
                   ledger=FabricLedger(tmp_path / "ledger.jsonl"),
                   provider=lambda node: _series(on, step),
                   volume_provider=lambda node: [1e6] * 300,
                   on=on, table_path=tmp_path / "table.json", top_n=5)
    row = load_table(tmp_path / "table.json").rows[0]
    return out, row.stamps["timeframe_labels"]["1d"]


def test_plant_the_tick_holds_a_label_against_one_contrary_day(tmp_path):
    """RED on HEAD: five SUITABLE ticks, then one tick whose read is
    UNSUITABLE — the table's label flipped with the raw read."""
    days = _days(6)
    for d in days[:5]:
        _, tl = _tick(tmp_path, d, 0.004)
        assert tl["label"] == "SUITABLE"
    out, tl = _tick(tmp_path, days[5], 0.0003)
    assert tl["label"] == "SUITABLE"
    assert tl["raw"] == "UNSUITABLE"
    assert out["label_history_recorded"] == 1
    store = tmp_path / "timeframe_label_history.jsonl"
    rows = [json.loads(x) for x in store.read_text(
        encoding="utf-8").splitlines()]
    assert [r["day"] for r in rows] == days
    assert [r["raw"] for r in rows] == ["SUITABLE"] * 5 + ["UNSUITABLE"]


def test_twin_the_tick_flips_after_five_contrary_days(tmp_path):
    days = _days(7)
    _tick(tmp_path, days[0], 0.004)
    for d in days[1:6]:
        _, tl = _tick(tmp_path, d, 0.0003)
    assert tl["label"] == "UNSUITABLE" and tl["flips"] == 1
    _, tl = _tick(tmp_path, days[6], 0.004)       # one day back: holds
    assert tl["label"] == "UNSUITABLE"


def test_twin_an_unparsed_history_line_is_counted_not_fatal(tmp_path):
    store = tmp_path / "timeframe_label_history.jsonl"
    store.write_text("{torn\n", encoding="utf-8")
    out, tl = _tick(tmp_path, "2026-09-01", 0.004)
    assert out["label_history_unparsed"] == 1
    assert tl["label"] == "SUITABLE"
