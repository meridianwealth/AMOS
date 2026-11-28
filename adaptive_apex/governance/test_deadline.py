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
