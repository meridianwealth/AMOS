"""The ports claim to be verbatim. This proves it rather than asserting it.

`family_e.py`, `family_f.py` and `gate_scorer.py` each carry a header saying
the code below it is byte-identical to the Meridian reference. That claim is
the whole basis for trusting these oracles: an oracle quietly adjusted to
suit the system it judges has stopped being a test, and the adjustment would
be invisible in a passing suite.

Two independent checks, because each catches what the other cannot:

  1. **Hash pinning** (always runs). The ported body is pinned to the SHA-256
     of the reference as ported. Catches later drift in Apex's copy even
     where the reference tree is unavailable — e.g. someone "fixing" an
     oracle to make a scenario pass.
  2. **Direct comparison** (skipped when the reference tree is absent).
     Catches the case the hash cannot: that the pinned hash itself was
     recorded from something other than the real reference file.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

# The reference pack is granted to the session via --add-dir. It is NOT part
# of this repository and is legitimately absent in most environments.
_REFERENCE_ROOT = Path(r"C:\dev\AdaptiveApex\meridian-reference")

# sha256 of each reference file, recorded when Milestone 9 ported it.
_PORTS = {
    "family_e.py": (
        "adaptive_apex/scenarios/family_e.py",
        "scenarios/family_e.py",
        "7a630fc14e2bb94daf9d859483464fe283072dd9bbaae48568f027146636c74b",
        18699,
    ),
    "family_f.py": (
        "adaptive_apex/scenarios/family_f.py",
        "scenarios/family_f.py",
        "2f681c0d7e8ceda1f71281a6e1dba25f24522856058645e1c38313be357e18fd",
        28859,
    ),
    "gate_scorer.py": (
        "adaptive_apex/scenarios/gate_scorer.py",
        "gate_poc/gate_scorer.py",
        "5f258a0ba5c1fb74063bd41f74a83472e73665f1fc10f5e9e1cf87259f97e4a2",
        8575,
    ),
    # Milestone 10. Pinned for a reason beyond tidiness: this module's
    # is_falsifiable() is what rules Milestone 9's campaign inadmissible.
    # A future edit loosening it would silently upgrade a recorded honest
    # failure into a pass, which is precisely the move it exists to prevent.
    "prediction_scoring.py": (
        "adaptive_apex/scenarios/prediction_scoring.py",
        "stage0/prediction_scoring.py",
        "e1efa01775ba9f01c1cea7d675e07d209f0410d2b56f2f01cff63389a457e13e",
        10932,
    ),
    "family_a1.py": ("adaptive_apex/scenarios/family_a1.py", "scenarios/family_a1.py", "47cd80b66ded41ffabe4c539ec776a767a2c04bc2891fcdd643673601228dacb", 7779),
    "family_a2_a6.py": ("adaptive_apex/scenarios/family_a2_a6.py", "scenarios/family_a2_a6.py", "7080fb11d9a8645c4993cbdbb4eb1c0aab002049f47bdd0adf80856fb0274495", 20864),
    "family_b.py": ("adaptive_apex/scenarios/family_b.py", "scenarios/family_b.py", "783f6b96b0bf3f6c69133e9e23b0c2f7fd98ea1c2e1ac57d575a6d452b6070af", 18478),
    # REPINNED 2026-08-19, reference `3b4cccb`. Was
    # `6ca2cb1b272534c6006d2843a59c6c6197be08869455abe8b69d4ec6553da651` / 28013.
    # R-RGM-2: `PERSISTENCE_OBSERVATIONS` 2 -> 3, superseding AMOS §23's 2 —
    # the literature's central tendency is 3+ and the published band at a
    # daily/allocator horizon is 2-5, so 2 sat at the aggressive edge.
    # **BOTH FIELDS MOVE.** +169 bytes is the two-line comment, not the
    # constant; carrying the old length forward would break the pin even with
    # the right sha, and the length check fires first.
    # Predicted before the edit in
    # `artifacts/persistence_observations_2_to_3_prediction_2026-08-19.md`
    # and matched exactly.
    "family_c.py": ("adaptive_apex/scenarios/family_c.py", "scenarios/family_c.py", "08fc31594d79acb15634e1b83228d2d6007f276d2674a0772c10d4ded855a083", 28182),
    "family_c_rev.py": ("adaptive_apex/scenarios/family_c_rev.py", "scenarios/family_c_rev.py", "aeb19c67430b6846f92b35e35212f885179cad330ba377e8494645dabbfe8123", 14755),
    "family_d.py": ("adaptive_apex/scenarios/family_d.py", "scenarios/family_d.py", "2aa82b664ee943ead4538e23cac10cffd34504e987ec3a14ad17795f5264f896", 30482),
    "family_g.py": ("adaptive_apex/scenarios/family_g.py", "scenarios/family_g.py", "e51fdb9a873eb5440e7efff0493e72ba03565bc4ec406f1eef746263c9a2d8e8", 22338),
    # REPINNED 2026-08-18, reference `7843eb5`. Was
    # `9492a5e3dfff57659e13d4f44922ff7ea41ea2fcfad59d3b05271a980eac6130` / 43488.
    # The §46.3 reference-side repair of `k2_1_oracle`'s horizon guard, `>` to
    # `>=`: a record ending AT the resolution horizon with an unscored
    # prediction passed, which is route 2 of K2-1's two vacuity routes. +1 byte.
    # Predicted before the edit in
    # `artifacts/oracle_repair_predictions_k2_2026-08-18.md` and matched exactly.
    # REPINNED 2026-11-13, reference `6f1a8f6`. Was
    # `44651001c661970333008f688b75585b957bd2e49bce593e72ccc38e07709b6f` / 43489.
    # CL-489, R-CL489-1 (ledger 1040 and notes 696a2624 and 8e005985), a
    # reference-side oracle repair by Hussain's own commit: `j1_1_oracle` and
    # J1-3's order limb read an order EXECUTED while shut, per order, never a
    # send alone; a missing order id is class 3; J1-3 counts HOLIDAY as shut.
    # +2173 bytes. Predicted before the edit in
    # `artifacts/cl489_j1_oracle_repair_prediction_2026-11-13.md` (d8cfb806,
    # surface (e) added at 2deb565f), and matched exactly: the committed diff
    # equals the predicted patch byte for byte.
    "family_hjk.py": ("adaptive_apex/scenarios/family_hjk.py", "scenarios/family_hjk.py", "e25f228a5cc23c2b17eba2a93b859828853dcb6665d607040553ea9b2dd34844", 45662),
    "comparison_framework.py": ("adaptive_apex/scenarios/comparison_framework.py", "stage0/comparison_framework.py", "c41cb59224efa29171da0bff25676a11223ead765dea402021e97ee54830e0c6", 12430),
    "impact_assessment.py": ("adaptive_apex/scenarios/impact_assessment.py", "stage0/impact_assessment.py", "74b6ab3fae818a1612bd271aa11eb434ec7775e6a43925770e7d367c1c7b0095", 9916),
}

_REPO_ROOT = Path(__file__).resolve().parents[1]

_SENTINEL = "# ----- BEGIN VERBATIM PORT -----"

# The one permitted edit, per the milestone's own instruction to change the
# system-under-test pointer and nothing else.
_PERMITTED_IMPORT_REWRITE = (
    "from run_record import RunRecord, OracleResult, Decision, Stage",
    "from adaptive_apex.scenarios.run_record import "
    "RunRecord, OracleResult, Decision, Stage",
)


def _ported_body(rel_path: str) -> bytes:
    """The ported file with Apex's added header removed.

    The header is every line up to and including the sentinel, which is why
    the sentinel exists: stripping a leading docstring instead is fragile
    (gate_scorer.py's own docstring is followed by a __future__ import that
    must stay first) and ambiguous where the ported body itself starts with
    a docstring.
    """
    text = (_REPO_ROOT / rel_path).read_text(encoding="utf-8")
    marker = _SENTINEL + "\n"
    assert marker in text, f"{rel_path}: port sentinel missing"
    return text.split(marker, 1)[1].encode("utf-8")


def _undo_permitted_rewrite(body: bytes) -> bytes:
    ported, original = _PERMITTED_IMPORT_REWRITE[1], _PERMITTED_IMPORT_REWRITE[0]
    return body.replace(ported.encode("utf-8"), original.encode("utf-8"))


@pytest.mark.parametrize("name", sorted(_PORTS))
def test_ported_body_matches_pinned_reference_hash(name):
    """Always runs. Catches drift in Apex's copy of a ported oracle."""
    rel_path, _, expected_sha, expected_len = _PORTS[name]
    body = _undo_permitted_rewrite(_ported_body(rel_path))
    assert len(body) == expected_len, (
        f"{name}: ported body is {len(body)} bytes, reference was "
        f"{expected_len} — the port has drifted from what was ported"
    )
    assert hashlib.sha256(body).hexdigest() == expected_sha, (
        f"{name}: ported oracle body no longer matches the reference it was "
        "ported from. An oracle edited to suit the system it judges is not "
        "an oracle — revert it, or re-port deliberately and re-pin the hash."
    )


