"""F166 / CL-387 and CL-389: a harness can drive ONE stage of the creation loop
(`prepare_instrument`, `run_cell_pipeline`) without writing the loop's live
stores, and whatever ran before it in the process cannot decide where it writes.

`loop_sandbox.redirect_loop_paths` (I06) moves every path the LOOP MODULE binds,
which takes the gate state (`STATE / "bg_data_gate.json"`, CL-387) with it. It
cannot move station 1's own stores: the creation gate builds its park ledger
and gap state from `data_gaps`' module constants joined to a root the loop
passes as the working directory, and it CACHES that context per (run date,
root) for the process (`creation_gate._CTX`), so a context built before a
harness redirected anything is reused inside it (CL-389's order dependence).
`station_one_stores` is the harness-side fix (ruling R-15: the loop is not
edited for its sandbox). The write fence proves the drive hermetic.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import pathlib

import pytest

from adaptive_apex.research import creation_gate as cg
from adaptive_apex.research import data_gaps as gaps
from adaptive_apex.research import loop_sandbox as ls
from adaptive_apex.research import write_fence

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
RUN_ON = "2026-09-30"


def _loop():
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Args:
    continuous = False


def _drive(mod, symbol, n_bars):
    """`prepare_instrument` on a planted daily series ending on RUN_ON."""
    end = dt.date.fromisoformat(RUN_ON)
    series = [((end - dt.timedelta(days=n_bars - 1 - i)).isoformat(), 100.0 + i * 0.01)
              for i in range(n_bars)]
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: series
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}
    return mod.prepare_instrument({"symbol": symbol, "screening": "test"}, cls="crypto",
                                  args=_Args(), run_on=RUN_ON, hunt_ivs={})


def _fenced(tmp_path, fn):
    write_fence.arm([tmp_path])
    try:
        out = fn()
    finally:
        fence = write_fence.disarm()
    return out, fence


def _rows(p):
    p = pathlib.Path(p)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


# ------------------------------------------------------------------ the plants

def test_a_stage_driven_in_the_sandbox_writes_its_park_row_and_gate_state_only_there(tmp_path):
    """RED on the base: the sandbox has no station-1 half, so the floor's park
    row goes to the creation gate's cwd-relative ledger, the LIVE park store."""
    mod = _loop()
    scratch = tmp_path / "data"
    ls.redirect_loop_paths(mod, scratch)
    with ls.station_one_stores(scratch):
        (short, ok), fence = _fenced(tmp_path, lambda: (
            _drive(mod, "F166SHORT-USD.CC", 10), _drive(mod, "F166GOOD-USD.CC", 600)))
    assert short is None and ok is not None
    assert fence["refused"] == [], fence["refused"][:3]
    parked = _rows(scratch / "loop_state" / "bg_parked.jsonl")
    assert [(r["instrument"], r["check"]) for r in parked] == [("F166SHORT-USD.CC", "history_floor")]
    gate = json.loads((scratch / "loop_state" / "bg_data_gate.json").read_text(encoding="utf-8"))
    assert any(k.startswith("F166GOOD-USD.CC") for k in gate["records"])


def test_a_gate_context_cached_BEFORE_the_sandbox_is_not_reused_inside_it(tmp_path):
    """RED on the base, and this IS CL-389: a context another test (or an
    earlier sweep in a harness's process) built for the same run date and
    root holds a ledger on the live store; reused, it writes there."""
    stale = tmp_path / "stale_root"
    (stale / "config").mkdir(parents=True)
    for rel in ("config/data_gate_checks.yaml",):
        (stale / rel).write_text((REPO / rel).read_text(encoding="utf-8"), encoding="utf-8")
    cwd = os.getcwd()
    os.chdir(stale)                      # the loop passes root "." (its cwd)
    try:
        cg.context(RUN_ON, ".")          # cached for (RUN_ON, this folder)
        mod = _loop()
        scratch = tmp_path / "data"
        ls.redirect_loop_paths(mod, scratch)
        with ls.station_one_stores(scratch):
            _, fence = _fenced(tmp_path / "data", lambda: _drive(mod, "F166ORDER-USD.CC", 10))
    finally:
        os.chdir(cwd)
    assert fence["refused"] == [], fence["refused"][:3]
    assert not (stale / gaps.PARK_STORE).exists(), "the cached context's ledger was written"
    assert [r["instrument"] for r in _rows(scratch / "loop_state" / "bg_parked.jsonl")] == ["F166ORDER-USD.CC"]


# ------------------------------------------------------------------ the twin

def test_outside_the_sandbox_station_one_binds_exactly_what_production_binds():
    """GREEN twin, before and after: the creation gate's stores are the
    cwd-relative paths the loop has always written (daemon_manager launches it
    with cwd = its root), and nothing is cached for the next caller."""
    assert gaps.PARK_STORE == os.path.join("data", "loop_state", "bg_parked.jsonl")
    assert gaps.GAP_STATE == os.path.join("data", "loop_state", "bg_data_gap_state.json")
    assert cg.STATE_DIR == os.path.join("data", "loop_state")


def test_the_sandbox_restores_production_bindings_and_drops_its_context_on_exit(tmp_path):
    before = (gaps.PARK_STORE, gaps.GAP_STATE, cg.STATE_DIR)
    with ls.station_one_stores(tmp_path / "data") as moved:
        assert set(moved) >= {"data_gaps.PARK_STORE", "data_gaps.GAP_STATE", "creation_gate.STATE_DIR"}
        assert os.path.isabs(gaps.PARK_STORE) and gaps.PARK_STORE.startswith(str(tmp_path))
        cg.context(RUN_ON, str(REPO))
    assert (gaps.PARK_STORE, gaps.GAP_STATE, cg.STATE_DIR) == before
    assert cg._CTX == {}, "a context built on the scratch must not outlive it"


def test_config_inputs_are_never_moved(tmp_path):
    """The gate's INPUTS (tracked config) stay where they are: only stores move."""
    with ls.station_one_stores(tmp_path / "data") as moved:
        assert gaps.ITEMS == os.path.join("config", "data_gap_items.yaml")
    assert not any(k.endswith("ITEMS") for k in moved)
