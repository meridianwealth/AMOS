"""F23 / X1 (charter build order addendum 29; B-055): the R-A1 reliability
gate propagates to every metric derived from a series it failed - no digit
from an untrustworthy series is published as a measurement, a trustworthy
block is returned untouched, and the record keeps its numbers."""

from adaptive_apex.reporting import metric_gate as mg
from adaptive_apex.reporting import l_emitter as e


BLOCK = {"net": "+48080.7% since inception", "cagr": "22.12%", "pf": "99.00",
         "retdd": "29278.87", "maxdd": "-16.91%", "trades": 51, "win": "58.8%",
         "stab": "0.883", "cc": "0.000 vs underlying", "fit": 0.71}


def test_a_trustworthy_block_is_returned_field_for_field():
    out = mg.gate(BLOCK, True)
    assert out == BLOCK and out is not BLOCK
    assert mg.gated_count(out) == 0


def test_every_derived_metric_is_marked_when_the_series_failed():
    out = mg.gate(BLOCK, False)
    for k in mg.DERIVED:
        assert out[k] == mg.MARK, k
    assert out["net"] == BLOCK["net"]          # net carries the basis, untouched
    assert set(out) == set(BLOCK)              # nothing invented, nothing dropped
    assert mg.gated_count(out) == len(mg.DERIVED)


def test_no_digit_of_an_untrustworthy_series_survives_where_the_contract_allows():
    out = mg.gate(BLOCK, False)
    leaked = [k for k, v in out.items()
              if k != "net" and k not in mg.PENDING_CONTRACT
              and any(ch.isdigit() for ch in str(v))]
    assert leaked == [], leaked


def test_the_gate_covers_every_field_the_measurer_computes_from_the_series():
    # A metric added to the block later must be named DERIVED, or PENDING_CONTRACT
    # (typed number in the schema, awaiting CR-046), or be `net`. This pin is what
    # makes that a decision rather than an oversight.
    assert set(BLOCK) - {"net"} == set(mg.DERIVED) | set(mg.PENDING_CONTRACT)
    assert not (set(mg.DERIVED) & set(mg.PENDING_CONTRACT))


def test_the_two_fields_the_contract_blocks_are_named_and_still_leak():
    # Stated, not hidden: until CR-046 is signed, `trades` and `fit` publish
    # digits from a series the estate distrusts.
    out = mg.gate(BLOCK, False)
    assert mg.ungated_fields(BLOCK) == ("trades", "fit")
    assert out["trades"] == BLOCK["trades"] and out["fit"] == BLOCK["fit"]


def test_a_partial_block_is_gated_without_inventing_fields():
    out = mg.gate({"net": "n", "pf": "99.00"}, False)
    assert out == {"net": "n", "pf": mg.MARK}


def test_the_emitter_publishes_no_digits_for_an_unreliable_strategy():
    out = e.build_l(".")
    rows = [s for s in (out or {}).get("strategies", [])
            if "UNRELIABLE" in str(s["metrics"]["net"])]
    for r in rows:
        for k in mg.DERIVED:
            assert r["metrics"][k] == mg.MARK, (r["id"], k)
    # and a reliable row still carries its digits
    ok = [s for s in (out or {}).get("strategies", [])
          if "UNRELIABLE" not in str(s["metrics"]["net"])]
    if ok:
        assert any(ch.isdigit() for ch in str(ok[0]["metrics"]["pf"]))
