"""F08 / CL-975 (R-CL975-1, PROVISIONAL): the stage-head queue A/B.

The PLANT (RED on HEAD before this build): a skilled stage head and a treatment half, and the
sweep's treatment walk must spend its cells in the head's draw order. On HEAD no decision read
the head, so there was no walk to call. The GREEN TWIN: the same path with a flat head still
spends exactly the half cap, so the cap and the halves are the mechanism's and not the head's.
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import queue_ab as qa  # noqa: E402


# ------------------------------------------------------------------ the pure pieces

def test_the_split_is_fixed_and_near_half():
    syms = [f"SYM{i}" for i in range(2000)]
    halves = [qa.half_of(s) for s in syms]
    assert halves == [qa.half_of(s) for s in syms]
    share = halves.count(qa.TREATMENT) / len(halves)
    assert 0.46 < share < 0.54


def test_the_cap_is_halved_with_the_odd_slot_to_the_control():
    assert qa.half_caps(57) == {qa.TREATMENT: 28, qa.CONTROL: 29}
    assert qa.half_caps(0) == {qa.TREATMENT: 0, qa.CONTROL: 0}
    with pytest.raises(ValueError):
        qa.half_caps(-1)


def test_p_judged_reads_the_stage_head_and_refuses_a_zero():
    pred = SimpleNamespace(stage=SimpleNamespace(probs={"judged": 0.2, "toll": 0.8}))
    assert qa.p_judged(pred) == 0.2
    assert qa.p_judged({"judged": 0.5}) == 0.5
    with pytest.raises(ValueError):
        qa.p_judged({"judged": 0.0})


def test_the_draw_is_seeded_and_order_free():
    cells = [("A", "x"), ("B", "y"), ("C", "z")]
    a = qa.pp_select(cells, [0.1, 0.5, 0.4], 2, run_on="2026-12-03", arm="crypto@1d", tier="*")
    b = qa.pp_select(cells[::-1], [0.4, 0.5, 0.1], 2, run_on="2026-12-03", arm="crypto@1d", tier="*")
    assert a == b and len(a) == 2


def test_the_first_draw_is_proportional_to_p():
    cells, p = ["a", "b", "c"], [0.6, 0.3, 0.1]
    first = Counter(qa.pp_select(cells, p, 1, run_on=f"d{i}", arm="x", tier="*")[0]
                    for i in range(4000))
    for c, pc in zip(cells, p):
        assert abs(first[c] / 4000 - pc) < 0.03, (c, first[c])


def test_the_readout_does_not_read_before_the_horizon():
    r = qa.readout(looks={qa.TREATMENT: qa.HORIZON_LOOKS - 1, qa.CONTROL: 10 ** 6},
                   passes={qa.TREATMENT: 90, qa.CONTROL: 1})
    assert r.reading == qa.NOT_YET and r.p_value is None


def test_the_readout_at_the_horizon_matches_the_gates_exact_test():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mc_cl975", REPO / "scripts" / "mc_cl975_queue_ab.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    H = qa.HORIZON_LOOKS
    for kt, kc in ((24, 24), (40, 20), (12, 30), (34, 17), (33, 18)):
        r = qa.readout(looks={qa.TREATMENT: H, qa.CONTROL: H}, passes={qa.TREATMENT: kt, qa.CONTROL: kc})
        assert (r.reading != qa.INCONCLUSIVE) == gate.rejects(kt, kc), (kt, kc, r.p_value)
    assert qa.readout(looks={qa.TREATMENT: H, qa.CONTROL: H},
                      passes={qa.TREATMENT: 48, qa.CONTROL: 20}).reading == qa.WORKS
    assert qa.readout(looks={qa.TREATMENT: H, qa.CONTROL: H},
                      passes={qa.TREATMENT: 10, qa.CONTROL: 30}).reading == qa.HARMS


def test_no_reading_adopts_anything():
    for reading, does in qa.WHAT_IT_DOES.items():
        assert "adopted by this reading" in does or reading != qa.WORKS
    r = qa.readout(looks={qa.TREATMENT: qa.HORIZON_LOOKS, qa.CONTROL: qa.HORIZON_LOOKS},
                   passes={qa.TREATMENT: 60, qa.CONTROL: 20})
    assert r.as_dict()["provisional"] is True


def test_the_halves_fold_back_into_the_sweep_end_shape():
    ab = qa.SweepAB({"crypto@1d": 57, "equity@1d": 10}, {"crypto@1d": {"known_known": 30, "known_unknown": 27}})
    assert ab.cap[qa.TREATMENT]["crypto@1d"] + ab.cap[qa.CONTROL]["crypto@1d"] == 57
    assert ab.tier_caps[qa.TREATMENT]["crypto@1d"] == {"known_known": 15, "known_unknown": 13}
    ab.run[qa.TREATMENT]["crypto@1d"] = 28
    ab.run[qa.CONTROL]["crypto@1d"] = 29
    assert ab.merged_run({"forex@1d": 4}) == {"forex@1d": 4, "crypto@1d": 57}
    ab.tier_state[qa.CONTROL]["crypto@1d"] = {"known_known": 3, "reserve": 0}
    assert ab.merged_tier_state({"crypto@1d": {"known_known": 1}}) == {
        "crypto@1d": {"known_known": 4, "reserve": 0}}
    assert ab.half("ZZZ", "forex@1d") is None


def test_the_tally_counts_predicted_sweeps_and_their_passes_only():
    arm_of = lambda sym, iv: f"x@{iv}"  # noqa: E731
    syms = [f"S{i}" for i in range(200)]
    t_sym = next(s for s in syms if qa.half_of(s) == qa.TREATMENT)
    c_sym = next(s for s in syms if qa.half_of(s) == qa.CONTROL)
    sweeps = [
        {"kind": "sweep_end", "run_on": "2026-12-04", "queue_ab": {
            "predicted": True, "cap": {qa.CONTROL: {"x@4h": 5}},
            "run": {qa.TREATMENT: {"x@4h": 4}, qa.CONTROL: {"x@4h": 5}}}},
        {"kind": "sweep_end", "run_on": "2026-12-05", "queue_ab": {
            "predicted": False, "cap": {qa.CONTROL: {"x@4h": 5}},
            "run": {qa.TREATMENT: {"x@4h": 9}, qa.CONTROL: {"x@4h": 9}}}},
        {"kind": "sweep_end", "run_on": "2026-12-01", "queue_ab": None},
    ]
    progress = [
        {"cell": f"{t_sym}|e0|@4h|2026-12-04", "outcome": "judged: PASSED FINAL PASS", "t": "2026-12-04T03:00Z"},
        {"cell": f"{c_sym}|e0|@4h|2026-12-04", "outcome": "judged: FAILED", "t": "2026-12-04T03:00Z"},
        {"cell": f"{c_sym}|e1|@4h|2026-12-05", "outcome": "judged: PASSED FINAL PASS", "t": "2026-12-05T03:00Z"},
        {"cell": f"{c_sym}|e1|@4h|2026-12-03", "outcome": "judged: PASSED FINAL PASS", "t": "2026-12-03T03:00Z"},
        {"cell": f"{c_sym}|e1", "outcome": "judged: PASSED FINAL PASS", "t": "2026-12-06T03:00Z"},
    ]
    looks, passes, beside = qa.tally(sweeps, progress, arm_of=arm_of)
    assert looks == {qa.TREATMENT: 4, qa.CONTROL: 5}
    assert passes == {qa.TREATMENT: 1, qa.CONTROL: 0}
    assert beside["judged"] == {qa.TREATMENT: 1, qa.CONTROL: 1}
    assert beside["passes_left_out"] == {"on an unpredicted sweep's day": 1,
                                         "before the A/B, or undated": 1,
                                         "on an arm the A/B does not split": 1}


def test_the_readout_tool_reads_an_empty_estate_as_not_yet(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("qa_readout", REPO / "tools" / "queue_ab_readout.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert tool.main(["--repo", str(tmp_path)]) == 0
    assert "NOT_YET" in capsys.readouterr().out


# ------------------------------------------------------------------ the walk (plant and twin)

class _Head:
    def __init__(self, p_of):
        self.p_of = p_of

    def predict(self, *, effect, family, sym, iv):
        return SimpleNamespace(stage=SimpleNamespace(probs={"judged": self.p_of(effect)}))


@pytest.fixture
def lb(monkeypatch):
    import loop_background as mod
    monkeypatch.setattr(mod, "log", lambda *a, **k: None)
    monkeypatch.setattr(mod, "_PREMIUM", None)
    monkeypatch.setattr(mod, "_QUOTA_MEMBER", {})
    return mod


def _walk(lb, monkeypatch, p_of, cap=8, n_inst=12):
    effects = tuple((f"e{i}", f"fam{i}") for i in range(4))
    monkeypatch.setattr(lb, "EFFECTS", effects)
    monkeypatch.setattr(lb, "_PRED_SEAM", SimpleNamespace(predictor=_Head(p_of)))
    prepared, ran = [], []

    def _prep(spec, **_k):
        prepared.append(spec["symbol"])
        return SimpleNamespace(sym=spec["symbol"], hunt_iv="4h")

    def _pipe(ctx, *, only_effects, _run_by_arm, _cap_by_arm, n_next, cells_run, **_k):
        arm = lb.ha.arm_of(ctx.sym, "4h")
        (eff,) = tuple(only_effects)
        if _run_by_arm.get(arm, 0) < _cap_by_arm.get(arm, 10 ** 9):
            _run_by_arm[arm] = _run_by_arm.get(arm, 0) + 1
            ran.append((ctx.sym, eff))
        return n_next, cells_run + 1

    monkeypatch.setattr(lb, "prepare_instrument", _prep)
    monkeypatch.setattr(lb, "run_cell_pipeline", _pipe)
    syms = [f"BTC{i}-USD" for i in range(n_inst)]
    arm = lb.ha.arm_of(syms[0], "4h")
    ab = qa.SweepAB({arm: 2 * cap}, None)
    treat = [({"symbol": s, "_iv": "4h"}, "crypto") for s in syms]
    lb._ab_treatment_walk(ab, treat, args=None, run_on="2026-12-03", hunt_ivs=None, done=set(),
                          pool_ids=set(), n_next=0, cells_run=0, reask_floor=21,
                          toll_multiple=1.0, max_trips_yr=None, _bucket_of={},
                          _quota_pending=set(), _quota_spent=[])
    return ab, arm, ran, prepared


def test_plant_the_treatment_walk_spends_its_cells_in_the_heads_order(lb, monkeypatch):
    """RED on HEAD (no `_ab_treatment_walk`): a head that puts e0 far above the rest must take
    most of the treatment half's slots for e0, and no slot past the half cap."""
    p = {"e0": 0.90, "e1": 0.004, "e2": 0.003, "e3": 0.003}
    ab, arm, ran, prepared = _walk(lb, monkeypatch, lambda e: p[e])
    assert ab.run[qa.TREATMENT][arm] == ab.cap[qa.TREATMENT][arm] == 8
    assert sum(1 for _s, e in ran if e == "e0") >= 7
    assert len(set(prepared)) <= 12


def test_twin_a_flat_head_spends_the_same_half_cap_over_many_families(lb, monkeypatch):
    ab, arm, ran, _prepared = _walk(lb, monkeypatch, lambda e: 0.25)
    assert ab.run[qa.TREATMENT][arm] == 8
    assert len({e for _s, e in ran}) >= 3
    assert ab.unreached[arm] == 4 * 12 - 8


def test_the_loop_reads_the_head_and_splits_the_walk():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "_ab_treatment_walk(" in src and "only_effects=frozenset({_eff})" in src
    assert '"queue_ab": (_AB.record(' in src
    assert math.isclose(qa.ALPHA, 0.05) and qa.HORIZON_LOOKS == 146_552
