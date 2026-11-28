"""CL-303: one declaration table, one reading of its keys.

`gate_report.in_place_writers` (the old census) read a `scripts/mc_*.py`
gate's declarations under the BARE name only, while `record_writers` (the
widened census) reads both spellings through `_declared`. A gate declared under
its repo-relative key was quiet in one census and new in the other. The plant
is that declaration; the twin, the bare key, was always read by both.
"""
from __future__ import annotations

from adaptive_apex.governance import gate_report as g

GATE = 'from pathlib import Path\nPath("artifacts/x.json").write_text("{}")\n'
SITE = 'Path("artifacts/x.json").write_text("{}")'
SOURCES = {"scripts/mc_cl303_planted.py": GATE}


def _both(monkeypatch, key):
    monkeypatch.setitem(g.NON_RECORD_SITES, key, {SITE: "planted"})
    return ("mc_cl303_planted.py" in g.in_place_writers(sources=SOURCES),
            "scripts/mc_cl303_planted.py" in g.record_writers(sources=SOURCES))


def test_undeclared_the_gate_is_a_finding_in_both_censuses():
    assert "mc_cl303_planted.py" in g.in_place_writers(sources=SOURCES)
    assert "scripts/mc_cl303_planted.py" in g.record_writers(sources=SOURCES)


def test_a_repo_relative_declaration_quiets_both_censuses(monkeypatch):
    assert _both(monkeypatch, "scripts/mc_cl303_planted.py") == (False, False)


def test_a_bare_declaration_still_quiets_both(monkeypatch):
    assert _both(monkeypatch, "mc_cl303_planted.py") == (False, False)
