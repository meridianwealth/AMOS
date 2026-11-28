"""F17 — the module <-> spec-component candidate map, and its guards.

Every test here pins something that was MEASURED to go wrong, or a non-claim
the module must keep making. The headline numbers (32 of 50 with a candidate,
18 unimplemented, 2 of 6 agreement) are deliberately NOT asserted as figures:
they move with the tree, and a figure here is the stale-count defect this
estate has been bitten by repeatedly. The PROPERTIES are asserted instead.
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.health import component_implementation as ci
from adaptive_apex.health.question_bank import COMPONENTS


class _W:
    def __init__(self, artifact):
        self.artifact = artifact


def _tree(root, files):
    """files: {repo-relative path: source text}"""
    for rel, text in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)


def _derive(root, files, wirings):
    _tree(root, files)

    def literals_of(rel):
        from adaptive_apex.health.loop_stages import path_literals
        return path_literals(os.path.join(root, rel))

    def text_of(rel):
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            return fh.read()

    return ci.derive(root, wirings, literals_of, text_of)


# --------------------------------------------------------- the observer rule

def test_a_health_module_observes_a_loop_component_and_implements_a_crosscutting_one():
    """The rule is PER LOOP, and the global rule was measured wrong.

    Applied globally it emptied components 48, 49 and 50 — whose
    implementers really are ``health/ledger.py`` and its neighbours, because
    for a CROSS-CUTTING component the harness IS the implementation.
    """
    loop_component = next(no for no, (_l, lp) in COMPONENTS.items()
                          if lp != ci.CROSS_CUTTING)
    cross_component = next(no for no, (_l, lp) in COMPONENTS.items()
                           if lp == ci.CROSS_CUTTING)
    assert ci.observes("adaptive_apex/health/ledger.py", loop_component)
    assert not ci.observes("adaptive_apex/health/ledger.py", cross_component)
    # a non-observer package is never an observer, whichever loop it is
    assert not ci.observes("adaptive_apex/prospecting/frontier.py", loop_component)
    assert not ci.observes("adaptive_apex/prospecting/frontier.py", cross_component)


def test_the_observer_reads_are_listed_apart_and_not_dropped(tmp_path):
    """An observer read is REPORTED on its own field, never silently
    discarded: that a checker reads a component's store is a true fact about
    the estate and the reason the naive channel named ``monitors.py`` for 41
    of the 50 components."""
    root = str(tmp_path)
    no = next(n for n, (_l, lp) in COMPONENTS.items() if lp != ci.CROSS_CUTTING)
    store = "data/x/thing.jsonl"
    files = {
        "adaptive_apex/health/grader.py": 'P = "data/x/thing.jsonl"\n',
        "adaptive_apex/prospecting/writer.py": 'P = "data/x/thing.jsonl"\n',
    }
    d = _derive(root, files, {no: _W(store)})
    row = d["per_component"][no]
    assert row["by_store"] == ["adaptive_apex/prospecting/writer.py"]
    assert row["observers"] == ["adaptive_apex/health/grader.py"]


# ------------------------------------------------- a reference, not a name

def test_a_substring_of_a_store_path_is_not_a_link(tmp_path):
    """The plant R-Q2 rejected, reappearing one level down: a module naming
    ``thing_extra.jsonl`` does not implement the component graded against
    ``thing.jsonl``."""
    root = str(tmp_path)
    no = next(n for n, (_l, lp) in COMPONENTS.items() if lp != ci.CROSS_CUTTING)
    files = {
        "adaptive_apex/prospecting/real.py": 'P = "data/x/thing.jsonl"\n',
        "adaptive_apex/prospecting/decoy.py": 'P = "data/x/thing_extra.jsonl"\n',
    }
    d = _derive(root, files, {no: _W("data/x/thing.jsonl")})
    assert d["per_component"][no]["by_store"] == ["adaptive_apex/prospecting/real.py"]


def test_the_store_channel_reads_the_source_not_the_disk(tmp_path):
    """A module implementing a component whose store has NEVER been written
    must still be found. Keying on the store's existence would have made the
    map a function of what happens to have run."""
    root = str(tmp_path)
    no = next(n for n, (_l, lp) in COMPONENTS.items() if lp != ci.CROSS_CUTTING)
    store = "data/never/written.jsonl"
    files = {"adaptive_apex/prospecting/w.py": 'P = "data/never/written.jsonl"\n'}
    d = _derive(root, files, {no: _W(store)})
    assert not os.path.exists(os.path.join(root, store)), "the store must be absent"
    assert d["per_component"][no]["by_store"] == ["adaptive_apex/prospecting/w.py"]


# ------------------------------------------------------- no exclusivity

def test_a_store_serving_many_components_carries_its_share_count(tmp_path):
    """Ten stores in the live registry serve two to four components each
    (``fabric_ledger.jsonl`` serves 4, 5, 15 and 16), so a store-channel link
    can never be read as ownership. The share count travels with the link."""
    root = str(tmp_path)
    loops = [n for n, (_l, lp) in COMPONENTS.items() if lp != ci.CROSS_CUTTING]
    a, b = loops[0], loops[1]
    store = "data/x/shared.jsonl"
    files = {"adaptive_apex/prospecting/w.py": 'P = "data/x/shared.jsonl"\n'}
    d = _derive(root, files, {a: _W(store), b: _W(store)})
    assert d["per_component"][a]["store_shared_by"] == 2
    assert d["per_component"][b]["store_shared_by"] == 2
    assert d["shared_stores"][store] == 2
    # and the same module is a candidate for both — which is the point
    assert d["per_component"][a]["by_store"] == d["per_component"][b]["by_store"]


# ------------------------------------------------- the words, and the non-claim

def test_a_conflict_is_a_conflict_and_never_reads_as_a_verified_link(tmp_path):
    """Both channels naming modules with NONE in common is the state the
    live tree is in for four components. It must be its own word, not folded
    into agreement."""
    root = str(tmp_path)
    no, (label, loop) = next((n, v) for n, v in COMPONENTS.items()
                             if v[1] != ci.CROSS_CUTTING)
    files = {
        "adaptive_apex/prospecting/by_store.py": 'P = "data/x/s.jsonl"\n',
        "adaptive_apex/prospecting/by_label.py": '"""about the %s."""\n' % label,
    }
    d = _derive(root, files, {no: _W("data/x/s.jsonl")})
    row = d["per_component"][no]
    assert row["word"] == "CANDIDATE_CONFLICT"
    assert row["agreed"] == []
    assert no in d["agreement"]["conflicting"]


def test_agreement_on_one_module_is_the_only_thing_called_agreed(tmp_path):
    root = str(tmp_path)
    no, (label, _loop) = next((n, v) for n, v in COMPONENTS.items()
                              if v[1] != ci.CROSS_CUTTING)
    files = {"adaptive_apex/prospecting/both.py":
             '"""about the %s."""\nP = "data/x/s.jsonl"\n' % label}
    d = _derive(root, files, {no: _W("data/x/s.jsonl")})
    row = d["per_component"][no]
    assert row["word"] == "CANDIDATE_AGREED"
    assert row["agreed"] == ["adaptive_apex/prospecting/both.py"]


def test_every_per_component_word_is_a_candidate_or_none_never_a_verdict():
    """The module must not acquire a word that reads as a verified link. The
    traceability literature's settled finding is that automated recovery does
    not reach precision sufficient for full automation; the live agreement
    here is 2 of 6, which is well short of it."""
    d = ci.project(".")
    allowed = {"CANDIDATE_AGREED", "CANDIDATE_CONFLICT", "CANDIDATE_WEAK", "NONE"}
    assert {r["word"] for r in d["per_component"].values()} <= allowed
    assert "not a verified one" in d["not_a_claim"]
    assert "RECORD" in d["not_a_claim"], (
        "the output must keep saying the fifty receipts are record coverage "
        "and not part coverage — that is F17's actual finding")


# ------------------------------------------------------------- the omissions

def test_both_omissions_are_NAMED_and_not_only_counted():
    """The point of the mechanism: a component implemented by nothing is a
    work list, not a percentage. And the reverse omission — a part no
    component names — is the one the structural-traceability proposals state
    they cannot detect; this estate can, because it has a census."""
    d = ci.project(".")
    assert d["unimplemented_named"], "at least the names, or it is a percentage"
    for no, label, loop in d["unimplemented_named"]:
        assert COMPONENTS[no] == (label, loop)
    assert len(d["unimplemented"]) == d["components"] - d["with_candidate"]
    assert d["unnamed_parts"] == d["modules"] - d["named_by_a_component"]
    assert d["unnamed_sample"], "a glance at the unnamed parts, by name"


def test_a_component_with_no_store_at_all_is_listed_rather_than_mapped_to_nothing():
    """Eight components carry no ``artifact`` path, so the store channel has
    nothing to offer them. That is a property of the wiring table and is
    reported as such, not as evidence the component is unimplemented."""
    d = ci.project(".")
    assert d["components_without_a_store"]
    for no in d["components_without_a_store"]:
        assert d["per_component"][no]["store"] is None
        assert d["per_component"][no]["by_store"] == []


# ------------------------------------------------------------------ guards

def test_the_mirror_is_excluded_by_path_and_the_exclusion_is_counted():
    """This module names all fifty labels in its own docstring, so the LABEL
    channel would name it for every component. Excluded by resolved path —
    and COUNTED, because a silent exclusion is how a census starts lying."""
    d = ci.project(".")
    assert d["mirror_excluded"] == len(ci.MIRROR_PATHS)
    for row in d["per_component"].values():
        for m in row["by_store"] + row["by_label"] + row["observers"]:
            assert m not in ci.MIRROR_PATHS


def test_an_empty_derivation_refuses_to_report(tmp_path):
    """A coverage of zero must never be reported as a measurement."""
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "adaptive_apex"), exist_ok=True)
    with pytest.raises(RuntimeError, match="silent-pass guard"):
        ci.derive(root, {}, lambda r: (set(), set()), lambda r: "")


def test_the_derivation_is_deterministic():
    """No clock, no randomness: the result is a function of the tree and
    ``COMPONENTS`` alone, so two runs are identical."""
    a, b = ci.project("."), ci.project(".")
    assert a == b


def test_the_basis_says_it_is_derived_and_names_its_two_channels():
    """R1: the basis travels with the figure. And it must say DERIVED — the
    settled ruling here is ``spec_requirements``' own
    'derive-never-hand-maintain (H35a's rule)', which a hand map re-opens."""
    d = ci.project(".")
    assert "DERIVED" in d["basis"]
    assert "WIRINGS" in d["basis"]
    assert "WEAK" in d["basis"], "the label channel must be graded weak"


