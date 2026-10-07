"""`X24`'s break-test record — the two guesses made measurable, and the §25
ordering that makes the measurement admissible.

WHY THIS EXISTS
================
`scripts/mc_breaktest_lens.py` measured a claim-type-keyed break-test lens
better than a fixed list — 86.6% on 6.1 items against 84.1% on 12 — inside
two bounds it could not measure: the lens is only justified above **6% skim**
and is **worse than the fixed list above 20% misclassification**. Both
numbers were the agent's: 6% chosen a priori, and the 34-fault claim-type
mapping written after the fact by the same agent whose judgement it was
measuring.

Hussain, 2026-10-06: *"how do we eliminate the guess part?"* — by recording
both prospectively, which is ARCH-06 §25's own rule.

WHAT IS PINNED
===============
That the two rates come from the RECORD and not from an opinion; that a row
written in an order §25 refuses is refused HERE rather than counted; and that
both rates read UNMEASURED below the ruled floor rather than printing a
number nobody can stand behind.
"""
from __future__ import annotations

import inspect

import pytest

from adaptive_apex.research import breaktest_record as br

CLAIM = "the as_of coercion holds for every run_on shape the loop can pass"


def _presc(tid="T1", claim_type="BUILD", seq=1):
    return br.prescribe(tid, claim=CLAIM, claim_type=claim_type, seq=seq)


# --------------------------------------------------------------------------
# §25's ORDERING — the thing that makes any of this evidence
# --------------------------------------------------------------------------

def test_a_performed_row_without_a_prescription_is_refused():
    """§25: *"A run for which no prediction was registered before it started
    … is NOT ADMISSIBLE as evidence."*"""
    with pytest.raises(br.BreakTestRecordMisuse) as e:
        br.check_order([], {"kind": br.PERFORMED, "test_id": "T1"})
    assert "no prescription" in str(e.value)


def test_a_caught_row_without_a_prescription_is_refused():
    with pytest.raises(br.BreakTestRecordMisuse):
        br.check_order([], {"kind": br.CAUGHT, "test_id": "T1"})


def test_a_SECOND_prescription_for_one_test_is_refused():
    """**The clause that matters most.** §25 refuses a prediction *"written
    after the result was known"*, and the way that happens in practice is
    not a forged timestamp — it is a prescription quietly rewritten once the
    answer is in hand. A new test id is the honest route and the first row
    stays standing."""
    rows = [_presc().row()]
    with pytest.raises(br.BreakTestRecordMisuse) as e:
        br.check_order(rows, {"kind": br.PRESCRIBED, "test_id": "T1"})
    assert "after the result was known" in str(e.value)


def test_a_claim_too_vague_to_be_wrong_is_refused():
    """§25's own words. A claim nobody could later falsify is not a
    prediction, however many rows it generates."""
    with pytest.raises(br.BreakTestRecordMisuse) as e:
        br.prescribe("T", claim="it works", claim_type="BUILD", seq=1)
    assert "too vague to be wrong" in str(e.value)


def test_an_undeclared_claim_type_is_refused_rather_than_defaulted():
    """No default: an unrecognised type must not silently receive the
    universal items and read as a full prescription."""
    with pytest.raises(br.BreakTestRecordMisuse) as e:
        br.prescribed_items("PROBABLY-FINE")
    assert "is not one of" in str(e.value)


# --------------------------------------------------------------------------
# THE UNIVERSAL ITEMS ARE UNSKIPPABLE BY CONSTRUCTION
# --------------------------------------------------------------------------

@pytest.mark.parametrize("claim_type", br.CLAIM_TYPES)
def test_every_prescription_carries_all_four_universal_items(claim_type):
    """The measurement's own condition: the four universals catch 39.4%
    alone, and the policy is only adopted with them unskippable. Here that
    is structural — no claim type can produce a prescription without them."""
    items = br.prescribed_items(claim_type)
    for u in br.UNIVERSAL_ITEMS:
        assert u in items, f"{claim_type} dropped {u!r}"


def test_a_claim_type_adds_strictly_to_the_universal_four():
    """If a type added nothing, keying on it would be free and the
    comparison in the gate would be measuring nothing."""
    for claim_type in br.CLAIM_TYPES:
        assert len(br.prescribed_items(claim_type)) > len(br.UNIVERSAL_ITEMS)


# --------------------------------------------------------------------------
# THE SKIM RATE **IS** THE GAP, not an estimate of it
# --------------------------------------------------------------------------

