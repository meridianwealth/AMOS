"""F72 / CL-227 — the venue fill capture runs as a standing loop with a run
record, and the book reads coverage from that record, never from the fills.

Every venue call is a fake; nothing here touches a network or a credential."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re

import pytest

from adaptive_apex.connectors import fill_capture as fc
from adaptive_apex.connectors.venue_telemetry import (
    VenueFill, VenueTelemetryMisuse, attribute_fill, fetch_ibkr_fills,
    fetch_kraken_fills, fill_to_telemetry_row, hold_unattributed)
from adaptive_apex.testing.venue_book import read_book

REPO = pathlib.Path(__file__).resolve().parents[1]
ON = "2026-10-12"


def _run(venue, day, hour="23:30:00", status=fc.OK):
    return {"venue": venue, "captured_on": day, "captured_at": f"{day}T{hour}Z",
            "status": status}


def _fill(fid, epoch, side, q, px, venue="kraken", sym="XXLMZGBP", captured="2026-10-12"):
    return {"venue": venue, "fill_id": fid, "symbol": sym, "side": side,
            "executed_at": str(epoch), "quantity": q, "price": px, "fee": 0.0,
            "captured_on": captured}


# ------------------------------------------------------------- coverage_for

def test_an_ok_run_with_no_fills_covers_its_day_and_the_fill_rows_alone_do_not():
    """The quiet day — the defect the row did not state."""
    runs = [_run("kraken", "2026-10-12")]
    with_runs = fc.coverage_for("kraken", runs, [])
    assert with_runs.covers("2026-10-12") and with_runs.source == "run"
    assert with_runs.covered_at == "2026-10-12T23:30:00Z"
    without = fc.coverage_for("kraken", [], [])
    assert not without.covers("2026-10-12") and without.source == "none"


def test_a_failed_run_never_advances_coverage():
    runs = [_run("kraken", "2026-10-11"), _run("kraken", "2026-10-12", status=fc.UNREACHABLE),
            _run("kraken", "2026-10-13", status=fc.NO_CREDENTIALS)]
    cov = fc.coverage_for("kraken", runs, [])
    assert cov.covered_on == "2026-10-11" and not cov.covers("2026-10-12")


def test_the_fill_rows_captured_on_remains_a_floor():
    cov = fc.coverage_for("kraken", [], [_fill("a", 1, "buy", 1, 1, captured="2026-08-28")])
    assert cov.covered_on == "2026-08-28" and cov.source == "fills" and cov.covered_at is None
    newer = fc.coverage_for("kraken", [_run("kraken", "2026-08-20")],
                            [_fill("a", 1, "buy", 1, 1, captured="2026-08-28")])
    assert newer.covered_on == "2026-08-28" and newer.source == "fills"


def test_a_bounded_lookback_leaves_a_named_hole_and_an_unbounded_one_never_does():
    runs = [_run("ibkr", "2026-10-01"), _run("ibkr", "2026-10-12")]   # 11 days apart, reach 7
    cov = fc.coverage_for("ibkr", runs, [])
    first = (fc.HOLE_OPEN_START, "2026-09-24T23:30:00Z")     # before the first run's reach
    assert cov.holes == (first, ("2026-10-01T23:30:00Z", "2026-10-05T23:30:00Z"))
    assert cov.hole_since("2026-10-03") == cov.holes[1]
    assert cov.hole_since("2026-09-20") == first
    assert cov.hole_since("2026-10-06") is None
    assert fc.coverage_for("kraken", [dict(r, venue="kraken") for r in runs], []).holes == ()
    close = [_run("ibkr", "2026-10-05"), _run("ibkr", "2026-10-12")]   # exactly 7 days: no hole
    assert fc.coverage_for("ibkr", close, []).holes == (
        (fc.HOLE_OPEN_START, "2026-09-28T23:30:00Z"),)


def test_a_first_run_more_than_the_lookback_after_the_grant_is_a_hole_the_book_refuses():
    """IBKR today: the gateway's first login after 2026-10-16 (grant + 7)
    cannot say what the account did between the grant and the run's reach."""
    late = read_book("ibkr", "2026-10-20", fills=[], runs=[_run("ibkr", "2026-10-20")])
    assert late.state == "UNMEASURED" and "HOLE from 1970-01-01T00:00:00Z to 2026-10-13T23:30:00Z" in late.why
    in_time = read_book("ibkr", "2026-10-15", fills=[], runs=[_run("ibkr", "2026-10-15")])
    assert in_time.state == "MEASURED", in_time.why


