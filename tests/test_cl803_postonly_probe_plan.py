"""F206 / CL-803: the post-only fact probe plans four acts and can place none of them.

`scripts/postonly_probe_run.py` has no live arm by design: a live resting order is Hussain's to allow
(R-CL803-1). These tests pin that, the plan's prices against the touch, and that every request the plan
emits is one the adapter's new path (4b25b213) accepts. No test reaches a venue.
"""
from __future__ import annotations

import ast
import importlib.util
import pathlib

import pytest

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "postonly_probe_run.py"
_spec = importlib.util.spec_from_file_location("postonly_probe_run", SCRIPT)
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

#: A book and parameters for the tests only. None is a recommended figure.
BOOK = dict(bid=47097.1, ask=47100.4, notional_gbp=7.0, price_decimals=1, ordermin=0.00006,
            far_pct=5.0, expire_s=60, rest_s=300, touch_timeout_s=120)


class _Fake(LiveKrakenAdapter):
    def __init__(self):
        super().__init__({"api_key": "k", "api_secret": "a2V5", "symbols": ("BTC-GBP",)})
        self.calls = []

    def _private_request(self, path, data=None):
        self.calls.append((path, dict(data or {})))
        return {"descr": {"order": "validated"}}

    def _public_request(self, path):
        return {"XXBTZGBP": {"pair_decimals": 1, "ordermin": "0.00006"}}


def _plan(**over):
    return P.plan_acts(**{**BOOK, **over})


def test_the_plan_is_four_post_only_buys_each_stamped_validate():
    acts = _plan()
    assert [a["act"] for a in acts] == ["expire", "cancel", "match", "touch"]
    for a in acts:
        r = a["request"]
        assert r["validate"] is True and r["post_only"] is True
        assert r["order_type"] == "LIMIT" and r["side"] == "BUY" and r["symbol"] == "BTC-GBP"
        assert r["quantity"] == round(7.0 / 47100.4, 8)


def test_the_far_orders_sit_the_stated_distance_below_the_bid_rounded_away_from_it():
    acts = {a["act"]: a for a in _plan()}
    far = acts["expire"]["request"]["price"]
    assert far == 44742.2 and far <= 47097.1 * 0.95          # floored, never toward the touch
    assert acts["cancel"]["request"]["price"] == far
    assert acts["expire"]["request"]["tif"] == "GTD"
    assert acts["expire"]["request"]["expire_after_s"] == 60
    assert acts["cancel"]["request"]["tif"] == "GTC" and acts["cancel"]["cancel_after_s"] == 300
    assert "expire_after_s" not in acts["cancel"]["request"]


def test_the_matching_act_is_priced_at_the_ask_and_the_touch_act_at_the_bid():
    acts = {a["act"]: a for a in _plan()}
    assert acts["match"]["request"]["price"] == 47100.4
    assert acts["touch"]["request"]["price"] == 47097.1
    assert acts["touch"]["request"]["expire_after_s"] == 120
    assert acts["touch"]["expects_fill"] is None and acts["match"]["expects_fill"] is False


def test_plant_a_plan_is_refused_where_it_cannot_be_honest():
    for over, word in (({"bid": 47100.5}, "book"), ({"far_pct": 0.0}, "far_pct"),
                       ({"far_pct": 100.0}, "far_pct"), ({"expire_s": 0}, "expire_s"),
                       ({"rest_s": 2.5}, "rest_s"), ({"notional_gbp": 2.0}, "minimum"),
                       ({"bid": 47097.15, "far_pct": 1e-7}, "not below")):
        with pytest.raises(P.ProbePlanRefused, match=word):
            _plan(**over)


def test_every_planned_request_is_one_the_adapter_sends_validate_only():
    a = _Fake()
    out = P.validate_acts(a, _plan())
    assert [o["status"] for o in out] == ["VALIDATED_NOT_SUBMITTED"] * 4
    assert len(a.calls) == 4
    for path, data in a.calls:
        assert path == "AddOrder" and data["validate"] == "true"
        assert data["oflags"] == "post" and data["ordertype"] == "limit"
    assert a.calls[0][1]["timeinforce"] == "GTD" and a.calls[0][1]["expiretm"] == "+60"
    assert a.calls[1][1]["timeinforce"] == "GTC" and "expiretm" not in a.calls[1][1]


def test_plant_a_request_that_lost_its_validate_stamp_is_refused_and_nothing_is_sent():
    a = _Fake()
    acts = _plan()
    acts[2]["request"]["validate"] = False
    with pytest.raises(P.ProbePlanRefused, match="validate"):
        P.validate_acts(a, acts[2:])
    assert a.calls == []


def test_a_venue_refusal_is_recorded_as_the_reading_not_raised():
    class _Refusing(_Fake):
        def _private_request(self, path, data=None):
            raise RuntimeError("EOrder:Invalid order")
    out = P.validate_acts(_Refusing(), _plan()[:1])
    assert out[0]["status"] == "REFUSED" and "Invalid order" in out[0]["error"]


def test_the_script_has_no_live_arm():
    src = SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(src)
    flags = [a.value for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", "") == "add_argument"
             for a in n.args if isinstance(a, ast.Constant)]
    assert "--live" not in flags and not any("live" in f for f in flags)
    # every order request the file builds is built by `order`, which stamps validate True
    assert src.count('"validate": True') == 1
    assert "cancel_order(" not in src


def test_the_script_is_gated_as_an_order_sender_before_its_adapter_exists():
    # F105 / CL-919: validate-only is not an exemption. The registered live root, then the venue account's
    # anchored lock, then (in another function) the adapter; and the lock is released on every exit.
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    main = ast.unparse(fns["main"])
    assert main.index("require_live_root(") < main.index("AccountLock(") < main.index("_probe(args)")
    assert "lock_dir=str(money_path.paths('live').lock_dir)" in main
    assert "LiveKrakenAdapter" not in main and "LiveKrakenAdapter(" in ast.unparse(fns["_probe"])
    tries = [n for n in ast.walk(fns["main"]) if isinstance(n, ast.Try)]
    assert tries and "lock.release()" in ast.unparse(tries[0].finalbody[0])


def test_the_money_path_census_reads_the_script_gated_and_locked():
    import sys
    sys.path.insert(0, str(SCRIPT.parent))
    import mc_f105_money_path_root as g
    found = g.sender_census(g._read_now)
    assert found["scripts/postonly_probe_run.py"] == {"gated": True, "anchored_lock": True}


def test_off_the_registered_root_the_script_stops_before_any_lock_or_adapter(monkeypatch):
    from adaptive_apex.runtime import account_lock, money_path

    def refuse(entry_point, *a, **k):
        raise money_path.NotLiveRoot(f"{entry_point}: planted copy")
    monkeypatch.setattr(money_path, "require_live_root", refuse)
    monkeypatch.setattr(account_lock, "AccountLock",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("lock reached")))
    with pytest.raises(money_path.NotLiveRoot, match="planted copy"):
        P.main(["--as-of", "2026-11-20", "--notional-gbp", "7", "--far-pct", "5", "--expire-s", "300",
                "--rest-s", "300", "--touch-timeout-s", "300"])
