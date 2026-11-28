"""F170 / CL-687 — a shadow promotion is APPLIED at the next cadence tick.

The spec (`amos_edge_prospecting_v4.yaml`, fabric.shadow_challenge): *"A
shadow patch whose measured yield beats the weakest focused patch by the
pre-registered margin is promoted at the next cadence tick — at most one
shadow promotion per tick, logged with the displaced patch named."* Before
this build the allocator ledgered the promotion and the next tick re-ranked
by the index alone: on the live fabric ledger 0 of 23 promotions with a
later tick entered that tick's focus (measured 2026-11-12, session A4).

The ledger is the carrier (P-R10): the next tick reads the promotion from
the ledger it is handed, so no caller can forget to pass it on.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.focus_allocator import allocate_attention

REPO = Path(__file__).resolve().parents[1]
ZERO = {k: 0.0 for k in BUDGET_TYPES}


def _evidence(with_semis=True):
    # F183 / CL-718: the challenge decides on comparator d (judged passes per
    # attempt, class-shrunk), so each patch carries its pass counts; semis
    # converts (9 in 500) where the weakest focused, health, has none.
    ev = [
        PatchEvidence(patch_id="crypto/global/spot-route", looks=40,
                      finds=12.0, spend=10.0, trials_in_cluster=0,
                      passes=0, pass_attempts=900),
        PatchEvidence(patch_id="equity/US/tech", looks=40, finds=6.0,
                      spend=10.0, trials_in_cluster=0,
                      passes=3, pass_attempts=600),
        PatchEvidence(patch_id="equity/US/health", looks=40, finds=1.0,
                      spend=10.0, trials_in_cluster=0,
                      passes=0, pass_attempts=600),
    ]
    if with_semis:
        # Crowding crushes its index, not its passes: it wins the challenge.
        ev.append(PatchEvidence(patch_id="equity/EU/semis", looks=40,
                                finds=20.0, spend=10.0, trials_in_cluster=0,
                                crowding=0.9, passes=9, pass_attempts=500))
    return ev


def _tick(ledger, tick_id, evidence=None, top_k=3):
    gov = BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))
    return allocate_attention(
        evidence=evidence if evidence is not None else _evidence(),
        governor=gov, spend_so_far=dict(ZERO), ledger=ledger,
        on="2026-11-13", tick_id=tick_id, top_k=top_k, rotation_seed=0)


def _focus_rows(ledger, tick_id):
    return [e for e in FabricLedger.read_all(ledger.path)
            if e.event is FabricEvent.FOCUS_DECISION
            and e.entry_id.startswith(f"{tick_id}-focus-")]


# --- the plant and its twin ------------------------------------------------

def test_plant_a_promotion_enters_the_next_ticks_focus(tmp_path):
    """RED on the unfixed allocator: the promoted patch never enters."""
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    t1 = _tick(ledger, "t1")
    assert t1.promoted == "equity/EU/semis"
    assert t1.displaced == "equity/US/health"
    t2 = _tick(ledger, "t2")
    assert "equity/EU/semis" in t2.focus
    assert "equity/US/health" not in t2.focus
    assert len(t2.focus) == 3  # a promotion replaces; it never widens focus
    rows = {e.patch_id: e for e in _focus_rows(ledger, "t2")}
    assert "equity/EU/semis" in rows and "equity/US/health" not in rows
    why = rows["equity/EU/semis"].reason
    assert "shadow promotion" in why and "t1" in why
    assert "equity/US/health" in why  # the displaced patch is named


def test_twin_with_no_promotion_the_focus_is_top_k_by_index(tmp_path):
    """GREEN twin, same path: no promotion on the ledger, nothing applied."""
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    t1 = _tick(ledger, "t1", evidence=_evidence(with_semis=False))
    assert t1.promoted is None
    t2 = _tick(ledger, "t2", evidence=_evidence(with_semis=False))
    assert t2.focus == t1.focus
    assert t2.applied is None
    assert all(r.reason == "top-k by attention index"
               for r in _focus_rows(ledger, "t2"))


# --- what the mechanism does that the check does not require (R3) ---------

def test_the_promotion_holds_one_tick_then_the_index_governs(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")
    t2 = _tick(ledger, "t2")
    assert t2.applied == "equity/EU/semis"
    assert t2.promoted is None  # health's yield cannot beat semis's
    t3 = _tick(ledger, "t3")
    assert "equity/EU/semis" not in t3.focus
    assert t3.applied is None


def test_the_promotion_survives_a_tick_that_did_not_allocate(tmp_path):
    """A frozen tick writes no FOCUS_DECISION; the next ALLOCATING tick is
    the next cadence tick the spec means."""
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")
    t3 = _tick(ledger, "t3")  # t2 was frozen: nothing written for it
    assert t3.applied == "equity/EU/semis"


def test_a_promoted_patch_absent_this_tick_lapses_on_the_record(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")
    t2 = _tick(ledger, "t2", evidence=_evidence(with_semis=False))
    assert t2.applied is None
    assert "equity/US/health" in t2.focus
    notes = [r.reason for r in _focus_rows(ledger, "t2")]
    assert any("lapsed" in n and "equity/EU/semis" in n and "t1" in n
               for n in notes)


def test_displaced_already_out_takes_the_weakest_slot_and_names_it(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")  # top-3: semis promoted over health
    # At top-2 the index alone already leaves health out, so the named
    # displaced patch holds no slot: the promotion takes the weakest
    # index-focused slot (tech) and the row names the patch it actually
    # replaced.
    t2 = _tick(ledger, "t2", top_k=2)
    assert t2.applied == "equity/EU/semis"
    assert t2.focus == ("crypto/global/spot-route", "equity/EU/semis")
    rows = {e.patch_id: e for e in _focus_rows(ledger, "t2")}
    assert set(rows) == set(t2.focus)
    why = rows["equity/EU/semis"].reason
    assert "in place of equity/US/tech" in why and "equity/US/health" in why
    # The frontier still holds every unfocused patch: nothing drops.
    assert ({e.patch_id for e in t2.frontier.entries} | set(t2.focus)
            == {e.patch_id for e in _evidence()})
    fr = {e.patch_id: e for e in t2.frontier.entries}
    assert "shadow promotion" in fr["equity/US/tech"].ev_note


def test_a_promoted_patch_already_focused_by_the_index_changes_nothing(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")
    ev = _evidence()
    ev[3] = PatchEvidence(patch_id="equity/EU/semis", looks=40, finds=20.0,
                          spend=10.0, trials_in_cluster=0,
                          passes=9, pass_attempts=500)  # crowding gone
    t2 = _tick(ledger, "t2", evidence=ev)
    assert "equity/EU/semis" in t2.focus
    assert t2.applied is None
    rows = {e.patch_id: e for e in _focus_rows(ledger, "t2")}
    assert "already focused by the index" in rows["equity/EU/semis"].reason


def test_the_promoted_slot_is_authorised_by_the_governor_like_any_other(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(ledger, "t1")
    _tick(ledger, "t2")
    row = {e.patch_id: e for e in _focus_rows(ledger, "t2")}["equity/EU/semis"]
    assert row.findings.startswith("governor: ")
    assert row.expected_value is not None and row.ev_basis
