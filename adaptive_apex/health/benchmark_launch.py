"""The fault-class benchmark's own runner, started DETACHED by `benchmark_cadence.launch` (F20 / CL-1214).

WHY A RUNNER. CL-1175 measured that a DETACHED_PROCESS child writes nothing to a handle its launcher
redirects (research/R-CL1175-plant-harness-silent.md), so the weekly plant run's logs were 0 bytes for three
weeks while it died at import. This runner opens the log ITSELF by exclusive create, says it started, runs the
benchmark as an ordinary child with its output into that log, and writes the exit code and the end. A run that
dies, at import or on the copy, says so in its own words, and `HC.benchmark.age` names the log's last line.

STDLIB ONLY, and run BY PATH: it must not depend on the package importing, because the package not importing
is one of the things it has to report.

    python benchmark_launch.py LOG PYTHON SCRIPT JOBS CWD
"""
from __future__ import annotations

import subprocess
import sys


def _fresh(log_path: str):
    """Exclusive create; a second launch the same day writes run_<day>.log.1, .2, ... and loses nothing."""
    n = 0
    while True:
        path = log_path if n == 0 else f"{log_path}.{n}"
        try:
            return open(path, "x", encoding="utf-8")
        except FileExistsError:
            n += 1


def run(log_path: str, python: str, script: str, jobs: str, cwd: str) -> int:
    with _fresh(log_path) as log:
        log.write(f"benchmark_launch: started script {script} jobs {jobs}\n")
        log.flush()
        argv = [python, "-u", script, "--jobs", str(jobs)]
        try:
            rc = subprocess.run(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
        except OSError as exc:
            log.write(f"benchmark_launch: could not start: {exc}\n")
            rc = -1
        log.write(f"benchmark_launch: END rc={rc}\n")
        log.flush()
    return rc


if __name__ == "__main__":
    sys.exit(run(*sys.argv[1:6]))
