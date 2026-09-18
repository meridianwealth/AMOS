"""B4 — the rules store the approval writes to (charter build order, 2026-09-18).

The store is the bridge's append-only inputs ledger; the emitter projects a
PROPOSED CR as an inbox row with a real TODAY / IF SIGNED diff and reads any
signature filed at the UI back from that ledger. Planted charter world.
Also pins the defect found on the way: a CR's status lives on line 3 and
`_cr_counts` read line 1, so no real draft was ever counted.
"""
from __future__ import annotations

import json

from adaptive_apex.reporting import l_emitter


def _charter(tmp_path, monkeypatch, *, signed=False):
    ch = tmp_path / "charter"
    (ch / "contract" / "changes").mkdir(parents=True)
    (ch / "state").mkdir()
    (ch / "contract" / "changes" / "CR-901.md").write_text(
        "# CR-901 · the widget key — one line title\n\n"
        "**Status: PROPOSED (2026-09-18). Awaits Hussain's signature.**\n\n"
        "## What changes\n\nNew top-level key `widget {a, b}` carrying the thing.\n\n"
        "## Why\n\nbecause.\n", encoding="utf-8")
    (ch / "contract" / "changes" / "CR-902.md").write_text(
        "# CR-902 · already signed\n\n**Status: SIGNED (Hussain, 2026-09-18).** *(was PROPOSED.)*\n",
        encoding="utf-8")
    (ch / "contract" / "changes" / "CR-903.md").write_text(
        "# CR-903 · L.q · PROPOSED · SPEC SILENT\n", encoding="utf-8")
    if signed:
        (ch / "state" / "inputs.jsonl").write_text(json.dumps({
            "id": "inp-0042", "requester": "hussain", "purpose": "ruling",
            "object": "ruling", "payload": "Ratified CR-901 — the widget key",
            "ts": "2026-09-18T20:00:00Z", "rev": False, "sim": False}) + "\n",
            encoding="utf-8")
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(ch))
    return ch


def test_status_is_read_from_the_head_not_line_one(tmp_path, monkeypatch):
    _charter(tmp_path, monkeypatch)
    proposed, questions = l_emitter._cr_counts()
    assert proposed == ["CR-901"]          # line-3 status, counted
    assert questions == ["CR-903"]
    # SIGNED wins over the 'was PROPOSED' history on the same line
    assert "CR-902" not in proposed


def test_inbox_carries_a_real_diff_for_a_proposed_cr(tmp_path, monkeypatch):
    _charter(tmp_path, monkeypatch)
    rows = [r for r in (l_emitter._inbox(str(tmp_path)) or []) if r["t"].startswith("CR-901")]
    assert len(rows) == 1
    r = rows[0]
    assert r["t"] == "CR-901 · the widget key — one line title"
    assert r["s2"].startswith("TODAY:")
    assert r["s3"].startswith("IF SIGNED: New top-level key `widget {a, b}`")
    assert "signature filed" not in r["s1"]


def test_signature_filed_at_the_ui_is_read_back_from_the_ledger(tmp_path, monkeypatch):
    _charter(tmp_path, monkeypatch, signed=True)
    r = [r for r in l_emitter._inbox(str(tmp_path)) if r["t"].startswith("CR-901")][0]
    assert "signature filed at the UI as inp-0042 on 2026-09-18" in r["s1"]
    assert "remain the record" in r["s1"]
    # a filed signature does not make the CR SIGNED: the status line does
    assert l_emitter._cr_counts()[0] == ["CR-901"]
