"""R-CL1443-1 round 2, gate 4: gate 3 (`scripts/mc_r_cl1443_2_persistent_queue.py`, c4264524, unchanged and run
as is) in TWO worlds whose cap ranges were calibrated on the OFF arm alone to the live queue's deferral:
W15 (cap 15-39) and W16 (cap 16-40).

Pre-registration: research/R-CL1443-1-stamp-weight-reader.md section 16.1, committed at f8f12391 (over 72331a09).
Prints only; writes nothing.

    py -3.14 scripts/mc_r_cl1443_2b_persistent_queue.py

R24 = {"gate": "mc_r_cl1443_2b_persistent_queue", "plants": ["P-GATE"], "healthy": ["O2r", "O2p"],
       "seeds": [1443, 20261218, 7], "worlds": ["W15", "W16"], "criteria": ["F", "a", "b", "c", "d"]}
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path

_G = Path(__file__).resolve().with_name("mc_r_cl1443_2_persistent_queue.py")


def _load():
    spec = importlib.util.spec_from_file_location("mc_r_cl1443_2_persistent_queue", _G)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    outcomes = {}
    for name, (lo, hi) in (("W15", (15, 39)), ("W16", (16, 40))):
        g = _load()
        g.CAP_LO, g.CAP_HI = lo, hi
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            g.main()
        text = buf.getvalue()
        print(f"===== {name} (cap {lo}-{hi}) =====")
        print(text, end="")
        outcomes[name] = [ln for ln in text.splitlines() if ln.startswith("OUTCOME:")][-1]
    same = len(set(outcomes.values())) == 1
    print("OUTCOMES:", outcomes)
    print("OUTCOME OF RECORD:", outcomes["W15"].split(": ", 1)[1] if same
          else "VOID (the two calibrated worlds disagree)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
