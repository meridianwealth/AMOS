"""CL-538 (F138): the order tag carries a registered strategy id, and a venue
fill finds its strategy through the order journal.

Pre-registration P1-P5 is in `research/R-CL538-order-tag-grammar.md`. The
plants read RED on HEAD 22f84297 (the grammar refused every registered id, the
bot stripped its hyphens, and `attribute_fill` could not read the 32-hex id a
venue actually echoes); each has a GREEN twin on the same path.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.connectors import venue_telemetry as vt
from adaptive_apex.contracts.order_tagging import (
    OrderTagMisuse, make_client_order_id, parse_client_order_id)
from adaptive_apex.execution.venue_errors import venue_client_order_id
from adaptive_apex.runtime import order_event_log as oel

#: The shapes measured in data/tester/t2_status.json on 2026-11-12 (digits
#: are real ids' shapes, values illustrative).
MEASURED_IDS = ("S-BG-0238", "S-BG-10441", "BH-ISUS-001",
                "HOLD-DPLM.LSE-5d", "HOLD-BTC-USD.CC-20d")
SIG = "20261103T000000"


# ------------------------------------------------------------------ P1, P2

@pytest.mark.parametrize("sid", MEASURED_IDS)
def test_p1_plant_every_measured_id_round_trips(sid):
    """RED on HEAD: make refused the separator, parse refused it too."""
    tag = parse_client_order_id(
        make_client_order_id(strategy_id=sid, signal_at_compact=SIG, sequence=3))
    assert (tag.strategy_id, tag.signal_at_compact, tag.sequence) == (sid, SIG, 3)


def test_p1_twin_an_id_without_a_separator_still_round_trips():
    tag = parse_client_order_id(
        make_client_order_id(strategy_id="NEW1", signal_at_compact=SIG))
    assert (tag.strategy_id, tag.sequence) == ("NEW1", 1)


@pytest.mark.parametrize("sid", ("X-20261103T000000-1", "-", "--", "A-1-2"))
def test_p1_an_id_that_looks_like_the_tail_still_round_trips(sid):
    """The last two fields are fixed-format and hold no separator, so a parse
    from the right is exact for any id, even one mimicking them."""
    tag = parse_client_order_id(
        make_client_order_id(strategy_id=sid, signal_at_compact=SIG, sequence=7))
    assert (tag.strategy_id, tag.sequence) == (sid, 7)


@pytest.mark.parametrize("sid", ("", "S BG", "S\tBG", "S\nBG", "S-BG\x00"))
def test_p1_an_empty_or_whitespace_id_is_still_refused(sid):
    with pytest.raises(OrderTagMisuse):
        make_client_order_id(strategy_id=sid, signal_at_compact=SIG)


def test_p2_foreign_ids_stay_not_ours():
    for foreign in (None, "", "TWS-12345", "AMOS2-X-20260828T143000-1",
                    "AMOS1-bad", "AMOS1-S1-notatime-1",
                    "AMOS1-S1-20260828T143000-zero", "AMOS1--20260828T143000-1",
                    "AMOS1-S1-20260828T143000-0", "0123456789abcdef0123456789abcdef"):
        assert parse_client_order_id(foreign) is None, foreign


# --------------------------------------------------------------------- P3

def _bot(strategy_id):
    from adaptive_apex.runtime.live_bot import LiveBot
    return LiveBot(adapter=object(), strategy_id=strategy_id)


def test_p3_plant_the_bots_tag_names_the_registered_strategy():
    """RED on HEAD: the bot stripped the hyphens and tagged SBG0238."""
    tag, client_id = _bot("S-BG-0238")._order_identity({"ts": 1762128000.0})
    assert parse_client_order_id(tag).strategy_id == "S-BG-0238"
    assert len(client_id) == 32 and int(client_id, 16) >= 0


def test_p3_twin_the_default_bot_still_tags_apex():
    tag, _ = _bot("APEX")._order_identity({"ts": 1762128000.0})
    assert parse_client_order_id(tag).strategy_id == "APEX"


# --------------------------------------------------------------------- P4

def _fill(ref):
    return vt.VenueFill(venue="kraken", fill_id="TX1", symbol="XBTUSD",
                        side="buy", executed_at="1762128060.0", quantity=0.001,
                        price=60000.0, notional=60.0, fee=0.48,
                        client_order_ref=ref)


def _journal(tmp_path, rows):
    log = oel.OrderEventLog(str(tmp_path / "order_events.jsonl"),
                            clock=lambda: 1762128000.0, run_id="t")
    for r in rows:
        log.append(oel.SUBMIT_INTENT, durable=False, **r)
    return tmp_path / "order_events.jsonl"


def _intent(sid, *, with_sid=True, ts=1762128000.0):
    tag = make_client_order_id(strategy_id=sid, signal_at_compact=SIG)
    cid = venue_client_order_id(f"{tag}|{ts}")
    row = {"tag": tag, "client_order_id": cid, "decision_id": f"d-{sid}-{ts}"}
    if with_sid:
        row["strategy_id"] = sid
    return row


def test_p4_plant_a_fill_carrying_the_sent_venue_id_attributes(tmp_path):
    """RED on HEAD: the venue echoes the 32-hex id, which never parses."""
    row = _intent("S-BG-0238")
    index = vt.read_journal_index(_journal(tmp_path, [row]))
    fill = vt.attribute_fill(_fill(row["client_order_id"]), journal=index)
    assert fill.strategy_id == "S-BG-0238"
    assert fill.signal_at_compact == SIG


def test_p4_a_row_without_strategy_id_attributes_from_its_tag(tmp_path):
    """The live bot's rows carry the tag only."""
    row = _intent("HOLD-DPLM.LSE-5d", with_sid=False)
    index = vt.read_journal_index(_journal(tmp_path, [row]))
    assert vt.attribute_fill(_fill(row["client_order_id"]),
                             journal=index).strategy_id == "HOLD-DPLM.LSE-5d"


