"""F57 ISUS-RESEARCH-PROXY (fault CL-164, 2026-10-09).

THE GAP (R3). `t0_parity.SERIES_SPEC` substituted SPY.US (USD, S&P 500) for
ISUS (GBX, MSCI USA Islamic) with no stated basis, and nothing recorded how
far the two differ, so BH-ISUS-001's T1 score was published on the substitute
with nothing beside it. The fix: the declaration carries its basis, its role
and the trade route it stands in for; `proxy_fidelity` replays the REAL paper
engine on the research object, on it in the account currency and on the
trade route, and the tester writes that shadow every cycle. Which series T1
SCORES on is ruling R-F57-1 (HALT class 7) and is not changed here — pinned
below.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import proxy_fidelity as pf          # noqa: E402
from adaptive_apex.testing import t0_parity                     # noqa: E402
from adaptive_apex.testing.t1_paper import (                    # noqa: E402
    running_score_record, step_paper)

ROUTE = {"symbol": "R.LSE", "field": "adjusted_close", "currency": "GBX",
         "account_currency": "GBP", "research_symbol": "P.US",
         "research_field": "adjusted_close", "research_currency": "USD"}


def _bdays(n, start=dt.date(2024, 1, 1)):
    d, out = start, []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(seed=3, n=260):
    rng = random.Random(seed)
    ds = _bdays(n)
    px, fx, proxy, gbpusd = 100.0, 1.3, [], []
    for d in ds:
        px *= math.exp(rng.gauss(0.0004, 0.011))
        fx *= math.exp(rng.gauss(0.0, 0.006))
        proxy.append((d, px))
        gbpusd.append((d, fx))
    route = [(d, p / f * 100) for (d, p), (_, f) in zip(proxy, gbpusd)]
    return ds, proxy, gbpusd, route


def _row(proxy, own, fx, admitted, **kw):
    return pf.fidelity_row(
        strategy_id="S", family="buy_and_hold", instrument="INST", params={},
        cost_side=0.000551, admitted_on=admitted, route=ROUTE,
        research=proxy, own=own, fx=fx, live_score=None,
        as_of=proxy[-1][0], fit_since=proxy[0][0], **kw)


# ---- the declaration -----------------------------------------------------

def test_the_declaration_states_its_basis_role_and_trade_route():
    spec = t0_parity.SERIES_SPEC["ISUS"]
    assert spec["role"] == "research_object"
    assert "addendum 130" in spec["basis"] and "f5b446f" in spec["basis"]
    assert spec["trade_route"] == {"symbol": "ISUS.LSE",
                                   "field": "adjusted_close",
                                   "currency": "GBX",
                                   "account_currency": "GBP"}


def test_the_series_t1_scores_on_is_unchanged_pending_ruling_r_f57_1():
    """HALT class 7: the fix adds keys and moves no series. What every fetch
    reads from the entry — `symbol` and `field` — is what it was."""
    spec = t0_parity.SERIES_SPEC["ISUS"]
    assert (spec["symbol"], spec["field"]) == ("SPY.US", "adjusted_close")
    assert t0_parity.research_symbol("ISUS") == ("SPY.US", True)


def test_trade_route_reads_the_declaration_and_is_none_when_undeclared():
    r = t0_parity.trade_route("ISUS")
    assert r["symbol"] == "ISUS.LSE" and r["research_symbol"] == "SPY.US"
    assert r["research_currency"] == "USD" and r["account_currency"] == "GBP"
    assert t0_parity.trade_route("AMD.US") is None
    # a copy: a caller cannot edit the declaration through it
    r["symbol"] = "X"
    assert t0_parity.SERIES_SPEC["ISUS"]["trade_route"]["symbol"] == "ISUS.LSE"


# ---- the conversion and the fit -----------------------------------------

def test_usd_to_gbp_divides_by_gbpusd_as_of_each_bar_and_drops_unpriced():
    s = [("2026-01-01", 130.0), ("2026-01-02", 130.0), ("2026-01-05", 140.0)]
    fx = [("2026-01-02", 1.30), ("2026-01-04", 1.40)]
    out = pf.to_account_currency(s, currency="USD", account_currency="GBP",
                                 fx=fx, fx_pair="GBPUSD")
    assert out == [("2026-01-02", 100.0), ("2026-01-05", 100.0)]
    assert pf.to_account_currency(s, currency="GBX",
                                  account_currency="GBP") == s
    with pytest.raises(pf.FidelityMisuse):
        pf.to_account_currency(s, currency="EUR", account_currency="GBP",
                               fx=fx, fx_pair="EURGBP")


def test_weekly_fit_of_a_series_to_itself_is_perfect_and_short_samples_refuse():
    _, proxy, _, _ = _world()
    f = pf.weekly_fit(proxy, proxy)
    assert abs(f["corr"] - 1) < 1e-12 and f["tracking_error"] < 1e-12
    assert abs(f["drift"]) < 1e-12 and f["n_weeks"] >= pf.MIN_WEEKS
    short = pf.weekly_fit(proxy[:60], proxy[:60])
    assert "corr" not in short and "floor" in short["reason"]


# ---- the shadows ---------------------------------------------------------

def test_a_route_that_is_the_proxy_in_gbp_agrees_with_the_account_ccy_shadow():
    ds, proxy, fx, route = _world()
    r = _row(proxy, route, fx, ds[200])
    sh = r["shadows"]
    assert r["status"] == "MEASURED"
    assert sh["research_object_account_ccy"]["score"] == pytest.approx(
        sh["trade_route"]["score"], abs=1e-9)
    # the USD shadow omits the currency leg, so it differs
    assert abs(sh["research_object"]["score"]
               - sh["trade_route"]["score"]) > 1e-3
    assert r["decides"].startswith("nothing")


def test_a_stale_or_absent_route_is_unmeasured_never_a_number():
    ds, proxy, fx, route = _world()
    last = dt.date.fromisoformat(proxy[-1][0])
    cut = (last - dt.timedelta(days=20)).isoformat()
    r = _row(proxy, [x for x in route if x[0] <= cut], fx, ds[200])
    assert r["status"] == "UNMEASURED" and "STALE" in r["reason"]
    assert "shadows" not in r
    assert _row(proxy, [], fx, ds[200])["status"] == "UNMEASURED"


def _live(proxy, admitted, tmp_path, collapsed):
    state, tele = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    kw = dict(strategy_id="S", family="buy_and_hold", instrument="INST",
              params={}, cost_side=0.000551, start_after=admitted)
    i0 = [d for d, _ in proxy].index(admitted)
    stops = ((i0 + 2, i0 + 9, len(proxy)) if collapsed
             else range(i0 + 1, len(proxy) + 1))
    for upto in stops:
        step_paper(state, tele, series=proxy[:upto], **kw)
    rows = [json.loads(l) for l in state.read_text(encoding="utf-8")
            .splitlines() if l.strip()]
    if collapsed:
        rows = [{k: v for k, v in r.items() if k != "bar_equity"}
                if i == 1 else r for i, r in enumerate(rows)]
    return running_score_record(rows, "S")


def test_the_research_shadow_reproduces_a_bar_by_bar_live_store(tmp_path):
    ds, proxy, fx, route = _world()
    live = _live(proxy, ds[200], tmp_path, collapsed=False)
    chk = _row(proxy, route, fx, ds[200],
               live_record=live)["live_vs_research_shadow"]
    assert chk["reproduced"] is True and chk["why"] is None


def test_a_collapsed_live_store_is_named_as_not_reproduced(tmp_path):
    """BH-ISUS-001's store stepped 09-01 -> 09-10 in one call before per-bar
    points existed: 22 bar points where the series holds 28."""
    ds, proxy, fx, route = _world()
    live = _live(proxy, ds[200], tmp_path, collapsed=True)
    chk = _row(proxy, route, fx, ds[200],
               live_record=live)["live_vs_research_shadow"]
    assert chk["reproduced"] is False
    assert chk["live_n_points"] < chk["shadow_n_points"]
    assert "different bar path" in chk["why"]


def test_a_one_bar_late_route_does_not_read_as_a_different_bar_path(tmp_path):
    ds, proxy, fx, route = _world()
    live = _live(proxy, ds[200], tmp_path, collapsed=False)
    r = _row(proxy, route[:-1], fx, ds[200], live_record=live)
    assert r["compared_to"] == route[-2][0]
    assert r["live_vs_research_shadow"]["reproduced"] is True


# ---- the store -----------------------------------------------------------

def test_append_once_skips_a_repeat_and_appends_a_change(tmp_path):
    p = tmp_path / "pf.jsonl"
    row = {"strategy_id": "S", "as_of": "2026-10-09", "status": "MEASURED",
           "compared_to": "2026-10-08",
           "score_gap_research_minus_trade_route": -2.0}
    assert pf.append_once(p, row) is True
    assert pf.append_once(p, dict(row)) is False
    assert pf.append_once(p, dict(row, compared_to="2026-10-09")) is True
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2


def test_no_decision_path_reads_the_fidelity_store():
    """Shadow by construction: the store's name appears only in its writer,
    its library, the loop that calls the writer, the gate and this test."""
    allowed = {"scripts/measure_proxy_fidelity.py",
               "adaptive_apex/testing/proxy_fidelity.py",
               "scripts/loop_tester.py", "scripts/mc_f57_proxy_fidelity.py",
               "tests/test_f57_isus_research_proxy.py"}
    hits = set()
    for root in ("adaptive_apex", "scripts", "tools"):
        for f in (REPO / root).rglob("*.py"):
            if "proxy_fidelity.jsonl" in f.read_text(encoding="utf-8",
                                                     errors="replace"):
                hits.add(f.relative_to(REPO).as_posix())
    assert hits <= allowed, hits - allowed


def test_the_new_modules_do_not_read_series_spec_by_hand():
    for rel in ("adaptive_apex/testing/proxy_fidelity.py",
                "scripts/measure_proxy_fidelity.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        code = "\n".join(l for l in src.splitlines()
                         if not l.lstrip().startswith(("#", '"', "`")))
        assert "SERIES_SPEC[" not in code and "SERIES_SPEC.get" not in code


def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_f57_proxy_fidelity.py"))
    assert r24.conforms(decl) == []
    assert len(decl["red"]) == 5


def test_the_tester_loop_writes_the_shadow_after_its_stations_and_survives_failure():
    src = (REPO / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    body = src[src.index("def one_cycle("):]
    s, m = body.index("run_stations(on)"), body.index("measure_registry(on)")
    assert s < m < body.index("_progress(row)")
    assert 'row["proxy_fidelity"] = {"error"' in body
