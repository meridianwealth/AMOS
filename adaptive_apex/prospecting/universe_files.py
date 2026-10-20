"""Where the MACHINE-WRITTEN universe files live, and the one merge every
reader of the universe repeats. CL-244's release model, R-CL244-5 (ledger
addenda 717 / 783 / 786).

THE GAP, NAMED BEFORE THE BUILD (R3). Two files under `config/` are written
by machines, not by a person: `instrument_universe_synced.yaml` (the fabric,
through `scripts/run_prospecting.py` → `creation_universe_sync.write_synced`,
every tick) and `instrument_universe_discovered.yaml` (`catalogue_discovery
.write_discovered`, nightly). Seven readers merged them under the hand file
`config/instrument_universe.yaml`, each with its own copy of the three-way
merge and its own `config/` path. Under the release model `config/` is the
COMMIT's frozen copy: a release's loops would read a universe frozen at
export while the live one moved every tick, and the fabric would write into
the frozen copy. A machine-written file is a LIVE STORE and lives under
`data/` (the 2026-10-15 amendment, R-CL244-5).

WHAT THIS DOES.
* `machine_path(name, root)` is the ONE answer to where a machine-written
  universe file is: `<root>/data/prospecting/<name>` — beside the prospecting
  stores it is derived from, reached through the release's `data` junction.
* `hand_path(root)` is the operator's file, which stays under `config/` and is
  the commit's (a hand file IS configuration; it changes by a commit).
* `load_universe(root)` is the three-way merge every reader did by hand —
  hand file first, the synced file under it, discovery under both, the hand
  entry winning on any collision — in ONE place.
* `migrate(root)` seeds the new location ONCE from a legacy `config/` copy
  when the new file is absent and the legacy is present, and never reads the
  legacy again: the first run after the move does not start from an empty
  universe. It never deletes the legacy file; the commit that moves the files
  does.

WHAT IT DOES NOT DO. It writes neither file (the writers are unchanged and
take the path from here); it decides nothing about which instruments are in
the universe. `root` is threaded in: no reader guesses it from `__file__`.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Dict, Optional

SYNCED = "instrument_universe_synced.yaml"
DISCOVERED = "instrument_universe_discovered.yaml"
HAND = "instrument_universe.yaml"
MACHINE_NAMES = (SYNCED, DISCOVERED)
MACHINE_DIR = ("data", "prospecting")
LEGACY_DIR = ("config",)


def machine_path(name: str, root) -> Path:
    """`<root>/data/prospecting/<name>` for a machine-written universe file."""
    if name not in MACHINE_NAMES:
        raise ValueError(f"{name!r} is not a machine-written universe file "
                         f"(one of {MACHINE_NAMES}); the hand file is hand_path()")
    return Path(root).joinpath(*MACHINE_DIR, name)


def legacy_path(name: str, root) -> Path:
    """Where the file lived before 2026-10-17 — read by `migrate` only."""
    return Path(root).joinpath(*LEGACY_DIR, name)


def hand_path(root) -> Path:
    return Path(root).joinpath("config", HAND)


def migrate(root, *, names=MACHINE_NAMES) -> Dict[str, str]:
    """Seed each machine file's new location from its legacy copy, once:
    {name: "seeded" | "present" | "absent"}. Idempotent; never deletes."""
    out: Dict[str, str] = {}
    for name in names:
        new, old = machine_path(name, root), legacy_path(name, root)
        if new.exists():
            out[name] = "present"
        elif old.exists():
            new.parent.mkdir(parents=True, exist_ok=True)
            # F98 / CL-336: published whole. A `shutil.copyfile` killed
            # mid-copy left a torn file that `new.exists()` then reads as
            # "present" on every later run, so it was never re-seeded.
            from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
            _dr.write_bytes(new, old.read_bytes())
            out[name] = "seeded"
        else:
            out[name] = "absent"
    return out


def _load_yaml(path: Path) -> Optional[dict]:
    if not path.exists():
        return None
    import yaml
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_universe(root, *, with_synced: bool = True, with_discovered: bool = True) -> dict:
    """The merged universe: hand file, the synced file under it, discovery
    under both (hand wins on collision — `creation_universe_sync.
    merge_universes`' rule). A missing machine file merges nothing; a missing
    hand file raises, because the hand file is the one that must exist."""
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    hand = _load_yaml(hand_path(root))
    if hand is None:
        raise FileNotFoundError(f"{hand_path(root)}: the hand universe file is missing")
    uni = hand
    if with_synced:
        synced = _load_yaml(machine_path(SYNCED, root))
        if synced:
            uni = merge_universes(uni, synced)
    if with_discovered:
        discovered = _load_yaml(machine_path(DISCOVERED, root))
        if discovered:
            uni = merge_universes(uni, discovered)
    return uni


def universe_paths(root) -> Dict[str, str]:
    """For a report: every universe file by role and absolute path."""
    return {"hand": str(hand_path(root)),
            "synced": str(machine_path(SYNCED, root)),
            "discovered": str(machine_path(DISCOVERED, root))}
