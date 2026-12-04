"""F118 / CL-932: the nightly smoke test's bound ENDS what it bounds, moves with the per-test deadline, and a
cut names the step it was in (PROVISIONAL R-CL932-1, research/R-CL932-nightly-smoke-budget-options.md §4-6).

Plants (RED on the HEAD before the build, 579d8b7f): the smoke test runs its nightly with
`subprocess.run(capture_output=True, timeout=...)`, which waits on a pipe a surviving child holds;
`test_deadline` has no `guarded_run`, `remaining_s` or `nightly_reading`. Twins: a child that exits is read
whole with no kill; the bound reads the deadline in force.
"""
from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from adaptive_apex.governance import test_deadline as TD

ROOT = Path(__file__).resolve().parents[1]

STAND_IN = textwrap.dedent(r'''
    import os, subprocess, sys, time
    mode, pidfile = sys.argv[1], sys.argv[2]
    sys.path.insert(0, sys.argv[3])
    if mode == "hang":
        c = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        open(pidfile, "w").write(f"{os.getpid()} {c.pid}")
        print("hang: child started", flush=True)
        time.sleep(120)
    elif mode == "slow":
        from adaptive_apex.health import nightly_phases as NP
        s = NP.Steps(time.time)
        s.begin()
        s.mark("s1"); time.sleep(1)
        s.mark("s2"); time.sleep(1)
        s.mark("s3"); sys.stdout.flush(); time.sleep(120)
    else:
        print("ok: done", flush=True)
''')


def _stand_in(tmp_path):
    p = tmp_path / "stand_in.py"
    p.write_text(STAND_IN, encoding="utf-8")
    return str(p)


def _alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
    return str(pid) in r.stdout


# --- plant 1: the smoke test's nightly runs through the guard, not a piped subprocess.run ---------------

def test_plant_the_smoke_test_runs_its_nightly_through_guarded_run():
    src = (ROOT / "tests" / "test_health_nightly_smoke.py").read_text(encoding="utf-8")
    body = src[src.index("def test_the_real_nightly_runs_clean_in_an_estate_copy"):]
    assert "guarded_run(" in body
    assert "capture_output" not in body, "a piped run's timeout waits on a child that holds the pipe"


# --- plant 2: a child that leaves a grandchild holding the output is ended, with its whole tree ----------

def test_plant_a_child_holding_the_pipe_is_ended_with_its_tree(tmp_path):
    script, pf = _stand_in(tmp_path), tmp_path / "pids"
    t0 = time.monotonic()
    r = TD.guarded_run([sys.executable, script, "hang", str(pf), str(ROOT)], cwd=str(tmp_path),
                       env=dict(os.environ), bound_s=5)
    assert time.monotonic() - t0 < 60
    assert r["timed_out"] and r["rc"] is None
    assert "hang: child started" in r["out"]
    pids = [int(x) for x in pf.read_text().split()]
    assert len(pids) == 2
    time.sleep(1)
    assert not [p for p in pids if _alive(p)], "a process of the cut tree is still alive"


# --- plant 3: a cut run names the step it was in, as a floor, and the steps it finished -----------------

def test_plant_a_cut_run_names_its_open_step(tmp_path):
    script = _stand_in(tmp_path)
    r = TD.guarded_run([sys.executable, script, "slow", str(tmp_path / "p"), str(ROOT)], cwd=str(tmp_path),
                       env=dict(os.environ), bound_s=8, wall=time.time)
    assert r["timed_out"] and r["cut_at"]
    msg = TD.nightly_reading(r)
    assert "CUT" in msg and "open at the cut: s3 at least" in msg, msg
    assert "s1" in msg and "s2" in msg, msg


# --- twins ----------------------------------------------------------------------------------------------

def test_twin_a_run_that_exits_is_read_whole_and_not_killed(tmp_path):
    script = _stand_in(tmp_path)
    r = TD.guarded_run([sys.executable, script, "ok", str(tmp_path / "p"), str(ROOT)], cwd=str(tmp_path),
                       env=dict(os.environ), bound_s=60, wall=time.time)
    assert r["rc"] == 0 and not r["timed_out"] and r["cut_at"] == ""
    assert "ok: done" in r["out"]
    assert "UNMEASURED" in TD.nightly_reading(r)


def test_twin_the_bound_reads_the_deadline_in_force(monkeypatch):
    monkeypatch.setenv(TD.ENV, "1000")
    assert TD.remaining_s(100, 50) == 850
    monkeypatch.setenv(TD.ENV, "0")                       # disabled: a plain run is still bounded
    assert TD.remaining_s(100, 50) == TD.DEADLINE_S - 150
    monkeypatch.delenv(TD.ENV)
    assert TD.remaining_s(100, 50) == TD.DEADLINE_S - 150
    assert TD.remaining_s(5000, 50) == 1                  # never below 1
