"""`adaptive_apex/research/creation_completeness.py` — the §E form, built and
assessed before the creation loop judges (addendum 767 Part 2, raised).

The module RECORDS. These tests pin that it names every gap by field and kind,
fills an omitted field from the cited convention and never over a stated one,
and does not gate."""

from adaptive_apex.research import creation_completeness as cc


def _complete():
    def f(v, form="chosen a priori", basis="stated"):
        return cc.Field(v, cc.FROM_SPEC, form, basis)
    grid = [{"N": 20, "M": 10}, {"N": 40, "M": 20}]
    return {
        "E9_entry": f("close >= 20-bar high", "primary source cited", "Donchian"),
        "E10_exit": f("close <= 10-bar low", "primary source cited", "Donchian"),
        "E11_holding": f("while entry holds, re-evaluated each bar"),
        "E12_lookback": f("N=20 M=10"),
        "E13_sizing": f("full notional long/flat"),
        "E14_benchmark": f("holding the instrument"),
        "E15_candidate": f(cc.canonical(grid[0]), "primary source cited", "Turtle"),
        "E15_sweep": f(cc.sweep_text(grid)),
    }


def test_the_check_records_and_does_not_gate():
    assert cc.GATES is False
    a = cc.assess("breakout", _complete(), convention_exists=True)
    assert a.gates is False


def test_a_complete_consistent_form_reads_complete_with_no_findings():
    a = cc.assess("breakout", _complete(), convention_exists=True)
    assert a.verdict == cc.COMPLETE and a.findings == ()


def test_a_missing_field_is_named_by_field_never_passed():
    for name in cc.FORM_FIELDS:
        form = _complete()
        form[name] = cc.Field()
        a = cc.assess("macd", form, convention_exists=False)
        assert a.verdict == cc.INCOMPLETE
        assert a.missing() == (name,)
        assert a.findings[0].kind == cc.AUTHOR_ONLY


def test_an_omitted_field_is_filled_from_the_cited_convention_and_a_stated_one_wins():
    conv = cc.Convention("breakout", "E15a breakout", "primary source cited",
                         "Turtle 20/10", {"E12_lookback": "N=20 M=10 (E15a)"})
    spec = _complete()
    spec["E12_lookback"] = cc.Field()
    filled = cc.build_form("breakout", spec, conv)["E12_lookback"]
    assert filled.source == cc.FROM_CONVENTION
    assert filled.value == "N=20 M=10 (E15a)" and "E15a breakout" in filled.basis
    stated = cc.build_form("breakout", _complete(), conv)["E12_lookback"]
    assert stated.source == cc.FROM_SPEC and stated.value == "N=20 M=10"


def test_spec_silent_unbased_and_non_r1_values_are_each_named():
    form = _complete()
    form["E10_exit"] = cc.Field(cc.SPEC_SILENT, cc.FROM_SPEC, cc.SPEC_SILENT)
    form["E12_lookback"] = cc.Field("N=20", cc.FROM_SPEC, "", "")
    form["E13_sizing"] = cc.Field("full", cc.FROM_SPEC, "seemed right", "x")
    kinds = {(f.field, f.kind) for f in
             cc.assess("breakout", form, convention_exists=True).findings}
    assert ("E10_exit", cc.SPEC_SILENT_GAP) in kinds
    assert ("E12_lookback", cc.NO_BASIS) in kinds
    assert ("E13_sizing", cc.BASIS_NOT_R1) in kinds


def test_a_time_barrier_exit_beside_a_conditional_hold_is_a_contradiction_and_its_twin_is_not():
    form = _complete()
    form["E10_exit"] = cc.Field("fixed 10-bar hold", cc.FROM_SPEC, "chosen a priori", "x")
    a = cc.assess("volume_spike", form, convention_exists=False)
    assert any(f.kind == cc.CONTRADICTION for f in a.findings)
    form["E11_holding"] = cc.Field("10 bars, the time barrier", cc.FROM_SPEC,
                                   "chosen a priori", "follows E10")
    a = cc.assess("volume_spike", form, convention_exists=False)
    assert not any(f.kind == cc.CONTRADICTION for f in a.findings)


def test_a_candidate_outside_its_sweep_is_named():
    form = _complete()
    form["E15_candidate"] = cc.Field("M=99,N=99", cc.FROM_SPEC, "chosen a priori", "x")
    a = cc.assess("breakout", form, convention_exists=True)
    assert [f.kind for f in a.findings] == [cc.CANDIDATE_NOT_IN_SWEEP]


def test_a_park_row_names_every_missing_field_on_the_field_gap_class():
    from adaptive_apex.research.remedy_routes import FIELD
    form = _complete()
    form["E9_entry"] = cc.Field()
    a = cc.assess("macd", form, convention_exists=False)
    row = cc.park_row(a, cell="AMD.US|macd", strategy_id="S-X", on="2026-10-16")
    assert row["gap"] == FIELD and row["gates"] is False
    assert [m["field"] for m in row["missing"]] == ["E9_entry"]
