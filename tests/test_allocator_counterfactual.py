"""F18 — the structured counterfactual allocation table.

Proved on PLANTED batches because there are none: the live telemetry store
carried 13,446 rows and zero `ALLOC-` batches when this was built, and a build
is not blocked on evidence that does not exist yet.

The load-bearing tests are the two that keep the derivation honest: that a
remainder in an already-full class is reported UNDERIVABLE rather than as a
near miss of zero, and that the constant prose field is detected rather than
decorated.
"""
from __future__ import annotations

import io
import json
import os

import pytest

from adaptive_apex.testing import allocator_counterfactual as ac
from adaptive_apex.testing.telemetry_store import write_batch


def _batch(table, batch_id="ALLOC-2026-10-01-weekly", prose="p"):
    return {"shape": "batch", "batch_id": batch_id,
            "decided_on": "2026-10-01", "candidate_table": table,
            "counterfactual_allocation": prose}


# -------------------------------------------------- the live-store premise

def test_the_live_store_still_carries_no_alloc_batch():
    """The premise this build rests on, asserted against the file rather than
    recalled. If a batch ever appears, this fails and the derivation should be
    run against the real thing — which is the point of pinning it."""
    path = "data/tester/telemetry.jsonl"
    if not os.path.exists(path):
        pytest.skip("telemetry store absent")
    n = batches = 0
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            n += 1
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("shape") == "batch":
                batches += 1
    assert n > 10000, n
    assert batches == 0, (
        f"{batches} ALLOC- batch(es) now exist. Run `summarise` over the real "
        "batches and re-read this build's planted proof against them")


# ------------------------------------------------------- the honest split

def test_a_remainder_in_an_ALREADY_FULL_class_is_UNDERIVABLE_not_a_zero_margin():
    """The load-bearing one. A class this batch filled nothing in was already
    full, so no contest happened; the counterfactual is the incumbent contest,
    and no incumbent is ever scored at decision time. Reporting a margin here
    would invent a comparison the record cannot support."""
    b = _batch([
        {"strategy_id": "S1", "slot_class": "core", "outcome": "remainder_T1",
         "score": 0.9, "reason": "no vacancy; hysteresis inactive"},
        {"strategy_id": "S2", "slot_class": "core", "outcome": "remainder_T1",
         "score": 0.4, "reason": "no vacancy; hysteresis inactive"},
    ])
    d = ac.derive(b)
    core = d["classes"]["core"]
    assert core["contested"] is False
    assert core["closest_margin"] is None
    assert core["underivable"] == 2
    for e in core["near_misses"]:
        assert e["counterfactual"] == "UNDERIVABLE"
        assert e["margin"] is None
        assert "incumbents as strategy" in e["why"]
    assert d["derivable"] == 0 and d["underivable"] == 2


def test_a_remainder_in_a_class_this_batch_FILLED_carries_a_real_margin():
    """Where the batch filled a slot, the loser was scored against the winners
    and the margin against the lowest filled score is derivable."""
    b = _batch([
        {"strategy_id": "W1", "slot_class": "core", "outcome": "filled",
         "score": 0.80},
        {"strategy_id": "W2", "slot_class": "core", "outcome": "filled",
         "score": 0.70},
        {"strategy_id": "L1", "slot_class": "core", "outcome": "remainder_T1",
         "score": 0.65, "reason": "class cap 2, occupied 2: no vacancy"},
        {"strategy_id": "L2", "slot_class": "core", "outcome": "remainder_T1",
         "score": 0.10, "reason": "class cap 2, occupied 2: no vacancy"},
    ])
    core = ac.derive(b)["classes"]["core"]
    assert core["contested"] is True
    assert core["lowest_filled_score"] == 0.70
    assert core["closest_margin"] == pytest.approx(0.05)
    assert [e["strategy_id"] for e in core["near_misses"]] == ["L1", "L2"]
    assert core["near_misses"][0]["margin"] == pytest.approx(0.05)
    assert core["near_misses"][1]["margin"] == pytest.approx(0.60)
    assert core["underivable"] == 0


