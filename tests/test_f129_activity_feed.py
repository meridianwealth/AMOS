"""F129 / CL-514 (R-CL514-1, ledger addendum 1043): the activity section on Telegram.

The ruling asks for a plant per line that goes RED when the record it reads is removed;
`test_removing_each_record_takes_its_line_off_read` runs that for every line in
`activity.SOURCES`, so a line added later is planted the day it lands. The world and the
checks are the gate's own (`scripts/mc_f129_activity_feed.py`), one copy.
"""
import json
import os

import pytest

from adaptive_apex.alerts import activity as A
from adaptive_apex.alerts import content as C
from scripts import mc_f129_activity_feed as G


@pytest.fixture(scope="module")
def estate(tmp_path_factory):
    root = str(tmp_path_factory.mktemp("f129"))
    canary, expect = G.world(root)
    return root, canary, expect


@pytest.fixture(scope="module")
def reading(estate):
    root, canary, expect = estate
    return G.check(root, canary, expect)


def test_the_twin_every_line_reads_its_planted_count(reading):
    assert reading["I0"], reading["_I0_misses"]


def test_removing_each_record_takes_its_line_off_read(reading):
    assert reading["I1"], reading["_I1_misses"]


def test_no_metric_field_of_any_store_reaches_the_section(reading):
    assert reading["I2"], reading["_I2_at"]


def test_lines_are_dated_by_their_record_never_the_callers_day(reading):
    assert reading["I3"]


def test_an_unreadable_record_costs_only_its_own_line(reading):
    assert reading["I4"], reading["_I4_misses"]


def test_a_period_reads_by_the_word_that_saw_a_bar(reading):
    assert reading["I5"]


def test_the_digest_and_the_section_go_once_and_a_failed_section_retries_alone(reading):
    assert reading["I6"], reading["_I6_note"]


def test_every_source_line_is_rendered_once(estate):
    lines, _day = A.section(estate[0], day=G.DAY)
    assert [ln.name for ln in lines] == [s[0] for s in A.SOURCES]


def test_a_missing_record_never_reads_as_a_count(tmp_path):
    """An empty estate: every line is ABSENT or names its gap, and no line shows a zero."""
    lines, day = A.section(str(tmp_path), day=G.DAY)
    assert day is None
    for ln in lines:
        assert ln.state == A.ABSENT, ln.text
        assert " 0 " not in ln.text


def test_the_section_has_no_import_of_the_metric_store():
    text = open(A.__file__, encoding="utf-8").read().split('"""', 2)[2]
    assert "strategy_metrics" not in text
    assert "metric_gate" not in text


def test_a_figure_shape_in_a_body_is_refused_by_the_content_rule(estate):
    """Rule 3's belt: the send path refuses this shape; the section never produces it."""
    body = C.render_activity(["forward T1: net 1.23"], data_day=G.DAY)
    assert C.violations(body, [])


def test_the_gate_has_a_plant_per_invariant_it_names():
    assert set(G.TARGET) == set(G.PLANTS)
    assert set(G.TARGET.values()) <= {"I1", "I2", "I3", "I5"}


@pytest.mark.parametrize("name", ["release", "admitted"])
def test_an_old_act_never_reads_as_behind(estate, name):
    lines, _ = A.section(estate[0], day=G.LATER)
    assert "days behind" not in next(ln for ln in lines if ln.name == name).text


def test_a_stale_stream_says_so(estate):
    lines, _ = A.section(estate[0], day=G.LATER)
    assert "days behind" in next(ln for ln in lines if ln.name == "t2").text


def test_the_journal_day_is_the_events_own(tmp_path):
    os.makedirs(tmp_path / "data" / "live")
    from adaptive_apex.runtime.order_event_log import OrderEventLog, SUBMIT_INTENT
    OrderEventLog(str(tmp_path / A.ORDER_JOURNAL_REL)).append(
        SUBMIT_INTENT, ts_origin="2026-02-03T01:00:00Z", durable=False, client_order_id="c")
    line = next(ln for ln in A.section(str(tmp_path), day=G.DAY)[0] if ln.name == "orders")
    assert line.state == A.READ and line.day == "2026-02-03"
    assert json.dumps(line.text)


def test_a_strategy_voided_by_ruling_never_reads_as_live(tmp_path):
    """CL-395: the paper book line reads through the one registry reader."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "void_evidence.yaml").write_text(
        'voided:\n  - strategy_ids: [B]\n    ruled_on: "2026-10-09"\n    ruling: a ruling\n', encoding="utf-8")
    reg = tmp_path / A.REGISTRY_REL
    reg.parent.mkdir(parents=True)
    reg.write_text(json.dumps({"strategy_id": "A", "verified_on": "2026-03-01"}) + "\n"
                   + json.dumps({"strategy_id": "B", "verified_on": "2026-03-02"}) + "\n", encoding="utf-8")
    line = next(ln for ln in A.section(str(tmp_path), day=G.DAY)[0] if ln.name == "admitted")
    assert "1 strategies live" in line.text and "1 more void by ruling" in line.text
