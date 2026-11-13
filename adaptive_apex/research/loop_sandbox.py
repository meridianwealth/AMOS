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
from contextlib import contextmanager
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


#: F166 (CL-387, CL-389): the modules whose OWN constants name the stores the
#: creation gate (station 1) WRITES. `creation_gate` joins each to the root the
#: loop passes, which is the loop's working directory ("."), never `REPO`, so
#: `redirect_loop_paths` on the loop module cannot reach them. Inputs (config)
#: are never moved: only a constant naming a path under "data" is.
STATION_ONE_MODULES = ("adaptive_apex.research.data_gaps",
                       "adaptive_apex.research.creation_gate")


def _data_relative(value) -> "Path | None":
    """A module constant that is a RELATIVE path whose first part is "data"."""
    if not isinstance(value, str) or os.path.isabs(value):
        return None
    parts = Path(value).parts
    return Path(*parts[1:]) if len(parts) >= 2 and parts[0] == "data" else None


@contextmanager
def station_one_stores(scratch):
    """Move the creation gate's own stores into ``scratch`` (the stand-in for
    the data folder, as in `redirect_loop_paths`) for the duration, and drop
    its cached sweep context on entry and on exit.

    THE GAP, NAMED BEFORE THE BUILD (R3; F166, CL-387 and CL-389, research
    `research/R-F166-stage-sandbox.md`). A harness that redirects the loop
    module still drove `prepare_instrument` into the LIVE park store: station
    1 builds its ledger as ``os.path.join(root, data_gaps.PARK_STORE)`` with
    ``root="."``, and it caches the whole context per (run date, root) in
    ``creation_gate._CTX`` for the process, so a context built before the
    harness redirected anything was reused inside it. Which test wrote the
    park store then depended on which test ran first in that worker (CL-389:
    once in six full runs).

    WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. The moved constants are
    DERIVED from the modules' namespaces (every relative "data/..." string),
    so a store either module names tomorrow moves too; the gap-state write no
    row named moves with the park store; the context cache is cleared on exit
    as well, so a context bound to a scratch never reaches the next caller;
    and every binding is restored, because these modules are shared by the
    whole process (unlike a harness's private copy of the loop).

    Ruling R-15 holds: the loop is not edited. Yields {"module.NAME":
    (before, after)}."""
    import importlib
    scratch = Path(scratch)
    mods = [importlib.import_module(m) for m in STATION_ONE_MODULES]
    gate = mods[-1]
    saved: List[Tuple[object, str, object]] = []
    moved: Dict[str, Tuple[str, str]] = {}
    gate._CTX.clear()
    try:
        for m in mods:
            short = m.__name__.rsplit(".", 1)[-1]
            for name, value in list(vars(m).items()):
                if name.startswith("_") or not name.isupper():
                    continue
                rel = _data_relative(value)
                if rel is None:
                    continue
                target = scratch / rel
                (target if not target.suffix else target.parent).mkdir(parents=True, exist_ok=True)
                saved.append((m, name, value))
                setattr(m, name, str(target))
                moved[f"{short}.{name}"] = (value, str(target))
        yield moved
    finally:
        for m, name, value in reversed(saved):
            setattr(m, name, value)
        gate._CTX.clear()


def live_paths_left(module, data_root) -> List[str]:
    """Module-level attributes still bound under ``data_root``."""
    data_root = Path(data_root)
    return sorted(name for name, value in vars(module).items()
                  if not name.startswith("__")
                  and (p := _as_path(value)) is not None and _under(p, data_root))


