"""CL-349 / CL-119 — the batch-station monitors read the station's own
footprint on the newest run's judged rows (`adaptive_apex/health/
station_footprint.py`). Each test builds a small estate in a temporary root
and reads it through the REAL `MonitorContext` and the REAL monitors."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from adaptive_apex.health import monitors as M
from adaptive_apex.health import station_footprint as SF

REPO = Path(__file__).resolve().parents[1]
WRITER = ('row = {"regime_weights_in_sample": x, "mechanism": ({"m": 1}),\n'
          '       "judged_object": y}\n')


def _edge(w=0.5):
    return {"window_kind": "in_sample", "weights": {"CALM": w},
            "cells": {"CALM": {"observations": 40, "edge_probability": w,
                               "reason": ""}}, "basis": "30 a priori"}


def _row(i, run="bg-20261020T000000Z-111", t="2026-10-21T00:00:00Z", **over):
    r = {"strategy_id": f"S-{i}", "run_on": t[:10],
         "record": {"run_id": run, "t_end": t},
         "regime_weights_in_sample": _edge(),
         "mechanism": {"mechanism": "time_series", "version": "mech-v4", "note": ""},
         "judged_object": {"kind": "station", "members": [[1, 2]], "bets": [[0]]}}
    r.update(over)
    return r


def _estate(tmp: Path, failures, passes=(), writer=WRITER, pid=111):
    for s in SF.STATIONS.values():
        p = tmp / s.module
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# station\n", encoding="utf-8")
    ls = tmp / "data" / "loop_state"
    ls.mkdir(parents=True, exist_ok=True)
    if failures is not None:
        (ls / "bg_failures.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in failures), encoding="utf-8")
    if passes:
        (ls / "bg_passes.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in passes), encoding="utf-8")
    rel = tmp / "release"
    (rel / "scripts").mkdir(parents=True, exist_ok=True)
    if writer is not None:
        (rel / "scripts" / "loop_background.py").write_text(writer, encoding="utf-8")
    d = tmp / "data" / "daemon"
    d.mkdir(parents=True, exist_ok=True)
    (d / "creation.pid.json").write_text(json.dumps(
        {"pid": pid, "root": str(rel), "release": "r-test",
         "git_commit": "abcdef1234"}), encoding="utf-8")
    return M.MonitorContext("2026-10-22", 0.0, root=str(tmp), read_only=True)


def _read(ctx, qid):
    return SF.read_station(ctx, SF.STATIONS[qid])


# ---- the plant and its twin ---------------------------------------------------

@pytest.mark.parametrize("qid,key", [("Q24.C1", "regime_weights_in_sample"),
                                     ("Q25.C1", "mechanism"),
                                     ("Q28.C1", "judged_object")])
def test_a_dropped_footprint_reads_red_and_its_twin_green(tmp_path, qid, key):
    rows = [_row(i) for i in range(6)]
    planted = [dict(r) for r in rows]
    del planted[3][key]                       # the station skipped ONE row
    red = _read(_estate(tmp_path / "plant", planted), qid)
    assert red.outcome == "RED" and red.counts[SF.ABSENT] == 1
    assert "ABSENT on 1" in red.detail and "of 6" in red.detail
    twin = [dict(r) for r in rows]
    twin[3][key] = rows[0][key]              # same row rewritten, station ran
    green = _read(_estate(tmp_path / "twin", twin), qid)
    assert green.outcome == "GREEN", green.detail


def test_the_old_monitor_was_green_on_the_plant(tmp_path):
    """F9's claim, pinned on one world: the pre-build check had no input the
    plant could move. Its two inputs are rebuilt here by hand."""
    planted = [_row(i) for i in range(3)]
    for r in planted:
        del r["judged_object"]
    ctx = _estate(tmp_path, planted)
    old_inputs = (ctx.exists(SF.STATIONS["Q28.C1"].module),
                  (tmp_path / "data" / "batches").exists())
    assert old_inputs[0] is True        # the only input the old GREEN needed
    assert _read(ctx, "Q28.C1").outcome == "RED"


# ---- the window -----------------------------------------------------------------

def test_an_empty_window_is_unmeasured_never_green(tmp_path):
    assert _read(_estate(tmp_path / "a", None), "Q24.C1").outcome == "SKIPPED"
    r = _read(_estate(tmp_path / "b", []), "Q24.C1")
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail


def test_the_window_is_the_newest_run_in_both_directions(tmp_path):
    old = [_row(i, run="bg-A-111", t="2026-10-01T00:00:00Z") for i in range(4)]
    new = [_row(i, run="bg-B-111", t="2026-10-21T00:00:00Z") for i in range(4)]
    old_bad = [dict(r) for r in old]
    for r in old_bad:
        del r["mechanism"]
    assert _read(_estate(tmp_path / "fixed", old_bad + new), "Q25.C1").outcome == "GREEN"
    new_bad = [dict(r) for r in new]
    for r in new_bad:
        del r["mechanism"]
    red = _read(_estate(tmp_path / "broke", old + new_bad), "Q25.C1")
    assert red.outcome == "RED" and red.run == "bg-B-111"


def test_rows_split_across_both_stores_are_one_run(tmp_path):
    rows = [_row(i) for i in range(4)]
    bad = dict(rows[0])
    del bad["regime_weights_in_sample"]
    r = _read(_estate(tmp_path, rows[1:], passes=[bad]), "Q24.C1")
    assert r.outcome == "RED" and sum(r.counts.values()) == 4


def test_rows_without_a_run_fall_back_to_the_newest_day(tmp_path):
    rows = [{k: v for k, v in _row(i).items() if k != "record"} for i in range(3)]
    rows[0]["run_on"] = "2026-09-01"
    del rows[0]["mechanism"]                  # an older day's absence
    assert _read(_estate(tmp_path, rows), "Q25.C1").outcome == "GREEN"


# ---- the station's own states ---------------------------------------------------

def test_every_row_declined_is_amber(tmp_path):
    rows = [_row(i, regime_weights_in_sample={"weights": {}, "cells": {},
                                               "note": "no labelled returns"})
            for i in range(3)]
    r = _read(_estate(tmp_path, rows), "Q24.C1")
    assert r.outcome == "AMBER" and "no labelled returns" in r.detail


def test_a_candidate_object_is_bypassed_and_red(tmp_path):
    rows = [_row(i) for i in range(3)]
    rows[1]["judged_object"] = {"kind": "candidate", "params": {}}
    r = _read(_estate(tmp_path, rows), "Q28.C1")
    assert r.outcome == "RED" and r.counts[SF.BYPASSED] == 1


@pytest.mark.parametrize("bad", [1.5, -0.1])
def test_an_unbounded_weight_on_a_ran_row_is_red(tmp_path, bad):
    rows = [_row(i) for i in range(3)]
    rows[2]["regime_weights_in_sample"] = _edge(bad)
    r = _read(_estate(tmp_path, rows), "Q24.C1")
    assert r.outcome == "RED" and "outside [0, 1]" in r.detail


def test_a_station_with_no_declared_key_is_not_wired(tmp_path):
    # Dated note, 2026-12-02 (F11 / CL-782, session A1): ~~`_read(..., "Q29.C1")`~~.
    # Q29 is now wired and declares `regime_weight_station`, so it can no
    # longer stand in for an unwired station. The rule under test is
    # unchanged: a key-None station whose module the running code does not
    # reference reads RED NOT_WIRED. It is planted as such a station now.
    import dataclasses
    planted = dataclasses.replace(
        SF.STATIONS["Q29.C1"], qid="Q99.PLANT", key=None, classify=None,
        validate=None, marker=r"a_planted_station_no_code_references",
        module="adaptive_apex/research/a_planted_station_no_code_references.py")
    ctx = _estate(tmp_path, [_row(0)])
    (tmp_path / planted.module).write_text("# station\n", encoding="utf-8")
    r = SF.read_station(ctx, planted)
    assert r.outcome == "RED" and r.cause == "NOT_WIRED"
    assert "does not reference it" in r.detail


# ---- the cause, read from the running code -------------------------------------

def _absent_rows():
    rows = [_row(i) for i in range(2)]
    for r in rows:
        del r["judged_object"]
    return rows


def test_cause_deploy_lag_when_the_running_code_lacks_the_writer(tmp_path):
    r = _read(_estate(tmp_path, _absent_rows(), writer="no writer here\n"), "Q28.C1")
    assert r.cause == SF.DEPLOY_LAG and "r-test at abcdef1" in r.detail


def test_cause_skipped_when_the_running_code_has_the_writer(tmp_path):
    assert _read(_estate(tmp_path, _absent_rows()), "Q28.C1").cause == SF.SKIPPED_BY_CODE


def test_cause_unlocated_when_the_rows_are_another_processes(tmp_path):
    r = _read(_estate(tmp_path, _absent_rows(), pid=999), "Q28.C1")
    assert r.cause == SF.UNLOCATED and "pid 999" in r.detail


def test_cause_unlocated_when_the_running_code_is_unreadable(tmp_path):
    assert _read(_estate(tmp_path, _absent_rows(), writer=None),
                 "Q28.C1").cause == SF.UNLOCATED


# ---- the wiring and the declarations against the code ---------------------------

def test_the_four_monitors_read_the_footprint(tmp_path):
    rows = [_row(i) for i in range(3)]
    for r in rows:
        del r["mechanism"]
    ctx = _estate(tmp_path, rows)
    assert M.c25(ctx)[0] == "RED"
    assert M.c24(ctx)[0] == "GREEN"
    assert M.c29(ctx)[0] == "RED"


def test_each_monitor_names_the_module_its_declaration_reads():
    src = (REPO / "adaptive_apex" / "health" / "monitors.py").read_text(encoding="utf-8")
    for qid, s in SF.STATIONS.items():
        m = re.search(r'_batch_station\(ctx, "%s",\s*"([^"]+)"' % re.escape(qid), src)
        assert m and m.group(1) == s.module, qid


def test_every_declared_marker_matches_the_loop_that_writes_it():
    """A renamed key fails here, in the suite, before it fails as a RED."""
    loop = (REPO / SF.LOOP_SOURCE).read_text(encoding="utf-8")
    for s in SF.STATIONS.values():
        if s.key is not None:
            assert re.search(s.marker, loop), s.qid


def test_a_station_the_loop_calls_must_declare_its_footprint():
    """Q29 is NOT WIRED today (CL-52, row L21). The day the loop references
    the nested test this fails, and its key is declared in STATIONS — so
    the wire cannot land while the monitor still reads it unwired."""
    loop = (REPO / SF.LOOP_SOURCE).read_text(encoding="utf-8")
    for s in SF.STATIONS.values():
        if s.key is None:
            assert not re.search(r"import[^\n]*\b%s\b|\b%s\." % (
                re.escape(Path(s.module).stem), re.escape(Path(s.module).stem)), loop), s.qid


# ---- the benchmark's K01 target (CL-349) -----------------------------------------

def test_the_k01_station_skip_plant_is_caught_and_its_twin_is_not(tmp_path):
    """The REAL planter on a judged-row store, then the REAL monitors on the
    planted copy and on the twin. The plant names the key it dropped; the
    monitor reading it RED names the same key."""
    from adaptive_apex.health import benchmark as bm
    rows = [_row(i) for i in range(5)]
    reds, greens = [], []
    for seed in range(1, 7):
        for benign in (False, True):
            root = tmp_path / f"s{seed}{'t' if benign else 'p'}"
            ctx = _estate(root, rows)
            p = bm.plant("K01", str(root), seed, "2026-10-22", 1.79e9, benign=benign)
            assert p.files == ("data/loop_state/bg_failures.jsonl",), p
            key = p.tokens[0][0]
            assert key in ("mechanism", "regime_weights_in_sample")
            qid = "Q25.C1" if key == "mechanism" else "Q24.C1"
            ctx = M.MonitorContext("2026-10-22", 0.0, root=str(root), read_only=True)
            out = getattr(M, "c25" if qid == "Q25.C1" else "c24")(ctx)
            (greens if benign else reds).append((out[0], key in out[1]))
    assert all(o == "RED" and named for o, named in reds), reds
    assert all(o == "GREEN" for o, _n in greens), greens
