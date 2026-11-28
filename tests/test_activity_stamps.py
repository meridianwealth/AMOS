"""F14 — the sub-day write stamp, and the gate that keeps a DATA date out of
an activity series.

The load-bearing tests here are the DECOY ones. Two fields in this repo carry
an hour and look exactly like write stamps; one of them is even called
``run_on``. A build that charted either would have produced a plausible,
entirely wrong picture of when the crews work, and the measurement that found
it is recorded in the module docstring.
"""
from __future__ import annotations

import io
import json
import os
import sys

import pytest

from adaptive_apex.health import activity_stamps as a


# ------------------------------------------------------- the decoy guard

def test_the_two_data_date_fields_are_refused_as_activity_stamps():
    """Measured 2026-10-01: ``fabric_ledger.occurred_at`` carries a time on
    875 of 49,589 rows and is the date of the act's SUBJECT (2,810 rows carry
    an occurred_at before their own recorded_on); ``bg_failures.run_on``
    carries ``2022-10-14 02:00`` on a row whose interval is ``1h``, so the
    hour is the data BAR's. Both are refused, with the reason."""
    assert not a.is_activity_stamp_field(
        "data/prospecting/fabric_ledger.jsonl", "occurred_at")
    assert not a.is_activity_stamp_field(
        "data/loop_state/bg_failures.jsonl", "run_on")
    for store, field in a.DATA_DATE_FIELDS:
        why = a.why_not_a_stamp(store, field)
        assert why and len(why) > 20, (
            "a refusal without a reason is an assertion; the next builder has "
            "to be told what the field is actually about")


def test_a_field_that_is_a_write_stamp_is_not_refused():
    """The guard must not refuse everything — ``recorded_on`` IS the write
    date on the same ledger, and a blanket refusal would be a blinded gate
    rather than a careful one."""
    assert a.is_activity_stamp_field(
        "data/prospecting/fabric_ledger.jsonl", "recorded_on")
    assert a.why_not_a_stamp(
        "data/prospecting/fabric_ledger.jsonl", "recorded_on") is None


def test_a_high_subday_share_does_not_licence_a_decoy():
    """The trap, stated as a test: a decoy with MOST of its rows carrying an
    hour is still refused. ``bg_failures.run_on`` is sub-day on about half
    its rows, which is exactly enough to look usable."""
    rows = [{"run_on": "2022-10-14 02:00"}] * 99 + [{"run_on": "2026-09-30"}]
    g = a.granularity_of(rows, "data/loop_state/bg_failures.jsonl", "run_on")
    assert g["subday"] == 99 and g["subday_share"] == 0.99
    assert g["usable_as_activity_stamp"] is False
    assert g["refused_because"]


def test_the_real_fabric_ledger_measures_as_a_decoy_not_a_stamp():
    """Against the live store, not a fixture — the measurement that refuted
    the row. Skipped rather than failed if the store is absent, because its
    absence is not this module's claim."""
    path = "data/prospecting/fabric_ledger.jsonl"
    if not os.path.exists(path):
        pytest.skip("fabric ledger absent")
    rows = []
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    g = a.granularity_of(rows, path, "occurred_at")
    assert g["rows"] > 0
    assert g["usable_as_activity_stamp"] is False
    # and the hour that IS there is a minority, which is the other half of
    # why charting it would mislead
    assert g["subday_share"] < 0.5


# --------------------------------------------------- the stamp's own rules

def test_a_bare_date_is_refused_as_a_stamp():
    """The whole point of the store is the time of day; a date here would
    draw every act at midnight."""
    with pytest.raises(a.ActivityStampMisuse, match="is a DATE"):
        a.ActivityStamp(crew="LO", store="s", row_key="k",
                        recorded_at="2026-10-01")


def test_a_stamp_is_never_generated_only_supplied():
    with pytest.raises(a.ActivityStampMisuse, match="not an ISO datetime"):
        a.ActivityStamp(crew="LO", store="s", row_key="k", recorded_at="")


