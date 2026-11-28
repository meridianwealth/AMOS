r"""`HC-DQ-6` (register D06) — data we HAVE against data we NEED.

The pin, verbatim from ledger addendum 428: **"One table, one row per
(instrument, interval): HAVE from the profile, NEED from a declared
requirement, and SHORTFALL derived — never a reading with no requirement
beside it, and a requirement nobody declared is NAMED, never defaulted to
zero."**

MEASURED ON THE LIVE ESTATE, 2026-09-30
=======================================
3,087 sidecars under `data/cache/`:

      2,904   SATISFIED
         49   SHORT — worst CAD.US@daily, 3 bars against 504 required
        134   INTERVAL_UNREADABLE — filename token `ohlcv`, which is a
              content type and not an interval
      1,894   measured against an INTERVAL-BLIND requirement (every 15m and
              1h row: 504 bars is two years daily and five days at 15m)

The 49 and the 134 are why the row existed. Before this table, every one of
them read as a complete series.
"""

from __future__ import annotations

import importlib.util
import os

import pytest

from adaptive_apex.health.data_need import (
    DAILY_SPELLINGS, DECLARED_NEEDS, HAVE_UNREADABLE, INTERVAL_UNREADABLE,
    NEED_STATES, SATISFIED, SHORT, UNDECLARED, Need, assess, governing,
    grade, interval_of, need_line, needs_for, scan, tally, undeclared_names,
)
from adaptive_apex.research.data_gate import MIN_HISTORY_BARS
from adaptive_apex.prospecting.sentinel import MIN_BARS as SENTINEL_MIN_BARS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sidecar(**kw):
    base = {"symbol": "TEST.US", "vendor": "test", "bars": 1000,
            "first": "2020-01-01", "last": "2026-09-30",
            "fetched_on": "2026-09-30"}
    base.update(kw)
    return base


# ---------------------------------------------------------------- THE PIN ----

def test_a_pair_with_no_declared_requirement_is_NAMED_not_defaulted_to_zero():
    """Addendum 428's load-bearing clause, and the whole reason for the row.

    A requirement defaulted to zero renders every instrument adequate, which
    is the silent pass `HC-DQ-3` refuses for staleness and `G02` refuses for
    a missing profile.
    """
    # 30m governs nothing: it is a real interval token to freshness but no
    # declared requirement names it.
    only_daily = (DECLARED_NEEDS[0],)
    row = assess(_sidecar(interval="15m"), "TEST_US_15m.provenance.json",
                 only_daily)
    assert row.state == UNDECLARED
    assert row.need_bars is None, "an undeclared requirement is not a number"
    assert row.shortfall is None, "a shortfall over no requirement is not 0"
    assert row.satisfied is False, "an undeclared row must not read as passing"
    assert "NAMED" in row.reason
    assert "TEST.US@15m (UNDECLARED)" in undeclared_names([row])


def test_an_unreadable_interval_is_not_read_as_daily():
    """The 134 `ohlcv` sidecars, and the one place this parts from freshness.

    `freshness.assess` does `sidecar.get("interval") or "1d"`. That is fine
    where a wrong interval only makes a span wrong. Here the interval SELECTS
    the requirement, so defaulting it would apply a two-year daily floor to a
    series that may be intraday.
    """
    row = assess(_sidecar(), "AAPL_US_ohlcv.provenance.json")
    assert row.state == INTERVAL_UNREADABLE
    assert row.interval == "ohlcv"
    assert row.need_bars is None and row.shortfall is None
    assert row.satisfied is False
    assert "not a recognised interval token" in row.reason

    token, readable = interval_of(_sidecar(), "AAPL_US_ohlcv.provenance.json")
    assert (token, readable) == ("ohlcv", False)


