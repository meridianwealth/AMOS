"""F132 (CL-522, CL-524): the T2 station parses each store once while it is
unchanged, and its order path writes the one order-event journal.

The worlds are `scripts/mc_f132_t2_reads_and_journal.py`; these pin each clause
on its own, the gate's own plants included, so a fold cannot lose one quietly.
"""
import datetime as dt
import json
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_f132_t2_reads_and_journal as gate  # noqa: E402
import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import execution_delay as ed  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime.live_bot import LiveBot  # noqa: E402

SEND = dt.datetime(2026, 11, 3, 6, 51, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _no_memo_between_tests():
    t2._ROWS.clear()
    yield
    t2._ROWS.clear()


def _store(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


# ---- CL-522: the reads ------------------------------------------------------

def test_an_unchanged_store_is_read_from_disk_once(tmp_path, monkeypatch):
    p = _store(tmp_path / "t.jsonl", [{"a": 1}, {"a": 2}])
    reads = []
    real = pathlib.Path.read_text
    monkeypatch.setattr(pathlib.Path, "read_text",
                        lambda self, *a, **k: (reads.append(str(self)), real(self, *a, **k))[1])
    first = t2._jsonl_rows(p)
    assert t2._jsonl_rows(p) is first
    assert first == [{"a": 1}, {"a": 2}] and len(reads) == 1


def test_an_append_between_two_reads_is_seen(tmp_path):
    p = _store(tmp_path / "t.jsonl", [{"a": 1}])
    assert t2._jsonl_rows(p) == [{"a": 1}]
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"a": 2}) + "\n")
    assert t2._jsonl_rows(p) == [{"a": 1}, {"a": 2}]


def test_a_missing_store_reads_empty_and_a_malformed_line_still_raises(tmp_path):
    assert t2._jsonl_rows(tmp_path / "absent.jsonl") == []
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"a": 1}\n\n{not json\n', encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        t2._jsonl_rows(bad)


def test_the_readers_return_what_the_per_call_parse_returned(tmp_path, monkeypatch):
    rows = [{"shape": "trade", "strategy_id": "S-1", "decided_on": "2026-10-02",
             "shortfall": {"explicit": 5.0, "implicit": {"not_applicable": "x"}},
             "fills": [{"qty": 0.5}, {"qty": 0.25}]},
            {"shape": "trade", "strategy_id": "S-1", "decided_on": "2026-10-20",
             "shortfall": {"explicit": 7.0, "implicit": 1.0}, "fills": [{}]},
            {"shape": "trade", "strategy_id": "S-1", "decided_on": "2026-10-21",
             "shortfall": {"explicit": 9.0}},
            {"shape": "period", "strategy_id": "S-1"},
            {"shape": "trade", "strategy_id": "S-2", "fills": [{}]}]
    p = _store(tmp_path / "t.jsonl", rows)
    monkeypatch.setattr(t2, "TELEMETRY", p)
    assert t2._paper_fills_bps("S-1") == gate.oracle_fills(p, "S-1") == [5.0, 8.0]
    assert t2._paper_fill_qtys("S-1") == gate.oracle_qtys(p, "S-1") == [0.75, 1.0]
    assert t2._paper_fills_bps("S-1", since="2026-10-10") == [8.0]
    assert t2._paper_fill_qtys("S-1", since="2026-10-10") == [1.0]


@pytest.mark.parametrize("plant,clause", [("stale-memo", "R2"), ("per-call", "R3"),
                                          ("drop-tail", "R1")])
def test_the_read_plants_turn_their_clause_red(tmp_path, plant, clause):
    res = [gate.read_world(random.Random(s), tmp_path, plant) for s in range(4)]
    assert not all(r[clause] for r in res)


def test_the_read_worlds_hold_as_built(tmp_path):
    for s in range(4):
        assert all(gate.read_world(random.Random(s), tmp_path, None).values())


# ---- CL-524: the journal ----------------------------------------------------

@pytest.mark.parametrize("value", [None, "", "1793750000.5", 1793750000.5, 1793750000500,
                                   "1793750000500", "2026-11-03T06:51:00Z",
                                   "2026-11-03T06:51:00", "not a time"])
def test_the_epoch_reading_equals_the_live_bots(value):
    assert t2._epoch(value) == LiveBot._epoch(value)


def _cache(tmp_path, monkeypatch, sym, rows):
    d = tmp_path / "data" / "cache"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sym}_daily.csv").write_text("date,value\n" + "".join(f"{a},{b}\n" for a, b in rows),
                                        encoding="utf-8")
    monkeypatch.setattr(t2, "REPO", tmp_path)