def test_near_misses_are_ordered_by_score_so_the_closest_reads_first():
    b = _batch([
        {"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 1.0},
        {"strategy_id": "A", "slot_class": "c", "outcome": "remainder_T1", "score": 0.1},
        {"strategy_id": "B", "slot_class": "c", "outcome": "remainder_T1", "score": 0.9},
    ])
    ids = [e["strategy_id"] for e in ac.derive(b)["classes"]["c"]["near_misses"]]
    assert ids == ["B", "A"]


def test_an_unscored_remainder_is_UNDERIVABLE_rather_than_a_zero_margin():
    """A candidate with no score is not a near miss of zero. The scheduler
    writes no score on ineligible rows, and a malformed remainder must not
    borrow one."""
    b = _batch([
        {"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 1.0},
        {"strategy_id": "X", "slot_class": "c", "outcome": "remainder_T1"},
    ])
    e = ac.derive(b)["classes"]["c"]["near_misses"][0]
    assert e["counterfactual"] == "UNDERIVABLE" and e["margin"] is None
    assert "not a near miss of zero" in e["why"]


def test_the_other_outcomes_are_counted_and_never_scored_as_near_misses():
    """Pinned, parked and ineligible candidates did not lose a contest and
    must not appear as near misses."""
    b = _batch([
        {"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 1.0},
        {"strategy_id": "P", "slot_class": "c", "outcome": "pinned", "reason": "r"},
        {"strategy_id": "K", "slot_class": "c", "outcome": "parked", "reason": "r"},
        {"strategy_id": "I", "slot_class": "c", "outcome": "ineligible", "reason": "r"},
    ])
    c = ac.derive(b)["classes"]["c"]
    assert c["near_misses"] == []
    assert (c["pinned"], c["parked"], c["ineligible"]) == (1, 1, 1)


def test_classes_are_kept_apart():
    b = _batch([
        {"strategy_id": "W", "slot_class": "core", "outcome": "filled", "score": 0.9},
        {"strategy_id": "L", "slot_class": "core", "outcome": "remainder_T1", "score": 0.8},
        {"strategy_id": "Z", "slot_class": "satellite", "outcome": "remainder_T1", "score": 0.95},
    ])
    d = ac.derive(b)
    assert d["classes"]["core"]["closest_margin"] == pytest.approx(0.1)
    # the satellite class filled nothing, so its remainder is UNDERIVABLE —
    # it must NOT borrow core's lowest filled score
    assert d["classes"]["satellite"]["closest_margin"] is None
    assert d["classes"]["satellite"]["underivable"] == 1


# ----------------------------------------------------- the constant prose

def test_a_prose_field_identical_across_batches_is_detected_as_CONSTANT():
    """`scheduler` passes an unconditional literal, so every batch would carry
    the same sentence. `write_batch`'s own guard checks only that the field is
    non-empty, which a literal satisfies — nothing else can see this."""
    same = ("hysteresis inactive: with contests enabled the top remainder "
            "scores would have challenged the incumbents")
    v = ac.prose_variation([_batch([{"slot_class": "c", "outcome": "filled"}],
                                   prose=same) for _ in range(5)])
    assert v["batches"] == 5 and v["distinct"] == 1
    assert v["constant"] is True
    assert "carries no information" in v["note"]


def test_a_varying_prose_field_is_not_flagged():
    v = ac.prose_variation([
        _batch([{"slot_class": "c", "outcome": "filled"}], prose="a"),
        _batch([{"slot_class": "c", "outcome": "filled"}], prose="b")])
    assert v["distinct"] == 2 and v["constant"] is False


def test_one_batch_alone_cannot_be_called_constant():
    """A single batch's prose is not evidence of a constant — the claim needs
    at least two to compare."""
    v = ac.prose_variation([_batch([{"slot_class": "c", "outcome": "filled"}],
                                   prose="only one")])
    assert v["batches"] == 1 and v["constant"] is False


def test_the_derivation_does_not_READ_the_prose_field():
    """Deriving from the constant would import the defect. The same table with
    two different prose values must derive identically."""
    table = [{"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 1.0},
             {"strategy_id": "L", "slot_class": "c", "outcome": "remainder_T1", "score": 0.5}]
    a = ac.derive(_batch(table, prose="one sentence"))
    b = ac.derive(_batch(table, prose="an entirely different sentence"))
    assert a == b


# ------------------------------------------------------------- the guards

def test_a_batch_with_no_candidate_table_is_REFUSED():
    """`write_batch` refuses to write one; this refuses to summarise one. A
    summary of a misread batch is worse than none."""
    with pytest.raises(ac.CounterfactualRefused, match="no candidate table"):
        ac.derive({"batch_id": "ALLOC-x", "candidate_table": []})
    with pytest.raises(ac.CounterfactualRefused):
        ac.derive({"batch_id": "ALLOC-x"})


def test_no_batches_reads_as_an_explicit_ABSENCE_not_a_healthy_zero():
    s = ac.summarise([])
    assert s["batches"] == 0 and s["derived"] == []
    assert "not an allocation that went well" in s["note"]


def test_the_basis_says_DERIVED_and_says_the_prose_is_not_read():
    d = ac.derive(_batch([{"strategy_id": "W", "slot_class": "c",
                           "outcome": "filled", "score": 1.0}]))
    assert "DERIVED" in d["basis"]
    assert "prose field is NOT read" in d["basis"]
    assert "not a claim" in d["not_a_claim"].lower()


def test_the_derivation_is_deterministic():
    b = _batch([{"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 1.0},
                {"strategy_id": "L", "slot_class": "c", "outcome": "remainder_T1", "score": 0.5}])
    assert ac.derive(b) == ac.derive(b)


# ------------------------------- proved against a REAL write_batch row

def test_it_derives_from_a_row_the_real_writer_produced(tmp_path):
    """End to end through `telemetry_store.write_batch`, so the derivation is
    reading the shape the scheduler actually writes rather than a shape this
    test invented."""
    p = tmp_path / "telemetry.jsonl"
    row = write_batch(
        p, batch_id="ALLOC-2026-10-01-weekly", decided_on="2026-10-01",
        candidate_table=[
            {"strategy_id": "W1", "slot_class": "core", "outcome": "filled",
             "score": 0.8},
            {"strategy_id": "L1", "slot_class": "core", "outcome": "remainder_T1",
             "score": 0.75, "reason": "class cap 1, occupied 1: no vacancy"},
        ],
        pins=[], parks=[],
        counterfactual_allocation="hysteresis inactive: the top remainder "
                                  "scores would have challenged the incumbents",
        hysteresis_holds=[], near_miss_dials=[], channel_silence=[],
        envelope_version="v1", thresholds_version="t1")
    d = ac.derive(row)
    assert d["batch_id"] == "ALLOC-2026-10-01-weekly"
    assert d["classes"]["core"]["closest_margin"] == pytest.approx(0.05)
    assert d["derivable"] == 1 and d["underivable"] == 0
    # and the summary over the one real row flags nothing as constant yet
    assert ac.summarise([row])["prose"]["constant"] is False


def test_a_NEGATIVE_margin_is_kept_and_EXPLAINS_itself():
    """Found by running the MC gate, not by reading the scheduler. `schedule`
    recomputes every score through `rho_after_fill` after each addition, so a
    winner's score is the one it had when it was taken while a remainder's is
    the one it had at the end — a remainder can therefore end ABOVE a candidate
    already given a slot. That is a real statement about the fill ORDER, and
    clamping it to zero would hide it. The first spelling of the gate's own
    invariant asserted non-negativity and went RED on the clean run: the module
    was right and the invariant was wrong."""
    b = _batch([
        {"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 0.50},
        {"strategy_id": "L", "slot_class": "c", "outcome": "remainder_T1",
         "score": 0.80, "reason": "no vacancy"},
    ])
    e = ac.derive(b)["classes"]["c"]["near_misses"][0]
    assert e["counterfactual"] == "LOST_ON_SCORE"
    assert e["margin"] == pytest.approx(-0.30)
    assert "NEGATIVE margin" in e["why"]
    assert "rho_after_fill" in e["why"], (
        "a negative margin that does not say why reads as an arithmetic bug")


def test_a_non_negative_margin_carries_no_negative_explanation():
    b = _batch([
        {"strategy_id": "W", "slot_class": "c", "outcome": "filled", "score": 0.80},
        {"strategy_id": "L", "slot_class": "c", "outcome": "remainder_T1",
         "score": 0.50, "reason": "no vacancy"},
    ])
    e = ac.derive(b)["classes"]["c"]["near_misses"][0]
    assert e["margin"] == pytest.approx(0.30)
    assert "NEGATIVE" not in e["why"]


# ------------------------- the requirement stated at the seam (F18 follow-on)

def test_the_scheduler_states_the_incumbent_requirement_at_its_own_seam():
    """F18's follow-on, 2026-10-01. `allocate` has NO production caller — only
    `tests/test_scheduler.py` — so there is no caller contract to change and
    changing the signature now would be designing against an imaginary caller.
    The requirement is recorded where the future caller will meet it instead,
    and this pin keeps it there."""
    from adaptive_apex.testing.scheduler import allocate
    doc = allocate.__doc__ or ""
    assert "IDs only" in doc, (
        "the seam must say WHY the incumbent contest is underivable")
    assert 'outcome="incumbent"' in doc, (
        "the seam must say what the future caller has to record")
    assert "no production caller today" in doc, (
        "a reader must not take the scheduler for a running thing")


def test_the_underivable_reason_and_the_seam_agree_on_the_cause():
    """The reason the derivation prints and the requirement the scheduler
    states must name the same cause, or one of them has drifted."""
    from adaptive_apex.testing.scheduler import allocate
    assert "incumbents as strategy" in ac.NO_INCUMBENT_SCORES
    assert "no incumbent is ever scored at decision time" in (allocate.__doc__ or "")
