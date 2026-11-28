"""F14 / R-CL858-1 part (1), PROVISIONAL (Hussain's direction, ledger 0766b79b):
when an accepted re-read of the roster pages changes the roster of a PAST day,
the producer writes a vintage row naming what moved.

PLANT: the publisher's change log recodes a 2022 change (the measured shape:
six rows dated before a read were rewritten in three months). TWIN: a re-read
that only adds a change after the held read day writes no such row.
"""

import json
from pathlib import Path

from adaptive_apex.data_vendors import breadth_pit_feed as B
from tests import test_cl858_breadth_pit_feed as W

RECODED = {B.PAGES[0]: W.NEW_PAGES[B.PAGES[0]],
           B.PAGES[1]: W.NEW_PAGES[B.PAGES[1]].replace(
               "| February 2, 2024 || QQQ || QQQ Co || PPP || PPP Co |",
               "| February 2, 2024 || QQQ || QQQ Co || PPX || PPX Co |")}
LATER = {B.PAGES[0]: W._roster(["MMM", "AAPL", "BRK.B", "NEW", "QQQ", "LATE"]),
         B.PAGES[1]: W._changes([("September 22, 2026", "NEW", "XOM"),
                                 ("November 25, 2026", "LATE", "")])}


def _rows(root):
    p = Path(B.live_dir(str(root))) / B.VINTAGES
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_plant_a_reread_that_recodes_a_past_change_is_recorded(tmp_path):
    assert RECODED[B.PAGES[1]] != W.NEW_PAGES[B.PAGES[1]]
    W._world(tmp_path)
    W._run(tmp_path)                                            # held: read 2026-11-20
    out, _, _ = W._run(tmp_path, now=W._at(2026, 11, 27), pages=RECODED)
    assert out["roster"]["accepted"] is True
    moved = [r for r in _rows(tmp_path) if r["kind"] == "roster_restated"]
    assert len(moved) == 1
    r = moved[0]
    assert r["held_read_on"] == "2026-11-20" and r["through"] == "2026-11-20"
    # PPX enters the January 2024 roster in place of the name the held log removed; this
    # world's alternating PPP/QQQ rows bring PPP back through another change, so one name moves.
    assert r["names"] == ["PPX"] and r["first"] == r["last"] == "2024-01-31"
    assert r["month_ends_moved"] == 1 and r["max_names_moved"] == 1


def test_twin_a_reread_that_only_adds_after_the_read_day_records_nothing(tmp_path):
    W._world(tmp_path)
    W._run(tmp_path)                                            # held: read 2026-11-20
    out, _, _ = W._run(tmp_path, now=W._at(2026, 11, 27), pages=LATER)   # adds 2026-11-25 only
    assert out["roster"]["accepted"] is True
    assert not [r for r in _rows(tmp_path) if r["kind"] == "roster_restated"]


def test_the_reader_still_reads_the_newest_roster(tmp_path):
    W._world(tmp_path)
    W._run(tmp_path)
    W._run(tmp_path, now=W._at(2026, 11, 27), pages=RECODED)
    m = B._membership(B.live_dir(str(tmp_path)))
    assert "PPX" in m.members_on("2024-01-31")
    held = B.restated_past(m, m, "2026-11-20")
    assert held["month_ends_moved"] == 0          # the newest roster against itself moves nothing


def test_no_contact_is_sent_to_the_publisher():
    """Part (2) waits on Hussain: the fetch's User-Agent carries no contact."""
    src = (W.REPO / "adaptive_apex" / "data_vendors" / "index_membership.py").read_text(encoding="utf-8")
    assert '"User-Agent": "AdaptiveApex-research/1.0"' in src
    assert "@" not in src.split('"User-Agent":', 1)[1].split("}", 1)[0]
