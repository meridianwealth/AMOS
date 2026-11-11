"""I13 HC-GROUNDED-PASS — the nightly grounds the estate's real citations
through the existing resolvers; a planted bad citation is caught.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.checkers.grounded import HaltBoard
from adaptive_apex.health.grounded_live import grounded_receipts, live_emitters

REPO = Path(__file__).resolve().parents[1]


def _jsonl(p: Path, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _estate(root: Path, *, passes, registry, screened, kc4):
    _jsonl(root / "data/loop_state/bg_passes.jsonl", passes)
    _jsonl(root / "data/tester/registry.jsonl", registry)
    (root / "data/prospecting").mkdir(parents=True, exist_ok=True)
    (root / "data/prospecting/screen_buckets.json").write_text(json.dumps(
        {"verdicts": [{"instrument": i, "bucket": b, "basis": "planted"} for i, b in screened]}),
        encoding="utf-8")
    _jsonl(root / "data/trials/kc4_pool.jsonl", kc4)
    (root / "data/health").mkdir(parents=True, exist_ok=True)


def _pass(sid, inst, kc4=True):
    return {"strategy_id": sid, "instrument": inst, "final_pass": True, "kc4_pass": kc4,
            "screening_note": "catalogue discovery (addendum 231): PASS-business+index"}


def test_real_claims_ground_and_the_hand_registered_row_is_set_aside_by_name(tmp_path):
    _estate(tmp_path,
            passes=[_pass("S-1", "AAA.US"), _pass("S-2", "BBB.US")],
            registry=[{"strategy_id": "S-1", "instrument": "AAA.US"},
                      {"strategy_id": "BH-ISUS-001", "instrument": "ISUS"}],
            screened=[("AAA.US", "approved"), ("BBB.US", "approved")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}, {"event": "RESOLVED", "trial_id": "S-2"}])
    rs, fs = grounded_receipts("2026-10-03", HaltBoard(root=str(tmp_path / "data/health")), str(tmp_path))
    assert [r.outcome for r in rs] == ["GREEN", "GREEN", "GREEN"] and fs == []
    reg = [r for r in rs if "tester.registry" in r.inputs_note][0]
    assert "set aside" in reg.inputs_note and "BH-ISUS-001 (ISUS)" in reg.inputs_note
    assert "citations=1" in reg.inputs_note              # the benchmark is not cited


def test_a_pass_on_a_rejected_instrument_is_red_and_halts_the_emitter(tmp_path):
    _estate(tmp_path,
            passes=[_pass("S-1", "AAA.US"), _pass("S-2", "HARAM.US")],
            registry=[], screened=[("AAA.US", "approved"), ("HARAM.US", "rejected")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}, {"event": "RESOLVED", "trial_id": "S-2"}])
    board = HaltBoard(root=str(tmp_path / "data/health"))
    rs, fs = grounded_receipts("2026-10-03", board, str(tmp_path))
    screen = [r for r in rs if r.inputs_note.startswith("emitter=creation.passes ")][0]
    assert screen.outcome == "RED" and "HARAM.US.bucket: cited 'approved', record holds 'rejected'" in screen.detail
    assert board.is_halted("creation.passes") and len(fs) == 1 and fs[0].lens == "GROUNDED"


def test_a_pass_claiming_an_unregistered_kc4_trial_is_red(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US"), _pass("S-GHOST", "AAA.US")],
            registry=[], screened=[("AAA.US", "approved")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}])
    rs, fs = grounded_receipts("2026-10-03", HaltBoard(root=str(tmp_path / "data/health")), str(tmp_path))
    kc = [r for r in rs if "creation.passes.kc4" in r.inputs_note][0]
    assert kc.outcome == "RED" and "S-GHOST: cited record does not exist" in kc.detail


def test_an_absent_store_or_no_claim_is_unmeasured_not_green(tmp_path):
    (tmp_path / "data/health").mkdir(parents=True)
    rs, fs = grounded_receipts("2026-10-03", HaltBoard(root=str(tmp_path / "data/health")), str(tmp_path))
    assert all(r.outcome == "SKIPPED" and "UNMEASURED" in r.detail for r in rs) and fs == []
    _estate(tmp_path / "b", passes=[], registry=[], screened=[], kc4=[])
    rs, _ = grounded_receipts("2026-10-03", HaltBoard(root=str(tmp_path / "b/data/health")), str(tmp_path / "b"))
    assert all(r.outcome == "SKIPPED" for r in rs) and any("made no claim" in r.detail for r in rs)


def test_the_nightly_grounds_the_live_emitters_not_a_constant():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    consts = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
              and getattr(n.func, "id", "") == "Citation"
              and n.args and isinstance(n.args[0], ast.Constant)]
    assert consts == [], "a Citation built from a literal record id is the constant back"
    names = [getattr(n.func, "id", "") for n in ast.walk(tree) if isinstance(n, ast.Call)]
    # CL-556 (2026-11-11): the nightly reaches grounded_receipts through
    # grounded_step, the step that cannot end the run; still exactly one call.
    assert names.count("grounded_step") == 1 and names.count("grounded_receipts") == 0
    emitters = {e.name for e in live_emitters(str(REPO))}
    assert emitters == {"creation.passes", "creation.passes.kc4", "tester.registry"}
