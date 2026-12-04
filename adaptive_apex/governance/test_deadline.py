"""A per-test deadline for the close's test runs (F140, session A9, 2026-11-16).

Without it, one test that never returns holds a close slot for days. On 2026-11-13 to 16, F96 run 1
and F114 run 1 each had ONE xdist worker spinning at about 40 h of CPU with empty output, and 34 closes
queued behind them. amos-assistant killed them by PID, and the runner restarted both at the same head.
The close runs pytest with its output captured, so a hung run printed nothing at all.

The mechanism: loaded with `-p amos_test_deadline` (the hook lives in `governance/pytest_plugins/`, whose
folder alone goes onto the child's PYTHONPATH, so a close in a tree that cannot import `adaptive_apex`
still loads it; the first build loaded this module by its package name and every such run died at
start-up, caught by the focused set before landing), every test arms
`faulthandler.dump_traceback_later(DEADLINE_S, exit=True)` before it runs and disarms it after. A test
still running at the deadline therefore:
  * writes every thread's stack to the worker's stderr, naming the file and line it was stuck on;
  * ends its own process.
Under xdist, the controller reports the worker as crashed WHILE RUNNING that test id. The test then reads
as a failure with a name, and the rest of the run goes on in a replacement worker. A serial run dies with
the id already printed by `-v` (CL-340) and the stack beneath it.

No dependency is added: `faulthandler` is the standard library, and pytest-timeout is not installed in this
estate. A process that only BLOCKS in C code without the GIL is still dumped, since faulthandler's watchdog is
a C thread. Its exit is `_exit`, so no cleanup runs in the dying worker; its temporary files are left in
the run's basetemp, as any crash leaves them.

DEADLINE_S is chosen a priori at 3,600 s: about 4.5 times the slowest single test MEASURED in the durations
store on 2026-11-16, which is 795.6 s for `tests/test_done_index.py::test_an_uncommitted_build_is_its_own_state_not_a_false_done`
over 2,691 session rows (`tools/suite_time.py slow`). A loaded machine can slow a legitimate test without
it being cut. `AMOS_TEST_DEADLINE_S` overrides it for one run; 0 disables it."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

from adaptive_apex.governance.pytest_plugins.amos_test_deadline import DEADLINE_S, ENV, deadline_s  # noqa: F401

#: The folder that goes onto the child's PYTHONPATH, and the argv that loads the hook from it.
PLUGIN_DIR = Path(__file__).resolve().parent / "pytest_plugins"
PLUGIN_ARGS = ("-p", "amos_test_deadline")


def with_plugin_path(env: Dict[str, str]) -> Dict[str, str]:
    """`env` with the plugin folder APPENDED to PYTHONPATH: after the tree's own paths, so it can shadow
    nothing the tree imports, and it adds only the one module name `amos_test_deadline`."""
    out = dict(env)
    parts = [x for x in out.get("PYTHONPATH", "").split(os.pathsep) if x]
    if str(PLUGIN_DIR) not in parts:
        parts.append(str(PLUGIN_DIR))
    out["PYTHONPATH"] = os.pathsep.join(parts)
    return out


# ---------------------------------------------------------------------------
# A child run that ENDS inside the deadline (F118 / CL-932, session A7, 2026-12-04; PROVISIONAL R-CL932-1,
# research/R-CL932-nightly-smoke-budget-options.md sections 4-6).
#
# THE GAP. A test that runs a long child with `subprocess.run(capture_output=True, timeout=T)` has a bound
# that may not end anything: the timeout kills only the direct child, then waits on the pipes, and a
# grandchild still holding them keeps it waiting (measured in `release_gates._default_runner`, 2026-10-20:
# three days). And if the deadline above fires first, its `_exit` runs no `finally`, so the child and the
# test's scratch are left behind. `guarded_run` is the gate runner's cure, for a test: output to a FILE,
# a new process group, and the whole tree killed at the bound. `nightly_reading` says where a cut run's
# time went, from its own step stamps (`health/nightly_phases`).
# ---------------------------------------------------------------------------

def remaining_s(used_s: float, cleanup_s: float) -> int:
    """Seconds a child may run inside this test's deadline: the deadline in force (`deadline_s()`, or
    DEADLINE_S where it is disabled, so a plain run is bounded too) less what the test has used and less
    the time its cleanup needs. Never below 1."""
    limit = deadline_s() or DEADLINE_S
    return max(1, int(limit - used_s - cleanup_s))


def guarded_run(argv, *, cwd, env, bound_s: float, wait_after_kill_s: float = 30.0, wall=None) -> dict:
    """Run `argv` with its output to a temporary FILE, in its own process group; at `bound_s` kill its
    whole tree by PID (`release_gates.kill_tree`). Returns {rc, timed_out, seconds, out}; `out` is the
    whole output, stdout and stderr together, decoded as UTF-8 with replacement. `rc` is None on a
    timeout. The clock is the monotonic interval of this call; it decides nothing but the kill. `wall`, the
    caller's clock (S8), stamps the cut as `cut_at` for `nightly_reading`; without it there is none."""
    import subprocess
    import tempfile
    import time
    from adaptive_apex.governance.release_gates import kill_tree
    t0 = time.monotonic()
    with tempfile.TemporaryFile() as out:
        kw = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
              else {"start_new_session": True})
        p = subprocess.Popen(list(argv), cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, **kw)
        timed_out, cut_at = False, ""
        try:
            rc = p.wait(timeout=bound_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            cut_at = _stamp(wall) if wall is not None else ""
            kill_tree(p.pid)
            try:
                p.wait(timeout=wait_after_kill_s)
            except subprocess.TimeoutExpired:
                pass
            rc = None
        out.seek(0)
        text = out.read().decode("utf-8", errors="replace")
    return {"rc": rc, "timed_out": timed_out, "seconds": round(time.monotonic() - t0, 1), "out": text,
            "cut_at": cut_at}


def _stamp(wall) -> str:
    import datetime as _dt
    from adaptive_apex.governance import close_phases as CP
    return _dt.datetime.fromtimestamp(wall(), _dt.timezone.utc).strftime(CP.STAMP_FORMAT)


def nightly_reading(result: dict, cut_at: str = "") -> str:
    """Where a nightly run's time went, from the step stamps in its output: for a run cut at the bound,
    the step open at the cut (a FLOOR) and the longest finished steps; otherwise the finished run's
    longest steps. `cut_at` is the cut's stamp; by default the last stamp the run printed, so the open
    step's floor is a LOWER bound. Says UNMEASURED when the output carries no stamps."""
    from adaptive_apex.health import nightly_phases as NP
    text = result.get("out") or ""
    if result.get("timed_out"):
        stamp = cut_at or result.get("cut_at") or ""
        if not stamp:
            import re
            found = re.findall(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", text)
            stamp = found[-1] if found else ""
        if stamp:
            text = text.rstrip("\n") + "\n" + NP.CUT + stamp + "\n"
    return NP.report_line(text)
