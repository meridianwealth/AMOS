"""F02 / CL-430: the gate that measures which dates g4's DAILY join reads.

`scripts/mc_cl430_daily_join.py` runs four arms through the shipped
`judge.g4_correlation_to_book`. They are A, the reader (ratified, R-CL409-1,
ledger addendum 935); B, the files' own dates; C, per-member; and D, a
synchronous candle. The worlds are ones where the reader covers only the end
of a long daily file.

These tests pin the gate's MACHINERY, not its decision: the pre-registration
hash, each plant firing for its own reason against its unplanted twin, the
twin, determinism and the accounting. Small worlds keep them fast.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))

import mc_cl430_daily_join as G  # noqa: E402


def test_the_preregistration_hash_matches_its_declaration():
    sha = hashlib.sha1(G.PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (G.FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    assert sha == declared


def test_the_gate_refuses_a_changed_preregistration(tmp_path, monkeypatch):
    fake = tmp_path / "preregistration.md"
    fake.write_text("not the registered text\n", encoding="utf-8")
    (tmp_path / "prereg_sha1.txt").write_text("0" * 40 + "\n", encoding="utf-8")
    monkeypatch.setattr(G, "PREREG", fake)
    monkeypatch.setattr(G, "FOLDER", tmp_path)
    assert G.main(["--seeds", "1", "--worlds", "1", "--no-live"]) == 2


def test_the_reader_arm_never_pairs_an_uncovered_date():
    wd = G.World(7, 0, 3000, 900)
    for s in G.CANDIDATES + G.MEMBERS:
        rets = G.reader_returns(wd, s)
        floor = G._iso(wd.cover - 4) if G._late_inside(s) else G._iso(wd.cover)
        assert all(d >= floor for d in rets), s


def test_the_unrelated_member_is_held_by_the_reader_and_the_candle():
    wd = G.World(7, 0, 3000, 900)
    rec, _ = G.cell(wd, "A", "c-fx", "M-unrel")
    assert rec.measured_pairs == 0 and all(u.cause == "clock" for u in rec.unmeasured_members)
    assert G.cell(wd, "D", "c-fx", "M-unrel") == (None, set())


def test_an_arm_that_pairs_true_dates_reads_its_date_truth():
    """C's extension on a correct session member adds stamped dates that ARE
    true dates, so its date truth is its own reading up to the 1% drops."""
    wd = G.World(7, 1, 3000, 900)
    rec, keys = G.cell(wd, "C", "c-us", "M-us")
    t = G.date_truth(wd, "c-us", "M-us", keys)
    assert rec.correlation_to_book is not None and t.correlation_to_book is not None
    assert abs(rec.correlation_to_book - t.correlation_to_book) < 1e-9


def test_full_coverage_makes_the_reader_and_per_member_arms_twins():
    assert G.twin(7, worlds=1)


def test_every_record_accounts_every_member():
    r = G.run_seed(7, 1, 3000, 900)
    assert r["invariants"]["I1"] and r["invariants"]["I2"]


def test_the_run_is_deterministic():
    a = G.run_seed(7, 1, 3000, 900)
    b = G.run_seed(7, 1, 3000, 900)
    assert a == b


@pytest.mark.parametrize("plant,arm,member", [("P1", "A", "M-fxlate"),
                                               ("P2", "C", "M-fxlate")])
def test_a_dating_plant_moves_its_target_against_the_unplanted_twin(plant, arm, member):
    twin = G.run_seed(7, 2, 6000, 900, arms=(arm,))["summary"]
    planted = G.run_seed(7, 2, 6000, 900, plant=plant, arms=(arm,))["summary"]
    assert G._rate(planted, arm, member) - G._rate(twin, arm, member) >= G.PLANT_MARGIN


def test_a_misbuilt_candle_is_caught_against_its_unplanted_twin():
    twin = G.run_seed(7, 2, 6000, 6000, arms=("D",))["summary"]
    planted = G.run_seed(7, 2, 6000, 6000, plant="P3", arms=("D",))["summary"]
    assert any(G._rate(planted, "D", m) - G._rate(twin, "D", m) >= G.PLANT_MARGIN
               for m in G.ADMISSIBLE)


def test_the_truth_arm_reads_no_error():
    s = G.run_seed(7, 1, 3000, 900, plant="P4", arms=("A",))["summary"]["A"]
    assert all(v["permissive"] == 0 and (v["mean_abs"] or 0.0) <= 1e-12 for v in s.values())


def test_the_default_wins_a_tie():
    """No challenger qualifies without a material, significant gain: A stands."""
    flat = {"summary": {a: {m: {"scored": 1, "permissive": 0} for m in G.MEMBERS} for a in G.ARMS},
            "per_world_measured": {a: [3, 3, 3, 3] for a in G.ARMS}}
    live = {"state": "RAN", "totals": {"A": 1, "B": 9, "C": 9, "D": None}}
    assert G.decide({1: flat}, live, {"holds": True})["decision"] == "A"


def test_records_are_written_only_by_the_evidence_run(tmp_path):
    """CL-423's cheaper design: the default run is the machinery check and
    writes nothing; only --evidence produces the registered records."""
    assert G.main(["--seeds", "1", "--worlds", "1", "--out", str(tmp_path)]) == 2
    assert not any(tmp_path.iterdir())


def test_the_default_run_reads_neither_the_census_nor_the_live_leg(monkeypatch):
    def boom():
        raise AssertionError("the machinery check read a decision leg")
    monkeypatch.setattr(G, "m1_census", boom)
    monkeypatch.setattr(G, "live_leg", boom)
    monkeypatch.setattr(G, "plants", lambda s: {"P1_red": True, "P2_red": True,
                                                "P3_red": True, "P4_green": True})
    assert G.main(["--seeds", "7", "--worlds", "1"]) in (0, 1)
