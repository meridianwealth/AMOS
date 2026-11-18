"""F199 / CL-58, Part 2 (research/R-F199-pit-replay-proofs.md, d1089f19): the replayed candidate's
basis is DERIVED from the selection that happened, never declared by the caller.

Before this build the loop passed `candidate_basis="pre-registered"` for every replay, stations
included (`scripts/loop_background.py`), so `replay_window`'s "full-series" refusal could not
fire from the loop. `Station.record()` also wrote `"merge_window": "development"` and the merge
line as CONSTANTS, so a station merged over the full span recorded itself as merged on the
development span.

PLANTS (RED before the build):
  * a full-span station's record says "development";
  * a full-span station is replayed (the loop's literal hid it) instead of refused;
  * a point candidate OFF the convention is replayed as "pre-registered".
GREEN TWINS: a development station derives "dev-chosen" and is replayed; the convention's own
point derives "pre-registered"; the record of a development build is byte-identical to before.
"""
from __future__ import annotations

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import pit_replay as pr
from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import station_doors as sd

FAMILY = "ma_cross"          # the CL-721 helpers' family


def _build(span, tmp_series=None):
    from tests.test_cl721_replay_wiring import _labels, _series
    s = tmp_series or _series()
    grid = [dict(g) for g in rs.GRIDS[FAMILY][0]]
    return s, sd.build(s, rs.SINGLE[FAMILY], grid, cost=0.001, labels=_labels(s),
                       warmup=rs.WARMUP, merge_span=span)


def test_plant_full_span_station_record_says_full():
    _, b = _build("full")
    rec = b.station.record()
    assert rec["merge_window"] == "full"


def test_twin_development_record_unchanged():
    _, b = _build("development")
    rec = b.station.record()
    assert rec["merge_window"] == "development" and rec["merge_line"] == se.MERGE_LINE


def test_derive_basis_cases():
    conv = dict(rs.GRIDS[FAMILY][1])
    assert pr.derive_basis(conv, station_record=None, convention_candidate=conv) == "pre-registered"
    assert pr.derive_basis({}, station_record={"merge_window": "development"},
                           convention_candidate=conv) == "dev-chosen"
    assert pr.derive_basis({}, station_record={"merge_window": "full"},
                           convention_candidate=conv) == "full-series"
    with pytest.raises(pr.ReplayRefused):
        pr.derive_basis(dict(conv, N=999), station_record=None, convention_candidate=conv)
    with pytest.raises(pr.ReplayRefused):
        pr.derive_basis({}, station_record={}, convention_candidate=conv)   # no window on record


def _kw(tmp_path, **over):
    from tests.test_cl721_replay_wiring import _kw as k721
    kw = k721(tmp_path, over.pop("series", None) or __import__("tests.test_cl721_replay_wiring",
                                                                 fromlist=["_series"])._series())
    kw.update(over)
    return kw


def test_plant_full_span_station_is_refused_on_the_judged_path(tmp_path):
    s, b = _build("full")
    kw = _kw(tmp_path, series=s, station_record=b.station.record(),
             convention_candidate=dict(rs.GRIDS[FAMILY][1]))
    out = pr.replay_judged(**kw)
    assert out["state"] == "refused" and out["candidate_basis"] == "full-series"


def test_twin_development_station_is_dev_chosen_and_replayed(tmp_path):
    s, b = _build("development")
    kw = _kw(tmp_path, series=s, station_record=b.station.record(),
             convention_candidate=dict(rs.GRIDS[FAMILY][1]))
    out = pr.replay_judged(**kw)
    assert out["state"] == "replayed", out
    assert out["candidate_basis"] == "dev-chosen"


def test_plant_point_off_the_convention_is_refused(tmp_path):
    conv = dict(rs.GRIDS[FAMILY][1])
    kw = _kw(tmp_path, params=dict(conv, N=999), convention_candidate=conv)
    out = pr.replay_judged(**kw)
    assert out["state"] == "refused" and "UNDERIVABLE" in out["reason"]


def test_twin_convention_point_is_pre_registered(tmp_path):
    conv = dict(rs.GRIDS[FAMILY][1])
    kw = _kw(tmp_path, params=conv, convention_candidate=conv)
    out = pr.replay_judged(**kw)
    assert out["state"] == "replayed" and out["candidate_basis"] == "pre-registered"
    assert out["declared_basis"] == "pre-registered"     # the caller's literal, audit only
