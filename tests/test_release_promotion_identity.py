"""F119 / CL-649 — the nightly reading of `Session-Observed` against
`Commit-Session` (`adaptive_apex/health/release_promotion.py`
`identity_receipt`). PLANT: a landing the 28.F(iii) reader must name; TWIN:
the same commit, declared and observed alike."""
from __future__ import annotations

from adaptive_apex.health import release_promotion as RP


def _msg(declared, observed=None):
    tr = ["Commit-Route: safe_commit", f"Commit-Session: {declared}"]
    if observed is not None:
        tr.append(f"Session-Observed: {observed}")
    return "subject\n\nbody\n\n" + "\n".join(tr) + "\n"


def test_plant_a_generated_name_landing_reads_amber():
    r = RP.identity_receipt("2026-11-11", commits=[
        ("a" * 40, _msg("adaptive-apex-oneclick-prod-21",
                        "adaptive-apex-oneclick-prod-21 (generated (derived), pid 11)"))])
    assert r.outcome == "AMBER" and "generated name" in r.detail
    assert r.question_id == RP.QUESTION_IDENTITY


def test_plant_another_declared_name_reads_amber():
    r = RP.identity_receipt("2026-11-11", commits=[("b" * 40, _msg("A8", "A1 (declared, pid 18948)"))])
    assert r.outcome == "AMBER" and "declared A8 from the session named A1" in r.detail


def test_twin_declared_and_observed_alike_reads_green():
    r = RP.identity_receipt("2026-11-11", commits=[("c" * 40, _msg("A1", "A1 (declared, pid 18948)"))])
    assert r.outcome == "GREEN" and "1 observed, 0 unobserved" in r.detail


def test_an_unobserved_or_unrouted_commit_is_never_a_finding():
    r = RP.identity_receipt("2026-11-11", commits=[
        ("d" * 40, _msg("A1")),                              # a plain terminal, or before the trailer
        ("e" * 40, "plain commit\n\nno trailers\n")])        # not routed: commit_route's question
    assert r.outcome == "GREEN" and r.detail.startswith("1 routed commit(s): 0 observed, 1 unobserved")


def test_shadow_caps_the_alarm():
    r = RP.identity_receipt("2026-11-11", shadow=True, commits=[("b" * 40, _msg("A8", "A1 (declared, pid 1)"))])
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail


def test_a_git_failure_is_an_error_never_a_green(tmp_path):
    r = RP.identity_receipt("2026-11-11", repo=str(tmp_path / "not-a-repo"))
    assert r.outcome == "ERROR"
