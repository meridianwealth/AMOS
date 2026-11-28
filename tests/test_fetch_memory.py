"""F14 / CL-66: the creation fetch path's memory — classify, park, back off,
break, budget. Every clause of `fetch_memory`'s policy, on fixed instants."""

from datetime import datetime, timedelta, timezone

import pytest

from adaptive_apex.data_vendors import fetch_memory as fm
from adaptive_apex.data_vendors import http_client as hc
from adaptive_apex.data_vendors import response_taxonomy as T
from adaptive_apex.data_vendors.exceptions import (
    VendorNotFoundError, VendorQuotaExhaustedError, VendorRequestRefusedError)
from adaptive_apex.data_vendors.refusal import refusal_from_exception

T0 = datetime(2026, 10, 19, 12, 0, tzinfo=timezone.utc)


def _mem(tmp_path=None):
    return fm.FetchMemory(str(tmp_path / "fm.jsonl") if tmp_path else None)


def _ref(vendor, status=None, code=None, detail="", retry_after=None):
    return {"vendor": vendor, "http_status": status, "body_code": code,
            "detail": detail, "retry_after": retry_after}


# -- the 404 the client used to lose ------------------------------------------
class _Resp:
    def __init__(self, status, headers=None):
        self.status_code, self.headers = status, headers or {}

    def json(self):
        raise ValueError("Expecting value")


class _Session:
    def __init__(self, resp):
        self.resp = resp

    def get(self, *a, **k):
        return self.resp


@pytest.mark.parametrize("status,cls,bucket", [
    (404, VendorNotFoundError, T.REFUSAL),
    (402, VendorQuotaExhaustedError, T.QUOTA),
    (400, VendorRequestRefusedError, T.FAULT),
])
def test_the_client_keeps_the_status_so_the_taxonomy_can_read_it(status, cls, bucket):
    c = hc.VendorHttpClient("k", session=_Session(_Resp(status)),
                            sleep_fn=lambda s: None)
    with pytest.raises(cls) as ei:
        c.get("https://eodhd.com/api/eod/ISDW.L")
    rec = refusal_from_exception(ei.value, vendor="eodhd", symbol="ISDW.L",
                                 interval="1d")
    assert rec.http_status == status and rec.classified
    assert fm.bucket_for(rec.as_row()).bucket == bucket


def test_a_404_is_not_a_malformed_response_any_more():
    """EODHD's measured 404 body is plain text 'Ticker Not Found.'; before
    F14 it reached `.json()` and was raised as MalformedVendorResponseError."""
    from adaptive_apex.data_vendors.exceptions import MalformedVendorResponseError
    c = hc.VendorHttpClient("k", session=_Session(_Resp(404)),
                            sleep_fn=lambda s: None)
    with pytest.raises(VendorNotFoundError) as ei:
        c.get("https://eodhd.com/api/eod/ISDW.L")
    assert not isinstance(ei.value, MalformedVendorResponseError)


# -- classification ------------------------------------------------------------
def test_measured_shapes_classify_as_the_vendor_meant_them():
    assert fm.bucket_for(_ref("binance", 400, "-1121")).bucket == T.REFUSAL
    assert fm.bucket_for(_ref("eodhd", 404)).bucket == T.REFUSAL
    assert fm.bucket_for(_ref("eodhd", 429, retry_after="5")).bucket == T.THROTTLE
    assert fm.bucket_for(_ref("eodhd", 402)).bucket == T.QUOTA
    # no status, but the recorded detail is the vendor's own 'nothing here'
    assert fm.bucket_for(_ref("eodhd", detail="IntradayUnavailable: X: EODHD "
                              "served no 1h bars since 2020-10-01")).bucket == T.REFUSAL
    assert fm.bucket_for(_ref("eodhd"), detail="non-JSON: Ticker Not Found."
                         ).bucket == T.REFUSAL
    # a link failure and an unknown shape stay FAULT (the taxonomy's loud default)
    assert fm.bucket_for(_ref("binance"), exc_type="URLError",
                         detail="connection reset").bucket == T.FAULT
    assert fm.bucket_for(_ref("eodhd", 500)).bucket == T.FAULT


# -- the policy ----------------------------------------------------------------
def test_a_refusal_is_parked_for_its_window_and_then_asked_again():
    m = _mem()
    m.record_failure("X@1h@binance", vendor="binance", now=T0,
                     refusal=_ref("binance", 400, "-1121"))
    assert not m.decide("X@1h@binance", vendor="binance",
                        now=T0 + timedelta(days=fm.PARK_DAYS - 1)).ask
    assert m.decide("X@1h@binance", vendor="binance",
                    now=T0 + timedelta(days=fm.PARK_DAYS, seconds=1)).ask


def test_refusals_never_trip_the_breaker():
    m = _mem()
    for i in range(50):
        m.record_failure(f"S{i}@1h@binance", vendor="binance", now=T0,
                         refusal=_ref("binance", 400, "-1121"))
    assert m.decide("HEALTHY@1h@binance", vendor="binance", now=T0).ask


def test_k_consecutive_faults_open_the_breaker_and_one_probe_closes_it():
    m = _mem()
    for i in range(fm.BREAKER_K):
        m.record_failure(f"S{i}@1d@eodhd", vendor="eodhd", now=T0,
                         refusal=_ref("eodhd", 503))
    d = m.decide("OTHER@1d@eodhd", vendor="eodhd", now=T0 + timedelta(minutes=1))
    assert d.verdict == fm.DEFER and "OPEN" in d.reason
    later = T0 + timedelta(seconds=fm.BREAKER_COOL_S + 1)
    assert m.decide("OTHER@1d@eodhd", vendor="eodhd", now=later).verdict == fm.PROBE
    # a second ask while the probe is in flight is deferred
    assert m.decide("THIRD@1d@eodhd", vendor="eodhd", now=later).verdict == fm.DEFER
    m.record_success("OTHER@1d@eodhd", vendor="eodhd", now=later)
    assert m.decide("THIRD@1d@eodhd", vendor="eodhd", now=later).verdict == fm.ASK


