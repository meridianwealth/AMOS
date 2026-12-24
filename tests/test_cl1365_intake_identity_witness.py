"""F312 / CL-1365: tester intake reads a strategy's identity against an INDEPENDENT witness.

Before: `intake.verify` compared the feed row's family and instrument with the pass-ledger row, and
in production the feed row IS the ledger row (`scripts/loop_tester.py` feeds each `bg_passes.jsonl`
row and verifies it against `bg_passes.jsonl`), so the compare was a row read against itself. A
missing family or instrument was skipped and admitted as ''; `instruments` was compared with
nothing; and the one independent witness, the pool's spawn row, was hashed into `spec_hash` and
never compared. `reentry.verify` read family and instrument across three rows of one loop and never
against the spawn row either.

After: `intake.spawn_identity` reads the spawn row `spec_hash_from_pool` hashes, and
`intake.identity_disagreements` is the one compare both doors run: the family (with CL-30's
map-1 filing read through the shape the spawn row records), the instrument, and the legs (a basket's
members against the member digest its own trial id carries). The registry row is written from the
ledger row, the authority, never from a feed that left a field out.

PLANTS fail on HEAD 46109f7d7; TWINS pass on HEAD and after.
"""
from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.research.trial_registry import Trial, TrialType, register
from adaptive_apex.testing import intake

SID = "S-T-1365"
ON = "2026-12-24"
MAP2 = "spawned from shape 'breakout' via shape-family-map-2 (cutoff 2026-08-25); origin x"
MAP1_OSC = "spawned from shape 'oscillator_extreme' via shape-family-map-1 (cutoff 2026-08-25); origin x"


def _pool(tmp_path, *, sid=SID, family="breakout", bar="AMD.US 1d", basis=MAP2):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(trial_id=sid, date="2026-11-01", trial_type=TrialType.EPISODE,
                      strategy_id=sid, family=family, instrument_bar_size=bar, basis=basis))
    return p


def _row(**over):
    row = {"strategy_id": SID, "family": "breakout", "instrument": "AMD.US", "interval": "1d",
           "final_pass": True, "batch_id": f"BG-{SID}", "run_on": "2026-11-01"}
    for k, v in over.items():
        if v is None:
            row.pop(k, None)
        else:
            row[k] = v
    return row


def _ledger(tmp_path, row):
    p = tmp_path / "bg_passes.jsonl"
    p.write_text(json.dumps(row) + "\n", encoding="utf-8")
    return p


def _production(tmp_path, row, **pool_kw):
    """The shipped sweep's shape: the row fed IS the ledger row."""
    pool = _pool(tmp_path, **pool_kw)
    passes = _ledger(tmp_path, row)
    return intake.verify(row, pool_path=pool, passes_path=passes, verified_on=ON)


# ------------------------------------------------------------------ twins
def test_twin_a_row_that_agrees_with_its_spawn_record_is_admitted(tmp_path):
    got = _production(tmp_path, _row())
    assert (got.family, got.instrument, got.interval, got.instruments) == \
        ("breakout", "AMD.US", "1d", ())


def test_twin_a_map1_spawn_filed_under_its_shapes_family_admits_the_rules_family(tmp_path):
    """CL-30: map-1 filed `stoch_rsi` as `rsi_reversion` (its shape's canonical family) and F19 never
    re-files it. Five live registry rows are this case; the shape the spawn row records is the witness."""
    got = _production(tmp_path, _row(family="stoch_rsi"), family="rsi_reversion", basis=MAP1_OSC)
    assert got.family == "stoch_rsi"


def test_twin_case_and_whitespace_are_not_a_disagreement(tmp_path):
    got = _production(tmp_path, _row(instrument=" amd.us "))
    assert got.spec_hash


# ------------------------------------------------------------------ plants: production mode
def test_plant_a_ledger_row_whose_family_its_spawn_record_does_not_describe_is_halted(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="spawn record"):
        _production(tmp_path, _row(family="ma_cross"))


def test_plant_a_ledger_row_whose_instrument_its_spawn_record_does_not_describe_is_halted(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="spawn record"):
        _production(tmp_path, _row(instrument="COST.US"))


def test_plant_a_map1_family_on_another_shape_is_halted(tmp_path):
    """The CL-30 reading admits only the rules of the shape the spawn row was screened on."""
    with pytest.raises(intake.IntakeHalted, match="spawn record"):
        _production(tmp_path, _row(family="breakout"), family="rsi_reversion", basis=MAP1_OSC)


