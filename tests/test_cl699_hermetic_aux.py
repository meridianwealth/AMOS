"""F22 / CL-699 and CL-700: a gate that declares itself hermetic must not read
the LIVE aux producers through `t0_parity`'s aux root.

Since CL-486 the forward leg (`averaged_position.station_positions`,
`t0_parity.run_parity`) registers a rule's aux inputs from `t0_parity.AUX_ROOT`
(None = the tree the rules live in) before it recomputes, while a gate's own
judged leg registers none. Beside a live cross-asset panel the two legs of an
aux-fed cell (vrp_timing) then read two different VIX series and the gate goes
RED; in a bare worktree, with no panel, it reads GREEN. The verdict measured
the store the gate sat beside, not the code.

The estate condition is planted HERMETICALLY: a temp root carrying
`data/loop_state/cross_asset_panel.json` built from the TRACKED frozen panel
(`artifacts/cross_asset_panel.json`, 2011-01-04 to 2026-08-21) through the
panel's own `document` writer, so `live_vix` reads it as it reads the live one.

Each gate has a RED plant (the seam removed: `t0_parity.hermetic_aux` replaced
by a context that leaves the planted root in place) and a GREEN twin (same
root, the seam as shipped). Measured on HEAD da37a9b2 before the fix
(research/R-F22-cl698-cl700.md A2): the CL-584 gate, worlds 0-12 of
seed 584 beside the planted root, I4 bad 1 of 13 (world 12, vrp_timing); the
F102 gate on one synthetic vrp_timing cell, failed I2 and I3.
"""
from __future__ import annotations

import contextlib
import datetime
import json
import math
import os
import pathlib
import random
import re

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.runtime import cross_asset_panel as cap
from adaptive_apex.testing import t0_parity as t0

REPO = pathlib.Path(__file__).resolve().parent.parent


def _estate_root(tmp_path) -> str:
    """A root that carries a contract-valid cross-asset panel, as the live
    tree and every estate copy of it do."""
    rows = cap.frozen_history()
    doc = cap.document(rows, built_through=max(rows),
                       sources={"planted": "F22 / CL-699 test"})
    d = tmp_path / "estate" / "data" / "loop_state"
    d.mkdir(parents=True)
    (d / "cross_asset_panel.json").write_text(json.dumps(doc), encoding="utf-8")
    return str(tmp_path / "estate")


@pytest.fixture(autouse=True)
def _aux_store_restored(monkeypatch):
    """`run_specifications.register_aux` writes into the process-wide aux
    store and nothing removes it: a plant's forward that registers the planted
    VIX would leave it for every later judge in the worker (measured: the
    CL-700 plant read GREEN when the CL-699 plant ran first). Each test starts
    from an unread store and leaves the original in place."""
    monkeypatch.setattr(rs, "_AUX", {})
    monkeypatch.setattr(rs, "_AUX_STAMP", ())
    rs._VRP_CACHE.clear()
    yield
    rs._VRP_CACHE.clear()


@contextlib.contextmanager
def _no_seam():
    """The plant: the gate's seam does nothing, so the root set outside it
    (the planted estate root) is what the forward reads."""
    yield None


# ------------------------------------------------------------- the seam itself

def test_hermetic_aux_reads_no_input_and_restores_the_root(tmp_path, monkeypatch):
    root = _estate_root(tmp_path)
    monkeypatch.setattr(t0, "AUX_ROOT", root)
    point = dict(rs.GRIDS["vrp_timing"][1])
    # beside the planted panel the forward reads a VIX series ...
    assert any(x.rows for x in t0._inputs("vrp_timing", point))
    with t0.hermetic_aux() as empty:
        assert t0.AUX_ROOT == empty and os.path.isdir(empty)
        assert os.listdir(empty) == []
        # ... inside the seam it reads none, which is what the gate's judge read
        assert not any(x.rows for x in t0._inputs("vrp_timing", point))
    assert t0.AUX_ROOT == root
    assert not os.path.exists(empty)          # no temp litter (CL-664)


def test_hermetic_aux_restores_the_root_when_the_body_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(t0, "AUX_ROOT", "sentinel-root")
    with pytest.raises(RuntimeError):
        with t0.hermetic_aux():
            raise RuntimeError("boom")
    assert t0.AUX_ROOT == "sentinel-root"


