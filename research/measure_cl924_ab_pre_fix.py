"""F248 / CL-924: CL-918's gate run with the PRE-FIX `detect` (131a3e45), on
the same live panel as the re-score, so the two records differ only in the
detector. Read-only on the estate; writes only --out through the gate's own
writer.

    py -3.14 research/measure_cl924_ab_pre_fix.py --seed 918 --out artifacts/mc_cl924/ab_pre_fix_seed918.json
"""
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRE_FIX = "131a3e45"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))


def pre_fix_module():
    """The pre-fix module, compiled from git's bytes in memory (no file written)."""
    src = subprocess.run(
        ["git", "-C", str(REPO), "show",
         f"{PRE_FIX}:adaptive_apex/runtime/regime_events.py"],
        check=True, capture_output=True).stdout
    mod = types.ModuleType("regime_events_pre_fix")
    sys.modules[mod.__name__] = mod
    exec(compile(src, f"{PRE_FIX}:regime_events.py", "exec"), mod.__dict__)
    return mod


if __name__ == "__main__":
    old = pre_fix_module()
    import mc_cl918_evt013_noise as M
    M.EV.detect = old.detect
    sys.exit(M.main(sys.argv[1:]))