def test_the_decision_bar_is_never_one_still_forming(tmp_path, monkeypatch):
    _cache(tmp_path, monkeypatch, "BTC-USD_CC",
           [("2026-11-01", 100.0), ("2026-11-02", 101.0), ("2026-11-03", 102.0)])
    day, px, close = t2._decision_bar("BTC-USD.CC", "2026-11-03", at_epoch=SEND.timestamp())
    assert (day, px) == ("2026-11-02", 101.0)
    assert close == dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc).timestamp() <= SEND.timestamp()


def test_no_closed_bar_or_no_cache_records_no_bar(tmp_path, monkeypatch):
    _cache(tmp_path, monkeypatch, "BTC-USD_CC", [("2026-11-03", 102.0)])
    assert t2._decision_bar("BTC-USD.CC", "2026-11-03", at_epoch=SEND.timestamp()) == (None, None, None)
    assert t2._decision_bar("NOPE.CC", "2026-11-03", at_epoch=SEND.timestamp()) == (None, None, None)


def test_the_fill_block_carries_a_venue_time_only_where_the_venue_gave_one():
    base = {"filled": True, "filled_quantity": 1.0, "avg_fill_price": 2.0, "fee": 0.1, "status": "X"}
    plain = t2._fill_block(base)
    # Dated note, 2026-12-23 (F268 / CL-1331, session A3): the block also says
    # whether it is the order's whole fill (`complete`); no venue time is added
    assert set(plain) == {"filled", "avg_fill_price", "filled_quantity", "fee", "status",
                          "complete"}
    assert t2._fill_block({**base, "close_time": 5.0})["close_time"] == 5.0
    assert t2._fill_block({"status": "OPEN"}) is None


def test_two_strategies_at_one_bar_close_never_share_a_client_id():
    a = t2._order_identity("S-BG-0001", 1793664000.0, 1793688660.0)
    b = t2._order_identity("S-BG-0002", 1793664000.0, 1793688660.0)
    assert a[1] != b[1] and len(a[1]) == 32