def test_p4_twin_an_unknown_venue_id_stays_held(tmp_path):
    index = vt.read_journal_index(_journal(tmp_path, [_intent("S-BG-0238")]))
    assert vt.attribute_fill(_fill("f" * 32), journal=index).strategy_id is None


def test_p4_a_contradiction_is_held_never_picked(tmp_path):
    a = _intent("S-BG-0238")
    b = dict(_intent("S-BG-0239"), client_order_id=a["client_order_id"])
    index = vt.read_journal_index(_journal(tmp_path, [a, b]))
    assert vt.attribute_fill(_fill(a["client_order_id"]),
                             journal=index).strategy_id is None


def test_p4_a_row_whose_strategy_and_tag_disagree_is_held(tmp_path):
    row = dict(_intent("S-BG-0238"), strategy_id="S-BG-9999")
    index = vt.read_journal_index(_journal(tmp_path, [row]))
    assert vt.attribute_fill(_fill(row["client_order_id"]),
                             journal=index).strategy_id is None


def test_p4_a_literal_tag_still_attributes_without_a_journal():
    tag = make_client_order_id(strategy_id="S-BG-0238", signal_at_compact=SIG)
    assert vt.attribute_fill(_fill(tag)).strategy_id == "S-BG-0238"


def test_p4_a_missing_journal_is_an_empty_index(tmp_path):
    index = vt.read_journal_index(tmp_path / "absent.jsonl")
    assert len(index) == 0
    assert vt.attribute_fill(_fill("a" * 32), journal=index).strategy_id is None


def test_p4_corrupt_rows_are_skipped_and_counted(tmp_path):
    p = _journal(tmp_path, [_intent("S-BG-0238")])
    good = p.read_text(encoding="utf-8")
    p.write_text("not json\n" + good + '{"torn', encoding="utf-8")
    index = vt.read_journal_index(p)
    assert len(index) == 1
    assert index.unreadable_lines == 2


# --------------------------------------------------------------------- P5

