"""F71 / CL-221: the owner map of the futures permission, pinned while R-CL221-1 stands.

Research only (research/R-F71-permission-owners-and-authority.md section 1). R-CL221-1 (ledger addendum
1060) (ii): "futures contracts are outside the scope, so the pre-trade gate's refusal of the future type
governs in effect and no code, schedule, universe entry or research series for a futures contract is
admitted to the hunt, the forward stage or the live path". This file decides nothing about futures. It reads
the code owners the note's step 4 named and fails if one of them starts to admit a futures contract while the
ruling stands, so the change is seen and taken to the occasion the ruling names, never made quietly.

Planted run (CL-888): each reader is run on a planted world first, where the owner ADMITS futures, and must
read that world as admitting (RED); then on the live code, which must read as refusing (GREEN). Retire this
file deliberately, by dated note, when Hussain rules the owner question at R-CL221-1 (iii)'s occasion.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from adaptive_apex.compliance import crypto_screening
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.compliance.universe import AssetClass, InstrumentSpec

REPO = Path(__file__).resolve().parents[1]
DERIVATIVE_TYPES = ("future", "perpetual", "option", "cfd", "swap")
SCREENER = "futures_screener_v1"
DEFINED_IN = "adaptive_apex/prospecting/screening_gate.py"


class _EligibleRegistry:
    """Resolves every instrument eligible, so the gate's type rule is the only thing left to read."""

    def resolve(self, *, asset_id, venue, as_of):
        return SimpleNamespace(may_open_new=True, effective_status=None)


def _spec(instrument_type: str) -> InstrumentSpec:
    return InstrumentSpec(symbol="BTC-USD", asset_class=list(AssetClass)[0], instrument_type=instrument_type,
                          venue="kraken", sharia_approved=True)


def _gate_admits(gate: ShariaComplianceGate, instrument_type: str) -> bool:
    return gate.evaluate(_spec(instrument_type), as_of=date(2026, 12, 2)).reason != "PROHIBITED_INSTRUMENT_TYPE"


def _callers(root: Path, name: str, defined_in: str) -> list:
    """Every .py under adaptive_apex/, scripts/, tools/ that names `name`, other than its own module."""
    hits = []
    for sub in ("adaptive_apex", "scripts", "tools"):
        for p in sorted((root / sub).rglob("*.py")):
            rel = p.relative_to(root).as_posix()
            if rel == defined_in:
                continue
            if re.search(rf"\b{re.escape(name)}\b", p.read_text(encoding="utf-8", errors="replace")):
                hits.append(rel)
    return hits


def test_plant_a_gate_that_admits_futures_reads_as_admitting():
    """RED plant: a gate whose prohibited set lost the future type must be read as admitting it."""
    gate = ShariaComplianceGate(registry=_EligibleRegistry())
    gate.PROHIBITED_INSTRUMENT_TYPES = {"cfd", "swap"}
    assert _gate_admits(gate, "future")
    assert _gate_admits(gate, "perpetual")


def test_the_pre_trade_gate_refuses_every_derivative_type():
    """GREEN twin, O3: the live gate refuses each derivative type before any class sign-off is read."""
    gate = ShariaComplianceGate(registry=_EligibleRegistry())
    for t in DERIVATIVE_TYPES:
        assert not _gate_admits(gate, t), t
    assert _gate_admits(gate, "spot")


def test_the_crypto_screen_keeps_futures_and_perpetuals_outside_the_ring_fence():
    """O4: the crypto screen's ring fence names futures and perpetuals as not approved."""
    assert "futures" in crypto_screening.OUTSIDE_RING_FENCE
    assert "perpetuals" in crypto_screening.OUTSIDE_RING_FENCE


def test_plant_a_wired_futures_screener_is_seen(tmp_path):
    """RED plant: the caller scan must see a module that wires the futures screener."""
    (tmp_path / "adaptive_apex" / "prospecting").mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "tools").mkdir()
    (tmp_path / DEFINED_IN).write_text(f"def {SCREENER}():\n    pass\n", encoding="utf-8")
    (tmp_path / "scripts" / "loop.py").write_text(
        f"from adaptive_apex.prospecting.screening_gate import {SCREENER}\n", encoding="utf-8")
    assert _callers(tmp_path, SCREENER, DEFINED_IN) == ["scripts/loop.py"]


def test_the_futures_screener_stays_unwired():
    """GREEN twin, O6: `futures_screener_v1` would admit futures to research and paper under R-CL-21's text.
    R-CL221-1 (ii) admits no futures research series, so it must have no production caller while the
    ruling stands. A caller appearing is the question for the occasion, not a quiet change."""
    assert (REPO / DEFINED_IN).read_text(encoding="utf-8").count(f"def {SCREENER}(") == 1
    assert _callers(REPO, SCREENER, DEFINED_IN) == []
