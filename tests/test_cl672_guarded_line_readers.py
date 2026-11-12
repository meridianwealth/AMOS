"""CL-672 (F98): a guarded line reader no longer loses the row a restarted loop
glues onto a hard stop's NUL residue.

Plants are the residue the 2026-11-04 and 2026-11-05 stops left (ledger
addendum 1069): a newline, NUL bytes, and the restarted loop's next row
appended straight after them with no line ending between. Each plant is read
by the form the census used to pass, a `json.loads` inside a `try` that skips
the line. Twins are the same reads through `jsonl_rows.lines`, and the same
stores healthy, where `lines` must be the identity.
"""
from __future__ import annotations

import json

from adaptive_apex.governance import jsonl_rows as JR
from adaptive_apex.governance import store_read_census as RC
from adaptive_apex.runtime import order_event_log as OEL

NULS = "\x00" * 455                     # the 2026-11-04 bg_progress tail's length
GLUED = '{"a": 1}\n' + NULS + '{"a": 2}\n{"a": 3}\n'


def _guarded(lines_iter):
    """The reader form the census passed as GUARDED before CL-672."""
    out = []
    for line in lines_iter:
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


# ---------------------------------------------------------- the primitive --

def test_plant_a_guarded_reader_over_plain_lines_drops_the_glued_row():
    """The fault, on HEAD's form: the row appended after the NULs is lost."""
    assert _guarded(GLUED.splitlines()) == [{"a": 1}, {"a": 3}]


def test_twin_the_same_reader_through_lines_keeps_the_glued_row():
    assert _guarded(JR.lines(GLUED.splitlines())) == [{"a": 1}, {"a": 2}, {"a": 3}]


def test_lines_agrees_with_the_shared_reader_on_the_same_text():
    """One rule: a guarded reader through `lines` reads exactly the rows
    `rows_from_text` reads, whatever the damage on the line."""
    text = ('{"a": 1}\n{"b": 2, "c"' + NULS + '{"d": 4}\n' + NULS + "\n"
            + '{"e": 5}\n')
    assert _guarded(JR.lines(text.splitlines())) == JR.rows_from_text(text, strict=False)


def test_lines_is_the_identity_on_a_clean_store():
    """A twin: no NUL, no change, so a reader behaves exactly as before,
    garbage included (its own policy decides that line)."""
    clean = ['{"a": 1}', "", "not json", '{"b": 2}\n', "[1, 2]"]
    assert list(JR.lines(clean)) == clean


def test_lines_never_yields_a_cut_fragment_or_a_non_object():
    text = '{"a": 1, "b": ' + NULS + "45" + NULS + '{"c": 3}'
    assert list(JR.lines([text])) == ['{"c": 3}']


def test_lines_keeps_the_type_it_is_given():
    raw = GLUED.encode()
    got = list(JR.lines(raw.split(b"\n")))
    assert got == [b'{"a": 1}', b'{"a": 2}', b'{"a": 3}', b""]


def test_lines_names_the_residue_once_per_path(capsys):
    list(JR.lines(GLUED.splitlines(), path="plant-672.jsonl"))
    list(JR.lines(GLUED.splitlines(), path="plant-672.jsonl"))
    err = capsys.readouterr().err
    assert err.count("plant-672.jsonl: NUL residue") == 1


def test_lines_streams_a_file_handle(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text(GLUED, encoding="utf-8")
    with open(p, encoding="utf-8") as fh:
        assert _guarded(JR.lines(fh)) == [{"a": 1}, {"a": 2}, {"a": 3}]


# ------------------------------------------------------- the order journal --

def _journal_line(row):
    row = dict(row)
    row["sum"] = OEL._checksum(row)
    return json.dumps(row)


def test_plant_the_order_journal_keeps_an_intent_glued_onto_nuls(tmp_path):
    """An intent written whole after a restart is a row, not a corrupt line;
    the NUL run is named as residue, never as corruption."""
    a, b = {"seq": 1, "kind": "INTENT"}, {"seq": 2, "kind": "INTENT"}
    p = tmp_path / "journal.jsonl"
    p.write_text(_journal_line(a) + "\n" + NULS + _journal_line(b) + "\n",
                 encoding="utf-8")
    got = OEL.read(str(p))
    assert [r["seq"] for r in got.rows] == [1, 2]
    assert got.corrupt_lines == []
    assert got.residue_lines == [2]
    assert got.torn_tail is False


def test_plant_the_next_sequence_is_read_past_a_glued_row(tmp_path):
    """The newest intent is glued onto the NULs; skipping its line would
    hand the next event seq 1 again."""
    p = tmp_path / "journal.jsonl"
    p.write_text(_journal_line({"seq": 1}) + "\n" + NULS + _journal_line({"seq": 2})
                 + "\n", encoding="utf-8")
    assert OEL._last_seq(str(p)) == 2


def test_twin_the_order_journal_still_names_real_corruption(tmp_path):
    a, b = {"seq": 1, "kind": "INTENT"}, {"seq": 2, "kind": "INTENT"}
    bad = json.loads(_journal_line(b))
    bad["kind"] = "FILL"                                   # the checksum no longer holds
    p = tmp_path / "journal.jsonl"
    p.write_text(_journal_line(a) + "\n" + json.dumps(bad) + "\n"
                 + _journal_line({"seq": 3}) + "\n", encoding="utf-8")
    got = OEL.read(str(p))
    assert [r["seq"] for r in got.rows] == [1, 3]
    assert got.corrupt_lines == [2] and got.residue_lines == []


# ------------------------------------------------------------- the census --

PLANT_SRC = '''
import json
def read(p):
    out = []
    for line in open(p):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out
'''
TWIN_SRC = '''
import json
from adaptive_apex.governance import jsonl_rows as _jr
from adaptive_apex.governance.jsonl_rows import lines
def read(p):
    out = []
    for line in _jr.lines(open(p)):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out
def read2(text):
    out = []
    for line in lines(text.splitlines()):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out
'''


def test_census_plant_a_guarded_line_parse_is_a_finding():
    sites = RC.read_sites(PLANT_SRC, "x.py")
    assert [(s.fn, s.guarded, s.via_lines) for s in sites] == [("read", True, False)]


def test_census_twin_a_guarded_parse_through_lines_is_clean():
    sites = RC.read_sites(TWIN_SRC, "y.py")
    assert [(s.fn, s.guarded, s.via_lines) for s in sites] == [
        ("read", True, True), ("read2", True, True)]


def test_census_plant_an_alias_shadowed_by_a_later_def_is_not_lines():
    """Found by running the closure suite: t2_live_run's own `_jsonl_rows`
    function shadowed an import of the same alias, and every T2 run raised."""
    src = TWIN_SRC.replace("as _jr", "as _jsonl_rows").replace("_jr.lines", "_jsonl_rows.lines")
    src += "\ndef _jsonl_rows(path):\n    return []\n"
    sites = RC.read_sites(src, "w.py")
    assert [(s.fn, s.via_lines) for s in sites] == [("read", False), ("read2", True)]


def test_census_lines_does_not_excuse_an_unguarded_parse():
    """`lines` passes a garbage line through untouched, so an unguarded parse
    over it still raises on garbage: still a finding."""
    src = TWIN_SRC.replace("        try:\n            out.append(json.loads(line))\n"
                           "        except ValueError:\n            continue\n",
                           "        out.append(json.loads(line))\n")
    assert [(s.guarded, s.via_lines) for s in RC.read_sites(src, "z.py")] == [
        (False, True), (False, True)]
