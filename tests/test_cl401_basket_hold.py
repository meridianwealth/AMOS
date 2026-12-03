"""F115 / CL-401 — a bucket-verdict basket's paper route, on R-CL401-1 as RULED
by Hussain, "yes to both", ledger addendum 1588: (b-M21), (7) the largest
tradeable same-requirement group at nomination, (3'') strict, daily bars only.

Plants (RED on b3917f88, before the build) each name the fault they plant:
  * P1 the judge scores the mean of LOG returns, not the 1/N basket rebalanced
    every 21 bars that a paper twin can hold;
  * P2 a bucket mixing requirement keys and a non-section-8 coin is read whole;
  * P3 a basket's final pass never reaches the pass ledger, so intake cannot
    admit it;
  * P4 a leaver: its value is lost, or it re-enters, or the basket never retires;
  * P5 a basket and a single-name hold on one instrument both enter paper;
  * P6 the paper twin scores a basket as R-CL-26's never-rebalanced mean.
Each has a GREEN twin on the same path with nothing wrong.
"""
from __future__ import annotations

import json
import math
import pathlib
from types import SimpleNamespace

import numpy as np
import pytest

from adaptive_apex.research import basket_hold as bh
from adaptive_apex.research import bucket_verdict as bv
from adaptive_apex.research import creation_route
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import premium_stage as ps

REPO = pathlib.Path(__file__).resolve().parents[1]
ON = "2026-12-03"
KRAKEN = {"BTC": {}, "ETH": {}, "SOL": {}, "ADA": {}}
REQ = bh.Requirements(kraken=KRAKEN, source="plant")


def _series(n, phase=0, drift=0.0004, amp=0.03):
    out, v = [], 100.0
    for k in range(n):
        v *= math.exp(drift + (amp if (k + phase) % 2 else -amp))
        out.append((f"d{k:05d}", float(f"{v:.6f}")))
    return out


def _reading(members):
    return SimpleNamespace(
        verdict=bv.BUCKET_WIDE, loo_ratio=None, loo_member=None, equal_means_test=None,
        equal_means_p=None, basket_psr=0.9, readings={}, reason="stub",
        nomination=bv.Nomination(route=creation_route.BUCKET_VERDICT, kind=bv.NOMINATE_BASKET,
                                 members=tuple(members)))


def _stage(tmp_path, monkeypatch, members, cls, *, requirements=None, capture=None):
    seen = {}
    monkeypatch.setattr(ps.bv, "MIN_BARS", 30, raising=False)

    def _read(R, m, seed):
        seen["members"] = list(m)
        return _reading(m)
    monkeypatch.setattr(ps.bv, "read", _read)
    kw = {} if requirements is None else {"requirements": requirements}
    st = ps.PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                         failures_path=tmp_path / "failures.jsonl",
                         bucket_record=tmp_path / "bucket.jsonl", run_on=ON, seed=1,
                         bucket_of={s: "b1" for s in members}, log=lambda *_: None,
                         asset_class_of=lambda s: cls, **kw)
    monkeypatch.setattr(st, "_basket_member_fees", lambda ms: ({m: 0.004 for m in ms}, []))
    if capture is not None:
        monkeypatch.setattr(st, "_nominate_and_judge", lambda **k: capture.append(k))
    for j, m in enumerate(members):
        ser = _series(400, phase=j, amp=0.03 * (1 + j))
        st.observe(sym=m, interval="1d", series=ser, cost=0.001,
                   labels={d: ("LOW_VOLATILITY_RANGE", "FILTERED") for d, _ in ser})
    return st, seen


# ------------------------------------------------------------------ P1 / twin
def test_p1_plant_the_judge_scores_the_rebalanced_1_over_n_basket_not_a_mean_of_logs(tmp_path, monkeypatch):
    members = ("AMD.US", "COST.US", "LIN.US")
    cap = []
    st, _ = _stage(tmp_path, monkeypatch, members, hr.EQUITY, capture=cap)
    st.sweep_end()
    k = cap[0]
    dates = k["dev_dates"] + k["held_dates"]
    G = np.array([[dict(st._gross[m])[d] for d in dates] for m in members])
    want = bh.judge_returns(G, [0.004] * 3).returns
    got = list(k["dev"]) + list(k["held"])
    assert got == pytest.approx(want, abs=1e-12)
    G2 = G.copy()
    G2[:, 0] -= 0.002
    G2[:, -1] -= 0.002
    assert not np.allclose(got, G2.mean(0), atol=1e-6)     # the struck geometric object
    assert k["basket_object"]["kind"] == "basket_m21" and k["basket_object"]["every"] == 21


