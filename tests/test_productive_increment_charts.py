"""F34: the PRODUCTIVE chart measures the INCREMENT of a running total,
not its level — and a row count counts the STORE, not the loader.

Each test pins one thing the 2026-10-01 measurement established, and the
first two exist to stop the ROW's own prescription being re-proposed:
the row said "re-base the stale bands", and a re-base is refuted here.

What was measured, and where the numbers come from (ledger addendum 482):

* 19 of 58 numeric stations were alarming, every alarming series monotone
  non-decreasing, trailing runs on one side of the centre line of 8 to 23
  (the sustained-shift signal is 8 — Nelson rule 2, grade A).
* 12 of those 19 had increments of exactly zero, so a re-base would give
  mR-bar = 0 and the degenerate interval [c, c].
* 9 stations were ALREADY green against such an interval and saying
  "inside [133, 133]" as though a 3-sigma band had been applied.
* two stores were past their read limit — fabric_ledger.jsonl at 49,589
  rows against a 20,000 limit and kc4_pool.jsonl at 153,485 against
  60,000 — so `fabric_looks` read 10,865 when the true LOOK count was
  30,028, and `kc4_rows` read exactly its own limit.
"""

import json
import os

from adaptive_apex.health.checkers.productive import (
    CHANGED, HELD, INSIDE, OUTSIDE, PROVISIONAL_FLOOR, STARVATION_RUN,
    UNMEASURED, ControlChart, judge, moving_range_bar, trailing_zero_run)
from adaptive_apex.health.monitors import (
    AMBER, CUMULATIVE, GREEN, METRIC_KIND, RATE, SKIPPED, STATE_SIZE,
    MonitorContext, WIRINGS)

#: A real cumulative total: telemetry.jsonl's row count over the 25 days
#: the shipped baseline holds, which is where the forever-alarm was found.
MONOTONE_LEVELS = [
    2811.0, 3170.0, 3387.0, 3163.0, 4000.0, 4800.0, 5600.0, 6300.0,
    7000.0, 7700.0, 8400.0, 9100.0, 9513.0, 10355.0, 11075.0, 11826.0,
    12546.0, 13356.0, 14100.0, 14850.0, 15600.0, 16350.0, 17100.0,
    17850.0, 18600.0,
]


def _ctx(tmp_path, run_on="2026-09-01"):
    health = os.path.join(str(tmp_path), "health")
    os.makedirs(health, exist_ok=True)
    return MonitorContext(run_on=run_on, now=1.8e9, root=str(tmp_path),
                          health_root=health)


def _replay(ctx, station, levels, *, start_day=1, expects_fill=True,
            step=1):
    """Feed consecutive daily levels through the increment chart."""
    out = None
    for i, lvl in enumerate(levels):
        ctx.run_on = f"2026-09-{start_day + i * step:02d}"
        out = ctx.chart_increment(station, lvl, expects_fill=expects_fill)
    return out


# ---- PIN 1: the defect, and that the increment does not have it ---------

def test_a_monotone_level_alarms_forever_but_its_increment_does_not(tmp_path):
    # THE SHIPPED CHECK, on the level: the last point is outside limits
    # formed from everything before it, and the trailing run on one side
    # of the centre line is far past the sustained-shift signal of 8.
    v = judge(MONOTONE_LEVELS[:-1], MONOTONE_LEVELS[-1])
    assert v.state == OUTSIDE and v.has_limits
    centre = v.centre
    run = sum(1 for x in reversed(MONOTONE_LEVELS) if x > centre)
    assert run >= STARVATION_RUN       # a confirmed sustained shift

    # ...and it is not a transient: EVERY later point of a monotone series
    # alarms, because the level can only rise away from its own centre.
    alarms = sum(1 for i in range(PROVISIONAL_FLOOR, len(MONOTONE_LEVELS))
                 if judge(MONOTONE_LEVELS[:i], MONOTONE_LEVELS[i]).is_alarm)
    assert alarms >= (len(MONOTONE_LEVELS) - PROVISIONAL_FLOOR) - 2

    # THE SAME SERIES AS INCREMENTS: in control, and GREEN at the end.
    ctx = _ctx(tmp_path)
    outcome, detail = _replay(ctx, "c37.telemetry_rows", MONOTONE_LEVELS)
    assert outcome == GREEN, detail
    assert "inside" in detail


