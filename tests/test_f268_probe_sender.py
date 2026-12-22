"""F268 / CL-1208, CL-1209 — the weekly probe's sender (`scripts/crypto_probe_run.py`)
re-sent a market SELL when anything after an ACCEPTED SELL raised (a failed status read
sent a second SELL, up to three), and its four safety checks were bare `assert`s, which
Python removes under -O. Note: research/R-F268-probe-sender.md. No network, no wall
clock, no sleep (S8): every venue and store is a fake."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import types

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import crypto_probe_run as cpr  # noqa: E402


class Kraken:
    def __init__(self, cfg=None, *, status_raises_for=(), submit_raises=None, gbp=1000.0):
        self.orders, self.status_raises_for = [], set(status_raises_for)
        self.submit_raises, self.gbp = submit_raises, gbp

    def connect(self):
        return {"ok": True}

    def verify_credentials(self):
        return {"ZGBP": self.gbp}

    def get_latest_market_event(self, symbol):
        return {"ask": 70000.0, "bid": 69990.0}

    def submit_order(self, req):
        if req.get("validate"):
            return {"status": "validated"}
        if req["side"] == "SELL" and self.submit_raises is not None:
            raise self.submit_raises
        self.orders.append((req["side"], req["quantity"]))
        return {"order_id": f"O{len(self.orders)}", "status": "OPEN"}

    def get_order_status(self, oid):
        if oid in self.status_raises_for:
            raise TimeoutError("status read timed out")
        return {"status": "CLOSED", "filled_quantity": 0.0001, "avg_fill_price": 70000.0,
                "fee": 0.0}

    def get_order_fills(self, oid):
        return []


@pytest.fixture
def probe(tmp_path, monkeypatch):
    (tmp_path / "data" / "compliance").mkdir(parents=True)
    (tmp_path / "data" / "compliance" / "authority_signoff.json").write_text(
        json.dumps({"classes_covered": ["spot_crypto"]}), encoding="utf-8")
    monkeypatch.setattr(cpr, "REPO", tmp_path)
    monkeypatch.setattr(cpr, "OUT", tmp_path)
    monkeypatch.setattr(cpr, "_env", lambda: {"KRAKEN_API_KEY": "k", "KRAKEN_API_SECRET": "s"})
    monkeypatch.setattr(cpr.time, "sleep", lambda s: None)
    monkeypatch.setattr(cpr.money_path, "paths", lambda *a, **k: types.SimpleNamespace(
        kill_switch=tmp_path / "ks.json"))
    state = {"ks": {"enabled": True, "fail_closed": False, "status": "ARMED"}}

    class KS:
        def __init__(self, path):
            pass

        def check_settled(self):
            return dict(state["ks"])

    monkeypatch.setattr(cpr, "KillSwitch", KS)
    from adaptive_apex.runtime import kill_switch as ksm
    monkeypatch.setattr(ksm, "order_reading", lambda *a, **k: dict(state["ks"]))
    made = {}

    def run(**kw):
        monkeypatch.setattr(cpr, "LiveKrakenAdapter",
                            lambda cfg: made.setdefault("a", Kraken(cfg, **kw)))
        made.pop("a", None)
        try:
            rc = cpr._probe(types.SimpleNamespace(live=True, as_of="2026-12-22"))
        finally:
            pass
        return rc, made.get("a")

    run.state = state
    run.out = tmp_path
    return run


def _rows(out):
    p = out / "live_orders.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# ---- CL-1208: an accepted SELL is never sent again -------------------------

def test_plant_cl1208_a_failed_status_read_after_an_accepted_sell_sends_no_second_sell(probe):
    rc, a = probe(status_raises_for={"O2"})
    sells = [o for o in a.orders if o[0] == "SELL"]
    assert len(sells) == 1, a.orders
    assert rc != 0
    assert any(r.get("leg") == "SELL" and "UNREAD" in str(r.get("status")) for r in _rows(probe.out))


def test_plant_cl1208_an_ambiguous_submit_is_not_resent(probe):
    rc, a = probe(submit_raises=TimeoutError("read timed out after send"))
    assert rc != 0
    assert any("UNKNOWN" in str(r.get("status")) for r in _rows(probe.out)), _rows(probe.out)


def test_twin_cl1208_a_clean_round_trip_sends_one_sell(probe):
    rc, a = probe()
    assert rc == 0 and [o[0] for o in a.orders] == ["BUY", "SELL"]


# ---- CL-1209: the guards hold under -O -------------------------------------

def test_plant_cl1209_no_guard_is_a_bare_assert():
    import ast
    tree = ast.parse((REPO / "scripts" / "crypto_probe_run.py").read_text(encoding="utf-8"))
    asserts = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Assert)]
    assert asserts == [], f"bare asserts at lines {asserts}: removed under -O"


@pytest.mark.parametrize("flag", [[], ["-O"]])
def test_plant_cl1209_a_halted_switch_halts_with_and_without_O(flag, tmp_path):
    """The audit's fixture, in a child interpreter: the switch reads HALTED;
    the probe must send nothing whether or not -O strips asserts."""
    code = "\n".join([
        "import sys, types, json, pathlib",
        "sys.path.insert(0, r'%s')" % str(REPO),
        "sys.path.insert(0, r'%s')" % str(REPO / "scripts"),
        "import crypto_probe_run as c",
        "c.money_path.paths = lambda *a, **k: types.SimpleNamespace(kill_switch=pathlib.Path('x'))",
        "c.KillSwitch = lambda p: types.SimpleNamespace(check_settled=lambda: "
        "{'enabled': False, 'fail_closed': True, 'status': 'HALTED'})",
        "sent = []",
        "class K:",
        "    def __init__(s, cfg): pass",
        "    def connect(s): pass",
        "    def verify_credentials(s): return {'ZGBP': 1000}",
        "    def get_latest_market_event(s, x): return {'ask': 1.0, 'bid': 1.0}",
        "    def submit_order(s, r):",
        "        sent.append(r)",
        "        return {'order_id': 'O', 'status': 'validated'}",
        "c.LiveKrakenAdapter = K",
        "c._env = lambda: {'KRAKEN_API_KEY': 'k', 'KRAKEN_API_SECRET': 's'}",
        "try:",
        "    c._probe(types.SimpleNamespace(live=False, as_of='2026-12-22'))",
        "except BaseException as e:",
        "    print('HALT', type(e).__name__)",
        "print('SENT', len(sent))",
    ])
    (tmp_path / "data" / "compliance").mkdir(parents=True)
    (tmp_path / "data" / "compliance" / "authority_signoff.json").write_text(
        json.dumps({"classes_covered": ["spot_crypto"]}), encoding="utf-8")
    code = code.replace("c.LiveKrakenAdapter = K",
                        "c.LiveKrakenAdapter = K\nc.REPO = pathlib.Path('.').resolve()")
    out = subprocess.run([sys.executable, *flag, "-c", code], capture_output=True, text=True,
                         cwd=str(tmp_path), timeout=120)
    assert "SENT 0" in out.stdout, (out.stdout, out.stderr[-800:])
    assert "HALT" in out.stdout


def test_twin_cl1209_an_armed_switch_passes_the_guards(probe):
    rc, a = probe()
    assert rc == 0
