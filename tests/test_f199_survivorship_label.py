"""F199 / CL-58 survivorship, RULED option (b), part (a): the selection label on every replay
(`adaptive_apex/research/survivorship_label.py`).

PLANTS (RED before the build, because the replay block carried no selection at all):
  * a trend family replayed on a US equity carries `selection`, `selection_reading` and a measured
    `survivorship_bound` on the judged block;
  * a crypto replay's bound reads None with its reason, NEVER 0 (R4 clause (c));
  * the pinned table drifts from the committed artifact (the test re-derives it).
GREEN TWINS: the same paths, healthy.
"""
from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.research import survivorship_label as sl

REPO = Path(__file__).resolve().parents[1]


def test_twin_bounds_table_equals_the_committed_artifact():
    d = json.loads((REPO / sl.ARTIFACT).read_text(encoding="utf-8"))
    assert d["decision_delta"] == sl.DELTA
    fams = d["results"][f"S1|{sl.DELTA}"]["families"]
    want = {f: (round(v["NOW_minus_PIT"], 4), round(v["ci_now"][0], 4), round(v["ci_now"][1], 4))
            for f, v in fams.items()}
    assert dict(sl.BOUNDS) == want


def test_selection_is_read_from_the_class():
    assert sl.selection_of("AAPL.US") == sl.INDEX_TODAY
    assert sl.selection_of("BTC-USD.CC") == sl.LISTED_TODAY
    assert sl.selection_of("EURUSD.FOREX") == sl.HAND


def test_plant_crypto_bound_is_none_never_zero():
    b = sl.bound("ts_momentum", sl.LISTED_TODAY)
    assert b["value"] is None and "unmeasured" in b["reason"]
    assert sl.bound("vcp", sl.INDEX_TODAY)["value"] is None          # a family not measured


def test_twin_us_equity_trend_bound_is_measured_with_provenance():
    b = sl.bound("ts_momentum", sl.INDEX_TODAY)
    assert b["value"] == 0.1499 and b["artifact"] == sl.ARTIFACT and b["commit"] == "bc727ede"


def test_plant_judged_replay_block_carries_the_label(tmp_path):
    from adaptive_apex.research import pit_replay as pr
    from tests.test_cl721_replay_wiring import _kw, _series
    b = pr.replay_judged(**_kw(tmp_path, _series()))
    lab = b["selection_label"]
    assert lab["selection"] == sl.INDEX_TODAY                      # X.US is an equity
    assert lab["survivorship_bound"]["value"] == sl.BOUNDS["ma_cross"][0]
    assert lab["selection_reading"]["basis"] in ("point_in_time", "hindsight")


def test_plant_judged_crypto_replay_bound_is_none(tmp_path):
    from adaptive_apex.research import pit_replay as pr
    from tests.test_cl721_replay_wiring import _kw, _series
    b = pr.replay_judged(**_kw(tmp_path, _series(), instrument="BTC-USD.CC"))
    assert b["selection_label"]["survivorship_bound"]["value"] is None
