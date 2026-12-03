"""F176 / CL-765: a hold basket's member fee is priced at the member's own
notional (USD 5,000 / B) and charged on the basket's own entry and exit, the
first and last COMMON dates (research/R-CL765-basket-member-cost.md; ruled
into F176, ledger d4f63f7a).

RED plants (fail before CL-765):
  * the basket is judged at the mean of its members' N/B registry fees, not
    at the loop's full-notional cost;
  * a member whose own first bar precedes the common window still pays its
    entry fee, on the basket's first common date;
  * the basket's cost block records each member at N/B;
  * a basket with a member the registry cannot price is refused and recorded,
    never judged at a default.
GREEN twin (passes before and after): a SINGLE_NAME nomination is judged at
the member's own loop cost, unchanged.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from adaptive_apex.research import basket_lane as bl
from adaptive_apex.research import bucket_verdict as bv
from adaptive_apex.research import cell_cost as cc
from adaptive_apex.research import creation_route
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import premium_stage as ps

from datetime import date

ON = "2026-11-17"
MEMBERS = ("AMD.US", "COST.US", "LIN.US")
LOOP_COST = 0.001


def _series(n, start=0, drift=0.0004, base=100.0, phase=0):
    out, v = [], base
    for k in range(start, start + n):
        v *= math.exp(drift + (0.01 if (k + phase) % 2 else -0.01))
        out.append((f"d{k:05d}", float(f"{v:.6f}")))
    return out


def _reading(kind, members):
    return SimpleNamespace(
        verdict=bv.BUCKET_WIDE if kind == bv.NOMINATE_BASKET else bv.SINGLE_NAME,
        loo_ratio=None, loo_member=None, equal_means_test=None, equal_means_p=None,
        basket_psr=0.9, readings={}, reason="stub",
        nomination=bv.Nomination(route=creation_route.BUCKET_VERDICT, kind=kind,
                                 members=tuple(members)))


def _stage(tmp_path, monkeypatch, members, kind, captured):
    monkeypatch.setattr(ps.bv, "MIN_BARS", 30, raising=False)
    monkeypatch.setattr(ps.bv, "read", lambda R, m, seed: _reading(kind, m if kind == bv.NOMINATE_BASKET else m[:1]))
    st = ps.PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                         failures_path=tmp_path / "failures.jsonl",
                         bucket_record=tmp_path / "bucket.jsonl", run_on=ON, seed=1,
                         bucket_of={s: "b1" for s in members}, log=lambda *_: None,
                         asset_class_of=lambda s: hr.EQUITY)
    monkeypatch.setattr(st, "_nominate_and_judge", lambda **kw: captured.append(kw))
    return st


def _observe(st, members, starts):
    for j, (sym, s0) in enumerate(zip(members, starts)):
        ser = _series(400 - s0, start=s0, phase=j)
        st.observe(sym=sym, interval="1d", series=ser, cost=LOOP_COST,
                   labels={d: ("LOW_VOLATILITY_RANGE", "FILTERED") for d, _ in ser})


def _n_b_fee(sym, b, px):
    r = bl.member_cost(sym, basket_size=b, on=date(2026, 11, 17), share_price_usd=px)
    assert r.priced
    return r.round_trip


def test_the_basket_is_judged_at_its_members_n_over_b_fees(tmp_path, monkeypatch):
    cap = []
    st = _stage(tmp_path, monkeypatch, MEMBERS, bv.NOMINATE_BASKET, cap)
    _observe(st, MEMBERS, (0, 0, 0))
    st.sweep_end()
    assert len(cap) == 1
    want = sum(_n_b_fee(m, 3, st._last_px[m]) for m in MEMBERS) / 3
    assert cap[0]["cost"] == pytest.approx(want)
    assert cap[0]["cost"] != pytest.approx(LOOP_COST)


def test_an_early_member_pays_its_entry_fee_on_the_common_window(tmp_path, monkeypatch):
    """AMD's own first bar is 100 bars before the common window. Its entry
    fee must sit on the basket's first common date, not on a bar R drops."""
    cap = []
    st = _stage(tmp_path, monkeypatch, MEMBERS, bv.NOMINATE_BASKET, cap)
    _observe(st, MEMBERS, (0, 100, 100))
    st.sweep_end()
    k = cap[0]
    d0 = k["dev_dates"][0]
    fees = {m: _n_b_fee(m, 3, st._last_px[m]) for m in MEMBERS}
    # ~~gross0 = mean of the members' log returns; dev[0] == gross0 - mean fee / 2~~ and the same
    # on the last bar: the geometric object F115 / CL-401 replaced (R-CL401-1 (4), RULED, addendum
    # 1588). The basket is now 1/N of SIMPLE returns: on its first common bar each member's own
    # half fee still sits on that bar, inside the member's return.
    want0 = math.log(sum(math.exp(dict(st._gross[m])[d0] - fees[m] / 2) for m in MEMBERS) / 3)
    assert k["dev"][0] == pytest.approx(want0)
    from adaptive_apex.research import basket_hold as bh
    import numpy as np
    dates = k["dev_dates"] + k["held_dates"]
    G = np.array([[dict(st._gross[m])[d] for d in dates] for m in MEMBERS])
    want = bh.judge_returns(G, [fees[m] for m in MEMBERS]).returns
    assert k["held"][-1] == pytest.approx(want[-1])
    G[:, -1] += np.array([fees[m] for m in MEMBERS]) / 2               # the exit half not charged
    no_exit = bh.judge_returns(G, [fees[m] for m in MEMBERS]).returns[-1]
    assert k["held"][-1] < no_exit - min(fees.values()) / 4            # the exit half IS charged


def test_the_basket_cost_block_records_each_member_at_n_over_b(tmp_path, monkeypatch):
    st = ps.PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "p.jsonl",
                         failures_path=tmp_path / "f.jsonl", bucket_record=tmp_path / "b.jsonl",
                         run_on=ON, seed=1, bucket_of={}, log=lambda *_: None,
                         asset_class_of=lambda s: hr.EQUITY)
    st._member_fees[tuple(MEMBERS)] = {m: 0.002 for m in MEMBERS}
    blk = st._cost_block(0.002, MEMBERS)
    assert blk["source"] == "basket-member-notional"
    for m in MEMBERS:
        assert blk["members"][m]["notional_usd"] == pytest.approx(cc.CREATION_NOTIONAL_USD / 3)


def test_an_unpriced_member_refuses_the_basket(tmp_path, monkeypatch):
    members = ("AMD.US", "COST.US", "ZZZNOTREGISTERED.US")
    cap = []
    st = _stage(tmp_path, monkeypatch, members, bv.NOMINATE_BASKET, cap)
    _observe(st, members, (0, 0, 0))
    rows = st.sweep_end()
    assert cap == []
    refused = [r for r in rows if r.get("kind") == ps.BASKET_REFUSED_UNPRICED]
    assert refused and refused[0]["unpriced"] == ["ZZZNOTREGISTERED.US"]


def test_a_single_name_nomination_keeps_its_own_loop_cost(tmp_path, monkeypatch):
    cap = []
    st = _stage(tmp_path, monkeypatch, MEMBERS, bv.NOMINATE_MEMBER, cap)
    _observe(st, MEMBERS, (0, 0, 0))
    st.sweep_end()
    assert len(cap) == 1 and cap[0]["cost"] == pytest.approx(LOOP_COST)
