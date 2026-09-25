r"""HC-DQ-0: a refusal carries (vendor, http_status, body_code) as FIELDS.

The row's pin: **"every refusal row carries `(vendor, http_status,
body_code)`; a row that cannot be classified is FAULT, never silently
dropped."** Both clauses are below.

THE MEASUREMENT THAT STATES THE DEFECT
========================================
Taken 2026-09-25 over `data/loop_state/bg_progress.jsonl`:

      141,718   progress rows
       28,494   refusal rows
       23,159   carrying NO extractable HTTP status - 81%
            0   carrying the vendor, anywhere

The 2026-09-24 handler fix stopped discarding the exception message, which
put the status into PROSE. **Prose is progress and it is not a field**;
anything computing over it would be parsing English, which is the language
judgement `REG-35e`'s break-test refuted.

THIS RECORDS; IT DOES NOT CLASSIFY
====================================
`HC-DQ-1` is the four-bucket taxonomy and is a separate row. Classifying
here would build that row inside this one and leave neither reviewable.
"""

from __future__ import annotations

import io
import json
import urllib.error

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors.refusal import (
    RefusalRecord, body_code_of, refusal_from_exception,
    refusal_from_response,
)


def _http_error(status: int, body: bytes = b"") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        "https://api.example.com/x", status, "reason", {}, io.BytesIO(body))


# --------------------------------------------------------------------------
# THE PIN, CLAUSE 1 — the triple, as fields
# --------------------------------------------------------------------------

def test_a_binance_refusal_carries_all_three():
    """The measured shape: HTTP 400 with the vendor's own code in the body."""
    exc = _http_error(400, b'{"code":-1121,"msg":"Invalid symbol."}')
    r = refusal_from_exception(exc, vendor="binance", symbol="FHE-USD.CC",
                               interval="4h")
    assert (r.vendor, r.http_status, r.body_code) == ("binance", 400, "-1121")
    assert r.classified is True
    assert set(r.as_row()) >= {"vendor", "http_status", "body_code"}


def test_a_kraken_refusal_arrives_on_a_200_and_is_still_caught():
    """**The case a status-only record is structurally blind to.**

    Addendum 404 measured it: Kraken returns HTTP 200 with
    `{"error":["EQuery:Unknown asset pair"]}` — it does not use HTTP status
    as a fault channel at all. Nothing raised, nothing failed, and the
    request did not succeed. This is why `body_code` is in the pin and not
    an optional extra.
    """
    r = refusal_from_response('{"error":["EQuery:Unknown asset pair"]}',
                              vendor="kraken", symbol="XBTUSD",
                              interval="1h")
    assert r.http_status == 200
    assert r.body_code == "EQuery:Unknown asset pair"
    assert r.classified is True


def test_binances_empty_two_hundred_is_a_named_answer_not_a_silence():
    """The third measured shape: HTTP 200, well-formed body, empty list.

    Not an error code and not nothing. Named, so it can be counted.
    """
    assert body_code_of("[]") == "EMPTY_LIST"
    r = refusal_from_response("[]", vendor="binance", symbol="X-USD.CC",
                              interval="15m")
    assert r.body_code == "EMPTY_LIST" and r.classified is True


def test_a_status_is_recovered_from_the_text_when_the_object_has_none():
    """Some layers re-raise, losing the HTTPError and keeping its message.

    A fallback, explicitly second-best: the exception's own `code` is read
    first, and this only runs when there is not one.
    """
    r = refusal_from_exception(
        RuntimeError("HTTP Error 429: Too Many Requests"),
        vendor="binance", symbol="X-USD.CC", interval="1h")
    assert r.http_status == 429 and r.classified is True


# --------------------------------------------------------------------------
# THE PIN, CLAUSE 2 — unclassifiable is a VALUE, never a dropped row
# --------------------------------------------------------------------------

def test_an_unrecognised_refusal_still_produces_a_row():
    """"A row that cannot be classified is FAULT, never silently dropped."

    The row exists, the text survives, and `classified` is False. Dropping
    it would make the shapes nobody anticipated the invisible ones — which
    is how 23,159 rows came to carry nothing at all.
    """
    r = refusal_from_exception(TimeoutError("connection timed out"),
                               vendor="eodhd", symbol="AMD.US",
                               interval="1h")
    assert isinstance(r, RefusalRecord)
    assert r.classified is False
    assert r.http_status is None and r.body_code is None
    assert "TimeoutError" in r.detail
    assert r.vendor == "eodhd" and r.symbol == "AMD.US"


def test_an_unreadable_body_does_not_lose_the_status():
    """Partial knowledge is recorded as partial, not discarded wholesale."""
    r = refusal_from_exception(_http_error(503, b"<html>gateway</html>"),
                               vendor="eodhd", symbol="AMD.US",
                               interval="1h")
    assert r.http_status == 503 and r.body_code is None
    assert r.classified is True