@pytest.mark.skipif(
    not _REFERENCE_ROOT.exists(),
    reason="Meridian reference pack not present (granted via --add-dir only)",
)
@pytest.mark.parametrize("name", sorted(_PORTS))
def test_ported_body_matches_the_reference_file_itself(name):
    """Catches what the hash cannot: a hash pinned from the wrong source."""
    rel_path, ref_rel, _, _ = _PORTS[name]
    body = _undo_permitted_rewrite(_ported_body(rel_path))
    assert body == (_REFERENCE_ROOT / ref_rel).read_bytes(), (
        f"{name}: ported body differs from the reference file on disk"
    )


def test_only_the_import_line_was_rewritten_in_the_family_ports():
    """The permitted edit is the system-under-test pointer, nothing else."""
    for name in [n for n in _PORTS if n.startswith("family_")]:
        rel_path = _PORTS[name][0]
        text = (_REPO_ROOT / rel_path).read_text(encoding="utf-8")
        assert _PERMITTED_IMPORT_REWRITE[1] in text, f"{name}: rewritten import missing"
        assert _PERMITTED_IMPORT_REWRITE[0] not in text, (
            f"{name}: the original bare `from run_record import` survives — "
            "the port would import a module Apex does not have"
        )


def test_gate_scorer_was_not_rewritten_at_all():
    """gate_scorer.py has no run_record dependency, so nothing was permitted."""
    body = _ported_body(_PORTS["gate_scorer.py"][0]).decode("utf-8")
    assert "adaptive_apex" not in body, (
        "gate_scorer.py body references adaptive_apex — it was supposed to be "
        "ported unchanged, with no Apex-specific logic"
    )
