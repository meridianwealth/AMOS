"""F168 / CL-817: the weekly trading headline's leg set is POINT-IN-TIME.

Each leg's first t1 row is undated (49 of 49 on the live store), and `measure`
passed an undated row for any week, so stage 2 counted every leg in every past
week. A leg is now in a week's set from the earlier of its paper-registry
admission and its first DATED t1 row (`trading_headline.entered_paper`).
"""
from __future__ import annotations

import json
import os

from adaptive_apex.reporting import trading_headline as TH

MONDAY = "2026-11-16"          # reads 2026-11-09..2026-11-15
FIVE_WEEKS_EARLIER = "2026-10-12"   # reads 2026-10-05..2026-10-11


def _write(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _estate(tmp_path, t1, registry=None):
    root = str(tmp_path)
    _write(root, TH.PASSES_REL, [])
    _write(root, TH.T1_REL, t1)
    if registry is not None:
        _write(root, TH.REGISTRY_REL, registry)
    return root


def _undated_then_dated(sid, day):
    return [
        {"strategy_id": sid, "held": False, "equity": 1.0, "last_date": None, "trades_this_step": 0},
        {"strategy_id": sid, "held": True, "equity": 1.0, "last_date": day, "trades_this_step": 1},
    ]


def test_plant_undated_first_row_does_not_place_a_leg_in_a_past_week(tmp_path):
    root = _estate(tmp_path, _undated_then_dated("S-BG-1", "2026-11-10"))
    h = TH.measure(root, day=FIVE_WEEKS_EARLIER)
    assert (h.timing_legs, h.legs) == (0, 0)


def test_twin_leg_dated_in_the_week_counts_in_that_week(tmp_path):
    root = _estate(tmp_path, _undated_then_dated("S-BG-1", "2026-11-10"))
    h = TH.measure(root, day=MONDAY)
    assert (h.timing_legs, h.timing_legs_traded, h.legs) == (1, 1, 1)


def test_registry_admission_late_in_the_week_counts_before_the_first_bar(tmp_path):
    # admitted Saturday, first bar the next Monday: in paper that week, not the week before
    t1 = _undated_then_dated("S-BG-2", "2026-11-16")
    reg = [{"strategy_id": "S-BG-2", "verified_on": "2026-11-14", "family": "ma_cross"}]
    root = _estate(tmp_path, t1, reg)
    assert TH.measure(root, day=MONDAY).timing_legs == 1
    assert TH.measure(root, day="2026-11-09").timing_legs == 0


def test_missing_registry_leaves_the_dated_bar_arm(tmp_path):
    root = _estate(tmp_path, _undated_then_dated("S-BG-2", "2026-11-16"))
    assert TH.measure(root, day=MONDAY).timing_legs == 0
    assert TH.measure(root, day="2026-11-23").timing_legs == 1


def test_leg_with_no_date_anywhere_is_in_no_week(tmp_path):
    root = _estate(tmp_path, [{"strategy_id": "S-BG-3", "held": False, "equity": 1.0,
                               "last_date": None, "trades_this_step": 0}], registry=[])
    assert TH.measure(root, day=MONDAY).legs == 0


def test_entered_paper_takes_the_earlier_of_admission_and_first_bar():
    rows = _undated_then_dated("A", "2026-11-10") + _undated_then_dated("B", "2026-11-03")
    got = TH.entered_paper(rows, {"A": "2026-11-08", "B": "2026-11-05", "Z": "2026-11-01"})
    assert got == {"A": "2026-11-08", "B": "2026-11-03"}


# ---- F168 / CL-892: a VOIDED leg leaves the set from its ruling's day ----------

def _void(root, ids, ruled_on):
    p = os.path.join(root, "config", "void_evidence.yaml")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("voided:\n  - strategy_ids: [" + ", ".join(ids) + "]\n"
                 f'    ruled_on: "{ruled_on}"\n    ruling: "void them"\n')


def _two_legs_trading_daily(first, last):
    import datetime as dt
    rows = []
    d = dt.date.fromisoformat(first)
    while d <= dt.date.fromisoformat(last):
        for sid in ("S-BG-V", "S-BG-K"):
            rows.append({"strategy_id": sid, "held": True, "equity": 1.0,
                         "last_date": d.isoformat(), "trades_this_step": 1})
        d += dt.timedelta(days=1)
    return rows


def test_plant_voided_leg_is_not_in_paper_after_its_ruling(tmp_path):
    root = _estate(tmp_path, _two_legs_trading_daily("2026-11-02", "2026-11-15"))
    _void(root, ["S-BG-V"], "2026-11-05")
    h = TH.measure(root, day=MONDAY)                 # week 2026-11-09..15, after the ruling
    assert (h.timing_legs, h.timing_legs_traded, h.trades_timing, h.legs) == (1, 1, 7, 1)


def test_twin_voided_leg_counts_in_the_week_before_its_ruling(tmp_path):
    root = _estate(tmp_path, _two_legs_trading_daily("2026-10-26", "2026-11-15"))
    _void(root, ["S-BG-V"], "2026-11-05")
    h = TH.measure(root, day="2026-11-02")           # week 2026-10-26..11-01, before it
    assert (h.timing_legs, h.timing_legs_traded, h.trades_timing) == (2, 2, 14)


def test_voided_on_reads_the_one_parse_and_keeps_the_earliest_day(tmp_path):
    from adaptive_apex.testing import forward_holds as FH
    root = str(tmp_path)
    p = os.path.join(root, "config", "void_evidence.yaml")
    os.makedirs(os.path.dirname(p))
    with open(p, "w", encoding="utf-8") as fh:
        fh.write('voided:\n  - strategy_ids: [A, B]\n    ruled_on: "2026-10-09"\n    ruling: r\n'
                 '  - strategy_ids: [A]\n    ruled_on: "2026-10-01"\n    ruling: r2\n')
    assert FH.voided_on(root) == {"A": "2026-10-01", "B": "2026-10-09"}
    assert FH.voided(root) == {"A", "B"}
    assert FH.voided_on(str(tmp_path / "none")) == {}
