"""CL-913 (F10-LOOP-COST-INPUT, K01): the F10 gate's I8 took its plant from LIVE state.

`scripts/mc_f10_cost_input.py` I8 read the refused instrument from the live
`data/tester/t2_status.json`. With no 'cost dial ABSENT' refusal in the store, the
plant could not fire (`I8_plant_RED` false, the gate RED on healthy code), and
`got == refused` held on two empty lists (vacuous). In a tree without live stores
the gate died in `i3_i4` with `ValueError: min() iterable argument is empty`.

These pin the mechanism: I8 runs on the gate's OWN planted world, a vacuous world
can never read as a holding invariant, the live store is a separate leg that may
only fail on a real disagreement, and a tree without stores gets a stated
UNMEASURED verdict instead of a crash. Research note:
`research/R-CL913-gate-plant-own-world.md`.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_f10_cost_input as gate  # noqa: E402
from adaptive_apex.research import cell_cost as cc  # noqa: E402

#: the live store as A8 read it on 2026-11-20 (CL-913's evidence cell): 49 rows,
#: 46 HOLDING_AT_T1, 2 VOID, 1 DEMOTED, and 0 'cost dial ABSENT' refusals
_LIVE_SHAPE = ({f"S-H{i}": {"state": "HOLDING_AT_T1", "why": ""} for i in range(46)}
               | {"S-V1": {"state": "VOID", "why": "x"}, "S-V2": {"state": "VOID", "why": "x"},
                  "S-D1": {"state": "DEMOTED", "why": "x"}})


def _root_with_t2(tmp_path, status):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "t2_status.json").write_text(
        json.dumps({"status": status}), encoding="utf-8")
    return tmp_path


# ───────────────────────────────────── RED plants: each failed on HEAD 5d30b8a8

def test_plant_fires_when_the_live_store_holds_no_absent_refusal(tmp_path, monkeypatch):
    """The live store's shape on 2026-11-20. HEAD: I8_plant_RED False (nothing to plant)."""
    monkeypatch.setattr(gate, "REPO", _root_with_t2(tmp_path, _LIVE_SHAPE))
    r = gate.i8(cc)
    assert r["I8_plant_RED"] is True
    assert r["I8_GREEN"] is True
    assert r["t2_refused_absent"] == sorted(gate.I8_WORLD_REFUSED)


def test_i8_runs_in_a_tree_with_no_t2_store(tmp_path, monkeypatch):
    """HEAD: FileNotFoundError on the live path. The world is the gate's own."""
    monkeypatch.setattr(gate, "REPO", tmp_path)
    r = gate.i8(cc)
    assert r["I8_GREEN"] is True and r["I8_plant_RED"] is True
    assert r["live"]["read"] is False


def test_a_vacuous_world_never_reads_as_holding(tmp_path, monkeypatch):
    """No refusal in the world: the invariant holds on nothing and must say so."""
    monkeypatch.setattr(gate, "REPO", tmp_path)
    r = gate.i8(cc, world=())
    assert r["world"]["vacuous"] is True
    assert r["I8_GREEN"] is False and r["I8_plant_RED"] is False


def test_a_live_need_nobody_refused_fails_the_gate(tmp_path, monkeypatch):
    """The live leg is not decoration: a need with no T2 refusal behind it is a defect."""
    status = dict(_LIVE_SHAPE)
    status["S-R1"] = {"state": "REFUSED", "why": "cost dial ABSENT: no cost schedule for 'MCK.US'"}
    monkeypatch.setattr(gate, "REPO", _root_with_t2(tmp_path, status))
    real = cc.open_registration_needs

    def invents(*, on, root=".", registry=None, share_prices=None):
        out = real(on=on, root=root, registry=registry, share_prices=share_prices)
        if pathlib.Path(root) == tmp_path:
            out = out + [{"instrument": "ZZZ.INVENTED", "origins": ["T2 refusal"], "strategies": []}]
        return out

    monkeypatch.setattr(cc, "open_registration_needs", invents)
    r = gate.i8(cc)
    assert r["live"]["holds"] is False and r["live"]["invented"] == ["ZZZ.INVENTED"]
    assert r["I8_GREEN"] is False


def test_a_tree_without_stores_reads_UNMEASURED_not_a_crash(monkeypatch, capsys):
    """HEAD: i1_i2 runs, then i3_i4 raises ValueError on min() of nothing."""
    import loop_background as lb
    from adaptive_apex.execution import venue_fee_measure as v
    monkeypatch.setattr(lb, "cost_blocks_for", lambda on: {})
    monkeypatch.setattr(v, "latest_measurements", lambda root=None: [])

    def ran(*a, **k):
        raise AssertionError("an invariant ran on stores that are not there")

    for name in ("i1_i2", "i3_i4", "i5", "i6", "i7", "i8"):
        monkeypatch.setattr(gate, name, ran)
    rc = gate.main([])
    out = capsys.readouterr().out
    assert rc == 1
    assert "F10 GATE UNMEASURED" in out and "measured fx cost blocks" in out


# ───────────────────────────────────── GREEN twins: same path, healthy

def test_twin_a_live_absent_refusal_agrees_with_the_needs(tmp_path, monkeypatch):
    status = dict(_LIVE_SHAPE)
    status["S-R1"] = {"state": "REFUSED", "why": "cost dial ABSENT: no cost schedule for 'MCK.US'"}
    monkeypatch.setattr(gate, "REPO", _root_with_t2(tmp_path, status))
    r = gate.i8(cc)
    assert r["live"]["refused"] == ["MCK.US"] and r["live"]["holds"] is True
    assert r["I8_GREEN"] is True and r["I8_plant_RED"] is True


def test_twin_stores_present_are_not_missing():
    blocks = {"EURUSD.FOREX": {"asset_class": "forex", "source": "venue_measurement",
                               "round_trip": 0.004}}
    assert gate.missing_stores(blocks, [{"instrument": "ISUS"}]) == []
    assert len(gate.missing_stores({}, [])) == 2


def test_the_world_exercises_exactly_and_one_per_instrument():
    """The planted world carries a second strategy on one instrument and a non-ABSENT
    refusal, so 'exactly' and 'one per instrument' are tested, not assumed."""
    st = gate.i8_world_status(gate.I8_WORLD_REFUSED)["status"]
    absent = [r for r in st.values() if "cost dial ABSENT" in r["why"]]
    assert len(absent) == len(gate.I8_WORLD_REFUSED) + 1
    assert any(r["state"] == "REFUSED" and "cost dial ABSENT" not in r["why"] for r in st.values())