def test_body_code_of_refuses_to_guess():
    for body in ("", "not json at all", '{"msg":"no code here"}', "{}"):
        assert body_code_of(body) is None


# --------------------------------------------------------------------------
# THE VENDOR COMES FROM ONE DECLARATION — the anti-drift check
# --------------------------------------------------------------------------

CASES = [
    ("BTC-USD.CC", "15m", "binance"),
    ("BTC-USD.CC", "1h", "binance"),
    ("BTC-USD.CC", "4h", "binance"),
    ("BTC-USD.CC", "8h", "binance"),
    ("BTC-USD.CC", "1d", "eodhd"),
    ("AMD.US", "15m", "eodhd"),
    ("AMD.US", "1h", "eodhd"),
    ("AMD.US", "1d", "eodhd"),
]


@pytest.mark.parametrize("symbol,interval,expected", CASES)
def test_vendor_for_says_what_get_bars_actually_does(symbol, interval,
                                                     expected, tmp_path,
                                                     monkeypatch):
    """**Asserted against the BRANCH, not against a restatement of the rule.**

    `vendor_for` exists so the refusal recorder does not carry a second copy
    of the routing — a second copy is R-002's shape and would drift the
    first time a vendor moved, invisibly, because both copies would still
    "work". This test is what makes the single declaration true rather than
    merely intended: it records which fetcher `get_bars` really reaches.
    """
    called = []
    monkeypatch.setattr(md, "CACHE", tmp_path / "cache")

    def _eodhd(sym, iv, **kw):
        called.append("eodhd")
        return [("2026-01-01 00:00", 1.0)]

    def _daily(spec, **kw):
        called.append("eodhd")
        return [("2026-01-01", 1.0)]

    def _urlopen(req, timeout=None):
        called.append("binance")
        raise urllib.error.HTTPError(
            getattr(req, "full_url", "u"), 400, "Bad Request", {},
            io.BytesIO(b'{"code":-1121}'))

    monkeypatch.setattr(md, "_eodhd_intraday", _eodhd)
    monkeypatch.setattr(md, "get_daily", _daily)
    monkeypatch.setattr("urllib.request.urlopen", _urlopen)

    assert md.vendor_for(symbol, interval) == expected
    try:
        md.get_bars({"symbol": symbol}, interval=interval,
                    fetched_on="2026-09-25")
    except Exception:
        pass
    assert called and called[0] == expected, (
        f"vendor_for says {expected} but get_bars reached {called!r}")


def test_the_branch_probe_would_notice_a_wrong_answer():
    """Before trusting the eight passes above.

    If `vendor_for` were a constant, four of the eight cases would fail —
    so the parametrised set is not satisfiable by any single answer.
    """
    answers = {md.vendor_for(s, i) for s, i, _ in CASES}
    assert answers == {"binance", "eodhd"}


# --------------------------------------------------------------------------
# THE ROW THE LOOP WRITES
# --------------------------------------------------------------------------

def test_the_loop_writes_the_triple_beside_the_sentence(tmp_path,
                                                        monkeypatch):
    """The sentence stays for a reader; the fields are what a gate reads.

    Replacing the sentence would have been the tempting move and it would
    have destroyed the only thing 23,159 historical rows still carry.
    """
    import importlib
    lb = importlib.import_module("scripts.loop_background")
    monkeypatch.setattr(lb, "STATE", tmp_path)
    monkeypatch.setattr(lb, "PROGRESS", tmp_path / "bg_progress.jsonl")
    monkeypatch.setattr(lb, "_PRED_SEAM", None)

    refusal = lb._refusal_row(_http_error(400, b'{"code":-1121}'),
                              "FHE-USD.CC", "4h")
    lb.mark("FHE-USD.CC@4h", "no data: HTTPError: HTTP Error 400",
            refusal=refusal)

    rows = [json.loads(line) for line in
            (tmp_path / "bg_progress.jsonl").read_text(
                encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1
    row = rows[0]
    assert row["outcome"].startswith("no data"), "the sentence was lost"
    assert row["refusal"]["vendor"] == "binance"
    assert row["refusal"]["http_status"] == 400
    assert row["refusal"]["body_code"] == "-1121"


def test_a_record_failure_never_stops_a_cell(monkeypatch):
    """Recording is evidence; losing a cell to bookkeeping costs more.

    `_refusal_row` returns None rather than raising, and `mark` omits the
    field rather than writing a half-row.
    """
    import importlib
    lb = importlib.import_module("scripts.loop_background")
    monkeypatch.setattr(md, "vendor_for",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError()))
    assert lb._refusal_row(_http_error(400), "X.CC", "1h") is None