def test_p5_plant_the_capture_attributes_through_the_journal(tmp_path, monkeypatch):
    """RED on HEAD: the cycle's attributor parsed the tag only."""
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "capture_venue_telemetry_cl538",
        pathlib.Path(__file__).resolve().parents[1] / "scripts" / "capture_venue_telemetry.py")
    cap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cap)
    row = _intent("S-BG-0238")
    journal = _journal(tmp_path, [row])
    attribute = cap.journal_attributor(journal)
    assert attribute(_fill(row["client_order_id"])).strategy_id == "S-BG-0238"
    # twin: the same attributor holds a ref the journal never wrote
    assert attribute(_fill("e" * 32)).strategy_id is None


# --------------------------------------------------------------------- P6

def test_p6_plant_a_bar_loop_fill_attributes_through_its_journal(tmp_path):
    """RED on HEAD: the bar loop's SUBMIT_INTENT carried the venue id and
    neither the tag nor the strategy, so its fills could never attribute.
    Its holder key is `<strategy>|<instrument>`; the row carries the strategy."""
    import datetime as dt
    from adaptive_apex.runtime import bar_orders as bo

    t = dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc)
    it = bo.Intent("S-BG-0238|BTC-USD", "BTC-USD", "kraken", bo.ENTRY, t, t)

    class _A:
        def submit_order(self, req):
            return {"order_id": "O1"}

        def get_order_status(self, oid):
            return {"status": "FILLED", "order_id": oid}

    log = oel.OrderEventLog(str(tmp_path / "j.jsonl"), clock=lambda: 0.0, run_id="t")
    clock = iter(range(0, 10_000, 5))
    bo.send_all_then_poll([(it, {"side": "buy", "quantity": 1})], _A(), log,
                          clock=lambda: float(next(clock)), sleep=lambda s: None,
                          client_id_of=lambda i: "c" * 32)
    index = vt.read_journal_index(tmp_path / "j.jsonl")
    assert vt.attribute_fill(_fill("c" * 32), journal=index).strategy_id == "S-BG-0238"


# ----------------------------------------------------- CL-680 (P7, P8)

def _script(name):
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        f"{name}_cl680", pathlib.Path(__file__).resolve().parents[1] / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_p7_plant_t2_refuses_an_untaggable_id_instead_of_tagging_apex():
    """RED on d24dfd3a: an id the contract refuses fell back to AMOS1-APEX,
    a strategy the tag then named in its place."""
    t2 = _script("t2_live_run")
    with pytest.raises(OrderTagMisuse):
        t2._order_identity("S BG", 1793664000.0, 1793688660.0)


def test_p7_twin_t2_tags_a_registered_id_verbatim():
    t2 = _script("t2_live_run")
    tag, cid = t2._order_identity("S-BG-0238", 1793664000.0, 1793688660.0)
    assert parse_client_order_id(tag).strategy_id == "S-BG-0238"
    assert len(cid) == 32


def test_p8_plant_the_bar_loop_tags_the_registered_id_verbatim():
    """RED on d24dfd3a: the bar loop stripped the hyphens (SBG0238) before
    digesting the tag into the venue id."""
    import datetime as dt
    from adaptive_apex.runtime import bar_orders as bo

    lb = _script("loop_bars")
    t = dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc)
    it = bo.Intent("S-BG-0238|BTC-USD", "BTC-USD", "kraken", bo.ENTRY, t, t)
    tag = make_client_order_id(strategy_id="S-BG-0238", signal_at_compact=SIG)
    assert lb._bar_client_id(it) == venue_client_order_id(f"{tag}|{t.isoformat()}")


def test_p8_twin_an_id_without_a_hyphen_keeps_its_venue_id():
    import datetime as dt
    from adaptive_apex.runtime import bar_orders as bo

    lb = _script("loop_bars")
    t = dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc)
    it = bo.Intent("NEW1|BTC-USD", "BTC-USD", "kraken", bo.ENTRY, t, t)
    tag = make_client_order_id(strategy_id="NEW1", signal_at_compact=SIG)
    assert lb._bar_client_id(it) == venue_client_order_id(f"{tag}|{t.isoformat()}")