# --------------------------------------------- CL-699: mc_cl584_one_point_station

#: ~~WORLD = 12~~ — struck 2026-11-18 (F142, A3): a pinned world index moved when
#: CL-777 wave 3 (111def18) added a family to `rs.GRIDS`, because the gate draws
#: `rng.choice(multi)` over the sorted families. The world is now FOUND.
def _vrp_world(seed=584, limit=500):
    """The first world of `seed` whose drawn family is vrp_timing, found with
    the gate's own `_world` and its own `multi` list, so adding a family to the
    pool moves the index and not the test. The gate's `families` output is
    asserted against it by each caller, so a finder drifting from the gate is
    seen, never silently trusted."""
    import scripts.mc_cl584_one_point_station as g
    multi = [f for f in sorted(g.rs.GRIDS)
             if len(g.rs.GRIDS[f][0]) > 1 and f in g.rs.SINGLE]
    assert "vrp_timing" in multi, multi
    for k in range(limit):
        _, _, rng = g._world(seed, k)
        if rng.choice(multi) == "vrp_timing":
            return k
    raise AssertionError(f"no world of seed {seed} in {limit} draws vrp_timing")


def _cl584(tmp_path, monkeypatch, seam):
    import scripts.mc_cl584_one_point_station as g
    world = _vrp_world()
    monkeypatch.setattr(t0, "AUX_ROOT", _estate_root(tmp_path))
    if not seam:
        monkeypatch.setattr(t0, "hermetic_aux", _no_seam)
    return g.evaluate(world + 1, 584, only=[world]), world


def test_cl699_twin_one_point_gate_is_green_beside_a_live_panel(tmp_path, monkeypatch):
    r, world = _cl584(tmp_path, monkeypatch, seam=True)
    # the world must be one that reads an aux input, or the twin proves nothing
    assert r["families"] == {world: "vrp_timing"}
    assert "vrp_timing" in fs.AUX_FED_FAMILIES
    assert r["bad"]["I4"] == 0 and r["green"], r


def test_cl699_plant_without_the_seam_the_live_panel_turns_i4_red(tmp_path, monkeypatch):
    r, world = _cl584(tmp_path, monkeypatch, seam=False)
    assert r["families"] == {world: "vrp_timing"}
    assert r["bad"]["I4"] == 1 and not r["green"], r


# --------------------------------------------- CL-700: mc_f102_averaged_trading

def _syn_series(seed=700, n=1100):
    rng = random.Random(seed)
    px, s, d0 = 100.0, [], datetime.date(2012, 1, 2)
    for i in range(n):
        px *= math.exp(0.0003 + rng.gauss(0.0, 0.015))
        s.append(((d0 + datetime.timedelta(days=i)).isoformat(), px))
    return s


def _f102(tmp_path, monkeypatch, seam):
    import scripts.mc_f102_averaged_trading as g
    s = _syn_series()
    grid, cand = rs.GRIDS["vrp_timing"]
    cell = ("SYN", "vrp_timing", s, {d: "x" for d, _ in s}, 0.0011,
            [dict(p) for p in grid], cand)
    reg = {"SYN": {"round_trip": 0.0011, "venue_id": "ibkr", "state": "REGISTERED"}}
    monkeypatch.setattr(g, "_cells", lambda run_on, cache_dir: ([cell], [], reg))
    monkeypatch.setattr(t0, "AUX_ROOT", _estate_root(tmp_path))
    if not seam:
        monkeypatch.setattr(t0, "hermetic_aux", _no_seam)
    empty = tmp_path / "cache"
    empty.mkdir()
    return g.invariants("2026-11-13", str(empty), 102)


def test_cl700_twin_averaged_trading_gate_is_green_beside_a_live_panel(tmp_path, monkeypatch):
    r = _f102(tmp_path, monkeypatch, seam=True)
    assert r["cells"] == 1 and r["failed"] == [], r["failed"]


def test_cl700_plant_without_the_seam_the_live_panel_turns_i2_i3_red(tmp_path, monkeypatch):
    r = _f102(tmp_path, monkeypatch, seam=False)
    assert {"I2", "I3"} <= set(r["failed"]), r["failed"]