def test_an_unreadable_bar_count_is_a_named_condition_and_never_zero():
    row = assess(_sidecar(bars=None), "TEST_US_daily.provenance.json")
    assert row.state == HAVE_UNREADABLE
    assert row.have_bars is None
    assert row.shortfall is None, "an underivable shortfall is not 0"
    assert row.need_bars == MIN_HISTORY_BARS, (
        "the requirement is still declared beside it — the pin forbids a "
        "reading with no requirement next to it, and the converse too")
    assert row.satisfied is False


def test_the_shortfall_is_DERIVED_from_have_and_need():
    row = assess(_sidecar(bars=100), "TEST_US_daily.provenance.json")
    assert row.state == SHORT
    assert row.have_bars == 100
    assert row.need_bars == MIN_HISTORY_BARS
    assert row.shortfall == MIN_HISTORY_BARS - 100
    assert row.satisfied is False


# ------------------------------------------------------- POSITIVE CONTROL ----

def test_a_pair_meeting_its_floor_reads_SATISFIED():
    """A gate that refuses everything is not one."""
    row = assess(_sidecar(bars=MIN_HISTORY_BARS),
                 "TEST_US_daily.provenance.json")
    assert row.state == SATISFIED
    assert row.satisfied is True
    assert row.shortfall == 0, (
        "zero IS the right shortfall here — it was derived from a real "
        "requirement, which is the case the pin permits")


def test_a_pair_one_bar_short_is_not_satisfied():
    row = assess(_sidecar(bars=MIN_HISTORY_BARS - 1),
                 "TEST_US_daily.provenance.json")
    assert row.state == SHORT and row.shortfall == 1


# -------------------------------------------------- WHICH NEED, AND WHY ----

def test_the_STRICTEST_governing_requirement_is_the_one_applied():
    """Two floors govern daily. A row clearing the looser one is not ready.

    The sentinel's 250 and the data gate's 504 both govern daily bars. A
    series of 300 bars satisfies the sentinel and the data gate still
    refuses it, so the table must measure against 504.
    """
    live = needs_for("daily")
    assert len(live) >= 2, "daily is governed by more than one floor"
    assert governing("daily").bars == MIN_HISTORY_BARS

    row = assess(_sidecar(bars=300), "TEST_US_daily.provenance.json")
    assert row.state == SHORT, (
        "300 bars clears the sentinel's 250 and not the data gate's 504")
    assert row.need_bars == MIN_HISTORY_BARS


def test_governing_is_deterministic_on_a_tie():
    """The determinism rule: no unseeded choice in a decision path."""
    a = Need("b name", "c", "k", 100, "basis", "daily", ("daily",))
    b = Need("a name", "c", "k", 100, "basis", "daily", ("daily",))
    assert governing("daily", (a, b)).name == "a name"
    assert governing("daily", (b, a)).name == "a name"


def test_an_interval_blind_requirement_is_FLAGGED():
    """What the mechanism does that the pin does not ask for (R3).

    504 bars is two years of daily bars and about five trading days of
    15-minute bars. The creation hunt gate applies the same figure at both.
    The table says so rather than presenting it as a clean requirement.
    """
    daily = assess(_sidecar(interval="daily", bars=1000),
                   "TEST_US_daily.provenance.json")
    intraday = assess(_sidecar(interval="15m", bars=1000),
                      "TEST_US_15m.provenance.json")
    assert daily.interval_blind is False
    assert intraday.interval_blind is True, (
        "a daily-derived floor applied at 15m is interval-blind, and that is "
        "the defect the census exposed")


def test_the_two_daily_spellings_are_not_treated_as_different_intervals():
    for token in DAILY_SPELLINGS:
        row = assess(_sidecar(interval=token, bars=1000),
                     f"TEST_US_{token}.provenance.json")
        assert row.state == SATISFIED
        assert row.interval_blind is False, (
            f"{token} is the same interval as the basis, spelled differently")


# --------------------------------------------- R-002: ONE SOURCE PER FIGURE ----

