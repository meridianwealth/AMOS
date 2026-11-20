r"""CL-805 (register row G38 `CP-PREVIEW-PENCE`, cluster F82): the IBKR cost
preview sizes an order from what the quote IS.

THE GAP (research/R-CL805-preview-pence.md, sections 1 and 5). The preview
turned a broker quote into a size without the quote's unit, its currency or
its kind: an LSE price in pence was divided into a notional named USD, so six
stored previews were about 100x too small and returned the per-order floor; a
`C` (previous close) or `H` (halted) price was sized as a live trade and the
prefix dropped; and a cold first snapshot, which IBKR documents as carrying no
data, refused the run.

WHAT IS BUILT. The size comes from the venue's own what-if at quantity 1 (the
money one share costs, in the listing's currency), so no unit and no rate is
guessed. The snapshot is read for the record, with a pre-flight, and its
prefix is kept. The declared unit in
`cost_registry.PRICE_UNITS_PER_LISTING_UNIT` is checked against the unit the
run derives, and what the venue priced is checked against what was asked.

The stub below is the estate's reading of the venue (the amount text is the
shape captured live on 2026-10-01, tests/test_ibkr_preview_units.py); it is
not IBKR's bytes, and the note says what a login still has to confirm.
"""
from __future__ import annotations

import importlib
import inspect
import json

import pytest

P = importlib.import_module("scripts.ibkr_cost_preview")


class _R:
    def __init__(self, body, code=200):
        self._b, self.status_code = body, code

    def json(self):
        return self._b

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")


class _Gateway:
    """One listing on a planted Client Portal gateway.

    `money` is what one share costs in `ccy`; `unit` is how many price units
    the venue quotes per unit of `ccy` (100 for a pence listing); `prefix` is
    field 31's prefix; `cold` snapshots carry no fields before a warm one.
    `probe_text` overrides the quantity-1 what-if's amount (an unreadable
    one); `shrink` makes the venue price a sized order that much smaller than
    its own quantity-1 answer implies (an inconsistent venue)."""

    def __init__(self, money=83.08, ccy="GBP", unit=100.0, prefix="", cold=0,
                 probe_text=None, shrink=1.0, never_warm=False):
        self.money, self.ccy, self.unit, self.prefix = money, ccy, unit, prefix
        self.cold, self.probe_text, self.shrink = cold, probe_text, shrink
        self.never_warm = never_warm
        self.snaps, self.whatifs, self.calls = 0, [], []

    def post(self, url, json=None, timeout=None, **_):
        self.calls.append(url)
        if url.endswith("auth/status"):
            return _R({"authenticated": True})
        if url.endswith("/orders/whatif"):
            q = json["orders"][0]["quantity"]
            self.whatifs.append(q)
            if q == 1 and self.probe_text is not None:
                text = self.probe_text
            else:
                amt = q * self.money / (1.0 if q == 1 else self.shrink)
                text = f"{amt:,.2f} {self.ccy} ({q} Shares)"
            return _R({"amount": {"amount": text, "commission": "1.06 USD"}})
        raise AssertionError(f"the preview must never POST {url}")

    def get(self, url, params=None, timeout=None):
        self.calls.append(url)
        if url.endswith("accounts"):
            return _R({"accounts": ["U0"]})
        if url.endswith("/marketdata/snapshot"):
            self.snaps += 1
            if self.never_warm or self.snaps <= self.cold:
                return _R([{"conid": 1}])
            return _R([{"31": f"{self.prefix}{self.money * self.unit:.2f}"}])
        return _R({}, 404)


def _run(monkeypatch, tmp_path, gw, symbol="ISUS", notional=1000.0):
    monkeypatch.setattr(P, "resolve_conid", lambda *a, **k: ("1", "stub"))
    out = tmp_path / "previews.jsonl"
    # `sleep` is passed only where `run` takes it, so the TWIN runs unchanged
    # on the code before CL-805 and is seen GREEN there.
    extra = ({"sleep": lambda s: None}
             if "sleep" in inspect.signature(P.run).parameters else {})
    rows = P.run(on="2026-11-20", specs=[(symbol, notional)], session=gw,
                 base="http://stub", timeout=1, configured={}, out_path=str(out),
                 **extra)
    saved = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert len(saved) == len(rows) == 2
    return rows


