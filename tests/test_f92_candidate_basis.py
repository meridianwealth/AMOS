"""F92 / CL-328 (RULED by Hussain 2026-10-19, "yes", option C).

stoch_rsi's candidate basis was in the Section E library all along. divergence
and lead_lag had no reason in any owner: the reason is written now, LABELLED as
written after use, the numbers unchanged because the library fixed them before
any data, and the library's false "SPEC" label recorded as an owner
contradiction on every row.

Plants are RED on HEAD before F92 (the three families read NO_BASIS); the twin
pins the numbers equal to the library's, so the reason cannot move them.
"""
from __future__ import annotations

import json
import pathlib

import scripts.loop_background as lb

# CL-575: the library is retired; the specifications these tests pin are kept for them.
LIB = pathlib.Path(lb.REPO) / "tests" / "fixtures" / "library_specs_subset_2026-11-06.json"
SPEC_OF = {"stoch_rsi": "S226", "divergence": "S266", "lead_lag": "S147"}


def test_plant_the_three_families_read_complete():
    for fam in SPEC_OF:
        rec = lb.form_record(fam)
        assert rec["verdict"] == "COMPLETE", (fam, rec["findings"])


def test_plant_the_late_reasons_say_they_are_late():
    for fam in ("divergence", "lead_lag"):
        b = lb.form_record(fam)["fields"]["E15_candidate"]["basis"]
        assert "recorded retrospectively 2026-10-19" in b, fam
        assert "fixed in the Section E library 2026-08-25, before any data" in b
    assert "retrospectively" not in lb.form_record("stoch_rsi")["fields"]["E15_candidate"]["basis"]


def test_plant_the_librarys_false_spec_label_is_recorded_on_every_row():
    for fam in ("divergence", "lead_lag"):
        oc = lb.form_record(fam)["owner_contradictions"]
        assert len(oc) == 1 and "precedence SPEC" in oc[0] and "names no values" in oc[0]
    # stoch_rsi's SPEC candidate label is TRUE (S226 names its values): no candidate contradiction.
    # *(2026-12-21, F67 / CL-1131, session A11:)* ~~`== []`~~ — it now carries ONE contradiction
    # of another kind, its ENTRY form (S226 "oversold cross-up" against the level rule as run).
    oc = lb.form_record("stoch_rsi")["owner_contradictions"]
    assert not any("precedence SPEC" in c and "names no values" in c for c in oc)
    # ~~assert len(oc) == 1 and "oversold cross-up" in oc[0] and "level form" in oc[0]~~
    # *(dated note, 2026-12-23, F67 / R-CL1131-1 RULED in ledger addendum 1926, session A1:)* the
    # live record's version 2 runs the cross-up form, so a row on it carries no entry-form
    # contradiction; the book form still carries it, pinned in tests/test_cl1131_ruled_versions.py.
    assert oc == []


def test_twin_the_numbers_are_the_librarys_own(tmp_path):
    """The reason cannot move a number: each candidate equals the one the
    Section E library fixed on 2026-08-25, before any data."""
    lib = json.loads(LIB.read_text(encoding="utf-8"))
    by_id = {r["strategy_id"]: r for r in lib["specifications"]}
    assert "BEFORE ANY DATA" in lib["note"]
    for fam, sid in SPEC_OF.items():
        cand = by_id[sid]["E15_candidate_and_sweep"]["value"]["candidate"]
        assert lb.rs.GRIDS[fam][1] == cand, (fam, lb.rs.GRIDS[fam][1], cand)


def test_twin_an_owner_contradiction_never_changes_the_verdict():
    from adaptive_apex.research import creation_form as cf
    fb = lb.FORM_BASIS["macd"]
    kw = dict(family="macd", effect="macd", e_common=lb.E_COMMON,
              e_fields=lb.E_FIELDS["macd"], candidate_basis=fb["candidate"],
              e11_basis=None, grid=lb.rs.GRIDS["macd"][0],
              candidate=lb.rs.GRIDS["macd"][1], ku_hyps=lb.KU_HYPS,
              kk_citation=lambda n: "x")
    a = cf.record(**kw)
    b = cf.record(owner_contradictions=["planted"], **kw)
    assert a["verdict"] == b["verdict"] and a["digest"] == b["digest"]
    assert b["owner_contradictions"] == ["planted"]