def test_a_run_of_another_venue_covers_nothing_here():
    assert not fc.coverage_for("ibkr", [_run("kraken", "2026-10-12")], []).covers("2026-10-12")


# ------------------------------------------------------------- the cycle

def _vf(fid, t, venue="kraken", ref=None):
    return VenueFill(venue=venue, fill_id=fid, symbol="XXLMZGBP", side="buy",
                     executed_at=str(t), quantity=1.0, price=1.0, notional=1.0,
                     fee=0.001, client_order_ref=ref)


def _cycle(tmp_path, fetchers, present, on="2026-10-12", at="2026-10-12T10:00:00Z"):
    return fc.capture_once(
        captured_on=on, captured_at=at, fetchers=fetchers, credentials_present=present,
        holding_path=tmp_path / "held.jsonl", telemetry_path=tmp_path / "tel.jsonl",
        runs_path=tmp_path / "runs.jsonl", attribute=attribute_fill,
        to_telemetry_row=fill_to_telemetry_row, hold=hold_unattributed)


def test_one_cycle_writes_one_run_record_per_venue_with_the_three_statuses(tmp_path):
    def boom(_start):
        raise ConnectionError("gateway down at https://localhost:5000?key=SECRET")
    recs = _cycle(tmp_path, {"kraken": lambda s: [_vf("T1", 1e9)], "ibkr": boom,
                             "other": lambda s: []},
                  {"kraken": True, "ibkr": True, "other": False})
    by = {r.venue: r for r in recs}
    assert by["kraken"].status == fc.OK and by["kraken"].n_read == 1 and by["kraken"].n_held_new == 1
    assert by["ibkr"].status == fc.UNREACHABLE and by["ibkr"].error == "ConnectionError"
    assert by["ibkr"].lookback_days == 7
    assert by["other"].status == fc.NO_CREDENTIALS
    rows = fc.read_rows(tmp_path / "runs.jsonl")
    assert [r["venue"] for r in rows] == ["ibkr", "kraken", "other"]
    assert "SECRET" not in (tmp_path / "runs.jsonl").read_text(encoding="utf-8")


def test_a_second_identical_cycle_holds_nothing_new(tmp_path):
    f = {"kraken": lambda s: [_vf("T1", 1e9), _vf("T2", 1e9 + 1)]}
    a = _cycle(tmp_path, f, {"kraken": True})
    b = _cycle(tmp_path, f, {"kraken": True}, at="2026-10-12T11:00:00Z")
    assert a[0].n_held_new == 2 and b[0].n_held_new == 0 and b[0].n_read == 2
    assert len(fc.read_rows(tmp_path / "held.jsonl")) == 2


def test_the_kraken_window_starts_at_the_newest_held_instant_less_the_overlap(tmp_path):
    seen = []
    f = {"kraken": lambda s: seen.append(s) or [_vf("T1", 1_700_000_000.5)]}
    _cycle(tmp_path, f, {"kraken": True})
    _cycle(tmp_path, f, {"kraken": True})
    assert seen[0] is None
    assert seen[1] == pytest.approx(1_700_000_000.5 - fc.KRAKEN_START_OVERLAP_S)
    assert fc.kraken_start([]) is None
    assert fc.kraken_start([{"venue": "ibkr", "executed_at": "5"}]) is None


def test_an_attributed_fill_goes_to_telemetry_and_is_not_held(tmp_path):
    from adaptive_apex.contracts.order_tagging import make_client_order_id
    ref = make_client_order_id(strategy_id="STRAT_1", signal_at_compact="20261012T090000")
    recs = _cycle(tmp_path, {"kraken": lambda s: [_vf("T9", 1e9, ref=ref)]}, {"kraken": True})
    assert recs[0].n_attributed == 1 and recs[0].n_held_new == 0
    tel = fc.read_rows(tmp_path / "tel.jsonl")
    assert tel[0]["kind"] == "REAL" and tel[0]["strategy_id"] == "STRAT_1"


def test_the_capture_reads_no_clock_inside_a_rule():
    src = (REPO / "adaptive_apex" / "connectors" / "fill_capture.py").read_text(encoding="utf-8")
    assert "datetime.now" not in src and "time.time" not in src and "date.today" not in src


# ----------------------------------------------------------- paged fetching

