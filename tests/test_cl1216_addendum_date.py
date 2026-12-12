"""CL-1216 (F35, session A2; `research/R-CL1216-addendum-own-date.md`).

An addendum is dated by the date its title ENDS with, not the first date it quotes, so a provisional is aged from
the day it was made (ADD-1573's title quotes 2012-03-19 and ends 2026-12-03).
"""
from __future__ import annotations

from adaptive_apex.health import governance_interval as GI


def test_plant_a_title_quoting_an_earlier_date_is_dated_by_its_own():
    body = (" — a CROSS-2 floor at 2012-03-19 re-read on the bars (session A3, worktree wt-A3, 2026-12-03)\n\n"
            "Body text on 2026-11-01.\n")
    assert GI._addendum_date(body) == "2026-12-03"


def test_twin_a_title_without_a_trailing_date_keeps_the_old_reading():
    body = " — a note with no date at its end\n\nHussain, 2026-10-05: \"yes\".\n"
    assert GI._addendum_date(body) == "2026-10-05"


def test_twin_a_plain_trailing_date_reads_as_before():
    assert GI._addendum_date(" — the build method re-ruled (2026-09-25)\n\nbody\n") == "2026-09-25"
