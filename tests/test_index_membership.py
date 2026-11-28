"""Point-in-time S&P 500 membership — the refusals and the parse, offline.

**THE ONE THAT MATTERS IS THE PARSE.** The first version of `_cells` stripped
wikitext templates wholesale, and the roster writes its tickers as
`{{NyseSymbol|MMM}}` — so the ticker went with the template. It parsed 3
tickers out of 503 and produced a "reconstructed" S&P 500 with 172 members in
2015. Nothing about 172 looks like a crash; it looks like a result, and it was
one row in a table nobody would have re-read. Every parse check below exists
because that failure is invisible downstream.

The opener is injected, so nothing here touches Wikipedia. A test that needed
the network would be skipped in CI and would never catch what it was written
for.
"""
import pytest

from adaptive_apex.data_vendors.index_membership import (
    RECONSTRUCTION_CAVEAT, IndexChange, MembershipUnavailable, SP500Membership,
    fetch_changes, fetch_current, load,
)

# ── constructed wikitext, in the shape the real pages use ────────────────────

ROSTER = """
Some prose above the table.
{| class="wikitable sortable"
|-
! Symbol !! Security !! Sector !! Date added
|-
| {{NyseSymbol|MMM}} || [[3M]] || Industrials || 1957-03-04
|-
| {{NasdaqSymbol|AAPL}} || [[Apple Inc.]] || Technology || 1982-11-30
|-
| {{NyseSymbol|BRK.B}} || [[Berkshire Hathaway]] || Financials || 2010-02-16
|-
| {{NyseSymbol|XOM}} || [[Exxon Mobil]] || Energy || 1957-03-04
|}
"""

CHANGES = """
{| class="wikitable sortable"
|-
! Date !! Added !! Name !! Removed !! Name !! Reason
|-
| June 20, 2022 || XOM || Exxon Mobil || AET || Aetna || Acquired
|-
| February 16, 2010 || BRK.B || Berkshire Hathaway || BNI || Burlington || Acquired
|-
| December 4, 2019 || AAPL || Apple || CBS || CBS Corp || Merger
|-
| June 30, 2021 || || || CAG || [[Conagra Brands]] || Market capitalization changes.
|-
| March 3, 2020 || MMM || 3M || || || Market capitalization changes.
|}
"""


def opener(pages):
    def _open(page):
        for key, text in pages.items():
            if key in page:
                return text
        raise AssertionError(f"unexpected page {page}")
    return _open


BOTH = opener({"List_of_S&P_500": ROSTER,
               "Historical_components": CHANGES})


# ── the parse: the failure that looked like a result ─────────────────────────

def test_tickers_wrapped_in_symbol_templates_are_recovered():
    """**THE REGRESSION GUARD.** `{{NyseSymbol|MMM}}` must yield MMM. A
    template-stripping cleaner deletes the ticker and reports a roster of 3."""
    assert fetch_current(BOTH) == {"MMM", "AAPL", "BRK.B", "XOM"}


def test_a_dotted_ticker_survives_the_parse():
    """BRK.B and BF.B carry a dot. A ticker pattern that forgot it would drop
    them silently and shrink every historical roster by two."""
    assert "BRK.B" in fetch_current(BOTH)


def test_the_header_row_is_not_read_as_a_member():
    """The header's first cell is `Symbol`, which is not a ticker shape — but
    a looser pattern would admit it and every roster would carry a phantom."""
    assert "Symbol" not in fetch_current(BOTH)


def test_prose_dates_become_iso_and_both_sides_of_a_change_are_kept():
    changes = fetch_changes(BOTH)
    by_date = {c.effective: c for c in changes}
    assert by_date["2022-06-20"].added == "XOM"
    assert by_date["2022-06-20"].removed == "AET"
    assert by_date["2019-12-04"].removed == "CBS"


# ── the empty-cell shift: survivorship reintroduced by the parser ────────────

