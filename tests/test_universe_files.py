"""R-CL244-5 (ledger addenda 717 / 783 / 786): the two MACHINE-WRITTEN universe
files live under `data/prospecting/`, never `config/`, and every reader
merges them through ONE owner, `adaptive_apex/prospecting/universe_files.py`.

PLANT: a stale legacy copy under `config/` that differs from the live file
under `data/` must never be what a reader gets. TWIN: the live file is.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.prospecting import universe_files as UF   # noqa: E402


def _root(tmp_path, *, hand=None, synced=None, discovered=None, legacy_synced=None):
    (tmp_path / "config").mkdir()
    (tmp_path / "data" / "prospecting").mkdir(parents=True)
    if hand is not None:
        (tmp_path / "config" / UF.HAND).write_text(yaml.safe_dump(hand), encoding="utf-8")
    if synced is not None:
        UF.machine_path(UF.SYNCED, tmp_path).write_text(yaml.safe_dump(synced), encoding="utf-8")
    if discovered is not None:
        UF.machine_path(UF.DISCOVERED, tmp_path).write_text(yaml.safe_dump(discovered), encoding="utf-8")
    if legacy_synced is not None:
        UF.legacy_path(UF.SYNCED, tmp_path).write_text(yaml.safe_dump(legacy_synced), encoding="utf-8")
    return tmp_path


def test_the_machine_files_live_under_data_prospecting_and_the_hand_file_under_config(tmp_path):
    assert UF.machine_path(UF.SYNCED, tmp_path) == tmp_path / "data" / "prospecting" / "instrument_universe_synced.yaml"
    assert UF.machine_path(UF.DISCOVERED, tmp_path) == tmp_path / "data" / "prospecting" / "instrument_universe_discovered.yaml"
    assert UF.hand_path(tmp_path) == tmp_path / "config" / "instrument_universe.yaml"
    with pytest.raises(ValueError):
        UF.machine_path("instrument_universe.yaml", tmp_path)       # the hand file is not a machine file


def test_load_universe_merges_hand_over_synced_over_discovered(tmp_path):
    root = _root(tmp_path,
                 hand={"crypto": [{"symbol": "BTC-USD", "route": "hand"}]},
                 synced={"crypto": [{"symbol": "BTC-USD", "route": "synced"}, {"symbol": "ETH-USD", "route": "synced"}]},
                 discovered={"crypto": [{"symbol": "ETH-USD", "route": "discovered"}, {"symbol": "SOL-USD", "route": "discovered"}]})
    uni = UF.load_universe(root)
    by = {e["symbol"]: e["route"] for e in uni["crypto"]}
    assert by == {"BTC-USD": "hand", "ETH-USD": "synced", "SOL-USD": "discovered"}


def test_a_missing_machine_file_merges_nothing_and_a_missing_hand_file_raises(tmp_path):
    root = _root(tmp_path, hand={"crypto": [{"symbol": "BTC-USD"}]})
    assert UF.load_universe(root) == {"crypto": [{"symbol": "BTC-USD"}]}
    bare = tmp_path / "bare"
    (bare / "config").mkdir(parents=True)
    with pytest.raises(FileNotFoundError):
        UF.load_universe(bare)


def test_plant_a_stale_legacy_config_copy_is_never_read_and_the_twin_live_file_is(tmp_path):
    root = _root(tmp_path,
                 hand={"crypto": [{"symbol": "BTC-USD"}]},
                 synced={"crypto": [{"symbol": "LIVE-USD"}]},
                 legacy_synced={"crypto": [{"symbol": "STALE-USD"}]})
    syms = {e["symbol"] for e in UF.load_universe(root)["crypto"]}
    assert "STALE-USD" not in syms and "LIVE-USD" in syms


def test_migrate_seeds_the_new_location_once_from_the_legacy_copy_and_never_deletes(tmp_path):
    root = _root(tmp_path, hand={}, legacy_synced={"crypto": [{"symbol": "SEED-USD"}]})
    first = UF.migrate(root)
    assert first == {UF.SYNCED: "seeded", UF.DISCOVERED: "absent"}
    assert UF.legacy_path(UF.SYNCED, root).exists()                      # never deleted here
    assert yaml.safe_load(UF.machine_path(UF.SYNCED, root).read_text(encoding="utf-8")) == {"crypto": [{"symbol": "SEED-USD"}]}
    # a later legacy edit is NOT read again: the new location is the record now
    UF.legacy_path(UF.SYNCED, root).write_text(yaml.safe_dump({"crypto": [{"symbol": "LATER-USD"}]}), encoding="utf-8")
    second = UF.migrate(root)
    assert second == {UF.SYNCED: "present", UF.DISCOVERED: "absent"}
    assert {e["symbol"] for e in UF.load_universe(root)["crypto"]} == {"SEED-USD"}


def test_the_readers_in_this_tree_go_through_the_owner():
    """No tracked reader builds a `config/` path to a machine-written file
    any more: the loop, the tester's holds, the counterfactual, the monitors,
    the gates and the replays all ask `universe_files`."""
    import re
    bad = []
    pat = re.compile(r'''["']config["']\s*/\s*["']instrument_universe_(?:synced|discovered)|config/instrument_universe_(?:synced|discovered)\.yaml|["']config["'],\s*["']instrument_universe_(?:synced|discovered)''')
    for folder in ("adaptive_apex", "scripts", "tools"):
        for p in (HERE / folder).rglob("*.py"):
            for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                s = line.strip()
                if s.startswith("#") or "~~config/~~" in s or s.startswith("`config/"):
                    continue
                if pat.search(line):
                    bad.append(f"{p.relative_to(HERE).as_posix()}:{n}")
    assert not bad, bad