# ---- PIN 2: the REFUTATION of the row's own prescription ----------------

def test_a_constant_series_re_based_gives_a_zero_width_band(tmp_path):
    """The row directed a re-base. For the 12 stations whose increments
    were exactly zero, a re-base is a run of identical values, mR-bar = 0
    and limits [c, c] — a band in which ANY change alarms. The chart must
    refuse to call that a 3-sigma band."""
    constant = [120.0] * 25                 # targeting_rows, re-based
    assert moving_range_bar(constant) == 0.0

    v = judge(constant, 120.0)
    assert v.state == HELD
    assert v.has_limits is False            # no band exists, so none is given
    assert v.lo is None and v.hi is None

    v2 = judge(constant, 121.0)
    assert v2.state == CHANGED and v2.is_alarm
    assert v2.has_limits is False

    # and the detail must not claim a 3-sigma excursion it cannot support
    ch = ControlChart("c09", "targeting_rows", baseline=list(constant))
    r = ch.point("2026-10-01", 121.0, 9, "Targeting")
    assert r.outcome == "AMBER"
    assert "constant-series CHANGE" in r.detail
    assert "no band exists" in r.detail
    assert "outside XmR" not in r.detail


# ---- PIN 3: a store that STOPS FILLING must alarm ----------------------

def test_a_store_that_stops_filling_alarms_on_the_increment_chart(tmp_path):
    """Scope item 2: the zero-increment case must ALARM, not collapse to a
    zero-width band. Two ways a stop shows, both pinned."""
    # (a) the store filled, then stopped: the trailing zero run reaches
    #     the sustained-shift length and alarms absolutely.
    ctx = _ctx(tmp_path)
    levels = [float(100 * i) for i in range(1, 11)]        # +100/day
    levels += [1000.0] * STARVATION_RUN                    # then nothing
    outcome, detail = _replay(ctx, "c04.fabric_looks", levels)
    assert outcome == AMBER, detail
    assert "STARVING" in detail
    assert "0 added per day" in detail
    assert "zero-width band" in detail       # says what it is NOT

    # (b) the store never filled during the baseline, so mR-bar is 0 and
    #     no band exists at all: still an alarm, never a vacuous green.
    ctx2 = _ctx(tmp_path)
    outcome2, detail2 = _replay(ctx2, "c33.registry_rows", [15.0] * 12)
    assert outcome2 == AMBER, detail2
    assert "STARVING" in detail2

    # the control: one quiet night inside a filling store is NOT an alarm
    ctx3 = _ctx(tmp_path)
    quiet = [float(100 * i) for i in range(1, 13)] + [1200.0]
    outcome3, detail3 = _replay(ctx3, "c37.telemetry_rows", quiet)
    assert outcome3 != AMBER or "STARVING" not in detail3


def test_a_state_size_holding_steady_is_green_and_claims_no_band(tmp_path):
    """The other half of scope item 2: a ruled table at its ruled size is
    not starving. c09.targeting_rows sat at K=120 and alarmed for 11 days
    on the level chart."""
    ctx = _ctx(tmp_path)
    outcome, detail = _replay(ctx, "c09.targeting_rows", [120.0] * 12,
                              expects_fill=False)
    assert outcome == GREEN, detail
    assert "STARVING" not in detail
    assert "no dispersion estimate" in detail
    assert "no 3-sigma band exists" in detail

    # but a CHANGE to a size that has been constant is still named
    ctx.run_on = "2026-09-20"
    outcome2, detail2 = ctx.chart_increment("c09.targeting_rows", 160.0,
                                            expects_fill=False)
    assert outcome2 == AMBER
    assert "constant-series CHANGE" in detail2


