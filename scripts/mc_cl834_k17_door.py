r"""Replay gate for F27 / CL-834 — the fault door refuses K17 on a row the protocol reference does not name.

PRE-REGISTERED in research/R-CL834-k17-at-the-door.md, section "Simulation", before this script was run.
A replay of git history, not a Monte Carlo: no randomness, so no seed (R24 says so).

Every line that ever ADDED `"CL-n": "K17"` to `adaptive_apex/health/benchmark.py` FAULT_CLASS (git log -p up to
the pinned commit) is put to the door's K17 check (`protocol_class.k17_admitted`, which `fault_intake.check_k17_issued` calls) against the reference's
mapping as it stands now:

  N1  the 9 additions the reference does not name (CL-305, 615, 616, 620, 621, 717, 749, 825, 826; every one later
      reclassed by hand) are refused: 9 of 9
  N2  the 5 additions it names (CL-44, 58, 89, 97, 191) are admitted: 5 of 5
  N3  every row FAULT_CLASS holds as K17 now is admitted

Plants, each through the same judge, must read RED:
  --plant none   the door before this build (any K17 admitted); must break N1
  --plant all    every K17 refused; must break N2 and N3

LIMIT: the reference is read as it stands now; on the day of an addition it may have named fewer rows
(CL-191 joined it the day it was classed).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import protocol_class as PC         # noqa: E402  (the door's own reader, HC-39d)

R24 = {
    "red": ["--plant none: any K17 admitted; must break N1", "--plant all: every K17 refused; must break N2, N3"],
    "green": ["N1 9 of 9 unnamed K17 additions refused", "N2 5 of 5 named additions admitted",
              "N3 every current K17 row admitted"],
    "same_path": "protocol_class.k17_admitted (the door's check) over every historical K17 addition, the reference as it is now",
    "seeds": {"fixed": "none: a deterministic replay of git history up to PIN", "fresh": "not applicable"},
}

PIN = "07956b4a"                 # the history replayed ends here (pre-registered)
UNNAMED = {"CL-305", "CL-615", "CL-616", "CL-620", "CL-621", "CL-717", "CL-749", "CL-825", "CL-826"}
NAMED = {"CL-44", "CL-58", "CL-89", "CL-97", "CL-191"}
ADD = re.compile(r'^\+\s*"(CL-\d+)":\s*"K17"')


def additions(pin=PIN):
    out = subprocess.run(["git", "-C", str(REPO), "log", pin, "--format=@@%h", "-p", "--",
                          "adaptive_apex/health/benchmark.py"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    return sorted({m.group(1) for m in (ADD.match(line) for line in out.splitlines()) if m},
                  key=lambda c: int(c[3:]))


def admitted(cl_id, plant):
    if plant == "none":
        return True
    if plant == "all":
        return False
    return PC.k17_admitted("K17", cl_id)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plant", choices=("none", "all"))
    ap.add_argument("--write", metavar="DATE")
    a = ap.parse_args(argv)
    from adaptive_apex.health import benchmark as bm
    adds = additions()
    refused = sorted((c for c in adds if not admitted(c, a.plant)), key=lambda c: int(c[3:]))
    now = sorted(k for k, v in bm.FAULT_CLASS.items() if v == "K17")
    out = {"plant": a.plant, "additions": adds,
           "N1_refused": sorted(UNNAMED & set(refused)), "N1": UNNAMED <= set(refused) and UNNAMED <= set(adds),
           "N2_admitted": sorted(NAMED - set(refused)), "N2": NAMED <= set(adds) and not (NAMED & set(refused)),
           "N3_refused_now": [c for c in now if not admitted(c, a.plant)],
           "other_refused": sorted(set(refused) - UNNAMED)}
    out["N3"] = not out["N3_refused_now"]
    green = out["N1"] and out["N2"] and out["N3"] and not out["other_refused"]
    out["verdict"] = "GREEN" if green else "RED"
    print(json.dumps(out, indent=1))
    if a.write:
        from adaptive_apex.governance import gate_report as GR       # a record is never overwritten (CL-232)
        GR.write_record(json.dumps(out, indent=1), Path("artifacts") / "mc_cl834_k17_door"
                        / f"mc_cl834_{a.write}{'_' + a.plant if a.plant else ''}.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
