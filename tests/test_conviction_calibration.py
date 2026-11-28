"""The conviction register: can it still answer the question it was built for?

**THE QUESTION.** Ruled by Hussain 2026-08-24 — test every strategy in
descending conviction order, and record the exercise so conviction can be
checked against outcome. That is only answerable if the ORDER and the
STATISTIC were fixed before the outcomes, and if nothing silently drops out of
the denominator.

Every test below guards one of the two ways this experiment can quietly stop
measuring what it claims to: outcomes known before registration entering the
calibration, and untested strategies leaving the register.
"""
import pytest

from adaptive_apex.research.conviction_calibration import (
    MIN_FOR_STATISTIC, CalibrationMisuse, CalibrationRegister, Entry, Outcome,
    parse_conviction,
)


def entry(sid, conv, raw=None, **kw):
    kw.setdefault("reason", "queued, not yet run")
    return Entry(strategy_id=sid, conviction=conv,
                 conviction_raw=raw if raw is not None else conv, **kw)


def register(entries, on="2026-08-24"):
    return CalibrationRegister(entries, registered_on=on, ruling="test")


# ── the order is fixed, and fixed once ───────────────────────────────────────

def test_the_order_is_descending_conviction():
    reg = register([entry("A", 0.4), entry("B", 0.9), entry("C", 0.6)])
    assert [e.strategy_id for e in reg.entries] == ["B", "C", "A"]


def test_ties_break_deterministically():
    """Two builds of one library must give ONE order, or the register cannot
    claim the order preceded the outcomes."""
    a = register([entry("S9", 1.0), entry("S1", 1.0), entry("S5", 1.0)])
    b = register([entry("S5", 1.0), entry("S9", 1.0), entry("S1", 1.0)])
    assert [e.strategy_id for e in a.entries] == \
           [e.strategy_id for e in b.entries]


def test_an_unscored_strategy_ranks_last_rather_than_as_zero():
    """**Defaulting a missing score to zero would sort it as though the panel
    had judged it worst.** It has not been placed by the panel at all."""
    reg = register([entry("A", 0.1), entry("NOSCORE", None)])
    assert [e.strategy_id for e in reg.entries] == ["A", "NOSCORE"]


def test_a_register_with_no_date_is_refused():
    """A calibration whose registration date is unknown cannot show it
    preceded the outcomes, which is its whole evidential value."""
    with pytest.raises(CalibrationMisuse, match="registered_on is required"):
        CalibrationRegister([entry("A", 0.5)], registered_on="", ruling="x")


# ── nothing drops out of the denominator ─────────────────────────────────────

def test_not_tested_without_a_reason_is_refused():
    """'Nobody got to it' and 'the vendor does not sell it' are different
    facts and only one is a blocker."""
    with pytest.raises(CalibrationMisuse, match="no reason"):
        Entry(strategy_id="A", conviction=0.5, conviction_raw=0.5, reason="")


def test_recording_an_unknown_id_is_refused():
    """Every library strategy is ranked per the ruling, so an absent id is a
    library/register mismatch — not a new strategy to append."""
    reg = register([entry("A", 0.5)])
    with pytest.raises(CalibrationMisuse, match="not in the register"):
        reg.record("GHOST", Outcome.KILL)


def test_untested_strategies_stay_in_the_register():
    reg = register([entry("A", 0.9), entry("B", 0.1)])
    reg.record("A", Outcome.KILL)
    assert len(reg) == 2
    assert reg.summary()["by_outcome"]["NOT_TESTED"] == 1


# ── outcomes known before registration cannot test the prediction ────────────

def test_a_known_outcome_does_not_count_toward_the_calibration():
    """**THE CONTAMINATION GUARD.** Seven outcomes existed before this
    register did. Scoring them would fit the calibration partly on data
    already seen."""
    known = entry("S207", 0.96, outcome=Outcome.PASS, reason="",
                  known_at_registration=True)
    fresh = entry("NEW", 0.5, outcome=Outcome.KILL, reason="")
    assert known.counts_toward_calibration is False
    assert fresh.counts_toward_calibration is True


def test_not_scoreable_is_not_counted_as_a_failure():
    """S054 ran and could not be judged. **Scoring it as a KILL would punish
    a strategy for the window's shortness**, which is a fact about the data,
    not about the strategy."""
    e = entry("S054", 0.97, outcome=Outcome.NOT_SCOREABLE, reason="")
    assert e.counts_toward_calibration is False


def test_a_retraction_is_not_counted():
    e = entry("MAF05", 0.8, outcome=Outcome.RETRACTED, reason="")
    assert e.counts_toward_calibration is False


