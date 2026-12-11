"""F80 — a coverage hole on a bounded-lookback venue can be CLOSED by a
venue-stated record (CL-280), and the book reads every held IBKR fill in the
venue's own form (CL-712).

Plants (RED on HEAD 92163588) and their green twins, written before the fix:

* CL-712: a held IBKR fill in the capture's form (`trade_time`
  `YYYYMMDD-HH:MM:SS`, side `B`) is priced by the book; on HEAD it vanished
  and the book read MEASURED with drawdown 0.0. Twin: the same fill in the
  Kraken form (epoch seconds, `buy`), which HEAD already priced.
* CL-280: a hole since the grant, closed by a Flex statement whose own
  period covers it, reads MEASURED; on HEAD no act could close it. Twin: a
  statement that covers only part of the hole leaves the rest open, named.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.connectors import fill_capture as fc
from adaptive_apex.testing import venue_book as vb

GRANT = "2026-10-09"
ACCOUNT = "U0000001"


def _runs(days):
    return [{"venue": "ibkr", "status": fc.OK, "captured_at": f"{d}T00:00:00Z",
             "captured_on": d} for d in days]


def _daily(start, end):
    from datetime import date, timedelta
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    out = []
    while a <= b:
        out.append(a.isoformat())
        a += timedelta(days=1)
    return out


def _ibkr_fill(**kw):
    row = {"venue": "ibkr", "fill_id": "0000e0d5.6576fd38.01.01", "symbol": "ISUS",
           "side": "B", "executed_at": "20261020-10:00:00", "quantity": 100,
           "price": 50.0, "fee": 3.0, "quote_ccy": "GBP", "captured_on": "2026-10-20"}
    row.update(kw)
    return row


# ------------------------------------------------------------------ CL-712

TRUTH_DD = (100 * (50.0 - 40.0) + 3.0) / 10_000.0


def test_cl712_plant_ibkr_form_fill_is_priced_not_dropped():
    runs = _runs(_daily("2026-10-03", "2026-11-13"))
    r = vb.read_book("ibkr", "2026-11-13", fills=[_ibkr_fill()], runs=runs,
                     marks={"ISUS": 40.0})
    assert r.state == vb.MEASURED, r.why
    assert r.n_fills == 1
    assert r.drawdown == pytest.approx(TRUTH_DD, abs=1e-6)


def test_cl712_twin_kraken_form_fill_reads_the_same_drawdown():
    """GREEN on HEAD: epoch seconds, `buy`, the quote in the symbol."""
    from datetime import datetime, timezone
    t = datetime(2026, 10, 20, 10, tzinfo=timezone.utc).timestamp()
    runs = _runs(_daily("2026-10-03", "2026-11-13"))
    r = vb.read_book("ibkr", "2026-11-13",
                     fills=[_ibkr_fill(executed_at=t, side="buy", symbol="XXBTZGBP",
                                       quote_ccy=None)],
                     runs=runs, marks={"XXBTZGBP": 40.0})
    assert r.state == vb.MEASURED and r.n_fills == 1
    assert r.drawdown == pytest.approx(TRUTH_DD, abs=1e-6)


def test_cl712_plant_the_mark_takes_the_fills_own_currency():
    """RED on HEAD: an open ISUS position (quote_ccy GBP on the fill) was
    marked through `_quote({"symbol": s})`, which reads `ISUS` and raised
    KeyError."""
    from datetime import datetime, timezone
    t = datetime(2026, 10, 20, 10, tzinfo=timezone.utc).timestamp()
    runs = _runs(_daily("2026-10-03", "2026-11-13"))
    r = vb.read_book("ibkr", "2026-11-13",
                     fills=[_ibkr_fill(executed_at=t, side="buy")], runs=runs,
                     marks={"ISUS": 40.0})
    assert r.state == vb.MEASURED and r.n_fills == 1
    assert r.drawdown == pytest.approx(TRUTH_DD, abs=1e-6)


def test_cl712_sell_code_s_is_a_sale():
    runs = _runs(_daily("2026-10-03", "2026-11-13"))
    fills = [_ibkr_fill(), _ibkr_fill(fill_id="x2", side="S",
                                      executed_at="20261021-10:00:00", price=40.0)]
    r = vb.read_book("ibkr", "2026-11-13", fills=fills, runs=runs)
    assert r.state == vb.MEASURED, r.why             # flat: no mark needed
    assert r.drawdown == pytest.approx((1000 + 6.0) / 10_000.0, abs=1e-6)


@pytest.mark.parametrize("field,value,word", [
    ("executed_at", "last tuesday", "time"),
    ("side", "SSHORT", "side"),
])
def test_cl712_an_unreadable_fill_refuses_the_reading_by_name(field, value, word):
    runs = _runs(_daily("2026-10-03", "2026-11-13"))
    r = vb.read_book("ibkr", "2026-11-13", fills=[_ibkr_fill(**{field: value})],
                     runs=runs, marks={"ISUS": 40.0})
    assert r.state == vb.UNMEASURED
    assert word in r.why and "0000e0d5.6576fd38.01.01" in r.why


# ------------------------------------------------------------------ CL-280

def _flex(from_d="20261001", to_d="20261112", trades=None, account=ACCOUNT,
          with_trades=True):
    rows = "".join(
        "<Trade " + " ".join(f'{k}="{v}"' for k, v in t.items()) + " />"
        for t in (trades or []))
    sect = f"<Trades>{rows}</Trades>" if with_trades else ""
    return (f'<FlexQueryResponse queryName="amos" type="AF"><FlexStatements count="1">'
            f'<FlexStatement accountId="{account}" fromDate="{from_d}" toDate="{to_d}" '
            f'period="Custom" whenGenerated="20261113;101010">{sect}</FlexStatement>'
            f"</FlexStatements></FlexQueryResponse>").encode()


EXEC = {"accountId": ACCOUNT, "currency": "GBP", "symbol": "ISUS", "conid": "1",
        "dateTime": "20261020;061500", "tradeDate": "20261020", "quantity": "100",
        "tradePrice": "50", "ibCommission": "-3", "buySell": "BUY",
        "ibExecID": "0000e0d5.6576fd38.01.01", "levelOfDetail": "EXECUTION",
        # F79 / CL-1350 (2026-12-11): the cash fields a Flex row states its
        # price unit by; without them the row states none and the book
        # refuses it (connectors/fill_backfill.flex_price_unit). Pounds here:
        # 100 x 50 = proceeds 5000, net of the 3 commission.
        "proceeds": "-5000", "netCash": "-5003"}


def _hole_world():
    """OK runs from 2026-10-28 on: the first run's reach opens a hole from
    the open start to 2026-10-21, across the grant."""
    return _runs(_daily("2026-10-28", "2026-11-13"))


def test_cl280_plant_a_statement_covering_the_hole_closes_it(tmp_path):
    from adaptive_apex.connectors import fill_backfill as fb
    runs = _hole_world()
    before = vb.read_book("ibkr", "2026-11-13", fills=[], runs=runs)
    assert before.state == vb.UNMEASURED and "HOLE" in before.why
    read = fb.parse_flex(_flex(), account_id=ACCOUNT)
    bf = [fb.backfill_row(read, recorded_at="2026-11-13T18:00:00Z",
                          origin="file:statement.xml", n_held_new=0)]
    after = vb.read_book("ibkr", "2026-11-13", fills=[], runs=runs, backfills=bf)
    assert after.state == vb.MEASURED, after.why
    assert after.drawdown == 0.0


def test_cl280_twin_a_partial_statement_leaves_the_rest_open_by_name():
    from adaptive_apex.connectors import fill_backfill as fb
    runs = _hole_world()
    read = fb.parse_flex(_flex(from_d="20261015", to_d="20261112"), account_id=ACCOUNT)
    bf = [fb.backfill_row(read, recorded_at="2026-11-13T18:00:00Z",
                          origin="file:s.xml", n_held_new=0)]
    r = vb.read_book("ibkr", "2026-11-13", fills=[], runs=runs, backfills=bf)
    assert r.state == vb.UNMEASURED and "HOLE" in r.why
    assert "2026-10-15T12:00:00Z" in r.why              # the rest, named


def test_cl280_window_is_clipped_to_hold_in_every_timezone():
    from adaptive_apex.connectors import fill_backfill as fb
    read = fb.parse_flex(_flex(from_d="20261001", to_d="20261112"), account_id=ACCOUNT)
    assert read.window_from == "2026-10-01T12:00:00Z"
    assert read.window_to == "2026-11-12T10:00:00Z"        # T 00:00 + 24h - 14h


def test_cl280_statement_fills_are_held_in_the_capture_form_and_priced(tmp_path):
    from adaptive_apex.connectors import fill_backfill as fb
    read = fb.parse_flex(_flex(trades=[EXEC, {**EXEC, "levelOfDetail": "ORDER",
                                               "ibExecID": ""},
                                       {**EXEC, "levelOfDetail": "CLOSED_LOT",
                                        "ibExecID": ""}]),
                         account_id=ACCOUNT)
    assert len(read.fills) == 1                          # ORDER and lots are not fills
    f = read.fills[0]
    assert f.fill_id == EXEC["ibExecID"] and f.side == "B"
    assert f.executed_at == "20261020-10:15:00"          # 06:15 New York, EDT
    assert f.fee == 3.0 and read.quote_ccy[f.fill_id] == "GBP"
    held = tmp_path / "held.jsonl"
    n = fb.hold(held, read, captured_on="2026-11-13")
    assert n == 1 and fb.hold(held, read, captured_on="2026-11-13") == 0
    rows = [json.loads(l) for l in held.read_text().splitlines()]
    assert rows[0]["quote_ccy"] == "GBP" and rows[0]["source"].startswith("ibkr_flex")
    bf = [fb.backfill_row(read, recorded_at="2026-11-13T18:00:00Z",
                          origin="file:s.xml", n_held_new=n)]
    r = vb.read_book("ibkr", "2026-11-13", fills=rows, runs=_hole_world(),
                     backfills=bf, marks={"ISUS": 40.0})
    assert r.state == vb.MEASURED and r.n_fills == 1
    assert r.drawdown == pytest.approx(TRUTH_DD, abs=1e-6)


@pytest.mark.parametrize("kw,word", [
    ({"account": "U9999999"}, "account"),
    ({"with_trades": False}, "Trades"),
    ({"trades": [{**EXEC, "buySell": "BUY (Ca.)"}]}, "cancel"),
    ({"trades": [{**EXEC, "ibExecID": ""}]}, "ibExecID"),
    ({"trades": [{**EXEC, "currency": ""}]}, "currency"),
])
def test_cl280_a_statement_that_cannot_state_its_window_is_refused(kw, word):
    from adaptive_apex.connectors import fill_backfill as fb
    with pytest.raises(fb.StatementRefused) as e:
        fb.parse_flex(_flex(**kw), account_id=ACCOUNT)
    assert word in str(e.value)


def test_cl280_the_record_carries_provenance_and_no_account_number():
    from adaptive_apex.connectors import fill_backfill as fb
    data = _flex()
    read = fb.parse_flex(data, account_id=ACCOUNT)
    row = fb.backfill_row(read, recorded_at="2026-11-13T18:00:00Z",
                          origin="file:s.xml", n_held_new=0)
    import hashlib
    assert row["sha256"] == hashlib.sha256(data).hexdigest()
    assert ACCOUNT not in json.dumps(row)
    assert row["statement_from"] == "2026-10-01" and row["statement_to"] == "2026-11-12"


def test_cl280_backfills_subtract_from_holes_and_only_their_venue():
    from adaptive_apex.connectors import fill_backfill as fb
    holes = (("2026-10-01T00:00:00Z", "2026-10-21T00:00:00Z"),)
    bf = [{"venue": "ibkr", "window_from": "2026-10-05T00:00:00Z",
           "window_to": "2026-10-10T00:00:00Z"},
          {"venue": "kraken", "window_from": "2026-10-01T00:00:00Z",
           "window_to": "2026-10-30T00:00:00Z"}]
    assert fb.subtract("ibkr", holes, bf) == (
        ("2026-10-01T00:00:00Z", "2026-10-05T00:00:00Z"),
        ("2026-10-10T00:00:00Z", "2026-10-21T00:00:00Z"))


def test_cl280_flex_fetch_never_puts_the_token_in_what_it_returns():
    from adaptive_apex.connectors import fill_backfill as fb
    TOKEN = "123456789012345678901234"
    calls = []

    class R:
        def __init__(self, text):
            self.text, self.content, self.status_code = text, text.encode(), 200

    def http(url, params, timeout):
        calls.append((url, dict(params)))
        if "SendRequest" in url:
            return R("<FlexStatementResponse><Status>Success</Status>"
                     "<ReferenceCode>777</ReferenceCode></FlexStatementResponse>")
        if len(calls) == 2:
            return R("<FlexStatementResponse><Status>Warn</Status><ErrorCode>1019"
                     "</ErrorCode><ErrorMessage>Statement generation in progress."
                     "</ErrorMessage></FlexStatementResponse>")
        return R(_flex().decode())

    data = fb.fetch_flex(TOKEN, "99", http=http, sleep=lambda s: None)
    assert data == _flex()
    assert calls[1][1]["q"] == "777"
    with pytest.raises(fb.FlexError) as e:
        fb.fetch_flex(TOKEN, "99", sleep=lambda s: None,
                      http=lambda u, params, timeout: R(
                          "<FlexStatementResponse><Status>Fail</Status><ErrorCode>1012"
                          f"</ErrorCode><ErrorMessage>Token {TOKEN} expired.</ErrorMessage>"
                          "</FlexStatementResponse>"))
    assert TOKEN not in str(e.value) and "1012" in str(e.value)
