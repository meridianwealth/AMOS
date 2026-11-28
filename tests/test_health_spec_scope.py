"""H35a planted worlds — derivation scope = governance scope (step 15's
amended DoD, landed with the v9 consolidation act 2026-09-09).

The DoD lines pinned here: a capability designed in a NON-HEALTH governing
spec with no implementation is flagged ABSENT (G8) on the first scan; the
run reports specs read N of M in force. Planted worlds only — no estate
store is read or written; every path is ``tmp_path``.
"""

from __future__ import annotations

import os

import pytest

from adaptive_apex.health.spec_scope import (
    GoverningSpec, discover_specs, scope_report, spec_packages)


def _plant_repo(tmp_path, specs, modules=()):
    """A miniature repo: spec YAMLs at root, real modules under
    adaptive_apex/. ``specs`` is {filename: text}; ``modules`` are
    repo-relative .py paths to create."""
    for fname, text in specs.items():
        (tmp_path / fname).write_text(text, encoding="utf-8")
    for mod in modules:
        full = tmp_path / mod
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("# planted module\n", encoding="utf-8")
        pkg = full.parent
        while pkg != tmp_path and pkg.name != "adaptive_apex":
            init = pkg / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")
            pkg = pkg.parent
        if pkg.name == "adaptive_apex":
            init = pkg / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")
    return str(tmp_path)


_HEALTH_SPEC = (
    "meta:\n  title: planted health spec\n"
    "# governs adaptive_apex/health/ledger.py\n")
_PROSPECT_SPEC = (
    "meta:\n  title: planted prospecting spec\n"
    "# designs adaptive_apex/prospecting/vendor_catalogue.py\n")


