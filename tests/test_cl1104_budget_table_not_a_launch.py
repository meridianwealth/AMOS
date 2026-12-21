"""F98 / CL-1475 (session A8): a table of script NAMES mapped to numbers is data,
not a launch, so editing a budget table cannot move a census's reach.

THE GAP (R3): `store_write_census.launched_scripts` counted every string in a
module constant read by a process-creating function as a launched script. A
budget table (`release_gates.GATE_BUDGETS_S`, gate -> seconds) is such a
constant, so on 2026-12-18 adding 22 budgets (1ac4c1d0, CL-1093) put 21 new
in-place sites into the nightly's census with no write code changed, and
`tests/test_cl1104_scheduled_store_writes.py` went RED for every close
(measured on f6b073f4, research/R-CL1418-budget-table-reach.md).

WHAT THIS PINS: a dict entry whose VALUE is a number, or a tuple or list of
numbers, contributes nothing to the launches (RED plant on the old rule); an
argv-shaped constant, a dict of argvs and a script path inside the spawning
function itself still do (GREEN twins: the census must not go blind).
"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import store_write_census as C  # noqa: E402


def _estate(tmp_path, body: str) -> Path:
    (tmp_path / "scripts").mkdir()
    for name in ("job.py", "other.py"):
        (tmp_path / "scripts" / name).write_text("x = 1\n", encoding="utf-8")
    runner = tmp_path / "scripts" / "runner.py"
    runner.write_text(textwrap.dedent(body), encoding="utf-8")
    return runner


def test_plant_a_budget_table_read_by_a_spawning_function_is_not_a_launch(tmp_path):
    runner = _estate(tmp_path, '''
        import subprocess
        BUDGETS = {"scripts/job.py": 900, "scripts/other.py": 1800.5}
        def run_all(gates):
            for g in gates:
                subprocess.run(["py", g], timeout=BUDGETS.get(g, 60))
        ''')
    assert C.launched_scripts(runner, tmp_path) == set()


def test_plant_a_table_of_number_tuples_is_not_a_launch(tmp_path):
    runner = _estate(tmp_path, '''
        import subprocess
        PROVISIONAL = {"scripts/job.py": (20912, 6970.6), "scripts/other.py": [1, -2]}
        def run_all(gates):
            for g in gates:
                subprocess.run(["py", g], timeout=PROVISIONAL[g][0])
        ''')
    assert C.launched_scripts(runner, tmp_path) == set()


def test_twin_an_argv_constant_read_by_a_spawning_function_is_still_a_launch(tmp_path):
    runner = _estate(tmp_path, '''
        import subprocess
        ARGV = ("scripts/job.py", "--flag")
        def go():
            subprocess.run(["py", *ARGV])
        ''')
    assert C.launched_scripts(runner, tmp_path) == {"scripts/job.py"}


def test_twin_a_dict_of_argvs_is_still_a_launch(tmp_path):
    runner = _estate(tmp_path, '''
        import subprocess
        COMMANDS = {"a": ["scripts/job.py", "--x"], "b": ("scripts/other.py",)}
        def go(k):
            subprocess.run(["py", *COMMANDS[k]])
        ''')
    assert C.launched_scripts(runner, tmp_path) == {"scripts/job.py", "scripts/other.py"}


def test_twin_a_dict_of_script_names_to_strings_is_still_read(tmp_path):
    """A name -> label table is not a budget: the rule is numbers only, so a
    table whose values are text keeps its old reading (over-reach, the
    census's stated direction, never blindness)."""
    runner = _estate(tmp_path, '''
        import subprocess
        STATIONS = {"scripts/job.py": "nightly"}
        def go():
            for s in STATIONS:
                subprocess.run(["py", s])
        ''')
    assert C.launched_scripts(runner, tmp_path) == {"scripts/job.py"}


def test_twin_a_script_path_inside_the_spawning_function_is_still_a_launch(tmp_path):
    runner = _estate(tmp_path, '''
        import subprocess
        def go():
            subprocess.run(["py", "scripts/job.py"], timeout=900)
        ''')
    assert C.launched_scripts(runner, tmp_path) == {"scripts/job.py"}
