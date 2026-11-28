"""I41 HC-FIX-BLAST (R-24 (b)) — a fix's blast is read, not believed: the
questions a change moved beyond noise are listed, the noise and the
state-coupled ones are set aside, and the commit's addendum names each
moved question.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import fix_blast as fb  # noqa: E402


def test_a_moved_question_is_listed_and_noise_and_state_are_set_aside():
    before = {"Q1": "GREEN", "Q2": "AMBER", "Q3": "GREEN", "HC.daemon_code": "AMBER", "Q5": "GREEN"}
    after = {"Q1": "RED", "Q2": "AMBER", "Q3": "AMBER", "HC.daemon_code": "GREEN", "Q6": "GREEN"}
    after2 = {"Q1": "RED", "Q2": "AMBER", "Q3": "GREEN", "HC.daemon_code": "GREEN", "Q6": "GREEN"}
    b = fb.blast(before, after, after2)
    assert b["moved"] == {"Q1": {"before": "GREEN", "after": "RED"}}        # the RED side: listed
    assert "Q3" in b["noise"] and "Q3" not in b["moved"]                   # flaps: set aside
    assert b["set_aside"]["HC.daemon_code"]["why"].startswith("coupled to live state")
    assert b["appeared"] == ["Q6"] and b["vanished"] == ["Q5"]
    # the GREEN side: identical runs move nothing
    same = fb.blast(before, dict(before), dict(before))
    assert same["moved"] == {} and same["appeared"] == [] and same["vanished"] == []


def test_without_a_noise_pair_nothing_is_subtracted():
    b = fb.blast({"Q1": "GREEN"}, {"Q1": "AMBER"})
    assert b["moved"] == {"Q1": {"before": "GREEN", "after": "AMBER"}} and b["noise"] == []


def test_the_code_dirs_exclude_config_and_data_by_default():
    assert "config" not in fb.CODE_DIRS and "data" not in fb.CODE_DIRS
    assert set(fb.CODE_DIRS) == {"adaptive_apex", "scripts", "tools", "tests"}


def _newest_addendum_text() -> str:
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    return text[text.rindex("\n## Addendum "):]


def test_the_newest_blast_readings_moved_questions_are_named_in_the_newest_addendum():
    """R-24 (b): a fix that moved an unclaimed question has broken something.
    The newest blast artifact's moved questions must each appear in the
    newest addendum, as intended or as a finding. An empty blast is the
    quiet case and needs no words."""
    folder = REPO / "artifacts" / "fix_blast"
    if not folder.exists():
        return
    arts = sorted(folder.glob("*.json"))
    if not arts:
        return
    res = json.loads(arts[-1].read_text(encoding="utf-8"))
    moved = list(res.get("moved", {})) + list(res.get("appeared", [])) + list(res.get("vanished", []))
    if not moved:
        return
    body = _newest_addendum_text()
    unnamed = [q for q in moved if q not in body]
    assert unnamed == [], (f"the blast of {arts[-1].name} moved {unnamed} and the newest "
                           "addendum does not name them")
