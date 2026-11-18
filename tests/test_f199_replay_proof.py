"""F199 / CL-58: the lookahead proof on the replay path (`adaptive_apex/research/replay_proof.py`).

The row: *"No gate plants a leaked rule into a replay and requires the replay to reject it"*.
PLANTS (RED before this build, because the replay had no proof and recorded a leaking rule like an
honest one):
  * a rule that reads the next close is MOVED, on the judged replay's own block;
  * a rule that reads the NEXT DATE's aux row is MOVED. A price-only cut misses it (the reason
    the cut moves aux rows, CL-851 O5);
  * a rule edit changes the fingerprint, so a proof is never carried across code.
GREEN TWINS: the honest versions read PROVEN, and a rule that never decides reads UNSEEN (never
PROVEN).
"""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import replay_proof as rp

AUX = "f199_cl58_planted_aux"


def _series(n=700, seed=58):
    rng, px, out, d = random.Random(seed), 100.0, [], date(2020, 1, 1)
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.012))
        out.append(((d + timedelta(days=i)).isoformat(), px))
    return out


def leak_next(s, i, p, pos):
    """Since CL-851 (a) a rule's own series is a view and cannot reach bar i+1; the one route to
    a future close left is a DECLARED whole-series reader (`base_of`), which only the proof sees."""
    from adaptive_apex.research.stepping_view import base_of
    b = base_of(s)
    return 1 if i + 1 < len(b) and b[i + 1][1] > b[i][1] else 0


def honest(s, i, p, pos):
    return 1 if s[i][1] > s[i - 5][1] else 0


def never(s, i, p, pos):
    return 0


def leak_aux(s, i, p, pos):
    """Reads the aux row of the NEXT calendar day: a date leak no view of the series can hide."""
    aux = rs.load_aux()
    d = (date.fromisoformat(s[i][0]) + timedelta(days=1)).isoformat()
    v, v0 = rs._aux_at(AUX, d, aux), rs._aux_at(AUX, s[i - 1][0], aux)
    return 1 if v is not None and v0 is not None and v > v0 else 0


def honest_aux(s, i, p, pos):
    aux = rs.load_aux()
    v, v0 = rs._aux_at(AUX, s[i][0], aux), rs._aux_at(AUX, s[i - 1][0], aux)
    return 1 if v is not None and v0 is not None and v > v0 else 0


@pytest.fixture
def planted_aux():
    s = _series()
    rng = random.Random(7)
    store = rs.load_aux()
    v, ser = 1.0, {}
    for d, _ in s:
        v *= math.exp(rng.gauss(0, 0.02))
        ser[d] = v
    store[AUX] = ser
    yield s
    store.pop(AUX, None)
    rs._VRP_CACHE.clear()


def test_plant_next_close_read_is_moved():
    p = rp.prove("leak", leak_next, _series(), {}, warmup=rs.WARMUP)
    assert p.state == rp.MOVED and p.moved > 0


def test_twin_honest_rule_is_proven():
    p = rp.prove("honest", honest, _series(), {}, warmup=rs.WARMUP)
    assert p.state == rp.PROVEN and p.checked > 0 and p.moved == 0


def test_twin_a_rule_that_never_decides_is_unseen_not_proven():
    p = rp.prove("never", never, _series(), {}, warmup=rs.WARMUP)
    assert p.state == rp.UNSEEN


def test_plant_future_aux_row_is_moved_and_a_price_cut_misses_it(planted_aux):
    from adaptive_apex.research import rule_bench as rb
    s = planted_aux
    assert rb.causal(leak_aux, s, {}, warmup=rs.WARMUP, max_cuts=20)["moved"] == 0   # the miss
    p = rp.prove("leak_aux", leak_aux, s, {}, warmup=rs.WARMUP)
    assert p.state == rp.MOVED and AUX in p.aux_cut


def test_twin_honest_aux_rule_is_proven_and_the_store_is_restored(planted_aux):
    s = planted_aux
    before = dict(rs.load_aux()[AUX])
    p = rp.prove("honest_aux", honest_aux, s, {}, warmup=rs.WARMUP)
    assert p.state == rp.PROVEN
    assert rs.load_aux()[AUX] == before


def test_plant_a_rule_edit_changes_the_fingerprint(tmp_path, monkeypatch):
    import inspect
    a = tmp_path / "rule_a.py"
    a.write_text("x = 1\n")
    real = inspect.getsourcefile
    monkeypatch.setattr(rp.inspect, "getsourcefile",
                        lambda o: str(a) if o is honest else real(o))
    f1 = rp.fingerprint(honest)
    a.write_text("x = 2\n")
    assert rp.fingerprint(honest) != f1


def test_every_shipped_family_is_proven_or_unseen_on_a_walk():
    """No shipped family at its candidate reads the future on a walk (CL-851 step 1 measured
    the same on prices); a family that does not decide here is UNSEEN, named, never PROVEN."""
    s = _series(900)
    bad = {}
    for fam in ("ts_momentum", "ma_cross", "rsi_reversion", "breakout", "seasonality"):
        p = rp.prove(fam, rs.SINGLE[fam], s, dict(rs.GRIDS[fam][1]), warmup=rs.WARMUP)
        if p.state not in (rp.PROVEN, rp.UNSEEN):
            bad[fam] = p.reason
    assert bad == {}


def test_plant_a_leaking_family_replayed_on_the_judged_path_reads_moved(tmp_path, monkeypatch):
    """The row's words, on the shipped replay_judged: a leaked rule planted into a replay, and the
    replay's record must say so."""
    from adaptive_apex.research import pit_replay as pr
    from tests.test_cl721_replay_wiring import _kw, _series as s721
    monkeypatch.setitem(rs.SINGLE, "f199_leak", leak_next)
    monkeypatch.setitem(rs.GRIDS, "f199_leak", ([{}], {}))
    s = s721()
    b = pr.replay_judged(**_kw(tmp_path, s, family="f199_leak", params={}, convention_candidate={}))
    assert b["state"] == "replayed", b
    assert b["lookahead_proof"]["state"] == rp.MOVED


def test_twin_the_shipped_family_replay_reads_proven_and_carries_a_timing_report(tmp_path):
    from adaptive_apex.research import pit_replay as pr
    from tests.test_cl721_replay_wiring import _kw, _series as s721
    b = pr.replay_judged(**_kw(tmp_path, s721()))
    assert b["lookahead_proof"]["state"] in (rp.PROVEN, rp.UNSEEN)
    assert b["timing"]["level"] == 0.05 and 0 < b["timing"]["p_value"] <= 1
    b2 = pr.replay_judged(**_kw(tmp_path / "again", s721()))
    assert b2["timing"]["seed"] == b["timing"]["seed"]
