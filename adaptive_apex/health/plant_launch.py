"""The weekly sealed-plant harness's own runner, started DETACHED by
`plant_weekly.launch_harness` (F20 / CL-1175).

WHY A RUNNER. Measured 2026-12-10 (research/R-CL1175-plant-harness-silent.md): a
child started with DETACHED_PROCESS writes NOTHING to a handle the launcher
redirects, nor to a redirection inside its own `cmd /c` line, although the child
runs (it can write a file it opens itself). So `data/plants/run_<seed>.log` has
been 0 bytes on every launch, good or bad, and three weeks of an import error in
`scripts/plant_strategies.py` (from 2026-11-18) were invisible: CL-1028 could only
guess at a cause. This runner opens the log ITSELF, says it started, runs each
phase as an ordinary (undetached) child with its output into that log, and writes
each phase's exit code and the end. A failure of the script is now in the log, in
the script's own words.

STDLIB ONLY, and run BY PATH (`python adaptive_apex/health/plant_launch.py ...`):
it must not depend on the package importing, because the package not importing
is one of the things it has to report.

    python plant_launch.py LOG PYTHON SCRIPT SEED CWD
"""
from __future__ import annotations

import subprocess
import sys

#: the three phases, in order; each runs only if the one before exited 0
PHASES = (("generate",), ("judge",), ("judge", "--trap-leak"))


def _fresh(log_path: str):
    """Open the run's log by EXCLUSIVE create, never append and never truncate: a second launch of
    the same seed (a re-run the same day) writes run_<seed>.log.1, .2, ..., so no earlier run's
    record is lost. One writer per file, so no lock is needed (F200's census reads no append here)."""
    n = 0
    while True:
        path = log_path if n == 0 else f"{log_path}.{n}"
        try:
            return open(path, "x", encoding="utf-8")
        except FileExistsError:
            n += 1


def run(log_path: str, python: str, script: str, seed: str, cwd: str) -> int:
    with _fresh(log_path) as log:
        log.write(f"plant_launch: started seed {seed} script {script}\n")
        log.flush()
        for phase in PHASES:
            argv = [python, "-u", script, phase[0], "--seed", str(seed), *phase[1:]]
            log.write(f"plant_launch: phase {' '.join(phase)}\n")
            log.flush()
            try:
                rc = subprocess.run(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
            except OSError as exc:
                log.write(f"plant_launch: phase {' '.join(phase)} could not start: {exc}\n")
                rc = -1
            log.write(f"plant_launch: phase {' '.join(phase)} rc={rc}\n")
            log.flush()
            if rc != 0:
                log.write(f"plant_launch: STOPPED at {' '.join(phase)} (rc={rc}); no later phase ran\n")
                return rc
        log.write("plant_launch: DONE, all three phases rc=0\n")
    return 0


if __name__ == "__main__":
    sys.exit(run(*sys.argv[1:6]))