# ------------------------------------------------------------------ dials
#
# F38 / CL-135 (session A2, 2026-11-13, research/R-CL135-rejudge-dial-race.md).
#
# THE GAP, NAMED BEFORE THE BUILD (R3). The loop's regime-lag dial is LEARNED:
# `_class_dial_measure` measures a class's dial once, on the series of the
# first cell of that class to reach the judge, and keeps it in
# `bg_regime_dials.json`. The loop is one process, so "first" is fixed by its
# sweep order. A harness that runs the judge in a POOL has no such order: in
# `scripts/counterfactual_cost_rejudge.py` every worker shares one scratch
# store and the dial is measured on whichever worker's cell arrives first,
# and in `scripts/mc_cost_wiring_proposal.py` each worker has its own store
# and measures its own. Either way, scheduling picks the instrument. The
# regime_lag door then reads that dial, so two identical runs can judge
# against different dials, and nothing records which instrument the dial was
# measured on.
#
# WHAT THIS DOES. The harness's parent measures every class dial its cells
# will need BEFORE the pool starts, with the loop's own statistic, on an
# instrument chosen by a rule that depends on no cost, no sample and no
# worker: the first instrument of that class, in sorted order, out of the set
# the caller passes, whose series the judge would accept. The parent writes the
# dials into the scratch store, and each worker CHECKS that its store holds
# exactly them (`install_class_dials`, which writes only for a per-worker
# store). Every dial carries its basis: the instrument, the interval, the bars,
# the transitions, the instruments passed over, and why each was passed over.
#
# Ruling R-15 still holds: the leak is fixed on the harness side, and the loop
# is not edited. The loop's own statistic is called through
# `loop_dial_statistic`, and `tests/test_cl135_dial_seed.py` pins it equal to
# the loop's `_class_dial_measure` on the same series.

#: The class the loop READS from a ruled file rather than measures
#: (`_class_dial_measure`: `if cls == "session"`, the 2026-08-28 dial in
#: `data/forward/regime_lag_dial.json`). Every worker reads the same file, so
#: no scheduling can choose it, and it is never seeded. "session@1h" and the
#: other intraday session keys ARE measured, and are seeded like any other.
FILE_READ_DIAL_CLASSES = ("session",)


def dial_class_key(instrument: str, interval: str) -> str:
    """The loop's own key for a cell's dial: `judge_survivor`'s two lines,
    `cls = "24-7" if .CC else "24-5" if .FOREX else "session"`, then
    `cls if interval == "1d" else f"{cls}@{interval}"`. A test reads the
    loop's source for both lines, so a change there fails here."""
    cls = "24-7" if instrument.endswith(".CC") else \
          "24-5" if instrument.endswith(".FOREX") else "session"
    return cls if interval == "1d" else f"{cls}@{interval}"


def loop_dial_statistic(series):
    """The loop's dial statistic on `series` [(ts, close), ...]: the median
    lag of the filtered regime labels behind the smoothed ones, over the
    WHOLE series the judge is handed, at the registered defaults. That is
    exactly `_class_dial_measure`'s measurement. Returns the measurement
    (`median_lag`, `transitions`, `unresolved`, ...). It raises whatever
    `measure_lag` raises."""
    from adaptive_apex.research.regime_lag import measure_lag
    from adaptive_apex.runtime.regime_estimator import filtered_labels, smoothed_labels
    window = [{"ts": d, "close": p} for d, p in series]
    return measure_lag(filtered_labels(window), smoothed_labels(window))


