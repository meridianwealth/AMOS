"""CL-438 (F98): `tools/fold_pending/note_under_addendum.py` inserts a note
inside a closed addendum block by writing the whole ledger. It wrote IN PLACE,
so a kill, a full disk or an error after the open left a truncated ledger. Each
fault below is planted against the tool, and the old in-place writer is the
twin that shows the plant fires.
"""
from __future__ import annotations

import errno
import importlib.util
import os
from pathlib import Path

import pytest

from adaptive_apex.runtime import durable_replace as DR

TOOL = Path(__file__).resolve().parents[1] / "tools" / "fold_pending" / "note_under_addendum.py"


def _tool():
    spec = importlib.util.spec_from_file_location("note_under_addendum_cl438", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _tool()

LEDGER_TEXT = ("# Ledger\n\n## Addendum 1 — one\n\nbody one\nRULINGS: none\n\n"
               "## Addendum 2 — two\n\nbody two\n\n## Addendum 3 — three\n\nbody three\n")
NOTE = "*Dated note, 2026-10-29:* the note.\nsecond line"


def _ledger(tmp_path, text=LEDGER_TEXT, crlf=False):
    p = tmp_path / "MILESTONE_LEDGER.md"
    data = text.replace("\n", "\r\n") if crlf else text
    p.write_bytes(data.encode("utf-8"))
    return p


def _leftover_temps(p):
    return [x for x in os.listdir(p.parent) if x.startswith(p.name + ".") and x.endswith(".tmp")]


def _in_place(ledger, text, fault_after=None):
    """The pre-CL-438 write: truncate the live file, then write it."""
    with open(ledger, "w", encoding="utf-8", newline="") as fh:
        if fault_after is not None:
            fh.write(text[:fault_after])
            fh.flush()
            raise OSError(errno.ENOSPC, "No space left on device")
        fh.write(text)


class _HalfThenFull:
    """A file whose first write lands half its text and then reports a full disk."""
    def __init__(self, fh):
        self._fh = fh

    def write(self, text):
        self._fh.write(text[: len(text) // 2])
        self._fh.flush()
        raise OSError(errno.ENOSPC, "No space left on device")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._fh.close()
        return False

    def __getattr__(self, name):
        return getattr(self._fh, name)


def _plant_full_disk(monkeypatch):
    """Every file the tool's DEFAULT route opens for writing fills the disk half
    way — the temp and, if anything writes it in place, the live ledger."""
    real = open

    def faulty(path, mode="r", *a, **kw):
        fh = real(path, mode, *a, **kw)
        return _HalfThenFull(fh) if "w" in mode else fh
    monkeypatch.setattr(DR, "open", faulty, raising=False)
    monkeypatch.setattr(T, "open", faulty, raising=False)


def test_the_note_lands_inside_its_block_and_every_other_byte_is_kept(tmp_path):
    p = _ledger(tmp_path)
    line, n = T.insert_note(p, NOTE, 2)
    after = p.read_bytes().decode("utf-8")
    assert "body two\n\n*Dated note, 2026-10-29:* the note.\nsecond line\n\n## Addendum 3" in after
    assert after.replace(NOTE + "\n\n", "", 1) == LEDGER_TEXT
    assert (line, n) == (11, 3)
    assert _leftover_temps(p) == []


def test_a_crlf_ledger_keeps_its_line_endings_and_only_the_inserted_bytes_differ(tmp_path):
    p = _ledger(tmp_path, crlf=True)
    T.insert_note(p, NOTE, 1)
    raw = p.read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n")
    inserted = NOTE.replace("\n", "\r\n").encode("utf-8") + b"\r\n\r\n"
    assert raw.replace(inserted, b"", 1) == LEDGER_TEXT.replace("\n", "\r\n").encode("utf-8")


def test_plant_a_kill_before_the_rename_leaves_the_ledger_byte_identical(tmp_path, monkeypatch):
    p = _ledger(tmp_path)
    before = p.read_bytes()

    def killed(src, dst, **kw):
        raise KeyboardInterrupt("killed between the temp and the rename")
    monkeypatch.setattr(DR, "replace", killed)
    with pytest.raises(KeyboardInterrupt):
        T.insert_note(p, NOTE, 2)
    assert p.read_bytes() == before
    assert _leftover_temps(p) == []


def test_plant_a_full_disk_mid_write_leaves_the_ledger_whole_and_the_twin_truncates_it(tmp_path, monkeypatch):
    p = _ledger(tmp_path)
    before = p.read_bytes()
    with monkeypatch.context() as m:
        _plant_full_disk(m)
        with pytest.raises(OSError):
            T.insert_note(p, NOTE, 2)
    assert p.read_bytes() == before
    assert _leftover_temps(p) == []

    # THE TWIN: the old in-place write under the same fault destroys the ledger
    (tmp_path / "twin").mkdir()
    q = _ledger(tmp_path / "twin")
    with pytest.raises(OSError):
        T.insert_note(q, NOTE, 2, write=lambda led, text: _in_place(led, text, len(text) // 2))
    assert len(q.read_bytes()) < len(before)
    assert b"## Addendum 3" not in q.read_bytes()


def test_a_reader_that_refuses_every_rename_writes_nothing_and_never_falls_back_in_place(tmp_path, monkeypatch):
    p = _ledger(tmp_path)
    before = p.read_bytes()
    calls, slept = [], []

    def refused(src, dst, **kw):
        calls.append(dst)
        raise DR.ReplaceRefused(src, dst, PermissionError(13, "Access is denied"), 7)
    monkeypatch.setattr(DR, "replace", refused)
    with pytest.raises(T.NoteRefused, match="ledger is as it was"):
        T.insert_note(p, NOTE, 2, sleep=slept.append)
    assert p.read_bytes() == before
    assert _leftover_temps(p) == []
    assert len(calls) == 1 + len(T.REFUSED_RETRY_PAUSES_S)
    assert slept == list(T.REFUSED_RETRY_PAUSES_S)


def test_a_reader_that_lets_go_is_waited_for_and_the_note_lands(tmp_path, monkeypatch):
    p = _ledger(tmp_path)
    real, seen = DR.replace, []

    def refuse_twice(src, dst, **kw):
        seen.append(dst)
        if len(seen) <= 2:
            raise DR.ReplaceRefused(src, dst, PermissionError(13, "Access is denied"), 7)
        return real(src, dst, **kw)
    monkeypatch.setattr(DR, "replace", refuse_twice)
    T.insert_note(p, NOTE, 3, sleep=lambda s: None)
    assert p.read_bytes().decode("utf-8").endswith("body three\n\n" + NOTE + "\n")
    assert _leftover_temps(p) == []


def test_plant_a_write_that_lands_other_bytes_is_caught_by_the_read_back(tmp_path):
    p = _ledger(tmp_path)

    def wrong(led, text):
        DR.write_text(led, text[:-5], encoding="utf-8", newline="")
    with pytest.raises(SystemExit, match="WRITE NOT PROVEN"):
        T.insert_note(p, NOTE, 2, write=wrong)
    # the twin: the true write passes the same read-back
    (tmp_path / "q").mkdir()
    q = _ledger(tmp_path / "q")
    T.insert_note(q, NOTE, 2)


@pytest.mark.parametrize("target, why", [(9, "0 headings"), (2, "2 headings")])
def test_a_refused_target_writes_nothing(tmp_path, target, why):
    text = LEDGER_TEXT + ("\n## Addendum 2 — again\n\nx\n" if why == "2 headings" else "")
    p = _ledger(tmp_path, text)
    before = p.read_bytes()
    with pytest.raises(T.NoteRefused, match=why):
        T.insert_note(p, NOTE, target)
    assert p.read_bytes() == before


def test_the_cli_reports_and_exits_nonzero_on_a_refusal(tmp_path, monkeypatch, capsys):
    p = _ledger(tmp_path)
    note = tmp_path / "note.md"
    note.write_text("## Addendum 4 — not a note\n", encoding="utf-8")
    monkeypatch.setattr(T, "LEDGER", p)
    before = p.read_bytes()
    assert T.main(["x", str(note), "2"]) == 1
    assert "a note is not a heading" in capsys.readouterr().err
    assert p.read_bytes() == before
    note.write_text(NOTE, encoding="utf-8")
    assert T.main(["x", str(note), "2"]) == 0
    assert "read back byte for byte" in capsys.readouterr().out