def test_a_removal_with_no_replacement_is_read_as_a_REMOVAL():
    """**THE WORST BUG THIS MODULE HAS HAD, AND IT WAS INVISIBLE INSIDE.**

    The columns are `date | added | added-name | removed | removed-name |
    reason`. A removal with no replacement leaves the two added cells empty.
    `_cells` compacted empties away, every later cell shifted left, and
    `cells[1]` — the ADDED column — picked up the REMOVED ticker. A company
    that LEFT the index was recorded as having JOINED it, so the walk
    backwards discarded it before that date instead of restoring it and the
    name vanished from every historical roster.

    41 of 407 live rows took that path — Conagra, Eastman, Gap, CarMax,
    Macy's, VF Corp, Vornado, Dentsply among them. It is exactly the
    survivorship bias this module exists to remove, produced by its own
    parser, and nothing internal could see it: the rosters were the right
    size and every ticker in them was real.
    """
    by_date = {c.effective: c for c in fetch_changes(BOTH)}
    row = by_date["2021-06-30"]
    assert row.removed == "CAG", "a removal-only row must record a REMOVAL"
    assert row.added == "", "and must not invent an addition"


def test_an_addition_with_no_replacement_is_read_as_an_ADDITION():
    """The mirror case — trailing empties rather than leading ones. Without
    it, a fix that simply hard-coded 'column 3 is the ticker' would pass the
    check above and break every index expansion."""
    by_date = {c.effective: c for c in fetch_changes(BOTH)}
    row = by_date["2020-03-03"]
    assert row.added == "MMM"
    assert row.removed == ""


def test_a_removed_name_survives_to_the_historical_roster():
    """The consequence, asserted where it bites. CAG left in 2021, so a 2015
    roster MUST contain it — that is the whole point of reconstructing."""
    m = membership()
    assert "CAG" in m.members_on("2015-06-15")
    assert "CAG" not in m.members_on("2022-06-15")


def test_the_live_log_yields_both_kinds_of_one_sided_row():
    """**A ZERO HERE IS THE FINGERPRINT.** Before the fix the live log
    parsed to 42 add-only rows and EXACTLY ZERO remove-only ones — an
    asymmetry no real index history produces, and the cheapest signal that
    the columns had shifted. Asserted against the live page because the
    constructed fixture cannot go stale in the way the real one did."""
    changes = fetch_changes()
    add_only = sum(1 for c in changes if c.added and not c.removed)
    remove_only = sum(1 for c in changes if c.removed and not c.added)
    assert remove_only > 0, (
        "no removal-only rows parsed. Either Wikipedia's table changed shape "
        "or the empty-cell shift is back; both mean historical rosters are "
        "missing companies that left the index.")
    assert add_only > 0
    # Neither kind should dominate: the shift produced 42/0.
    assert 0.2 < remove_only / add_only < 5.0, (
        f"{add_only} add-only against {remove_only} remove-only is the "
        "lopsided shape a column shift produces")


def test_reconstructed_rosters_are_the_size_of_the_index():
    """The size tripwire, at the live log. The shift did not change roster
    size much — 492 against a true ~503 — which is why size alone never
    caught it; but a roster that drifts far below 500 is broken however it
    got there."""
    m = load()
    for as_of in ("2011-06-15", "2015-06-15", "2020-06-15", "2025-06-15"):
        n = len(m.members_on(as_of))
        assert 495 <= n <= 515, f"{as_of}: {n} members is not an S&P 500"


def test_changes_come_back_oldest_first():
    """Walking the log backwards depends on the order; an unsorted log
    reconstructs a roster that is wrong in a way no assertion here would
    catch downstream."""
    dates = [c.effective for c in fetch_changes(BOTH)]
    assert dates == sorted(dates)


# ── the walk backwards ───────────────────────────────────────────────────────