def test_dod_non_health_spec_designed_absent_is_g8_on_first_scan(tmp_path):
    """The vendor-catalogue miss class, replayed: a NON-HEALTH spec designs
    a module that exists nowhere -> ABSENT (G8) on the FIRST scan, with the
    mandatory decision block, never waiting for a human to trip over it."""
    root = _plant_repo(
        tmp_path,
        {"amos_health_x.yaml": _HEALTH_SPEC,
         "amos_prospecting_x.yaml": _PROSPECT_SPEC},
        modules=["adaptive_apex/health/ledger.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    absent = [f for f in findings if f.gap_class == "G8"]
    assert len(absent) == 1
    f = absent[0]
    assert "vendor_catalogue" in f.symptom and "ABSENT" in f.symptom
    assert "amos_prospecting_x.yaml" in f.symptom
    assert f.decision["choice"] == "create"
    assert "adaptive_apex/prospecting/vendor_catalogue.py" in \
        meta["designed_absent"]


def test_dod_meta_line_reports_specs_read_n_of_m(tmp_path):
    root = _plant_repo(
        tmp_path,
        {"amos_health_x.yaml": _HEALTH_SPEC,
         "amos_prospecting_x.yaml": _PROSPECT_SPEC},
        modules=["adaptive_apex/health/ledger.py",
                 "adaptive_apex/prospecting/vendor_catalogue.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    assert meta["line"] == "specs read 2 of 2 in force"
    assert any("specs read 2 of 2 in force" in r.detail for r in receipts)


def test_unreadable_spec_shows_as_shortfall_not_silent_narrowing(tmp_path):
    """The false-green this mechanism nearly shipped with (caught in the
    build's own break-first pass): a spec that fails to read must count
    toward M and not toward N — the meta-line shows the shortfall."""
    root = _plant_repo(tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
                       modules=["adaptive_apex/health/ledger.py"])
    specs = discover_specs(root) + [GoverningSpec(
        name="amos_ui_spec.yaml", path=os.path.join(root, "amos_ui_spec.yaml"),
        in_force=True, packages=(), referenced_paths=(),
        read_error="OSError: planted unreadable")]
    receipts, findings, meta = scope_report("2026-09-09", root, specs=specs)
    assert meta["specs_read"] == 1 and meta["specs_in_force"] == 2
    assert meta["line"] == "specs read 1 of 2 in force"
    assert all(r.outcome != "GREEN" for r in receipts)


def test_superseded_spec_is_excluded_from_derivation(tmp_path):
    """A spec marked SUPERSEDED in its opening comment designs nothing:
    its dangling references must NOT emit findings."""
    dead = ("# SUPERSEDED 2026-09-09 by amos_x_v2.yaml — do not build\n"
            "# designs adaptive_apex/legacy/gone.py\n")
    root = _plant_repo(tmp_path,
                       {"amos_dead_v1.yaml": dead,
                        "amos_health_x.yaml": _HEALTH_SPEC},
                       modules=["adaptive_apex/health/ledger.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    assert not any("gone.py" in f.symptom for f in findings)
    assert meta["specs_in_force"] == 1


def test_package_with_no_governing_spec_is_a_finding(tmp_path):
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py",
                 "adaptive_apex/orphanpkg/thing.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    unclaimed = [f for f in findings
                 if "adaptive_apex/orphanpkg" in f.symptom]
    assert len(unclaimed) == 1
    assert unclaimed[0].gap_class == "G11"
    assert "adaptive_apex/orphanpkg" in meta["packages_unclaimed"]


def test_spec_naming_no_packages_is_outside_the_derivation_set(tmp_path):
    root = _plant_repo(
        tmp_path,
        {"amos_health_x.yaml": _HEALTH_SPEC,
         "amos_doctrine.yaml": "meta:\n  title: prose only, no modules\n"},
        modules=["adaptive_apex/health/ledger.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    outside = [f for f in findings if "amos_doctrine.yaml" in f.symptom]
    assert len(outside) == 1 and outside[0].gap_class == "G12"


def test_clean_world_is_green_with_no_findings(tmp_path):
    """Inverse control: every spec read, every reference implemented, every
    package claimed -> GREEN, zero findings."""
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    assert findings == []
    assert [r.outcome for r in receipts] == ["GREEN"]


def test_h34_cap_holds_no_receipt_is_red(tmp_path):
    root = _plant_repo(
        tmp_path, {"amos_prospecting_x.yaml": _PROSPECT_SPEC})
    receipts, findings, meta = scope_report("2026-09-09", root)
    assert receipts and all(r.outcome in ("GREEN", "AMBER")
                            for r in receipts)


def test_spec_packages_normalises_bare_prefixes():
    text = "# cites runtime/component_health.py and scripts/run_x.py\n"
    assert spec_packages(text) == ("adaptive_apex/runtime", "scripts")


def test_register_claims_vault_governed_packages_with_basis(tmp_path):
    """Addendum 244 (C5): a register entry with sections claims its
    package — with the register's provisional status ON the receipt so
    claimed coverage can never read as ratified coverage."""
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py",
                 "adaptive_apex/vaultpkg/thing.py"])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "governance_register.yaml").write_text(
        "meta:\n  status: PROVISIONAL\npackages:\n"
        "  adaptive_apex/vaultpkg:\n    status: governed\n"
        "    sections: [\"S15\", \"S29\"]\n", encoding="utf-8")
    receipts, findings, meta = scope_report("2026-09-10", root)
    assert not any("vaultpkg" in f.symptom for f in findings)
    assert meta["register_claims"] == 1
    assert meta["register_status"] == "PROVISIONAL"
    assert any("register PROVISIONAL claims 1" in r.detail
               for r in receipts)


def test_ratified_exemption_claims_its_package(tmp_path):
    """Addendum 248: status `exempt` (ratified) claims the package — a
    recorded "needs no rulebook" is coverage; `exempt_candidate` still
    is not (pinned in the next test)."""
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py",
                 "adaptive_apex/calcpkg/thing.py"])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "governance_register.yaml").write_text(
        "meta:\n  status: RATIFIED\npackages:\n"
        "  adaptive_apex/calcpkg:\n    status: exempt\n"
        "    basis: pure math, ruled exempt\n", encoding="utf-8")
    receipts, findings, meta = scope_report("2026-09-10", root)
    assert not any("calcpkg" in f.symptom for f in findings)
    assert meta["register_claims"] == 1


def test_exempt_candidate_claims_nothing_until_ruled(tmp_path):
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py",
                 "adaptive_apex/statspkg/thing.py"])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "governance_register.yaml").write_text(
        "meta:\n  status: PROVISIONAL\npackages:\n"
        "  adaptive_apex/statspkg:\n    status: exempt_candidate\n"
        "    sections: [\"S46.2\"]\n", encoding="utf-8")
    receipts, findings, meta = scope_report("2026-09-10", root)
    assert any("adaptive_apex/statspkg" in f.symptom for f in findings)