def test_p1_twin_identical_members_judge_to_their_own_path_with_no_turnover():
    g = np.log(1 + np.array([0.01, -0.02, 0.015] * 30))
    G = np.vstack([g, g, g])
    got = bh.judge_returns(G, [0.0, 0.0, 0.0])
    assert got.returns == pytest.approx(list(g), abs=1e-12)
    assert got.turnover_cost == pytest.approx(0.0, abs=1e-15)


def test_m21_rebalances_on_bar_21_and_charges_only_the_drift():
    R = np.zeros((3, 42))
    R[0, :21] = 0.01                                    # member 0 drifts up
    got = bh.rebalanced(R, np.full((3, 42), 0.001))
    v = 1 / 3 * 1.01 ** 21
    V = v + 2 / 3
    want_cost = (abs(v - V / 3) + 2 * abs(1 / 3 - V / 3)) * 0.001
    assert got.turnover_cost == pytest.approx(want_cost)
    assert bh.EVERY == 21 and bh.PHASE == 0 and bh.BAR == "1d"


# ------------------------------------------------------------------ P2 / twin
def test_p2_plant_the_verdict_reads_only_the_largest_tradeable_section8_group(tmp_path, monkeypatch):
    members = ("BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC", "EOS-USD.CC", "ZZZ-USD.CC")
    st, seen = _stage(tmp_path, monkeypatch, members, hr.CRYPTO, requirements=REQ, capture=[])
    rows = st.sweep_end()
    assert seen["members"] == ["BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC"]
    req = rows[0]["requirements"]
    assert req["excluded"]["ZZZ-USD.CC"] == bh.SECTION8_OUT          # (3'') strict
    assert "not tradeable" in req["excluded"]["EOS-USD.CC"]          # group A, no Kraken pair
    assert req["requirements_source"] == "plant"


def test_p2_twin_one_tradeable_key_excludes_nothing():
    got = bh.nominate(["BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC", "ADA-USD.CC"], "crypto", REQ)
    assert got.kept == ("ADA-USD.CC", "BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC")
    assert got.excluded == {}


def test_p2_a_group_below_three_takes_no_look_and_records_why(tmp_path, monkeypatch):
    members = ("BTC-USD.CC", "ETH-USD.CC", "EOS-USD.CC", "ZZZ-USD.CC")
    st, seen = _stage(tmp_path, monkeypatch, members, hr.CRYPTO, requirements=REQ, capture=[])
    rows = st.sweep_end()
    assert "members" not in seen
    assert rows[0]["kind"] == ps.BASKET_REQUIREMENTS_REFUSED and rows[0]["trial_id"] is None
    assert not (tmp_path / "pool.jsonl").exists() or "BUCKET-SCREEN" not in (
        tmp_path / "pool.jsonl").read_text(encoding="utf-8")


def test_p2_equity_tie_goes_to_the_primary_session_not_a_return():
    got = bh.nominate(["AAA.US", "BBB.US", "CCC.US", "XXX.LSE", "YYY.LSE", "ZZZ.LSE"], "equity", REQ)
    assert got.kept == ("AAA.US", "BBB.US", "CCC.US")
    assert all("not the largest" in w for w in got.excluded.values())


def test_kraken_reader_takes_online_usd_pairs_by_altname_only():
    payload = {"result": {
        "XLTCZUSD": {"altname": "LTCUSD", "quote": "ZUSD", "status": "online"},
        "XDCUSD": {"altname": "XDCUSD", "quote": "ZUSD", "status": "reduce_only"},
        "ETHEUR": {"altname": "ETHEUR", "quote": "ZEUR", "status": "online"}}}
    assert set(bh.tradeable_usd_bases(payload)) == {"LTC"}


