"""F118 / CL-535 and CL-543: a close says what it is doing, and a usage exit is not a RED.

CL-535: a close run into a file showed its export line and then nothing for hours, because Python block-buffers
a redirected stdout and the gate runner printed no line per gate, so working closes were read as hung and killed.
CL-543: a gate that checks its arguments after parsing exits 2 with argparse's usage text; that gave no verdict,
and it read RED.
"""
from __future__ import annotations

import re
from pathlib import Path

from adaptive_apex.governance import release_gates as RG

REPO = Path(__file__).resolve().parents[1]


def test_plant_cl543_a_usage_exit_reads_needs_args_and_fails_nothing():
    v = RG.read_run({"rc": 2, "tail": "usage: mc_x.py [-h] [--part WORLD SEED]\nmc_x.py: error: --part or --summarise"})
    assert v == RG.NEEDS_ARGS and v not in RG.FAILING


def test_twin_cl543_an_exit_2_with_no_usage_text_is_still_a_red():
    """A gate's own exit 2 carrying any other output is a verdict like any other."""
    assert RG.read_run({"rc": 2, "tail": "VERDICT RED: 2 arms"}) == RG.RED
    assert RG.read_run({"rc": 1, "tail": "usage: printed by a helper, then a real failure"}) == RG.RED


def test_the_other_readings_did_not_move():
    assert RG.read_run({"rc": None, "tail": "TIMEOUT; "}) == RG.TIMEOUT
    assert RG.read_run({"rc": 0, "tail": ""}) == RG.GREEN
    assert RG.read_run({"rc": RG.HARNESS_ERROR_RC, "tail": ""}) == RG.ERROR


def test_plant_cl535_each_finished_gate_prints_its_line(tmp_path, capsys):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_a.py").write_text("import sys\ndef main():\n    return 1\nsys.exit(main())\n", encoding="utf-8")
    sel = {"gates": {"scripts/mc_a.py": "t"}}
    RG.run_gates(tmp_path, sel, python="py", on="2026-11-04",
                 runner=lambda argv, cwd, t: {"rc": 0, "seconds": 1.5, "tail": "ok"})
    assert "gate scripts/mc_a.py: GREEN rc 0 in 1.5 s" in capsys.readouterr().out


def test_every_long_running_tool_line_buffers_its_stdout():
    for rel in ("tools/handoff_check.py", "tools/release.py", "tools/promote.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        assert re.search(r"sys\.stdout\.reconfigure\([^)]*line_buffering=True", src), rel
