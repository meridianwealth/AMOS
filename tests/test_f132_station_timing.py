"""F132, step 1 of R-CL521-1's build order (addendum 1063): the cycle row says how
long each station took, and when the cycle was due against when it started.

Nothing recorded the split: research/R-CL521-live-loop-cadence.md derived a
median from stamp gaps and could only infer where it went, and this session's
blind read found that inference wrong. A planted station's time must land on its
own name, and an unmeasured station must be absent, never a zero.
"""
import sys
import types
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import scripts.loop_tester as lt  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def cycle(monkeypatch):
    """`one_cycle` over fake stations: each advances the fake clock by its own
    planted seconds, and no live store is read or written."""
    clock = Clock()
    took = {"intake_sweep": 1, "t0_parity_run.py": 2, "t1_paper_run.py": 3, "t2_live_run.py": 40,
            "forward_learning": 5, "lesson_resolution": 6, "proxy_fidelity": 7,
            "holder_restatement": 8, "receipt_events": 9, "l_render": 10}

    def station(name, ret):
        def run(*a, **k):
            clock.t += took[name]
            return ret
        return run
    monkeypatch.setattr(lt, "intake_sweep", station("intake_sweep", {}))
    monkeypatch.setattr(lt, "forward_learning", station("forward_learning", {}))
    monkeypatch.setattr(lt, "_stamp_cycle", lambda *a: None)
    rows = []
    monkeypatch.setattr(lt, "_progress", rows.append)

    def fake_run(argv, **k):
        clock.t += took[Path(argv[1]).name]
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(lt.subprocess, "run", fake_run)
    import adaptive_apex.health.freeze_board as fb
    monkeypatch.setattr(fb, "frozen", lambda *a, **k: (False, ""))
    import adaptive_apex.health.lineage_probe as lp
    monkeypatch.setattr(lp, "record_cycle", lambda *a, **k: None)
    import adaptive_apex.testing.lesson_resolution as lr
    monkeypatch.setattr(lr, "append_resolutions", station("lesson_resolution", {}))
    import scripts.measure_proxy_fidelity as pf
    monkeypatch.setattr(pf, "measure_registry", station("proxy_fidelity", {}))
    import adaptive_apex.testing.holder_restatement as hr
    monkeypatch.setattr(hr, "measure", station("holder_restatement", {}))
    fake_re = types.ModuleType("receipt_events")
    fake_re.run = station("receipt_events", None)
    monkeypatch.setitem(sys.modules, "receipt_events", fake_re)
    import adaptive_apex.reporting.l_emitter as le
    monkeypatch.setattr(le, "render_l", station("l_render", None))
    monkeypatch.setattr(lt, "_TAIL", {})
    monkeypatch.setattr(lt, "_SCHEDULED", None)
    monkeypatch.setattr(lt, "_TIMING_CLOCK", None)
    return types.SimpleNamespace(clock=clock, took=took, rows=rows)


def _took(row, name):
    t = row["timing"][name]
    return t["end"] - t["start"]


def test_each_stations_time_lands_on_its_own_name(cycle, monkeypatch):
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    lt.one_cycle("2026-11-04")
    row = cycle.rows[0]
    for name in ("intake_sweep", "t0_parity_run.py", "t1_paper_run.py", "t2_live_run.py",
                 "forward_learning", "lesson_resolution", "proxy_fidelity", "holder_restatement"):
        assert _took(row, name) == cycle.took[name], name


def test_the_cycle_says_when_it_was_due_against_when_it_started(cycle, monkeypatch):
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    monkeypatch.setattr(lt, "_SCHEDULED", 990.0)
    lt.one_cycle("2026-11-04")
    c = cycle.rows[0]["timing"]["cycle"]
    assert c["scheduled"] == 990.0 and c["start"] == 1000.0
    assert c["end"] == 1000.0 + sum(v for k, v in cycle.took.items()
                                    if k not in ("receipt_events", "l_render"))


def test_the_first_cycle_was_due_at_no_scheduled_time(cycle, monkeypatch):
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    lt.one_cycle("2026-11-04")
    assert cycle.rows[0]["timing"]["cycle"]["scheduled"] is None


def test_what_runs_after_the_row_rides_on_the_next_row_once(cycle, monkeypatch):
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    lt.one_cycle("2026-11-04")
    assert "previous_cycle_tail" not in cycle.rows[0]["timing"]
    lt.one_cycle("2026-11-04")
    lt.one_cycle("2026-11-04")
    tail = cycle.rows[1]["timing"]["previous_cycle_tail"]
    assert tail["receipt_events"]["end"] - tail["receipt_events"]["start"] == 9
    assert tail["l_render"]["end"] - tail["l_render"]["start"] == 10
    assert tail != cycle.rows[2]["timing"]["previous_cycle_tail"], "the same tail twice"


def test_without_the_runners_clock_the_row_is_the_row_it_always_was(cycle):
    """A direct caller, and every single pass: no timing key, never a zero."""
    lt.one_cycle("2026-11-04")
    assert "timing" not in cycle.rows[0]


def test_a_station_that_raises_is_still_timed(cycle, monkeypatch):
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    timing = {}
    with pytest.raises(ValueError):
        with lt._timed(timing, "x"):
            cycle.clock.t += 4
            raise ValueError("station fell over")
    assert timing["x"]["end"] - timing["x"]["start"] == 4


def test_a_frozen_t2_is_absent_from_the_timing_never_a_zero(cycle, monkeypatch):
    import adaptive_apex.health.freeze_board as fb
    monkeypatch.setattr(fb, "frozen", lambda *a, **k: (True, "frozen"))
    monkeypatch.setattr(fb, "record_refusal", lambda *a, **k: None)
    monkeypatch.setattr(lt, "_TIMING_CLOCK", cycle.clock)
    lt.one_cycle("2026-11-04")
    assert "t2_live_run.py" not in cycle.rows[0]["timing"]
