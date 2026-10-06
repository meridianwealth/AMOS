r"""F21-GOVERNANCE-TOOLING — CL-12 and CL-103, each pinned two ways.

CL-111 and CL-101 are pinned in `tests/test_done_index.py`, beside the checks
they correct. The gate is `scripts/mc_f21_governance_tooling.py`; the
research is `research/R-F21-governance-tooling.md`.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance.ledger_stage import prove_stageable
from adaptive_apex.governance.ruling_register import RULINGS, RulingStatus, by_id

REPO = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------
# CL-12 — three in-force rulings missing from the canonical register
# --------------------------------------------------------------------------

@pytest.mark.parametrize("rid", ["R-CL-27", "R-CL-29", "R-CL-30"])
def test_the_three_v24_rulings_are_registered_and_binding(rid):
    r = by_id(rid)
    assert r is not None, rid
    assert r.status is RulingStatus.IN_FORCE and r.binds
    assert r.ratified_on == "2026-09-03" and r.ratified_by == "Hussain"
    assert "addendum 186" in r.basis


def test_the_v24_overlay_ratified_set_is_whole_in_the_register():
    """The overlay ratified FOUR together; R-CL-28 alone was registered. The
    set is asserted as the overlay states it, so a fifth sibling cannot go
    missing the same way."""
    head = (REPO / "amos_creation_loop_v24_overlay.yaml").read_text(
        encoding="utf-8").splitlines()[1]
    named = [t.strip(" ,") for t in head.split("Ratified:")[1].split()]
    assert named == ["R-CL-27", "R-CL-28", "R-CL-29", "R-CL-30"], named
    assert all(by_id(r) is not None for r in named)


def test_the_nightly_orphan_receipt_scope_reads_no_orphan():
    """The receipt that was AMBER on exactly these three ids (ARCH.orphans,
    harness ledger 2026-10-06), at its own scope."""
    import glob
    from adaptive_apex.health.checkers.architecture import orphan_citations
    paths = (glob.glob(str(REPO / "adaptive_apex/health/*.py"))
             + glob.glob(str(REPO / "adaptive_apex/health/checkers/*.py")))
    assert orphan_citations(paths, {r.ruling_id for r in RULINGS}) == {}


def _id_namespace():
    spec = importlib.util.spec_from_file_location(
        "id_namespace_cli", REPO / "tools" / "id_namespace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_id_namespace_resolves_a_registered_ruling(capsys):
    """GREEN: the tool CLAUDE.md names for what an id MEANS answered NOTHING
    ISSUES IT for every ruling in the estate before F21 — R-PS-1 included."""
    mod = _id_namespace()
    from adaptive_apex.governance.id_registry import build_index
    assert mod.cmd_check(build_index(), "R-CL-27") == 0
    out = capsys.readouterr().out
    assert "RULING" in out and "IN_FORCE" in out and "NOTHING ISSUES IT" not in out


def test_id_namespace_still_refuses_an_id_nothing_issues(capsys):
    """RED twin: an unregistered ruling-shaped id is still refused, so the
    fall-through cannot turn a mistyped id into an answer."""
    mod = _id_namespace()
    from adaptive_apex.governance.id_registry import build_index
    assert mod.cmd_check(build_index(), "R-NOPE-99") == 1
    assert "NOTHING ISSUES IT" in capsys.readouterr().out


# --------------------------------------------------------------------------
# CL-103 — staging a synthesised ledger drops other sessions' addenda
# --------------------------------------------------------------------------

def _add(n, body="text", seams=True):
    s = f"## Addendum {n} — title {n}\n\n{body} {n}\n"
    return s + ("\nRULINGS: none\nFILES: `x.py`\n\n" if seams else "\n")


HEAD = "# LEDGER\n\n" + "".join(_add(n) for n in range(500, 510))


def test_a_peers_uncommitted_addendum_travels_and_is_named():
    """RED plant against the pre-F21 slice: HEAD + mine drops 510; the proof
    stages the whole file and NAMES 510 for the commit message."""
    wt = HEAD + _add(510) + _add(511)
    v = prove_stageable(HEAD, wt, mine=(511,))
    assert v.ok, v.reasons
    assert v.mine == (511,)
    assert [n for n, _ in v.travelling] == [510]


def test_a_lost_head_line_is_refused():
    wt = HEAD.replace("text 505\n", "rewritten\n") + _add(510)
    v = prove_stageable(HEAD, wt, mine=(510,))
    assert not v.ok and v.lost == ("text 505",)


def test_a_struck_correction_is_kept_not_lost():
    """GREEN twin of the above: the ledger's own correction form."""
    wt = HEAD.replace("text 505\n", "~~text 505~~ *(struck 2026-10-06: wrong)* "
                                    "right\n") + _add(510)
    v = prove_stageable(HEAD, wt, mine=(510,))
    assert v.ok, v.reasons
    assert v.corrected == 1


def test_a_new_duplicate_is_refused_and_heads_own_is_not():
    dup_head = HEAD + _add(505)                     # HEAD already carries a dup
    v = prove_stageable(dup_head, dup_head + _add(510), mine=(510,))
    assert v.ok, v.reasons                          # 535's case: not a blocker
    v = prove_stageable(HEAD, HEAD + _add(509) + _add(510), mine=(510,))
    assert not v.ok and v.new_duplicates == (509,)


def test_a_peer_addendum_mid_write_is_refused_until_named():
    wt = HEAD + _add(510, seams=False) + _add(511)
    v = prove_stageable(HEAD, wt, mine=(511,))
    assert not v.ok and v.incomplete == (510,)
    v = prove_stageable(HEAD, wt, mine=(511,), allow_incomplete=(510,))
    assert v.ok, v.reasons


def test_an_addendum_claimed_as_mine_must_be_there():
    v = prove_stageable(HEAD, HEAD + _add(510), mine=(512,))
    assert not v.ok and v.missing_mine == (512,)


def test_crlf_in_the_working_tree_is_not_a_loss():
    v = prove_stageable(HEAD, (HEAD + _add(510)).replace("\n", "\r\n"),
                        mine=(510,))
    assert v.ok, v.reasons


def test_stage_slice_now_refuses_and_points_at_the_replacement():
    r = subprocess.run([sys.executable, str(REPO / "tools" / "fold_pending" /
                                            "stage_slice.py"), "999"],
                       cwd=REPO, capture_output=True, text=True)
    assert r.returncode != 0
    assert "stage_ledger.py" in r.stderr
    # It exits at import, before any git call: nothing in it can stage. The
    # source is asserted rather than the index, because another session's
    # staged work would make an index check read someone else's state.
    src = (REPO / "tools" / "fold_pending" / "stage_slice.py").read_text(
        encoding="utf-8")
    assert "update-index" not in src and "subprocess" not in src


def test_the_spec_register_gap_detector_still_names_a_planted_missing_ruling(
        tmp_path, monkeypatch):
    """RED plant for `spec_requirements`' register-scope leg, whose live pin
    moved to [] when CL-12 registered R-CL-27/29/30. Removing R-CL-27 from the
    register must bring it back by name — so the live [] is a reading, not a
    detector that went blind."""
    from adaptive_apex.governance import ruling_register as rr
    from adaptive_apex.health import spec_requirements as sr
    monkeypatch.setattr(rr, "RULINGS",
                        tuple(r for r in rr.RULINGS if r.ruling_id != "R-CL-27"))
    _r, _f, meta = sr.requirements_report("2026-09-18", REPO,
                                          out_path=tmp_path / "sr.json")
    assert meta["register_missing_rcl"] == ["R-CL-27"]
