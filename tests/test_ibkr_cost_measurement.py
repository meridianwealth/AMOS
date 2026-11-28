"""Measuring costs without trading — the research act of 2026-09-22
(ledger addendum 326): the broker's what-if commission preview and the
quote-sampled spread, on a stubbed Client Portal session, plus the EDGE
estimator's planted-world behaviour (its noise floor at high volatility
is the finding that sends liquid names to quotes).
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import spread_estimate as se   # noqa: E402


def _script(name):
    spec = importlib.util.spec_from_file_location(f"scripts.{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"scripts.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


class _Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")


class _Session:
    """A planted Client Portal gateway: authenticated or not, one account,
    a secdef search, snapshots with a moving bid/ask, and a what-if that
    returns the broker's shape with a commission range."""

    def __init__(self, authenticated=True, quotes=None, md_grade="RB"):
        self.authenticated = authenticated
        self.calls = []
        self.quotes = quotes or [(614.98, 615.02)]
        self._i = 0
        #: IBKR field 6509. `RB` is what the live gateway returned for an open
        #: market on 2026-09-29 (realtime, book). **The default is realtime because
        #: that is what an open venue reports**, and the sampler counts only
        #: realtime samples since 2026-09-29 — a closed-market frozen width read
        #: 274.4 bps against a Roll-15m 3.58 on 2026-09-27 and was caught by a
        #: human rather than by this field. Pass `md_grade="Z"` for the frozen case.
        self.md_grade = md_grade

    def post(self, url, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        if url.endswith("/iserver/auth/status"):
            return _Resp({"authenticated": self.authenticated})
        if url.endswith("/iserver/secdef/search"):
            # F90 / CL-352 (2026-10-20): the row carries `symbol` and `sections`,
            # both properties of IBKR's documented secdefSearchResponse (OpenAPI
            # 2.41.0); the old row lacked them, a shape nobody read, and the
            # resolver now proves the row IS the contract asked for.
            return _Resp([{"conid": 4391, "description": "AMD NASDAQ",
                           "symbol": "AMD", "sections": [{"secType": "STK"}]}])
        if url.endswith("/orders/whatif"):
            qty = json["orders"][0]["quantity"]
            comm = max(0.35, 0.0035 * qty)
            # `Y08 CP-PREVIEW-UNITS` (2026-10-01): the shape here was INVENTED
            # and the venue's is different. Captured live under an
            # authenticated session, IBKR returns the AMOUNT FIRST, then the
            # currency, then the share count, and it tracks the quantity:
            #     "10.03 GBP (0.1222 Shares)"   (ISUS, a GBP contract)
            #     "999.38 USD (1.625 Shares)"   (AMD,  a USD contract)
            # The old literal was "USD 33.00" — currency first and fixed — so
            # this test passed against a fiction, and the defect Y08 fixes was
            # invisible to it.
            ordered = qty * 615.0
            return _Resp({"amount": {"amount": f"{ordered:,.2f} USD ({qty} Shares)",
                                     "commission": f"{comm:.2f}",
                                     "total": f"{ordered + comm:,.2f} USD"},
                          "equity": {"current": "1,000"}, "warn": ""})
        if url.endswith("/orders"):
            raise AssertionError("the preview must never hit the live orders endpoint")
        return _Resp({}, 404)

    def get(self, url, params=None, timeout=None):
        self.calls.append(("GET", url, params))
        if url.endswith("/iserver/accounts"):
            return _Resp({"accounts": ["U123"]})
        if url.endswith("/marketdata/snapshot"):
            bid, ask = self.quotes[self._i % len(self.quotes)]
            self._i += 1
            row = {"31": "615.00", "84": bid, "86": ask,
                   "85": "500K", "88": "1M"}
            if self.md_grade is not None:
                row["6509"] = self.md_grade
            return _Resp([row])
        if url.endswith("/tickle"):
            # The documented keepalive. The sampler tickles on a 60s cadence
            # because a ten-minute run on 2026-09-29 lost its session partway.
            return _Resp({"session": "ok"})
        return _Resp({}, 404)


def test_the_what_if_preview_records_the_brokers_commission_and_places_nothing(tmp_path):
    mod = _script("ibkr_cost_preview")
    out = tmp_path / "previews.jsonl"
    s = _Session()
    rows = mod.run(on="2026-09-23", specs=[("AMD.US", 33.0), ("AMD.US", 100_000.0)],
                   session=s, base="https://gw", timeout=5, configured={},
                   out_path=str(out))
    assert len(rows) == 4                                    # BUY and SELL per spec
    small = [r for r in rows if r["notional_usd"] == 33.0][0]
    assert small["commission_usd"] == 0.35 and small["commission_bps"] == pytest.approx(106.06, rel=1e-3)
    assert small["quantity"] == pytest.approx(33.0 / 615.0, abs=1e-4)
    big = [r for r in rows if r["notional_usd"] == 100_000.0][0]
    assert big["commission_usd"] == pytest.approx(0.0035 * 100_000 / 615.0, abs=0.01)   # the stub rounds to cents
    assert big["commission_bps"] < 0.1
    assert small["conid_source"].startswith("secdef search")
    assert all(r["commission_found_at"] == "amount.commission" for r in rows)
    assert not any(c[1].endswith("/orders") for c in s.calls)
    saved = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert len(saved) == 4 and saved[0]["raw_response"]["amount"]["commission"]


def test_the_preview_refuses_without_a_login_and_writes_nothing(tmp_path):
    mod = _script("ibkr_cost_preview")
    out = tmp_path / "previews.jsonl"
    with pytest.raises(mod.PreviewRefused, match="NOT authenticated"):
        mod.run(on="2026-09-23", specs=[("AMD.US", 33.0)], session=_Session(authenticated=False),
                base="https://gw", timeout=5, configured={}, out_path=str(out))
    assert not out.exists()
    with pytest.raises(mod.PreviewRefused, match="positive"):
        mod.run(on="2026-09-23", specs=[("AMD.US", 0.0)], session=_Session(),
                base="https://gw", timeout=5, configured={}, out_path=str(out))


def test_the_commission_parser_takes_the_upper_of_a_range_and_reports_absence():
    mod = _script("ibkr_cost_preview")
    assert mod.parse_commission({"amount": {"commission": "0.33..0.35"}}) == (0.35, "amount.commission")
    assert mod.parse_commission({"amount": {"commission": "USD 1.30"}}) == (1.30, "amount.commission")
    assert mod.parse_commission({"equity": {}})[0] is None


def test_the_quote_sampler_reports_the_median_and_never_counts_a_one_sided_quote(tmp_path):
    mod = _script("ibkr_quote_spread")
    out = tmp_path / "spreads.jsonl"
    quotes = [(614.98, 615.02), (614.97, 615.03), (None, 615.02), (614.99, 615.01)]
    s = _Session(quotes=quotes)
    slept = []
    rows = mod.run(on="2026-09-23", symbols=["AMD.US"], samples=4, interval_s=20.0, session=s,
                   base="https://gw", timeout=5, configured={"AMD": "4391"}, out_path=str(out),
                   sleep=slept.append, clock=lambda: 1_790_000_000.0)
    r = rows[0]
    assert r["samples"] == 4 and r["two_sided"] == 3
    assert r["median_spread_bps"] == pytest.approx(0.65, abs=0.01)   # 0.04 / 615 * 1e4
    assert r["min_spread_bps"] == pytest.approx(0.325, abs=0.01)
    assert r["conid_source"] == "config symbol_to_conid"
    assert slept == [20.0, 20.0, 20.0]
    assert r["series"][2]["spread_bps"] is None and r["series"][2]["two_sided"] is False
    assert out.exists()


def test_a_quote_the_venue_does_not_grade_realtime_is_recorded_and_NOT_counted(
        tmp_path):
    """**The 2026-09-27 error, as a mechanical check.**

    A Sunday snapshot of CHF/ZAR returned an identical bid/ask across six samples
    with placeholder sizes — a closed-market indicative width of 274.4 bps against
    a Roll-15m figure of 3.58, 77x out. It was discarded because a human noticed
    the repetition. IBKR's field 6509 says so directly and was not being requested.

    The quote is still RECORDED in full: the record is the evidence that a frozen
    read happened, and deleting it would lose that.
    """
    mod = _script("ibkr_quote_spread")
    out = tmp_path / "spreads.jsonl"
    s = _Session(quotes=[(19.38010, 19.91930)] * 4, md_grade="ZB")   # frozen
    rows = mod.run(on="2026-09-27", symbols=["AMD.US"], samples=4, interval_s=1.0,
                   session=s, base="https://gw", timeout=5,
                   configured={"AMD": "4391"}, out_path=str(out),
                   sleep=lambda _x: None, clock=lambda: 1_790_000_000.0)
    r = rows[0]
    assert r["samples"] == 4 and r["two_sided"] == 4
    assert r["realtime"] == 0 and r["counted"] == 0
    assert r["median_spread_bps"] is None, (
        "a frozen quote must not become a measurement")
    assert r["grades"] == ["frozen"]
    assert all(x["spread_bps"] is not None for x in r["series"]), (
        "the reading is still recorded — it is the evidence a frozen read happened")


def test_an_ABSENT_grade_is_not_read_as_realtime(tmp_path):
    """The venue not saying is the venue not saying. Treating silence as the best
    case is how a frozen quote becomes a measurement."""
    mod = _script("ibkr_quote_spread")
    out = tmp_path / "spreads.jsonl"
    s = _Session(md_grade=None)
    rows = mod.run(on="2026-09-29", symbols=["AMD.US"], samples=2, interval_s=1.0,
                   session=s, base="https://gw", timeout=5,
                   configured={"AMD": "4391"}, out_path=str(out),
                   sleep=lambda _x: None, clock=lambda: 1_790_000_000.0)
    assert rows[0]["counted"] == 0 and rows[0]["median_spread_bps"] is None
    assert rows[0]["grades"] == ["not reported"]


def test_a_run_that_dies_partway_KEEPS_the_samples_it_took(tmp_path):
    """**Ten minutes of live CHF/ZAR quotes were thrown away on 2026-09-29**
    because `raise_for_status` propagated out of `run` before the write.

    The samples already taken are real measurements. The summary says how far it
    got and why it stopped, so a partial run cannot pass for a complete one.
    """
    mod = _script("ibkr_quote_spread")
    out = tmp_path / "spreads.jsonl"

    class _Dies(_Session):
        def get(self, url, params=None, timeout=None):
            if url.endswith("/marketdata/snapshot") and self._i >= 3:
                raise RuntimeError("401 Client Error: Unauthorized")
            return super().get(url, params=params, timeout=timeout)

    s = _Dies()
    rows = mod.run(on="2026-09-29", symbols=["AMD.US"], samples=40,
                   interval_s=1.0, session=s, base="https://gw", timeout=5,
                   configured={"AMD": "4391"}, out_path=str(out),
                   sleep=lambda _x: None, clock=lambda: 1_790_000_000.0)
    r = rows[0]
    assert r["samples"] == 3, "the three good samples survive the failure"
    assert r["complete"] is False
    assert r["stopped_after_samples"] == 3
    assert "Unauthorized" in r["stop_reason"]
    assert r["median_spread_bps"] is not None, "three realtime samples still count"
    assert out.exists(), "a partial run still writes"


def test_the_sampler_tickles_so_a_long_run_does_not_lose_its_session(tmp_path):
    """`connectors/ibkr_adapter.py`: *"/tickle is the documented keepalive"*, on a
    60s cadence. This script did not tickle at all, so every run longer than the
    idle timeout lost its session — which is every run worth taking."""
    mod = _script("ibkr_quote_spread")
    out = tmp_path / "spreads.jsonl"
    s = _Session()
    now = [1_790_000_000.0]

    def clock():
        now[0] += 30.0          # 30s of wall clock per call
        return now[0]

    mod.run(on="2026-09-29", symbols=["AMD.US"], samples=8, interval_s=30.0,
            session=s, base="https://gw", timeout=5,
            configured={"AMD": "4391"}, out_path=str(out),
            sleep=lambda _x: None, clock=clock)
    tickles = [c for c in s.calls if str(c[1]).endswith("/tickle")]
    assert tickles, "a multi-minute run must keep its session alive"
    assert mod.TICKLE_EVERY_S == 60.0, (
        "one cadence for one venue — it matches connectors/ibkr_adapter.py")


def test_the_quote_sampler_refuses_without_a_login(tmp_path):
    mod = _script("ibkr_quote_spread")
    with pytest.raises(mod.PreviewRefused):
        mod.run(on="2026-09-23", symbols=["AMD.US"], samples=1, interval_s=0, session=_Session(False),
                base="https://gw", timeout=5, configured={}, out_path=str(tmp_path / "x.jsonl"))


# ------------------------------------------------------------------ EDGE

def _ohlc_world(s, v, n=2000, seed=1, obs=50):
    rng = random.Random(seed)
    m, O, H, L, C = 100.0, [], [], [], []
    for _ in range(n):
        px = []
        for _ in range(obs):
            m *= 1 + rng.gauss(0, v / obs ** 0.5)
            px.append(m * (1 + (s / 2 if rng.random() < 0.5 else -s / 2)))
        O.append(px[0]); H.append(max(px)); L.append(min(px)); C.append(px[-1])
    return O, H, L, C


def test_edge_recovers_a_planted_spread_at_moderate_volatility_and_has_a_noise_floor_at_high():
    O, H, L, C = _ohlc_world(0.0020, 0.005)
    assert se.edge_spread_bps(O, H, L, C)[0] == pytest.approx(20.0, abs=1.5)
    O, H, L, C = _ohlc_world(0.0100, 0.010)
    assert se.edge_spread_bps(O, H, L, C)[0] == pytest.approx(100.0, abs=5.0)
    # the finding: at 3% daily volatility a 2-bps spread reads tens of bps —
    # far better than Corwin-Schultz (~100) but not a measurement of 2
    O, H, L, C = _ohlc_world(0.0002, 0.030)
    e = se.edge_spread_bps(O, H, L, C)[0]
    assert 5.0 < e < 60.0 and se.cs_spread_bps(H, L)[0] > 80.0
    with pytest.raises(se.SpreadEstimateMisuse):
        se.edge_spread_bps([1, 2], [1, 2], [1, 2], [1, 2])