def _order(tmp_path, monkeypatch, outcome, journal=None, fill_time=1793689000.0):
    jp = tmp_path / "order_events.jsonl"
    monkeypatch.setattr(t2, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    orig = t2._await_fill
    monkeypatch.setattr(t2, "_await_fill",
                        lambda a, r: orig(a, r, wait_s=0.0, sleep=lambda s: None))
    # Dated note, 2026-12-23 (F268 / CL-1510, RULED R-CL1510-1, addendum 1949;
    # session A3): a send whose quote lies more than 20% from its decision price
    # is now refused. The decision price here was 100.0 against FakeVenue's
    # quote near 70,000; it is set at 70,000. A world, not a criterion.
    monkeypatch.setattr(t2, "_decision_bar",
                        lambda i, on, at_epoch=None: ("2026-11-02", 70000.0, 1793664000.0))
    # Dated note, 2026-12-24 (F268 / CL-1118; session A3; research/R-F268-pilot-quantity.md):
    # a live pilot is now sized at the cached GBP cross on or before the decision day and
    # refused by name where none is cached. This world is given GBPUSD AT PARITY, so every
    # quantity it asserts is unchanged. A world, not a criterion.
    _fx = tmp_path / "fx_cache_cl1118"
    _fx.mkdir(exist_ok=True)
    (_fx / "GBPUSD_FOREX_daily.csv").write_text("date,close\n2020-01-01,1.0\n", encoding="utf-8")
    monkeypatch.setattr(t2, "CACHE_DIR", _fx)
    v = gate.FakeVenue(random.Random(1), jp, outcome, SEND.timestamp())
    v.fill_time = fill_time
    j = journal if journal is not None else oel.OrderEventLog(str(jp), clock=lambda: 1793688700.0, run_id="t")
    st = t2._live_order_held(lambda n, c: v, LiveOrderRouter, "kraken", "BTC-USD.CC", 25.0,
                             "S-BG-0001", "2026-11-03", send_time=SEND, journal=j)
    return st, v, jp


def test_the_intent_is_on_disk_before_the_order_is_sent_and_the_leg_is_measurable(tmp_path, monkeypatch):
    st, v, jp = _order(tmp_path, monkeypatch, "fill-in-submit")
    assert st["state"] == "LIVE_ORDER_SUBMITTED" and v.intent_on_disk_at_submit is True
    rows = oel.read(str(jp)).rows
    assert [r["kind"] for r in rows] == ["SUBMIT_INTENT", "SUBMIT_ACK", "FILL"]
    intent = rows[0]
    assert intent["strategy_id"] == "S-BG-0001" and intent["sender"] == "t2_live_run"
    assert intent["reference_px"] is not None and intent["decision_bar"] == "2026-11-02"
    leg = ed.legs_from_journal(rows)[0]
    # Dated note, 2026-12-23 (CL-1510): the world's decision price moved 100.0 -> 70,000 (see `_order`)
    assert leg.filled and leg.decision_price == 70000.0
    assert leg.bar_close_to_fill_s() == 1793689000.0 - 1793664000.0
    # the cost reader's row carries the join key
    row = json.loads((tmp_path / "live_orders.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["order"]["client_order_id"] == intent["client_order_id"]


def test_a_fill_with_no_venue_time_is_untimed_never_stamped(tmp_path, monkeypatch):
    _st, _v, jp = _order(tmp_path, monkeypatch, "fill-in-submit", fill_time=None)
    leg = ed.legs_from_journal(oel.read(str(jp)).rows)[0]
    assert leg.filled and leg.fill_untimed and leg.bar_close_to_fill_s() is None


def test_an_intent_that_cannot_be_written_sends_nothing(tmp_path, monkeypatch):
    st, v, _jp = _order(tmp_path, monkeypatch, "fill-in-submit", journal=gate._BrokenJournal())
    assert st["state"] == "REFUSED" and "CL-524" in st["why"] and v.submitted == []


@pytest.mark.parametrize("outcome,kind", [("permanent", "SUBMIT_REFUSED"),
                                          ("transient", "SUBMIT_REFUSED"),
                                          ("ambiguous", "SUBMIT_UNKNOWN")])
def test_a_refused_submit_is_answered_by_its_class(tmp_path, monkeypatch, outcome, kind):
    st, _v, jp = _order(tmp_path, monkeypatch, outcome)
    rows = oel.read(str(jp)).rows
    assert [r["kind"] for r in rows] == ["SUBMIT_INTENT", kind] and st["state"] == "REFUSED"
    if outcome == "ambiguous":
        assert "MAY exist" in st["why"] and rows[0]["client_order_id"] in st["why"]
    else:
        assert ed.legs_from_journal(rows) == []


def test_a_lost_answer_holds_that_strategys_next_order_and_no_other(tmp_path, monkeypatch):
    _st, _v, jp = _order(tmp_path, monkeypatch, "ambiguous")
    j = oel.OrderEventLog(str(jp))

    def send(sid):
        v = gate.FakeVenue(random.Random(2), jp, "fill-in-submit", SEND.timestamp())
        st = t2._live_order_held(lambda n, c: v, LiveOrderRouter, "kraken", "BTC-USD.CC", 25.0,
                                 sid, "2026-11-03", send_time=SEND, journal=j)
        return st, v
    st, v = send("S-BG-0001")
    assert st["state"] == "REFUSED" and "may exist" in st["why"] and v.submitted == []
    st, v = send("S-BG-0002")
    assert st["state"] == "LIVE_ORDER_SUBMITTED" and len(v.submitted) == 1


def test_a_journal_that_fails_after_the_send_never_refuses_a_sent_order(tmp_path, monkeypatch):
    class AfterIntent:
        def __init__(self, inner):
            self.inner = inner

        def append(self, kind, **f):
            if kind != "SUBMIT_INTENT":
                raise OSError("disk went away")
            return self.inner.append(kind, **f)
    j = AfterIntent(oel.OrderEventLog(str(tmp_path / "order_events.jsonl")))
    st, v, _jp = _order(tmp_path, monkeypatch, "fill-in-submit", journal=j)
    assert st["state"] == "LIVE_ORDER_SUBMITTED" and len(v.submitted) == 1


@pytest.mark.parametrize("settle_as,filled", [("FILLED", True), ("MISS", False)])
def test_a_settlement_reaches_the_journal(tmp_path, monkeypatch, settle_as, filled):
    _st, v, jp = _order(tmp_path, monkeypatch, "settle-later")
    assert [r["kind"] for r in oel.read(str(jp)).rows] == ["SUBMIT_INTENT", "SUBMIT_ACK"]
    v.settling, v.settle_as = True, settle_as
    rows = [json.loads(l) for l in t2.LIVE_ORDERS.read_text(encoding="utf-8").splitlines()]
    got = t2._settle_held(v, rows, "2026-11-04", journal=oel.OrderEventLog(str(jp)))
    assert len(got["settled"]) == 1
    leg = ed.legs_from_journal(oel.read(str(jp)).rows)[0]
    assert leg.filled is filled
    assert (leg.fill_s == 1793689000.0) if filled else (leg.fill_s is None)


def test_the_order_path_hands_the_body_the_live_journal(tmp_path, monkeypatch):
    from adaptive_apex.runtime import money_path
    jp = tmp_path / "live" / "order_events.jsonl"

    class P:
        lock_dir = tmp_path / "locks"
        journal = jp
        # F204 / CL-885 (2026-11-19): the order path now reads the kill switch
        # the real money path carries; an armed one, so the journal is reached
        kill_switch = tmp_path / "kill_switch.json"
    P.kill_switch.write_text('{"enabled": true}', encoding="utf-8")
    monkeypatch.setattr(money_path, "live_root_verdict", lambda: {"ok": True, "reason": ""})
    monkeypatch.setattr(money_path, "paths", lambda mode="live", root=None: P)
    seen = {}

    def body(*a, **k):
        seen.update(k)
        return {"state": "X"}
    monkeypatch.setattr(t2, "_live_order_held", body)
    # F28 / CL-1085 (2026-12-23, A9): T2's live stop switch ON and a stop rule (R-CL1085-1 A1 + F1), so the
    # body is reached and the journal hand-off is what is tested.
    from adaptive_apex.runtime import live_stops as _ls
    assert t2._live_order("BTC-USD.CC", "crypto", 25.0, "S-BG-0001", "2026-11-03", stop_bps=200.0,
                          stop_switch=_ls.Switch(_ls.T2, True, "test: ON")) == {"state": "X"}
    assert isinstance(seen["journal"], oel.OrderEventLog)
    assert pathlib.Path(seen["journal"].path) == jp


@pytest.mark.parametrize("plant", ["send-before-intent", "no-bar", "drop-fill", "forming-bar",
                                   "silent-journal", "unknown-as-refused", "miss-as-fill",
                                   "cost-row", "double-send"])
def test_the_order_plants_turn_their_clause_red(tmp_path, plant):
    clause = {"send-before-intent": "J1", "silent-journal": "J2", "unknown-as-refused": "J3",
              "miss-as-fill": "J5", "cost-row": "J6", "double-send": "J7"}.get(plant, "J4")
    head = gate._head_module()
    res = [gate.order_world(random.Random(s), tmp_path, plant, head)[0] for s in range(40)]
    assert not all(r[clause] for r in res)


def test_the_order_worlds_hold_as_built(tmp_path):
    head = gate._head_module()
    for s in range(40):
        ok, _ = gate.order_world(random.Random(s), tmp_path, None, head)
        assert all(ok.values()), (s, ok)


# --------------------------------------------------------------- CL-595 (F132)
# The gate ran in neither lane of the sealed suite: the order world and the
# oracle read the live cache file, which the hermetic lane lacks, and J6's head
# arm read `git show 87d58a96:`, which the live lane's history-less export
# cannot answer. Both inputs are now frozen beside the gate.

def test_the_order_world_needs_no_live_cache_and_no_git_history(tmp_path, monkeypatch):
    """THE PLANT: no repository cache in reach and git unable to answer. On the
    commit before CL-595 this raised FileNotFoundError (the cache) or compiled
    an empty head module (the history)."""
    def no_git(*a, **k):
        raise AssertionError("the gate asked git")
    monkeypatch.setattr(gate.subprocess, "run", no_git)
    monkeypatch.setattr(gate, "REPO", tmp_path / "no-such-repo")
    head = gate._head_module()
    assert hasattr(head, "_await_fill")
    ok, _ = gate.order_world(random.Random(3), tmp_path, None, head)
    assert all(ok.values()), ok
    assert t2.REPO != gate.CACHE_ROOT              # restored after the world


def test_the_frozen_head_source_is_the_commits_file_where_history_exists():
    """THE TWIN: where git can answer, the frozen copy is that commit's file."""
    import subprocess
    from adaptive_apex.governance.git_env import scrubbed
    got = subprocess.run(["git", "-C", str(gate.REPO), "show",
                          f"{gate.HEAD_COMMIT}:scripts/t2_live_run.py"],
                         capture_output=True, text=True, encoding="utf-8", env=scrubbed())
    if got.returncode != 0 or not got.stdout:
        pytest.skip("no git history here (a sealed export); the pin alone holds")
    assert got.stdout.replace("\r\n", "\n") == gate.head_source()


def test_a_frozen_head_source_that_drifts_from_its_pin_is_refused(tmp_path, monkeypatch):
    bad = tmp_path / "head.txt"
    bad.write_text(gate.head_source() + "\n# drift\n", encoding="utf-8")
    monkeypatch.setattr(gate, "HEAD_SOURCE", bad)
    with pytest.raises(RuntimeError, match="is not the pin"):
        gate._head_module()