def test_every_declared_need_carries_the_owner_module_figure_not_a_copy():
    """A second copy of 504 in this module would be R-002's shape."""
    by_constant = {n.constant: n.bars for n in DECLARED_NEEDS}
    assert by_constant["prospecting.sentinel.MIN_BARS"] == SENTINEL_MIN_BARS
    assert by_constant["research.data_gate.MIN_HISTORY_BARS"] == MIN_HISTORY_BARS

    src = os.path.join(REPO, "adaptive_apex", "health", "data_need.py")
    text = open(src, encoding="utf-8").read()
    body = text.split('DECLARED_NEEDS: Tuple[Need, ...] = (')[1]
    body = body.split('\n@dataclass')[0]
    assert "bars=SENTINEL_MIN_BARS" in body
    assert "bars=MIN_HISTORY_BARS" in body
    for literal in (str(SENTINEL_MIN_BARS), str(MIN_HISTORY_BARS)):
        assert f"bars={literal}" not in body, (
            f"{literal} is written as a literal where the owner's constant "
            "should be imported — that is two sources for one number")


def test_the_creation_hunt_gate_DERIVES_its_floor_from_the_data_gate_constant():
    """There is ONE copy of 504 in the estate, and the hunt gate imports it.

    **This function REPLACES `test_the_bare_504_in_loop_background_still_equals_
    the_data_gate_constant`, retired 2026-10-02 by its own written
    instruction** — *"if the gate is rewritten to import the constant, this test
    should be retired deliberately, and its docstring is where that is
    recorded"* (`X18 / R7`, ledger addendum 494).

    **It was retired because it FIRED, and it was right twice over.** The gate
    stopped carrying the bare `< 504`, so the first half of its assert message
    was satisfied — but the build had replaced the literal with a NEW
    `HUNT_FLOOR_DAILY_BARS = 504` in `loop_background.py`, a THIRD copy of a
    figure that already has an owner. The old pin described itself as *"the only
    thing keeping the estate's two copies of 504 together"*, so **deleting it
    outright would have dropped exactly the protection that had just proved it
    was needed.** What it pinned is therefore kept here in the stronger form the
    fix makes available: not that the two copies agree, but that there is only
    one.
    """
    path = os.path.join(REPO, "scripts", "loop_background.py")
    text = open(path, encoding="utf-8").read()

    # (a) the owner's constant is IMPORTED, which is the retirement condition
    #     the old pin named.
    assert "from adaptive_apex.research.data_gate import" in text
    assert "MIN_HISTORY_BARS as _MIN_HISTORY_BARS" in text

    # (b) the daily floor is DERIVED from it and is not a literal. This is the
    #     defect the old pin caught; a bare assignment here is R-002's shape.
    assert "HUNT_FLOOR_DAILY_BARS = _MIN_HISTORY_BARS" in text
    assert f"HUNT_FLOOR_DAILY_BARS = {MIN_HISTORY_BARS}" not in text, (
        "the hunt floor is a literal again — that is a second copy of a figure "
        "research/data_gate.py owns, which is what R-002 names")

    # (c) and it RESOLVES to the owner's value at daily, so the derivation is
    #     real rather than a name that happens to be spelled that way.
    spec = importlib.util.spec_from_file_location("loop_bg_floor", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.HUNT_FLOOR_DAILY_BARS == MIN_HISTORY_BARS
    assert mod.hunt_floor_bars("1d") == MIN_HISTORY_BARS
    assert mod.hunt_floor_bars("daily") == MIN_HISTORY_BARS

    # (d) the declared need still answers for the same consumer, and its own
    #     entry no longer calls the constant a bare literal.
    assert DECLARED_NEEDS[2].bars == MIN_HISTORY_BARS
    # The forbidden thing is the DECLARATION, not any mention. The note now
    # carries a historical clause — "it WAS a BARE LITERAL until then" — which
    # is a record and must survive; matching on the bare phrase fired on it,
    # which is the grep-for-a-defect-string trap this estate has met before.
    assert "a BARE LITERAL with no constant" not in DECLARED_NEEDS[2].constant, (
        "DECLARED_NEEDS still DECLARES the hunt gate's constant to be a bare "
        "literal; the old pin's assert message said to update this note when "
        "the gate started importing the constant")
    assert DECLARED_NEEDS[2].constant.startswith(
        "research.data_gate.MIN_HISTORY_BARS"), (
        "the note must name the OWNER first — that is what makes this one copy "
        "rather than two that happen to agree")
    assert "MIN_HISTORY_BARS" in DECLARED_NEEDS[2].constant


# ------------------------------------------------------------- THE TABLE ----

def test_the_line_names_the_worst_case_and_never_prints_a_bare_total():
    rows = [assess(_sidecar(symbol="A.US", bars=1000),
                   "A_US_daily.provenance.json"),
            assess(_sidecar(symbol="B.US", bars=4),
                   "B_US_daily.provenance.json"),
            assess(_sidecar(symbol="C.US"), "C_US_ohlcv.provenance.json")]
    line = need_line(tally(rows))
    assert "HC-DQ-6" in line
    assert f"{SATISFIED} 1" in line and f"{SHORT} 1" in line
    assert f"{INTERVAL_UNREADABLE} 1" in line
    assert "worst B.US@daily short 500" in line
    assert "NAMED, never defaulted to zero" in line


def test_the_line_says_so_when_nothing_was_readable():
    line = need_line(tally([]))
    assert "no sidecar was readable" in line
    assert "nothing measured and nothing to name" in line


def test_a_state_is_never_invented():
    rows = scan(os.path.join(REPO, "data", "cache"))
    assert rows, "the live cache should hold sidecars"
    assert {r.state for r in rows} <= set(NEED_STATES)


# ----------------------------------------------------------- THE RECEIPTS ----

def test_the_three_receipts_are_independent_conditions(tmp_path):
    out = tmp_path / "data_need.json"
    receipts, meta = grade(REPO, "2026-09-30",
                           cache_dir=os.path.join(REPO, "data", "cache"),
                           report_path=str(out))
    ids = [r.question_id for r in receipts]
    assert ids == ["HC-DQ-6.table_exists", "HC-DQ-6.declared",
                   "HC-DQ-6.shortfall"]
    for r in receipts:
        assert r.checker == "GROUNDED", (
            "CAPABILITY refuses RED by the H34 cap, and a series short of "
            "the floor its own consumer enforces is a RED condition")
        assert r.component_no == 33
        assert r.inputs_note, "an empty inputs_note is LedgerMisuse"
        assert r.run_on == "2026-09-30"
    assert out.is_file()


def test_an_empty_cache_SKIPS_every_receipt_and_asserts_nothing(tmp_path):
    """A condition, not a silence — and never a green on no evidence."""
    receipts, meta = grade(REPO, "2026-09-30", cache_dir=str(tmp_path))
    assert [r.outcome for r in receipts] == ["SKIPPED"] * 3
    assert meta["summary"]["rows"] == 0
    assert "nothing measured and nothing to name" in str(meta["line"])


def test_a_shortfall_files_RED_and_an_unreadable_interval_files_AMBER(tmp_path):
    (tmp_path / "SHORTY_US_daily.provenance.json").write_text(
        '{"symbol": "SHORTY.US", "vendor": "t", "bars": 10, '
        '"first": "2026-01-01", "last": "2026-09-30", '
        '"fetched_on": "2026-09-30"}', encoding="utf-8")
    (tmp_path / "MYSTERY_US_ohlcv.provenance.json").write_text(
        '{"symbol": "MYSTERY.US", "vendor": "t", "bars": 900, '
        '"first": "2020-01-01", "last": "2026-09-30", '
        '"fetched_on": "2026-09-30"}', encoding="utf-8")
    receipts, _ = grade(REPO, "2026-09-30", cache_dir=str(tmp_path))
    by_q = {r.question_id: r for r in receipts}
    assert by_q["HC-DQ-6.shortfall"].outcome == "RED"
    assert "SHORTY.US" in by_q["HC-DQ-6.shortfall"].detail
    assert by_q["HC-DQ-6.declared"].outcome == "AMBER"
    assert "MYSTERY.US@ohlcv" in by_q["HC-DQ-6.declared"].detail


def test_a_clean_cache_files_GREEN_on_all_three(tmp_path):
    """The positive control at the receipt level."""
    (tmp_path / "GOOD_US_daily.provenance.json").write_text(
        '{"symbol": "GOOD.US", "vendor": "t", "bars": 5000, '
        '"first": "2000-01-01", "last": "2026-09-30", '
        '"fetched_on": "2026-09-30"}', encoding="utf-8")
    receipts, _ = grade(REPO, "2026-09-30", cache_dir=str(tmp_path))
    assert [r.outcome for r in receipts] == ["GREEN", "GREEN", "GREEN"]


def test_grade_reads_no_wall_clock():
    """The determinism rule: the date is threaded, never read."""
    src = os.path.join(REPO, "adaptive_apex", "health", "data_need.py")
    text = open(src, encoding="utf-8").read()
    for banned in ("datetime.now", "date.today", "time.time"):
        assert banned not in text, f"{banned} in a decision path"


# ---------------------------------------------------------- LIVE ESTATE ----

def test_the_live_cache_carries_short_and_unreadable_rows():
    """The measurement that justified the row, asserted as a floor not a figure.

    Deliberately `>=` and not `==`: the cache is refetched by a daemon and an
    exact count would flake, which is the hazard addendum 445's session hit
    twice. The claim is that BOTH conditions are live, because a table that
    found neither would not have been worth building.
    """
    rows = scan(os.path.join(REPO, "data", "cache"))
    counts = {s: sum(1 for r in rows if r.state == s) for s in NEED_STATES}
    assert counts[SATISFIED] > 0
    assert counts[SHORT] > 0, "49 rows were short when this was written"
    assert counts[INTERVAL_UNREADABLE] > 0, (
        "134 `ohlcv` sidecars declared no interval when this was written")
    assert sum(1 for r in rows if r.interval_blind) > 0, (
        "every 15m and 1h row is measured against a daily-derived floor")


# -------------------------------------------------------------- WIRING ----

def test_the_nightly_prints_the_line_and_the_mc_gate_plants_both_shapes():
    src = open(os.path.join(REPO, "adaptive_apex", "health",
                            "full_assurance.py"), encoding="utf-8").read()
    assert "_data_need" in src
    assert 'v9_lines["data_need"] = meta["line"]' in src
    assert 'lines.append(v9_lines["data_need"])' in src, (
        "the line is appended verbatim because it carries its own header — "
        "the freshness / quote_coverage family's pattern, which is this "
        "row's peer family, rather than loop_stages' prefix-at-the-report")
    assert need_line(tally([])).startswith("DATA HAVE vs NEED (HC-DQ-6)"), (
        "so the header must come from the module, and this is what checks it")
    assert src.index("_data_need") < src.index("_mechanical_findings"), (
        "a persistent shortfall must be able to file a work order")
    assert "report_path=os.path.join(health_root, _DN_REPORT)" in src, (
        "the table lands under data/health, never the repo root")

    mc = open(os.path.join(REPO, "scripts", "mc_data_need.py"),
              encoding="utf-8").read()
    assert "requirement_less" in mc
    assert "interval_blind" in mc
    assert "interval_default" in mc, (
        "criterion (e) — without it the gate cannot tell a rule that refuses "
        "an unreadable interval from one that reads it as daily")


def test_the_shortfall_RED_is_graded_in_the_SAME_run_ON_THE_READ_BACK_PATH():
    """Two regressions this build caused, and the boundary that settles both.

    `run_full_assurance` reads `night` back from the harness ledger BEFORE
    the guarded sections run, and `mechanical_findings` consumes `night`. So
    a guarded section's receipts reached the findings inlet only on the
    FOLLOWING run. Every pre-existing guarded section tolerated that because
    none of them files at once. `HC-DQ-6.shortfall` is RED on the live cache
    and is the first that does, so it surfaced as a NEW finding on a same-day
    re-run and broke `tests/test_health_full_assurance.py::
    test_same_day_rerun_appends_no_duplicate_findings`.

    Handing the receipts to the inlet unconditionally then broke two MORE
    checks — `test_words_grade_the_nights_receipts_and_the_page_says_so` and
    `test_a_standing_red_cuts_one_order_and_a_rerun_adds_nothing` — which
    plant a controlled three-receipt world and assert the conditions arising
    from it. Injecting a live finding there made an isolated check depend on
    undeclared cache state, which is the flake class this estate keeps paying
    for.

    **Neither check was edited.** The boundary is: a caller that SUPPLIES
    `night_receipts` owns the night's grading, so the injection happens only
    on the read-back path, which is the only path where the lag causes the
    duplicate-findings defect.

    STATED LIMITATION, and it is the reason this test is not named
    "...in_the_same_run" any more: the nightly
    (`scripts/run_health_checker.py`) DOES pass `night_receipts`, so on that
    path this RED files one run late. Closing it means producing these
    receipts in the runner's own list; doing it in both places would append
    them to the ledger twice. That is a follow-on row, not a silent gap.
    """
    src = open(os.path.join(REPO, "adaptive_apex", "health",
                            "full_assurance.py"), encoding="utf-8").read()
    assert "graded_this_run.extend(rs)" in src
    assert "list(night) + graded_this_run" in src
    assert "graded_this_run: List[CheckReceipt] = []" in src
    i_decl = src.index("graded_this_run: List[CheckReceipt] = []")
    assert i_decl < src.index("list(night) + graded_this_run")
    assert "if night_receipts is None:\n            graded_this_run" in src, (
        "the injection MUST be conditional on the read-back path — "
        "unconditional, it makes two isolated findings checks depend on live "
        "cache state")
    assert "never added to `night` itself" in src, (
        "`night` also feeds words_and_percentages and the graded count, "
        "where a second copy would double-count — the reason belongs next "
        "to the code")
    assert "STATED LIMITATION" in src, (
        "the nightly path's one-run lag is a stated gap, not a hidden one")


def test_every_declared_floor_currently_coincides_so_the_interval_costs_nothing():
    """WHY `INTERVAL_UNREADABLE` is numerically free today, recorded not enjoyed.

    Every floor in `DECLARED_NEEDS` resolves to the same number at every
    interval it governs, so `governing()` returns one figure everywhere and
    reading an unreadable interval as daily would change no shortfall. That
    is why the MC gate's defaulting plant went GREEN on the first run and
    needed criterion (e), which measures the same rule under a synthetic
    table whose floors differ.

    **This test should START FAILING and be retired deliberately** the day a
    per-interval floor is declared — at which point the state stops being
    free and criterion (a) can detect a default on its own. It is the
    date-blind-scalar pattern: a pin on a coincidence, so the coincidence
    cannot end silently.
    """
    floors = {iv: governing(iv).bars
              for n in DECLARED_NEEDS for iv in n.intervals}
    assert len(set(floors.values())) == 1, (
        f"floors now differ by interval ({floors}) — retire this test, and "
        "note in mc_data_need.py that criterion (a) is now sufficient")
    assert set(floors.values()) == {MIN_HISTORY_BARS}
    assert SENTINEL_MIN_BARS < MIN_HISTORY_BARS, (
        "the sentinel's floor is the looser one, which is why it never wins "
        "the strictest-governing contest and never sets a row's NEED")
