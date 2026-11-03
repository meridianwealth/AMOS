"""I06 HC-PLANT-LEAK — a harness that runs the creation loop's judge in a
sandbox must move EVERY path the loop binds, not the two it remembers.

THE GAP, NAMED BEFORE THE BUILD (R3). The planted harnesses redirect
``lb.POOL`` and ``lb.STATE`` and run the loop's judge against a scratch pool.
The loop binds a dozen more module-level paths FROM ``STATE`` at import —
the progress ledger, the passes and failures, the dials, the live regime-lag
file — and those stayed live: a planted `judge_survivor` rewrote the real
`data/loop_state/bg_regime_lag_live.json`, non-atomically, on every call
(fault log CL-85, ledger addendum 496). Three scripts carry the same two
lines: `scripts/plant_strategies.py`, `scripts/plant_buckets.py` and the
weekly counterfactual `scripts/counterfactual_cost_rejudge.py`, which
redirected only the pool.

WHAT THIS DOES. `redirect_loop_paths` rebinds every module-level attribute of
the loop module whose value is a path under the estate's data folder to the
same relative path under the scratch folder — derived from the module's own
namespace, so a path the loop binds tomorrow is moved tomorrow. It returns
what it moved, so a harness can print or assert it, and `live_paths_left`
answers whether anything under the data folder is still bound, which is the
property a planted run must hold before it writes a verdict.

Build-order ruling R-15: the leak is fixed on the harness side; the loop is
not edited to accommodate its sandbox.

I49 (2026-10-05, research/R-I49-harness-crash.md): the redirect moved every
path but created none of their folders, so the loop's first write under the
scratch raised — the weekly run of seed 20261004 judged nothing. Each
redirected path now has its folder made. The scratch is HERMETIC: the layout
is mirrored, no live file is copied, so a learned store (the regime dials)
starts empty and is measured on the planted series the way the loop measures
it on a fresh estate.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Tuple

#: The module attribute holding each moved attribute's FIRST binding (CL-464).
#: Dunder-named, so `redirect_loop_paths` and `live_paths_left` skip it.
ORIGINS_ATTR = "__loop_sandbox_origins__"


def _as_path(value) -> Path | None:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and (os.sep in value or "/" in value):
        try:
            return Path(value)
        except (TypeError, ValueError):
            return None
    return None


def _under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def redirect_loop_paths(module, scratch, data_root=None
                        ) -> Dict[str, Tuple[str, str]]:
    """Rebind every module-level path under ``data_root`` (default: the
    module's ``REPO / "data"``) to ``scratch / <relative path>``. Returns
    {attribute: (before, after)}. A string stays a string; a Path a Path."""
    scratch = Path(scratch)
    if data_root is None:
        repo = getattr(module, "REPO", None)
        if repo is None:
            raise ValueError("the loop module names no REPO and no data_root was given")
        data_root = Path(repo) / "data"
    data_root = Path(data_root)
    # CL-464 (F22, 2026-11-03): a SECOND call in one process used to find
    # every path the first call moved already OUTSIDE the data folder, move
    # none of them, and leave them in the FIRST scratch — so the second run's
    # loop wrote into the first run's scratch (measured: the F22 gate's three
    # plant worlds wrote `bg_regime_lag_live.json` into its honest world's
    # scratch; `scripts/mc_f02_gates.py` judges several seeds in one process).
    # The first binding of each moved attribute is kept on the module, and a
    # later call redirects from it, so every call moves every path the loop
    # binds into ITS scratch. A harness's own assignment after the call still
    # wins, exactly as before.
    origins: Dict[str, object] = vars(module).setdefault(ORIGINS_ATTR, {})
    moved: Dict[str, Tuple[str, str]] = {}
    for name, current in list(vars(module).items()):
        if name.startswith("__"):
            continue
        # the CURRENT binding when it is itself under the data folder (a
        # first call, or a caller that re-pointed it there), else the first
        # binding this module recorded
        now = _as_path(current)
        value = current if now is not None and _under(now, data_root) else origins.get(name, current)
        path = _as_path(value)
        if path is None or not _under(path, data_root):
            continue
        origins.setdefault(name, value)
        rel = path.resolve().relative_to(data_root.resolve())
        target = scratch / rel
        # I49 (2026-10-05): the scratch mirrors the data folder's LAYOUT, never
        # its contents. Without the folder, the loop's first write into it
        # raised: seed 20261004 lost 192 of 192 cells to FileNotFoundError on
        # `loop_state/bg_regime_dials.json`. A path with no suffix is taken
        # for a folder and made itself (an empty extra folder in a scratch
        # is harmless); any other gets its parent.
        (target if not target.suffix else target.parent).mkdir(parents=True, exist_ok=True)
        setattr(module, name, target if isinstance(value, Path) else str(target))
        moved[name] = (str(current), str(target))
    return moved


def live_paths_left(module, data_root) -> List[str]:
    """Module-level attributes still bound under ``data_root``."""
    data_root = Path(data_root)
    return sorted(name for name, value in vars(module).items()
                  if not name.startswith("__")
                  and (p := _as_path(value)) is not None and _under(p, data_root))
