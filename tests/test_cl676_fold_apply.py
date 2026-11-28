"""CL-676 step 2: the fold applier, PURE and byte-proved (F140; research/R-CL676-close-does-the-fold.md).

Run on the REAL two files at a real commit, read from git, never on a toy copy. Plants (RED with the applier absent,
then by each property): a second application changes nothing; a re-fold to a different value is refused; an edit
outside the fold is caught by the proof; the pin written is the measured one and only the pair moves. Twins: the
applier reproduces, key for key, the fold A9 made by hand at 0cb06c1d; both files keep their line ending (LF blob, CRLF checkout) and still compile.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
HAND_FOLD = "0cb06c1d"          # CL-754 and CL-756 folded by hand, the fold this applier must reproduce
IDREG = "adaptive_apex/governance/id_registry.py"
TESTF = "tests/test_one_register.py"


def _show(rev: str, path: str) -> str:
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{path}"], capture_output=True)
    if r.returncode != 0:
        pytest.skip(f"git cannot read {rev}:{path}")
    return r.stdout.decode("utf-8")


def _fa():
    from adaptive_apex.governance import fold_apply
    return fold_apply


def _note(disp, cluster="F140-CLOSE-COST"):
    from adaptive_apex.governance.fold_note import FoldNote
    return FoldNote(cluster, "A9", 1281, dict(disp))


@pytest.fixture(scope="module")
def before():
    return _show(f"{HAND_FOLD}^", IDREG), _show(f"{HAND_FOLD}^", TESTF)


# ------------------------------------------------------------------ plants
def test_plant_a_second_application_changes_nothing(before):
    fa = _fa()
    note = _note({"754": "DONE", "756": "DONE"})
    r1, t1, applied, skipped = fa.apply_dispositions(note, *before, on="2026-11-17")
    assert applied == ["754", "756"] and skipped == []
    r2, t2, applied2, skipped2 = fa.apply_dispositions(note, r1, t1, on="2026-11-18")
    assert (r2, t2) == (r1, t1) and applied2 == [] and skipped2 == ["754", "756"]


def test_plant_a_refold_to_a_different_value_is_refused(before):
    fa = _fa()
    held = fa.held_dispositions(before[0])
    n = next(k for k, v in held.items() if v == "DONE")
    with pytest.raises(fa.FoldRefused, match=f"CL-{n} is already folded as 'DONE'"):
        fa.apply_dispositions(_note({n: "CR-HARNESS-HYGIENE"}), *before, on="2026-11-17")


def test_plant_an_edit_outside_the_fold_is_caught_by_the_proof(before):
    fa = _fa()
    r, _t, _a, _s = fa.apply_dispositions(_note({"754": "DONE"}), *before, on="2026-11-17")
    inserted = [l for l in r.splitlines() if "CL-754 folded by the close runner" in l or l == '    "754": FOLDED_DONE,']
    fa.prove(before[0], r, inserted=inserted)                          # the honest edit proves
    tampered = r.replace("FOLDED_DONE = ", "FOLDED_DONE  = ", 1)
    with pytest.raises(fa.FoldRefused):
        fa.prove(before[0], tampered, inserted=inserted)
    with pytest.raises(fa.FoldRefused, match="line ending"):
        fa.prove(before[0], r.replace("\n", "\r\n"), inserted=inserted)


def test_plant_the_pin_is_the_measured_one_and_only_the_pair_moves(before):
    fa = _fa()
    _r, t, _a, _s = fa.apply_dispositions(_note({"754": "DONE", "756": "DONE"}), *before, on="2026-11-17")
    measured = {"count": 52, "pin": "9686b36ab04e69a8985854ef0699f6853439f34c", "left": ["754", "756"], "arrived": []}
    out = fa.apply_pin(t, measured, on="2026-11-17", cluster="F140-CLOSE-COST", session="A9", addendum=1281)
    live = [l for l in out.splitlines() if l.startswith(("UNFOLDED_CL_BASELINE = ", "UNFOLDED_CL_VAULT = "))]
    assert live[0].startswith("UNFOLDED_CL_BASELINE = 52   # 2026-11-17 by the F140-CLOSE-COST fold")
    assert "left since the pin 34c67eb: CL-754, CL-756; arrived: none" in live[0]
    assert live[1] == 'UNFOLDED_CL_VAULT = "9686b36ab04e69a8985854ef0699f6853439f34c"'
    assert fa.apply_pin(out, measured, on="2026-11-18", cluster="X", session="Y", addendum=1) == out
    with pytest.raises(fa.FoldRefused, match="full commit id"):
        fa.apply_pin(t, {"count": 52, "pin": "9686b36"}, on="2026-11-17", cluster="F", session="A", addendum=1)


# ------------------------------------------------------------------- twins
def test_twin_reproduces_the_hand_fold_key_for_key(before):
    fa = _fa()
    r, t, _a, _s = fa.apply_dispositions(_note({"754": "DONE", "756": "DONE"}), *before, on="2026-11-17")
    after_r, after_t = _show(HAND_FOLD, IDREG), _show(HAND_FOLD, TESTF)
    assert fa.held_dispositions(r) == fa.held_dispositions(after_r)
    assert fa.folded_ids(t) == fa.folded_ids(after_t)




def test_twin_both_files_keep_their_line_ending_and_compile(before):
    fa = _fa()
    LF, CRLF = "\n", "\r\n"
    for conv in (lambda x: x, lambda x: x.replace(LF, CRLF)):          # the blob (LF) and the checkout (CRLF)
        r0, t0 = conv(before[0]), conv(before[1])
        r, t, _a, _s = fa.apply_dispositions(_note({"754": "DONE", "756": "CR-HARNESS-HYGIENE"}), r0, t0,
                                             on="2026-11-17")
        for old, new in ((r0, r), (t0, t)):
            assert fa.eol(new) == fa.eol(old)
            assert new.count(LF) > old.count(LF)
            assert new.count(CRLF) in (0, new.count(LF)) and (CRLF in old) == (CRLF in new)
            compile(new, "<folded>", "exec")
        assert fa.held_dispositions(r)["756"] == "CR-HARNESS-HYGIENE"
