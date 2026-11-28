"""The futures terms-screen arm and the parallel tick (2026-09-04).

Pins: R-CL-21's three conditions ARE the screen; terms-PASS auto-admits
for research/paper with the dossier drafted and the confirmation field
BLANK (money still awaits the operator, per contract); cash-settled or
haram-underlying contracts shelve permanently; missing terms stay
pending, never guessed; and the parallelised tick commits a
byte-identical ledger across two runs — parallel compute, ordered
record.
"""

from __future__ import annotations

import json

from adaptive_apex.prospecting.screening_gate import (
    APPROVED,
    PENDING,
    REJECTED_PERMANENT,
    ScreeningBuckets,
    ScreenOnTouchGate,
    futures_screener_v1,
)

TERMS = {
    "GOLD-DEC26.FUT": {"settlement": "deliverable",
                       "underlying_screen_pass": True,
                       "fully_funded_tradeable": True},
    "SPX-CASH.FUT": {"settlement": "cash_settled",
                     "underlying_screen_pass": True,
                     "fully_funded_tradeable": True},
    "HOGS-DEC26.FUT": {"settlement": "deliverable",
                       "underlying_screen_pass": False,  # pork
                       "fully_funded_tradeable": True},
}


def _gate(tmp_path):
    return ScreenOnTouchGate(ScreeningBuckets(), {
        "futures": futures_screener_v1(
            "2026-12-31", terms_lookup=TERMS,
            review_queue_path=tmp_path / "queue.jsonl",
            dossier_dir=tmp_path / "dossiers"),
    })


def test_compliant_terms_admit_and_draft_the_dossier_unsigned(tmp_path):
    gate = _gate(tmp_path)
    v = gate.route("GOLD-DEC26.FUT", "cme", "futures", on="2026-09-04")
    assert v.bucket == APPROVED and "dossier drafted" in v.basis
    dossier = json.loads((tmp_path / "dossiers" /
                          "futures_GOLD-DEC26.FUT.json"
                          ).read_text(encoding="utf-8"))
    assert all(dossier["conditions"].values())
    assert dossier["operator_confirmation"] is None  # money gate intact
    queue = [json.loads(l) for l in
             (tmp_path / "queue.jsonl").read_text(encoding="utf-8"
                                                  ).splitlines()]
    assert queue[0]["class"] == "futures"
    assert "R-CL-21" in queue[0]["action"]


def test_structural_failures_shelve_permanently(tmp_path):
    gate = _gate(tmp_path)
    cash = gate.route("SPX-CASH.FUT", "cme", "futures", on="2026-09-04")
    assert cash.bucket == REJECTED_PERMANENT
    pork = gate.route("HOGS-DEC26.FUT", "cme", "futures", on="2026-09-04")
    assert pork.bucket == REJECTED_PERMANENT
    assert "underlying_halal" in pork.basis


def test_missing_terms_stay_pending_never_guessed(tmp_path):
    v = _gate(tmp_path).route("MYSTERY.FUT", "cme", "futures",
                              on="2026-09-04")
    assert v.bucket == PENDING and "examinable terms" in v.basis


def test_the_parallel_tick_commits_a_deterministic_ledger(tmp_path):
    """Parallel compute, ordered commit: two fresh runs of the same tick
    over the same inputs must write byte-identical ledgers and tables."""
    from adaptive_apex.prospecting.emission import (
        build_universe_v1, run_tick)
    from adaptive_apex.prospecting.fabric_ledger import FabricLedger
    from adaptive_apex.prospecting.screening_gate import (
        crypto_screener_v1, equity_screener_v1)

    def _series(node):
        base = sum(ord(c) for c in node.instrument) % 7
        out, price = [], 100.0 + base
        for i in range(300):
            price *= 1.001 if (i + base) % 2 else 0.999
            out.append((f"2025-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                        price))
        return out

    outputs = []
    for run in ("a", "b"):
        ledger = FabricLedger(tmp_path / f"led_{run}.jsonl")
        gate = ScreenOnTouchGate(ScreeningBuckets(), {
            "equity": equity_screener_v1(pass_valid_until="2026-12-31"),
            "crypto": crypto_screener_v1(pass_valid_until="2026-12-31"),
        })
        snap = build_universe_v1(version="u1", taken_on="2026-09-04")
        run_tick(snapshot=snap, gate=gate, ledger=ledger,
                 provider=_series, on="2026-09-04",
                 table_path=tmp_path / f"table_{run}.json")
        table = json.loads((tmp_path / f"table_{run}.json"
                            ).read_text(encoding="utf-8"))
        table["ledger_ref"] = "<normalised: the fixture's own filename>"
        outputs.append((
            (tmp_path / f"led_{run}.jsonl").read_text(encoding="utf-8"),
            json.dumps(table, sort_keys=True)))
    assert outputs[0] == outputs[1]