def test_broken_register_is_a_finding_never_silent_narrowing(tmp_path):
    root = _plant_repo(
        tmp_path, {"amos_health_x.yaml": _HEALTH_SPEC},
        modules=["adaptive_apex/health/ledger.py"])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "governance_register.yaml").write_text(
        "meta: [unclosed", encoding="utf-8")
    receipts, findings, meta = scope_report("2026-09-10", root)
    assert meta["register_error"] is not None
    assert any("register unreadable" in f.symptom for f in findings)
    assert all(r.outcome != "GREEN" for r in receipts)


def test_test_paths_are_never_designed_capabilities(tmp_path):
    root = _plant_repo(
        tmp_path,
        {"amos_health_x.yaml":
         _HEALTH_SPEC + "# pinned by tests/test_health_nothing_here.py\n"},
        modules=["adaptive_apex/health/ledger.py"])
    receipts, findings, meta = scope_report("2026-09-09", root)
    assert not any("test_health_nothing_here" in f.symptom for f in findings)


# ------------------------------------------------------------ B5 (2026-09-19)
def _plant_vault_world(tmp_path):
    """A mini vault (index + two sections) and a repo whose code cites S1
    only: section 2 is cited by nothing."""
    v = tmp_path / "vault"
    arch = v / "01-architecture"
    arch.mkdir(parents=True)
    (arch / "00-ARCH-06-index.md").write_text("# ARCH-06 index\n\u00a71 \u00a72\n", encoding="utf-8")   # a note, not a section
    (arch / "S01-one.md").write_text("---\nsection: 1\ntitle: One\n---\n# one\n", encoding="utf-8")
    (arch / "S02-two.md").write_text("---\nsection: 2\ntitle: Two\n---\n# two\n", encoding="utf-8")
    r = tmp_path / "repo"
    (r / "adaptive_apex" / "pkg").mkdir(parents=True)
    (r / "tests").mkdir()
    (r / "adaptive_apex" / "pkg" / "a.py").write_text("# implements \u00a71\n", encoding="utf-8")
    (r / "MILESTONE_LEDGER.md").write_text("## Addendum 1\n", encoding="utf-8")
    return str(v), str(r)


def test_b5_an_uncited_section_files_one_section_keyed_finding(tmp_path):
    from adaptive_apex.health.spec_scope import vault_scope_findings
    v, r = _plant_vault_world(tmp_path)
    fs, meta = vault_scope_findings("2026-09-19", r, v)
    mine = [f for f in fs if f.finding_id.startswith("F-VAULT-ARCH-")]
    assert [f.finding_id for f in mine] == ["F-VAULT-ARCH-S02"]
    assert "section 2 (Two)" in mine[0].symptom and "CITATION gap" in mine[0].symptom
    assert meta["vault_uncited_sections"] == [2]
    assert "uncited ARCH-06 sections 1 (B5)" in meta["vault_line"]
    # a standing gap is ONE order: the id does not carry the day
    fs2, _ = vault_scope_findings("2026-09-20", r, v)
    assert [f.finding_id for f in fs2 if f.finding_id.startswith("F-VAULT-ARCH-")] == ["F-VAULT-ARCH-S02"]


def test_b5_a_cited_section_files_nothing_and_the_line_says_zero(tmp_path):
    from adaptive_apex.health.spec_scope import vault_scope_findings
    v, r = _plant_vault_world(tmp_path)
    (tmp_path / "repo" / "adaptive_apex" / "pkg" / "b.py").write_text("# implements \u00a72\n", encoding="utf-8")
    fs, meta = vault_scope_findings("2026-09-19", r, v)
    assert not [f for f in fs if f.finding_id.startswith("F-VAULT-ARCH-")]
    assert meta["vault_uncited_sections"] == []
    assert "uncited ARCH-06 sections 0 (B5)" in meta["vault_line"]


def test_b5_an_unreadable_walk_is_stated_never_silent(tmp_path, monkeypatch):
    from adaptive_apex.health import spec_scope
    from adaptive_apex.reporting import l_emitter
    v, r = _plant_vault_world(tmp_path)
    monkeypatch.setattr(l_emitter, "_vault", lambda *a, **k: {"error": "planted"})
    fs, meta = spec_scope.vault_scope_findings("2026-09-19", r, v)
    assert "section walk unavailable: planted" in meta["vault_sections_note"]
    assert "uncited ARCH-06 sections n/a" in meta["vault_line"]
