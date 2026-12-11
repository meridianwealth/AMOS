"""F20 / CL-1419: HC-REACH's "what runs" includes every scheduled process, read
from `scripts/*.cmd` by the store-write census's own reader, so code that only
the Health Watcher or the nightly backup reaches is not reported dead.

Planted on a temporary root: a scheduled `.cmd` runs a script that alone
reaches `watch_only` (RED on HEAD: reported unreached). The healthy twin on the
same path: a `.cmd` that only REMARKS a script, and a `tools/` script, reach
nothing that runs, so their modules stay unreached.
"""

from __future__ import annotations

from pathlib import Path

from adaptive_apex.health import reach
from adaptive_apex.governance.store_write_census import scheduled_scripts

REPO = Path(__file__).resolve().parents[1]


def _write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _estate(root: Path):
    _write(root, "adaptive_apex/__init__.py", "")
    _write(root, "adaptive_apex/engine.py", "def fire():\n    return 1\n")
    _write(root, "adaptive_apex/watch_only.py", "def beat():\n    return 1\n")
    _write(root, "adaptive_apex/remarked.py", "def r():\n    return 1\n")
    _write(root, "adaptive_apex/hand.py", "def h():\n    return 1\n")
    _write(root, "scripts/loop_tester.py", "from adaptive_apex.engine import fire\n\nfire()\n")
    _write(root, "scripts/run_watch.py", "from adaptive_apex.watch_only import beat\n\nbeat()\n")
    _write(root, "scripts/run_watch_cycle.cmd",
           '@echo off\r\nrem a five-minute cycle\r\ncd /d "C:\\x"\r\n"python.exe" scripts\\run_watch.py >> log 2>&1\r\n')
    _write(root, "scripts/run_remarked.py", "import adaptive_apex.remarked\n")
    _write(root, "scripts/old_cycle.cmd", "@echo off\r\nrem was: python scripts\\run_remarked.py\r\n")
    _write(root, "tools/hand_tool.py", "import adaptive_apex.hand\n")


def test_plant_a_module_only_a_scheduled_cmd_reaches_is_reached(tmp_path):
    _estate(tmp_path)
    assert "scripts/run_watch.py" in reach.entries(str(tmp_path))
    got = reach.survey(str(tmp_path))
    assert "adaptive_apex/watch_only.py" not in got["unreached"]
    assert "adaptive_apex/watch_only.py::beat" not in got["uncalled"]


def test_twin_a_remarked_cmd_and_a_hand_tool_reach_nothing_that_runs(tmp_path):
    _estate(tmp_path)
    got = reach.survey(str(tmp_path))
    assert "adaptive_apex/remarked.py" in got["unreached"]
    assert "adaptive_apex/hand.py" in got["unreached"]
    assert "scripts/run_remarked.py" not in reach.entries(str(tmp_path))


def test_the_two_censuses_agree_on_the_live_tree():
    """One population: every scheduled script the store-write census reads is a
    root of HC-REACH."""
    assert set(scheduled_scripts(REPO).values()) <= set(reach.entries(str(REPO)))