def test_an_unreadable_kraken_cache_makes_no_crypto_member_tradeable(tmp_path):
    req = bh.Requirements.from_cache(tmp_path / "absent.json")
    got = bh.nominate(["BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC"], "crypto", req)
    assert got.kept == () and "unreadable" in got.source


def test_the_minimum_is_the_stage_s_own():
    assert bh.MIN_MEMBERS == ps.MIN_BUCKET_MEMBERS


# ------------------------------------------------------------------ P3 / twin
def _judge(tmp_path, monkeypatch, final_pass):
    members = ("AMD.US", "COST.US", "LIN.US")
    st, _ = _stage(tmp_path, monkeypatch, members, hr.EQUITY)
    real = hr.judge_hold

    def _stub(*a, **k):
        out = real(*a, **k)
        out["final_pass"] = final_pass
        return out
    monkeypatch.setattr(ps.hr, "judge_hold", _stub)
    st.sweep_end()
    p = tmp_path / "passes.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_p3_plant_a_basket_final_pass_enters_the_pass_ledger_with_its_members(tmp_path, monkeypatch):
    rows = _judge(tmp_path, monkeypatch, True)
    assert len(rows) == 1
    assert rows[0]["instruments"] == ["AMD.US", "COST.US", "LIN.US"]
    assert rows[0]["family"] == hr.FAMILY and rows[0]["judged_object"]["kind"] == "basket_m21"
    from adaptive_apex.testing.intake import verify
    got = verify(rows[0], pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                 verified_on=ON)
    assert got.instruments == ("AMD.US", "COST.US", "LIN.US")


def test_p3_twin_a_basket_that_fails_writes_no_pass(tmp_path, monkeypatch):
    assert _judge(tmp_path, monkeypatch, False) == []


# ------------------------------------------------------------------ P4 / twin
def test_p4_plant_a_leaver_exits_pro_rata_never_reenters_and_the_basket_retires_below_three():
    R = np.zeros((4, 6))
    R[3, 2] = np.nan                                    # member 3 leaves on bar 2
    R[3, 4] = 0.5                                       # ...and its row returns later
    got = bh.rebalanced(R, np.full((4, 6), 0.01), every=21)
    assert got.events[0] == {"bar": 2, "member": 3, "event": "left"}
    assert math.exp(sum(got.returns)) == pytest.approx(1 - 0.25 * 0.01)   # its fee only
    R2 = np.zeros((3, 5))
    R2[0, 3] = np.nan
    got2 = bh.rebalanced(R2, np.full((3, 5), 0.01))
    assert got2.retired_at == 3 and len(got2.returns) == 4
    assert math.exp(sum(got2.returns)) == pytest.approx(1 - 0.01)          # everything sold


def test_p4_twin_no_leaver_no_cost_no_event():
    got = bh.rebalanced(np.zeros((4, 50)), np.full((4, 50), 0.01))
    assert got.events == [] and got.retired_at is None
    assert sum(got.returns) == pytest.approx(0.0, abs=1e-15)


def test_paper_path_reads_a_stopped_leg_as_a_leaver_and_a_gap_as_carried():
    legs = {"s::A": {"d1": 1.0, "d2": 1.0, "d3": 1.0, "d4": 1.0},
            "s::B": {"d1": 1.0, "d2": 1.0, "d4": 1.0},             # gap on d3: carried
            "s::C": {"d1": 1.0, "d2": 1.0, "d3": 1.0, "d4": 1.0},
            "s::D": {"d1": 1.0, "d2": 1.0}}                         # stops: leaves on d3
    path, info = bh.paper_path(legs, lambda k, d: 0.01)
    assert [e for e in info.events if e["event"] == "left"] == [
        {"event": "left", "leg": "s::D", "date": "d3"}]
    assert path[-1][1] == pytest.approx(1 - 0.25 * 0.01)


