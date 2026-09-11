"""v10b planted worlds — done-measure governance (goal contract), the
vault scope (H35a's third source). The H55a judge DoDs live in
test_health_adversarial_judge.py, amended in the same act.

DoDs pinned here: a planted contract missing a template property is
flagged; the firewall pin (no learner reads done-measures); a planted
DRAFT-cited-as-canon is flagged; a planted orphan vault decision
surfaces; a planted stale sync note past threshold is a finding; the
vault meta-line renders.
"""

from __future__ import annotations

import io
import json
import os

import pytest

from adaptive_apex.health.checkers.double_loop import done_measure_findings
from adaptive_apex.health.spec_scope import (
    VAULT_SYNC_LAG_LIMIT, scope_report, vault_in_force,
    vault_scope_findings)


# ---- done-measure governance ---------------------------------------------

def _payload(**overrides):
    line = {"line_id": "M9.planted", "text": "planted milestone",
            "done_measures": ["measure one", "measure two"],
            "negative_clause": "NOT any shortcut: not gross, not gamed",
            "firewalled": True, "ratified": False}
    line.update(overrides)
    return {"version": 99, "lines": [line]}


def test_dod_missing_template_properties_are_flagged():
    assert done_measure_findings(_payload()) == []
    assert any("PLURAL" in f for f in done_measure_findings(
        _payload(done_measures=["only one"])))
    assert any("NEGATIVE CLAUSE" in f for f in done_measure_findings(
        _payload(negative_clause="  ")))
    assert any("FIREWALLED" in f for f in done_measure_findings(
        _payload(firewalled=False)))


def test_completed_milestones_are_historical_never_retro_measured():
    assert done_measure_findings(
        _payload(done_measures=[], negative_clause="",
                 firewalled=False, completed=True)) == []


def test_live_contract_latest_is_template_conformant():
    # 2026-09-11 (addendum 260): version 3 appended — measures
    # RE-DERIVED FROM THE VAULT after the operator's challenge (v2 was
    # repo-derived and missed s41/s42/s27/s4 elements). Pin follows the
    # latest version and now also pins the vault derivation note.
    # v4 (addendum 261): stage-aligned on the operator's s40
    # correction — the former "milestones" are horizon outcomes with
    # plans lawfully undrafted until their stage transition; the
    # CURRENT milestone is Stage-1 exit, s41-derived.
    book = json.load(io.open("data/health/goal_contract.json",
                             encoding="utf-8"))
    # v5 (addendum 262): RATIFIED by Hussain — pin follows.
    assert book[-1]["version"] == 5
    assert done_measure_findings(book[-1]) == []
    assert "possible wrongness" in book[-1]["preamble"]
    assert "Stage 1" in book[-1]["derivation_note"]
    ids = {l["line_id"]: l for l in book[-1]["lines"]}
    assert "M5.stage1_exit" in ids and ids["M5.stage1_exit"]["scope"] == "stage"
    assert len(ids["M5.stage1_exit"]["done_measures"]) == 7
    assert ids["HZ2.100k"]["scope"] == "horizon"
    assert "UNDRAFTED by law" in ids["HZ2.100k"]["plan_status"]
    assert book[-1]["provisional"] is False    # ratified, addendum 262
    assert "Hussain" in book[-1]["ratified_by"]


def test_firewall_pin_no_learner_reads_done_measures():
    """The claim/measurement firewall (Goodhart, grade A basis): no
    learner or attribution surface reads the goal contract's
    done-measures as an input. Pinned mechanically: the learner-side
    modules' sources must not reference the contract store."""
    learner_modules = [
        "adaptive_apex/health/learning_health.py",
        "adaptive_apex/health/tester_scoring.py",
        "adaptive_apex/prospecting/return_router.py",
    ]
    for mod in learner_modules:
        src = io.open(mod, encoding="utf-8").read()
        assert "goal_contract" not in src, (
            f"{mod} references the goal contract store — a done-measure "
            "reaching a learner is the Goodhart surface the firewall "
            "exists to prevent")
        assert "done_measure" not in src, mod


# ---- vault scope (H35a third source) -------------------------------------