def test_the_skim_rate_is_prescribed_minus_performed():
    """Not a model of skimming — the difference between what the lens asked
    for and what was done. 30 tests of 7 items with 2 skipped each."""
    rows = []
    for i in range(30):
        p = _presc(f"T{i}", seq=i * 2)
        rows.append(p.row())
        rows.append({"kind": br.PERFORMED, "test_id": f"T{i}",
                     "items": list(p.items[:5]), "seq": i * 2 + 1})
    r = br.rates(rows)
    assert r.tests == 30
    assert r.prescribed_items == 30 * 7
    assert r.skipped_items == 30 * 2
    assert r.skim_rate == pytest.approx(2 / 7)


def test_a_test_that_performed_everything_contributes_zero_skim():
    rows = []
    for i in range(30):
        p = _presc(f"T{i}", seq=i)
        rows.append(p.row())
        rows.append({"kind": br.PERFORMED, "test_id": f"T{i}",
                     "items": list(p.items), "seq": i})
    assert br.rates(rows).skim_rate == 0.0


# --------------------------------------------------------------------------
# MISCLASSIFICATION IS KEYED ON THE REAL CATCHER
# --------------------------------------------------------------------------

def test_misclassification_counts_a_catcher_outside_the_prescription():
    """**This is the half that removes the agent's opinion.** The claim type
    is not graded by asking whether it looks right; it is graded by whether
    the thing that ACTUALLY caught the fault was in what that type
    prescribed."""
    rows = []
    for i in range(30):
        p = _presc(f"T{i}", claim_type="BUILD", seq=i)
        rows.append(p.row())
        # a third of them caught by an item BUILD does not prescribe
        catcher = ("read the code, not the document" if i % 3 == 0
                   else "vary the world size")
        rows.append({"kind": br.CAUGHT, "test_id": f"T{i}",
                     "caught_by": catcher, "seq": i})
    r = br.rates(rows)
    assert r.faults_found == 30
    assert r.misclassified == 10
    assert r.misclassification_rate == pytest.approx(1 / 3)
    assert any("BUILD" in u for u in r.unmapped_catchers)


def test_a_catcher_inside_the_prescription_is_not_a_misclassification():
    rows = []
    for i in range(30):
        p = _presc(f"T{i}", seq=i)
        rows.append(p.row())
        rows.append({"kind": br.CAUGHT, "test_id": f"T{i}",
                     "caught_by": p.items[0], "seq": i})
    assert br.rates(rows).misclassification_rate == 0.0


# --------------------------------------------------------------------------
# THE FLOOR, AND THE DECLARED LOWER BOUND
# --------------------------------------------------------------------------

def test_both_rates_read_UNMEASURED_below_the_ruled_floor():
    """The Z01 lesson: `evidence_sizing` exists because capital *"STEPS from
    zero to the full ruled fraction at one count"*. A rate on four
    observations is that same cliff, so it is not reported at all."""
    p = _presc()
    rows = [p.row(),
            {"kind": br.PERFORMED, "test_id": "T1", "items": [], "seq": 2},
            {"kind": br.CAUGHT, "test_id": "T1", "caught_by": "x", "seq": 3}]
    r = br.rates(rows)
    assert r.skim_rate is None and r.misclassification_rate is None
    assert "UNMEASURED" in r.summary()
    assert br.OBSERVATION_FLOOR == 30


def test_the_summary_declares_both_thresholds_and_the_lower_bound():
    """The numbers are useless without the two bounds they are judged
    against, and the misclassification rate is over DISCOVERED faults only —
    a rate that looks complete and is not is worse than a declared gap."""
    s = br.rates([]).summary()
    assert "6%" in s and "20%" in s
    assert "LOWER BOUND" in s


def test_rows_with_no_matching_prescription_are_ignored_not_counted():
    """A store may hold another track's rows. They must not silently enter
    either denominator."""
    rows = [{"kind": br.PERFORMED, "test_id": "someone-else", "items": ["x"]},
            {"kind": br.CAUGHT, "test_id": "someone-else", "caught_by": "x"}]
    r = br.rates(rows)
    assert r.tests == 0 and r.faults_found == 0 and r.prescribed_items == 0


# --------------------------------------------------------------------------
# DETERMINISM
# --------------------------------------------------------------------------

def test_the_module_reads_no_clock():
    """CLAUDE.md: never read the wall clock inside a decision path — thread
    it as a parameter. The sequence is a parameter here, and `seq` is what
    orders the rows."""
    src = inspect.getsource(br)
    for forbidden in ("datetime.now", "date.today", "time.time", "utcnow"):
        assert forbidden not in src, f"{forbidden} is a clock read"


def test_rates_is_pure_and_order_independent_given_seq():
    rows = []
    for i in range(30):
        p = _presc(f"T{i}", seq=i)
        rows.append(p.row())
        rows.append({"kind": br.PERFORMED, "test_id": f"T{i}",
                     "items": list(p.items[:6]), "seq": i})
    forward = br.rates(rows)
    backward = br.rates(list(reversed(rows)))
    assert forward == backward