# ------------------------------------------------------------- the census

#: Gates that reach the forward leg but can only ever draw PRICE families, so
#: no aux input is registered for any cell they build. Each reason was read
#: in the gate's own source on 2026-11-13 (research/R-F22-cl698-cl700.md
#: A3). A gate that starts drawing from the full grid must leave this
#: list and pin the root.
PRICE_ONLY = {
    "mc_cl412_carried_decisions": "no rs.GRIDS / rs.SINGLE draw",
    "mc_cl482_forward_trusted_prefix": "draws from its own FAMILIES tuple, price families only",
    "mc_cl490_whole_window": "reads mc_cl482's worlds, so its FAMILIES tuple",
    # F123 / CL-588 (session A2, 2026-12-02, reported by amos-assistant): R-CL588-1's step-4 gate
    "mc_cl588_1_j1_domain": "re-draws mc_cl490_whole_window's worlds, so mc_cl482's FAMILIES tuple",
    # F95 / CL-801 (A3's line, landed by A2 at amos-assistant's request, 2026-12-02)
    "mc_cl801_paper_rate": "no rs.GRIDS / rs.SINGLE draw (step_paper named in its docstring only)",
    "mc_cl521_judge_late_fill": "fixed family ma_cross",
    # F01 / CL-721 (session A2, 2026-11-16, found by the F38 / CL-724 build):
    "mc_cl721_replay_gate": "its PROCESSES tuple, ts_momentum and stretch_reversion only",
    "mc_cl521_per_bar_writes": "no rs.GRIDS / rs.SINGLE draw",
    "mc_cl523_twin_delay": "no rs.GRIDS / rs.SINGLE draw",
    "mc_cl534_queued_carry": "no rs.GRIDS / rs.SINGLE draw",
    "mc_f16_holder_restatement": "draws from its own FAMILIES tuple, price families only",
    "mc_f57_proxy_fidelity": "no rs.GRIDS / rs.SINGLE draw",
    "mc_f95_paper_fx_notional": "no rs.GRIDS / rs.SINGLE draw",
    "mc_pending_expiry": "no rs.GRIDS / rs.SINGLE draw",
    "mc_t0_parity_lesson_identity": "no rs.GRIDS / rs.SINGLE draw",
    # F199 / CL-59 (session A1, 2026-11-18, reported by A10): RED since ab793e80.
    "mc_f199_cl59_admissibility": "fixed family ts_momentum (its FAMILY constant)",
    # F67 / CL-1131 (session A11, 2026-12-21): RED since the gate landed at d11b17df.
    "mc_f67_rule_forms": "its FAMILIES_I1 tuple and six price families (stoch_rsi, breakout, macd, "
                         "rsi_reversion, ma_cross, ma_crossover, bollinger_squeeze)",
    # F268 / CL-1559 (session A3, 2026-12-24, reported by A10 via amos-assistant): RED since 779e267d.
    "mc_cl1559_2_entries": "the T2 listed-equity strategies' frozen families from t0_frozen.jsonl "
                           "(breakout, ma_cross, divergence, macd, rsi_reversion, stoch_rsi, "
                           "stretch_reversion), price families only; no rs.GRIDS / rs.SINGLE draw",
}

_FORWARD = re.compile(r"station_positions|run_parity|_rule_signals|with_inputs"
                      r"|forward_input_block|step_paper")
_PINS = re.compile(r"hermetic_aux|AUX_ROOT")


def test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only():
    unpinned = []
    for p in sorted((REPO / "scripts").glob("mc_*.py")):
        text = p.read_text(encoding="utf-8")
        if not _FORWARD.search(text) or _PINS.search(text):
            continue
        if p.stem in PRICE_ONLY:
            assert not any(f in text for f in fs.AUX_FED_FAMILIES), (
                f"{p.stem} is declared price-only but names an aux-fed family")
            continue
        unpinned.append(p.stem)
    assert unpinned == [], (
        "these gates reach the forward leg without t0_parity.hermetic_aux and are "
        f"not declared price-only: {unpinned}")


def test_the_price_only_declarations_name_real_gates():
    missing = [k for k in PRICE_ONLY if not (REPO / "scripts" / f"{k}.py").exists()]
    assert missing == []
