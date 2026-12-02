"""F85 / CL-286: the ruled trigger "the account reports the entitlement"
(ledger addendum 1045) gets a reader. Note: research/R-CL286-entitlement-reader.md.

The plant replays the stored case: the session read AUTHENTICATED through the
US regular session of 2026-11-30 and no US grade was read, so a realtime
answer that day would have raised nothing. The twin pins what must not move:
the probe's record is never a measured spread.
"""
import json
import os

import pytest

RECORD = "data/health/us_entitlement_probe.jsonl"     # the module's RECORD_REL, literal


class _Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http {self.status_code}")

    def json(self):
        return self._p


class _Http:
    """A gateway that answers each snapshot from `answers` in turn."""
    def __init__(self, answers, fail=False):
        self.answers, self.fail, self.calls = list(answers), fail, []

    def get(self, url, params=None, timeout=None):
        self.calls.append(url)
        if self.fail:
            raise ConnectionError("down")
        if url.endswith("/iserver/accounts"):
            return _Resp({"accounts": ["U1"]})
        return _Resp(self.answers.pop(0) if self.answers else [{}])


def _ibe():
    from adaptive_apex.connectors import ibkr_entitlement
    return ibkr_entitlement


def _rows(root):
    p = os.path.join(root, *RECORD.split("/"))
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []


def _rule(root):
    from adaptive_apex.alerts import rules
    fn = getattr(rules, "ibkr_entitlement", None)
    assert fn is not None, "no alert rule reads the US entitlement (CL-286)"
    return fn(root)


IN_SESSION = "2026-11-30T15:17:20Z"      # the stored AUTHENTICATED row, US session open


def test_red_plant_an_authenticated_us_session_day_reads_and_raises_the_grade(tmp_path):
    ibe = _ibe()
    path = tmp_path / RECORD
    row = ibe.maybe_probe(_Http([[{}], [{"6509": "RpB", "84": "1", "86": "1.01"}]]), "https://gw",
                          path, observed_at=IN_SESSION, session_state="AUTHENTICATED",
                          sleep=lambda s: None)
    assert row is not None and row["verdict"] == "REALTIME" and row["calls"] == 2
    cands, _ = _rule(str(tmp_path))
    assert [c.source_id for c in cands] == ["US_ENTITLEMENT_LIVE"]
    assert "1045 (ii)" in cands[0].title


def test_green_twin_the_probe_record_is_never_a_measured_spread(tmp_path):
    from adaptive_apex.execution.quote_coverage import measured_spreads
    p = tmp_path / RECORD
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"observed_at": IN_SESSION, "symbol": "SPY.US", "verdict": "REALTIME",
                             "grade": "RpB", "median_spread_bps": 0.2, "run_on": "2026-11-30",
                             "counted": 3, "measured": True}) + "\n", encoding="utf-8")
    assert measured_spreads(str(tmp_path)) == {}


def test_the_stored_session_spans_fire_the_probe_once(tmp_path):
    ibe = _ibe()
    # section 5 of the note: AUTHENTICATED spans on the live record
    assert ibe.due([], observed_at="2026-11-30T15:17:20Z", session_state="AUTHENTICATED")
    assert ibe.due([], observed_at="2026-11-30T20:17:00Z", session_state="AUTHENTICATED")
    assert not ibe.due([], observed_at="2026-12-01T00:20:26Z", session_state="AUTHENTICATED")
    assert not ibe.due([], observed_at="2026-12-02T13:14:34Z", session_state="AUTHENTICATED")
    assert not ibe.due([], observed_at="2026-11-30T15:17:20Z", session_state="GATEWAY_DOWN")
    assert not ibe.due([], observed_at="2026-11-30T15:17:20Z", session_state="NOT_AUTHENTICATED")


def test_a_settled_day_is_not_probed_again_and_unanswered_days_are_capped():
    ibe = _ibe()
    settled = [{"observed_at": "2026-11-30T15:17:20Z", "verdict": "DELAYED"}]
    assert not ibe.due(settled, observed_at="2026-11-30T16:17:20Z", session_state="AUTHENTICATED")
    unanswered = [{"observed_at": f"2026-11-30T1{h}:00:00Z", "verdict": "NO_ANSWER"} for h in (5, 6)]
    assert ibe.due(unanswered, observed_at="2026-11-30T17:00:00Z", session_state="AUTHENTICATED")
    unanswered.append({"observed_at": "2026-11-30T17:00:00Z", "verdict": "REFUSED"})
    assert not ibe.due(unanswered, observed_at="2026-11-30T18:00:00Z", session_state="AUTHENTICATED")