def _coverage_filler():
    """Dated no-ops that make the log DENSE without touching the roster.

    The walk tests below are about undoing changes, not about how deep the
    log reaches — but `members_on` now refuses inside the log's sparse era,
    so a three-row fixture cannot answer for 2020. Both sides of these rows
    are empty, so the walk steps over them and the roster they produce is
    identical to the one the three real changes produce alone.
    """
    return [IndexChange(f"{y}-{month:02d}-{day:02d}", "", "")
            for y in range(2011, 2027) for month in range(1, 13)
            for day in ((5, 20) if month <= 4 else (5,))]


def membership():
    m = load(BOTH)
    return SP500Membership(m._current, list(m._changes) + _coverage_filler())


def test_a_name_added_later_is_absent_before_its_date():
    """XOM was re-added 2022-06-20. On 2020-01-01 it was not a member."""
    assert "XOM" not in membership().members_on("2020-01-01")
    assert "XOM" in membership().members_on("2023-01-01")


def test_a_name_removed_later_is_present_before_its_date():
    """**THIS IS THE SURVIVORSHIP CORRECTION ITSELF.** AET left in 2022; a
    2020 roster that omits it is exactly the defect this module exists to
    remove."""
    assert "AET" in membership().members_on("2020-01-01")
    assert "AET" not in membership().members_on("2023-01-01")


def test_the_change_boundary_is_inclusive_of_its_effective_date():
    """On the effective date the change HAS happened. Off by one here shifts
    every roster by a day and is undetectable in aggregate."""
    m = membership()
    assert "AET" not in m.members_on("2022-06-20")
    assert "AET" in m.members_on("2022-06-19")


def test_the_reconstructed_roster_is_within_a_few_names_of_the_current_one():
    """A reconstruction that loses a third of the index is the 172-member
    failure. Size is the cheapest tripwire for a parse that half-worked."""
    m = membership()
    assert abs(len(m.members_on("2020-01-01")) - len(m._current)) <= 2


# ── the refusals ─────────────────────────────────────────────────────────────

def test_a_date_before_the_log_horizon_is_refused():
    """**Silently degrading to today's roster reinstates the bias.** The
    refusal is the whole point: no answer beats a biased one that looks like
    an answer."""
    m = membership()
    with pytest.raises(MembershipUnavailable, match="cannot be reconstructed"):
        m.members_on("2005-01-01")


def test_the_refusal_says_why_rather_than_just_failing():
    m = membership()
    try:
        m.members_on("2005-01-01")
    except MembershipUnavailable as exc:
        text = str(exc)
    assert m.horizon in text
    assert "survivorship" in text


def test_an_empty_change_log_is_refused_at_construction():
    """Without a log every date returns today's roster — the bias, wearing
    the interface of the fix."""
    with pytest.raises(MembershipUnavailable, match="survivorship"):
        SP500Membership({"MMM"}, [])


def test_an_empty_roster_is_refused():
    with pytest.raises(MembershipUnavailable, match="empty"):
        SP500Membership(set(), [IndexChange("2020-01-01", "A", "B")])


# ── departures: the names a rebuild must fetch ───────────────────────────────

def test_departures_names_the_tickers_not_just_a_count():
    """A count cannot be fetched. The breadth rebuild needs the delisted
    tickers themselves or it silently rebuilds the same biased series."""
    # CAG is here because its row is a REMOVAL WITH NO REPLACEMENT — the
    # shape the parser used to read as an addition. A departure list that
    # omitted it would leave those names unfetched, which is how the bias
    # survived a rebuild meant to remove it.
    assert membership().departures_between("2015-01-01", "2026-01-01") == \
        frozenset({"AET", "CAG", "CBS"})


def test_departures_respects_the_window():
    """BNI left in 2010, before the window."""
    assert "BNI" not in membership().departures_between("2015-01-01",
                                                        "2026-01-01")


# ── the caveat travels ───────────────────────────────────────────────────────

