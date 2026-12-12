"""Gate for R-CL1451-1 (F35 / CL-1451, session A2): does A' (each R-CL1007-1 gate reads the ledger at its own
pre-registration commit) reproduce both recorded runs, keep the defect's plant RED on today's ledger, refuse a
commit git cannot serve, and still kill the bare-cue mutant? Pre-registered in `research/R-CL1451-1-c3-pinned-ledger.md`
section 5 (commit dfa8a994) BEFORE this file existed. Prints to stdout; writes only into temporary directories.

    py -3.14 scripts/mc_r_cl1451_1_pinned.py
"""
from __future__ import annotations

import contextlib
import importlib
import io
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["K3: unpinned (today's ledger) both gates read C3 False (the defect, planted by the record itself)",
            "K4: a commit git cannot serve raises the harness error, never a criteria line"],
    "green": ["K1, K2: pinned, each gate reproduces its recorded criteria line", "K5: C3 True pinned"],
    "same_path": "each gate's own main(), its one ledger read served pinned or live",
    "seeds": {"fixed": [1451], "fresh": "none: nothing is sampled (declared, unused)"},
}
LEDGER = REPO / "MILESTONE_LEDGER.md"
CASES = (("scripts.mc_r_cl1007_1_cue_and_dispositions", "c6cbfdb1", "research/f35_runs/mc_r_cl1007_1_run.txt"),
         ("scripts.mc_r_cl1007_1_run2", "e29a4e73", "research/f35_runs/mc_r_cl1007_1_run2.txt"))


class PinnedLedgerUnavailable(RuntimeError):
    """git could not serve the pinned ledger: a harness error (exit 70), never a verdict."""


def pinned_ledger(commit: str) -> str:
    r = subprocess.run(["git", "show", f"{commit}:MILESTONE_LEDGER.md"], cwd=REPO, capture_output=True)
    if r.returncode != 0:
        raise PinnedLedgerUnavailable(f"git show {commit}:MILESTONE_LEDGER.md failed")
    return r.stdout.decode("utf-8")


def run_gate(mod: str, commit):
    """(rc, criteria line) of the gate, its ledger read served from `commit` (None = the live file)."""
    orig = pathlib.Path.read_text
    text = pinned_ledger(commit) if commit else None

    def rt(self, *a, **k):
        return text if (text is not None and self == LEDGER) else orig(self, *a, **k)
    pathlib.Path.read_text = rt
    try:
        g = importlib.reload(importlib.import_module(mod))
        if hasattr(g, "pinned_ledger"):      # built (R-CL1451-1 A'): serve the arm through the gate's own read
            g.pinned_ledger = (lambda: text) if text is not None else (lambda: orig(LEDGER, encoding="utf-8"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = g.main()
    finally:
        pathlib.Path.read_text = orig
    lines = [ln for ln in buf.getvalue().splitlines() if ln.startswith("C1 ")]
    return rc, (lines[-1] if lines else "")


def main() -> int:
    ok = {}
    pinned = {}
    for mod, commit, rec in CASES:
        rc, line = run_gate(mod, commit)
        want = [ln for ln in (REPO / rec).read_text(encoding="utf-8").splitlines() if ln.startswith("C1 ")][-1]
        pinned[mod] = (rc, line)
        print(f"{mod} pinned {commit}: rc {rc}\n  now      {line}\n  recorded {want}")
        ok["K1" if mod.endswith("dispositions") else "K2"] = (line == want and (rc == 0 or mod.endswith("dispositions")))
    live = {mod: run_gate(mod, None) for mod, _c, _r in CASES}
    for mod, (rc, line) in live.items():
        print(f"{mod} unpinned (live ledger): rc {rc}\n  now      {line}")
    ok["K3"] = all("C3 False" in line for _rc, line in live.values())
    try:
        pinned_ledger("0" * 40)
        ok["K4"] = False
        print("K4: an unservable commit was served (it must not be)")
    except PinnedLedgerUnavailable as e:
        ok["K4"] = True
        print(f"K4: refused as a harness error: {e}")
    ok["K5"] = all("C3 True" in line for _rc, line in pinned.values())
    print("  ".join(f"{k} {v}" for k, v in sorted(ok.items())))
    green = all(ok.values())
    print("GREEN: A' reproduces both records and keeps the plant RED" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