@pytest.mark.parametrize("grade,verdict", [("RpB", "REALTIME"), ("DPB", "DELAYED"), ("Z", "FROZEN"),
                                           ("Y", "FROZEN"), ("N", "NOT_SUBSCRIBED"), ("", "NO_ANSWER"),
                                           ("Q", "NO_ANSWER"), (None, "NO_ANSWER")])
def test_the_verdict_is_the_first_letter_and_silence_is_never_realtime(grade, verdict):
    assert _ibe().verdict_of(grade) == verdict


def test_a_gateway_failure_is_a_refused_row_and_never_raises(tmp_path):
    ibe = _ibe()
    row = ibe.maybe_probe(_Http([], fail=True), "https://gw", tmp_path / RECORD,
                          observed_at=IN_SESSION, session_state="AUTHENTICATED", sleep=lambda s: None)
    assert row["verdict"] == "REFUSED" and row["error"] == "ConnectionError"
    assert _rows(str(tmp_path))[0]["verdict"] == "REFUSED"


def test_three_empty_answers_are_no_answer_not_delayed(tmp_path):
    row = _ibe().probe(_Http([[{}], [], [{"31": "5"}]]), "https://gw", observed_at=IN_SESSION,
                       sleep=lambda s: None)
    assert row["verdict"] == "NO_ANSWER" and row["calls"] == 3


def _write(root, rows, rel=RECORD):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_delayed_with_no_realtime_before_it_raises_nothing(tmp_path):
    _write(tmp_path, [{"observed_at": IN_SESSION, "verdict": "DELAYED", "grade": "DPB"}])
    cands, diags = _rule(str(tmp_path))
    assert cands == [] and "DELAYED" in diags[0]


def test_a_realtime_read_then_delayed_is_a_lapse(tmp_path):
    _write(tmp_path, [{"observed_at": IN_SESSION, "verdict": "REALTIME", "grade": "RpB"},
                      {"observed_at": "2026-12-01T15:00:00Z", "verdict": "DELAYED", "grade": "DPB"}])
    cands, _ = _rule(str(tmp_path))
    assert [c.source_id for c in cands] == ["US_ENTITLEMENT_LAPSED"]
    assert cands[0].key == "us_entitlement:LAPSED:2026-12-01T15:00:00Z"


def test_the_arrival_clears_when_the_sampler_records_a_realtime_us_row(tmp_path):
    _write(tmp_path, [{"observed_at": IN_SESSION, "verdict": "REALTIME", "grade": "RpB"}])
    _write(tmp_path, [{"symbol": "AMD.US", "run_on": "2026-11-29", "realtime": 5}],
           rel="data/health/ibkr_quote_spreads.jsonl")
    assert [c.source_id for c in _rule(str(tmp_path))[0]] == ["US_ENTITLEMENT_LIVE"]
    _write(tmp_path, [{"symbol": "AMD.US", "run_on": "2026-11-30", "realtime": 5}],
           rel="data/health/ibkr_quote_spreads.jsonl")
    assert _rule(str(tmp_path))[0] == []


def test_the_capture_loop_probes_after_its_session_poll(monkeypatch):
    import scripts.capture_venue_telemetry as cvt
    from adaptive_apex.connectors import ibkr_entitlement as ibe

    class _Reading:
        state = "AUTHENTICATED"
    seen = {}
    monkeypatch.setattr(cvt, "session_poll", lambda at: _Reading())
    monkeypatch.setattr(cvt, "one_cycle", lambda on, at: [])
    monkeypatch.setattr(cvt, "_http", lambda: object())

    def _probe(http, base, path, *, observed_at, session_state):
        seen.update(path=str(path), at=observed_at, state=session_state)
        return None
    monkeypatch.setattr(ibe, "maybe_probe", _probe)

    def _stop(*a, **k):
        raise SystemExit(0)
    monkeypatch.setattr(cvt, "wait_with_keepalive", _stop)
    with pytest.raises(SystemExit):
        cvt.main(["--captured-on", "2026-11-30", "--captured-at", IN_SESSION, "--continuous"])
    assert seen["state"] == "AUTHENTICATED" and seen["at"] == IN_SESSION
    assert seen["path"].replace("\\", "/").endswith(RECORD)
