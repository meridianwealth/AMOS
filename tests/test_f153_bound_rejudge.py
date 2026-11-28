"""F153 / CL-520 (RULED, note under addendum 1148): which rows owe a re-run
when their delay is superseded, and what a re-run may do. Plants and twins."""

from __future__ import annotations

import datetime as dt
import json

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import rejudge_bound as rb

A_PRIORI = "A PRIORI BOUND (R-CL517-2, dated 2026-11-03): 3600 s for kraken"


def _row(sid, basis=A_PRIORI, latency=3600.0, inst="BTC-USD.CC"):
    return {"strategy_id": sid, "instrument": inst, "interval": "15m", "family": "breakout",
            "fill_convention": {"plan": {"target": fc.CLOSE_PLUS_BOUND, "bars_executable": 40,
                                         "latency_s": latency, "latency_basis": basis}}}


DERIVED_NOW = rb.Figure(5.0, rb.DERIVED, 150, 0.08, "DERIVED BOUND x; n 150; ln-sd 0.0800")
NONE_NOW = rb.Figure(None, None, 0, None, "not derivable")


def test_nothing_is_owed_while_no_venue_has_a_figure():
    assert rb.targets([_row("P")], [_row("F")], lambda v: NONE_NOW) == []


def test_cutover_reruns_a_priori_passes_and_reenters_only_a_priori_failures():
    got = rb.targets([_row("P")], [_row("F")], lambda v: DERIVED_NOW)
    assert {(t["strategy_id"], t["kind"]) for t in got} == {("P", rb.CUTOVER), ("F", rb.REENTRY)}


def test_plant_a_failure_priced_on_a_derived_bound_is_never_reentered():
    f = _row("F", basis="DERIVED BOUND y; n 150; ln-sd 0.08", latency=4.0)
    assert rb.targets([], [f], lambda v: DERIVED_NOW) == []


def test_plant_a_rerun_never_creates_a_pass_for_a_pass():
    assert rb.outcome(rb.CUTOVER, True) == rb.KEEP
    assert rb.outcome(rb.CUTOVER, False) == rb.RETIRE
    assert rb.outcome(rb.DRIFT, False) == rb.RETIRE
    assert rb.outcome(rb.REENTRY, True) == rb.REENTER_T1
    assert rb.outcome(rb.REENTRY, False) == rb.STAYS_FAILED


@pytest.mark.parametrize("old,new,fires", [
    ((4.0, 150, 0.05), (5.0, 150, 0.05), True),     # |ln 1.25| = 0.223 > 1.96*0.0707
    ((4.0, 150, 0.08), (4.2, 150, 0.08), False),    # inside the band
    ((4.0, 60, 0.05), (9.0, 150, 0.05), False),     # below the floor, however large
    ((4.0, 150, None), (9.0, 150, 0.05), False),    # an unrecorded spread never fires
])
def test_the_drift_rerun_fires_only_past_its_band_and_its_floor(old, new, fires):
    got, _why = rb.p1_fires(old[0], old[1], old[2], new[0], new[1], new[2])
    assert got is fires


def test_a_derived_priced_pass_is_rerun_only_on_material_drift():
    p = _row("P", basis="DERIVED BOUND y; n 150; ln-sd 0.05", latency=4.0)
    moved = rb.Figure(5.0, rb.DERIVED, 150, 0.05, "DERIVED BOUND z; n 150; ln-sd 0.0500")
    still = rb.Figure(4.1, rb.DERIVED, 150, 0.05, "DERIVED BOUND w; n 150; ln-sd 0.0500")
    assert [t["kind"] for t in rb.targets([p], [], lambda v: moved)] == [rb.DRIFT]
    assert rb.targets([p], [], lambda v: still) == []


def test_one_figure_reruns_a_row_once():
    first = rb.targets([_row("P")], [], lambda v: DERIVED_NOW)
    assert rb.targets([_row("P")], [], lambda v: DERIVED_NOW, done={first[0]["key"]}) == []


def test_the_basis_carries_n_and_ln_sd_for_the_next_drift_test():
    assert rb.n_and_sd("DERIVED BOUND ...; n 212; ln-sd 0.0731") == (212, 0.0731)


def test_forward_judge_retires_a_failed_rerun_once_and_only_that(tmp_path):
    from adaptive_apex.testing import forward_judge as fj
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    reg = [{"strategy_id": "S-R", "family": "breakout", "instrument": "BTC-USD.CC",
            "interval": "15m", "verified_on": "2026-11-01"},
           {"strategy_id": "S-K", "family": "breakout", "instrument": "BTC-USD.CC",
            "interval": "15m", "verified_on": "2026-11-01"}]
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in reg))
    rows = [{"strategy_id": "S-R", "kind": rb.CUTOVER, "outcome": rb.RETIRE, "key": "S-R|k"},
            {"strategy_id": "S-K", "kind": rb.CUTOVER, "outcome": rb.KEEP, "key": "S-K|k"}]
    tmp_path.joinpath(*rb.STORE).write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = fj.run_cycle(tmp_path, on="2026-11-11")
    ev = [json.loads(l) for l in (tmp_path / "data" / "tester" / "stage_events.jsonl")
          .read_text().splitlines()]
    assert [(e["strategy_id"], e["event"]) for e in ev] == [("S-R", "retire")]
    assert ev[0]["channels_fired"] == ["bound_rejudge"]
    fj.run_cycle(tmp_path, on="2026-11-12")                      # the cause acts once
    assert len((tmp_path / "data" / "tester" / "stage_events.jsonl").read_text().splitlines()) == 1
