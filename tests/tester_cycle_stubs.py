"""F214 / CL-831: ONE stub set for the tester cycle's stations, `scripts/loop_tester.py`
`one_cycle`, shared by every test that drives the cycle.

THE GAP (research/R-CL831-cycle-station-stubs.md). `one_cycle` takes no root: every station
in it is rooted at the module's `REPO` by design. Each test that drove the cycle replaced
the stations BY HAND, in its own copy of the list. A station added to the cycle was then
reached, live, by every such test. It stayed green in any tree without that station's input
stores (every worktree) and went red later, in another session's close run, as ENV with no
owner. CL-04's `regime_sizing_shadow` did exactly that to F122 and F114.

WHAT THIS GIVES.
- `STATIONS` is the one table: each name `one_cycle` times, and the (module, attribute) that
  station reaches.
- `INERT` lists what the cycle reaches that is not a timed station.
- `stub_cycle(monkeypatch, make=...)` replaces all of them. A test changes one station's
  behaviour by its name through `make`, never by a copy of the list.
- `tests/test_cl831_cycle_stations_stubbed.py` holds this table to the cycle's own source:
  - every `_timed(timing|_TAIL, "NAME")` in `one_cycle` must be a key here;
  - every import in its body must be a target here;
  - a test that drives `one_cycle` without this helper is named.

  It also drives the cycle, under this helper, over a planted root where the real shadow
  WOULD write, and asserts that nothing under it changed.
"""
from __future__ import annotations

import importlib
import sys
import types
from typing import Callable, Dict, Optional, Tuple

#: Each station `one_cycle` times, by its `_timed` name -> the (module, attribute) it reaches.
#: `receipt_events` is a top-level module the cycle imports whole; it is replaced in
#: `sys.modules`.
STATIONS: Dict[str, Tuple[str, str]] = {
    "intake_sweep": ("scripts.loop_tester", "intake_sweep"),
    "bar_refresh": ("adaptive_apex.testing.bar_refresh", "refresh_due"),
    # F14 / CL-1217 V2c: the broker cross-check reads Kraken over the network; a cycle test never does
    "witness_cross": ("adaptive_apex.data_vendors.witness_cross", "run"),
    "forward_learning": ("scripts.loop_tester", "forward_learning"),
    "lesson_resolution": ("adaptive_apex.testing.lesson_resolution", "append_resolutions"),
    "proxy_fidelity": ("scripts.measure_proxy_fidelity", "measure_registry"),
    "holder_restatement": ("adaptive_apex.testing.holder_restatement", "measure"),
    "regime_sizing_shadow": ("adaptive_apex.testing.regime_sizing_shadow", "measure"),
    "receipt_events": ("receipt_events", "run"),
    "l_render": ("adaptive_apex.reporting.l_emitter", "render_l"),
}

#: What the cycle reaches that is NOT a timed station: replaced with a no-op, always.
INERT: Dict[str, Tuple[str, str]] = {
    "lineage_probe": ("adaptive_apex.health.lineage_probe", "record_cycle"),
    "stamp_cycle": ("scripts.loop_tester", "_stamp_cycle"),
}

#: The stations run as subprocesses, by `run_stations` (one `_timed` each inside it).
SUBPROCESS_STATIONS = ("t0_parity_run.py", "t1_paper_run.py", "t2_live_run.py")

_NONE_RETURNING = {"receipt_events", "l_render"}


def _default(name: str) -> Callable:
    ret = None if name in _NONE_RETURNING else {}
    return lambda *a, **k: ret


def stub_cycle(monkeypatch, make: Optional[Callable[[str], Callable]] = None,
               progress: Optional[Callable] = None, run=None):
    """Replace every station `one_cycle` reaches. Returns the `scripts.loop_tester` module.

    `make(name)` returns the replacement for station `name`, or None for the default
    (returns `{}`, or `None` for `receipt_events` and `l_render`). `progress` receives the
    cycle's row (default: dropped). With `run`, `subprocess.run` is replaced by it and the
    freeze board reads not-frozen, so `run_stations` runs over fake scripts. Without it,
    `run_stations` itself returns rc 0 for the three stations.
    """
    lt = importlib.import_module("scripts.loop_tester")
    for name, (mod, attr) in STATIONS.items():
        fn = (make(name) if make else None) or _default(name)
        if mod == "receipt_events":
            fake = types.ModuleType("receipt_events")
            fake.run = fn
            monkeypatch.setitem(sys.modules, "receipt_events", fake)
        else:
            monkeypatch.setattr(importlib.import_module(mod), attr, fn)
    for mod, attr in INERT.values():
        monkeypatch.setattr(importlib.import_module(mod), attr, lambda *a, **k: None)
    monkeypatch.setattr(lt, "_progress", progress or (lambda row: None))
    if run is not None:
        monkeypatch.setattr(lt.subprocess, "run", run)
        import adaptive_apex.health.freeze_board as fb
        monkeypatch.setattr(fb, "frozen", lambda *a, **k: (False, ""))
    else:
        monkeypatch.setattr(lt, "run_stations", lambda on: {
            s: {"rc": 0, "tail": ""} for s in SUBPROCESS_STATIONS})
    monkeypatch.setattr(lt, "_TAIL", {})
    return lt
