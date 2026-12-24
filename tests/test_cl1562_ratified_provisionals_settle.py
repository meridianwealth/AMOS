"""F345 / CL-1562 (session A13): the presentation list read provisionals Hussain had already ratified as still
waiting. `health/governance_interval.py` settles a ledger provisional by its R-ids only when the addendum FIRST
named them beside a capital PROVISIONAL (CL-1523's `rids`); a provisional made by the older wording ("one
self-resolved provisional ... **R-CL544-1**: ...") carried no rids, so a later "R-CL544-1 RATIFIED" (addendum
1182) never settled ADD-1159. And every settle path read only LATER addenda (`k > n`), so a ratification written
as a dated note inside the provisional's own addendum ("*Dated note under addendum 1139 ...: R-CL530-1 RATIFIED
by Hussain*") never settled ADD-1139.

Now: a provisional made by the making words carries the ids its RULINGS line DEFINES ("R-X-n:", "**R-X-n:**",
"**R-X-n**:", "R-X-n (" or "R-X-n —"), never an id it merely mentions ("opens R-F72-3's hole"); and a dated note
after the RULINGS line of the provisional's own addendum rules an id, still overruled by any later open mention.

Measured on the live ledger at 3c07cdeb (research/cl1562/measure_defined.out): 101 unsettled provisionals carry
no rids, 47 define an id, 8 now settle; all 8 read by hand as real rulings (research/cl1562/audit_settles.out).

RED plants (run on HEAD 3c07cdeb, seen to fail): P1 the 1159 shape, P2 the 1139 shape, P3 both ids of a
two-id provisional ruled, one later and one in its own note.
GREEN twins: an own note that keeps it waiting; a RULINGS line whose own text says "ratified"; a later open
mention after the own-note ruling; a mentioned (not defined) id ruled while the defined one is not; one of two
defined ids ruled.
"""
from __future__ import annotations

from adaptive_apex.health import governance_interval as G


def _add(n: int, rulings: str, notes: str = "") -> str:
    return (f"## Addendum {n} — fixture (session t, 2026-11-1{n % 9})\n\nbody text.\n\nRULINGS: {rulings}\n\n"
            f"FILES. none.\n\n{notes}\n")


def _ledger(*blocks: str) -> str:
    return "# ledger\n\n" + "\n".join(blocks)


OLD_1159 = ("one self-resolved provisional, IN FORCE, AWAITING PRESENTATION — **R-CL9544-1**: a standing loop "
            "reads past a hard stop's crash residue. Break test: P1 scripts/mc_x.py.")
OLD_1139 = ("one self-resolved, provisional, sent to amos-assistant. R-CL9530-1: the past runs are never "
            "rewritten. This opens R-F972-3's hole from 2026-10-20 on the truth. Break test: P5 voids nothing.")
NOTE_1139 = ("*Dated note under addendum 1139, 2026-11-11 (session amos-assistant): R-CL9530-1 RATIFIED by "
             "Hussain in the assistant session, \"recommendation taken\", option 1 as built.* The rows stand.")


def _settled(text, pid):
    ps = {p.id: p for p in G.ledger_provisionals(text)}
    return G.confirmed_in_ledger(text, ps[pid])


# ------------------------------------------------------------------ RED plants
def test_p1_a_later_rid_ratification_settles_an_old_wording_provisional():
    later = _add(1182, "R-CL9544-1 RATIFIED, option (a).")
    assert _settled(_ledger(_add(1159, OLD_1159), later), "ADD-1159")


def test_p2_a_dated_note_in_its_own_addendum_settles_it():
    assert _settled(_ledger(_add(1139, OLD_1139, NOTE_1139)), "ADD-1139")


def test_p3_two_defined_ids_one_ruled_later_one_in_its_own_note():
    rul = ("two self-resolved provisionals, IN FORCE. - **R-CL9282-1:** the commission figures. "
           "- **R-CL9282-2:** one currency route.")
    note = "*Dated note, 2026-10-20 (s): R-CL9282-1 BUILT as ratified (addendum 821, Hussain \"yes\").*"
    later = _add(838, "R-CL9282-2 RULED by Hussain: the conversion is charged in creation.")
    assert _settled(_ledger(_add(811, rul, note), later), "ADD-811")


# ------------------------------------------------------------------ GREEN twins
def test_t1_an_own_note_that_keeps_it_waiting_settles_nothing():
    note = "*Dated note under addendum 1139, 2026-11-11 (s): R-CL9530-1 still awaiting presentation.*"
    assert not _settled(_ledger(_add(1139, OLD_1139, note)), "ADD-1139")


def test_t2_the_rulings_line_saying_ratified_of_something_else_settles_nothing():
    rul = ("one self-resolved provisional, IN FORCE. - **R-CL9087-4:** a window whose hits never vary is "
           "REVERTED, as the ratified gate does.")
    assert not _settled(_ledger(_add(1202, rul)), "ADD-1202")


def test_t3_a_later_open_mention_outranks_the_own_note_ruling():
    later = _add(1300, "R-CL9530-1 is re-opened and stays PROVISIONAL with Hussain, awaiting presentation.")
    assert not _settled(_ledger(_add(1139, OLD_1139, NOTE_1139), later), "ADD-1139")


def test_t4_a_mentioned_id_ruled_does_not_settle_the_defined_one():
    later = _add(1200, "R-F972-3 RULED by Hussain: the hole is closed.")
    assert not _settled(_ledger(_add(1139, OLD_1139), later), "ADD-1139")


def test_t5_one_of_two_defined_ids_ruled_leaves_it_waiting():
    rul = ("two self-resolved provisionals, IN FORCE. - **R-CL9282-1:** the figures. "
           "- **R-CL9282-2:** one currency route.")
    later = _add(838, "R-CL9282-2 RULED by Hussain: the conversion is charged in creation.")
    assert not _settled(_ledger(_add(811, rul), later), "ADD-811")


def test_t6_the_defined_ids_are_carried_and_the_mentioned_are_not():
    ps = {p.id: p for p in G.ledger_provisionals(_ledger(_add(1139, OLD_1139)))}
    assert ps["ADD-1139"].rids == ("R-CL9530-1",)
