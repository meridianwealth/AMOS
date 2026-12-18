"""F338 / CL-1427: the P-R28 cold-start seed is applied on every allocating
tick and recorded nowhere.

`scripts/run_prospecting.py` merged the seed's pseudo-evidence into each
patch's evidence with `cold_start.seeded` and handed it to the allocator; the
INDEX_VALUE and FOCUS_DECISION rows that followed carried the merged figures
with no mark of the seed (0 of 4,989 INDEX_VALUE rows on the live ledger to
2026-12-18, research/R-CL1427-cold-start-seed-recorded.md). C-D13's evidence
column is "first-phase rows of fabric_ledger.jsonl", and its Q18 re-arm (a
new asset class entering) left no trace.

Plants are RED on HEAD 57b25495 (no `seeded_and_declared`, no seed clause in
any index basis); twins are GREEN before and after (`seeded` itself, the
measured figures, the seed sizes).
"""

from __future__ import annotations

import json

import pytest


def _ev(patch_id, looks=4, finds=1.0):
    from adaptive_apex.prospecting.attention_index import PatchEvidence
    return PatchEvidence(patch_id=patch_id, looks=looks, finds=finds,
                         spend=float(looks), trials_in_cluster=0)


def _clause(ev):
    named = dict(ev.factor_basis)
    assert "cold_start" in named, ev.factor_basis
    return named["cold_start"]


# --- plants (RED on HEAD) ---------------------------------------------------

def test_plant_every_seeded_patch_declares_what_was_added():
    from adaptive_apex.prospecting.cold_start import (
        SEED_LOOKS, seed_weight_for_class, seeded_and_declared)
    out = seeded_and_declared([_ev("crypto/binance/majors"),
                               _ev("equity/US/large")])
    for ev, cls in zip(out, ("crypto", "equity")):
        text = _clause(ev)
        w = seed_weight_for_class(cls)
        assert text.startswith(f"class {cls} SEEDED")
        assert f"+{w:g} finds" in text
        assert f"+{SEED_LOOKS:g} looks" in text and f"+{SEED_LOOKS:g} spend" in text
        # the effects that fed this class, each with its grade
        assert "trend (A" in text and "breakout (B" in text
        assert "P-R28" in text and "known_knowns.py" in text


def test_plant_the_measured_figures_are_recoverable_from_the_record():
    from adaptive_apex.prospecting.cold_start import seeded_and_declared
    raw = _ev("forex/global/majors", looks=7, finds=2.0)
    ev = seeded_and_declared([raw])[0]
    text = _clause(ev)
    # parse the declared additions back and subtract: the measured evidence
    import re
    m = re.search(r"\+([0-9.]+) finds, \+([0-9.]+) looks, \+([0-9.]+) spend",
                  text)
    assert m, text
    assert ev.finds - float(m.group(1)) == pytest.approx(raw.finds)
    assert ev.looks - float(m.group(2)) == pytest.approx(raw.looks)
    assert ev.spend - float(m.group(3)) == pytest.approx(raw.spend)


def test_plant_a_class_outside_the_vocabulary_leaves_a_trace_naming_the_rearm():
    from adaptive_apex.prospecting.cold_start import seeded_and_declared
    raw = _ev("bond/US/treasury")
    ev = seeded_and_declared([raw])[0]
    text = _clause(ev)
    assert text.startswith("class bond NOT SEEDED")
    assert "ASSET_CLASSES" in text and "C-D13" in text and "Q18" in text
    # nothing measured moved
    assert (ev.looks, ev.finds, ev.spend) == (raw.looks, raw.finds, raw.spend)


def test_plant_a_known_class_with_no_mapped_effect_is_declared_deliberate(
        monkeypatch):
    from adaptive_apex.prospecting import cold_start as cs
    monkeypatch.setattr(cs, "EFFECT_CLASS_MAP",
                        {k: tuple(c for c in v if c != "commodity")
                         for k, v in cs.EFFECT_CLASS_MAP.items()})
    ev = cs.seeded_and_declared([_ev("commodity/global/energy")])[0]
    text = _clause(ev)
    assert text.startswith("class commodity NOT SEEDED")
    assert "deliberate" in text and "C-D13" not in text


def test_plant_the_seed_clause_reaches_the_ledger_rows(tmp_path):
    """End to end through the allocator: every INDEX_VALUE and FOCUS_DECISION
    row's ev_basis carries its patch's seed clause, so C-D13 can be graded
    from fabric_ledger.jsonl alone."""
    from adaptive_apex.prospecting.budget_governor import (
        BudgetGovernor, Envelope)
    from adaptive_apex.prospecting.cold_start import seeded_and_declared
    from adaptive_apex.prospecting.fabric_ledger import (
        BUDGET_TYPES, FabricLedger)
    from adaptive_apex.prospecting.focus_allocator import allocate_attention
    from pathlib import Path
    repo = Path(__file__).resolve().parents[1]
    ledger = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    gov = BudgetGovernor(Envelope.load(
        repo / "data" / "prospecting" / "envelope_phase1.json"))
    ev = seeded_and_declared([_ev("crypto/binance/majors"),
                              _ev("equity/US/large"),
                              _ev("bond/US/treasury")])
    allocate_attention(evidence=ev, governor=gov,
                       spend_so_far={k: 0.0 for k in BUDGET_TYPES},
                       ledger=ledger, on="2026-12-18", tick_id="t1",
                       top_k=2, rotation_seed=0)
    rows = [json.loads(x) for x in
            (tmp_path / "fabric_ledger.jsonl").read_text(
                encoding="utf-8").splitlines() if x.strip()]
    idx = [r for r in rows if r["event"] in ("INDEX_VALUE", "FOCUS_DECISION")]
    assert idx
    for r in idx:
        assert "cold_start: class " in r["ev_basis"], r


def test_plant_the_tick_records_the_seed_through_the_declaring_merge():
    """The loop's only caller merges with `seeded_and_declared`, never the
    unrecorded `seeded`."""
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts"
           / "run_prospecting.py").read_text(encoding="utf-8")
    called = {n.func.id for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "seeded_and_declared" in called
    assert "seeded" not in called


# --- twins (GREEN before and after) -----------------------------------------

def test_twin_seeded_alone_is_the_unchanged_pure_merge():
    from adaptive_apex.prospecting.cold_start import (
        SEED_LOOKS, seed_weight_for_class, seeded)
    raw = _ev("crypto/binance/majors", looks=3, finds=1.0)
    ev = seeded([raw])[0]
    assert ev.looks == raw.looks + int(SEED_LOOKS)
    assert ev.finds == pytest.approx(raw.finds
                                     + seed_weight_for_class("crypto"))
    assert ev.spend == pytest.approx(raw.spend + SEED_LOOKS)
    assert ev.factor_basis == raw.factor_basis


def test_twin_seed_sizes_are_unchanged():
    from adaptive_apex.prospecting.cold_start import (
        GRADE_B_WEIGHT, SEED_FINDS_PER_EFFECT, SEED_LOOKS)
    assert (SEED_FINDS_PER_EFFECT, SEED_LOOKS, GRADE_B_WEIGHT) == \
        (1.0, 10.0, 0.5)