def test_a_stamp_without_a_row_key_is_refused():
    """Without it the stamp counts an act it cannot name, and the count
    could never be checked against the ledger."""
    with pytest.raises(a.ActivityStampMisuse, match="row_key is required"):
        a.ActivityStamp(crew="LO", store="s", row_key="",
                        recorded_at="2026-10-01T04:00")


def test_an_unknown_crew_is_refused():
    with pytest.raises(a.ActivityStampMisuse, match="not one of the crews"):
        a.ActivityStamp(crew="XX", store="s", row_key="k",
                        recorded_at="2026-10-01T04:00")


def test_the_date_is_DERIVED_from_the_time_so_they_cannot_disagree():
    """The divergence between a date field and a time field is what makes
    ``occurred_at`` a decoy. Here one cannot arise."""
    s = a.ActivityStamp(crew="LO", store="s", row_key="k",
                        recorded_at="2026-10-01T04:30:00")
    assert s.recorded_on == "2026-10-01"
    assert s.hour == "2026-10-01T04"


def test_a_space_separator_and_a_T_land_in_the_SAME_hour_bucket():
    """Two writers spelling the separator differently must not split one
    hour into two buckets."""
    x = a.ActivityStamp(crew="LO", store="s", row_key="a",
                        recorded_at="2026-10-01 04:30")
    y = a.ActivityStamp(crew="LO", store="s", row_key="b",
                        recorded_at="2026-10-01T04:45")
    assert x.hour == y.hour == "2026-10-01T04"


# ----------------------------------------------------------- the ledger

def test_the_ledger_is_append_only_and_round_trips(tmp_path):
    p = tmp_path / "stamps.jsonl"
    led = a.StampLedger(p)
    led.append(a.ActivityStamp("LO", "s", "k1", "2026-10-01T04:00"))
    led.append(a.ActivityStamp("MA", "s", "k2", "2026-10-01T05:00"))
    got, skipped = a.StampLedger.read_all(p)
    assert [s.row_key for s in got] == ["k1", "k2"]
    assert skipped == 0
    assert not hasattr(led, "update") and not hasattr(led, "delete")


def test_a_bad_row_is_SKIPPED_and_COUNTED_never_silently(tmp_path):
    """The deliberate departure from the fabric ledger, which refuses the
    whole file. For a ledger of STAMPS that trade is wrong — losing the file
    loses every other crew's — but the drop may never be silent."""
    p = tmp_path / "stamps.jsonl"
    a.StampLedger(p).append(a.ActivityStamp("LO", "s", "k1", "2026-10-01T04:00"))
    with p.open("a", encoding="utf-8") as fh:
        fh.write("not json\n")
        fh.write(json.dumps({"crew": "LO", "store": "s", "row_key": "k2",
                             "recorded_at": "2026-10-01"}) + "\n")   # a DATE
    got, skipped = a.StampLedger.read_all(p)
    assert [s.row_key for s in got] == ["k1"]
    assert skipped == 2


def test_an_absent_store_reads_empty_rather_than_raising(tmp_path):
    got, skipped = a.StampLedger.read_all(tmp_path / "nope.jsonl")
    assert got == [] and skipped == 0


# ------------------------------------------------------------- the gate

def _stamps(n, day, crew="LO", hour=4):
    return [a.ActivityStamp(crew, "s", f"k{i}", f"{day}T{hour:02d}:{i % 60:02d}")
            for i in range(n)]


