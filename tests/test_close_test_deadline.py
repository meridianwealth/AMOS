"""F140 (session A9, 2026-11-16): a test that never returns cannot hold a close slot for days.

F96 run 1 and F114 run 1 each had one xdist worker spinning for about 40 h of CPU while 34 closes queued.
The plant is a test that loops forever, run through the close's own `handoff_check.run_pytest`. Without
the deadline it never returns. With it, the run ends, fails, and NAMES the looping test. The twin is a
run of healthy tests under the same plugin, which passes unchanged."""
import os
import sys
import time
from pathlib import Path

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import test_deadline as TDL

REPO = Path(__file__).resolve().parents[1]


def _env(limit: int) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTEST_"))}
    env["PYTHONPATH"] = str(REPO) + os.pathsep + env.get("PYTHONPATH", "")
    env[TDL.ENV] = str(limit)
    return env


def _write(d: Path, name: str, body: str) -> str:
    (d / name).write_text(body, encoding="utf-8")
    return name


def test_plant_a_looping_test_is_cut_and_named(tmp_path):
    loop = _write(tmp_path, "test_spins.py", "def test_spins_forever():\n    while True:\n        pass\n")
    ok_ = _write(tmp_path, "test_fine.py", "def test_fine():\n    assert True\n")
    t0 = time.monotonic()
    passed, summary, failed = HC.run_pytest([loop, ok_], repo=tmp_path, env=_env(5), workers=2)
    took = time.monotonic() - t0
    assert not passed
    assert took < 240, f"the run took {took:.0f} s: the deadline did not cut the loop"
    assert any("test_spins_forever" in f for f in failed), (summary, failed)
    assert not any("test_fine" in f for f in failed)


def test_twin_healthy_tests_pass_under_the_deadline(tmp_path):
    a = _write(tmp_path, "test_a.py", "import time\n\ndef test_a():\n    time.sleep(0.2)\n")
    b = _write(tmp_path, "test_b.py", "def test_b():\n    assert 1 + 1 == 2\n")
    passed, summary, failed = HC.run_pytest([a, b], repo=tmp_path, env=_env(30), workers=2)
    assert passed, summary
    assert failed == []


def test_the_close_loads_the_plugin_and_the_deadline_has_a_stated_basis():
    src = Path(HC.__file__).read_text(encoding="utf-8")
    assert "*TDL.PLUGIN_ARGS" in src
    assert TDL.DEADLINE_S == 3600 and "795.6 s" in (TDL.__doc__ or "")


def test_zero_disables_and_garbage_falls_back(monkeypatch):
    monkeypatch.setenv(TDL.ENV, "0")
    assert TDL.deadline_s() == 0
    monkeypatch.setenv(TDL.ENV, "soon")
    assert TDL.deadline_s() == TDL.DEADLINE_S
