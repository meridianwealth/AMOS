"""F67 / CL-1131, CL-1133, CL-1295: R-CL1131-1 RULED (Hussain, 2026-12-23, ledger addendum 1926,
"yes to all provisionals which have been through th four step method"), applied.

THE GAP (R3). Addendum 1815 built the rule forms (`r_stoch_rsi` `entry`, `r_breakout` `tie`) with
legacy defaults and left the act the ruling answers: two hand-written version-2 entries in
`config/family_conventions.yaml` (research note `research/R-CL1131-library-rule-fidelity.md`
section 3b). Without them every new spawn still ran the level entry and the tie, and the mechanism
check read both families FAIL. And `loop_background.form_record`, written on every judged row,
read its E9 and owner contradiction from tables that describe the BOOK, so a row run on the ruled
form would have recorded the legacy rule as what it was judged on: the drift this cluster exists
to stop, reproduced in the record.

Plants are RED on the base c5213cd7b; twins hold there and here.
"""
from __future__ import annotations

import pytest

import scripts.loop_background as lb
import scripts.run_specifications as rs
from adaptive_apex.research import family_convention as fc
from adaptive_apex.research import rule_mechanism as rm
from adaptive_apex.testing import averaged_position as ap
from tests.test_cl1131_rule_forms import LIVE_LEGS

#: R1: the ruling's own addendum (1926 names R-CL1131-1 in the segment shape the register reads);
#: the effective day is the day after the ruling, as note section 3b proposed it, so a row
#: admitted before it keeps the legacy form through `averaged_position.admitted_on`.
RULING, EFFECTIVE = "ADD-1926", "2026-12-24"
FORMS = {"stoch_rsi": ("entry", "cross_up"), "breakout": ("tie", "strict")}


def _expected(family):
    key, form = FORMS[family]
    grid, cand = rs.GRIDS[family]
    return {"version": 2, "candidate": {**cand, key: form},
            "grid": [{**g, key: form} for g in grid], "ruling": RULING, "effective": EFFECTIVE}


@pytest.fixture
def record(monkeypatch):
    """Point the loop's cached convention record at a given dict for one test."""
    def use(versions):
        monkeypatch.setattr(lb, "_CONVENTIONS", versions)
    return use


# ── the record ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("family", sorted(FORMS))
def test_plant_the_live_record_carries_the_ruled_version(family):
    """Each entry is the book's candidate and every grid member, each plus the ruled form, and
    nothing else: no number moves (R1: the values are the book's own)."""
    versions = fc.read_versions(rs.REPO)
    assert versions.get(family) == [_expected(family)]


def test_twin_every_other_family_is_still_the_book():
    versions = fc.read_versions(rs.REPO)
    for fam, (grid, cand) in rs.GRIDS.items():
        if fam in FORMS:
            continue
        c = fc.convention(fam, rs.GRIDS, versions)
        assert (c.version, c.candidate, list(c.grid)) == (1, cand, list(grid)), fam


@pytest.mark.parametrize("family", sorted(FORMS))
def test_plant_a_spawn_on_the_effective_day_runs_the_ruled_form(family):
    key, form = FORMS[family]
    conv = ap.convention_as_of(family, EFFECTIVE)
    assert conv.version == 2 and conv.candidate[key] == form
    assert all(g[key] == form for g in conv.grid)


@pytest.mark.parametrize("family", sorted(FORMS))
def test_twin_the_day_before_reads_the_book(family):
    conv = ap.convention_as_of(family, "2026-12-23")
    assert conv.version == 1 and conv.candidate == rs.GRIDS[family][1]


@pytest.mark.parametrize("leg", LIVE_LEGS, ids=lambda r: r["strategy_id"])
def test_twin_no_live_leg_moves_under_the_live_record(leg):
    """The five live legs of the three families re-derive exactly what they did with no version
    (each admitted months before the effective day)."""
    assert ap.forward_params(dict(leg)) == ap.forward_params(dict(leg), versions={})


# ── the check ────────────────────────────────────────────────────────────────

def test_plant_the_check_reads_the_ruled_forms_pass_from_the_effective_day():
    """Addendum 1815: the check records stoch_rsi and breakout FAIL until the ruling. From the
    effective day it runs the ruled form and reads PASS."""
    from scripts import run_rule_mechanism as runner
    rows = runner.rows(EFFECTIVE, families=tuple(sorted(FORMS)), seeds=(20261221,))
    assert {r["family"]: (r["convention_version"], r["status"]) for r in rows} == \
        {f: (2, rm.PASS) for f in FORMS}


# ── the form record ──────────────────────────────────────────────────────────

PLANTED = {f: [_expected(f)] for f in FORMS}


@pytest.mark.parametrize("family,words", [("stoch_rsi", "crosses up through"),
                                          ("breakout", "close > 20-bar high")])
def test_plant_the_form_record_states_the_ruled_form_it_runs(record, family, words):
    record(PLANTED)
    r = lb.form_record(family)
    assert words in r["fields"]["E9_entry"]["value"]
    assert r["owner_contradictions"] == []


@pytest.mark.parametrize("family,words", [("stoch_rsi", "K < 0.2"),
                                          ("breakout", "close >= 20-bar high")])
def test_twin_the_book_form_record_is_unchanged(record, family, words):
    record({})
    r = lb.form_record(family)
    assert words in r["fields"]["E9_entry"]["value"]
    assert len(r["owner_contradictions"]) == 1


def test_guard_a_form_the_record_does_not_name_is_never_read_as_ruled():
    """Only the exact (family, key, value) the ruling named is a ruled form: the legacy value, an
    absent key or another family's key reads the book's statement."""
    assert lb.ruled_form("stoch_rsi", {"entry": "level"}) is None
    assert lb.ruled_form("stoch_rsi", {}) is None
    assert lb.ruled_form("breakout", {"entry": "cross_up"}) is None
    assert lb.ruled_form("macd", {"tie": "strict"}) is None


# ── every writer of the §E fields (found by the focused set, 2026-12-23) ─────

@pytest.mark.parametrize("family,words", [("stoch_rsi", "crosses up through"),
                                          ("breakout", "close > 20-bar high")])
def test_plant_the_spawn_fields_state_the_ruled_form(family, words):
    """The spawn record, the screen record and the form record read ONE function: a strategy
    born on the ruled form records its E9, not the book's."""
    assert words in lb.e_fields_for(family, _expected(family)["candidate"])["E9_entry"]


def test_twin_the_book_candidate_reads_the_book_fields():
    for fam in FORMS:
        assert lb.e_fields_for(fam, rs.GRIDS[fam][1]) == lb.E_FIELDS[fam]


def test_plant_no_writer_states_the_bare_book_fields():
    """Before this build the hub's spawn (`run_cell_pipeline`), its two screen records and
    `scripts/run_presample_rejudge.py` read `E_FIELDS[family]` directly, and the presample
    re-judge handed the loop's judge the BOOK candidate, outside a ruled version's sweep
    (`judge_survivor` raised StopIteration)."""
    from pathlib import Path
    hub = (Path(rs.REPO) / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    pre = (Path(rs.REPO) / "scripts" / "run_presample_rejudge.py").read_text(encoding="utf-8")
    assert "E_FIELDS[family]" not in hub
    assert "E_FIELDS[family]" not in pre
    assert "candidate = lb.rs.GRIDS[family][1]\n" not in pre.replace("\r\n", "\n")