# ---------------------------------------------------------- fourth ladder

def test_the_fourth_ladder_reads_none_when_an_input_is_absent():
    """``part_coverage``'s rule, followed: an absent record reads None on its
    ladder and never 0."""
    assert ci.fourth_ladder(None, [["a.py", "", "Make", "fine", 1]])["componented"] is None
    assert ci.fourth_ladder({"per_component": {}}, None)["componented"] is None


def test_the_fourth_ladder_counts_the_census_population_and_says_why_it_is_thin():
    d = ci.project(".")
    registry = [["health/ledger.py", "", "Health", "fine", 1],
                ["prospecting/frontier.py", "", "Make", "fine", 1],
                ["no/such/module.py", "", "Prove", "watch", 0]]
    lad = ci.fourth_ladder(d, registry)
    assert lad["total"] == 3
    assert 0 <= lad["componented"] <= 3
    assert sum(v[0] for v in lad["per_crew"].values()) == 3
    assert "record coverage" in lad["note"], (
        "the ladder must say what it measures, or a thin count reads as a "
        "coverage failure rather than as the architecture")


# ------------------------------- the ratified half, on the nightly report

def test_the_report_line_LEADS_with_the_absence():
    """RATIFIED 2026-10-01 (Hussain, in session: "the useful half where the
    code for a component is missing is good. signing that").

    The absence leads because it is the only thing this line can say that no
    other line in the report can: all fifty components carry a graded receipt
    every night, so a component implemented by NOTHING still reads as graded.
    """
    d = ci.project(".")
    line = ci.report_line(d)
    assert line.startswith("COMPONENT IMPLEMENTATION (F17):")
    assert "NO implementing module" in line
    assert str(len(d["unimplemented"])) in line
    # and it names them, so it is a work list rather than a percentage
    for no, label, _loop in d["unimplemented_named"][:4]:
        assert label in line


def test_the_report_line_carries_the_AGREEMENT_so_it_is_never_read_as_a_map():
    """The count must not travel without the caveat that the links are
    candidates: of the components both channels reach, only a minority share
    a module."""
    line = ci.report_line(ci.project("."))
    assert "CANDIDATE links only" in line
    assert "vetting is still owed" in line
    assert "RECORD coverage, not part coverage" in line


def test_an_absent_derivation_says_so_rather_than_reading_as_nothing_missing():
    line = ci.report_line(None)
    assert "not derived" in line
    assert "not the same as nothing missing" in line


def test_the_report_line_says_every_component_is_reached_when_none_is_missing():
    """The zero case must not print a dangling dash and must not imply a gap."""
    d = dict(ci.project("."))
    d["unimplemented"], d["unimplemented_named"] = [], []
    line = ci.report_line(d)
    assert "0 of 50 spec components have NO implementing module" in line
    assert "every component is reached" in line
    assert "—" not in line.split(". ")[0], "no dangling dash on the zero case"
