"""F120 / CL-1029: the nightly stamps each step's time, a cut night names the
step it was in, and the next night's receipt reads where the hours went.

Plants (RED on the HEAD before the build): the nightly's numbered steps carry
no mark, and no reader of step time exists. Twins: a fully marked source reads
clean; a night that finished has no open step.
research/R-CL1029-nightly-step-times.md.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import close_phases as CP
from adaptive_apex.health import nightly_phases as NP

ROOT = Path(__file__).resolve().parents[1]


class _Clock:
    def __init__(self, t0: float = 1796178600.0):      # 2026-12-02 02:30:00Z
        self.t = t0

    def __call__(self) -> float:
        return self.t


def _night(clock, out, steps):
    s = NP.Steps(clock, out=out.append)
    s.begin()
    for label, secs in steps:
        s.mark(label)
        clock.t += secs
    return s


# --- plant 1: every numbered step of the real nightly is timed -------------

def test_every_numbered_step_of_the_nightly_is_marked():
    src = (ROOT / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    main = src[src.index("def main()"):]
    assert NP.NUMBERED.search(main), "the reader no longer finds the nightly's numbered steps"
    assert NP.unmarked_steps(main) == []
    assert "_steps.begin()" in main and "_steps.end()" in main
    # the bound reads the stopwatch, and is still armed before the self-test (CL-726)
    assert "_steps.at_cut(" in main
    assert main.index("_steps.begin()") < main.index("arm_bound(") < main.index("run_self_test(")


def test_twin_a_marked_source_reads_clean_and_an_unmarked_step_is_named():
    marked = '    _steps.mark("6za")\n    # 6za. F91 / CL-305: x\n    pass\n'
    assert NP.unmarked_steps(marked) == []
    unmarked = marked + '    # 6zb. a step added later\n    pass\n'
    assert NP.unmarked_steps(unmarked) == ["6zb"]
    wrong = '    _steps.mark("6z")\n    # 6za. mislabelled\n'
    assert NP.unmarked_steps(wrong) == ["6za"]


# --- plant 2: a cut night names its own grower -----------------------------

def test_the_cut_names_the_open_step_its_running_time_and_the_longest_finished():
    clock, out = _Clock(), []
    s = _night(clock, out, [("1", 60), ("6zf", 30), ("6za", 0)])
    clock.t += 5400                                       # 6za runs 90 min, then the limit
    words = s.at_cut([type("R", (), {"question_id": "HC.cost.fixed_fee_parity"})()] * 280)
    assert "in step 6za (running 5400 s" in words
    assert "after receipt HC.cost.fixed_fee_parity (280 so far)" in words
    assert "longest finished: 1 60 s, 6zf 30 s" in words
    assert out[-1].startswith(NP.CUT) and NP.CUT_LINE.search(out[-1])


def test_the_stamps_are_the_closes_own_format():
    clock, out = _Clock(), []
    s = _night(clock, out, [("1", 60), ("2", 30)])
    s.end()
    sp = CP.split("\n".join(out))
    assert sp["seconds"] == {NP.STEP + "1": 60.0, NP.STEP + "2": 30.0, NP.RUN: 90.0}
    assert sp["open"] == {}


def test_a_stamp_that_cannot_print_never_ends_the_run():
    def boom(_line):
        raise OSError("runner.log gone")
    s = NP.Steps(_Clock(), out=boom)
    s.begin()
    s.mark("1")
    s.end()
    assert s.done and s.done[0][0] == "1"


# --- plant 3: the reader, back from runner.log -----------------------------

def _log(nights):
    text = []
    for steps, cut in nights:
        clock, out = _Clock(nights.index((steps, cut)) * 86400 + 1796178600.0), []
        s = _night(clock, out, steps)
        if cut is None:
            s.end()
        else:
            clock.t += cut
            out.append("NIGHTLY ENDED AT ITS OWN LIMIT (CL-726): ... " + s.at_cut())
        text += ["2026-12-0x: some line"] + out
    return "\n".join(text)


def test_the_reader_names_a_cut_nights_open_step_as_a_floor_and_what_grew():
    text = _log([([("1", 60), ("6za", 3000), ("7", 100)], None),
                 ([("1", 70), ("6za", 0)], 9000)])
    ns = NP.nights(text)
    assert [n["how"] for n in ns] == ["finished", "cut"]
    assert ns[0]["steps"] == {"1": 60.0, "6za": 3000.0, "7": 100.0}
    assert ns[1]["at_least"] == {"6za": 9000.0} and "6za" not in ns[1]["steps"]
    line = NP.report_line(text)
    assert "CUT" in line and "open at the cut: 6za at least 9000 s" in line
    assert "grew most since" in line and "6za 3000 -> 9000 s" in line


def test_twin_a_finished_night_has_no_open_step_and_the_running_night_is_not_read():
    text = _log([([("1", 60), ("2", 30)], None)])
    running = text + "\n" + "\n".join(_night(_Clock(1796265000.0), out := [], [("1", 5)]) and out)
    ns = NP.nights(running)
    assert [n["how"] for n in ns] == ["finished", "running"]
    line = NP.report_line(running)
    assert "FINISHED after 2 min" in line and "open" not in line


def test_a_night_with_no_stamp_reads_unmeasured_never_zero():
    assert NP.nights("2026-11-30: 701 receipts appended") == []
    assert "UNMEASURED" in NP.report_line("2026-11-30: 701 receipts appended")


def test_a_night_ended_by_something_else_is_named_unended():
    a = "\n".join(_night(_Clock(), out := [], [("1", 60)]) and out)
    b = "\n".join(_night(_Clock(1796265000.0), out2 := [], [("1", 5)]) and out2)
    ns = NP.nights(a + "\n" + b)
    assert ns[0]["how"] == "unended" and ns[0]["open"] == {"1": ns[0]["open"]["1"]}
    assert "open when it ended: 1" in NP.report_line(a + "\n" + b)


# --- the receipt carries the reading ----------------------------------------

def test_the_nightlys_own_receipt_carries_the_step_reading(tmp_path):
    from adaptive_apex.health import nightly_task as NT
    log = tmp_path / "data" / "health" / "runner.log"
    log.parent.mkdir(parents=True)
    log.write_text(_log([([("1", 60), ("6za", 3000)], None)]), encoding="utf-8")
    info = {"limit": "PT3H", "state": "Running", "next_run": "x", "last_run": "2026-12-03T02:30:00",
            "last_result": 0x41301}
    rec, line = NT.task_receipt("2026-12-03", str(tmp_path), probe_f=lambda: info,
                                store=str(tmp_path / "t.jsonl"))
    assert "longest steps: 6za 3000 s, 1 60 s" in rec.detail
    assert rec.outcome == "SKIPPED"           # the reading adds words, never a colour


def test_the_operator_tool_prints_each_nights_steps(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("nightly_phases_tool", ROOT / "tools" / "nightly_phases.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    log = tmp_path / "runner.log"
    log.write_text(_log([([("1", 60), ("6za", 3000)], None), ([("1", 70), ("6za", 0)], 9000)]),
                   encoding="utf-8")
    assert tool.main(["--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert "FINISHED" in out and "CUT" in out and "6za        at least 9000 s  (open at the cut)" in out
