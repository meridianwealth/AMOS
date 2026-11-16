"""F128 / CL-694 with R-F53-3 (b) — S1-3 counts only what the creation hunt found.

R-F53-3 (b), RULED by Hussain 2026-11-16 (ledger note "R-F53-3 RULED (b)"):
*"buy and hold shouldnt count as 30 strategy threshold was for system finding
edge through our gates and testings 30 times. go with (b)"*. Measure 3
("repeatable paper outcome") counts only pool members whose creation pass row
came by a hunted route (not `creation_route.NOMINATION_ROUTES`) and carries a
g3 prediction (`g3_resolution.registers`, the one owner of that predicate).

Why now: CL-694 registers cost schedules for 32 hold-route strategies, so T2
can promote them past T1 and the buy_and_hold pool crosses the 30 floor. Read
the old way, S1-3 would then read MET on a pool that tested no returns.

The plants are RED on dc1cb645 (the pre-build code): there the hold pool reads
MET. The twins are GREEN on both.
"""
from __future__ import annotations

import json
import os
import shutil

from adaptive_apex.health import milestone_score as M
from adaptive_apex.research import creation_route as CR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_ON = "2026-11-16"


def _estate(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "health"))
    shutil.copy(os.path.join(REPO, M.CONTRACT_REL), os.path.join(root, M.CONTRACT_REL))
    return root


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _wj(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def _reading(root):
    ms = M.score(root, RUN_ON)
    return next(r for r in ms.readings
                if M.measure_key(r.measure) == "repeatable paper outcome")


def _pool(sids, key, n, promoted):
    return {s: {"state": "READY_AWAITING_LIVE_FLAG" if s == promoted else "HOLDING_AT_T1",
                "pool": {"pool_key": list(key), "pooled_n": n}, "n_fills": n // len(sids)}
            for s in sids}


def _hold_pass(sid):
    return {"strategy_id": sid, "run_on": "2026-10-29", "route": CR.HOLD_PREMIUM,
            "family": "buy_and_hold", "final_pass": True}


def _hunted_pass(sid):
    return {"strategy_id": sid, "run_on": "2026-10-29", "route": "hunt",
            "family": "momentum", "final_pass": True, "g3": 0.8}


def test_plant_a_hold_pool_at_the_floor_with_a_promotion_is_not_met(tmp_path):
    """PLANT: 32 hold-premium passes in one pool at n 34, one promoted past T1."""
    root = _estate(tmp_path)
    sids = [f"HOLD-X{i}.US-1d" for i in range(32)]
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON,
                                "status": _pool(sids, ("buy_and_hold", "ibkr"), 34, sids[0])})
    _w(root, M.PASSES_REL, [_hold_pass(s) for s in sids])
    r = _reading(root)
    assert r.state != "MET", r.detail
    assert r.state == "UNMEASURED" and r.reason == "BELOW_FLOOR"
    assert "32 excluded" in r.detail and CR.HOLD_PREMIUM in r.detail


def test_plant_a_member_with_no_creation_pass_is_not_counted(tmp_path):
    """PLANT: a hand-admitted strategy (no pass row, e.g. BH-ISUS-001) at n 40,
    promoted. The creation hunt did not find it."""
    root = _estate(tmp_path)
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON,
                                "status": _pool(["BH-ISUS-001"], ("buy_and_hold", "ibkr"), 40,
                                                "BH-ISUS-001")})
    r = _reading(root)
    assert r.state == "UNMEASURED", r.detail
    assert "no creation pass" in r.detail


def test_plant_a_hunted_pass_without_a_g3_prediction_is_not_counted(tmp_path):
    """PLANT: a hunted route but no g3 on its pass row, which the g3 ledger
    cannot resolve (`g3_resolution.registers` False)."""
    root = _estate(tmp_path)
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON,
                                "status": _pool(["S-1"], ("momentum", "ibkr"), 31, "S-1")})
    row = _hunted_pass("S-1")
    del row["g3"]
    _w(root, M.PASSES_REL, [row])
    assert _reading(root).state == "UNMEASURED"


def test_twin_a_hunted_pool_at_the_floor_with_a_promotion_is_met(tmp_path):
    """TWIN: the same shape, members found by the hunt with a g3 prediction."""
    root = _estate(tmp_path)
    sids = [f"S-{i}" for i in range(3)]
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON,
                                "status": _pool(sids, ("momentum", "ibkr"), 31, sids[0])})
    _w(root, M.PASSES_REL, [_hunted_pass(s) for s in sids])
    r = _reading(root)
    assert (r.state, r.mode) == ("MET", "PAPER"), r.detail


def test_twin_a_hunted_pool_at_the_floor_without_a_promotion_is_a_measured_fail(tmp_path):
    root = _estate(tmp_path)
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON,
                                "status": _pool(["S-1"], ("momentum", "ibkr"), 31, None)})
    _w(root, M.PASSES_REL, [_hunted_pass("S-1")])
    assert _reading(root).state == "NOT_MET"


def test_a_mixed_pool_counts_only_its_admissible_members_fills(tmp_path):
    """A pool holding hunted members and nominations: T2's pooled n includes
    the nominations' fills, so the reader re-counts from the admissible
    members' own fills and says so."""
    root = _estate(tmp_path)
    status = _pool(["S-1"], ("mixed", "ibkr"), 31, "S-1")
    status["S-1"]["n_fills"] = 12
    status.update(_pool(["HOLD-Y.US-1d"], ("mixed", "ibkr"), 31, None))
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON, "status": status})
    _w(root, M.PASSES_REL, [_hunted_pass("S-1"), _hold_pass("HOLD-Y.US-1d")])
    r = _reading(root)
    assert r.state == "UNMEASURED" and "12 of 30" in r.detail, r.detail


def test_the_criterion_names_the_ruling_and_is_no_longer_provisional(tmp_path):
    root = _estate(tmp_path)
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON, "status": {}})
    crit = _reading(root).criterion
    assert "R-F53-3 (b)" in crit and "RULED 2026-11-16" in crit
    assert "provisional" not in crit