def test_plant_a_row_with_no_family_is_halted_not_admitted_as_blank(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="no family"):
        _production(tmp_path, _row(family=None))


def test_plant_a_row_with_no_instrument_is_halted_not_admitted_as_blank(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="no instrument"):
        _production(tmp_path, _row(instrument=None))


def test_plant_legs_injected_on_a_single_instrument_spawn_are_halted(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="legs"):
        _production(tmp_path, _row(instruments=["AMD.US", "COST.US"]))


# ------------------------------------------------------------------ plants: a separate feed
def test_plant_a_feed_whose_legs_differ_from_the_ledger_row_is_halted(tmp_path):
    pool = _pool(tmp_path)
    passes = _ledger(tmp_path, _row())
    with pytest.raises(intake.IntakeHalted, match="instruments"):
        intake.verify(_row(instruments=["AMD.US", "COST.US"]), pool_path=pool,
                      passes_path=passes, verified_on=ON)


def test_plant_a_feed_that_drops_the_family_is_admitted_under_the_ledgers_family(tmp_path):
    """On HEAD the registry row was written from the feed, so a dropped field entered as ''."""
    pool = _pool(tmp_path)
    passes = _ledger(tmp_path, _row())
    got = intake.verify(_row(family=None, instrument=None), pool_path=pool, passes_path=passes,
                        verified_on=ON)
    assert (got.family, got.instrument) == ("breakout", "AMD.US")


# ------------------------------------------------------------------ baskets
def _basket(tmp_path, members, *, row_members=None):
    from adaptive_apex.research import hold_route as hr
    sid = hr.basket_trial_id("ebkt-001", "cut-1", members, "1d")
    inst = "BASKET:ebkt-001:equity"
    pool = _pool(tmp_path, sid=sid, family=hr.FAMILY, bar=f"{inst} 1d",
                 basis="hold candidate by route bucket_verdict; equal-weight basket")
    row = {"strategy_id": sid, "family": hr.FAMILY, "instrument": inst, "interval": "1d",
           "final_pass": True, "batch_id": sid, "run_on": "2026-11-01", "bucket": "ebkt-001",
           "cut_version": "cut-1", "instruments": list(row_members or members)}
    return intake.verify(row, pool_path=pool, passes_path=_ledger(tmp_path, row), verified_on=ON)


def test_twin_a_basket_whose_legs_match_its_trial_ids_member_digest_is_admitted(tmp_path):
    got = _basket(tmp_path, ("AMD.US", "COST.US", "LIN.US"))
    assert got.instruments == ("AMD.US", "COST.US", "LIN.US")


def test_plant_a_basket_whose_legs_its_trial_id_does_not_describe_is_halted(tmp_path):
    with pytest.raises(intake.IntakeHalted, match="legs"):
        _basket(tmp_path, ("AMD.US", "COST.US", "LIN.US"),
                row_members=("AMD.US", "COST.US", "MSFT.US"))


# ------------------------------------------------------------------ the one compare, both doors
def test_plant_the_reentry_door_reads_the_spawn_witness_too(tmp_path):
    """`reentry.verify` compared family across the record and two loop rows, never the spawn row."""
    import test_f153_rerun as f153
    o, pool, fails, adm = f153._admitted(tmp_path)
    assert adm, "the fixture's re-run must have been admitted"
    rerun = fails[1]["strategy_id"]
    lines = []
    for line in pool.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if d.get("trial_id") == rerun and d.get("family"):
            d["family"] = "breakout"
        lines.append(json.dumps(d))
    pool.write_text("\n".join(lines) + "\n", encoding="utf-8")
    from adaptive_apex.testing import reentry as re_
    with pytest.raises(re_.ReentryRefused, match="spawn record"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")


def test_twin_the_reentry_door_admits_a_re_run_its_spawn_record_describes(tmp_path):
    import test_f153_rerun as f153
    o, pool, fails, adm = f153._admitted(tmp_path)
    from adaptive_apex.testing import reentry as re_
    got = re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")
    assert got.family == "ts_momentum"


@pytest.fixture(autouse=True)
def _tests_on_path(monkeypatch):
    import sys
    here = pathlib.Path(__file__).resolve().parent
    monkeypatch.syspath_prepend(str(here))
    monkeypatch.syspath_prepend(str(here.parent / "scripts"))
    yield
    sys.modules.pop("test_f153_rerun", None)
