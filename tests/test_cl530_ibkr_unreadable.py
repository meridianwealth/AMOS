"""F72 / CL-530: an IBKR read the gateway refused is a FAILED read, never an
empty account; the gateway's session word is recorded and paged; past OK runs
the venue never served are voided by its own log, never by inference."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.alerts import rules, wording                                   # noqa: E402
from adaptive_apex.connectors import fill_capture as fc                           # noqa: E402
from adaptive_apex.connectors import ibkr_session as ibs                          # noqa: E402
from adaptive_apex.connectors.ibkr_state_provider import (                        # noqa: E402
    IBKRStateConfig, IBKRStateProvider)
from adaptive_apex.connectors.venue_telemetry import fetch_ibkr_fills             # noqa: E402
from adaptive_apex.execution.venue_errors import VenueError                       # noqa: E402
from adaptive_apex.runtime.order_rejection import RejectionClass                  # noqa: E402
import capture_voids as cv                                                        # noqa: E402


class _R:
    def __init__(self, status, body):
        self.status_code, self._b = status, body
        self.text = ""

    def json(self):
        if isinstance(self._b, Exception):
            raise self._b
        return self._b


def _provider(status, body, account="U1"):
    p = IBKRStateProvider(IBKRStateConfig(gateway_url="https://localhost:5000", account_id=account))
    p.s.get = lambda *a, **k: _R(status, body)
    return p


# ------------------------------------------------------------ the plant / twin

def test_plant_a_logged_out_gateway_is_a_failed_read_not_an_empty_account():
    """RED on HEAD: `fills_recent` answered a 401 with []."""
    with pytest.raises(ibs.NotAuthenticated):
        _provider(401, {"error": "not authenticated"}).fills_recent(days=7)


def test_twin_a_served_answer_is_returned_unchanged():
    assert _provider(200, [{"execution_id": "E1"}]).fills_recent(days=7) == [{"execution_id": "E1"}]


# ------------------------------------------------------------ the provider

@pytest.mark.parametrize("meth", ["_positions", "_orders", "_account_summary", "_fills_recent"])
def test_every_state_read_raises_on_401(meth):
    with pytest.raises(ibs.NotAuthenticated):
        getattr(_provider(401, None), meth)()


@pytest.mark.parametrize("status,klass", [(500, RejectionClass.TRANSIENT), (503, RejectionClass.TRANSIENT),
                                          (429, RejectionClass.TRANSIENT), (404, RejectionClass.UNCLASSIFIED),
                                          (400, RejectionClass.UNCLASSIFIED)])
def test_other_statuses_raise_typed_and_never_read_empty(status, klass):
    with pytest.raises(VenueError) as e:
        _provider(status, None).fills_recent(days=7)
    assert not isinstance(e.value, ibs.NotAuthenticated)
    assert e.value.rejection_class == klass and e.value.operation == "READ"


def test_a_200_carrying_ibkrs_error_object_is_a_failed_read():
    with pytest.raises(ibs.NotAuthenticated):
        _provider(200, {"error": "Not authenticated"}).fills_recent()
    with pytest.raises(VenueError):
        _provider(200, {"error": "something else"})._orders()


def test_no_account_id_is_a_read_not_made_and_still_answers_without_asking():
    p = _provider(401, None, account=None)
    assert p._account_summary() == {"equity": None, "cash": None, "currency": None}
    assert p._positions() == []


def test_the_capture_records_a_logged_out_ibkr_unreachable_and_covering_nothing(tmp_path):
    prov = _provider(401, None)
    runs = fc.capture_once(
        captured_on="2026-11-11", captured_at="2026-11-11T10:00:00Z",
        fetchers={"ibkr": lambda _s: fetch_ibkr_fills(prov)}, credentials_present={"ibkr": True},
        holding_path=tmp_path / "h.jsonl", telemetry_path=tmp_path / "t.jsonl",
        runs_path=tmp_path / "r.jsonl", attribute=lambda f: f, to_telemetry_row=lambda f, **k: {},
        hold=lambda *a, **k: 0)
    (r,) = runs
    assert r.status == fc.UNREACHABLE and r.error == "NotAuthenticated"
    cov = fc.coverage_for("ibkr", fc.read_runs(tmp_path / "r.jsonl"), [])
    assert cov.source == "none"


# ------------------------------------------------------------ the session word

@pytest.mark.parametrize("status,body,exc,state", [
    (200, {"authenticated": True, "connected": True}, None, ibs.AUTHENTICATED),
    (200, {"authenticated": False, "connected": True}, None, ibs.NOT_AUTHENTICATED),
    (401, None, None, ibs.NOT_AUTHENTICATED),
    (403, None, None, ibs.NOT_AUTHENTICATED),
    (None, None, "ConnectionError", ibs.GATEWAY_DOWN),
    (500, None, None, ibs.UNREAD),
    (200, {"connected": True}, None, ibs.UNREAD),
    (200, [], None, ibs.UNREAD),
])
def test_classify_reads_the_gateways_own_fields(status, body, exc, state):
    assert ibs.classify(status, body, exc) == state


class _Http:
    def __init__(self, auth_answer):
        self.auth_answer, self.calls = auth_answer, []

    def post(self, url, timeout=None):
        self.calls.append(url.rsplit("/", 1)[-1])
        if url.endswith("tickle"):
            return _R(200, {})
        if isinstance(self.auth_answer, Exception):
            raise self.auth_answer
        return _R(*self.auth_answer)


def test_read_session_never_raises_and_names_the_exception_type_only():
    r = ibs.read_session(_Http(ConnectionError("refused at https://x?token=s")), "https://g",
                         observed_at="2026-11-11T10:00:00Z")
    assert r.state == ibs.GATEWAY_DOWN and r.error == "ConnectionError"
    assert "token" not in json.dumps(r.as_record())


def test_the_record_is_written_on_a_change_and_at_least_hourly_only():
    a = ibs.SessionReading("2026-11-11T10:00:00Z", ibs.AUTHENTICATED)
    assert ibs.should_record(None, a)
    prev = {"observed_at": "2026-11-11T10:00:00Z", "state": ibs.AUTHENTICATED}
    assert not ibs.should_record(prev, ibs.SessionReading("2026-11-11T10:59:00Z", ibs.AUTHENTICATED))
    assert ibs.should_record(prev, ibs.SessionReading("2026-11-11T11:00:00Z", ibs.AUTHENTICATED))
    assert ibs.should_record(prev, ibs.SessionReading("2026-11-11T10:01:00Z", ibs.NOT_AUTHENTICATED))


def test_the_loop_tickles_only_while_the_gateway_says_authenticated(tmp_path):
    sys.path.insert(0, str(REPO / "scripts"))
    import capture_venue_telemetry as cap
    h = _Http((200, {"authenticated": True}))
    cap.session_poll("2026-11-11T10:00:00Z", http=h, base="https://g", path=tmp_path / "s.jsonl")
    assert h.calls == ["status", "tickle"]
    h = _Http((401, None))
    cap.session_poll("2026-11-11T10:01:00Z", http=h, base="https://g", path=tmp_path / "s.jsonl")
    assert h.calls == ["status"]
    rows = ibs.read_rows(tmp_path / "s.jsonl")
    assert [r["state"] for r in rows] == [ibs.AUTHENTICATED, ibs.NOT_AUTHENTICATED]


def test_the_wait_polls_every_step_and_outlives_a_failing_poll():
    sys.path.insert(0, str(REPO / "scripts"))
    import capture_venue_telemetry as cap
    naps, seen = [], []

    def poll(at):
        seen.append(at)
        raise RuntimeError("boom")
    n = cap.wait_with_keepalive(150, now_iso=lambda: "2026-11-11T10:00:00Z", sleep=naps.append,
                                step=60, poll=poll)
    assert n == 3 and naps == [60, 60, 30] and len(seen) == 3


def _row(at, state, status=None):
    return {"observed_at": at, "state": state, "http_status": status}


def test_current_reads_since_as_the_start_of_the_trailing_run():
    rows = [_row("2026-11-11T08:00:00Z", ibs.AUTHENTICATED), _row("2026-11-11T09:00:00Z", ibs.NOT_AUTHENTICATED),
            _row("2026-11-11T10:00:00Z", ibs.NOT_AUTHENTICATED)]
    cur = ibs.current(rows, now=ibs._epoch("2026-11-11T10:30:00Z"))
    assert cur["state"] == ibs.NOT_AUTHENTICATED and cur["since"] == "2026-11-11T09:00:00Z"
    assert cur["stood_s"] == 5400 and cur["age_s"] == 1800


# ------------------------------------------------------------ the page

def _plant(root, rows):
    p = Path(root) / ibs.SESSION_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_a_logged_out_gateway_pages_at_once_in_plain_words(tmp_path):
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.NOT_AUTHENTICATED, 401)])
    cands, _ = rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T09:01:00Z"))
    (c,) = cands
    assert c.tier == rules.P1 and c.key == "ibkr:NOT_AUTHENTICATED:2026-11-11T09:00:00Z"
    words = " ".join(wording.plain(c))
    assert "IBKR needs a login" in words and "https://localhost:5000" in words
    assert "(not yet put in plain words)" not in words


def test_a_stopped_gateway_says_start_it(tmp_path):
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.GATEWAY_DOWN)])
    (c,), _ = rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T09:01:00Z"))
    assert "not running" in wording.plain(c)[0] and "start the IBKR gateway" in wording.plain(c)[2]


def test_an_authenticated_gateway_and_a_stale_record_page_nothing(tmp_path):
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.AUTHENTICATED, 200)])
    assert rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T09:30:00Z")) == ([], [])
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.NOT_AUTHENTICATED, 401)])
    cands, diags = rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T13:00:00Z"))
    assert cands == [] and "stale" in diags[0]


def test_an_erroring_gateway_pages_only_after_it_has_stood_an_hour(tmp_path):
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.UNREAD, 500)])
    assert rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T09:59:00Z"))[0] == []
    assert len(rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-11T10:00:00Z"))[0]) == 1


def test_the_rule_is_in_evaluate(tmp_path):
    _plant(tmp_path, [_row("2026-11-11T09:00:00Z", ibs.NOT_AUTHENTICATED, 401)])
    cands, _ = rules.evaluate(str(tmp_path), now=ibs._epoch("2026-11-11T09:01:00Z"), day="2026-11-11")
    assert any(c.key.startswith("ibkr:") for c in cands)


# ------------------------------------------------------------ the voids

def _run(at, status=fc.OK, venue="ibkr"):
    return {"venue": venue, "captured_at": at, "status": status}


def test_a_voided_ok_run_reads_voided_and_covers_nothing_and_the_input_is_untouched():
    runs = [_run("2026-11-01T10:00:00Z"), _run("2026-11-01T11:00:00Z"), _run("2026-11-01T10:00:00Z", venue="kraken")]
    voids = [{"venue": "ibkr", "captured_at": "2026-11-01T11:00:00Z"}]
    out = fc.apply_voids(runs, voids)
    assert [r["status"] for r in out] == [fc.OK, fc.VOIDED, fc.OK]
    assert runs[1]["status"] == fc.OK
    cov = fc.coverage_for("ibkr", out, [], lookback_days=7)
    assert cov.covered_at == "2026-11-01T10:00:00Z"


def test_the_matcher_voids_on_the_venues_own_refusal_and_never_on_silence():
    runs = [_run("2026-11-01T10:00:00Z"), _run("2026-11-01T11:00:00Z"), _run("2026-11-01T12:00:00Z"),
            _run("2026-11-02T10:00:00Z"), _run("2026-11-01T13:00:00Z", status=fc.UNREACHABLE)]
    log = ("09:59:59.900 INFO x BaseServiceProxy : -> GET /v1/api/iserver/account/trades?days=7,401|190ms\n"
           "11:00:01.000 INFO x BaseServiceProxy : -> GET /v1/api/iserver/account/trades?days=7,200|190ms\n")
    calls = {"2026-11-01": cv.parse_log(log, "2026-11-01")}
    res = cv.match(runs, calls)
    assert [v["captured_at"] for v in res["void"]] == ["2026-11-01T10:00:00Z"]
    assert res["void"][0]["gateway_status"] == 401 and res["kept"] == 1
    assert res["unmatched"] == ["2026-11-01T12:00:00Z", "2026-11-02T10:00:00Z"]
    again = cv.match(runs, calls, already=res["void"])
    assert again["void"] == [] and again["skipped"] == 1


def test_the_tool_is_a_dry_run_unless_told_to_write(tmp_path, capsys):
    runs = tmp_path / "fill_capture_runs.jsonl"
    runs.write_text(json.dumps(_run("2026-11-01T10:00:00Z")) + "\n", encoding="utf-8")
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "gw.2026-11-01.log").write_text(
        "10:00:00.100 INFO x BaseServiceProxy : -> GET /v1/api/iserver/account/trades?days=7,401|1ms\n",
        encoding="utf-8")
    assert cv.main(["--runs", str(runs), "--log-dir", str(logs)]) == 0
    assert not fc.voids_path(runs).exists()
    assert cv.main(["--runs", str(runs), "--log-dir", str(logs), "--write"]) == 0
    assert [r["status"] for r in fc.read_runs(runs)] == [fc.VOIDED]


# ------------------------------------------------------------ the gray case

def _plant_runs(root, runs):
    p = Path(root) / "data" / "forward" / "fill_capture_runs.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in runs), encoding="utf-8")


def test_gray_a_gateway_that_says_logged_in_while_its_reads_fail_still_pages(tmp_path):
    """The 2026-11-07 shape: tickle 200 all day, trades 500 all day."""
    _plant(tmp_path, [_row("2026-11-07T00:00:00Z", ibs.AUTHENTICATED, 200),
                      _row("2026-11-07T02:00:00Z", ibs.AUTHENTICATED, 200)])
    _plant_runs(tmp_path, [_run("2026-11-07T00:00:00Z"),
                           {**_run("2026-11-07T00:52:00Z", status=fc.UNREACHABLE), "error": "VenueError"},
                           {**_run("2026-11-07T01:52:00Z", status=fc.UNREACHABLE), "error": "VenueError"}])
    (c,), _ = rules.ibkr_session(str(tmp_path), now=ibs._epoch("2026-11-07T02:01:00Z"))
    assert c.key == "ibkr:READS_FAILING:2026-11-07T00:52:00Z"
    assert "says it is logged in, but reading the account fails" in wording.plain(c)[0]


def test_gray_twin_one_failed_read_or_a_short_streak_pages_nothing():
    runs = [_run("2026-11-07T00:00:00Z"), {**_run("2026-11-07T00:52:00Z", status=fc.UNREACHABLE)}]
    assert ibs.failing_reads(runs, now=ibs._epoch("2026-11-07T03:00:00Z")) is None
    runs.append({**_run("2026-11-07T01:22:00Z", status=fc.UNREACHABLE)})
    assert ibs.failing_reads(runs, now=ibs._epoch("2026-11-07T01:30:00Z")) is None
    assert ibs.failing_reads(runs, now=ibs._epoch("2026-11-07T01:52:00Z"))["n"] == 2