# ---------------------------------------------------------------- the plant

def test_PLANT_a_pence_listing_is_sized_at_the_notional_asked_not_a_hundredth(
        monkeypatch, tmp_path):
    """RED on the code before CL-805: 1,000 on ISUS priced 10.00 GBP, the
    shape of the six stored LSE rows. The venue must price what was asked."""
    rows = _run(monkeypatch, tmp_path, _Gateway(prefix="C"))
    buy = rows[0]
    assert buy["ordered_currency"] == "GBP"
    assert buy["ordered_amount"] == pytest.approx(1000.0, rel=0.01)
    assert buy["notional"] == 1000.0 and buy["notional_currency"] == "GBP"
    assert buy["size_check"] == "OK"


def test_TWIN_a_dollar_listing_is_sized_at_the_notional_asked(monkeypatch, tmp_path):
    """GREEN before and after: the same path on a listing quoted in its own
    currency's unit, the shape of the stored AMD rows."""
    rows = _run(monkeypatch, tmp_path, _Gateway(money=615.0, ccy="USD", unit=1.0),
                symbol="AMD.US")
    buy = rows[0]
    assert buy["ordered_currency"] == "USD"
    assert buy["ordered_amount"] == pytest.approx(1000.0, rel=0.01)
    assert buy["notional_usd"] == 1000.0
    assert buy["commission_bps"] == pytest.approx(1.06 / buy["ordered_amount"] * 1e4)


# ------------------------------------------------------- the quote's kind

@pytest.mark.parametrize("prefix,kind", [("", "last"), ("C", "previous_close"),
                                         ("H", "halted")])
def test_the_prefix_is_kept_with_the_price_and_names_its_kind(
        monkeypatch, tmp_path, prefix, kind):
    rows = _run(monkeypatch, tmp_path, _Gateway(prefix=prefix))
    for r in rows:
        assert r["price_kind"] == kind
        assert r["price_raw"] == f"{prefix}8308.00"
        assert r["last_price"] == 8308.0


def test_parse_price_refuses_a_prefix_it_does_not_know():
    """A letter nobody declared is not dropped and is not read as a price."""
    assert P.parse_price("8308.00") == (8308.0, "last")
    assert P.parse_price("C8308.00") == (8308.0, "previous_close")
    assert P.parse_price("H8,308.00") == (8308.0, "halted")
    value, kind = P.parse_price("X8308.00")
    assert value is None and "X" in kind
    assert P.parse_price(None) == (None, "absent")
    assert P.parse_price("") == (None, "absent")
    assert P.parse_price(615.0) == (615.0, "last")


# ----------------------------------------------------- the cold snapshot

def test_a_cold_first_snapshot_does_not_refuse_the_run(monkeypatch, tmp_path):
    """RED before CL-805: the 2026-10-05 refusal, word for word. IBKR's first
    snapshot request opens the stream and carries no data."""
    gw = _Gateway(prefix="C", cold=1)
    rows = _run(monkeypatch, tmp_path, gw)
    assert rows[0]["size_check"] == "OK"
    assert rows[0]["last_price"] == 8308.0 and rows[0]["snapshot_attempts"] == 2


def test_a_snapshot_that_never_warms_still_sizes_and_says_the_unit_is_unchecked(
        monkeypatch, tmp_path):
    """The size does not rest on the snapshot, so a gateway with no market
    data still measures; what it cannot do is check the unit, and it says so."""
    rows = _run(monkeypatch, tmp_path, _Gateway(never_warm=True))
    r = rows[0]
    assert r["size_check"] == "OK" and r["last_price"] is None
    assert r["snapshot_attempts"] == P.SNAPSHOT_ATTEMPTS
    assert r["price_unit_check"].startswith("UNCHECKED")


# ---------------------------------------------------------------- the unit

