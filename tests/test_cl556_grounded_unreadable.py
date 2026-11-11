"""CL-556 (F20) — one unreadable line in a store GROUNDED reads must not end
the nightly, and must not be graded as a hallucination either.

The 2026-11-04 machine stop left a 6,720-byte NUL tail on the KC4 pool
(ledger addendum 1069); `kc4_pool_resolver` raised JSONDecodeError at char 0
and took the nightly's GROUNDED step, and every step after it, down with it.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.checkers.grounded import HaltBoard
from adaptive_apex.health.grounded_live import grounded_receipts, grounded_step
from adaptive_apex.health.record_resolvers import kc4_pool_resolver, read_rows

REPO = Path(__file__).resolve().parents[1]


def _jsonl(p: Path, rows, tail: bytes = b""):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as fh:
        for r in rows:
            fh.write((json.dumps(r) + "\n").encode("utf-8"))
        fh.write(tail)


def _estate(root: Path, *, passes, kc4, kc4_tail=b"", passes_tail=b"",
            screened=(("AAA.US", "approved"), ("BBB.US", "approved"))):
    _jsonl(root / "data/loop_state/bg_passes.jsonl", passes, passes_tail)
    _jsonl(root / "data/tester/registry.jsonl", [])
    (root / "data/prospecting").mkdir(parents=True, exist_ok=True)
    (root / "data/prospecting/screen_buckets.json").write_text(json.dumps(
        {"verdicts": [{"instrument": i, "bucket": b} for i, b in screened]}),
        encoding="utf-8")
    _jsonl(root / "data/trials/kc4_pool.jsonl", kc4, kc4_tail)
    (root / "data/health").mkdir(parents=True, exist_ok=True)


def _pass(sid, inst):
    return {"strategy_id": sid, "instrument": inst, "final_pass": True,
            "kc4_pass": True, "screening_note": "PASS-business+index"}


def _kc4(rs):
    return [r for r in rs if "creation.passes.kc4" in r.inputs_note][0]


NUL_TAIL = b"\x00" * 6720          # the 2026-11-04 tail's own size (addendum 1069)


def test_plant_a_nul_tail_on_the_kc4_pool_does_not_end_the_grounded_step(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}], kc4_tail=NUL_TAIL)
    board = HaltBoard(root=str(tmp_path / "data/health"))
    rs, fs = grounded_receipts("2026-11-04", board, str(tmp_path))
    r = _kc4(rs)
    assert r.outcome == "GREEN" and fs == []          # the cited trial is readable
    assert "unreadable" in r.inputs_note and "NUL" in r.inputs_note


def test_twin_a_healthy_pool_reads_exactly_as_before(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}])
    rs, fs = grounded_receipts("2026-11-04", HaltBoard(root=str(tmp_path / "data/health")),
                               str(tmp_path))
    r = _kc4(rs)
    assert r.outcome == "GREEN" and fs == [] and "unreadable" not in r.inputs_note
    assert r.detail.startswith("all 1 citations ground")


def test_a_miss_on_a_damaged_pool_is_amber_never_a_hallucination(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US"), _pass("S-2", "BBB.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}], kc4_tail=NUL_TAIL)
    board = HaltBoard(root=str(tmp_path / "data/health"))
    rs, fs = grounded_receipts("2026-11-04", board, str(tmp_path))
    r = _kc4(rs)
    assert r.outcome == "AMBER" and fs == [] and r.finding_id is None
    assert "S-2" in r.detail and "cannot be told" in r.detail
    assert not board.is_halted("creation.passes.kc4")


def test_a_miss_on_a_healthy_pool_is_still_red_and_halts(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US"), _pass("S-2", "BBB.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}])
    board = HaltBoard(root=str(tmp_path / "data/health"))
    rs, fs = grounded_receipts("2026-11-04", board, str(tmp_path))
    assert _kc4(rs).outcome == "RED" and len(fs) == 1
    assert board.is_halted("creation.passes.kc4")


def test_unreadable_claims_in_the_emitter_store_keep_a_clean_pass_amber(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}],
            passes_tail=b'{"strategy_id": "S-9", "instrum')
    rs, fs = grounded_receipts("2026-11-04", HaltBoard(root=str(tmp_path / "data/health")),
                               str(tmp_path))
    screen = [r for r in rs if r.inputs_note.startswith("emitter=creation.passes ")][0]
    assert screen.outcome == "AMBER" and "bg_passes.jsonl" in screen.detail
    assert "TORN_TAIL" in screen.detail


def test_read_rows_names_each_kind_and_keeps_every_readable_row(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_bytes(b'{"a": 1}\nnot json\n{"a": 2}\n\x00\x00\x00\n{"a": 3}\n{"a": 4')
    got = read_rows(str(p))
    assert [r["a"] for r in got.rows] == [1, 2, 3]
    assert [(u.line, u.kind) for u in got.unreadable] == [
        (2, "UNPARSABLE"), (4, "NUL"), (6, "TORN_TAIL")]
    assert read_rows(str(tmp_path / "absent.jsonl")).exists is False


def test_the_resolver_exposes_what_it_could_not_read(tmp_path):
    p = tmp_path / "kc4.jsonl"
    _jsonl(p, [{"trial_id": "T-1"}], NUL_TAIL)
    res = kc4_pool_resolver(str(p))
    assert res("T-1").exists and not res("T-2").exists
    assert [u.kind for u in res.unreadable] == ["NUL"]


def test_the_step_writes_an_error_receipt_instead_of_raising(tmp_path):
    _estate(tmp_path, passes=[_pass("S-1", "AAA.US")],
            kc4=[{"event": "RESOLVED", "trial_id": "S-1"}])
    (tmp_path / "data/prospecting/screen_buckets.json").write_text('{"verdicts": [', "utf-8")
    rs, fs = grounded_step("2026-11-04", HaltBoard(root=str(tmp_path / "data/health")),
                           str(tmp_path))
    assert len(rs) == 1 and rs[0].outcome == "ERROR" and fs == []
    assert rs[0].question_id == "Q50.G1" and "could not run" in rs[0].detail


def test_the_nightly_calls_the_step_that_cannot_raise():
    src = (REPO / "scripts/run_health_checker.py").read_text(encoding="utf-8")
    called = {n.func.id for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "grounded_step" in called and "grounded_receipts" not in called


# --- the leftover fixed in this build: the screen's namespace (G34) ---------

def _registry_estate(root: Path, inst: str, screened):
    _estate(root, passes=[_pass("HOLD-1", inst)],
            kc4=[{"event": "RESOLVED", "trial_id": "HOLD-1"}], screened=screened)
    _jsonl(root / "data/tester/registry.jsonl", [{"strategy_id": "HOLD-1", "instrument": inst}])


def _registry(rs):
    return [r for r in rs if "tester.registry" in r.inputs_note][0]


def test_plant_a_vendor_suffixed_crypto_claim_grounds_on_its_plain_verdict(tmp_path):
    _registry_estate(tmp_path, "BTC-USD.CC", [("BTC-USD", "approved")])
    board = HaltBoard(root=str(tmp_path / "data/health"))
    rs, fs = grounded_receipts("2026-11-11", board, str(tmp_path))
    r = _registry(rs)
    assert r.outcome == "GREEN" and fs == [] and not board.is_halted("tester.registry")
    assert "BTC-USD.CC->BTC-USD" in r.inputs_note


def test_twin_the_suffix_never_launders_a_rejected_or_unknown_or_equity_claim(tmp_path):
    for inst, screened in (("BTC-USD.CC", [("BTC-USD", "rejected")]),
                           ("ZZZ-USD.CC", [("BTC-USD", "approved")]),
                           ("AMD.US", [("AMD", "approved")])):
        root = tmp_path / inst
        _registry_estate(root, inst, screened)
        rs, _ = grounded_receipts("2026-11-11", HaltBoard(root=str(root / "data/health")), str(root))
        assert _registry(rs).outcome == "RED", inst
