"""F336 / CL-1416, R-CL1416-1 Q2 (Q-4, PROVISIONAL): criterion (b) of the
cutover comparison, read by the pre-registration's words, per screen version,
standardised to the incumbent's version mix. Module:
`adaptive_apex/prospecting/cutover_yield.py`. Note: research/R-CL1416-b-reader.md.
"""
from __future__ import annotations

from adaptive_apex.prospecting import cutover_yield as CY

CAL_P = ("p=0.0120 (floor 0.0010, 999 draws, null block, seed 7) edge present at level "
         "0.050: t on trend, statistic 2.1000, 400 dev observations of 500 bars; on-off "
         "3.10 bps/day (reported, not the verdict)")
CAL_A = ("p=0.4120 (floor 0.0010, 999 draws, null block, seed 7) edge absent at level "
         "0.050: t on trend, statistic 0.2000, 400 dev observations of 500 bars; on-off "
         "0.10 bps/day (reported, not the verdict)")
SIGN_P = "edge present: on 4.00 vs off -1.00 bps/day"
SIGN_A = "edge absent: on -1.00 vs off 2.00 bps/day"


def _rows(spec, date="2026-12-10"):
    """spec: list of (instrument, line, count). One RESOLVED row per episode."""
    out, i = [], 0
    for inst, line, n in spec:
        for _ in range(n):
            i += 1
            out.append({"event": "RESOLVED", "trial_id": f"SCREEN-{i:05d}", "date": date,
                        "instrument_bar_size": f"{inst} 1 day", "result_summary": line})
    return out


def _table(*names):
    s = set(names)
    return lambda inst: inst in s


def test_verdict_reads_each_version_by_its_own_words():
    assert CY.screen_verdict(CAL_P) == (CY.PRESENT, CY.CALIBRATED)
    assert CY.screen_verdict(CAL_A) == (CY.ABSENT, CY.CALIBRATED)
    assert CY.screen_verdict(SIGN_P) == (CY.PRESENT, CY.SIGN)
    assert CY.screen_verdict(SIGN_A) == (CY.ABSENT, CY.SIGN)
    assert CY.screen_verdict("") == (None, None)
    assert CY.screen_verdict("p=0.1 something new") == (None, CY.CALIBRATED)


def test_verdict_reads_the_calibrated_writers_own_line():
    """The words come from screen_core's writer, not a copy of them."""
    import inspect
    from adaptive_apex.research import screen_core
    src = inspect.getsource(screen_core.ScreenOutcome.result_summary)
    assert 'f"p={' in src and "'edge present' if self.present else 'edge absent'" in src
    assert 'f"at level {' in src


def test_plant_mix_effect_pooled_passes_a_table_the_standardised_read_fails():
    """RED plant: the table runs fewer episodes under the stricter calibrated
    screen and is WORSE within it. Pooled hands it (b); standardised does not."""
    rows = _rows([("T", SIGN_P, 8), ("T", SIGN_A, 2), ("T", CAL_P, 1), ("T", CAL_A, 4),
                  ("O", SIGN_P, 70), ("O", SIGN_A, 20), ("O", CAL_P, 50), ("O", CAL_A, 145)])
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.b_passes_pooled is True
    assert r.b_passes is False
    assert abs(r.inc_std - r.inc_pooled) < 1e-12  # the incumbent's own mix
    assert abs(r.tab_std - (0.8 / 3 + 0.2 * 2 / 3)) < 1e-12
    assert r.why.startswith("(b) FAILS")


def test_twin_equal_within_each_version_ties_and_ties_pass():
    """GREEN twin: same path, the table equal to the incumbent within each
    version and in the same mix: a tie, which the pre-registration passes."""
    rows = _rows([("T", SIGN_P, 3), ("T", SIGN_A, 1), ("T", CAL_P, 1), ("T", CAL_A, 3),
                  ("O", SIGN_P, 3), ("O", SIGN_A, 1), ("O", CAL_P, 1), ("O", CAL_A, 3)])
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.tab_std == r.inc_std and r.b_passes is True


def test_an_unclassified_line_refuses_the_read():
    rows = _rows([("T", SIGN_P, 3), ("O", SIGN_A, 3), ("O", "q=0.2 new screen says yes", 1)])
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.b_passes is None and r.unclassified == 1 and r.why.startswith("REFUSED")
    assert r.b_passes_pooled is not None  # carried, never the verdict


def test_a_stratum_the_table_never_ran_refuses_and_is_never_zero():
    rows = _rows([("T", SIGN_P, 5), ("O", SIGN_A, 5), ("O", CAL_P, 5)])
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.b_passes is None and "calibrated" in r.why and r.tab_std is None


def test_no_incumbent_episode_refuses():
    r = CY.read_yield([], start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.b_passes is None and r.inc_pooled is None


def test_newest_resolved_row_of_a_trial_wins_and_other_events_are_ignored():
    rows = [
        {"event": "OPENED", "trial_id": "SCREEN-1", "date": "2026-12-10",
         "instrument_bar_size": "T 1 day"},
        {"event": "RESOLVED", "trial_id": "SCREEN-1", "date": "2026-12-10",
         "instrument_bar_size": "T 1 day", "result_summary": SIGN_A},
        {"event": "RESOLVED", "trial_id": "SCREEN-1", "date": "2026-12-10",
         "instrument_bar_size": "T 1 day", "result_summary": SIGN_P},
        {"event": "RESOLVED", "trial_id": "PILOT-9", "date": "2026-12-10",
         "instrument_bar_size": "T 1 day", "result_summary": SIGN_A},
    ]
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.incumbent[CY.SIGN] == CY.Cell(1, 1) and r.table[CY.SIGN] == CY.Cell(1, 1)


def test_window_is_inclusive_and_bounds_the_read():
    rows = (_rows([("T", SIGN_P, 1)], date="2026-09-30") + [
        dict(x, trial_id="SCREEN-A" + x["trial_id"]) for x in _rows([("T", SIGN_P, 1)], date="2026-10-01")]
        + [dict(x, trial_id="SCREEN-B" + x["trial_id"]) for x in _rows([("T", SIGN_A, 1)], date="2026-12-31")]
        + [dict(x, trial_id="SCREEN-C" + x["trial_id"]) for x in _rows([("T", SIGN_A, 1)], date="2027-01-01")])
    r = CY.read_yield(rows, start="2026-10-01", end="2026-12-31", on_table=_table("T"))
    assert r.incumbent[CY.SIGN] == CY.Cell(2, 1)


def test_overlap_counts_for_both_and_the_incumbent_predicate_is_honoured():
    rows = _rows([("T", SIGN_P, 2), ("X", SIGN_A, 2)])
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"),
                      on_incumbent=_table("T"))
    assert r.incumbent[CY.SIGN] == CY.Cell(2, 2) and r.table[CY.SIGN] == CY.Cell(2, 2)
    assert r.b_passes is True


def test_an_episode_naming_no_instrument_refuses_and_is_never_dropped():
    """Break test #4 item 1: such an episode was dropped from both sources."""
    rows = _rows([("T", SIGN_P, 3), ("O", SIGN_A, 3)])
    rows.append({"event": "RESOLVED", "trial_id": "SCREEN-X", "date": "2026-12-10",
                 "result_summary": SIGN_P})
    r = CY.read_yield(rows, start="2026-12-01", end="2026-12-31", on_table=_table("T"))
    assert r.b_passes is None and "name no instrument" in r.why