def measure_class_dials(cells, instruments, load_series, *, min_bars,
                        statistic=None) -> dict:
    """Measure, in ONE process and before any pool starts, the dial of every
    class key that `cells` [(instrument, effect, interval), ...] will ask the
    judge for, except the file-read class.

    For each key, the instruments of that class in `instruments` are walked in
    SORTED order, and the dial is measured on the first one that
    `load_series(instrument, interval)` serves with at least `min_bars` bars
    and with regime labels. Those are the two tests the harness applies before
    a cell can reach the judge. A load that raises, a short series and a
    statistic that raises each pass the instrument over, and the reason is
    recorded. The cells choose WHICH keys are needed; they never choose the
    instrument, so a different cost, sample or worker count measures every
    dial on the same series.

    Returns {"dials": {key: median_lag}, "basis": {key: {...}},
    "unseeded": {key: reason}}. A key in `unseeded` has no usable series of
    its class among `instruments`; the caller must refuse its cells rather
    than let a worker measure it (`dial_seeded`)."""
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    stat = statistic or loop_dial_statistic
    by_key: Dict[str, str] = {}
    for cell in cells:
        instrument, interval = cell[0], cell[2]
        key = dial_class_key(instrument, interval)
        if key not in FILE_READ_DIAL_CLASSES:
            by_key[key] = interval          # a key names exactly one interval
    dials: Dict[str, float] = {}
    basis: Dict[str, dict] = {}
    unseeded: Dict[str, str] = {}
    for key in sorted(by_key):
        interval = by_key[key]
        passed_over: List[Tuple[str, str]] = []
        for instrument in sorted(instruments):
            if dial_class_key(instrument, interval) != key:
                continue
            try:
                series = load_series(instrument, interval)
            except Exception as exc:                      # noqa: BLE001
                passed_over.append((instrument, f"load raised {type(exc).__name__}"))
                continue
            if not series or len(series) < min_bars:
                passed_over.append((instrument, f"{len(series or [])} bars < {min_bars}"))
                continue
            if not filtered_labels([{"ts": d, "close": p} for d, p in series]):
                passed_over.append((instrument, "no regime labels"))
                continue
            try:
                m = stat(series)
            except Exception as exc:                      # noqa: BLE001
                passed_over.append((instrument, f"statistic raised {type(exc).__name__}: "
                                                f"{str(exc)[:120]}"))
                continue
            dials[key] = m.median_lag
            basis[key] = {"instrument": instrument, "interval": interval,
                          "bars": len(series), "first_ts": str(series[0][0]),
                          "last_ts": str(series[-1][0]),
                          "median_lag": m.median_lag, "transitions": m.transitions,
                          "unresolved": m.unresolved,
                          "passed_over": passed_over[:50],
                          "passed_over_count": len(passed_over)}
            break
        else:
            unseeded[key] = (f"no instrument of class {key} served a usable series "
                             f"({len(passed_over)} passed over)")
    return {"dials": dials, "basis": basis, "unseeded": unseeded}


def dial_seeded(instrument: str, interval: str, dials) -> bool:
    """Whether a cell's dial is settled before the judge runs: its key was
    seeded, or the loop reads it from the ruled file. A cell for which this
    is False must not be judged, because the judge would measure the dial
    itself on that cell's series, and which cell gets there first is
    scheduling."""
    key = dial_class_key(instrument, interval)
    return key in FILE_READ_DIAL_CLASSES or key in dials


def scratch_path_for(module, attr: str, scratch, data_root=None) -> Path:
    """Where `redirect_loop_paths(module, scratch)` puts (or would put) the
    module attribute `attr`, computed from its FIRST binding, so the parent
    can write a worker's store without redirecting its own module."""
    if data_root is None:
        data_root = Path(getattr(module, "REPO")) / "data"
    origin = vars(module).get(ORIGINS_ATTR, {}).get(attr, getattr(module, attr))
    rel = Path(origin).resolve().relative_to(Path(data_root).resolve())
    return Path(scratch) / rel


def read_class_dials(path) -> Dict[str, float]:
    """The dial store at `path` as the loop reads it; {} when absent."""
    import json
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def install_class_dials(module, dials) -> dict:
    """Make the module's (already redirected) dial store hold exactly `dials`.
    When the store already holds them, as in the shared scratch store the
    parent wrote, nothing is written. A per-worker store is written once, in
    the loop's own format. Refuses a store still bound under the module's
    data folder: seeding the LIVE dials is never this function's act."""
    import json
    store = Path(getattr(module, "DIALS"))
    data_root = Path(getattr(module, "REPO")) / "data"
    if _under(store, data_root):
        raise ValueError(f"the dial store {store} is still under the live data folder; "
                         "redirect the loop's paths first")
    want = {str(k): v for k, v in dict(dials).items()}
    if read_class_dials(store) == want:
        return {"store": str(store), "wrote": False, "held": True}
    from adaptive_apex.runtime import durable_replace as _dr
    store.parent.mkdir(parents=True, exist_ok=True)
    _dr.write_text(store, json.dumps(want, indent=1), encoding="utf-8")
    return {"store": str(store), "wrote": True, "held": read_class_dials(store) == want}
