"""MC gate for F139 / CL-1676, round 3 (R-CL1676-1 section 9, pre-registered at 549ec06f before this file).

The test's own gate: it runs the gate under test, `scripts/mc_cl1676_reproduce.py`, pinned at blob
c9e6fd6a1b613c0177fea20891c97c5804888c95, and refuses if that file is not at its pin. It passes only if every seed
passes and the registered seeds reproduce round 1's per-arm lines (section 5,
`research/data/R-CL1676/gate_2026-12-24.txt`) exactly.

    py -3.14 scripts/mc_cl1676_round3.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402

R24 = {
    "red": ["the gate under test off its pinned blob (refused)", "a registered seed not reproducing round 1"],
    "green": ["scripts/mc_cl1676_reproduce.py at blob c9e6fd6a, every seed PASS, round 1 reproduced"],
    "same_path": "scripts/mc_cl1676_reproduce.py main",
    "seeds": {"fixed": [1676, 1677, 1678, 1679, 1680], "fresh": "none (pre-registered list)"},
}
UNDER_TEST = "scripts/mc_cl1676_reproduce.py"
PIN = "c9e6fd6a1b613c0177fea20891c97c5804888c95"
ROUND1 = REPO / "research" / "data" / "R-CL1676" / "gate_2026-12-24.txt"
REGISTERED = (1676, 1677)


def _blob(path: str) -> str:
    r = subprocess.run(["git", "hash-object", path], cwd=str(REPO), capture_output=True, text=True,
                       env=git_env.scrubbed())
    return r.stdout.strip()


def main() -> int:
    got = _blob(UNDER_TEST)
    if got != PIN:
        print(f"REFUSED: {UNDER_TEST} is at blob {got}, the pin is {PIN}")
        return 2
    spec = importlib.util.spec_from_file_location("amos_mc_cl1676_reproduce_r3", REPO / UNDER_TEST)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    round1 = [l for l in ROUND1.read_text(encoding="utf-8").splitlines() if l.startswith("seed ")]
    fails = []
    for seed in R24["seeds"]["fixed"]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = mod.main(["--seed", str(seed)])
        out = buf.getvalue()
        print(out, end="")
        if rc != 0:
            fails.append(f"seed {seed}: the gate under test reads FAIL")
        if seed in REGISTERED:
            mine = [l for l in out.splitlines() if l.startswith(f"seed {seed} ")]
            want = [l for l in round1 if l.startswith(f"seed {seed} ")]
            if mine != want:
                fails.append(f"seed {seed}: does not reproduce round 1")
    print(f"gate under test {UNDER_TEST} at blob {got} (pin {PIN})")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