def _server(trades: dict, page: int = 100):
    """A fake TradesHistory: newest first, cursor paging, `start` exclusive."""
    calls = []

    def post(payload):
        calls.append(dict(payload))
        rows = sorted(trades.items(), key=lambda kv: -float(kv[1]["time"]))
        if "start" in payload:
            rows = [kv for kv in rows if float(kv[1]["time"]) > float(payload["start"])]
        lim = min(int(payload.get("limit", 50)), page)
        off = int(payload.get("cursor") or 0)
        chunk = rows[off:off + lim]
        res = {"count": 0, "trades": dict(chunk)}
        if off + lim < len(rows) and payload.get("with_cursor") == "true":
            res["cursor"] = {"next": str(off + lim)}
        return {"error": [], "result": res}
    return post, calls


def _trades(n, t0=1_700_000_000.0):
    return {f"TX{i:04d}": {"pair": "XXLMZGBP", "type": "buy", "time": t0 + i,
                            "vol": "1", "price": "1", "cost": "1", "fee": "0.001"}
            for i in range(n)}


def test_fetch_kraken_fills_follows_the_cursor_to_the_end_and_passes_start():
    post, calls = _server(_trades(250))
    fills = fetch_kraken_fills(api_key="k", api_secret="s", nonce=1, start=1_700_000_099.0,
                               post=post)
    assert len(fills) == 150 and len(calls) == 2            # 150 after `start`, 100 a page
    assert all(c["start"] == "1700000099.0" and c["with_cursor"] == "true" for c in calls)
    assert calls[1]["cursor"] == "100" and calls[0]["nonce"] != calls[1]["nonce"]


def test_the_one_page_read_the_capture_used_to_make_loses_fills():
    post, _ = _server(_trades(250), page=50)
    one_page = post({"nonce": "1"})["result"]["trades"]
    assert len(one_page) == 50 < 250


def test_fetch_kraken_fills_raises_the_venue_error_without_a_credential():
    def post(_p):
        return {"error": ["EAPI:Invalid key"]}
    with pytest.raises(VenueTelemetryMisuse, match="never printed"):
        fetch_kraken_fills(api_key="THEKEY", api_secret="c2VjcmV0", nonce=1, post=post)


def test_fetch_kraken_fills_refuses_an_endless_cursor():
    def post(p):
        return {"error": [], "result": {"trades": {}, "cursor": {"next": "x"}}}
    with pytest.raises(VenueTelemetryMisuse, match="unbounded history"):
        fetch_kraken_fills(api_key="k", api_secret="s", nonce=1, post=post)


def test_fetch_ibkr_fills_asks_for_the_seven_day_maximum():
    class P:
        def __init__(self):
            self.days = []

        def fills_recent(self, *, days=None):
            self.days.append(days)
            return [{"execution_id": "E1", "symbol": "ISUS", "side": "BOT",
                     "trade_time": "20261012-10:00:00", "size": 10, "price": 7.7}]
    p = P()
    (f,) = fetch_ibkr_fills(p)
    assert p.days == [7] and f.venue == "ibkr"


def test_the_ibkr_provider_passes_days_as_a_query_parameter():
    from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig, IBKRStateProvider

    class R:
        status_code = 200

        @staticmethod
        def json():
            return [{"execution_id": "E1"}]

    class S:
        verify = True
        calls = []

        def get(self, url, params=None, timeout=None):
            self.calls.append((url, params))
            return R()
    prov = IBKRStateProvider(IBKRStateConfig(gateway_url="https://localhost:5000"))
    prov.s = S()
    assert prov.fills_recent(days=7) == [{"execution_id": "E1"}]
    assert prov.s.calls[-1][1] == {"days": 7}
    prov.fills_recent()
    assert prov.s.calls[-1][1] is None


# ------------------------------------------------------------- the reader

def test_the_book_is_measured_on_a_quiet_day_covered_by_a_run_and_not_without_one():
    d10 = 1791590400
    f = [_fill("a", d10, "buy", 1000, 1.0, captured="2026-10-10"),
         _fill("b", d10 + 60, "sell", 1000, 1.0, captured="2026-10-10")]
    quiet = read_book("kraken", ON, fills=f, runs=[_run("kraken", ON)])
    assert quiet.state == "MEASURED" and quiet.coverage_source == "run"
    assert quiet.covered_at == f"{ON}T23:30:00Z" and quiet.n_fills == 2
    stale = read_book("kraken", ON, fills=f, runs=[])
    assert stale.state == "UNMEASURED" and "covers to 2026-10-10 (fill rows only)" in stale.why
    failed = read_book("kraken", ON, fills=f, runs=[_run("kraken", ON, status=fc.UNREACHABLE)])
    assert failed.state == "UNMEASURED" and failed.drawdown is None
    nothing = read_book("kraken", ON, fills=[], runs=[])
    assert nothing.state == "UNMEASURED" and "no run on record" in nothing.why


