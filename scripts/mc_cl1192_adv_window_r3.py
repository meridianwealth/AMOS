"""R-CL1192-1's own gate for the second form re-run (F68 / CL-1192, session A2), pre-registered at the
commit before this one (research/R-CL1192-1-adv-window-and-currency.md section 12). Refuses unless the two
existing gates are at their pinned blobs, then runs mc_cl1192_adv_window_r2 unchanged (bars K1, K2).
Usage: py -3.14 scripts/mc_cl1192_adv_window_r3.py --seed N [--timelines 300]. No clock; seeded."""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

R24 = {"plants": ["P-all", "P-C0", "P-CC (as the pinned gate states them)"],
       "twin": "W20 in GBP, price not multiplied (the pinned gate's twin)",
       "red": ["every plant RED on its own invariant (the pinned gate's red list)"],
       "green": ["K1 and K2 as mc_cl1192_adv_window_r2 states them"],
       "same_path": "the pinned gates' simulation, unchanged",
       "seeds": {"fixed": [71192, 81192], "fresh": "passed as --seed, never run before"}}
PINS = {"mc_cl1192_adv_window.py": "38805941af97a159f501263c1759a38b9e848a49",
        "mc_cl1192_adv_window_r2.py": "4be85cd3805eadb7ca1c2268799b62a2c3a711f5"}


def _blob(path: str) -> str:
    return subprocess.run(["git", "hash-object", path], capture_output=True, text=True,
                          check=True).stdout.strip()


def main(argv=None) -> int:
    for name, pin in PINS.items():
        got = _blob(os.path.join(HERE, name))
        if got != pin:
            print(f"REFUSED: {name} is blob {got[:8]}, pinned {pin[:8]}")
            return 2
    import mc_cl1192_adv_window_r2 as r2
    return r2.main(argv)


if __name__ == "__main__":
    sys.exit(main())
