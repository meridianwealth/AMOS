"""F308 / CL-1322: the promotion gate record says what the decision replay MEASURED.

THE GAP. `promotion.gate_record` kept only the replay's status, the release it
ran against and the CHANGED strategies; all 42 failed promotions to 2026-12-24
(data/governance/promotion_acts.jsonl, measured) carried `changed: []` and no
count, so a replay over no legs and one over every leg read alike. The record
now carries the legs by status. It decides nothing: the replay stays a report
(making it fail a build is a governance threshold, and none is proposed).
"""
from adaptive_apex.governance import promotion as P

_KW = dict(commit="c", tree="t", base=None, sealed={}, mc={}, carried=[])


def test_plant_red_a_run_replay_over_no_legs_reads_zero_measured():
    rec = P.gate_record(replay={"status": "RUN", "against": "r1", "changed": {}, "legs": {}}, **_KW)
    assert rec["replay"]["changed"] == [] and rec["replay"]["legs"]["measured"] == 0


def test_twin_green_the_record_counts_each_status():
    legs = {"S1::A": {"status": "CHANGED"}, "S1::B": {"status": "UNCHANGED"},
            "S2::A": {"status": "UNCHANGED"}, "S3::A": {"status": "UNMEASURED"}}
    rec = P.gate_record(replay={"status": "RUN", "against": "r1", "changed": {"S1": {}}, "legs": legs}, **_KW)
    assert rec["replay"]["legs"] == {"measured": 4, "CHANGED": 1, "UNCHANGED": 2, "UNMEASURED": 1}
    assert rec["replay"]["changed"] == ["S1"]


def test_a_replay_that_ran_nothing_records_no_count():
    for st in ("UNRUN", "NONE", "FAILED"):
        assert P.gate_record(replay={"status": st}, **_KW)["replay"]["legs"] is None
