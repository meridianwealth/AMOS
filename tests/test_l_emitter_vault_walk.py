"""B3 — the drift walk against the vault (charter build order, 2026-09-18).

Planted world: a vault with three sections, a repo where code cites §1 and
§2, a test cites §1, and the register maps a package to S3. Expected states,
written before the run: §1 implemented and pinned; §2 implemented, pinned by
no test; §3 governed by register only. A fourth section cited nowhere reads
"no repo artefact cites it". The false-positive class is pinned: `§1` must
not match `§10`, and a prose "section 1" is NOT a citation (stated limit).
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.reporting import l_emitter


def _plant(tmp_path):
    v = tmp_path / "vault"
    arch = v / "01-architecture"
    arch.mkdir(parents=True)
    (arch / "00-ARCH-06-index.md").write_text("---\nsection: 0\n---\n§1 §2 §3 §10\n", encoding="utf-8")
    for n, t in ((1, "one"), (2, "two"), (3, "three"), (10, "ten")):
        (arch / f"S{n:02d}-{t}.md").write_text(f"---\nsection: {n}\n---\n# {t}\n", encoding="utf-8")
    r = tmp_path / "repo"
    (r / "adaptive_apex" / "pkg").mkdir(parents=True)
    (r / "tests").mkdir()
    (r / "config").mkdir()
    (r / "adaptive_apex" / "pkg" / "a.py").write_text("# implements §1 and §2\n", encoding="utf-8")
    (r / "adaptive_apex" / "pkg" / "b.py").write_text("# section 10 in prose only; and §10 by symbol\n", encoding="utf-8")
    (r / "tests" / "test_a.py").write_text("# pins §1\n", encoding="utf-8")
    (r / "config" / "governance_register.yaml").write_text(
        "meta:\n  status: RATIFIED test\npackages:\n  adaptive_apex/pkg:\n"
        "    status: governed\n    sections: [\"S3 domain X\"]\n", encoding="utf-8")
    return str(v), str(r)


def test_walk_states_in_a_planted_world(tmp_path):
    v, r = _plant(tmp_path)
    out = l_emitter._vault(v, r)
    assert out is not None and "error" not in out, out
    by = {s["n"]: s for s in out["sections"]}
    assert by[1]["state"] == "implemented and pinned"
    assert by[1]["code_refs"]["files"] == 1 and by[1]["test_refs"]["files"] == 1
    assert by[2]["state"] == "implemented, pinned by no test"
    assert by[3]["state"].startswith("governed by register only")
    assert by[3]["register_pkgs"] == ["adaptive_apex/pkg"]
    # §10 is cited by symbol in b.py; §1 must NOT count b.py's "§10" as a §1 hit
    assert by[10]["code_refs"]["files"] == 1
    assert "adaptive_apex/pkg/b.py" not in by[1]["code_refs"]["sample"]
    assert "citation walk" in out["generated_from"]
    assert "RATIFIED" in out["generated_from"]


def test_walk_reads_uncited_as_uncited_never_guesses(tmp_path):
    v, r = _plant(tmp_path)
    os.remove(os.path.join(r, "adaptive_apex", "pkg", "a.py"))
    os.remove(os.path.join(r, "tests", "test_a.py"))
    out = l_emitter._vault(v, r)
    by = {s["n"]: s for s in out["sections"]}
    assert by[1]["state"] == "no repo artefact cites it"
    assert by[2]["state"] == "no repo artefact cites it"


@pytest.mark.skipif(not os.path.exists(os.path.join(l_emitter.VAULT_ROOT, "01-architecture")),
                    reason="live vault not on this machine")
def test_walk_live_smoke():
    out = l_emitter._vault()
    by = {s["n"]: s for s in out["sections"]}
    assert by[46]["code_refs"]["files"] >= 20        # 282 §46 citations on 2026-09-18
    assert by[46]["state"] == "implemented and pinned"
    assert all("state" in s for s in out["sections"])


# ------------------------------------------------------------ B6 (2026-09-19)
def test_another_documents_section_number_is_not_a_citation(tmp_path):
    """Found reading the six 'pinned by no test' sections: S20/S22/S24 were
    'implemented' by STRATEGY_HISTORY.md's own S20/S22/S24; the standards cite
    themselves as ACS-SNN. Such lines count apart, never as a citation."""
    v, r = _plant(tmp_path)
    (tmp_path / "repo" / "adaptive_apex" / "pkg" / "c.py").write_text(
        "# see STRATEGY_HISTORY.md §3 for the measurement\n"
        "# and ACS-§2 for the control standard\n", encoding="utf-8")
    out = l_emitter._vault(v, r)
    by = {s["n"]: s for s in out["sections"]}
    assert by[3]["code_refs"]["files"] == 0 and by[3]["other_doc_refs"] == 1
    assert by[3]["state"].startswith("governed by register only")
    assert by[2]["code_refs"]["files"] == 1          # a.py's real §2, not c.py's ACS-§2
    assert by[2]["other_doc_refs"] == 1
    assert "not a citation" in out["generated_from"]


def test_a_recorded_misnumbering_is_reported_apart_never_counted(tmp_path, monkeypatch):
    v, r = _plant(tmp_path)
    monkeypatch.setattr(l_emitter, "WALK_KNOWN_MISNUMBERED",
                        {3: (("adaptive_apex/pkg/d.py",), "planted record: S3 does not hold widgets")})
    (tmp_path / "repo" / "adaptive_apex" / "pkg" / "d.py").write_text(
        "# the widget vocabulary per §3\n", encoding="utf-8")
    out = l_emitter._vault(v, r)
    by = {s["n"]: s for s in out["sections"]}
    assert by[3]["code_refs"]["files"] == 0
    assert by[3]["misnumbered_refs"]["files"] == ["adaptive_apex/pkg/d.py"]
    assert "planted record" in by[3]["misnumbered_refs"]["basis"]
    assert by[3]["state"].startswith("governed by register only")


@pytest.mark.skipif(not os.path.exists(os.path.join(l_emitter.VAULT_ROOT, "01-architecture")),
                    reason="live vault not on this machine")
def test_live_the_six_b6_sections_read_honestly():
    """B6 disposition on the live estate: S12 and S50 pinned (their
    mechanisms were already tested; the tests now cite them); S20 / S24
    were STRATEGY_HISTORY numbers; S22 and S11 are recorded misnumberings."""
    out = l_emitter._vault()
    by = {s["n"]: s for s in out["sections"]}
    assert by[12]["state"] == "implemented and pinned"
    assert by[50]["state"] == "implemented and pinned"
    for n in (20, 24):
        assert by[n]["code_refs"]["files"] == 0 and by[n]["other_doc_refs"] >= 1, n
    for n in (11, 22):
        assert by[n]["code_refs"]["files"] == 0 and by[n]["misnumbered_refs"], n


def test_the_walk_does_not_count_its_own_module_or_pins(tmp_path):
    v, r = _plant(tmp_path)
    (tmp_path / "repo" / "adaptive_apex" / "reporting").mkdir(parents=True)
    (tmp_path / "repo" / "adaptive_apex" / "reporting" / "l_emitter.py").write_text(
        "# the exclusion list names §3 and §10\n", encoding="utf-8")
    (tmp_path / "repo" / "tests" / "test_l_emitter_vault_walk.py").write_text(
        "# plants §3 in a temp world\n", encoding="utf-8")
    out = l_emitter._vault(v, r)
    by = {s["n"]: s for s in out["sections"]}
    assert by[3]["code_refs"]["files"] == 0 and by[3]["test_refs"]["files"] == 0
    assert by[10]["code_refs"]["files"] == 1               # b.py's real cite only
    assert "its own module" in out["generated_from"]
