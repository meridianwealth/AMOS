"""The reconstructed standards cannot drift from the code (2026-09-10,
addendum 249).

Both reconstruction documents quote verified constants from the live
modules. These pins hold the documented figures against the code — the
same discipline as test_claude_md_makes_no_stale_claims, applied to the
two standards. A deliberate change to any constant must update the
document AND this pin in the same act, with the dated note in the
document's verification appendix.
"""

from __future__ import annotations

import dataclasses
import io
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROL = os.path.join(REPO, "AMOS_ARCHITECTURAL_CONTROL_STANDARD_v1.md")
SOVEREIGN = os.path.join(REPO, "AMOS_SOVEREIGN_ASSURANCE_STANDARD_v1.md")


def _read(path):
    # whitespace-normalised: the documents hard-wrap at ~72 cols, so a
    # phrase pin must not fail on a line break inside the phrase
    with io.open(path, encoding="utf-8") as f:
        return " ".join(f.read().split())


def test_both_documents_exist_and_declare_reconstruction():
    for path in (CONTROL, SOVEREIGN):
        text = _read(path)
        assert "RECONSTRUCTION" in text
        assert "estate edition" in text
        # never original provenance
        assert "estate provenance, not original provenance" in text


def test_control_standard_constants_match_code():
    from adaptive_apex.health import CHECKERS
    from adaptive_apex.health.capability import (ASSESSED_COMPONENTS,
                                                 CreationGateAnswers,
                                                 LIFECYCLE_STATUSES)
    from adaptive_apex.health.finding import (DECISION_TAXONOMY,
                                              GAP_CLASSES)
    from adaptive_apex.health.full_assurance import ACCEPTANCE_MATRIX
    from adaptive_apex.health.opportunity_replay import STAGES
    from adaptive_apex.health.predictive_signals import SIGNALS
    from adaptive_apex.health.remediation_controller import CHAIN
    assert len(CHECKERS) == 8
    assert len(LIFECYCLE_STATUSES) == 8          # doc D1: eight held
    assert len(GAP_CLASSES) == 13                # G0-G12
    assert len(DECISION_TAXONOMY) == 13
    assert len(dataclasses.fields(CreationGateAnswers)) == 9
    assert len(CHAIN) == 11
    assert len(STAGES) == 10
    assert len(ACCEPTANCE_MATRIX) == 20
    assert len(SIGNALS) == 4
    assert ASSESSED_COMPONENTS == ("MetaBrain", "Remediation Engine")
    text = _read(CONTROL)
    assert "FIFTEEN" in text and "EIGHT" in text     # D1 recorded
    assert "REJECTED" in text                        # s47 override


