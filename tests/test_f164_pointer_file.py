"""F164 / CL-679: the pointer lookup never serves a row without the later
dated notes that correct it, and reads the same rows the use measurement
read (`adaptive_apex/governance/pointer_file.py`, `tools/where.py`,
`scripts/measure_pointer_use.py`)."""
from __future__ import annotations

import pathlib
import subprocess
import sys

from adaptive_apex.governance import pointer_file as pf

REPO = pathlib.Path(__file__).resolve().parents[1]

SYNTH = """# core

*Dated note, 2026-07-01 (append):* an EARLIER note naming `adaptive_apex/widget/core.py`.

| Question | Where the answer lives |
|---|---|
| **Where is the widget?** | `adaptive_apex/widget/core.py` reads the widget store |

*Dated addition, 2026-10-02 (append; F99 / CL-999):* one pointer.

| Question | Where the answer lives |
|---|---|
| **How is a gadget priced?** | `adaptive_apex/gadget/price.py` (F99) prices it |

*Dated correction, 2026-10-05 (append):* the widget row above is superseded:
`adaptive_apex/widget/core.py` now delegates to the v2 reader.

*Dated note, 2026-10-06 (append):* an unrelated note about `adaptive_apex/other/thing.py`.

*Dated note, 2026-10-07 (append; CL-999):* the gadget's price moved by ruling.
"""


def test_a_later_correction_is_served_with_its_row():
    """PLANT: the correction of 2026-10-05 names the widget row's own file.
    A lookup that returned the row alone would serve a superseded pointer."""
    hits = pf.search(SYNTH, "where is the widget", limit=1)
    assert hits and "widget" in hits[0].row.question
    served = [n.date for n in hits[0].notes]
    assert "2026-10-05" in served
    assert "delegates to the v2 reader" in pf.render(hits, source="SYNTH")


def test_only_later_notes_that_name_the_row_are_served():
    """TWIN: an EARLIER note, and a later note about another file, are not
    served with the widget row; a later note naming the row's fault id is
    served with the gadget row."""
    rows, notes = pf.parse(SYNTH)
    widget = next(r for r in rows if "widget" in r.question)
    gadget = next(r for r in rows if "gadget" in r.question)
    assert [n.date for n in pf.notes_for(widget, notes)] == ["2026-10-05"]
    assert [n.date for n in pf.notes_for(gadget, notes)] == ["2026-10-07"]
    # "later" is FILE order (the file is append-only), so the note written
    # above the widget's table is not served with it.
    assert gadget.date == "2026-10-02" and widget.date == "2026-07-01"
    assert set(gadget.ids) == {"CL-999", "F99"}


def test_a_miss_names_the_absence_route_never_an_absence():
    out = pf.render(pf.search(SYNTH, "zzz qqq", limit=5), source="SYNTH")
    assert out.startswith("NO POINTER ROW")
    assert "capability_inventory.py" in out and "not evidence" in out


def test_a_path_query_finds_the_row_naming_it():
    hits = pf.search(SYNTH, "adaptive_apex/gadget/price.py", limit=1)
    assert hits and "gadget" in hits[0].row.question


def test_the_lookup_and_the_use_measurement_read_the_same_rows():
    """One meaning of 'pointer row': the lookup's parser and the measurement's
    must agree on every row of the real CLAUDE.md, line for line."""
    sys.path.insert(0, str(REPO))
    from scripts import measure_pointer_use as m
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    rows, _ = pf.parse(text)
    assert [r.line for r in rows] == [r["line"] for r in m.pointer_rows(text)]
    assert [r.date for r in rows] == [r["date"] for r in m.pointer_rows(text)]
    assert len(rows) > 0


def test_where_runs_against_an_explicit_source(tmp_path):
    src = tmp_path / "pointers.md"
    src.write_text(SYNTH, encoding="utf-8")
    out = subprocess.run([sys.executable, str(REPO / "tools" / "where.py"),
                          "gadget", "priced", "--source", str(src)],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "How is a gadget priced?" in out and "2026-10-07" in out


def test_a_correction_with_no_table_is_found_on_its_own_words():
    """PLANT (the reader test's question 30): a dated correction about a count
    re-spelled in place matches no row, so it must be found as a note."""
    text = SYNTH + ("\n*Dated correction, 2026-10-26 (append):* the gadget count was "
                    "re-spelled in place, not struck, because the checker reads struck "
                    "text too.\n")
    q = "was the stale count struck"
    hits = pf.search(text, q, limit=3)
    notes = pf.search_notes(text, q, carried=hits)
    assert any("re-spelled in place, not struck" in n.text for n in notes)
    assert "DATED NOTE" in pf.render(hits, source="T", notes=notes)


def test_a_note_already_served_with_a_row_is_not_repeated_and_one_word_is_not_enough():
    """TWIN: the widget's correction rides with its row and is not listed
    again; a query sharing one word with a note does not pull it in."""
    hits = pf.search(SYNTH, "where is the widget", limit=1)
    again = pf.search_notes(SYNTH, "where is the widget reader v2 delegates", carried=hits)
    assert all(n.date != "2026-10-05" for n in again)
    # "gadget" is the only word "unrelated gadget" shares with the 2026-10-07 note.
    assert pf.search_notes(SYNTH, "unrelated gadget", carried=()) == []


def test_a_correction_of_the_pointer_above_is_served_by_position():
    """PLANT (the F164 experiment's V2 miss): a note correcting 'the pointer
    above' names no file or id the row carries; it must still be served with
    the row, because it lies between that row and the next table."""
    text = ("| Question | Where the answer lives |\n|---|---|\n"
            "| **Who do I tell?** | session prod-35, by message |\n\n"
            "*Dated correction, 2026-10-15 (append):* the pointer above names prod-35; "
            "from 2026-10-16 the session is amos-assistant.\n\n"
            "*Dated addition, 2026-10-16 (append):* next.\n\n"
            "| Question | Where the answer lives |\n|---|---|\n"
            "| **What else?** | elsewhere |\n\n"
            "*Dated note, 2026-10-20 (append):* the pointer above is fine.\n")
    hits = pf.search(text, "who do I tell", limit=1)
    assert hits and "amos-assistant" in "\n".join(n.text for n in hits[0].notes)
    # TWIN: the later 'pointer above' note sits after the NEXT table, so it
    # belongs to that table's row, not to this one.
    assert all("2026-10-20" != n.date for n in hits[0].notes)
