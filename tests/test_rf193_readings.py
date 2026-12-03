"""R-F193-1 C' and R-F193-2 A' (F193 / CL-748; research/R-F193-readings-four-steps.md, gate
scripts/mc_rf193_readings_v2.py): H45's plant truth label reads the RATIFIED shape map, never a name or a
list, and names a family the map does not know; each H45 receipt states its window's age.

Plants (RED on the pre-build gate_measurement, bef6f39b) and their twins (GREEN on both)."""
from __future__ import annotations

import hashlib
import json
import os
import re

import pytest

from adaptive_apex.health import gate_measurement as GM
from adaptive_apex.research import shape_family_map as SFM


def _seed(plants, seed, fams, passes=lambda cls, fam, i: i % 2 == 0):
    truth, rows, k = {}, [], 0
    for cls in ("TREND", "NULL"):
        for i in range(6):
            sym = f"P-{cls}{i}"
            truth[f"s{k}"] = {"symbol": sym, "class": cls, "params": {}}
            k += 1
            for fam in fams:
                ok = passes(cls, fam, i)
                rows.append({"symbol": sym, "family": fam, "trap": "none", "final": ok, "kc4_pass": ok,
                             "g1_state": "PASSED" if ok else "FAILED",
                             "g1_doors": {d: ("PASSED" if ok else "FAILED") for d in GM.G1_DOORS},
                             "judgement": "x"})
    rows.append(dict(rows[0], trap="leak"))
    text = json.dumps(truth)
    (plants / f"truth_{seed}.json").write_text(text, encoding="utf-8")
    (plants / f"manifest_{seed}.json").write_text(
        json.dumps({"truth_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}), encoding="utf-8")
    (plants / f"verdicts_{seed}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows),
                                                   encoding="utf-8")


@pytest.fixture
def world_map(monkeypatch):
    """Install a world's shape map; a family absent from it raises KeyError, as the real map does."""
    def install(bias):
        monkeypatch.setattr(SFM, "bias_of", lambda family: bias[family])
    return install


def test_the_trend_families_copy_equals_the_ratified_maps_continuation_set():
    # the copy tests and the CL-748 gate read can no longer drift from the map unseen
    from scripts.plant_strategies import DEFAULT_FAMILIES
    assert set(GM.TREND_FAMILIES) == {f for f in DEFAULT_FAMILIES if SFM.bias_of(f) == "continuation"}


def test_plant_a_continuation_family_whose_name_says_nothing_is_owed_on_trend(world_map):
    # pre-build: owed only if listed in TREND_FAMILIES, so a neutral name was never owed (RED on bef6f39b)
    world_map({"fam_a": "continuation", "fam_b_trend": "reversion"})
    assert GM._owed("TREND", "fam_a") is True
    assert GM._owed("TREND", "fam_b_trend") is None          # reversion: no truth, never a fail
    assert GM._owed("NULL", "fam_a") is False and GM._owed("NULL", "fam_b_trend") is False


def test_twin_the_harness_families_keep_their_labels():
    assert [GM._owed("TREND", f) for f in ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")] \
        == [True, True, None, None]
    assert all(GM._owed("NULL", f) is False for f in ("ts_momentum", "rsi_reversion"))


def test_plant_a_family_the_map_does_not_know_is_left_out_and_named(tmp_path, world_map):
    world_map({"fam_a": "continuation", "fam_b": "reversion"})
    plants = tmp_path / "data" / "plants"
    plants.mkdir(parents=True)
    for s in (20261108, 20261101):
        _seed(plants, s, ["fam_a", "fam_b", "fam_new"])
    seeds, obs, _ = GM.plant_window(str(plants))
    fin = [o for o in obs if o.gate == "final"]
    assert sum(o.truth_positive for o in fin) == 6 * len(seeds)          # fam_a's TREND cells only
    assert sum(not o.truth_positive for o in fin) == 12 * len(seeds)     # NULL of fam_a and fam_b only
    recs = GM.measurement_receipts("2026-11-08", repo_root=str(tmp_path))
    assert recs and all("does not know, left out: fam_new" in r.inputs_note for r in recs)


def test_twin_known_families_name_nothing(tmp_path, world_map):
    world_map({"fam_a": "continuation", "fam_b": "reversion"})
    plants = tmp_path / "data" / "plants"
    plants.mkdir(parents=True)
    for s in (20261108, 20261101):
        _seed(plants, s, ["fam_a", "fam_b"])
    recs = GM.measurement_receipts("2026-11-08", repo_root=str(tmp_path))
    assert recs and not any("does not know, left out:" in r.inputs_note for r in recs)


def test_plant_every_receipt_states_the_windows_age_from_the_seed_day(tmp_path):
    # pre-build: the receipts named the seeds and never their age (RED on bef6f39b)
    plants = tmp_path / "data" / "plants"
    plants.mkdir(parents=True)
    fams = ["ts_momentum", "breakout", "stretch_reversion", "rsi_reversion"]
    for s in (20261108, 20261101):
        _seed(plants, s, fams)
    recs = GM.measurement_receipts("2026-12-03", repo_root=str(tmp_path))
    ages = {re.search(r"window age (\d+) days", r.inputs_note).group(1) for r in recs}
    assert ages == {"25"}
    assert all("a blend of weeks" in r.inputs_note for r in recs)


def test_twin_a_seed_that_is_not_a_day_states_no_age_and_never_raises():
    assert GM.window_age([20261108], "2026-12-03") == 25
    assert GM.window_age([7], "2026-12-03") is None
    assert GM.window_age([20261108], "not a day") is None
