"""F88 / CL-298 — RULED by Hussain (ledger addendum 799, "yes"):
the creation loop RECORDS the full §E form on every judged row and in the
spawn trial's hashed basis, assessed in shadow before the judge, gating
nothing.

Plants are RED on HEAD before F88 (no form was built, kept or assessed); the
twins pin what must not move: an INCOMPLETE form still spawns, the basis of a
spawn given no form is unchanged, and GATES stays False.
"""
from __future__ import annotations

import pathlib

import pytest

import scripts.loop_background as lb
from adaptive_apex.research import creation_completeness as cc
from adaptive_apex.research import creation_form as cf
from adaptive_apex.research import spawn as sp
from adaptive_apex.research.trial_registry import read

LOOP_SRC = pathlib.Path(lb.__file__).read_text(encoding="utf-8")

#: The families whose candidate basis is stated NOWHERE (neither above their
#: GRIDS entry nor in E15a): their forms read NO_BASIS on E12 and E15 for the
#: author to fill. Pinned so a family added without its basis is visible.
AUTHOR_OWES = set()   # F92 / CL-328: all three now based (RULED)


def _fams():
    return [f for _, f in lb.EFFECTS]


def test_plant_every_hunted_family_has_a_form_with_every_field_based():
    """RED on HEAD: `form_record` did not exist and no field carried a basis."""
    for fam in _fams():
        rec = lb.form_record(fam)
        assert rec["gates"] is False and rec["digest"], (fam, rec)
        named = {(x["field"], x["kind"]) for x in rec["findings"]}
        if fam in AUTHOR_OWES:
            assert named == {("E12_lookback", "NO_BASIS"),
                             ("E15_candidate", "NO_BASIS")}, (fam, named)   # none since F92
        else:
            assert rec["verdict"] == "COMPLETE", (fam, named)
        for name in cc.FORM_FIELDS:
            f = rec["fields"][name]
            assert f["value"], (fam, name)
            if (name, "NO_BASIS") not in named:
                assert f["basis_form"] in cc.R1_FORMS and f["basis"], (fam, name)


def test_plant_the_four_contradictions_are_resolved_by_the_rules_own_hold():
    for fam in ("seasonality", "martingale_dca", "volume_spike", "vrp_timing"):
        rec = lb.form_record(fam)
        assert not any(x["kind"] == "CONTRADICTION" for x in rec["findings"]), fam
        assert "while entry holds" not in rec["fields"]["E11_holding"]["value"]
    assert "PARKED under R-F67-1" in lb.E_FIELDS["martingale_dca"]["E11_holding"]


def test_twin_the_common_hold_beside_a_time_exit_is_still_named():
    """The detector the fix answers to: restore the common E11 on one of the
    four and the CONTRADICTION returns."""
    fb = lb.FORM_BASIS["volume_spike"]
    e = dict(lb.E_FIELDS["volume_spike"])
    e.pop("E11_holding")
    rec = cf.record(family="volume_spike", effect="volume_spike",
                    e_common=lb.E_COMMON, e_fields=e,
                    candidate_basis=fb["candidate"], e11_basis=None,
                    grid=lb.rs.GRIDS["volume_spike"][0],
                    candidate=lb.rs.GRIDS["volume_spike"][1],
                    ku_hyps=lb.KU_HYPS, kk_citation=lambda n: None)
    assert ("E11_holding", "CONTRADICTION") in {(x["field"], x["kind"])
                                                for x in rec["findings"]}


def test_plant_e15_is_on_the_form_and_the_candidate_is_in_its_sweep():
    for fam in _fams():
        rec = lb.form_record(fam)
        # ~~grid, cand = lb.rs.GRIDS[fam]~~ *(dated note, 2026-12-23, F67 / R-CL1131-1 RULED in
        # ledger addendum 1926, session A1:)* the record states the convention IN FORCE, which
        # `form_record` has always read; the book and it were equal until the record held a
        # version. stoch_rsi and breakout now carry version 2.
        conv = lb._fc_record.convention(fam, lb.rs.GRIDS, lb._conventions())
        grid, cand = list(conv.grid), conv.candidate
        assert rec["fields"]["E15_candidate"]["value"] == cc.canonical(cand)
        assert rec["fields"]["E15_sweep"]["value"] == cc.sweep_text(grid)
        assert not any(x["kind"] == "CANDIDATE_NOT_IN_SWEEP" for x in rec["findings"])


def test_plant_a_missing_basis_is_named_by_field():
    fb = lb.FORM_BASIS["macd"]
    rec = cf.record(family="macd", effect="macd", e_common=lb.E_COMMON,
                    e_fields=lb.E_FIELDS["macd"], candidate_basis=None,
                    e11_basis=None, grid=lb.rs.GRIDS["macd"][0],
                    candidate=lb.rs.GRIDS["macd"][1], ku_hyps=lb.KU_HYPS,
                    kk_citation=lambda n: None)
    named = {(x["field"], x["kind"]) for x in rec["findings"]}
    assert ("E15_candidate", "NO_BASIS") in named and rec["verdict"] == "INCOMPLETE"
    assert fb["candidate"][0] in cc.R1_FORMS