def test_no_series_is_drawn_below_the_coverage_threshold():
    """A chart's SHAPE is what a reader takes from it, so a series over a
    fraction of the rows is a lie that a count beside it does not repair."""
    s = a.subday_series(_stamps(2, "2026-10-01"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["series"] is None
    assert s["placed"] == 2 and s["unplaceable"] == 98
    assert "NOT DRAWN" in s["note"]
    assert "forward-only" in s["note"], (
        "the refusal must say WHY coverage is short, or it reads as a defect")


def test_a_series_is_drawn_when_coverage_is_reached():
    s = a.subday_series(_stamps(100, "2026-10-01"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["series"] == {"2026-10-01T04": 100}
    assert s["share"] == 1.0 and s["unplaceable"] == 0


def test_every_answer_carries_placed_and_unplaceable_drawn_or_not():
    for stamps, counts in ((_stamps(2, "2026-10-01"), {"2026-10-01": 100}),
                           (_stamps(100, "2026-10-01"), {"2026-10-01": 100})):
        s = a.subday_series(stamps, "LO", counts, ["2026-10-01"])
        assert "placed" in s and "unplaceable" in s and "share" in s


def test_an_empty_window_is_not_drawn_as_zero_activity():
    s = a.subday_series([], "LO", {"2026-10-01": 0}, ["2026-10-01"])
    assert s["series"] is None
    assert "not drawn as zero activity" in s["note"]


def test_coverage_is_measured_against_the_CREWS_ledger_not_the_stamp_store():
    """A stamp store counting itself would always read 100%. The population
    comes from the crew's own ledger."""
    s = a.subday_series(_stamps(50, "2026-10-01"), "LO",
                        {"2026-10-01": 1000}, ["2026-10-01"])
    assert s["rows"] == 1000 and s["placed"] == 50
    assert s["series"] is None


def test_another_crews_stamps_do_not_fill_this_crews_coverage():
    s = a.subday_series(_stamps(100, "2026-10-01", crew="MA"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["placed"] == 0 and s["series"] is None


def test_more_stamps_than_acts_cannot_push_coverage_above_the_population():
    """A double-stamped act must not make coverage read over 100% and so
    unlock a series the ledger does not support."""
    s = a.subday_series(_stamps(200, "2026-10-01"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["placed"] == 100 and s["unplaceable"] == 0 and s["share"] == 1.0


def test_first_stamped_on_is_the_honest_left_edge():
    st = _stamps(3, "2026-10-01") + _stamps(3, "2026-09-28")
    assert a.first_stamped_on(st) == "2026-09-28"
    assert a.first_stamped_on([]) is None


def test_the_threshold_is_declared_a_priori_and_gates_only_a_chart():
    assert 0 < a.MIN_COVERAGE <= 1
    assert "a-priori" in a.subday_series(
        _stamps(1, "2026-10-01"), "LO", {"2026-10-01": 100},
        ["2026-10-01"])["note"]


# -------------------------------------------------------- the write path

def test_stamp_act_writes_one_joinable_row(tmp_path):
    root = str(tmp_path)
    s = a.stamp_act(root, crew="LO", store="data/x/y.jsonl",
                    row_key="2026-10-01#0", recorded_at="2026-10-01T04:00")
    p = tmp_path / "data" / "health" / a.STAMPS_BASENAME
    got, skipped = a.StampLedger.read_all(p)
    assert skipped == 0 and len(got) == 1
    assert got[0].row_key == s.row_key == "2026-10-01#0"
    assert got[0].store == "data/x/y.jsonl"


def test_stamp_act_refuses_a_date_rather_than_writing_a_midnight_row(tmp_path):
    with pytest.raises(a.ActivityStampMisuse):
        a.stamp_act(str(tmp_path), crew="LO", store="s", row_key="k",
                    recorded_at="2026-10-01")
    assert not (tmp_path / "data" / "health" / a.STAMPS_BASENAME).exists(), (
        "a refused stamp must leave no file behind")


# ------------------------------------------- the runner wiring (loop_fabric)

def test_the_fabric_runner_stamps_EVERY_NEW_FABRIC_ROW_not_the_cycle(tmp_path,
                                                                    monkeypatch):
    """**The correction.** The first wiring stamped one row per loop CYCLE
    against `loop_progress.jsonl`, but the crew page's LO day series counts
    FABRIC LEDGER rows — 1,510 that day against 6 cycles, so coverage read 0.2%
    and could never have reached the threshold however long it ran. A wired
    crew that can never draw is worse than an unwired one, because it looks like
    progress. The stamp must cover the population the day series counts."""
    import scripts.loop_fabric as lf
    fab = tmp_path / "data" / "prospecting" / "fabric_ledger.jsonl"
    fab.parent.mkdir(parents=True, exist_ok=True)
    fab.write_text(json.dumps({"entry_id": "old-1"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(lf, "REPO", tmp_path)
    monkeypatch.setattr(lf, "FABRIC", fab)

    before = lf._fabric_lines()
    assert before == 1
    with fab.open("a", encoding="utf-8") as fh:
        for i in range(3):
            fh.write(json.dumps({"entry_id": f"new-{i}"}) + "\n")

    assert lf._stamp_fabric_delta(before, "2026-10-01T04:30") is None
    got, skipped = a.StampLedger.read_all(
        tmp_path / "data" / "health" / a.STAMPS_BASENAME)
    assert skipped == 0
    # the three NEW rows, keyed on their own entry_id — and not the pre-existing
    # one, which this cycle did not write
    assert sorted(s.row_key for s in got) == ["new-0", "new-1", "new-2"]
    assert {s.store for s in got} == {"data/prospecting/fabric_ledger.jsonl"}
    assert {s.crew for s in got} == {"LO"}


def test_the_delta_mark_means_an_IDLE_cycle_stamps_nothing(tmp_path, monkeypatch):
    """A cycle that appended no fabric row must stamp nothing — otherwise the
    stamp count would drift above the act count and read as double-stamping."""
    import scripts.loop_fabric as lf
    fab = tmp_path / "data" / "prospecting" / "fabric_ledger.jsonl"
    fab.parent.mkdir(parents=True, exist_ok=True)
    fab.write_text(json.dumps({"entry_id": "e1"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(lf, "REPO", tmp_path)
    monkeypatch.setattr(lf, "FABRIC", fab)
    assert lf._stamp_fabric_delta(lf._fabric_lines(), "2026-10-01T04:30") is None
    assert not (tmp_path / "data" / "health" / a.STAMPS_BASENAME).exists()


def test_a_fabric_row_with_no_entry_id_is_skipped_rather_than_stamped(tmp_path,
                                                                     monkeypatch):
    """`row_key` is supplied, never generated. A row this cannot name is not
    stamped, because a stamp that counts an act it cannot name could never be
    checked against the ledger."""
    import scripts.loop_fabric as lf
    fab = tmp_path / "data" / "prospecting" / "fabric_ledger.jsonl"
    fab.parent.mkdir(parents=True, exist_ok=True)
    fab.write_text("", encoding="utf-8")
    monkeypatch.setattr(lf, "REPO", tmp_path)
    monkeypatch.setattr(lf, "FABRIC", fab)
    with fab.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"no_id": 1}) + "\n")
        fh.write("not json\n")
        fh.write(json.dumps({"entry_id": "good"}) + "\n")
    assert lf._stamp_fabric_delta(0, "2026-10-01T04:30") is None
    got, _ = a.StampLedger.read_all(
        tmp_path / "data" / "health" / a.STAMPS_BASENAME)
    assert [s.row_key for s in got] == ["good"]


def test_a_stamp_failure_is_LOUD_but_never_fatal_to_the_cycle(tmp_path,
                                                             monkeypatch):
    """This file's own convention for a non-essential write. The cycle's work
    must not be lost to a stamp, and the failure must not vanish: it is
    returned, and `one_cycle` puts it on the progress row."""
    import scripts.loop_fabric as lf
    fab = tmp_path / "data" / "prospecting" / "fabric_ledger.jsonl"
    fab.parent.mkdir(parents=True, exist_ok=True)
    fab.write_text(json.dumps({"entry_id": "e1"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(lf, "REPO", tmp_path)
    monkeypatch.setattr(lf, "FABRIC", fab)
    err = lf._stamp_fabric_delta(0, "2026-10-01")      # a DATE: refused
    assert err and "ActivityStampMisuse" in err


def test_main_reads_the_clock_ONCE_and_threads_it_into_the_cycle(monkeypatch):
    """`one_cycle` and every module it calls stay clock-free; the stamp is
    supplied. This asserts the thread actually happens, so the wiring cannot
    rot into an unstamped loop while the store still exists."""
    import scripts.loop_fabric as lf
    seen = {}

    def fake_cycle(on, recorded_at=None):
        seen["on"] = on
        seen["recorded_at"] = recorded_at
        return {"cycle_on": on}

    monkeypatch.setattr(lf, "one_cycle", fake_cycle)
    monkeypatch.setattr(sys, "argv", ["loop_fabric.py", "--run-on", "2026-10-01"])
    assert lf.main() == 0
    assert seen["on"] == "2026-10-01"
    at = seen["recorded_at"]
    assert at and not a._DATE.fullmatch(at), "a date would stamp every act at midnight"
    assert a._DATETIME.match(at), f"{at!r} is not an ISO datetime to the minute"


# ------------------------------------------------- coverage is PER STORE

def test_coverage_is_per_STORE_so_two_populations_are_never_compared():
    """The correction's other half. A crew may stamp more than one store, and
    the superseded cycle stamps are still on the live store — filtering by
    store is what keeps 6 cycle stamps from reading as 6 of 1,510 fabric
    acts."""
    cycles = [a.ActivityStamp("LO", "data/prospecting/loop_progress.jsonl",
                              f"c{i}", f"2026-10-01T0{i}:00") for i in range(3)]
    acts = [a.ActivityStamp("LO", "data/prospecting/fabric_ledger.jsonl",
                            f"e{i}", f"2026-10-01T04:{i:02d}") for i in range(100)]
    counts = {"2026-10-01": 100}
    s = a.subday_series(cycles + acts, "LO", counts, ["2026-10-01"],
                        store="data/prospecting/fabric_ledger.jsonl")
    assert s["placed"] == 100 and s["share"] == 1.0
    assert s["over_stamped"] == [], "the cycle stamps must not inflate the count"
    assert sum(s["series"].values()) == 100, (
        "the chart must not draw stamps the coverage did not count")
    assert s["store"] == "data/prospecting/fabric_ledger.jsonl"


def test_without_a_store_filter_every_stamp_of_the_crew_counts():
    """The filter is optional, and omitting it is the old behaviour — kept so a
    crew that stamps exactly one store need not name it."""
    acts = [a.ActivityStamp("LO", "s1", f"e{i}", f"2026-10-01T04:{i:02d}")
            for i in range(2)]
    s = a.subday_series(acts, "LO", {"2026-10-01": 2}, ["2026-10-01"])
    assert s["placed"] == 2 and s["store"] is None


def test_a_double_stamped_day_is_NAMED_rather_than_hidden_by_the_cap():
    """`placed` is capped so coverage cannot read over 100% and unlock a
    series the ledger does not support — but the cap would then hide the
    double-stamping writer, and the series IS drawn from the stamps, so a
    reader could sum the chart and exceed the ledger with nothing to explain
    it. The days are named."""
    s = a.subday_series(_stamps(200, "2026-10-01"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["over_stamped"] == ["2026-10-01"]
    assert s["over_stamped_note"]
    assert s["share"] == 1.0 and s["placed"] == 100


def test_a_healthy_window_names_no_over_stamped_day():
    s = a.subday_series(_stamps(100, "2026-10-01"), "LO",
                        {"2026-10-01": 100}, ["2026-10-01"])
    assert s["over_stamped"] == [] and s["over_stamped_note"] is None


# ------------------------------------------- the PR seam (loop_tester)

def test_the_tester_runner_stamps_per_CYCLE_because_that_is_its_population():
    """**The per-crew check the LO wiring skipped.** `crew_activity` counts
    PR's day series over `loop_progress.jsonl` — about 25 rows a day, one per
    cycle — so a per-CYCLE stamp is correct here even though the same shape was
    wrong for LO, whose series counts the fabric ledger's ~1,500 acts a day.
    The population must match the store the day series counts."""
    import scripts.loop_tester as lt
    assert hasattr(lt, "_stamp_cycle")
    import inspect
    src = inspect.getsource(lt._stamp_cycle)
    assert 'crew="PR"' in src
    assert '"data/tester/loop_progress.jsonl"' in src
    # and the reason is recorded where the next reader will meet it
    assert "population here is CYCLES" in (lt._stamp_cycle.__doc__ or "")


def test_the_tester_runner_stamps_one_joinable_row(tmp_path, monkeypatch):
    import scripts.loop_tester as lt
    prog = tmp_path / "data" / "tester" / "loop_progress.jsonl"
    prog.parent.mkdir(parents=True, exist_ok=True)
    prog.write_text('{"cycle_on": "2026-10-01"}\n', encoding="utf-8")
    monkeypatch.setattr(lt, "REPO", tmp_path)
    monkeypatch.setattr(lt, "PROGRESS", prog)
    assert lt._stamp_cycle("2026-10-01", "2026-10-01T04:30") is None
    got, skipped = a.StampLedger.read_all(
        tmp_path / "data" / "health" / a.STAMPS_BASENAME)
    assert skipped == 0 and len(got) == 1
    assert got[0].crew == "PR" and got[0].row_key == "2026-10-01#1"
    assert got[0].store == "data/tester/loop_progress.jsonl"


def test_a_tester_stamp_failure_is_loud_but_never_fatal(tmp_path, monkeypatch):
    import scripts.loop_tester as lt
    monkeypatch.setattr(lt, "REPO", tmp_path)
    monkeypatch.setattr(lt, "PROGRESS", tmp_path / "nope.jsonl")
    err = lt._stamp_cycle("2026-10-01", "2026-10-01")      # a DATE: refused
    assert err and "ActivityStampMisuse" in err


def test_the_tester_main_reads_the_clock_once_and_threads_it(monkeypatch):
    import scripts.loop_tester as lt
    seen = {}

    def fake_cycle(on, recorded_at=None):
        seen["on"] = on
        seen["recorded_at"] = recorded_at
        return {"cycle_on": on, "intake": {}, "t0_rc": 0, "t1_rc": 0}

    monkeypatch.setattr(lt, "one_cycle", fake_cycle)
    monkeypatch.setattr(sys, "argv", ["loop_tester.py", "--run-on", "2026-10-01"])
    assert lt.main() == 0
    at = seen["recorded_at"]
    assert at and not a._DATE.fullmatch(at)
    assert a._DATETIME.match(at), f"{at!r} is not an ISO datetime to the minute"


def test_MA_is_refused_by_the_decoy_declaration_not_merely_unwired():
    """MA cannot be wired like LO and PR, and the reason is on the record
    rather than in a note. Its day series buckets
    `bg_failures + bg_passes` on `run_on`, and that field spans **2022 to
    2026** — no daemon wrote a row in 2022, so it is a DATA date. Coverage
    against it would be meaningless however the stamp were written, which is
    why MA is declared a decoy rather than left as a to-do."""
    assert not a.is_activity_stamp_field(
        "data/loop_state/bg_failures.jsonl", "run_on")
    assert not a.is_activity_stamp_field(
        "data/loop_state/bg_passes.jsonl", "run_on")
    why = a.why_not_a_stamp("data/loop_state/bg_failures.jsonl", "run_on")
    assert "DATA BAR" in why