def test_sovereign_standard_constants_match_code():
    from adaptive_apex.health.coverage_closure import (API_STATUSES,
                                                       LAYERS,
                                                       MISS_CAUSES,
                                                       OWNERSHIP_QUESTIONS)
    from adaptive_apex.health.diagnostics import (CAUSAL_EVIDENCE_KINDS,
                                                  HumanPackage)
    from adaptive_apex.health.materiality import (M4_CLASSES,
                                                  MATERIALITY_LEVELS,
                                                  _REQUIRED)
    from adaptive_apex.health.remediation_controller import (
        APPLY_ELIGIBLE_CLASSES, EARN_CONSECUTIVE, REEARN_CONSECUTIVE,
        SHADOW_PHASE_DAYS)
    from adaptive_apex.health.remediation_v9 import (CLOSURE_STATES,
                                                     ClosureCertificate,
                                                     Counterfactual,
                                                     DO_NOTHING_REASONS,
                                                     REOPEN_TRIGGERS)
    from adaptive_apex.health.temporal import (ForesightEntry,
                                               PERCENTILE_FLOORS)
    from adaptive_apex.health.vocabulary import (CLAIM_STATUSES,
                                                 NON_EVENT_CLASSES,
                                                 TRUTH_LEVELS,
                                                 UnknownObject)
    assert len(TRUTH_LEVELS) == 11
    assert len(CLAIM_STATUSES) == 11
    assert len(NON_EVENT_CLASSES) == 4
    assert len(dataclasses.fields(UnknownObject)) == 12
    assert MATERIALITY_LEVELS == ("M0", "M1", "M2", "M3", "M4")
    assert len(M4_CLASSES) == 5
    assert _REQUIRED == {"M0": 1, "M1": 1, "M2": 2, "M3": 3, "M4": 3}
    assert len(CAUSAL_EVIDENCE_KINDS) == 6
    assert len(dataclasses.fields(HumanPackage)) == 11
    assert len(CLOSURE_STATES) == 9
    assert len(DO_NOTHING_REASONS) == 5
    assert len(REOPEN_TRIGGERS) == 5
    # 2026-09-11 (v10 act, addendum 252): the certificate gained the
    # SAS-§10 argument + assumptions fields the ratified standard
    # obligated (spec led code until this landing) - pin follows.
    assert len(dataclasses.fields(ClosureCertificate)) == 12
    assert len(dataclasses.fields(Counterfactual)) == 8
    assert PERCENTILE_FLOORS == {50: 10, 80: 25, 95: 100}
    assert len(dataclasses.fields(ForesightEntry)) == 8
    assert len(MISS_CAUSES) == 19               # doc D3: nineteen
    assert LAYERS == ("BODY", "BODY_BRAIN", "ASSURANCE_KERNEL", "SHADOW")
    assert len(API_STATUSES) == 8
    assert len(OWNERSHIP_QUESTIONS) == 6
    assert (EARN_CONSECUTIVE, REEARN_CONSECUTIVE, SHADOW_PHASE_DAYS,
            APPLY_ELIGIBLE_CLASSES) == (3, 6, 28, ("D", "R"))
    text = _read(SOVEREIGN)
    assert "NINETEEN" in text                    # D3 recorded
    assert "no overall number" in text.lower()   # s14 posture


def test_documents_are_ratified_with_filled_lines():
    # 2026-09-10 (addendum 251): pin updated with the ratification, not
    # silently — was "carry DRAFT status and blank lines"; both were
    # ratified in session after the rev-2 review passes.
    for path in (CONTROL, SOVEREIGN):
        text = _read(path)
        assert "RATIFIED by Hussain 2026-09-10" in text
        assert "Ratification line (Hussain):" in text
        assert "ratified in session" in text
        assert "______" not in text    # no blank line survives ratification


def test_every_legacy_citation_resolves_in_the_concordance():
    """The fifth pin (2026-09-10 rev 2, addendum 250): the vault
    cross-check found rev 1's 'never cited' list false for nine
    sections — the ONE claim ratification turns on ('legacy citations
    resolve') was the one claim unpinned. This test extracts every
    legacy section token from the two source artifacts and asserts each
    resolves to a row in the Control Standard's concordance."""
    import re
    text = _read(CONTROL)
    cited: set = set()
    for src in (os.path.join(REPO, "amos_health_checker_v9.yaml"),
                os.path.join(REPO,
                             "AMOS_HEALTH_CHECKER_V8_FOLD_IN_"
                             "INSTRUCTION_BLOCK.md")):
        raw = _read(src)
        # v2.1-prefixed and bare-sNN tokens (the v9 master uses both);
        # ranges like ss24-29 / §§2–10 expand to their members.
        for m in re.finditer(
                r"(?:v2\.1 )?(?:§§?|ss?)(\d{1,2})(?:\s*[-–]\s*(\d{1,2}))?",
                raw):
            lo = int(m.group(1))
            hi = int(m.group(2)) if m.group(2) else lo
            if 2 <= lo <= 57 and lo <= hi <= 57:
                cited.update(range(lo, hi + 1))
    # tokens that are NOT legacy standard citations in those files:
    # ARCH-06 anchors the v9 master itself names explicitly (s8 crypto
    # amendment context is pre-disambiguated in CLAUDE.md), and stage/
    # section numbers of other documents are filtered by the source
    # files' own conventions — the two sources cite the legacy standard
    # with these tokens per the reconstruction's fossil map.
    unresolved = sorted(
        n for n in cited
        if f"§{n}" not in text and f"§§{n}" not in text)
    assert unresolved == [], (
        f"legacy sections cited in the sources but absent from the "
        f"concordance: {unresolved} — the ratification clause would be "
        f"false; add the rows or record the exclusion")