def test_the_digest_is_deterministic_and_moves_with_any_basis():
    a, b = lb.form_record("macd"), lb.form_record("macd")
    assert a["digest"] == b["digest"]
    form, assessment = cf.build(
        family="macd", effect="macd", e_common=lb.E_COMMON,
        e_fields=lb.E_FIELDS["macd"],
        candidate_basis=("chosen a priori", "a different reason"),
        e11_basis=None, grid=lb.rs.GRIDS["macd"][0],
        candidate=lb.rs.GRIDS["macd"][1], ku_hyps=lb.KU_HYPS,
        kk_citation=lambda n: None)
    assert cf.digest(form) != a["digest"]


def test_gates_stays_false_and_a_record_claiming_otherwise_does_not_build(monkeypatch):
    assert cc.GATES is False
    monkeypatch.setattr(cc, "GATES", True)
    rec = lb.form_record("macd")
    assert rec["verdict"] == "UNBUILT" and rec["gates"] is False


def test_plant_the_judged_row_carries_the_form():
    i = LOOP_SRC.index("def judge_survivor(")
    src = LOOP_SRC[i:LOOP_SRC.index("\ndef ", i + 10)]
    # dated 2026-12-23 (F17 / CL-1624): the form of the version in force on the judged day
    assert '"form": form_record(family, run_on),' in src


def test_plant_the_loop_assesses_in_shadow_before_the_spawn_pilot_and_judge():
    # dated 2026-12-23 (F17 / CL-1624): the anchor names the run day; the order is unchanged
    i = LOOP_SRC.index("_form_rec = form_record(family, run_on)")
    j = LOOP_SRC.index("strategy = spawn(", i)
    k = LOOP_SRC.index("form=_form_rec)", j)
    assert i < j < k < LOOP_SRC.index("pilot = run_pilot(", k)
    # read by the shadow log line and the spawn, and by nothing else
    assert LOOP_SRC.count("_form_rec") == 7      # occurrences, not lines


def _spawn(tmp_path, sid, **kw):
    return sp.spawn(tmp_path / "pool.jsonl", strategy_id=sid,
                    spawned_on="2026-10-19", shape="trend",
                    convention_cutoff="2026-08-25", instrument="SPY.US",
                    bar_size="1d", origin="mechanism-cited",
                    origin_reference="Moskowitz, Ooi & Pedersen (2012)",
                    mechanism_stated=True,
                    e_fields={**lb.E_COMMON, **lb.E_FIELDS["ts_momentum"]},
                    route="sweep", family="ts_momentum", **kw)


def test_plant_the_spawn_basis_carries_the_form_and_the_spec_hash_covers_it(tmp_path):
    from adaptive_apex.testing.intake import spec_hash_from_pool
    rec = lb.form_record("ts_momentum")
    s = _spawn(tmp_path, "S-T-1", form=rec)
    row = [t for t in read(tmp_path / "pool.jsonl") if t.trial_id == "S-T-1"][0]
    assert rec["digest"] in row.basis and "gates nothing" in row.basis
    assert s.form_digest == rec["digest"]
    other = dict(rec, digest="0" * 16)
    _spawn(tmp_path, "S-T-2", form=other)
    h1 = spec_hash_from_pool(tmp_path / "pool.jsonl", "S-T-1")
    h2 = spec_hash_from_pool(tmp_path / "pool.jsonl", "S-T-2")
    assert h1 != h2


def test_twin_no_form_leaves_the_basis_as_before_and_an_incomplete_form_still_spawns(tmp_path):
    s = _spawn(tmp_path, "S-T-3")
    row = [t for t in read(tmp_path / "pool.jsonl") if t.trial_id == "S-T-3"][0]
    assert "§E form" not in row.basis and s.form_digest is None
    bad = cf.record(family="x", effect="x", e_common=lb.E_COMMON, e_fields={},
                    candidate_basis=None, e11_basis=None, grid=[], candidate={},
                    ku_hyps={}, kk_citation=lambda n: None)
    assert bad["verdict"] == "INCOMPLETE"   # F92: no shipped family is incomplete now
    s2 = _spawn(tmp_path, "S-T-4", form=bad)     # refuses nothing
    assert s2.form_digest == bad["digest"]


def test_an_unbuildable_form_is_recorded_never_raised():
    rec = cf.record(family="x")                       # missing arguments
    assert rec["verdict"] == "UNBUILT" and "error" in rec
    assert "UNBUILT" in cf.basis_note(rec)
