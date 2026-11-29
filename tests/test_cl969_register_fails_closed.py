"""CL-969 (F199, session A1, 2026-11-29): a STALE family fix register fails CLOSED at run time.

The register `config/family_fixes.json` is derived from git and committed, because the standing
loops run from a release export with no `.git` (CL-244). It always trails the grid commit it
records by at least one commit (a fix's time is that commit's own committer time), and nothing
but a test held it current. A family whose grid was CHANGED after the register was derived kept
its OLDER fix date, so a point-in-time replay counted the bars between the two fixes as UNSEEN
although the family was designed with them visible: the label failed OPEN.

The mechanism: the register carries each family's `value_digest` (the digest of the grid value
the fix date belongs to), and `adaptive_apex.research.family_fixes.load` re-reads the value from
the shipped source files, with no git, and drops any family whose value no longer matches into
the register's `stale` block. `last_fix` then reads None and the replay reads FIX_UNKNOWN.

The sources this guard reads are named here so the focused selector (`test_select.direct`)
picks this file whenever one of them changes: scripts/run_specifications.py,
adaptive_apex/research/rule_library.py, adaptive_apex/research/shape_family_map.py,
config/family_fixes.json, tools/family_fixes.py.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from adaptive_apex.research import family_fixes as ff

REPO = Path(__file__).resolve().parents[1]
SOURCES = ("scripts/run_specifications.py", "adaptive_apex/research/rule_library.py",
           "adaptive_apex/research/shape_family_map.py", "config/family_fixes.json")
OLD = '"ma_cross": ([{"N": n} for n in (50, 100, 150, 200, 250)]'
NEW = '"ma_cross": ([{"N": n} for n in (50, 100, 150, 200, 250, 300)]'


def _mirror(tmp_path: Path) -> Path:
    for rel in SOURCES:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dst)
    return tmp_path


def _plant_grid_change(root: Path) -> None:
    p = root / "scripts" / "run_specifications.py"
    src = p.read_text(encoding="utf-8")
    assert src.count(OLD) == 1, "the plant's anchor moved: re-point OLD at ma_cross's grid"
    p.write_text(src.replace(OLD, NEW), encoding="utf-8")


def test_plant_a_grid_changed_after_the_register_reads_no_fix(tmp_path):
    """RED plant: ma_cross's grid changes and the register is NOT re-derived. The register's
    date is the OLD fix; reading it would call seen bars unseen, so the family must read no fix."""
    root = _mirror(tmp_path)
    _plant_grid_change(root)
    reg = ff.load(root)
    assert ff.last_fix("ma_cross", register=reg) is None
    assert "ma_cross" in reg.get("stale", {})
    assert "value" in reg["stale"]["ma_cross"]


def test_twin_the_unchanged_sources_read_the_register_date(tmp_path):
    """GREEN twin: the same mirror, nothing changed: the register's date is read as committed."""
    root = _mirror(tmp_path)
    reg = ff.load(root)
    committed = json.loads((REPO / "config/family_fixes.json").read_text(encoding="utf-8"))
    lf = ff.last_fix("ma_cross", register=reg)
    assert lf is not None
    assert lf.fixed_on == committed["families"]["ma_cross"]["fixed_on"][:10]
    assert not reg.get("stale")


def test_plant_a_changed_map_version_fails_a_spawned_family_closed(tmp_path):
    """A spawned family counts the map's fix (`uses_map`). A map version the register does not
    carry used to be DROPPED from the max, so the older grid date decided: open, not closed."""
    root = _mirror(tmp_path)
    p = root / "adaptive_apex" / "research" / "shape_family_map.py"
    src = p.read_text(encoding="utf-8")
    cur = json.loads((REPO / "config/family_fixes.json").read_text(encoding="utf-8"))["map_version"]["value"]
    line = f'MAP_VERSION = "{cur}"'
    assert src.count(line) == 1, "the plant's anchor moved: re-point it at MAP_VERSION"
    p.write_text(src.replace(line, 'MAP_VERSION = "shape-family-map-planted"'), encoding="utf-8")
    reg = ff.load(root)
    assert ff.last_fix("ma_cross", register=reg, uses_map=True) is None
    assert ff.last_fix("ma_cross", register=reg, uses_map=False) is not None
    assert "map_version" in reg.get("stale", {})


def test_a_register_without_value_digests_fails_closed(tmp_path):
    """A register written before the digests existed cannot be verified, so it is not trusted."""
    root = _mirror(tmp_path)
    p = root / "config" / "family_fixes.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    for e in doc["families"].values():
        e.pop("value_digest", None)
    p.write_text(json.dumps(doc), encoding="utf-8")
    reg = ff.load(root)
    assert ff.last_fix("ma_cross", register=reg) is None
    assert set(reg["stale"]) >= set(doc["families"])


def test_the_replay_label_reads_fix_unknown_on_the_planted_register(tmp_path):
    """End to end on the label the replay writes (`admissibility_r1`)."""
    from adaptive_apex.research.holdout_reservation import Reservation
    from adaptive_apex.research.pit_replay import FIX_UNKNOWN, admissibility_r1
    root = _mirror(tmp_path)
    _plant_grid_change(root)
    reg = ff.load(root)
    res = Reservation(instrument="X", bar_size="1d", series_end="2026-11-28", total_bars=400,
                      boundary_index=300, boundary_date="2026-07-01", reserved_on="2026-07-01",
                      basis="test")
    adm = admissibility_r1(res, last_fix=ff.last_fix("ma_cross", register=reg),
                           window_dates=["2026-11-27", "2026-11-28"], first_look_on=None)
    assert adm.state == FIX_UNKNOWN


def test_check_reads_a_digest_drift_as_stale(tmp_path, monkeypatch):
    """The committing side: `tools/family_fixes.py check` compares the digests too, so a register
    whose dates match git but whose values do not is reported, not passed."""
    import tools.family_fixes as tf
    doc = tf.derive(REPO)
    fam = next(iter(doc["families"]))
    doc["families"][fam]["value_digest"] = "0" * 16
    assert any(line.startswith(f"{fam}:") for line in tf.compare(doc, tf.derive(REPO)))


def test_the_focused_selector_picks_this_guard_for_every_source():
    """The gap's second half: 016c6e5f changed rule_library and its focused set held no F199
    test. Each source the register is derived from now selects this file."""
    from adaptive_apex.governance import test_select as TS
    idx = TS.index_for(str(REPO))
    for rel in ("scripts/run_specifications.py", "adaptive_apex/research/rule_library.py",
                "adaptive_apex/research/shape_family_map.py", "tools/family_fixes.py"):
        assert "tests/test_cl969_register_fails_closed.py" in TS.direct([rel], idx), rel


@pytest.mark.parametrize("rel", SOURCES)
def test_each_source_exists(rel):
    assert (REPO / rel).is_file()