# ------------------------------------------------------------------ P5 / twin
def test_p5_plant_a_basket_waits_where_a_single_name_hold_of_a_member_is_admitted():
    from adaptive_apex.testing.multi_slots import paper_exclusivity_check
    admitted = [{"strategy_id": "HOLD-BTC-USD.CC-1d", "family": "buy_and_hold",
                 "instrument": "BTC-USD.CC"}]
    ok, why = paper_exclusivity_check(candidate_id="HOLD-BASKET-X", candidate_family="buy_and_hold",
                                      candidate_instruments=["BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC"],
                                      admitted_rows=admitted)
    assert not ok and "T-R21" in why
    ok2, _ = paper_exclusivity_check(candidate_id="HOLD-SOL-USD.CC-1d", candidate_family="buy_and_hold",
                                     candidate_instruments=["SOL-USD.CC"],
                                     admitted_rows=[{"strategy_id": "HOLD-BASKET-X",
                                                     "family": "buy_and_hold",
                                                     "instrument": "BASKET:b1:crypto",
                                                     "instruments": ["BTC-USD.CC", "SOL-USD.CC",
                                                                     "ETH-USD.CC"]}])
    assert not ok2


def test_p5_twin_no_overlap_or_not_a_hold_passes():
    from adaptive_apex.testing.multi_slots import paper_exclusivity_check
    admitted = [{"strategy_id": "HOLD-ADA-USD.CC-1d", "family": "buy_and_hold",
                 "instrument": "ADA-USD.CC"},
                {"strategy_id": "T-1", "family": "trend", "instrument": "BTC-USD.CC"}]
    ok, _ = paper_exclusivity_check(candidate_id="HOLD-BASKET-X", candidate_family="buy_and_hold",
                                    candidate_instruments=["BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC"],
                                    admitted_rows=admitted)
    assert ok


def test_the_tester_intake_calls_paper_exclusivity_before_admit():
    src = (REPO / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    i = src.index("paper_exclusivity_check(")
    assert i < src.index("if admit(REGISTRY, strategy):")


# ------------------------------------------------------------------ P6 / twin
def _state(sid, legs, values):
    rows = []
    for leg, pts in zip(legs, values):
        rows.append({"strategy_id": f"{sid}::{leg}",
                     "bar_equity": [[f"2026-01-{i + 1:02d}", v] for i, v in enumerate(pts)],
                     "last_date": f"2026-01-{len(pts):02d}", "equity": pts[-1]})
    return rows


def test_p6_plant_the_paper_twin_scores_a_basket_on_the_m21_path(monkeypatch):
    import scripts.t1_paper_run as t1
    monkeypatch.setattr(t1, "registry_side_rate",
                        lambda inst: (lambda d, p: SimpleNamespace(rate=0.002)))
    legs = ("AMD.US", "COST.US", "LIN.US")
    n = 30
    vals = [[1.0 * 1.02 ** i for i in range(n)], [1.0] * n, [1.0 * 0.99 ** i for i in range(n)]]
    rows = _state("S", legs, vals)
    rec = t1.basket_score_record(rows, "S", legs)
    assert rec["basket"]["every"] == 21 and rec["basket"]["turnover_cost"] > 0
    pts = {f"S::{l}": {f"2026-01-{i + 1:02d}": v for i, v in enumerate(p)} for l, p in zip(legs, vals)}
    path, _ = bh.paper_path(pts, lambda k, d: 0.002)
    from adaptive_apex.testing.forward_exposure import combine_legs, score_from_path
    from adaptive_apex.testing.t1_paper import PAPER_WEIGHT
    assert rec["score"] == score_from_path(path, weight=PAPER_WEIGHT)["score"]
    assert path[-1][1] != pytest.approx(combine_legs(pts)[-1][1])     # not the R-CL-26 mean
    assert t1.is_basket_hold({"family": "buy_and_hold", "instruments": list(legs)})


def test_p6_twin_a_single_or_timing_row_is_not_a_basket():
    import scripts.t1_paper_run as t1
    assert not t1.is_basket_hold({"family": "buy_and_hold", "instrument": "BTC-USD.CC"})
    assert not t1.is_basket_hold({"family": "trend", "instruments": ["A.US", "B.US", "C.US"]})


def test_the_loop_passes_the_live_requirements_to_the_stage():
    """BUILT-NOT-WIRED guard: the standing loop constructs the stage with the
    requirements read from Kraken's cached pairs, so (7) and (3'') run live."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("_PREMIUM = PremiumStage(")
    j = src.index("except Exception as exc:", i)
    assert "requirements=_basket_hold.Requirements.from_cache(" in src[i:j]