def test_the_declared_unit_is_read_from_the_registry_and_checked(monkeypatch, tmp_path):
    r = _run(monkeypatch, tmp_path, _Gateway())[0]
    assert r["price_unit_declared"] == 100.0
    assert r["price_unit_derived"] == pytest.approx(100.0)
    assert r["price_unit_check"] == "AGREES"
    assert r["sized_by"].startswith("venue what-if at quantity 1")


def test_a_declared_unit_the_venue_contradicts_is_named_and_the_size_stays_right(
        monkeypatch, tmp_path):
    """The registry says ISUS is quoted in pence; this venue quotes pounds.
    Two owners disagree, and that is the finding (R4 a): it is named on the
    row, and the size, which rests on neither, is still what was asked."""
    r = _run(monkeypatch, tmp_path, _Gateway(unit=1.0))[0]
    assert r["price_unit_check"].startswith("DISAGREES")
    assert r["size_check"] == "OK"
    assert P.failed_checks([r])


def test_an_undeclared_listing_is_sized_and_its_derived_unit_is_offered(
        monkeypatch, tmp_path):
    """DPLM.LSE has no row in the unit map. It is not refused and not guessed:
    the venue's own money price sizes it, and the unit this run derived is
    recorded so the listing can be declared from data."""
    r = _run(monkeypatch, tmp_path, _Gateway(money=45.20), symbol="DPLM.LSE")[0]
    assert r["price_unit_declared"] is None
    assert r["price_unit_derived"] == pytest.approx(100.0)
    assert r["price_unit_check"].startswith("UNDECLARED")
    assert r["ordered_amount"] == pytest.approx(1000.0, rel=0.01)


# ------------------------------------------------------------ the currency

def test_a_venue_currency_the_registry_contradicts_refuses_before_sizing(
        monkeypatch, tmp_path):
    """`LISTING_CURRENCY` declares ISUS in GBP. A venue pricing it in USD is a
    different contract or a wrong declaration; neither is priced."""
    gw = _Gateway(ccy="USD")
    monkeypatch.setattr(P, "resolve_conid", lambda *a, **k: ("1", "stub"))
    out = tmp_path / "p.jsonl"
    with pytest.raises(P.PreviewRefused, match="GBP"):
        P.run(on="2026-11-20", specs=[("ISUS", 1000.0)], session=gw, base="http://stub",
              timeout=1, configured={}, out_path=str(out), sleep=lambda s: None)
    assert gw.whatifs == [1] and not out.exists()


def test_a_non_dollar_row_does_not_call_its_notional_dollars(monkeypatch, tmp_path):
    """`notional_usd` was written for a GBP order; a reader taking the field
    at its name was misled. It is a number only when the venue prices USD."""
    r = _run(monkeypatch, tmp_path, _Gateway())[0]
    assert r["notional_usd"] is None and r["notional_currency"] == "GBP"
    assert r["commission_bps"] is None and "GBP" in r["commission_bps_absent"]


# ---------------------------------------------------------- the size check

def test_a_venue_that_prices_less_than_was_asked_fails_the_size_check(
        monkeypatch, tmp_path):
    """The check the register asked for, on the arithmetic that can see it:
    what the venue priced against what was asked. The row is still written,
    because the venue's answer is a measurement, and no bps is claimed."""
    rows = _run(monkeypatch, tmp_path,
                _Gateway(money=615.0, ccy="USD", unit=1.0, shrink=100.0), symbol="AMD.US")
    r = rows[0]
    assert r["size_check"].startswith("FAILED")
    assert r["commission_bps"] is None and "size check" in r["commission_bps_absent"]
    assert P.failed_checks(rows)


def test_a_clean_run_reports_no_failed_check(monkeypatch, tmp_path):
    assert P.failed_checks(_run(monkeypatch, tmp_path, _Gateway())) == []


# ------------------------------------------- when the venue will not answer