def test_the_caveat_states_both_what_it_beats_and_what_it_is_not():
    """A caveat that only says "not authoritative" gets read as "do not use"
    and the biased series stays. It has to carry BOTH halves: better than
    the alternative in use, and not a licensed feed."""
    assert "survivorship" in RECONSTRUCTION_CAVEAT
    assert "NOT equivalent" in RECONSTRUCTION_CAVEAT
    assert "community-maintained" in RECONSTRUCTION_CAVEAT


# ── the horizon is measured, not assumed ─────────────────────────────────────

def dense_log():
    """A log that is sparse before 2011 and covered after — the real shape."""
    changes = []
    changes.append(IndexChange("1976-07-01", "OLD", ""))
    changes.append(IndexChange("2008-03-01", "A", "B"))
    for year in range(2011, 2027):
        for i in range(1, 17):        # >= MIN_CHANGES_PER_COVERED_YEAR
            changes.append(IndexChange(f"{year}-{i % 12 + 1:02d}-05",
                                       f"A{i}", f"R{i}"))
    return changes


def test_the_horizon_is_where_the_log_gets_dense_not_its_oldest_row():
    """**THE FAILURE THIS REPLACED.** The oldest row is dated 1976 and the
    log records nothing for 1977-1993. Returning 1976 makes `members_on`
    answer for 1980 — confidently, with something close to today's roster,
    which is the survivorship bias the module exists to remove, reappearing
    through the very property meant to bound it."""
    m = SP500Membership({"MMM", "AAPL"}, dense_log())
    assert m.horizon == "2011-01-01"


def test_a_date_inside_the_sparse_era_is_refused_even_though_the_log_reaches_it():
    """1980 sits after the oldest row and before coverage. The old horizon
    admitted it; that is the whole bug."""
    m = SP500Membership({"MMM", "AAPL"}, dense_log())
    with pytest.raises(MembershipUnavailable):
        m.members_on("1980-01-01")


def test_the_partial_final_year_does_not_drag_the_horizon_forward():
    """The log ends where the present does, so its last year is incomplete by
    construction. Requiring it to be dense would push the horizon forward
    every January and silently shorten every backtest window."""
    changes = [c for c in dense_log()
               if not (c.effective.startswith("2026")
                       and c.effective[5:7] > "02")]
    m = SP500Membership({"MMM"}, changes)
    assert m.horizon == "2011-01-01"


def test_the_coverage_note_states_the_horizon_and_the_oldest_row_separately():
    """Depth of coverage and age of the oldest entry are different
    quantities, and a result that cites the second as the first overstates
    its own history by thirty-five years."""
    m = SP500Membership({"MMM"}, dense_log())
    note = m.coverage_note
    assert "2011-01-01" in note and "1976-07-01" in note


def test_the_live_log_is_still_dense_enough_to_reach_the_breadth_window():
    """The PIT breadth series starts 2015-01-05. If Wikipedia's history is
    ever pruned back past that, this fails rather than the series quietly
    rebuilding over a shorter window."""
    m = SP500Membership({"MMM"}, dense_log())
    assert m.horizon <= "2015-01-05"


def test_the_live_fetch_path_has_its_url_quoting_imported():
    """`urllib.request` does not pull in `urllib.parse`, and the page names
    carry an `&`. Every test here injects an opener and skips the live path,
    so the missing import raised only against the network — and the caller
    that hit it had patched `im.urllib.parse` back in from the outside as a
    workaround rather than fixing the import. That patch is now removed, so
    this test is the only thing holding the live path up."""
    from adaptive_apex.data_vendors import index_membership
    assert index_membership.urllib.parse.quote("S&P", safe="") == "S%26P"


def test_it_reads_no_clock():
    """Standing rule: `as_of` is threaded, never read off the wall clock."""
    import inspect

    from adaptive_apex.data_vendors import index_membership
    src = inspect.getsource(index_membership)
    for forbidden in ("datetime.now", "date.today", "time.time", "utcnow"):
        assert forbidden not in src, f"{forbidden} reached the reconstruction"
