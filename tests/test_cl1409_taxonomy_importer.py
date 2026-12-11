"""F327 / CL-1409 part 1: the dual versioned taxonomy gets a recorded history (P-R20, C-G19).

`taxonomy.record_version` appends a version when a cut differs from the last one (a patch added, removed,
or MOVED by its set of bloc-mates, never by bloc label), and `strongest_link` records the largest measured
tail link beside the cut, so a linkage above every link reads as that, not as independent patches.
Plants RED on HEAD 018ab6d4 (no record_version, drift, history or strongest_link):
  P1 the first cut is version 1, every patch added, the strongest link and the vacuity flag recorded
  P2 a patch whose bloc-mates change is recorded as moved, and the history keeps both versions
  P3 a cut equal to the last appends nothing
Twin: the same membership under renumbered bloc labels is not drift.
"""
from __future__ import annotations

import json

from adaptive_apex.prospecting import taxonomy as TX


def _snap(cluster_of, version="tx-a", on="2026-12-11", linkage=0.85):
    return TX.TaxonomySnapshot(version=version, taken_on=on, linkage=linkage,
                               cluster_of=cluster_of, basis="planted")


def test_plant_p1_first_cut_is_version_one_with_its_strongest_link(tmp_path):
    h = tmp_path / "taxonomy_history.jsonl"
    row = TX.record_version(_snap({"a": "bloc-0", "b": "bloc-1"}), h, strongest=(0.787, 1, 1))
    assert row["version"] == 1 and row["drift"]["added"] == ["a", "b"]
    assert row["strongest_link"] == 0.787 and row["linkage_above_every_link"] is True
    assert row["bloc_count"] == 2
    assert [r["version"] for r in TX.history(h)] == [1]


def test_plant_p2_a_moved_patch_is_recorded_and_history_kept(tmp_path):
    h = tmp_path / "taxonomy_history.jsonl"
    TX.record_version(_snap({"a": "bloc-0", "b": "bloc-0", "c": "bloc-1"}), h, strongest=(0.9, 3, 3))
    row = TX.record_version(_snap({"a": "bloc-0", "b": "bloc-1", "c": "bloc-1"}, "tx-b"), h,
                            strongest=(0.9, 3, 3))
    assert row["version"] == 2 and row["drift"]["moved"] == ["a", "b", "c"]
    first = json.loads(h.read_text(encoding="utf-8").splitlines()[0])
    assert first["cluster_of"] == {"a": "bloc-0", "b": "bloc-0", "c": "bloc-1"}


def test_plant_p3_an_unchanged_cut_appends_nothing(tmp_path):
    h = tmp_path / "taxonomy_history.jsonl"
    TX.record_version(_snap({"a": "bloc-0", "b": "bloc-1"}), h, strongest=(0.5, 1, 1))
    assert TX.record_version(_snap({"a": "bloc-0", "b": "bloc-1"}, "tx-b"), h, strongest=(0.5, 1, 1)) is None
    assert len(TX.history(h)) == 1


def test_twin_renumbered_labels_are_not_drift():
    d = TX.drift({"a": "bloc-0", "b": "bloc-0", "c": "bloc-1"},
                 {"a": "bloc-1", "b": "bloc-1", "c": "bloc-0"})
    assert d == {"added": [], "removed": [], "moved": []}


def test_twin_strongest_link_reads_the_estimator():
    rets = {f"2026-01-{d:02d}": (0.01 if d % 2 else -0.01) for d in range(1, 29)}
    top, measured, total = TX.strongest_link({"a": rets, "b": dict(rets)})
    assert total == 1 and measured in (0, 1) and 0.0 <= top <= 1.0


def test_plant_p4_the_tick_records_a_taxonomy_version():
    """RED on 738b0c3b: no caller of the taxonomy anywhere on the tick's path (the row's part 1)."""
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    calls = {n.func.attr for n in ast.walk(ast.parse(src))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert {"cut_return_taxonomy", "record_version", "strongest_link"} <= calls