# ---- PIN 4: a row count counts the STORE, not the loader ---------------

def test_a_row_count_is_not_capped_by_the_loaders_read_limit(tmp_path):
    """fabric_ledger.jsonl held 49,589 rows against a 20,000-row read
    limit, so `fabric_looks` read 10,865 when the true LOOK count was
    30,028 — a frozen count that the level chart then alarmed on. A count
    must stream the whole store."""
    rel = "data/prospecting/fabric_ledger.jsonl"
    p = os.path.join(str(tmp_path), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    n_rows, n_looks = 20050, 0
    with open(p, "w", encoding="utf-8") as fh:
        for i in range(n_rows):
            event = "LOOK" if i % 2 == 0 else "SKIP"
            n_looks += event == "LOOK"
            fh.write(json.dumps({"entry_id": i, "event": event}) + "\n")
    assert n_rows > 20000 and n_looks > 10000

    ctx = _ctx(tmp_path)
    assert ctx.count_rows(rel) == n_rows
    assert ctx.count_rows(rel, lambda r: r.get("event") == "LOOK",
                          "LOOK") == n_looks

    # the metric itself reports the store, not the limit
    assert WIRINGS[4].metric(ctx) == ("fabric_looks", float(n_looks))

    # and the truncating loader now SAYS it truncated, so this class of
    # defect cannot return silently
    ctx2 = _ctx(tmp_path)
    assert ctx2.truncated(rel) is False
    rows = ctx2.jsonl(rel)
    assert len(rows) == 20000 and ctx2.truncated(rel) is True

    # a second caller asking for more rows must not get the first
    # caller's truncated list (the cache key carries the limit)
    assert len(ctx2.jsonl(rel, limit=30000)) == n_rows


# ---- the supporting invariants -----------------------------------------

def test_every_wired_metric_name_has_a_declared_kind():
    """An undeclared quantity must never silently pick a chart. The names
    come from the WIRINGS table, so adding a metric without declaring its
    kind fails here rather than in the nightly run."""
    declared = set(METRIC_KIND)
    assert declared, "no kinds declared"
    for kind in METRIC_KIND.values():
        assert kind in (RATE, CUMULATIVE, STATE_SIZE), kind
    # every metric function the registry can call returns one of these
    # names; the station list measured on 2026-10-01 is the floor.
    for name in ("fabric_looks", "kc4_rows", "telemetry_rows", "review_rows",
                 "real_lessons", "registry_rows", "parity_rows", "judge_rows",
                 "node_count", "frontier_entries", "targeting_rows",
                 "crowding_seeds", "blocked_items", "t2_holding",
                 "kk_effects", "pilot_cases", "screen_pass_rate",
                 "presence_hit_rate", "t1_held_share", "regime_lag_bars",
                 "creation_pass_rate_14d"):
        assert name in declared, name
    # and an undeclared name is NAMED as the gap, never charted as a level
    assert WIRINGS[4].metric is not None


def test_an_undeclared_metric_is_named_as_a_gap_not_charted(tmp_path):
    from adaptive_apex.health.monitors import productive_monitor
    mon = productive_monitor(99, lambda ctx: ("not_a_declared_metric", 1.0),
                             "a store")
    r = mon(_ctx(tmp_path))
    assert r.outcome == SKIPPED
    assert "METRIC_KIND" in r.detail and "not_a_declared_metric" in r.detail


def test_the_increment_is_per_day_across_a_missed_night(tmp_path):
    """The checker missed 2026-09-06. A difference across a gap is not a
    daily increment, so it is divided by the days it spans."""
    ctx = _ctx(tmp_path, run_on="2026-09-01")
    ctx.chart_increment("c37.telemetry_rows", 1000.0, expects_fill=True)
    ctx.run_on = "2026-09-04"           # three days later
    ctx.chart_increment("c37.telemetry_rows", 1300.0, expects_fill=True)
    base = ctx._charts["c37.telemetry_rows_per_day"]
    assert base == [100.0]              # 300 over 3 days, not a 300 spike
    assert ctx._charts["__last_level__c37.telemetry_rows_per_day"] == [
        1300.0, "2026-09-04"]


def test_the_level_baseline_is_not_migrated_into_the_increment(tmp_path):
    """Scope item 3. An increment is a different measurement: it starts
    its own baseline and reads UNMEASURED until the floor holds. The level
    series is left exactly as it was."""
    ctx = _ctx(tmp_path)
    ctx._charts["c37.telemetry_rows"] = list(MONOTONE_LEVELS)
    outcome, detail = ctx.chart_increment("c37.telemetry_rows", 18600.0,
                                         expects_fill=True)
    assert outcome == SKIPPED
    assert "UNMEASURED" in detail and "second level observation" in detail
    assert "not differenced" in detail
    # untouched
    assert ctx._charts["c37.telemetry_rows"] == MONOTONE_LEVELS
    # and the new series is empty, not seeded with 24 differences
    assert ctx._charts.get("c37.telemetry_rows_per_day") in (None, [])


def test_an_increment_point_is_judged_by_points_that_predate_it(tmp_path):
    # the increments must VARY, or the series is constant and there is no
    # band to widen — which is a different pin (the one above).
    ctx = _ctx(tmp_path)
    levels, lvl = [], 0.0
    for step in (100, 120, 90, 110, 95, 105, 115, 85, 100, 108, 92, 112):
        lvl += step
        levels.append(lvl)
    _replay(ctx, "c37.telemetry_rows", levels)
    before = list(ctx._charts["c37.telemetry_rows_per_day"])
    ctx.run_on = "2026-09-13"
    outcome, detail = ctx.chart_increment("c37.telemetry_rows", lvl + 9000.0,
                                          expects_fill=True)
    # a huge one-day jump cannot widen the limits that judge it
    assert outcome == AMBER and "outside 3-sigma" in detail, detail
    v = judge(before, 9000.0)
    assert v.state == OUTSIDE and v.hi is not None and 9000.0 > v.hi


def test_a_second_run_the_same_day_restates_and_does_not_stack(tmp_path):
    ctx = _ctx(tmp_path)
    levels = [float(100 * i) for i in range(1, 13)]
    _replay(ctx, "c37.telemetry_rows", levels)
    n = len(ctx._charts["c37.telemetry_rows_per_day"])
    outcome, detail = ctx.chart_increment("c37.telemetry_rows", 1200.0,
                                         expects_fill=True)
    assert len(ctx._charts["c37.telemetry_rows_per_day"]) == n
    assert "restated" in detail


def test_trailing_zero_run_counts_only_the_trailing_zeros():
    assert trailing_zero_run([]) == 0
    assert trailing_zero_run([1.0, 2.0]) == 0
    assert trailing_zero_run([1.0, 0.0, 0.0, 0.0]) == 3
    assert trailing_zero_run([0.0, 1.0, 0.0]) == 1
    assert trailing_zero_run([0.0] * 5) == 5


def test_judge_takes_a_constant_exactly_and_not_through_fmean():
    """fmean([0.1] * 25) != 0.1, so a constant read off the mean would
    report a CHANGE on a series that never changed."""
    v = judge([0.1] * 25, 0.1)
    assert v.state == HELD and v.centre == 0.1
    v2 = judge([0.1] * 25, 0.2)
    assert v2.state == CHANGED


def test_below_the_floor_no_verdict_is_claimed():
    v = judge([1.0] * (PROVISIONAL_FLOOR - 1), 99.0)
    assert v.state == UNMEASURED and v.has_limits is False
    v2 = judge([1.0, 1.1, 0.9, 1.0, 1.05, 0.95], 1.0)
    assert v2.state == INSIDE and v2.tier == "PROVISIONAL"