def _plant_vault(tmp_path, *, draft_cited=False, orphan=False,
                 stale=False, head=250):
    """A miniature vault + repo pair."""
    v = tmp_path / "vault"
    r = tmp_path / "repo"
    for sub in ("01-architecture", "03-decisions", "04-findings",
                "05-build"):
        (v / sub).mkdir(parents=True)
    (v / "01-architecture" / "S01-document-control.md").write_text(
        "# S01\nin force\n", encoding="utf-8")
    (v / "03-decisions" / "DRAFT-Planted-Ruling.md").write_text(
        "# draft\nnot in force\n", encoding="utf-8")
    (v / "03-decisions" / "Planted-Cited-Decision.md").write_text(
        "# ruled\n", encoding="utf-8")
    if orphan:
        (v / "03-decisions" / "Planted-Orphan-Decision.md").write_text(
            "# ruled, cited by nothing\n", encoding="utf-8")
    (v / "04-findings" / "00-findings-register.md").write_text(
        f"register synced at addendum {head - 60 if stale else head - 3}\n",
        encoding="utf-8")
    r.mkdir()
    corpus = "governed by Planted-Cited-Decision (ratified)\n"
    if draft_cited:
        corpus += "per Planted-Ruling's clause 3\n"
    (r / "CLAUDE.md").write_text(corpus, encoding="utf-8")
    ledger = "\n".join(f"## Addendum {n} — x" for n in (1, head))
    (r / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
    return str(r), str(v)


def test_dod_draft_cited_as_canon_is_flagged(tmp_path):
    repo, vault = _plant_vault(tmp_path, draft_cited=True)
    findings, meta = vault_scope_findings("2026-09-11", repo, vault)
    assert any("DRAFT but cited as canon" in f.symptom for f in findings)
    assert "03-decisions/DRAFT-Planted-Ruling.md" in \
        meta["vault_citation_issues"]


def test_break_first_prefixed_citation_is_correctly_labeled_not_canon(
        tmp_path):
    """Break-first catch (addendum 255): the ledger honestly citing
    'DRAFT-X' must not flag X as cited-as-canon — only unprefixed
    citations claim canon. Measured: 2 false positives on the first
    live run after the act's own drafts landed."""
    repo, vault = _plant_vault(tmp_path, draft_cited=False)
    ledger = os.path.join(repo, "MILESTONE_LEDGER.md")
    text = io.open(ledger, encoding="utf-8").read()
    io.open(ledger, "w", encoding="utf-8").write(
        text + "\ndrafted as DRAFT-Planted-Ruling.md, awaiting ruling\n")
    findings, meta = vault_scope_findings("2026-09-11", repo, vault)
    assert meta["vault_citation_issues"] == []


def test_dod_orphan_vault_decision_surfaces(tmp_path):
    repo, vault = _plant_vault(tmp_path, orphan=True)
    findings, meta = vault_scope_findings("2026-09-11", repo, vault)
    assert "03-decisions/Planted-Orphan-Decision.md" in \
        meta["vault_orphans"]
    assert any("cited by nothing" in f.symptom for f in findings)
    # the cited decision is NOT an orphan
    assert "03-decisions/Planted-Cited-Decision.md" not in \
        meta["vault_orphans"]


def test_dod_stale_sync_note_past_threshold_is_a_finding(tmp_path):
    repo, vault = _plant_vault(tmp_path, stale=True)
    findings, meta = vault_scope_findings("2026-09-11", repo, vault)
    assert meta["vault_stale"]
    assert any("exceeds the" in f.symptom and "stale-claim" in f.symptom
               for f in findings)
    repo2, vault2 = _plant_vault(tmp_path / "fresh", stale=False)
    _, meta2 = vault_scope_findings("2026-09-11", repo2, vault2)
    assert meta2["vault_stale"] == []
    assert VAULT_SYNC_LAG_LIMIT == 25


def test_vault_meta_line_renders_and_absent_vault_is_honest(tmp_path):
    repo, vault = _plant_vault(tmp_path)
    _, meta = vault_scope_findings("2026-09-11", repo, vault)
    assert "vault docs in force" in meta["vault_line"]
    _, meta2 = vault_scope_findings("2026-09-11", repo,
                                    str(tmp_path / "no_vault"))
    assert "unreadable" in meta2["vault_line"]


def test_in_force_conventions_draft_and_superseded_honoured(tmp_path):
    repo, vault = _plant_vault(tmp_path)
    (tmp_path / "vault" / "03-decisions" / "Old-Superseded.md").write_text(
        "# SUPERSEDED 2026-09-01 by Newer.md\nold\n", encoding="utf-8")
    vf = vault_in_force(vault)
    assert "03-decisions/Old-Superseded.md" in vf["superseded"]
    assert "03-decisions/DRAFT-Planted-Ruling.md" in vf["drafts"]
    assert "01-architecture/S01-document-control.md" in vf["in_force"]


def test_scope_report_carries_the_vault_line(tmp_path):
    """scope_report's vault_root injection: a planted repo (no amos
    specs needed for this pin) + planted vault -> the meta carries the
    vault line; the live default is exercised by the one-touch run."""
    repo, vault = _plant_vault(tmp_path)
    (tmp_path / "repo" / "adaptive_apex").mkdir()
    receipts, findings, meta = scope_report("2026-09-11", repo,
                                            vault_root=vault)
    assert "vault docs in force" in meta["vault_line"]