def test_the_book_refuses_a_hole_since_the_grant_and_reads_through_one_before_it():
    d10 = 1791590400
    f = [_fill("a", d10, "buy", 10, 1.0, venue="ibkr", sym="ISUSGBP", captured="2026-10-10"),
         _fill("b", d10 + 60, "sell", 10, 1.0, venue="ibkr", sym="ISUSGBP", captured="2026-10-10")]
    hole = read_book("ibkr", "2026-10-20", fills=f,
                     runs=[_run("ibkr", "2026-10-09"), _run("ibkr", "2026-10-20")])
    assert hole.state == "UNMEASURED" and "HOLE from 2026-10-09T23:30:00Z to 2026-10-13T23:30:00Z" in hole.why
    # a hole that closed BEFORE the grant (09-01 to 09-13) does not refuse:
    # the framework bounds nothing before 2026-10-09
    before = read_book("ibkr", "2026-10-20", fills=f,
                       runs=[_run("ibkr", "2026-09-01"), _run("ibkr", "2026-09-20"),
                             _run("ibkr", "2026-09-26"), _run("ibkr", "2026-10-02"),
                             _run("ibkr", "2026-10-08"), _run("ibkr", "2026-10-14"),
                             _run("ibkr", "2026-10-20")])
    assert before.state == "MEASURED", before.why


def test_a_reading_carries_the_coverage_instant_on_its_record():
    r = read_book("kraken", ON, fills=[], runs=[_run("kraken", ON, hour="07:00:00")])
    rec = r.as_record()
    assert rec["covered_at"] == f"{ON}T07:00:00Z" and rec["coverage_source"] == "run"
    assert rec["capture_covers_to"] == ON


# --------------------------------------------------------- the standing loop

def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_capture_is_a_registered_loop_in_the_ghost_pattern_at_the_consumers_cadence():
    dm = _script("daemon_manager")
    argv, log = dm.LOOPS["fill_capture"]
    assert argv[0] == "scripts/capture_venue_telemetry.py"
    assert argv[argv.index("--captured-on") + 1] == dm.LAUNCH_DATE
    assert "--continuous" in argv and argv[argv.index("--interval-seconds") + 1] == "3600"
    tester = dm.LOOPS["tester"][0]
    assert tester[tester.index("--interval-seconds") + 1] == "3600", "the consumer's cadence"
    assert log == "data/forward/fill_capture_run.log"
    src = (REPO / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    assert re.search(r"capture_venue_telemetry\\\\\.py", src), "absent from the ghost pattern"


def test_the_loops_stores_leave_git():
    ignore = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    for p in ("/data/forward/fill_capture_runs.jsonl", "/data/forward/fill_capture_run.log",
              "/data/daemon/fill_capture.pid.json"):
        assert p in ignore, p


def test_the_script_one_cycle_writes_the_record_and_prints_no_secret(tmp_path, capsys):
    cv = _script("capture_venue_telemetry")

    def boom(_s):
        raise RuntimeError("API-Key=THEKEYVALUE")
    recs = cv.one_cycle("2026-10-12", "2026-10-12T10:00:00Z",
                        holding=tmp_path / "h.jsonl", telemetry=tmp_path / "t.jsonl",
                        runs=tmp_path / "r.jsonl",
                        fetchers={"kraken": lambda s: [_vf("T1", 1e9)], "ibkr": boom},
                        present={"kraken": True, "ibkr": True})
    out = capsys.readouterr().out
    assert "THEKEYVALUE" not in out and "kraken: OK" in out and "ibkr: UNREACHABLE — RuntimeError" in out
    assert {r.status for r in recs} == {fc.OK, fc.UNREACHABLE}
    assert len(fc.read_rows(tmp_path / "r.jsonl")) == 2
    held = json.loads((tmp_path / "h.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert held["captured_on"] == "2026-10-12"


def test_the_walker_lists_the_entry_scripts_own_package_init():
    """Found by prod-8a's after-suite (2026-10-16): the import-closure oracle
    loads a loop as `scripts.<name>`, which loads `scripts/__init__.py`; this
    was the first loop that imported nothing from the package, so the static
    walker never listed it. An entry's own package init is in its closure."""
    from adaptive_apex.governance.import_closure import closure_relpaths
    c = closure_relpaths(["scripts/capture_venue_telemetry.py"], REPO)
    assert "scripts/__init__.py" in c and "scripts/capture_venue_telemetry.py" in c
    assert "adaptive_apex/connectors/fill_capture.py" in c