# ── the statistic refuses to be computed on too little ───────────────────────

def test_no_coefficient_is_reported_below_the_floor():
    """A Spearman on a handful of pass/kill outcomes swings on one
    reclassification. This register exists to stop a ranking being called
    predictive on a few results."""
    reg = register([entry(f"S{i}", i / 10.0,
                          outcome=Outcome.KILL if i % 2 else Outcome.PASS,
                          reason="")
                    for i in range(1, MIN_FOR_STATISTIC)])
    assert reg.spearman() is None


def test_a_perfect_ranking_scores_plus_one():
    """The firing control: without it, a statistic that always returned None
    would pass the check above."""
    n = MIN_FOR_STATISTIC + 6
    entries = [entry(f"S{i:03d}", i / float(n),
                     outcome=Outcome.PASS if i >= n // 2 else Outcome.KILL,
                     reason="")
               for i in range(n)]
    reg = register(entries)
    # **NOT 1.0, AND THAT IS THE POINT.** The outcome column is one block
    # of KILL and one of PASS, so it is all ties and Spearman cannot reach
    # unity however well the ranking separates them. A perfect ranking
    # scores exactly the achievable maximum.
    assert reg.spearman() == pytest.approx(reg.achievable_maximum())
    assert 0.8 < reg.achievable_maximum() < 0.9


def test_an_inverted_ranking_scores_minus_one():
    """**A ranking worse than useless must be visible as such.** Reporting
    only magnitude would let an inverted panel read as a strong signal."""
    n = MIN_FOR_STATISTIC + 6
    entries = [entry(f"S{i:03d}", i / float(n),
                     outcome=Outcome.KILL if i >= n // 2 else Outcome.PASS,
                     reason="")
               for i in range(n)]
    reg = register(entries)
    assert reg.spearman() == pytest.approx(-reg.achievable_maximum())


# ── the selection-bias check ─────────────────────────────────────────────────

def test_the_bias_check_reports_both_populations():
    """**Report this beside any calibration or the calibration is void.** If
    conviction differs between tested and untested, the statistic describes
    whichever strategies were reachable, not the ranking."""
    entries = [entry("HI", 0.95, outcome=Outcome.PASS, reason=""),
               entry("LO1", 0.1, reason="no ruled instrument cell"),
               entry("LO2", 0.2, reason="no ruled instrument cell")]
    b = register(entries).selection_bias_check()
    assert b["tested_n"] == 1 and b["untested_n"] == 2
    assert b["tested_mean_conviction"] > b["untested_mean_conviction"]
    assert b["reasons"]["no ruled instrument cell"] == 2


def test_the_summary_carries_the_bias_check_with_the_coefficient():
    """They travel together or the coefficient gets quoted alone — and so
    does the ceiling, because 0.8 against a maximum of 0.87 is a strong
    result and reads as a weak one without it."""
    s = register([entry("A", 0.5)]).summary()
    for k in ("selection_bias", "spearman_displayed", "achievable_maximum"):
        assert k in s


# ── parsing the workbook's own format ────────────────────────────────────────

def test_both_conviction_figures_are_recovered():
    """`0.88  [raw 0.492 · fam n=9]` — the displayed figure is
    family-normalised and the raw one is not. Keeping both is what makes
    'which of the two predicted anything' answerable."""
    assert parse_conviction("0.88  [raw 0.492 · fam n=9]") == (0.88, 0.492)


def test_an_absent_conviction_parses_to_none_not_zero():
    assert parse_conviction(None) == (None, None)
    assert parse_conviction("") == (None, None)


# ── the register on disk ─────────────────────────────────────────────────────

def test_the_committed_register_covers_the_whole_library():
    """The ruling is 'absolutely every strategy in the library'. A register
    that quietly covered only the queue would answer a different question."""
    from adaptive_apex.research import strategy_library as sl
    from scripts.build_conviction_register import REGISTER, load
    if not REGISTER.exists():
        pytest.skip("register not built")
    if not sl.available():
        pytest.skip("the library is retired (R-CL575-1): nothing to compare against")
    reg = load()
    assert len(reg) == len(sl.strategies())
    assert {e.strategy_id for e in reg.entries} == \
        {s.strategy_id for s in sl.strategies()}


def test_the_committed_register_flags_the_seven_already_known():
    from scripts.build_conviction_register import REGISTER, load
    if not REGISTER.exists():
        pytest.skip("register not built")
    reg = load()
    known = [e for e in reg.entries if e.known_at_registration]
    assert {e.strategy_id for e in known} == {
        "S076", "S096", "MAF04", "S023", "S207", "S054", "MAF05"}
    assert all(not e.counts_toward_calibration for e in known)
