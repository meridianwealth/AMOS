"""F114 / CL-399: a schedule's declared gaps are SENTENCES, never characters.

`_ISUS_MEASURED_STATED_GAPS` was one parenthesised string with no trailing
comma, and Python makes a one-item tuple only with the comma: *"it is not
sufficient to enclose a single value in parentheses"* (the Python tutorial,
Tuples and Sequences). Every reader that ran `tuple()` over it, the lookup's
`stated_gaps`, the 2c restatement and the T2 dial, got 1,025 single
characters. `data/tester/t2_status.json` carried them for `BH-ISUS-001`.

Data classes check no annotation (PEP 557: *"none of the Data Class machinery
examines the type specified in the annotation"*), and this estate runs no
static checker, so the refusal lives at construction:
`CostSchedule.__post_init__`. Read `research/R-CL399-stated-gaps-shape.md`.
"""

import hashlib
from dataclasses import replace
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as CR
from adaptive_apex.execution.cost_registry import (
    CostRegistryMisuse, build_default_registry, isus_ibkr_measured)

#: sha256 of `_ISUS_MEASURED_STATED_GAPS` as it stood at 84ef6e465, when it was
#: one string. Derived from data: the constant's own UTF-8 bytes at that commit.
#: The fix splits the declaration and changes no word of it.
ISUS_V3_TEXT_AT_FAULT = (
    "3957efafc1eb6eebfc764e6986a44f12ccaacdda142c0b12404cf4e13918da57")


def _every_row():
    reg = build_default_registry()
    return reg.schedules + reg.corrections


def test_PLANT_every_registered_row_declares_its_gaps_as_a_tuple_of_sentences():
    """RED at 84ef6e465: ISUS@3 is a str of 1,025 characters, and ISUS@2c is a
    tuple of those 1,025 characters plus its restatement sentence."""
    bad = []
    for s in _every_row():
        g = s.stated_gaps
        if not isinstance(g, tuple):
            bad.append(f"{s.instrument_id}@{s.version}: {type(g).__name__}")
        elif any(not isinstance(x, str) or len(x.strip()) < 2 for x in g):
            bad.append(f"{s.instrument_id}@{s.version}: a one-character gap")
    assert not bad, bad


def test_PLANT_a_schedule_built_with_one_string_of_gaps_is_refused():
    """RED at 84ef6e465: nothing refused it, so the next row written without
    the comma would split again."""
    with pytest.raises(CostRegistryMisuse, match="stated_gaps"):
        replace(isus_ibkr_measured(), stated_gaps="one sentence, no comma")


#: The four fields `CostSchedule` annotates `tuple`, written out so this file
#: collects at the fault's commit; pinned to the class below.
TUPLE_FIELDS = ("stated_gaps", "unmeasured_uncertainty", "impact_profile",
                "corrects")


def test_the_guarded_fields_are_every_field_the_class_annotates_tuple():
    import dataclasses
    annotated = tuple(f.name for f in dataclasses.fields(CR.CostSchedule)
                      if f.type in (tuple, "tuple"))
    assert annotated == TUPLE_FIELDS
    assert getattr(CR, "SCHEDULE_TUPLE_FIELDS", None) == TUPLE_FIELDS


@pytest.mark.parametrize("field", TUPLE_FIELDS)
def test_every_tuple_field_refuses_a_string(field):
    with pytest.raises(CostRegistryMisuse, match=field):
        replace(isus_ibkr_measured(), **{field: "x"})


def test_a_one_character_gap_is_refused_wherever_it_came_from():
    """The 2c path: `tuple(str)` already made characters before construction."""
    with pytest.raises(CostRegistryMisuse, match="stated_gaps"):
        replace(isus_ibkr_measured(), stated_gaps=tuple("abc"))


def test_TWIN_a_tuple_of_sentences_constructs_and_reads_unchanged():
    """GREEN at 84ef6e465 and after: the healthy shape every other row uses."""
    s = replace(isus_ibkr_measured(), stated_gaps=("gap one.", "gap two."))
    assert s.stated_gaps == ("gap one.", "gap two.")
    assert replace(s, stated_gaps=()).stated_gaps == ()