def test_a_failed_probe_reopens_with_a_longer_cooldown():
    m = _mem()
    for i in range(fm.BREAKER_K):
        m.record_failure(f"S{i}", vendor="v", now=T0, refusal=_ref("v", 503))
    later = T0 + timedelta(seconds=fm.BREAKER_COOL_S + 1)
    assert m.decide("P", vendor="v", now=later).verdict == fm.PROBE
    m.record_failure("P", vendor="v", now=later, refusal=_ref("v", 503))
    vs = m.vendors["v"]
    assert vs.cool_s == 2 * fm.BREAKER_COOL_S
    assert not m.decide("Q", vendor="v",
                        now=later + timedelta(seconds=fm.BREAKER_COOL_S + 1)).ask


def test_a_throttle_pauses_the_whole_vendor_for_retry_after():
    m = _mem()
    m.record_failure("A", vendor="binance", now=T0,
                     refusal=_ref("binance", 429, retry_after="120"))
    assert not m.decide("B", vendor="binance", now=T0 + timedelta(seconds=60)).ask
    assert m.decide("B", vendor="binance", now=T0 + timedelta(seconds=121)).ask


def test_retry_after_reads_seconds_and_http_dates():
    assert fm.retry_after_s("30", T0) == 30.0
    assert fm.retry_after_s("Mon, 19 Oct 2026 12:02:00 GMT", T0) == 120.0
    assert fm.retry_after_s("nonsense", T0) is None


def test_a_spent_quota_waits_until_utc_midnight():
    m = _mem()
    m.record_failure("A", vendor="eodhd", now=T0, refusal=_ref("eodhd", 402))
    assert not m.decide("B", vendor="eodhd", now=T0 + timedelta(hours=11)).ask
    assert m.decide("B", vendor="eodhd",
                    now=datetime(2026, 10, 20, 0, 0, 1, tzinfo=timezone.utc)).ask


def test_fault_backoff_is_capped_full_jitter_and_deterministic():
    delays = [fm.fault_delay_s("K", n) for n in range(1, 30)]
    assert delays == [fm.fault_delay_s("K", n) for n in range(1, 30)]
    for n, d in enumerate(delays, start=1):
        span = min(fm.FAULT_CAP_S, fm.FAULT_BASE_S * 2 ** (n - 1))
        assert fm.FAULT_BASE_S / 10 <= d <= max(span, fm.FAULT_BASE_S / 10)
    assert max(delays) <= fm.FAULT_CAP_S
    # jitter actually spreads: not every draw at the ceiling
    assert len({round(d) for d in delays}) > 20


def test_the_retry_budget_defers_and_never_records_a_failure():
    m = _mem()
    for i in range(30):
        m.record_failure(f"S{i}", vendor="v", now=T0,
                         refusal=_ref("v", detail="served no bars"))
    later = T0 + timedelta(days=fm.PARK_DAYS + 1)
    verdicts = [m.decide(f"S{i}", vendor="v", now=later).ask for i in range(30)]
    assert sum(verdicts) == fm.RETRY_FLOOR       # floor of re-asks, then budget
    assert all(m.keys[f"S{i}"].failures == 1 for i in range(30))


def test_a_success_forgets_the_key_and_the_store_folds_back(tmp_path):
    m = _mem(tmp_path)
    m.record_failure("A", vendor="eodhd", now=T0, refusal=_ref("eodhd", 404))
    m.record_failure("B", vendor="eodhd", now=T0, refusal=_ref("eodhd", 503))
    m.record_success("B", vendor="eodhd", now=T0 + timedelta(hours=2))
    again = _mem(tmp_path)
    assert set(again.keys) == {"A"} and again.keys["A"].bucket == T.REFUSAL


def test_a_clean_key_writes_nothing(tmp_path):
    m = _mem(tmp_path)
    m.record_success("A", vendor="v", now=T0)
    assert not (tmp_path / "fm.jsonl").exists()


def test_the_intraday_path_carries_the_vendors_status_and_says_what_it_means(monkeypatch):
    """`market_data._eodhd_intraday` wrapped a urllib HTTPError and kept the
    status only in its sentence, which also said 'the plan's entitlement'
    for a 404. Measured in the loop's dated window: 57 asks each for 300.HK
    and the .TSE names, every one filed as a FAULT."""
    import io
    import urllib.error
    import urllib.request
    from adaptive_apex.data_vendors import market_data as md

    def refuse(*a, **k):
        raise urllib.error.HTTPError("https://eodhd.com/api/intraday/300.HK",
                                     404, "Not Found", {}, io.BytesIO(b""))
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "CACHE", md.CACHE.parent / "__no_cache_f14__")
    with pytest.raises(md.IntradayUnavailable) as ei:
        md._eodhd_intraday("300.HK", "1h", fetched_on="2026-10-19")
    assert ei.value.code == 404 and "holds no bars" in str(ei.value)
    rec = refusal_from_exception(ei.value, vendor="eodhd", symbol="300.HK",
                                 interval="1h")
    assert rec.http_status == 404
    assert fm.bucket_for(rec.as_row()).bucket == T.REFUSAL
