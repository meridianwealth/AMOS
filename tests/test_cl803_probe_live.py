"""F206 / CL-803, R-CL803-1 RULED (ec880505): the live arm's wiring, tested against a fake Kraken adapter.

The runner's own behaviour is pinned by tests/test_cl803_probe_runner.py and scored by
scripts/mc_cl803_probe_runner.py; this file pins only what scripts/postonly_probe_live.py adds: the
error and status mapping, the client-id mapping, and the preflight refusals. No network is used.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import postonly_probe_live as L  # noqa: E402
from adaptive_apex.execution import postonly_probe_runner as R  # noqa: E402
from adaptive_apex.execution.venue_errors import kraken_error, SUBMIT  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Journal:
    def __init__(self):
        self.r = []

    def append(self, row):
        self.r.append(row)

    def rows(self):
        return list(self.r)


class FakeAdapter:
    """Kraken-shaped answers: a post-only BUY rests, a crossing post-only is cancelled by the venue,
    a GTD expires, a market sell fills at once. Only the adapter methods the live arm calls."""

    def __init__(self, clock, open_orders=(), status="online", touch_fills=True):
        self.clock = clock
        self.open = list(open_orders)
        self.status = status
        self.orders = {}
        self.deadman = []
        self.n = 0
        self.touch_fills = touch_fills

    def system_status(self):
        return {"status": self.status}

    def list_open_orders(self, symbol=None):
        return list(self.open)

    def get_latest_market_event(self, symbol):
        return {"bid": 50000.0, "ask": 50001.0}

    def cancel_all_orders_after(self, t):
        self.deadman.append((self.clock.now(), t))
        return {}

    def submit_order(self, req):
        assert len(req["client_order_id"]) == 32
        self.n += 1
        oid = f"O{self.n}"
        o = {"order_id": oid, "req": req, "t0": self.clock.now(), "status": "OPEN", "filled": 0.0,
             "cl": req["client_order_id"]}
        if req["side"] == "SELL":
            o.update(status="FILLED", filled=req["quantity"])
        elif req.get("post_only") and req["price"] >= 50001.0:
            o.update(status="CANCELLED", reason="Post only order")
        self.orders[oid] = o
        return {"order_id": oid, "status": "SUBMITTED"}

    def _tick(self, o):
        if o["status"] != "OPEN":
            return
        age = self.clock.now() - o["t0"]
        r = o["req"]
        if self.touch_fills and r["price"] == 50000.0 and age >= 30:
            o.update(status="FILLED", filled=r["quantity"])
        elif r.get("tif") == "GTD" and age >= r["expire_after_s"]:
            o["status"] = "EXPIRED"

    def find_order_by_client_id(self, cid):
        for o in self.orders.values():
            if o["cl"] == cid:
                self._tick(o)
                px = o["req"].get("price") or 50000.0
                return {"order_id": o["order_id"], "status": o["status"], "raw_status": o["status"].lower(),
                        "filled_quantity": o["filled"], "avg_fill_price": px if o["filled"] else 0.0,
                        "notional_cost": o["filled"] * px,
                        "fee": o["filled"] * px * (0.004 if o["req"].get("post_only") else 0.008),
                        "side": o["req"]["side"].lower(), "order_type": o["req"]["order_type"],
                        "post_only": bool(o["req"].get("post_only")), "reason": o.get("reason")}
        return None

    def cancel_order(self, oid):
        o = self.orders[oid]
        if o["status"] != "OPEN":
            raise kraken_error(["EOrder:Unknown order"], "CANCEL")
        o["status"] = "CANCELLED"
        return {"order_id": oid, "status": "CANCELLED", "count": 1, "pending": False}


def _run(adapter, clock, journal=None):
    return L.run(adapter, run_id="T1", journal=journal or Journal(), clock=clock, price_decimals=1)


def test_a_full_run_walks_the_four_acts_and_reads_the_fee_rate():
    c = Clock()
    a = FakeAdapter(c)
    out = _run(a, c)
    assert [x for x, _ in out["acts"]] == ["expire", "cancel", "match", "touch"]
    assert dict(out["acts"])["match"] == "accepted_then_canceled"
    assert out["held"] == 0 and not out["stranded"] and out["orders_sent"] <= 6
    rates = {f["ref"]: f["fee_bps"] for f in out["fees"]}
    assert rates["T1-touch"] == 40.0                    # the maker answer, read from fee / cost
    assert a.deadman[-1][1] == 0                         # disarmed at the end, nothing resting


def test_preflight_refuses_when_the_account_has_an_open_order():
    c = Clock()
    a = FakeAdapter(c, open_orders=[{"order_id": "X"}])
    with pytest.raises(L.ProbeRefused):
        _run(a, c)
    assert a.orders == {} and a.deadman == []


def test_preflight_refuses_when_the_venue_is_not_online():
    c = Clock()
    a = FakeAdapter(c, status="cancel_only")
    with pytest.raises(L.ProbeRefused):
        _run(a, c)
    assert a.orders == {}


def test_a_restart_skips_preflight_and_reconciles():
    c = Clock()
    a = FakeAdapter(c)
    j = Journal()
    j.append({"run_id": "T1", "t": 0.0, "kind": "start"})
    a.open = [{"order_id": "X"}]                         # a restart must not be blocked by its own order
    out = _run(a, c, j)
    assert out["restart"] and out["stop_reason"] == "restart: reconciled and stopped"
    assert a.orders == {}


@pytest.mark.parametrize("codes,kind", [
    (["EAPI:Rate limit exceeded"], R.VenueRateLimited),
    (["EService:Market in cancel_only mode"], R.VenueCancelOnly),
    (["EService:Deadline elapsed"], R.VenueLostAnswer),
    (["EOrder:Insufficient funds"], R.VenueRefused),
])
def test_submit_errors_map_to_the_runners_terms(codes, kind):
    assert isinstance(L.map_submit_error(kraken_error(codes, SUBMIT)), kind)


def test_a_transport_failure_is_a_lost_answer_and_an_adapter_refusal_is_not():
    assert isinstance(L.map_submit_error(TimeoutError("read timed out")), R.VenueLostAnswer)
    assert isinstance(L.map_submit_error(ValueError("off tick")), R.VenueError)


def test_the_client_id_is_deterministic_and_kraken_shaped():
    assert L.LiveVenue.cid("P1-expire") == L.LiveVenue.cid("P1-expire")
    assert len(L.LiveVenue.cid("P1-expire")) == 32
    assert L.LiveVenue.cid("P1-expire") != L.LiveVenue.cid("P1-cancel")


def test_the_file_journal_appends_through_the_real_append_line(tmp_path):
    """The first live run crashed at FileJournal's first row: the tests above used a stub journal and
    never called the real `locked_append.append_line`, which refuses a row holding a newline.
    RED at 536447d0."""
    j = L.FileJournal(tmp_path / "P1.jsonl")
    j.append({"run_id": "P1", "t": 0.0, "kind": "start", "note": "a value with\na newline"})
    j.append({"run_id": "P1", "t": 1.0, "kind": "end"})
    rows = j.rows()
    assert [r["kind"] for r in rows] == ["start", "end"]
    assert rows[0]["note"] == "a value with\na newline"
    assert len((tmp_path / "P1.jsonl").read_bytes().splitlines()) == 2


def test_a_full_run_and_its_restart_on_the_real_file_journal(tmp_path):
    """The whole live path on the real journal: a run, then the same run id again, which must read the
    file back, reconcile and send nothing new. RED at 536447d0."""
    c = Clock()
    a = FakeAdapter(c)
    out = _run(a, c, L.FileJournal(tmp_path / "T1.jsonl"))
    assert [x for x, _ in out["acts"]] == ["expire", "cancel", "match", "touch"]
    n = a.n
    again = _run(a, c, L.FileJournal(tmp_path / "T1.jsonl"))
    assert again["restart"] and a.n == n