def test_the_ISUS_declaration_is_split_and_no_word_of_it_changed():
    gaps = isus_ibkr_measured().stated_gaps
    assert isinstance(gaps, tuple) and len(gaps) == 6
    text = " ".join(gaps)
    assert hashlib.sha256(text.encode()).hexdigest() == ISUS_V3_TEXT_AT_FAULT
    for n in "1234":
        assert sum(g.startswith(f"({n})") for g in gaps) == 1, n


def test_an_ISUS_lookup_and_its_restatement_report_the_gaps_as_sentences():
    """What a reader sees: the lookup's exclusions, on v3 and on 2c."""
    reg = build_default_registry()
    for as_of, known_by, version in (
            (date(2026, 10, 20), date(2026, 10, 20), "3"),
            (date(2026, 9, 30), date(2026, 11, 12), "2c")):
        est = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                          account_class="retail_spot", side="BUY",
                          size_usd=2000.0, as_of_timestamp=as_of,
                          known_by=known_by)
        assert est.schedule_version == version
        assert all(len(e) > 1 for e in est.exclusions), est.schedule_version
        assert any(e.startswith("(1) the SELL side is UNMEASURED")
                   for e in est.exclusions), est.schedule_version


# ---------------------------------------------------------------- CL-688
# The same rule, on the two other record types that declare gaps as a tuple:
# `adaptive_apex/contracts/declared_gaps.py`, called from each `__post_init__`.

import datetime as _dt  # noqa: E402

from adaptive_apex.execution.intraday_spread_profile import (  # noqa: E402
    IntradayProfileMisuse, IntradaySpreadProfile, PhaseBasis)
from adaptive_apex.runtime.parameter_store import (  # noqa: E402
    ParameterSet, ParameterSetMalformed)


def _parameter_set(**kw):
    base = dict(family="regime_hmm", instance_id="fit-688",
                model_version="HMM-2STATE-1",
                recorded_at="2026-06-01T00:00:00+00:00",
                fit_input_span_end="2026-06-01T00:00:00+00:00",
                effective_from="2026-06-01T00:00:00+00:00",
                effective_from_decided_by="Hussain",
                effective_from_decision_basis="a test fixture",
                window_depth_bars=500, rng_seed=7,
                stated_gaps=("one declared gap, a whole sentence.",))
    base.update(kw)
    return ParameterSet(**base)


def _profile(**kw):
    base = dict(instrument_id="ISUS", source_venue="ibkr",
                basis=PhaseBasis.SESSION, observed_from=_dt.date(2026, 8, 10),
                observed_to=_dt.date(2026, 8, 10), buckets={})
    base.update(kw)
    return IntradaySpreadProfile(**base)


def test_PLANT_a_parameter_set_with_one_string_of_gaps_is_refused():
    with pytest.raises(ParameterSetMalformed, match="stated_gaps"):
        _parameter_set(stated_gaps="one sentence, no comma")
    with pytest.raises(ParameterSetMalformed, match="stated_gaps"):
        _parameter_set(stated_gaps=tuple("split before"))


@pytest.mark.parametrize("field", ("non_pricing_reasons", "stated_gaps"))
def test_PLANT_a_profile_with_one_string_of_reasons_or_gaps_is_refused(field):
    with pytest.raises(IntradayProfileMisuse, match=field):
        _profile(**{field: "one sentence, no comma"})
    with pytest.raises(IntradayProfileMisuse, match=field):
        _profile(**{field: tuple("split before")})


def test_TWIN_both_sibling_records_take_tuples_of_sentences():
    """GREEN at the fault's commit and after."""
    assert _parameter_set().stated_gaps == ("one declared gap, a whole sentence.",)
    assert _parameter_set(stated_gaps=()).stated_gaps == ()
    p = _profile(non_pricing_reasons=("too few observations.",),
                 stated_gaps=("no close auction observed.",))
    assert p.pricing_eligible is False
    assert "GAP: no close auction observed." in p.summary()