def test_an_unreadable_quantity_1_answer_falls_back_to_the_declared_unit(
        monkeypatch, tmp_path):
    """With no money price from the venue, the snapshot price divided by the
    DECLARED unit sizes the order, and the row says which route it took."""
    r = _run(monkeypatch, tmp_path, _Gateway(probe_text="n/a"))[0]
    assert r["sized_by"].startswith("snapshot price over the declared unit")
    assert r["ordered_amount"] == pytest.approx(1000.0, rel=0.01)
    assert r["notional_currency"] == "GBP" and r["size_check"] == "OK"


def test_no_money_price_and_no_declared_unit_refuses_and_names_the_map(
        monkeypatch, tmp_path):
    gw = _Gateway(money=45.20, probe_text="n/a")
    monkeypatch.setattr(P, "resolve_conid", lambda *a, **k: ("1", "stub"))
    with pytest.raises(P.PreviewRefused, match="PRICE_UNITS_PER_LISTING_UNIT"):
        P.run(on="2026-11-20", specs=[("DPLM.LSE", 1000.0)], session=gw,
              base="http://stub", timeout=1, configured={},
              out_path=str(tmp_path / "p.jsonl"), sleep=lambda s: None)


def test_a_previous_close_is_not_used_to_size_on_the_fallback_route(
        monkeypatch, tmp_path):
    """On the fallback the snapshot price IS the size. A previous close or a
    halted price is not a live trade, so it is refused there by its kind."""
    gw = _Gateway(prefix="C", probe_text="n/a")
    monkeypatch.setattr(P, "resolve_conid", lambda *a, **k: ("1", "stub"))
    with pytest.raises(P.PreviewRefused, match="previous_close"):
        P.run(on="2026-11-20", specs=[("ISUS", 1000.0)], session=gw,
              base="http://stub", timeout=1, configured={},
              out_path=str(tmp_path / "p.jsonl"), sleep=lambda s: None)


def test_the_preview_never_reaches_the_live_orders_endpoint(monkeypatch, tmp_path):
    gw = _Gateway()
    _run(monkeypatch, tmp_path, gw)
    assert gw.whatifs[0] == 1 and len(gw.whatifs) == 3
    assert not any(u.endswith("/orders") for u in gw.calls)


# ------------------------------------------------- the quote sampler's last

def test_the_quote_sampler_labels_its_last_by_the_prefix():
    Q = importlib.import_module("scripts.ibkr_quote_spread")

    class _S:
        def get(self, url, params=None, timeout=None):
            return _R([{"31": "C615.00", "84": "614.98", "86": "615.02", "6509": "RB"}])

    s = Q.sample_once(_S(), "http://stub", "1", "AMD.US", 1, "2026-11-20 15:00:00")
    assert s["last"] == 615.0 and s["last_kind"] == "previous_close"
    assert s["spread_bps"] is not None


# ------------------------------------------------- the reader of the store

def test_two_non_dollar_previews_of_different_size_stay_two_measurements(tmp_path):
    """`latest_measurements` keyed a preview on `notional_usd`. With that
    field honest (None for a GBP order) two sizes must not fold into one."""
    from adaptive_apex.execution import venue_fee_measure as V
    base = {"run_on": "2026-11-20", "symbol": "ISUS", "side": "BUY",
            "commission_usd": 1.06, "commission_bps": None, "notional_usd": None,
            "notional_currency": "GBP", "ordered_currency": "GBP",
            "raw_response": {}}
    old = {"run_on": "2026-10-01", "symbol": "AMD.US", "side": "BUY",
           "commission_usd": 0.36, "commission_bps": 3.6, "notional_usd": 1000.0,
           "raw_response": {}}
    rows = [dict(base, notional=1000.0, ordered_amount=1000.0),
            dict(base, notional=5000.0, ordered_amount=5000.0), old]
    (tmp_path / V.IBKR_PREVIEWS_BASENAME).write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    got = [m for m in V.latest_measurements(str(tmp_path)) if m["source"] == "what-if preview"]
    assert sorted(m["ordered_amount"] for m in got if m["instrument"] == "ISUS") == [1000.0, 5000.0]
    amd = [m for m in got if m["instrument"] == "AMD.US"]
    assert len(amd) == 1 and amd[0]["notional_usd"] == 1000.0
